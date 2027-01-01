import copy
import io
import json
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs

from PIL import Image
from snapwifi import SnapWifi, ProtocolError, ROUTES, main

IDLE = {"toolHead": "TOOLHEAD_LASER_2", "status": "IDLE",
        "printStatus": "Idle", "homed": True, "laserCamera": True,
        "laserPower": 0, "laser10WErrorState": 0, "isEnclosureDoorOpen": False,
        "x": 80, "y": 90, "z": 150, "offsetX": 0, "offsetY": 0, "offsetZ": 0}

def jpeg():
    b = io.BytesIO()
    Image.new("RGB", (80, 60), "gray").save(b, format="JPEG")
    return b.getvalue()

class Mock:
    def __init__(self):
        self.calls = []
        self.pings = 0
        self.pending = 1
        self.connected = True
        self.frames = jpeg()
        self.status = copy.deepcopy(IDLE)
        self.moving_after = False
        self.moving_before = False
        self.before_status_reads = 0
        self.redirect = False
        self.delay_photo = 0
        self.connect_code = 200
        self.ping_code = 200
        self.photo_code = 200
        outer = self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def do_GET(self): self.handle_request()
            def do_POST(self): self.handle_request()
            def handle_request(self):
                u = urlsplit(self.path)
                outer.calls.append((self.command, u.path))
                token = parse_qs(u.query).get("token")
                code, payload = 200, b""
                if u.path == "/api/v1/connect":
                    code = outer.connect_code
                    payload = {"token": "test-secret", "headType": 5, "hasEnclosure": True}
                elif token != ["test-secret"]:
                    code = 401
                elif u.path == "/api/v1/ping":
                    outer.pings += 1
                    code = 204 if outer.pings <= outer.pending else outer.ping_code
                elif u.path == "/api/v1/status":
                    payload = dict(outer.status)
                    outer.before_status_reads += 1
                    if outer.moving_before and outer.before_status_reads >= 2:
                        payload["x"] += 1
                    if outer.moving_after and ("POST","/api/v1/camera_take_photo") in outer.calls:
                        payload["x"] += 1
                elif u.path == "/api/v1/module_info":
                    payload = {"moduleInfo": []}
                elif u.path == "/api/request_10w_laser_camera_calibration":
                    code = 204
                elif u.path == "/api/v1/camera_take_photo":
                    if outer.delay_photo:
                        time.sleep(outer.delay_photo)
                    code = outer.photo_code
                    payload = outer.frames
                    if outer.redirect:
                        code = 302
                elif u.path == "/api/v1/disconnect":
                    pass
                else:
                    code = 404
                body = json.dumps(payload).encode() if isinstance(payload, dict) else payload
                self.send_response(code)
                if code == 302:
                    self.send_header("Location", "/api/v1/execute_code")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                try:
                    self.wfile.write(body)
                except (BrokenPipeError, ConnectionResetError):
                    pass
        self.http = ThreadingHTTPServer(("127.0.0.1",0),Handler)
        self.thread = threading.Thread(target=self.http.serve_forever, kwargs={"poll_interval":.01},daemon=True)
        self.thread.start()
    def close(self):
        self.http.shutdown(); self.http.server_close(); self.thread.join()
    def client(self, **kw):
        return SnapWifi("127.0.0.1",port=self.http.server_port, **kw)

