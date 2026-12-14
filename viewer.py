"""Loopback viewer for saved comparisons and local literature review."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
import json, re, functools, gzip
from dataset import fetch

def application():
    def read(name):
        return Path(name).read_text(encoding='utf8')
    html=read('app.html')
    for key,page,styles in [
        ('research','research',['research']),
        ('desk','desk',['desk']),
        ('library','index',['library','workspace']),
        ('benchmark','index',['library','workspace']),
        ('atlas','home',['home','atlas'])]:
        css='\n'.join(read('assets/'+s+'.css') for s in ['site',*styles,'panels'])
        css=re.sub(r'\bbody\b','.surface',css).replace(':root',':host')
        panel=f'<template shadowrootmode="open"><style>{css}</style><div class="surface {key}">{read(page+".html")}</div></template>'
        html=html.replace('<!--'+key+'-->',panel)
    return html.encode()

@functools.lru_cache(maxsize=32)
def paper(pmc):
    return fetch('txt_files/PMC'+pmc+'.txt').read_text(encoding='utf8')

def records(name):
    root=Path('results')/name
    path=root/'paired.jsonl'
    if not path.exists():
        compact=root/'trace.json.gz'
        return archived(name) if compact.exists() else []
    stat=path.stat()
    return read_pairs(path,stat.st_mtime_ns,stat.st_size)

@functools.lru_cache(maxsize=3)
def read_pairs(path,modified,size):
    rows=[]
    with path.open(encoding='utf8') as f:
        for line in f:
            if line.endswith('\n'):rows.append(json.loads(line))
    return rows

@functools.lru_cache(maxsize=2)
def archived(name):
    with gzip.open(Path('results')/name/'trace.json.gz','rt',encoding='utf8') as f:
        return json.load(f)

def progress():
    root=Path("results/test/paired.jsonl")
    return sum(l.endswith(b'\n') for l in root.open('rb')) if root.exists() else len(records('test'))

class Handler(BaseHTTPRequestHandler):
    def trusted(self):
        return self.headers.get('Host') in ('localhost:8765','127.0.0.1:8765') and self.headers.get('Origin') in ('http://localhost:8765','http://127.0.0.1:8765')

    def payload(self):
        return json.loads(self.rfile.read(int(self.headers['Content-Length'])))

    def research(self):
        import research
        return research.run(self.payload())

    def send(self,content,mime='application/json'):
        raw=content if isinstance(content,bytes) else json.dumps(content).encode()
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)
    def do_POST(self):
        if self.path not in ('/analyze','/compare','/pdf','/research') or self.headers.get('Content-Type')!=('application/pdf' if self.path=='/pdf' else 'application/json'):
            return self.send_error(400)
        if not self.trusted():
            return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if self.path=='/research':
                if not 0<n<=4_000_000:return self.send_error(413)
                return self.send(self.research())
            if self.path=='/pdf':
                if not 0<n<=12_000_000:return self.send_error(413)
                from live import pdf_text
                try:return self.send(dict(text=pdf_text(self.rfile.read(n))))
                except Exception:return self.send(dict(error='Use an unlocked PDF with selectable text, up to 80 pages and 100,000 characters.'))
            if not 0<n<=500000:return self.send_error(413)
            stream=self.path=='/compare'
            if stream:
                self.send_response(200)
                self.send_header('Content-Type','application/x-ndjson')
                self.send_header('Cache-Control','no-store')
                self.end_headers()
            def emit(event):
                if stream:
                    self.wfile.write(json.dumps(event).encode()+b'\n')
                    self.wfile.flush()
            from live import run
            result=run(self.payload(),emit)
        except BlockingIOError:
            result={'error':'Another comparison is running. Please retry in a moment.'}
        except (KeyError,TypeError,AttributeError,ValueError):
            result={'error':'Check the report length, passage count and three query fields. Try again once any other review finishes.'}
        except Exception:
            result={'error':'Local inference failed. Check the HydraDB and Qwen services and try a shorter report.'}
        if self.path=='/compare' and 'emit' in locals():emit(dict(stage='done',**result))
        else:self.send(result)
    def do_GET(self):
        url=urlsplit(self.path)
        if re.fullmatch(r'/assets/[a-zA-Z0-9-]+\.(woff2|json|css|svg|js)',url.path):
            path=Path(url.path[1:])
            if not path.is_file():return self.send_error(404)
            mime={'.woff2':'font/woff2','.json':'application/json','.css':'text/css','.svg':'image/svg+xml','.js':'text/javascript'}
            return self.send(path.read_bytes(),mime[path.suffix])
        if url.path in ('/','/workspace','/live','/review','/benchmark','/atlas'):
            return self.send(application(),'text/html')
        if url.path=='/collection':
            return self.send([dict(pmc=n,text=paper(n)) for n in ('4893393','5426394','4602159')])
        if url.path=='/sample':
            return self.send(dict(source=paper('4815882'),questions=[
                dict(id=i,query=archived('dev')[i]['query']) for i in (37,41)]))
        if url.path=='/favicon.ico':
            self.send_response(204)
            return self.end_headers()
        if url.path=='/progress':
            return self.send(dict(done=progress(),total=1224))
        name=parse_qs(url.query).get('run',['dev'])[0]
        if name not in ('dev','test'):return self.send_error(404)
        if (Path('results')/(name+'3')/'ablation.json').exists():
            name+='3'
        elif (Path('results')/(name+'2')/'trace.json.gz').exists():
            name+='2'
        root=Path("results")/name
        def stats_for_run():
            path=root/'report.json'
            stats=json.loads(path.read_text()) if path.exists() else {}
            control=root/'ablation.json'
            if control.exists():stats['ablation']=json.loads(control.read_text())
            return stats
        if url.path=='/ledger':
            p=root/'ledger.csv'
            if not p.is_file():return self.send_error(404)
            self.send_response(200)
            self.send_header('Content-Type','text/csv; charset=utf-8')
            self.send_header('Content-Disposition',f'attachment; filename="TrialTrace-{name}.csv"')
            self.end_headers()
            self.wfile.write(p.read_bytes())
            return
        if url.path=='/report':
            return self.send(stats_for_run())
        rows=records(name)
        if url.path=='/cases':
            data=[dict(id=i,q=r['query'],gold=r['gold'],arms={a:{k:v for k,v in arm.items() if k!='docs'} for a,arm in r['arms'].items()}) for i,r in enumerate(rows)]
            stats=stats_for_run()
            return self.send(dict(cases=data,report=stats if stats.get('pairs')==len(rows) else {}))
        if re.fullmatch(r'/case/\d+',url.path):
            index=int(url.path.split('/')[-1])
            if index>=len(rows):return self.send_error(404)
            row=rows[index]
            source=paper(row['query']['PMCID'])
            return self.send(dict(row,source=source))
        self.send_error(404)
if __name__=='__main__':
    ThreadingHTTPServer(('127.0.0.1',8765),Handler).serve_forever()
