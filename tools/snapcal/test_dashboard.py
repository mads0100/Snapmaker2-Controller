import json
import threading
import unittest
from http.client import HTTPConnection
from dashboard import server


class Dashboard(unittest.TestCase):
    def setUp(self):
        self.http = server()
        threading.Thread(target=self.http.serve_forever,daemon=True).start()

    def tearDown(self):
        self.http.shutdown()
        self.http.server_close()

    def test_browser_contract(self):
        def request(method, path, body=None, key=""):
            conn = HTTPConnection(self.http.host,timeout=15)
            conn.request(method,path,body,{"X-SnapCal":key})
            response=conn.getresponse()
            content=response.read()
            conn.close()
            return response.status,content
        status,page=request("GET","/")
        self.assertEqual(status,200)
        self.assertIn(self.http.key.encode(),page)
        self.assertEqual(request("POST","/simulate","{}")[0],403)
        self.assertEqual(request("POST","/simulate","{}",self.http.key)[0],400)
        for missing in (True,False):
            status,body=request("POST","/simulate",json.dumps(dict(seed=42,missing=missing)),self.http.key)
            self.assertEqual(status,200)
            result=json.loads(body)
            self.assertEqual(result["summary"]["blocked_cells"],4 if missing else 0)
            self.assertEqual(len(result["homes"]),3)
            self.assertEqual(len(result["surface"]["samples"]),441)
            self.assertEqual(len(result["homes"][0]["accepted"][0]["residual"]),2)