class Tests(unittest.TestCase):
    def setUp(self):
        self.m = Mock()
    def tearDown(self):
        self.m.close()
    def session(self):
        c=self.m.client()
        info=c.connect()
        self.assertNotIn("token",info)
        c.wait_approval(seconds=2,poll=.01)
        return c
    def assert_no_photo(self):
        self.assertNotIn(("POST","/api/v1/camera_take_photo"),self.m.calls)
    def test_stationary_capture_and_release(self):
        c=self.session()
        d=c.diagnostics()
        self.assertEqual(d["calibration"]["http_status"],204)
        data, meta=c.capture(operator_confirmed=True,settle=0)
        self.assertEqual(data,self.m.frames)
        self.assertEqual(meta["image"]["width"],80)
        self.assertFalse(meta["metrology_qualified"])
        c.disconnect()
        self.assertEqual(self.m.calls.count(("POST","/api/v1/camera_take_photo")),1)
        self.assertEqual(self.m.calls[-1],("POST","/api/v1/disconnect"))
        self.assertNotIn("test-secret",json.dumps(meta))
        self.assertTrue(all((method,path) in [(x[0],x[1]) for x in ROUTES.values()] for method,path in self.m.calls))
    def test_unapproved_does_not_capture(self):
        c=self.m.client(); c.connect()
        with self.assertRaises(ProtocolError): c.capture(operator_confirmed=True)
        self.assert_no_photo()
    def test_pending_expires(self):
        self.m.pending=999
        c=self.m.client(); c.connect()
        with self.assertRaises(ProtocolError): c.wait_approval(seconds=.04,poll=.01)
        self.assert_no_photo()
    def test_session_conflict(self):
        self.m.connect_code=403
        c=self.m.client()
        with self.assertRaises(ProtocolError): c.connect()
        self.assertEqual(len(self.m.calls),1)
    def test_approval_denial(self):
        self.m.pending=0; self.m.ping_code=401
        c=self.m.client(); c.connect()
        with self.assertRaises(ProtocolError): c.wait_approval(seconds=1,poll=0)
        self.assert_no_photo()
    def test_no_physical_confirmation(self):
        c=self.session()
        with self.assertRaises(ProtocolError): c.capture(operator_confirmed=False)
        self.assert_no_photo()
    def test_wrong_head(self):
        self.m.status["toolHead"]="TOOLHEAD_CNC_1"
        c=self.session()
        with self.assertRaises(ProtocolError): c.capture(operator_confirmed=True)
        self.assert_no_photo()
    def test_unsafe_status(self):
        c=self.session()
        for key,value in (("laserPower",1),("status","RUNNING"),("homed",False),
                          ("isEnclosureDoorOpen",True),("laserCamera",False),("laser10WErrorState",1),
                          ("x",None),("offsetZ","0")):
            with self.subTest(key=key):
                self.m.status=dict(IDLE); self.m.status[key]=value
                with self.assertRaises(ProtocolError): c.capture(operator_confirmed=True,settle=0)
        self.assert_no_photo()
    def test_unknown_door(self):
        del self.m.status["isEnclosureDoorOpen"]
        c=self.session()
        with self.assertRaises(ProtocolError): c.capture(operator_confirmed=True)
        self.assert_no_photo()
    def test_changes_before_capture(self):
        self.m.moving_before=True
        c=self.session()
        with self.assertRaises(ProtocolError): c.capture(operator_confirmed=True,settle=0)
        self.assert_no_photo()
    def test_changes_after_capture(self):
        self.m.moving_after=True
        c=self.session()
        with self.assertRaises(ProtocolError): c.capture(operator_confirmed=True,settle=0)
        self.assertTrue(c.ambiguous)
        self.assertEqual(self.m.calls.count(("POST","/api/v1/camera_take_photo")),1)
    def test_invalid_photo_blocks_followup(self):
        self.m.frames=b"<html>not a photo</html>"
        c=self.session()
        with self.assertRaises(ProtocolError): c.capture(operator_confirmed=True,settle=0)
        with self.assertRaises(ProtocolError): c.status()
        self.assertEqual(self.m.calls.count(("POST","/api/v1/camera_take_photo")),1)
    def test_redirect_not_followed(self):
        self.m.redirect=True
        c=self.session()
        with self.assertRaises(ProtocolError): c.capture(operator_confirmed=True,settle=0)
        self.assertNotIn(("GET","/api/v1/execute_code"), self.m.calls)
    def test_timeout_no_retry(self):
        self.m.delay_photo=1.3
        c=self.m.client(photo_timeout=1); c.connect(); c.wait_approval(seconds=2,poll=.01)
        with self.assertRaises(ProtocolError): c.capture(operator_confirmed=True,settle=0)
        with self.assertRaises(ProtocolError): c.capture(operator_confirmed=True,settle=0)
        c.disconnect()
        self.assertEqual(self.m.calls.count(("POST","/api/v1/camera_take_photo")),1)
        self.assertNotIn(("POST","/api/v1/disconnect"), self.m.calls)
    def test_host_allowlist(self):
        for host in ["example.com","8.8.8.8","http://192.168.1.2","192.168.1.2:8080"]:
            with self.subTest(host=host):
                with self.assertRaises(ProtocolError): SnapWifi(host)
    def test_no_movement_capability(self):
        self.assertFalse(any("execute" in path or "request_capture_photo" in path or "Thickness" in path
                         for _,path,_ in ROUTES.values()))
    def test_cli_evidence(self):
        with tempfile.TemporaryDirectory() as root:
            out=Path(root)/"new"
            factory=lambda host,**kw: self.m.client(**kw)
            with patch("snapwifi.SnapWifi",side_effect=factory), patch("builtins.input",return_value="CAPTURE"):
                self.assertEqual(main(["127.0.0.1","capture","--out",str(out)]),0)
            ev=(out/"evidence.json").read_text()
            self.assertNotIn("test-secret",ev)
            self.assertTrue((out/"capture.jpg").exists())
            self.assertEqual(json.loads(ev)["session_release"],"confirmed")
if __name__=="__main__":
    unittest.main()
