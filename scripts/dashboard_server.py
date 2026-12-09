#!/usr/bin/env python3
"""dashboard_server.py — one page, one JSON frame per poll, zero dependencies.

The dashboard in the ship-round repo replays recordings by default. Live mode
needs a process that can read the relays' /status endpoints, because a browser
cannot read a loopback JSON response from another origin. This is that process:
it polls each relay's status port and serves the page plus /frames on one
origin.

    python3 scripts/dashboard_server.py --root website-v2 \
        --ports 18200,18202,18204 --http-port 8787

--ports are RELAY ports (the UDP port a relay listens on). The status endpoint
is always port + 1, which is the mesh_sim convention. Nothing is invented: a
relay that does not answer is reported alive:false. No delivered count is
served, because /status does not carry one.

Lab tool. Loopback only. No auth. Do not expose it.
"""
import argparse
import json
import mimetypes
import os
import sys
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

_lock = threading.Lock()
STATE = {"frames": [], "t0": time.monotonic(), "errors": 0}


def relay_status(relay_port, timeout=0.6):
    try:
        with urllib.request.urlopen(
                "http://127.0.0.1:%d/status" % (relay_port + 1),
                timeout=timeout) as r:
            return json.loads(r.read())
    except Exception:
        return None


def sample(ports):
    nodes = []
    for i, port in enumerate(ports):
        st = relay_status(port)
        if st is None:
            nodes.append({"idx": i, "port": port, "alive": False})
            continue
        nodes.append({
            "idx": i, "port": port, "alive": True,
            "queue_depth": int(st.get("queue_depth", 0)),
            "seen": int(st.get("seen", 0)),
            "peers": len(st.get("peers") or []),
            "verify_failures": int(st.get("verify_failures", 0)),
            "priority_queued": int(st.get("priority_queued", 0)),
            "tags": sorted((st.get("tags") or {}).keys()),
        })
    return {"t": round(time.monotonic() - STATE["t0"], 2),
            "nodes": nodes, "delivered": None}


def poller(ports, interval):
    while True:
        fr = sample(ports)
        with _lock:
            STATE["frames"].append(fr)
            if len(STATE["frames"]) > 600:
                del STATE["frames"][:200]
        time.sleep(interval)


class Handler(BaseHTTPRequestHandler):
    root = REPO
    ports = []

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Cache-Control", "no-store")

    def _json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        raw_query = self.path.split("?", 1)[1] if "?" in self.path else ""
        path = self.path.split("?")[0]
        if path.rstrip("/") in ("/frames", "/api/frames"):
            # A profile query replays a recording when one exists on disk.
            params = urllib.parse.parse_qs(raw_query)
            want = (params.get("profile") or [""])[0]
            if want and want not in ("live", ""):
                rec = os.path.join(self.root, "data",
                                   "dashboard-%s.json" % want)
                if os.path.isfile(rec):
                    with open(rec, "rb") as fh:
                        body = fh.read()
                    self.send_response(200)
                    self.send_header("Content-Type", "application/json")
                    self.send_header("Content-Length", str(len(body)))
                    self._cors()
                    self.end_headers()
                    self.wfile.write(body)
                    return
                return self._json({"error": "no recording", "profile": want,
                                   "path": "data/dashboard-%s.json" % want}, 404)
            with _lock:
                frames = list(STATE["frames"])
            return self._json({
                "profile": "live",
                "meta": {"title": "LIVE RELAY STATUS",
                         "story": "Polling %d relay status endpoints. Queue, "
                                  "peers and tags only." % len(self.ports),
                         "ports": self.ports, "live": True},
                "frames": frames, "events": [], "report": None,
            })
        if path.rstrip("/") in ("", "/dashboard.html"):
            path = "/dashboard.html"
        rel = os.path.normpath(path.lstrip("/"))
        full = os.path.abspath(os.path.join(self.root, rel))
        if not full.startswith(os.path.abspath(self.root)) or not os.path.isfile(full):
            return self._json({"error": "not found", "path": path}, 404)
        ctype = mimetypes.guess_type(full)[0] or "application/octet-stream"
        with open(full, "rb") as fh:
            body = fh.read()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def main(argv=None):
    ap = argparse.ArgumentParser(description="poll relay /status, serve the dashboard")
    ap.add_argument("--ports", default="",
                    help="comma-separated RELAY ports (status is port+1); "
                         "empty serves recordings only")
    ap.add_argument("--root", "--dir", dest="root", default=os.path.join(REPO, "website-v2"),
                    help="directory holding dashboard.html")
    ap.add_argument("--http-port", type=int, default=8787)
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--interval", type=float, default=0.5)
    args = ap.parse_args(argv)

    ports = [int(p) for p in args.ports.split(",") if p.strip()]
    root = os.path.abspath(args.root)
    if not os.path.isfile(os.path.join(root, "dashboard.html")):
        raise SystemExit("no dashboard.html under %s" % root)

    Handler.root = root
    Handler.ports = ports
    threading.Thread(target=poller, args=(ports, args.interval), daemon=True).start()
    srv = ThreadingHTTPServer((args.bind, args.http_port), Handler)
    print("dashboard: http://%s:%d/?live=1  (%d relay ports, status at port+1)"
          % (args.bind, args.http_port, len(ports)))
    print("frames:    http://%s:%d/frames" % (args.bind, args.http_port))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nstop")
    finally:
        srv.server_close()


if __name__ == "__main__":
    main()
