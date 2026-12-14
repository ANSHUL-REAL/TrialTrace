"""Paper-local retrieval over the passage graph. No prompts or annotations at index time."""
import math
import re
from collections import Counter, defaultdict

STOP=set("a an the was and it on or by to in of both from for vs no group groups treatment treated receiving receive received intervention participants patient patients study subjects trial compared comparison placebo versus at with between after before change level levels during mean score scores total baseline other control as per rate who number were".split())
TERM=re.compile(r"[a-z]+|\d+(?:\.\d+)?")
ABBR=re.compile(r'\(([A-Z][A-Z0-9-]{1,10})\)')
SIGNAL=re.compile(r"significan|higher|lower|decreas|increas|differ|improv|reduc|greater|similar|fewer|longer|shorter|compar(?:ed|able)|respectively|no effect|equivalent",re.I)
STAT=re.compile(r'\bp\s*(?:value\s*)?[<>=≤≥]|confidence interval|\bCI\b|[0-9]%|[0-9]\s*±',re.I)

def tokens(text):
    return {s[:-1] if len(s)>4 and s.endswith('s') and not s.endswith('ss') else s
            for s in TERM.findall(text.casefold()) if s not in STOP and len(s)>1}

def weight(heading):
    h=heading.upper()
    if re.search(r'^BODY\.(RESULT|FINDING|R\b|OUTCOME)',h):return 1.30
    if 'RESULT' in h or 'FINDING' in h:return 1.12
    if h.startswith('ABSTRACT'):return .83
    if 'DISCUSS' in h or 'CONCLU' in h:return .35
    if 'TABLE' in h:return .75
    return -.18

class PaperIndex:
    def __init__(self,ps,graph):
        self.ps=ps
        self.members=defaultdict(set)
        self.headings={}
        self.terms=[tokens(p['text']) for p in ps]
        self.freq=Counter(t for terms in self.terms for t in terms)
        self.defs=[]
        self.entities=defaultdict(set)
        for key,ids in sorted(graph.items()):
            kind,name=key.split(':',1)
            if kind=='section':
                for i in ids:self.headings[i]=name
            elif kind=='entity':
                for atom in tokens(name):
                    self.entities[atom].update(ids)
            elif kind=='arm':
                for i in ids:self.members[i].add(name)
        if set(self.headings)!=set(range(len(ps))):
            raise ValueError('Missing passage to section links in HydraDB')
        for i,p in enumerate(ps):
            for match in ABBR.finditer(p['text']):
                short=match[1].lower()
                if short not in self.entities:continue
                left=re.findall(r'[A-Za-z0-9]+',p['text'][:match.start()])
                # Match acronym letters backwards against initial letters of the long form.
                letters=re.sub('[^a-z0-9]','',short)
                words=left[-min(14,2*len(letters)+2):]
                j=len(letters)-1
                for k in reversed(range(len(words))):
                    if words[k][0].lower()==letters[j]:j-=1
                    if j<0:
                        form=tokens(' '.join(words[k:]))
                        if form:self.defs.append((i,form,short))
                        break
        self.signal=[min(2,len(SIGNAL.findall(p['text'])))*.19+
                     min(2,len(STAT.findall(p['text'])))*.20+
                     .10*bool(re.search(r'\d',p['text'])) for p in ps]

    def rank(self,q,links=True):
        n=len(self.ps)
        paths=[[] for _ in self.ps]
        bonus=[0.]*n
        outcome=tokens(q['Outcome'])
        groups=[tokens(q[x]) for x in ('Intervention','Comparator')]
        arms=set(re.findall(r'\b(?:group|arm)\s+([a-z0-9]{1,5})\b',
                             (q['Intervention']+' '+q['Comparator']).lower()))
        def idf(t):
            return math.log(1+(n+.5)/(self.freq[t]+.5))
        def match(query,terms):
            denom=sum(idf(t) for t in sorted(query) if self.freq[t])
            return sum(idf(t) for t in sorted(query & terms) if self.freq[t])/max(denom,.1)
        if links:
            for src,long,short in self.defs:
                related=long & outcome
                if short in outcome or related and len(related)>=.6*min(len(outcome),len(long)):
                    for i in self.entities[short]:
                        bonus[i]=max(bonus[i],1.65 if not self.terms[i]&outcome else .15)
                        paths[i].append(f'passage {src} -> {short.upper()} -> {i}')
            for key in sorted(outcome):
                for i in self.entities.get(key,()):
                    paths[i].append(f'entity:{key} -> {i}')
                    bonus[i]+=.08
        scores=[]
        for i,terms in enumerate(self.terms):
            head=self.headings[i]
            paths[i].append("section:"+head)
            score=weight(head)+self.signal[i]+bonus[i]
            score+=2.25*match(outcome,terms)+.42*match(outcome,tokens(head))
            score+=.43*sum(match(g,terms) for g in groups)
            if links:
                for arm in sorted(arms & self.members[i]):
                    score+=.21
                    paths[i].append('arm:'+arm)
            scores.append(score)
        return scores,paths

    def retrieve(self,q,links=True):
        scores,paths=self.rank(q,links)
        top=sorted(range(len(scores)),key=lambda i:(-scores[i],i))[:3]
        return [dict(**self.ps[i],index=i,path=paths[i]) for i in top]
