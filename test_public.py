import http.client, json, threading, unittest
from unittest.mock import patch
import public_server as app

class PublicTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=app.LimitedServer(('127.0.0.1',0),app.Public)
        cls.server.domain='demo.example'
        cls.server.page=app.hosted_page()
        cls.worker=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.worker.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.worker.join()
        cls.server.server_close()

    def request(self,path,data=None,origin='https://demo.example'):
        c=http.client.HTTPConnection(*self.server.server_address,timeout=3)
        try:
            c.request('GET' if data is None else 'POST',path,json.dumps(data) if data is not None else None,
                      {'Host':'demo.example','Origin':origin,'Content-Type':'application/json'})
            r=c.getresponse()
            return r.status,r.read()
        finally:c.close()

    def test_scope(self):
        self.assertIn(b'data-hosted',self.request('/workspace')[1])
        self.assertEqual(self.request('/data/token')[0],404)
        self.assertEqual(self.request('/pdf',{})[0],404)
        self.assertEqual(self.request('/research',{},'https://elsewhere.example')[0],403)
        self.assertEqual(self.request('/research',{'question':'x'*4096})[0],413)

    @patch('research.run')
    def test_input(self,run):
        for data in ({'ids':['other']},{'texts':['upload']},{'source':'upload'}):
            self.assertIn(b'error',self.request('/research',data)[1])
        run.assert_not_called()
        run.return_value={'ok':True}
        with patch('public_server.paper',return_value='sample'):
            self.assertEqual(self.request('/research',{'ids':[app.PAPERS[0]]})[0],200)
            self.assertEqual(run.call_args.args[0]['texts'],['sample'])
