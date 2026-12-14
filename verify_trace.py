"""Recompute evidence scores and source digests from the published compact trace."""
import argparse, asyncio, gzip, json
from hashlib import sha256
from pathlib import Path
from dataset import fetch, load, REV
from pipeline import check_docs, check_graph, document_id
from engine import passages, connect, traverse
from ranking import PaperIndex
from candidate import score
from evaluate import summary

def require(value,message):
    if not value:
        raise ValueError(message)

async def verify(name,graph=False):
    root=Path('results')/name
    report=json.loads((root/'report.json').read_text())
    with gzip.open(root/'trace.json.gz','rt',encoding='utf8') as f:
        rows=json.load(f)
    qs,gold=load(report['split'])
    expected=[q for group in qs.values() for q in group]
    require([r['query'] for r in rows]==expected[:len(rows)],'Unexpected prompts')
    require(report['pairs']==len(rows) and (not report['complete'] or len(rows)==len(expected)),'Wrong count')
    db=connect() if graph else None
    sources={}
    last=None
    checked=0
    try:
        for row in rows:
            q=row['query']
            pmc=q['PMCID']
            if pmc!=last:
                text=fetch('txt_files/PMC'+pmc+'.txt').read_text(encoding='utf8')
                sources[pmc]=document_id(text)
                ps=passages(text)
                if db is not None:
                    adj=await traverse(db,'tt4-'+pmc+'-')
                    check_graph(ps,adj)
                    index=PaperIndex(ps,adj)
                last=pmc
            label,spans=gold[q['PromptID']]
            valid=[[a,min(b,len(text))] for a,b in spans if a<len(text)]
            require(row['gold']==label and row['spans']==valid,'Bad annotation '+pmc)
            require(set(row['arms'])=={'vector','graph','flat'},'Missing method')
            for k,a in row['arms'].items():
                require(len(a['docs'])==3,'Wrong number of excerpts')
                for d in a['docs']:
                    p=ps[d['index']]
                    require(all(p[key]==d[key] for key in ('section','start','end')),'Bad source reference '+pmc)
                    d['text']=p['text']
                    checked+=1
                check_docs(text,a['docs'])
                if db is not None and k=='graph':
                    require(index.retrieve(q)==a['docs'],'HydraDB path mismatch '+pmc)
                copy=a.copy()
                score(copy,label,valid)
                require(copy==a,'Inconsistent score '+pmc)
        metrics=summary(rows)
        for k in row['arms']:
            for field,value in metrics[k].items():
                require(value==report[k][field],'Report mismatch '+field)
            majority=[r['arms'][k]['majority_span'] for r in rows if r['spans']]
            require(sum(majority)/len(majority)==report[k]['majority_span_at_3'],'Bad coverage')
    finally:
        if db is not None:
            await db.close()
    manifest=dict(revision=REV,papers=sources,questions=len(rows),verified_excerpts=checked,
                  trace_sha256=sha256((root/'trace.json.gz').read_bytes()).hexdigest())
    path=root/'sources.json'
    if path.exists():
        require(manifest==json.loads(path.read_text()),'Source or trace digest changed')
    print(name,len(rows),'questions,',checked,'verified excerpts, replayed graph:',graph)
    return manifest

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name')
    parser.add_argument('--graph',action='store_true',help='Also replay rankings on the populated local HydraDB node')
    args=parser.parse_args()
    asyncio.run(verify(args.name,args.graph))
