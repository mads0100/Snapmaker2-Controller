"""Loopback-only SnapCal simulation dashboard."""
import argparse
import json
import secrets
import tempfile
import threading
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import numpy as np
from snapbench import run
from swaps import trials
from adaptive import previews
from guided import Guide
from snapwifi import ProtocolError


def campaign(seed, missing):
    if type(seed) is not int or not 0 <= seed <= 999999 or type(missing) is not bool:
        raise ValueError("Invalid scenario")
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)/"run"
        summary = run(root, seed, missing)
        homes = []
        for i in range(1,4):
            data = json.loads((root/f"home-{i}/report.json").read_text())
            model = data["candidate"]
            for r in data["accepted"]:
                predicted = np.array(model["forward_linear"]) @ r["command_xy"] + model["forward_translation_mm"]
                r["residual"] = (r["observed_xy"] - predicted).tolist()
            homes.append(data)
        return dict(paths=previews(seed, missing), swaps=trials(seed), summary=summary, homes=homes, surface=json.loads((root/"surface.json").read_text()))


class Handler(BaseHTTPRequestHandler):
    def reply(self, code, data, mime="application/json"):
        self.send_response(code)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.send_header("Content-Length",str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        if self.path != "/" or self.headers.get("Host") != self.server.host:
            return self.reply(404,b"{}")
        page = Path(__file__).with_name("dashboard.html").read_text(encoding="utf8")
        self.reply(200,page.replace("__KEY__",self.server.key).encode(),"text/html")

    def do_POST(self):
        if (self.path not in ("/simulate","/inspect","/guide","/progress","/cancel") or self.headers.get("Host") != self.server.host or
                self.headers.get("X-SnapCal") != self.server.key):
            return self.reply(403,b"{}")
        if self.path in ("/progress","/cancel"):
            if self.path=="/cancel":
                self.server.guide.cancel.set()
            return self.reply(200,json.dumps({"progress":self.server.guide.progress}).encode())
        if not self.server.lock.acquire(False):
            return self.reply(409,b"{}")
        try:
            length = int(self.headers.get("Content-Length","0"))
            if not 0 < length <= (16384 if self.path=="/guide" else 128):
                raise ValueError()
            self.connection.settimeout(5)
            inputs = json.loads(self.rfile.read(length))
            if self.path == "/guide":
                result = self.server.guide.run(inputs)
            elif self.path == "/inspect":
                from inspection import inspect
                result = inspect(inputs["seed"],inputs["tool"],inputs["scene"],inputs["tir"])
            else:
                result = campaign(inputs["seed"], inputs["missing"])
            self.reply(200,json.dumps(result,allow_nan=False).encode())
        except OSError:
            self.reply(500,b'{}')
        except (ValueError,KeyError,TypeError,ProtocolError):
            self.reply(400,b"{}")
        finally:
            self.server.lock.release()


def server(port=0):
    http = ThreadingHTTPServer(("127.0.0.1",port),Handler)
    http.host = f"127.0.0.1:{http.server_port}"
    http.key = secrets.token_hex(16)
    http.lock = threading.Lock()
    http.guide = Guide(Path.home()/"SnapCal-results")
    return http


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--no-browser",action="store_true")
    parser.add_argument("--guide",action="store_true")
    args = parser.parse_args()
    with server() as http:
        url = "http://"+http.host+"/" + ("#guide" if args.guide else "")
        print(url,flush=True)
        if not args.no_browser:
            webbrowser.open(url)
        try:
            http.serve_forever()
        except KeyboardInterrupt:
            pass
