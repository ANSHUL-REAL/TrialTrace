"""Evaluate new retrieval against frozen paired predictions, without refitting on test."""
import argparse,asyncio,json,time
from pathlib import Path
from dataset import fetch
from engine import connect
from pipeline import SourceIndex,context
from evaluate import warm,answer,summary
from report import report
from audit import audit

def score(a,label,spans):
    docs=a['docs']
    a['correct']=a['pred']==label
    a['hit']=any(p['start']<h and p['end']>l for l,h in spans for p in docs) if spans else None
    a['majority_span']=max((max(0,min(p['end'],h)-max(p['start'],l))/(h-l)
                            for l,h in spans for p in docs),default=0)>=.5 if spans else None

async def run(name,source,resume=False):
    base=Path('results')/source
    meta=json.loads((base/'metrics.json').read_text())
    split=meta['split']
    folder=Path('results')/name
    if folder.resolve()==base.resolve():raise ValueError('Choose a separate experiment name')
    folder.mkdir(exist_ok=True,parents=True)
    path=folder/'paired.jsonl'
    rows=[json.loads(x) for x in path.read_text(encoding='utf8').splitlines()] if resume and path.exists() else []
    original=[json.loads(x) for x in (base/'paired.jsonl').read_text(encoding='utf8').splitlines()]
    if len(original)!=meta['pairs']:raise ValueError('Source experiment incomplete')
    if [x['query'] for x in rows]!=[x['query'] for x in original[:len(rows)]]:raise ValueError('Resume mismatch')
    warm()
    db=connect()
    clock=time.perf_counter
    last=None
    try:
        with path.open('a' if resume else 'w',encoding='utf8') as f:
            for row in original[len(rows):]:
                q=row['query']
                pmc=q['PMCID']
                if pmc!=last:
                    text=fetch(f'txt_files/PMC{pmc}.txt').read_text(encoding='utf8')
                    index=await SourceIndex.create(text,db,source=pmc)
                    elapsed=index.seconds
                    last=pmc
                start=clock()
                docs=index.retrieve(q)
                evidence=context(docs)
                retrieval=clock()-start
                pred,tokens=answer(q,evidence)
                a=dict(pred=pred,tokens=tokens,seconds=clock()-start,retrieval=retrieval,docs=docs)
                row['arms']['graph']=a
                row['graph_index_s']=elapsed
                for v in row['arms'].values():score(v,row['gold'],row['spans'])
                rows.append(row)
                f.write(json.dumps(row)+'\n')
                f.flush()
                if len(rows)%10==0:print(len(rows),pmc,flush=True)
    finally:
        await db.close()
    metrics={**meta,**summary(rows),'retriever':'PaperIndex','source':source}
    metrics['graph_index_s']=sum({r['query']['PMCID']:r['graph_index_s'] for r in rows}.values())
    for key in rows[0]['arms']:
        valid=[r['arms'][key] for r in rows if r['arms'][key]['majority_span'] is not None]
        metrics[key]['majority_span_at_3']=sum(v['majority_span'] for v in valid)/len(valid)
    (folder/'metrics.json').write_text(json.dumps(metrics,indent=2))
    print(report(name))
    audit(name)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('name')
    parser.add_argument('source')
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args()
    asyncio.run(run(args.name,args.source,args.resume))
