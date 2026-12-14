"""Cross-paper question screening. Independent of the annotated benchmark."""
import asyncio, hashlib, json, re, time, urllib.request
from collections import defaultdict
from engine import connect
from live import lock
from pipeline import SourceIndex, check_docs, document_id
from pilot import predict

FIELDS=('Intervention','Comparator','Outcome')
LABELS={-1:'Significantly lower',0:'No significant difference',1:'Significantly higher'}
STOP=set('a an the of and with to versus vs group groups patients treatment treated therapy for in on compared between than receiving dose change score scores rate levels level'.split())

def terms(text):
    parts=re.findall(r'[^\W_]+',text.casefold())
    return {w[:-1] if len(w)>4 and w.endswith('s') and not w.endswith('ss') else w
            for w in parts if w not in STOP}

def parse(question):
    prompt="""Extract the requested trial comparison. Output exactly three quoted short strings separated by commas, in order: intervention, comparator, outcome. Use the names from the question. Do not assume a placebo. Use an empty string for missing information. Use the outcome name, not the direction or verb.
Example: Does A reduce pain compared with B? => "A","B","pain"
Question: """+question
    payload=dict(prompt="<|im_start|>user\n"+prompt+" /no_think<|im_end|>\n<|im_start|>assistant\n<think>\n\n</think>\n\n",
        temperature=0,seed=17,n_predict=128,cache_prompt=False,
        grammar=r'''root ::= phrase "," phrase "," phrase
phrase ::= "\"" [^"\\\x00-\x1f]{0,120} "\""''')
    req=urllib.request.Request('http://127.0.0.1:8092/completion',data=json.dumps(payload).encode(),headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=90) as r:
        values=json.loads('['+json.load(r)['content']+']')
    return dict(zip(FIELDS,(v.strip() for v in values),strict=True))

def ident(key):
    return int(hashlib.sha256(key.encode()).hexdigest()[:15],16)

def bridge_rows(sources,keys):
    rows=[]
    for src in sources:
        ns='tt4-local2'+src.digest+'-'
        for i,p in enumerate(src.ranker.ps):
            for t in sorted(keys & terms(p['text'])):
                rows.append(dict(pid=ident(ns+str(i)),tid=ident('topic1:'+t),name=t,
                                 rid=ident('mentions1:'+ns+str(i)+':'+t)))
    return rows

async def bridge(db,sources,keys):
    """Materialize shared normalized terms, then walk term -> passages in HydraDB."""
    rows=bridge_rows(sources,keys)
    hits=defaultdict(lambda:defaultdict(set))
    if not rows:return hits
    unique={r['tid']:r for r in rows}
    await db.run_cypher('UNWIND $rows AS row MERGE (t {id: row.tid}) SET t:TTTopic, t.name=row.name',{'rows':list(unique.values())})
    for j in range(0,len(rows),400):
        await db.run_cypher('UNWIND $rows AS row MATCH (p:TTChunk {id: row.pid}), (t:TTTopic {id: row.tid}) MERGE (p)-[r:TTMentions {id: row.rid}]->(t) SET r.doc=row.pid',{'rows':rows[j:j+400]})
    docs={'tt4-local2'+s.digest+'-':s for s in sources}
    for tid,row in unique.items():
        records=(await db.run_cypher('MATCH (p:TTChunk)-[r:TTMentions]->(t:TTTopic {id: $tid}) RETURN p.doc AS doc, p.num AS num, t.name AS name',{'tid':tid})).rows
        for r in records:
            src=docs.get(r['doc'])
            if src is not None and r['name']==row['name']:
                hits[r['name']][src.digest].add(r['num'])
    if sum(len(ids) for nodes in hits.values() for ids in nodes.values())!=len(rows):
        raise ValueError('Incomplete shared graph')
    return hits

