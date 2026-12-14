"""Local paper comparison, with real stage events and one warm document."""
import asyncio, threading, time, re
from functools import lru_cache
import numpy as np
from engine import Encoder,connect
from evaluate import answer
from pipeline import SourceIndex,document_id,check_docs,context

lock=threading.Lock()
_last=None

@lru_cache(maxsize=1)
def encoder():
    return Encoder()

def emit_nothing(event):pass

async def analyze(text,q,emit=emit_nothing):
    global _last
    start=time.perf_counter()
    key=document_id(text)
    cached=_last is not None and _last[0].digest==key
    emit(dict(stage='source',chars=len(text),digest=key,cached=cached))
    if cached:
        src,vec=_last
    else:
        db=connect()
        try:
            src=await SourceIndex.create(text,db)
        finally:
            await db.close()
    ps=src.ranker.ps
    emit(dict(stage='graph',passages=len(ps),anchors=src.anchors,seconds=0 if cached else src.seconds))
    enc=encoder()
    if not cached:
        vec=enc([p['section']+' '+p['text'] for p in ps])
        _last=(src,vec)
    index_time=time.perf_counter()-start
    emit(dict(stage='index',index_s=index_time,dimensions=vec.shape[1]))
    arms={}
    for method in ('graph','vector'):
        t=time.perf_counter()
        if method=='graph':
            docs=src.retrieve(q)
        else:
            query=' '.join(q[k] for k in ['Intervention','Comparator','Outcome'])
            scores=vec@enc([query])[0]
            docs=[dict(**ps[i],index=int(i),path=[]) for i in np.argsort(-scores)[:3]]
            check_docs(text,docs)
        retrieval=time.perf_counter()-t
        for d in docs:
            d['links']=d['path']
            d['definitions']=[]
            for path in d['path']:
                match=re.match(r'passage (\d+) -> (\S+) -> ',path)
                if match and int(match[1])!=d['index']:
                    i=int(match[1])
                    d['definitions'].append(dict(index=i,term=match[2],**ps[i]))
        emit(dict(stage='retrieval',method=method,docs=docs,seconds=retrieval))
        t=time.perf_counter()
        pred,tokens=answer(q,context(docs))
        generation=time.perf_counter()-t
        arms[method]=dict(pred=pred,docs=docs,seconds=generation+retrieval,
                          retrieval=retrieval,generation=generation,tokens=tokens,api_usd=0)
        emit(dict(stage='prediction',method=method,arm=arms[method]))
    return dict(arms=arms,passages=len(ps),anchors=src.anchors,elapsed=time.perf_counter()-start,
                digest=key,index_s=index_time,cached=cached)

def run(payload,emit=emit_nothing):
    text=payload['source']
    q={k:payload[k].strip() for k in ['Intervention','Comparator','Outcome']}
    if not isinstance(text,str) or not 200<=len(text)<=100000 or any(not 1<=len(x)<=300 for x in q.values()):
        raise ValueError('Invalid report or query fields')
    if not lock.acquire(blocking=False):raise BlockingIOError('Another review is running')
    try:
        return asyncio.run(analyze(text,q,emit))
    finally:
        lock.release()

def pdf_text(raw):
    from pypdf import PdfReader
    from io import BytesIO
    pdf=PdfReader(BytesIO(raw))
    if pdf.is_encrypted or len(pdf.pages)>80:
        raise ValueError('Upload an unlocked text PDF with at most 80 pages.')
    parts=[]
    for i,page in enumerate(pdf.pages,1):
        content_stream=page.get_contents()
        if content_stream is None:continue
        if len(content_stream.get_data())>8_000_000:raise ValueError('Page too complex')
        content=page.extract_text() or ''
        content=re.sub(r'(?<=[a-z,])\n(?=[a-z])',' ',content)
        if content.strip():parts.append('Page '+str(i)+'\n'+content.strip())
        if sum(map(len,parts))>100000:raise ValueError('Article too long')
    text='\n\n'.join(parts)
    if len(text)<200:raise ValueError('No selectable text')
    return text
