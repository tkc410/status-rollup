"""status-rollup browser view: the bundled engagements, rolled up two ways.

Binds to 127.0.0.1. Runs the same deterministic rollup the skill runs, then renders both the internal
exec summary and the customer-safe updates with the built-in (model-free) narrators — so the demo is
reproducible and nothing leaves the machine. In Claude Code the skill lets the real model write the
prose; here the structure, and the internal/customer boundary, are identical.

pyyaml (the inputs are YAML; the browser build vendors it) plus the standard library only, so it runs
unchanged in the browser via Pyodide.
"""
from __future__ import annotations

import argparse
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

ROOT = Path(__file__).resolve().parent.parent
UI = ROOT / "ui"
SAMPLES = ROOT / "samples" / "engagements"
sys.path.insert(0, str(ROOT))

from statusrollup import customer_update, find_engagement, internal_summary, rollup  # noqa: E402


def _data() -> dict:
    return rollup(SAMPLES)


def engagements_list() -> list[dict]:
    data = _data()
    return [{"id": e["id"], "name": e["name"], "customer": e["customer"],
             "status": e["status"], "pct": e["milestones"]["pct"],
             "needs_attention": e["needs_attention"]}
            for e in data["engagements"]]


def customer_for(engagement_id: str) -> dict:
    data = _data()
    e = find_engagement(data, engagement_id)
    if e is None:
        raise ValueError(f"unknown engagement: {engagement_id}")
    return {"id": e["id"], "name": e["name"], "customer": e["customer"],
            "markdown": customer_update(e)}


class Handler(BaseHTTPRequestHandler):
    server_version = "status-rollup-ui"

    def log_message(self, *a):  # quiet
        pass

    def _send(self, status, body, ctype):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy", "default-src 'self'; style-src 'self' 'unsafe-inline'; script-src 'self'")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status, obj):
        self._send(status, json.dumps(obj, default=str).encode(), "application/json; charset=utf-8")

    def do_GET(self):
        url = urlparse(self.path)
        q = parse_qs(url.query)
        if url.path in ("/", "/index.html"):
            return self._send(200, (UI / "index.html").read_bytes(), "text/html; charset=utf-8")
        if url.path == "/app.js":
            return self._send(200, (UI / "app.js").read_bytes(), "text/javascript; charset=utf-8")
        if url.path == "/api/engagements":
            return self._json(200, engagements_list())
        if url.path == "/api/rollup":
            try:
                return self._json(200, _data())
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"error": f"{type(e).__name__}: {e}"})
        if url.path == "/api/internal":
            try:
                return self._json(200, {"markdown": internal_summary(_data())})
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"error": f"{type(e).__name__}: {e}"})
        if url.path == "/api/customer":
            try:
                return self._json(200, customer_for(q.get("id", [""])[0]))
            except ValueError as e:
                return self._json(404, {"error": str(e)})
            except Exception as e:  # noqa: BLE001
                return self._json(500, {"error": f"{type(e).__name__}: {e}"})
        self._json(404, {"error": "not found"})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8774)
    args = ap.parse_args()
    httpd = ThreadingHTTPServer(("127.0.0.1", args.port), Handler)
    print(f"status-rollup view: http://127.0.0.1:{args.port}  (loopback only, Ctrl-C to stop)", flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