def select(src,q,hits):
    scores,paths=src.ranker.rank(q)
    coverage={}
    for field in FIELDS:
        keys=terms(q[field])
        coverage[field]=all(hits.get(t,{}).get(src.digest) for t in keys) and bool(keys)
        for term in sorted(keys):
            nodes=hits.get(term,{})
            for i in nodes.get(src.digest,()):
                n=len(nodes)
                paths[i].append(f'{term} → {n} paper'+('s' if n!=1 else ''))
                scores[i]+=(1 if field=='Outcome' else .28)*(1.25 if n>1 else 1)/max(1,len(keys))
    ids=sorted(range(len(scores)),key=lambda i:(-scores[i],i))[:3]
    docs=[dict(src.ranker.ps[i],index=i,path=paths[i]) for i in ids]
    check_docs(src.text,docs)
    missing=[f for f in FIELDS if not coverage[f]]
    outcome=terms(q['Outcome'])
    if not missing and not any(outcome<=terms(d['text']) for d in docs):
        missing.append('Outcome in one excerpt')
    if not missing and not any(outcome<=terms(d['text']) and re.search(
            r'significan|higher|lower|superior|differ|compar|versus|\bvs\b|\bp\s*[=<>]',d['text'],re.I) for d in docs):
        missing.append('Comparative result')
    return docs,missing

def conclusion(rows):
    answers=[r['pred'] for r in rows if r['pred'] is not None]
    directions=set(answers)
    if not answers:return 'Insufficient evidence'
    if len(answers)==1:return 'One candidate finding'
    if 1 in directions and -1 in directions:return 'Possible contradiction · opposite directions'
    if len(directions)>1:return 'Mixed significance · check comparability'
    return 'Matching predictions · check comparability'

def cautions(q,docs):
    warnings=[]
    if not any(all(terms(q[k])<=terms(d['text']) for k in FIELDS) for d in docs):
        warnings.append('No single retrieved passage names both groups and the outcome.')
    if any(re.search(r'\b(combinations?|multi[- ]?arm|other groups|other treatments|three groups|four groups)\b',d['text'],re.I) for d in docs):
        warnings.append('Possible combination therapy or multiple arms. Verify which groups the result compares.')
    return warnings

async def analyze(texts,q,indices=None):
    start=time.perf_counter()
    db=connect()
    try:
        sources=[]
        for text in texts:
            key=document_id(text)
            src=indices.get(key) if indices is not None else None
            if src is None:
                src=await SourceIndex.create(text,db)
                if indices is not None:indices[key]=src
            sources.append(src)
        keys=set().union(*(terms(q[f]) for f in FIELDS))
        if len(keys)>32:raise ValueError('Query too broad')
        hits=await bridge(db,sources,keys)
    except Exception:
        if indices is not None:indices.clear()
        raise
    finally:
        await db.close()
    graph_time=time.perf_counter()-start
    rows=[]
    for src in sources:
        t=time.perf_counter()
        docs,missing=select(src,q,hits)
        pred,tokens=(None,0) if missing else predict(q,docs)
        rows.append(dict(digest=src.digest,docs=docs,missing=missing,pred=pred,tokens=tokens,cautions=cautions(q,docs),
                         label=LABELS.get(pred,'Insufficient evidence'),seconds=time.perf_counter()-t))
    refs={s.digest:{i:{k:p[k] for k in ('section','start','end')} for i,p in enumerate(s.ranker.ps)}
          for s in sources}
    paths=[dict(term=t,papers={digest:sorted(ids) for digest,ids in nodes.items()})
           for t,nodes in sorted(hits.items()) if len(nodes)>1]
    return dict(rows=rows,paths=paths,refs=refs,summary=conclusion(rows),graphSeconds=graph_time,
                seconds=time.perf_counter()-start,apiUSD=0,model='Qwen3 4B',fields=q)

def run(payload,*,indices=None):
    if not lock.acquire(blocking=False):raise BlockingIOError()
    try:
        if payload.get('action')=='parse':
            question=payload['question'].strip()
            if not 3<=len(question)<=500:raise ValueError('Invalid question')
            return dict(fields=parse(question))
        q={f:payload['fields'][f].strip() for f in FIELDS}
        texts=payload['texts']
        if not isinstance(texts,list) or not 1<=len(texts)<=8 or any(
            not isinstance(s,str) or not 200<=len(s)<=100000 for s in texts):
            raise ValueError('Invalid paper set')
        if len(set(texts))!=len(texts) or any(not terms(v) or len(v)>180 for v in q.values()) or terms(q[FIELDS[0]])==terms(q[FIELDS[1]]):
            raise ValueError('Invalid fields or duplicates')
        return asyncio.run(analyze(texts,q,indices))
    finally:
        lock.release()
