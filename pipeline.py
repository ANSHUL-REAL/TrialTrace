"""Reusable, source-bound article index. Only plaintext enters this module."""
from dataclasses import dataclass
from hashlib import sha256
from time import perf_counter
import re
from engine import passages, build, traverse
from ranking import PaperIndex

def document_id(text):
    return sha256(text.encode('utf8')).hexdigest()

def local_passages(text):
    ps=passages(text)
    if any(p['section']!='TITLE' for p in ps):
        return ps
    section='TITLE'
    for p in ps:
        m=re.fullmatch(r'\s*(?:\d+[. ]+)?(abstract|introduction|methods|results|findings|discussion|conclusions?|references)\s*:?\s*',p['text'],re.I)
        if m:
            heading=m[1].upper()
            section='ABSTRACT' if heading=='ABSTRACT' else 'BODY.'+heading
        p['section']=section
    return ps

def check_graph(ps,graph):
    for key,items in graph.items():
        for i in items:
            if not 0<=i<len(ps):
                raise ValueError("HydraDB returned an unknown passage")
            if key.startswith('section:') and ps[i]['section']!=key[8:]:
                raise ValueError("Source and graph section mismatch")
    if set().union(*graph.values())!=set(range(len(ps))):
        raise ValueError("HydraDB graph is incomplete")

def check_docs(text,docs):
    if not 1<=len(docs)<=3:raise ValueError("Invalid evidence count")
    if len(set(d['index'] for d in docs))!=len(docs):raise ValueError("Repeated evidence")
    for d in docs:
        if not 0<=d['start']<d['end']<=len(text) or text[d['start']:d['end']]!=d['text']:
            raise ValueError("Passage is not an exact source slice")

@dataclass(frozen=True)
class SourceIndex:
    digest:str
    text:str
    ranker:PaperIndex
    anchors:int
    seconds:float

    @classmethod
    async def create(cls,text,db,*,source=None):
        t=perf_counter()
        ps=passages(text) if source else local_passages(text)
        if not 1<=len(ps)<=600:
            raise ValueError('Report outside 1–600 passage limit')
        digest=document_id(text)
        # Official PMC IDs refer to immutable documents pinned in dataset.REV.
        namespace=await build(db,source or 'local2'+digest,ps)
        adjacency=await traverse(db,namespace)
        check_graph(ps,adjacency)
        ranker=PaperIndex(ps,adjacency)
        return cls(digest,text,ranker,len(adjacency),perf_counter()-t)

    def retrieve(self,q):
        docs=self.ranker.retrieve(q)
        check_docs(self.text,docs)
        return docs

def context(docs):
    return '\n'.join(d['section']+' '+d['text'] for d in docs)
