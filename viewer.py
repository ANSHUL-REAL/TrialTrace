"""Loopback viewer for saved comparisons and local literature review."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs
from pathlib import Path
import json, re, functools, gzip
from dataset import fetch

@functools.lru_cache(maxsize=32)
def paper(pmc):
    return fetch('txt_files/PMC'+pmc+'.txt').read_text(encoding='utf8')

def records(name):
    root=Path('results')/name
    path=root/'paired.jsonl'
    if not path.exists():
        compact=root/'trace.json.gz'
        return archived(name) if compact.exists() else []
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
        if self.path!='/analyze' or self.headers.get('Content-Type')!='application/json':
            return self.send_error(400)
        if self.headers.get('Host') not in ('localhost:8765','127.0.0.1:8765') or self.headers.get('Origin') not in ('http://localhost:8765','http://127.0.0.1:8765'):
            return self.send_error(403)
        try:
            n=int(self.headers.get('Content-Length','0'))
            if not 0<n<=500000:return self.send_error(413)
            from live import run
            result=run(json.loads(self.rfile.read(n)))
        except (KeyError,TypeError,AttributeError,ValueError):
            result={'error':'Check the report length, passage count and three query fields. Try again once any other review finishes.'}
        except Exception:
            result={'error':'Local inference failed. Check the HydraDB and Qwen services and try a shorter report.'}
        self.send(result)
    def do_GET(self):
        url=urlsplit(self.path)
        if re.fullmatch(r'/assets/[a-zA-Z0-9-]+\.(woff2|json|css|svg|js)',url.path):
            path=Path(url.path[1:])
            if not path.is_file():return self.send_error(404)
            mime={'.woff2':'font/woff2','.json':'application/json','.css':'text/css','.svg':'image/svg+xml','.js':'text/javascript'}
            return self.send(path.read_bytes(),mime[path.suffix])
        if url.path=='/review':
            return self.send(Path('index.html').read_bytes(),'text/html')
        if url.path=='/live':
            return self.send(Path("live.html").read_bytes(),"text/html")
        if url.path=='/favicon.ico':
            self.send_response(204)
            return self.end_headers()
        if url.path=='/':
            return self.send(Path("home.html").read_bytes(),"text/html")
        if url.path=='/progress':
            return self.send(dict(done=progress(),total=1224))
        name=parse_qs(url.query).get('run',['dev'])[0]
        if name not in ('dev','test'):return self.send_error(404)
        root=Path("results")/name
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
            p=root/'report.json'
            return self.send(json.loads(p.read_text()) if p.exists() else {})
        rows=records(name)
        if url.path=='/cases':
            data=[dict(id=i,q=r['query'],gold=r['gold'],arms={a:{k:v for k,v in arm.items() if k!='docs'} for a,arm in r['arms'].items()}) for i,r in enumerate(rows)]
            report=root/'report.json'
            stats=json.loads(report.read_text()) if report.exists() else {}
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
