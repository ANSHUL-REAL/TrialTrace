"""Paired paper-cluster bootstrap and cost accounting for completed benchmark runs."""
from pathlib import Path
import numpy as np
import json,sys
from collections import defaultdict

def compare(rows,arm):
    by_paper=defaultdict(lambda:[0,0,0,0])
    for row in rows:
        a,b=row['arms']['graph'],row['arms'][arm]
        d=by_paper[row['query']['PMCID']]
        d[0]+=int(a['correct'])-int(b['correct'])
        d[1]+=1
        if a['hit'] is not None:
            d[2]+=int(a['hit'])-int(b['hit'])
            d[3]+=1
    v=np.asarray(list(by_paper.values()))
    rng=np.random.default_rng(17)
    samples=rng.integers(len(v),size=(5000,len(v)))
    counts=v[samples].sum(axis=1)
    def interval(i):
        good=counts[:,i+1]>0
        if not good.any(): return None
        return dict(delta=v[:,i].sum()/v[:,i+1].sum(),
            ci95=np.percentile(counts[good,i]/counts[good,i+1],[2.5,97.5]).tolist())
    return dict(accuracy=interval(0),evidence=interval(2))

def report(name):
    folder=Path('results')/name
    rows=[json.loads(line) for line in (folder/'paired.jsonl').read_text(encoding='utf8').splitlines()]
    metrics=json.loads((folder/'metrics.json').read_text())
    if len(rows)!=metrics['pairs'] or len(rows)!=len({r['query']['PromptID'] for r in rows}):
        raise ValueError('Run incomplete or duplicated')
    for arm in rows[0]['arms']:
        if arm!='graph':
            metrics['graph_minus_'+arm]=compare(rows,arm)
        index=metrics['shared_index_s']+(metrics['graph_index_s'] if arm=='graph' else 0)
        if arm=='graph' and metrics.get('retriever')=='PaperIndex':
            index=metrics['graph_index_s']
        metrics[arm]['amortized_seconds']=metrics[arm]['mean_seconds']+index/len(rows)
        metrics[arm]['mean_retrieval_seconds']=sum(r['arms'][arm]['retrieval'] for r in rows)/len(rows)
        latencies=[r['arms'][arm]['seconds'] for r in rows]
        metrics[arm]['median_seconds']=float(np.median(latencies))
        metrics[arm]['max_seconds']=max(latencies)
        metrics[arm]['mean_model_seconds']=metrics[arm]['mean_seconds']-metrics[arm]['mean_retrieval_seconds']
    (folder/'report.json').write_text(json.dumps(metrics,indent=2))
    return metrics

if __name__=='__main__':
    print(json.dumps(report(sys.argv[1]),indent=2))
