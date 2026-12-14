"""Tests for the browser-view server: routing, the endpoints, and the customer/internal boundary."""
import importlib.util
import json
from io import BytesIO
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("ui_server", ROOT / "ui" / "server.py")
srv = importlib.util.module_from_spec(spec)
spec.loader.exec_module(srv)


class FakeHandler(srv.Handler):
    def __init__(self, path):
        self.path = path
        self.wfile = BytesIO()
        self._status = None
        self._headers = {}

    def send_response(self, code):
        self._status = code

    def send_header(self, k, v):
        self._headers[k] = v

    def end_headers(self):
        pass


def call(path):
    h = FakeHandler(path)
    h.do_GET()
    body = h.wfile.getvalue()
    ctype = h._headers.get("Content-Type", "")
    data = json.loads(body) if "json" in ctype else body
    return h._status, h._headers, data


def test_index_and_appjs():
    assert call("/")[0] == 200
    s, hdr, _ = call("/app.js")
    assert s == 200 and "javascript" in hdr["Content-Type"]


def test_csp_header_present():
    _, hdr, _ = call("/")
    assert "default-src 'self'" in hdr["Content-Security-Policy"]
    assert "script-src 'self'" in hdr["Content-Security-Policy"]
    assert hdr["Cache-Control"] == "no-store"
    assert hdr["X-Content-Type-Options"] == "nosniff"


def test_engagements_listed():
    s, _, data = call("/api/engagements")
    assert s == 200
    ids = {e["id"] for e in data}
    assert {"acme-claims", "globex-migration", "initech-chatbot"} <= ids
    assert all(e["status"] in ("green", "yellow", "red") for e in data)


def test_rollup_endpoint():
    s, _, data = call("/api/rollup")
    assert s == 200
    assert data["portfolio"]["rag"] == {"green": 1, "yellow": 1, "red": 1}
    assert data["portfolio"]["health"] == "red"


def test_internal_endpoint():
    s, _, data = call("/api/internal")
    assert s == 200
    assert data["markdown"].startswith("# Internal status rollup")
    assert "Needs attention" in data["markdown"]


def test_customer_endpoint_ok():
    s, _, data = call("/api/customer?id=acme-claims")
    assert s == 200
    assert data["name"] == "ACME Claims Automation"
    assert data["markdown"].lower().startswith("# acme claims")


def test_customer_endpoint_excludes_internal_notes():
    s, _, data = call("/api/customer?id=initech-chatbot")
    assert s == 200
    md = data["markdown"]
    for frag in ("exec sponsor has disengaged", "customer POC is slipping",
                 "Margin is already negative", "No API credentials"):
        assert frag not in md


def test_customer_unknown_engagement_404():
    s, _, data = call("/api/customer?id=does-not-exist")
    assert s == 404 and "error" in data


def test_customer_path_traversal_rejected():
    for bad in ("../ui", "..%2f..", "/etc/passwd", ".."):
        s, _, _ = call(f"/api/customer?id={bad}")
        assert s == 404


def test_unknown_route_404():
    assert call("/api/nope")[0] == 404
