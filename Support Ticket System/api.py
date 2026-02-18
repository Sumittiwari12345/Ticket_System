"""
Minimal HTTP API for the ticket classification engine.
GET  /classify?description=... or POST /classify with body {"description": "..."}
returns {"category":"...","priority":"..."}.
"""
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

from classifier import classify_json


def _send_classify_response(handler, description: str):
    out = classify_json(description)
    handler.send_response(200)
    handler.send_header("Content-Type", "application/json")
    _send_cors_headers(handler)
    handler.end_headers()
    handler.wfile.write(out.encode("utf-8"))


def _send_cors_headers(handler):
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
    handler.send_header("Access-Control-Allow-Headers", "Content-Type")


# Simple HTML UI so opening http://localhost:8765/ always hits THIS server (no 501)
ROOT_HTML = b"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><title>Support Ticket Classifier</title>
<style>
  body { font-family: system-ui; max-width: 560px; margin: 2rem auto; padding: 0 1rem; }
  h1 { font-size: 1.25rem; }
  textarea { width: 100%; min-height: 100px; padding: 8px; box-sizing: border-box; }
  button { margin-top: 8px; padding: 10px 20px; background: #2563eb; color: white; border: none; border-radius: 6px; cursor: pointer; }
  button:hover { background: #1d4ed8; }
  #result { margin-top: 1rem; padding: 1rem; background: #f1f5f9; border-radius: 6px; white-space: pre-wrap; }
  .err { color: #b91c1c; }
</style>
</head><body>
<h1>Support Ticket Classifier</h1>
<p>Enter a support ticket description and click Classify.</p>
<textarea id="desc" placeholder="e.g. I cannot log in to my account"></textarea><br>
<button onclick="classify()">Classify</button>
<div id="result"></div>
<script>
  async function classify() {
    var desc = document.getElementById("desc").value.trim();
    var el = document.getElementById("result");
    if (!desc) { el.className = "err"; el.textContent = "Enter some text."; return; }
    el.textContent = "Loading..."; el.className = "";
    try {
      var r = await fetch("/classify?description=" + encodeURIComponent(desc));
      var j = await r.json();
      el.textContent = "Category: " + j.category + "\\nPriority: " + j.priority;
      if (!r.ok) el.className = "err";
    } catch (e) {
      el.className = "err"; el.textContent = "Error: " + e.message;
    }
  }
</script>
</body></html>
"""


class ClassifyHandler(BaseHTTPRequestHandler):
    def _path_ok(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        return path == "/classify"

    def _is_root(self):
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"
        return path == "/"

    def _get_description_from_query(self):
        parsed = urlparse(self.path)
        params = parse_qs(parsed.query)
        raw = (params.get("description") or [""])[0]
        return raw.strip() if isinstance(raw, str) else ""

    def _send_405(self):
        self.send_response(405)
        self.send_header("Content-Type", "application/json")
        self.send_header("Allow", "GET, POST, OPTIONS")
        _send_cors_headers(self)
        self.end_headers()
        self.wfile.write(b'{"error":"Method not allowed. Use GET or POST."}')

    def do_OPTIONS(self):
        self.send_response(204)
        _send_cors_headers(self)
        self.end_headers()

    def do_HEAD(self):
        if self._is_root():
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            _send_cors_headers(self)
            self.end_headers()
            return
        if self._path_ok() and self._get_description_from_query():
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            _send_cors_headers(self)
            self.end_headers()
            return
        self.send_response(404)
        self.end_headers()

    def do_GET(self):
        if self._is_root():
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            _send_cors_headers(self)
            self.end_headers()
            self.wfile.write(ROOT_HTML)
            return
        if not self._path_ok():
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            _send_cors_headers(self)
            self.end_headers()
            self.wfile.write(b'{"error":"Not found. Use /classify"}')
            return
        description = self._get_description_from_query()
        if not description:
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            _send_cors_headers(self)
            self.end_headers()
            self.wfile.write(b'{"error":"Missing query parameter: description"}')
            return
        _send_classify_response(self, description)

    def handle_one_request(self):
        """Override so unsupported methods get 405 instead of 501."""
        try:
            self.raw_requestline = self.rfile.readline(65537)
            if len(self.raw_requestline) > 65536:
                self.requestline = ""
                self.request_version = ""
                self.command = ""
                self.send_error(414, "Request URI too long")
                return
            if not self.raw_requestline:
                self.close_connection = True
                return
            if not self.parse_request():
                return
            mname = "do_" + self.command
            if not hasattr(self, mname):
                self._send_405()
                return
            method = getattr(self, mname)
            method()
            self.wfile.flush()
        except TimeoutError:
            self.close_connection = True

    def do_POST(self):
        if not self._path_ok():
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            _send_cors_headers(self)
            self.end_headers()
            self.wfile.write(b'{"error":"Not found. Use /classify"}')
            return
        try:
            length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(length).decode("utf-8")
            data = json.loads(body) if body else {}
            description = data.get("description", "") or ""
            description = description.strip() if isinstance(description, str) else ""
        except (json.JSONDecodeError, ValueError):
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            _send_cors_headers(self)
            self.end_headers()
            self.wfile.write(b'{"error":"Invalid JSON or missing description"}')
            return
        _send_classify_response(self, description)

    def log_message(self, format, *args):
        pass  # quiet by default


def run(port: int = 8080):
    server = HTTPServer(("", port), ClassifyHandler)
    server.serve_forever()


if __name__ == "__main__":
    run(8765)
