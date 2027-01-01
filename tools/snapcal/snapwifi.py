"""SnapCal first-contact client: explicit LAN host, approval, stationary photos only."""
import argparse
import hashlib
import http.client
import io
import ipaddress
import json
import math
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlencode

from PIL import Image

# Fixed capability allowlist. No arbitrary paths, G-code, motion, height or laser
# commands; even GET requests are unsafe if they target a move-and-capture route.
ROUTES = {
    "connect": ("POST", "/api/v1/connect", False),
    "ping": ("GET", "/api/v1/ping", True),
    "status": ("GET", "/api/v1/status", True),
    "modules": ("GET", "/api/v1/module_info", True),
    "calibration": ("GET", "/api/request_10w_laser_camera_calibration", True),
    "photo": ("POST", "/api/v1/camera_take_photo", True),
    "disconnect": ("POST", "/api/v1/disconnect", True),
}
NETWORKS = [ipaddress.ip_network(n) for n in
            ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "127.0.0.0/8")]
MAX_JSON = 512 * 1024
MAX_PHOTO = 16 * 1024 * 1024
MAX_PIXELS = 30_000_000
POSITION_FIELDS = ("x", "y", "z", "offsetX", "offsetY", "offsetZ")


class ProtocolError(Exception):
    pass


def utc():
    return datetime.now(timezone.utc).isoformat()


def numeric(v):
    return isinstance(v, (float, int)) and not isinstance(v, bool) and math.isfinite(v)


def decode_json(body):
    try:
        result = json.loads(body, parse_constant=lambda _: (_ for _ in ()).throw(ValueError("nonfinite JSON")))
        if not isinstance(result, dict):
            raise ValueError()
        return result
    except (UnicodeError, ValueError) as exc:
        raise ProtocolError("Expected a JSON object") from exc


def check_status(s):
    """Conservative screen telemetry checks, NOT physical safety certification."""
    conditions = (
        (s.get("toolHead") == "TOOLHEAD_LASER_2", "expected stock 10W head"),
        (s.get("status") == "IDLE" and s.get("printStatus") in ("Idle", "Complete"), "expected idle"),
        (s.get("homed") is True, "expected homed"),
        (s.get("laserCamera") is True, "camera disconnected or unknown"),
        (numeric(s.get("laserPower")) and s["laserPower"] == 0, "laser power nonzero or unknown"),
        (numeric(s.get("laser10WErrorState")) and s["laser10WErrorState"] == 0, "10W fault or unknown"),
        (s.get("isEnclosureDoorOpen") is False, "enclosure door open or unavailable"),
        (s.get("isEmergencyStopped", False) is False, "emergency stop asserted or unknown value"),
        (all(numeric(s.get(k)) for k in POSITION_FIELDS), "position/offset missing or invalid"),
        ("b" not in s or numeric(s["b"]), "rotary position invalid"),
    )
    for ok, reason in conditions:
        if not ok:
            raise ProtocolError("Capture blocked: " + reason)


def same_position(a, b):
    # Exact agreement required at the precision of screen-reported values.
    return all(a[k] == b[k] for k in POSITION_FIELDS) and a.get("b") == b.get("b")


def jpeg_info(data):
    try:
        with Image.open(io.BytesIO(data)) as im:
            if im.format != "JPEG" or min(im.size) < 16 or im.width * im.height > MAX_PIXELS:
                raise ValueError()
            dims = im.size
            im.verify()
        with Image.open(io.BytesIO(data)) as im:
            im.load()
        return dict(width=dims[0], height=dims[1], format="JPEG", bytes=len(data),
                    sha256=hashlib.sha256(data).hexdigest())
    except (OSError, ValueError, Image.DecompressionBombError) as exc:
        raise ProtocolError("Invalid or unsupported camera JPEG") from exc


