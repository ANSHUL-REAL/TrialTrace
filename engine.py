import re, logging, hashlib, math
from pathlib import Path
from collections import defaultdict
import numpy as np
import onnxruntime as rt
from tokenizers import Tokenizer
from selfgraph import HydraDBStore, ParsedDocument
from selfgraph.extraction import chunk_text, NERExtractor

logging.getLogger("selfgraph.extraction.basic").setLevel(logging.ERROR)
class Encoder:
    def __init__(self):
        self.tok=Tokenizer.from_file("bin/tokenizer.json")
        self.tok.enable_padding()
        self.tok.enable_truncation(max_length=256)
        opts=rt.SessionOptions()
        opts.intra_op_num_threads=4
        self.session=rt.InferenceSession("bin/encoder.onnx",opts,providers=["CPUExecutionProvider"])

    def __call__(self,texts):
        result=[]
        for i in range(0,len(texts),16):
            seq=self.tok.encode_batch(texts[i:i+16])
            x={key:np.array([getattr(t,attr) for t in seq],dtype=np.int64)
               for key,attr in [('input_ids','ids'),('attention_mask','attention_mask'),('token_type_ids','type_ids')]}
            hidden=self.session.run(None,x)[0]
            v=(hidden*x["attention_mask"][:,:,None]).sum(axis=1)
            result.append(v/np.maximum(np.linalg.norm(v,axis=1,keepdims=True),1e-9))
        return np.vstack(result)

def passages(text):
    section="TITLE"
    result=[]
    for m in re.finditer(r"[^\n]+",text):
        line=m.group().strip()
        if not line: continue
        if line.endswith(':') and len(line)<220 and line.startswith(('BODY','ABSTRACT','TABLE')):
            section=line[:-1]
            continue
        for c in chunk_text(m.group(),max_tokens=105,overlap_tokens=14):
            start=m.start()+c.start_offset
            end=m.start()+c.end_offset
            result.append(dict(section=section,start=start,end=end,text=text[start:end]))
    return result

def words(text):
    return set(re.findall(r'[a-z0-9]{3,}',text.lower()))-set("the and from with was for this that were group groups patients study between after compared comparison participants received versus treatment intervention control".split())

def connect():
    return HydraDBStore('bolt://127.0.0.1:7687',auth=('neo4j',Path('data/token').read_text().strip()),connection_timeout=5)

async def build(db,pmc,ps):
    ner=NERExtractor(engine="regex")
    ns='tt4-'+pmc+'-'
    nodes=[]
    entities={}
    edges=[]
    for i,p in enumerate(ps):
        pid=int(hashlib.sha256((ns+str(i)).encode()).hexdigest()[:15],16)
        nodes.append(dict(id=pid,doc=ns,num=i))
        ex=await ner.extract(ParsedDocument(text=p['text'],media_type='text/plain'))
        names={'entity:'+e.name.casefold() for e in ex.entities if words(e.name)}
        # Bind explicit trial arm designations and long forms to their aliases.
        for arm in re.findall(r'\b(?:group|arm)\s+([A-Z0-9]{1,5})\b',p['text'],re.I):
            if arm.isupper() or arm.isdigit():
                names.add('arm:'+arm.lower())
        names.add("section:"+p['section'])
        for name in sorted(names):
            eid=int(hashlib.sha256((ns+name).encode()).hexdigest()[:15],16)
            entities[eid]=dict(id=eid,name=name)
            edge_id=int(hashlib.sha256(f'{pid}:{eid}'.encode()).hexdigest()[:15],16)
            edges.append(dict(f=pid,t=eid,id=edge_id))
    for query,rows in [
        ("MERGE (n {id: row.id}) SET n:TTChunk, n.doc=row.doc, n.num=row.num",nodes),
        ("MERGE (n {id: row.id}) SET n:TTAnchor, n.name=row.name",list(entities.values())),
        ("MATCH (a:TTChunk {id: row.f}), (b:TTAnchor {id: row.t}) MERGE (a)-[r:TTLink {id: row.id}]->(b) SET r.doc=row.f",edges)]:
        for j in range(0,len(rows),400):
            await db.run_cypher("UNWIND $rows AS row "+query,{"rows":rows[j:j+400]})
    return ns

async def traverse(db,ns):
    rows=(await db.run_cypher("MATCH (p:TTChunk {doc: $doc})-[r:TTLink]->(a:TTAnchor) RETURN p.num AS num, a.name AS name",{"doc":ns})).rows
    graph=defaultdict(set)
    for r in rows: graph[r['name']].add(r['num'])
    return graph

def expand(ps,scores,graph,q):
    # Reinforce passages reached through the same named entities as semantic seeds.
    bonus=np.zeros(len(ps))
    paths=[[] for _ in ps]
    seeds=set(map(int,np.argsort(-scores)[:6]))
    outcome=words(q['Outcome'])
    query=' '.join(q[k] for k in ['Intervention','Comparator','Outcome'])
    aliases=set()
    for m in re.finditer(r"\(([A-Z][A-Z0-9-]{1,9})\)",query):
        aliases.add(m[1].lower())
    for key,group in sorted(graph.items()):
        name=key.split(':',1)[1]
        if key.startswith("section:"):
            weight=.24 if re.search(r'RESULT|FINDING|^BODY\.R\b',name) else .09 if re.search('ABSTRACT|DISCUSSION|CONCLUSION',name) else -.12
            for i in group:
                bonus[i]+=weight
                paths[i].append(key)
        elif key.startswith('arm:'):
            if re.search(r'\b(?:group|arm)\s+'+re.escape(name)+r'\b',query,re.I):
                for i in group:
                    bonus[i]+=.10
                    paths[i].append(key)
        elif group & seeds and 1<len(group)<=max(8,len(ps)//4):
            src=min(group & seeds,key=lambda j:(-scores[j],j))
            # A long form in a semantic seed links to acronym-only results.
            matches=name in aliases or (len(name)<=9 and any(
                '('+name+')' in ps[j]['text'].lower() and outcome & words(ps[j]['text'])
                for j in group & seeds))
            for i in group-{src}:
                bonus[i]+=(.12 if matches else 0.035/math.sqrt(len(group)))
                paths[i].append(f"passage {src} -> {key} -> {i}")
    for i,p in enumerate(ps):
        bonus[i]+=.14*len(outcome & words(p['text']))/max(1,len(outcome))
    return scores+bonus,paths

