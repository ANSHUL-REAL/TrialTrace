"""Verify every saved excerpt against the pinned corpus and publish a text-free ledger."""
from pathlib import Path
from dataset import fetch,load,REV
from hashlib import sha256
import json,gzip,sys,csv
from collections import Counter

def audit(name):
    root=Path("results")/name
    metrics=json.loads((root/'metrics.json').read_text())
    split=metrics['split']
    questions,gold=load(split)
    expected=[q for qs in questions.values() for q in qs]
    if metrics['complete'] and len(expected)!=metrics['pairs']:
        raise ValueError("Incorrect full split size")
    if split=='test' and not metrics['complete']:
        raise ValueError("Incomplete official test split")
    raw=(root/'paired.jsonl').read_text(encoding='utf8').splitlines()
    if len(raw)!=metrics['pairs']:raise ValueError('Missing predictions')
    count=Counter()
    ledger=[]
    compact=[]
    sources={}
    for q,line in zip(expected,raw):
        row=json.loads(line)
        compact.append(row)
        if row['query']!=q or row['gold']!=gold[q['PromptID']][0]:
            raise ValueError(q['PromptID'])
        text=fetch(f"txt_files/PMC{q['PMCID']}.txt").read_text(encoding='utf8')
        sources[q['PMCID']]=sha256(text.encode('utf8')).hexdigest()
        for arm,a in row['arms'].items():
            if a['pred'] not in (-1,0,1) or (a['pred']==row['gold'])!=a['correct']:
                raise ValueError('Inconsistent label')
            if len(a['docs'])!=3:raise ValueError('Missing context')
            spans=gold[q['PromptID']][1]
            hit=any(x['start']<b and x['end']>l for l,b in spans for x in a['docs']) if spans else None
            if hit!=a['hit']:raise ValueError('Evidence overlap mismatch')
            for d in a['docs']:
                if not d['text'].strip() or text[d['start']:d['end']]!=d['text']:
                    raise ValueError('Broken provenance '+q['PMCID'])
                del d['text']
            count[arm]+=a['correct']
            offsets=' '.join(f"{d['start']}-{d['end']}" for d in a['docs'])
            ledger.append([q['PMCID'],q['PromptID'],arm,row['gold'],a['pred'],hit,offsets,a['seconds'],a['tokens'],0])
    for arm in ('vector','graph','flat'):
        if abs(count[arm]/len(raw)-metrics[arm]['accuracy'])>1e-9:raise ValueError(arm)
    with (root/'ledger.csv').open('w',newline='',encoding='utf8') as f:
        writer=csv.writer(f)
        writer.writerow(['PMCID','PromptID','method','reference','prediction','overlap','passage_offsets','seconds','input_tokens','api_usd'])
        writer.writerows(ledger)
    print(f"Audited {len(ledger)} predictions and {len(ledger)*3} source excerpts.")
    (root/'trace.json.gz').write_bytes(gzip.compress(json.dumps(compact,separators=(',',':')).encode(),mtime=0))
    if metrics.get('retriever')=='PaperIndex':
        manifest=dict(revision=REV,papers=sources,questions=len(compact),verified_excerpts=len(ledger)*3,
                      trace_sha256=sha256((root/'trace.json.gz').read_bytes()).hexdigest())
        (root/'sources.json').write_text(json.dumps(manifest,indent=2))
if __name__=='__main__':audit(sys.argv[1])
