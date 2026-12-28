"""A small local upload page.

  GET  /             the page
  GET  /api/health   {"ok": true}
  POST /api/read?mode=bill            body = the file's bytes, header X-Parchi: 1
  POST /api/read?mode=ask&q=QUESTION  (q may repeat)

Reply: {"mode", "fitted", "calibration", "images": [data URL per page],
        "answers": [{"field", "label", "question", "value", "status": accept|review|abstain,
                     "risk", "reasons": [..], "evidence": {"page"}, "page",
                     "least_sure" (only with a value): {"text", "start", "end", "sure", "limit"}}],
        "pages": [{"page", "answers": [..]}]}
least_sure: the piece of the value Patram was least sure of, where it sits in the value (counted in
characters, null if it cannot be placed), how sure it was and the limit, both in whole percent.
Errors: {"error": "plain words"} with status 400 (the file), 502 (the model) or 500.
"""

from __future__ import annotations

import base64
import io
import json
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from .api import read_document
from .client import BackendError, Model
from .page import MAX_BYTES, BadInput, load_document

HERE = Path(__file__).resolve().parent
PAGE = (HERE / "upload.html").read_text(encoding="utf-8")
FONT_DIR = HERE.parents[1] / "docs" / "assets" / "fonts"      # in the repository; without it the page uses system fonts
FONTS = ("bricolage-grotesque.woff2", "atkinson-400.woff2", "atkinson-700.woff2", "jetbrains-mono.woff2")


def page_images(data: bytes) -> list[str]:
    out = []
    for page in load_document(data):
        im = page.ref.load()
        im.thumbnail((1400, 1400))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
        out.append("data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode())
    return out


def handler_for(model: Model, host: str, config: dict | None = None):
    local = host in ("127.0.0.1", "localhost", "::1")

    class Handler(BaseHTTPRequestHandler):
        server_version = "Parchi"
        timeout = 60

        def _send(self, status: int, body: bytes, type_: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", type_)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _json(self, status: int, obj: dict) -> None:
            self._send(status, json.dumps(obj, ensure_ascii=False).encode(), "application/json; charset=utf-8")

        def _host_ok(self) -> bool:
            # a web page elsewhere must not reach a server bound to this computer by renaming itself
            name = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
            return not local or name in ("127.0.0.1", "localhost", "::1")

        def do_GET(self):
            path = urlsplit(self.path).path
            if not self._host_ok():
                self._json(403, {"error": "open this page as http://localhost"})
            elif path == "/":
                self._send(200, PAGE.encode(), "text/html; charset=utf-8")
            elif path == "/api/health":
                self._json(200, {"ok": True})
            elif path.startswith("/fonts/") and path[7:] in FONTS and (FONT_DIR / path[7:]).is_file():
                self._send(200, (FONT_DIR / path[7:]).read_bytes(), "font/woff2")
            else:
                self._json(404, {"error": "no such page"})

        def do_POST(self):
            url = urlsplit(self.path)
            if url.path != "/api/read":
                return self._json(404, {"error": "no such page"})
            if not self._host_ok() or self.headers.get("X-Parchi") != "1":
                return self._json(403, {"error": "send the file from the Parchi page"})
            try:
                length = int(self.headers.get("Content-Length") or 0)
            except ValueError:
                length = -1
            if length <= 0:
                return self._json(400, {"error": "the file is empty"})
            if length > MAX_BYTES:
                self.close_connection = True
                return self._json(400, {"error": "the file is larger than 40 MB"})
            data = self.rfile.read(length)
            query = parse_qs(url.query)
            try:
                result = read_document(model, data, query.get("mode", ["bill"])[0], query.get("q"), config)
                result["images"] = page_images(data)
                self._json(200, result)
            except BadInput as exc:
                self._json(400, {"error": str(exc)})
            except BackendError as exc:
                self._json(502, {"error": str(exc)})
            except Exception:  # never hand a traceback to the browser
                traceback.print_exc()
                self._json(500, {"error": "something went wrong while reading this file"})

        def log_message(self, fmt, *args):
            sys.stderr.write("parchi: " + (fmt % args) + "\n")

    return Handler


def serve(model: Model, host: str = "127.0.0.1", port: int = 7860) -> None:
    httpd = ThreadingHTTPServer((host, port), handler_for(model, host))
    print(f"Parchi on http://{'localhost' if host == '127.0.0.1' else host}:{port}  (Ctrl-C to stop)")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()
