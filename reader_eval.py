"""Re-evaluate the reader on identical saved passages, alternating method order."""
from pathlib import Path
import json,gzip,time
from dataset import fetch
from evaluate import warm,summary
from pilot import predict
from candidate import score
from report import report
from audit import audit
from pipeline import check_docs

def run(resume=False,dev=False):
    base='dev' if dev else 'test'
    src=Path('results')/(base+'2')
    dest=Path('results')/(base+'3')
    dest.mkdir(exist_ok=True)
    with gzip.open(src/'trace.json.gz','rt') as f:rows=json.load(f)
    meta=json.loads((src/'metrics.json').read_text())
    assert meta['pairs']==len(rows)==(50 if dev else 1224)
    assert meta['split']==('validation' if dev else 'test')
    file=dest/'paired.jsonl'
    finished=[json.loads(x) for x in file.read_text().splitlines()] if resume and file.exists() else []
    if [r['query'] for r in finished]!=[r['query'] for r in rows[:len(finished)]]:raise ValueError('Resume mismatch')
    warm()
    with file.open('a' if resume else 'w') as out:
        for i,row in enumerate(rows[len(finished):],len(finished)):
            q=row['query']
            text=fetch('txt_files/PMC'+q['PMCID']+'.txt').read_text(encoding='utf8')
            for k in (['graph','vector','flat'] if i%2 else ['flat','vector','graph']):
                a=row['arms'][k]
                for d in a['docs']:d['text']=text[d['start']:d['end']]
                check_docs(text,a['docs'])
                t=time.perf_counter()
                pred,tokens=predict(q,a['docs'])
                generation=time.perf_counter()-t
                a.update(pred=pred,tokens=tokens,seconds=a['retrieval']+generation,generation=generation)
                score(a,row['gold'],row['spans'])
            out.write(json.dumps(row)+'\n')
            out.flush()
            finished.append(row)
            if len(finished)%25==0:print(len(finished),flush=True)
    metrics={**meta,**summary(finished),'source':src.name,'reader':'endpoint-first','timing':'saved retrieval plus measured generation'}
    for k in row['arms']:
        valid=[r['arms'][k]['majority_span'] for r in finished if r['spans']]
        metrics[k]['majority_span_at_3']=sum(valid)/len(valid)
    (dest/'metrics.json').write_text(json.dumps(metrics,indent=2))
    report(dest.name)
    audit(dest.name)

if __name__=='__main__':
    import sys
    run('--resume' in sys.argv,'--dev' in sys.argv)
