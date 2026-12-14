"""Matched ablation. Rank from plaintext only with identical scoring except links.

When the ordered excerpts are identical, reuse the deterministic answer. This
diagnostic measures accuracy only. Never present its elapsed time as latency.
"""
from pathlib import Path
import json, sys, statistics, csv
from collections import defaultdict
from dataset import fetch
from engine import passages
from ranking import PaperIndex
from evaluate import answer, warm
from candidate import score
from report import compare
from pilot import predict

def no_links(ps):
    sections=defaultdict(set)
    for i,p in enumerate(ps):
        sections['section:'+p['section']].add(i)
    return PaperIndex(ps, sections)

def key(docs):
    return [(p['start'],p['end']) for p in docs]

def ablate(name):
    root=Path('results')/name
    report=json.loads((root/'report.json').read_text())
    rows=[json.loads(x) for x in (root/'paired.jsonl').read_text(encoding='utf8').splitlines()]
    if report['pairs']!=len(rows): raise ValueError('Incomplete benchmark')
    warm()
    last=None
    changed=0
    ledger=[]
    for r in rows:
        q=r['query']
        if q['PMCID']!=last:
            last=q['PMCID']
            text=fetch('txt_files/PMC'+last+'.txt').read_text(encoding='utf8')
            index=no_links(passages(text))
        docs=index.retrieve(q,links=False)
        a=r['arms']['graph']
        different=key(docs)!=key(a['docs'])
        if different:
            changed+=1
            if report.get('reader')=='endpoint-first':
                pred,_=predict(q,docs)
            else:
                pred,_=answer(q,'\n'.join(p['section']+' '+p['text'] for p in docs))
        else:
            pred=a['pred']
        control=dict(pred=pred,docs=docs)
        score(control,r['gold'],r['spans'])
        r['arms']['nolinks']=control
        ledger.append([last,q['PromptID'],int(different),pred,a['pred'],r['gold'],
                       control['hit'],a['hit'],' '.join(f'{l}-{h}' for l,h in key(docs))])
        if len(ledger)%100==0:print(len(ledger),changed,flush=True)
    with (root/'ablation.csv').open('w',encoding='utf8',newline='') as f:
        w=csv.writer(f)
        w.writerow(['PMCID','PromptID','changed_context','without_links','with_links','reference',
                    'hit_without','hit_with','offsets_without'])
        w.writerows(ledger)
    summary={'pairs':len(rows),'changed_context':changed,'same_context':len(rows)-changed,
             'graph_minus_nolinks':compare(rows,'nolinks')}
    for method in ('graph','nolinks'):
        arms=[r['arms'][method] for r in rows]
        summary[method]=dict(accuracy=statistics.mean(a['correct'] for a in arms),
                             evidence_hit_at_3=statistics.mean(a['hit'] for a in arms if a['hit'] is not None))
    for a,b in [('graph','nolinks'),('nolinks','graph')]:
        summary[a+'_only']=sum(r['arms'][a]['correct'] and not r['arms'][b]['correct'] for r in rows)
    print(summary)
    (root/'ablation.json').write_text(json.dumps(summary,indent=2))

if __name__=='__main__':ablate(sys.argv[1])
