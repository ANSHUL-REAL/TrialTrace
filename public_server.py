"""Serve only the published demo studies through a dedicated HTTPS tunnel."""
import gzip, json, re, sys, threading, time
from collections import deque
from urllib.parse import urlsplit
from viewer import Handler, ThreadingHTTPServer, application, paper, archived

PAPERS=('4893393','5426394','4602159')
PAGES='https://anshul-real.github.io'
indices={}
window=deque()
guard=threading.Lock()

def warmup():
    """Build reusable state. No predictions or parsed fields are served from cache."""
    import research, live
    research.run(dict(texts=[paper(n) for n in PAPERS],
                      fields=dict(zip(research.FIELDS,['lidocaine','placebo','pain']))),indices=indices)
    live.run(dict(archived('dev')[37]['query'],source=paper('4815882')))

class LimitedServer(ThreadingHTTPServer):
    slots=threading.BoundedSemaphore(16)
    def process_request(self,request,address):
        if not self.slots.acquire(False):
            return self.shutdown_request(request)
        try:super().process_request(request,address)
        except Exception:
            self.slots.release()
            raise

    def process_request_thread(self,request,address):
        try:super().process_request_thread(request,address)
        finally:self.slots.release()

def hosted_page():
    page=application().decode().replace('<html lang','<html data-hosted lang')
    page=page.replace('<button id="upload"','<button hidden style="display:none" id="upload"')
    page=page.replace('<button id="add"','<button hidden style="display:none" id="add"')
    page=page.replace('Public papers only. Up to 8 per comparison. This browser saves projects. The local server processes selected texts and stores graph links.',
        'Live demo · Three public trials. Questions go to the demo server. Keep personal information out of queries. Reports stay in this browser.')
    return page.replace('Research use only · Local inference','Public demo · Research only · No personal data').encode()

class Public(Handler):
    timeout=15
    server_version='TrialTrace'
    sys_version=''
    def log_message(self,*args):pass

    def trusted(self):
        return self.headers.get('Host')==self.server.domain and self.headers.get('Origin') in (PAGES,'https://'+self.server.domain)

    def do_OPTIONS(self):
        if not self.trusted() or self.path not in ('/research','/compare'):
            return self.send_error(403)
        self.send_response(204)
        self.send_header('Access-Control-Allow-Methods','POST')
        self.send_header('Access-Control-Allow-Headers','Content-Type')
        self.send_header('Access-Control-Max-Age','600')
        self.end_headers()

    def do_POST(self):
        if not self.trusted():return self.send_error(403)
        if self.path not in ('/research','/compare'):return self.send_error(404)
        length=self.headers.get('Content-Length','')
        if self.headers.get('Transfer-Encoding') or not re.fullmatch('[0-9]{1,4}',length) or not 0<int(length)<=4096:
            return self.send_error(413)
        with guard:
            now=time.monotonic()
            while window and now-window[0]>60:window.popleft()
            if len(window)>=30:return self.send_error(429)
            window.append(now)
        super().do_POST()

    def payload(self):
        data=super().payload()
        if not isinstance(data,dict) or 'source' in data or 'texts' in data:raise ValueError()
        if self.path=='/compare':data['source']=paper('4815882')
        elif data.get('action')!='parse':
            ids=data['ids']
            if not isinstance(ids,list) or not 1<=len(ids)<=3 or any(n not in PAPERS for n in ids):raise ValueError()
            data['texts']=[paper(n) for n in ids]
        return data

    def research(self):
        import research
        return research.run(self.payload(),indices=indices)

    def do_GET(self):
        if self.headers.get('Host')!=self.server.domain:return self.send_error(403)
        try:path=urlsplit(self.path).path
        except ValueError:return self.send_error(400)
        if not re.fullmatch(r'/(workspace|live|review|benchmark|atlas|sample|collection|progress|ledger|report|cases|case/[0-9]{1,4}|favicon\.ico|assets/[a-zA-Z0-9-]+\.(woff2|json|css|svg|js))?',path):
            return self.send_error(404)
        if path in ('/','/workspace','/live','/review','/benchmark','/atlas'):
            return self.send(self.server.page,'text/html')
        super().do_GET()

    def send(self,content,mime='application/json'):
        raw=content if isinstance(content,bytes) else json.dumps(content,separators=(',',':')).encode()
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        if len(raw)>1024 and mime!='font/woff2' and 'gzip' in self.headers.get('Accept-Encoding',''):
            raw=gzip.compress(raw,compresslevel=2)
            self.send_header('Content-Encoding','gzip')
        self.send_header('Vary','Accept-Encoding')
        self.send_header('Cache-Control','public, max-age=120' if self.command=='GET' else 'no-store')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def end_headers(self):
        if self.headers.get('Origin')==PAGES:
            self.send_header('Access-Control-Allow-Origin',PAGES)
            self.send_header('Vary','Origin')
        self.send_header('Referrer-Policy','no-referrer')
        self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        super().end_headers()

if __name__=='__main__':
    domain=sys.argv[1]
    if not re.fullmatch(r'[a-z0-9.-]+',domain):raise ValueError('Expected public hostname')
    warmup()
    with LimitedServer(('127.0.0.1',8766),Public) as server:
        server.domain=domain
        server.page=hosted_page()
        server.serve_forever()