class SnapWifi:
    def __init__(self, host, *, port=8080, timeout=10, photo_timeout=30):
        try:
            ip = ipaddress.IPv4Address(host)
            if not any(ip in net for net in NETWORKS):
                raise ValueError()
        except ValueError as exc:
            raise ProtocolError("Use an explicit private IPv4 address, not a URL or hostname") from exc
        if not (1 <= timeout <= 60 and 1 <= photo_timeout <= 120):
            raise ProtocolError("Timeout out of range")
        self.host, self.port = str(ip), port
        self.timeout, self.photo_timeout = timeout, photo_timeout
        self.token = None
        self.approved = False
        self.ambiguous = False

    def _request(self, op, accepted=(200,)):
        if self.ambiguous:
            raise ProtocolError("Previous operation uncertain; no further requests. Inspect machine locally.")
        method, path, needs_token = ROUTES[op]
        if needs_token:
            if not self.token:
                raise ProtocolError("No session token")
            if op != "ping" and not self.approved:
                raise ProtocolError("Touchscreen approval required")
            path += "?" + urlencode({"token": self.token})
        timeout = self.photo_timeout if op == "photo" else self.timeout
        conn = http.client.HTTPConnection(self.host, self.port, timeout=timeout)
        try:
            conn.request(method, path, body=b"" if method == "POST" else None,
                         headers={"Connection": "close", "Cache-Control": "no-cache",
                                  "Accept": "image/jpeg" if op == "photo" else "application/json"})
            response = conn.getresponse()
            if response.status not in accepted:
                if method == "POST":
                    self.ambiguous = True
                raise ProtocolError(f"{op}: HTTP {response.status}; no automatic retry")
            max_len = MAX_PHOTO if op == "photo" else MAX_JSON
            raw_length = response.getheader("Content-Length")
            if raw_length is not None and (not raw_length.isdigit() or int(raw_length) > max_len):
                raise ProtocolError(f"{op}: invalid/oversized response")
            data = response.read(max_len + 1)
            if len(data) > max_len:
                raise ProtocolError(f"{op}: oversized response")
            return response.status, data
        except KeyboardInterrupt:
            if method == "POST":
                self.ambiguous = True
            raise
        except (OSError, http.client.HTTPException, ProtocolError, ValueError) as exc:
            if method == "POST":
                self.ambiguous = True
            if isinstance(exc, ProtocolError):
                raise
            # Exception strings from HTTP libraries may contain session-bearing paths.
            raise ProtocolError(f"{op}: transport failure ({type(exc).__name__}); no retry") from None
        finally:
            conn.close()

    def connect(self):
        if self.token:
            raise ProtocolError("Already connected")
        try:
            _, body = self._request("connect")
            info = decode_json(body)
            token = info.get("token")
            if not isinstance(token, str) or not token or len(token) > 1024:
                raise ProtocolError("Connection response missing valid token")
        except (ProtocolError, KeyboardInterrupt):
            self.ambiguous = True
            raise
        self.token = token
        # Never return the token to logs or evidence.
        return {k: info[k] for k in ("series", "headType", "hasEnclosure", "readonly") if k in info}

    def wait_approval(self, *, seconds=60, poll=1):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            code, _ = self._request("ping", (200, 204))
            if code == 200:
                self.approved = True
                return
            time.sleep(min(poll, max(0, deadline-time.monotonic())))
        raise ProtocolError("Approval not received; inspect/clear pending session on touchscreen")

    def status(self):
        return decode_json(self._request("status")[1])

    def diagnostics(self):
        result = {"status": self.status()}
        for operation in ("modules", "calibration"):
            try:
                code, data = self._request(operation, (200, 204, 404))
                result[operation] = {"http_status": code,
                                     "data": decode_json(data) if code == 200 else None}
            except ProtocolError as exc:
                result[operation] = {"error": str(exc)}
        return result

    def capture(self, *, operator_confirmed, settle=1):
        if not operator_confirmed:
            raise ProtocolError("Physical operator confirmation required")
        a = self.status()
        check_status(a)
        time.sleep(settle)
        b = self.status()
        check_status(b)
        if not same_position(a, b):
            raise ProtocolError("Reported position changed before capture")
        begin = utc()
        try:
            _, data = self._request("photo")
            image = jpeg_info(data)
            c = self.status()
            check_status(c)
            if not same_position(b, c):
                raise ProtocolError("Reported position changed across capture")
        except (ProtocolError, KeyboardInterrupt):
            self.ambiguous = True
            raise
        return data, {"capture_id": str(uuid.uuid4()), "requested_utc": begin,
                      "completed_utc": utc(), "image": image, "before_first": a,
                      "before_capture": b, "after_capture": c, "operator_attested": True,
                      "metrology_qualified": False, "fresh_image_independently_verified": False,
                      "camera_orientation": "as returned by touchscreen; expected rotated JPEG"}

    def disconnect(self):
        if self.approved and not self.ambiguous:
            self._request("disconnect")
            self.approved = False
            self.token = None


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("host", help="private IPv4 address of the Snapmaker touchscreen")
    p.add_argument("action", choices=("diagnose", "capture"))
    p.add_argument("--out", required=True, help="new evidence directory; must not exist")
    p.add_argument("--timeout", type=float, default=10)
    p.add_argument("--photo-timeout", type=float, default=30)
    args = p.parse_args(argv)
    out = Path(args.out)
    try:
        out.mkdir(parents=True, exist_ok=False)
    except OSError:
        print("Choose a new output directory", file=sys.stderr)
        return 2
    evidence = {"host": args.host, "action": args.action, "started_utc": utc(),
                "status": "INCOMPLETE", "live_motion_commands": False}
    client = None
    exitcode = 2
    try:
        client = SnapWifi(args.host, timeout=args.timeout, photo_timeout=args.photo_timeout)
        print("Requesting Wi-Fi session. Approve SnapCal's connection on the touchscreen.")
        evidence["session"] = client.connect()
        client.wait_approval()
        evidence["diagnostics"] = client.diagnostics()
        print(json.dumps(evidence["diagnostics"]["status"], indent=2))
        if args.action == "capture":
            print("Physically verify the correct 10W head, stationary idle machine, clear area,")
            print("closed enclosure, emission disabled, no job or other client controlling the machine.")
            print("Never run stock burn-pattern calibration on a Vision Encoder plate.")
            confirm = input("Type CAPTURE to request one stationary JPEG, or anything else to stop: ")
            if confirm != "CAPTURE":
                raise ProtocolError("Capture declined")
            data, meta = client.capture(operator_confirmed=True)
            (out / "capture.jpg").write_bytes(data)
            evidence["capture"] = meta
            print(f"Saved capture.jpg: {meta['image']['width']} x {meta['image']['height']}")
        evidence["status"] = "COMPLETE"
        exitcode = 0
    except (ProtocolError, EOFError, KeyboardInterrupt, OSError) as exc:
        evidence["status"] = "BLOCKED"
        evidence["error"] = str(exc) if isinstance(exc, ProtocolError) else type(exc).__name__
        print(evidence["error"], file=sys.stderr)
    finally:
        if client:
            if client.approved and not client.ambiguous:
                try:
                    client.disconnect()
                    evidence["session_release"] = "confirmed"
                except ProtocolError:
                    evidence["session_release"] = "uncertain; inspect touchscreen"
                    exitcode = 2
            elif client.token or client.ambiguous:
                evidence["session_release"] = "not attempted; inspect touchscreen locally"
                exitcode = 2
        evidence["finished_utc"] = utc()
        (out/"evidence.json").write_text(json.dumps(evidence, indent=2, allow_nan=False), encoding="utf-8")
        print(f"Evidence: {out / 'evidence.json'}")
    return exitcode


if __name__ == "__main__":
    raise SystemExit(main())
