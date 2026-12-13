"""One document, no annotation or benchmark dependency at inference."""
import asyncio,hashlib,threading,time
from functools import lru_cache
from engine import Encoder,build,connect,expand,passages,traverse
from evaluate import answer
import numpy as np

lock=threading.Lock()
@lru_cache(maxsize=1)
def encoder():
    return Encoder()

async def analyze(text,q):
    start=time.perf_counter()
    ps=passages(text)
    if not ps or len(ps)>600: raise ValueError('Provide a paper with 1–600 passages.')
    model=encoder()
    vec=model([p['section']+' '+p['text'] for p in ps])
    db=connect()
    try:
        ns=await build(db,'user'+hashlib.sha256(text.encode()).hexdigest(),ps)
        graph=await traverse(db,ns)
    finally:
        await db.close()
    if set().union(*graph.values())!=set(range(len(ps))):
        raise RuntimeError('Incomplete source graph')
    query=' '.join(q[k] for k in ['Intervention','Comparator','Outcome'])
    scores=vec@model([query])[0]
    reranked,paths=expand(ps,scores,graph,q)
    arms={}
    for name,values in [('graph',reranked),('vector',scores)]:
        docs=[dict(**ps[i],index=int(i),links=paths[i] if name=='graph' else []) for i in np.argsort(-values)[:3]]
        pred,_=answer(q,'\n'.join(p['section']+' '+p['text'] for p in docs))
        arms[name]=dict(pred=pred,docs=docs)
    return dict(arms=arms,passages=len(ps),anchors=len(graph),elapsed=time.perf_counter()-start)

def run(payload):
    text=payload['source']
    q={k:payload[k].strip() for k in ['Intervention','Comparator','Outcome']}
    if not isinstance(text,str) or not 200<=len(text)<=100000 or any(not 1<=len(x)<=300 for x in q.values()):
        raise ValueError('Check the report length and fill in all three query fields.')
    if not lock.acquire(blocking=False):raise ValueError('Another review is running. Retry shortly.')
    try:
        return asyncio.run(analyze(text,q))
    finally:
        lock.release()
