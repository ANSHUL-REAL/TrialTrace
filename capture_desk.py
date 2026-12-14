"""Capture two actual service traces. Keep paper text out of the bundle."""
import json, urllib.request
from pathlib import Path
base='http://127.0.0.1:8765'
def capture():
    with urllib.request.urlopen(base+'/sample') as response:
        sample=json.load(response)
    cases,source=sample['questions'],sample['source']
    for case in cases:
        body=json.dumps(dict(case['query'],source=source)).encode()
        req=urllib.request.Request(base+'/compare',data=body,headers={'Content-Type':'application/json','Origin':base})
        with urllib.request.urlopen(req,timeout=150) as response:
            events=[json.loads(line) for line in response]
        assert events[-1]['stage']=='done' and 'arms' in events[-1]
        for e in events:
            if e['stage']=='retrieval':e['docs']=[dict(index=d['index']) for d in e['docs']]
            if e['stage']=='prediction':e['arm'].pop('docs')
        for arm in events[-1]['arms'].values():
            for doc in arm['docs']:
                for d in [doc,*doc.get('definitions',[])]:
                    assert d.pop('text')==source[d['start']:d['end']]
        case['events']=events
    Path('docs/desk-traces.json').write_text(json.dumps(cases),encoding='utf8')
if __name__=='__main__':capture()
