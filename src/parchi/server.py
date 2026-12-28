"""A small local upload page.

  GET  /             the page
  GET  /api/health   {"ok": true}
  POST /api/read?mode=bill            body = the file's bytes, header X-Parchi: 1
  POST /api/read?mode=ask&q=QUESTION  (q may repeat)

Reply: {"mode", "fitted", "calibration", "images": [data URL per page],
        "answers": [{"field", "label", "question", "value", "status": accept|review|abstain,
                     "risk", "reasons": [..], "evidence": {"page"}, "page"}],
        "pages": [{"page", "answers": [..]}]}
Errors: {"error": "plain words"} with status 400 (the file), 502 (the model) or 500.
box is [left, top, right, bottom] as fractions of the page.
"""

from __future__ import annotations

import base64
import io
import json
import sys
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from .api import read_document
from .client import BackendError, Model
from .page import MAX_BYTES, BadInput, load_document

PAGE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Parchi</title>
<link rel="icon" href="data:,">
<style>
 body{font:16px/1.5 system-ui,sans-serif;max-width:52rem;margin:0 auto;padding:1rem}
 fieldset{border:1px solid;padding:1rem} input[type=text]{width:100%;box-sizing:border-box;font:inherit;padding:.4rem}
 button{font:inherit;padding:.4rem 1rem} article{border:1px solid;padding:.6rem .8rem;margin:.6rem 0}
 article.accept{border-left-width:2px} article.review{border-left-width:10px;border-left-style:double}
 article.abstain{border-style:dashed} .status{font-weight:700;text-transform:uppercase}
 canvas{max-width:100%;border:1px solid} img{max-width:100%;border:1px solid} ul{margin:.3rem 0}
</style></head><body>
<h1>Parchi</h1>
<p><b>accept</b>: the value can go straight in. <b>review</b>: a person must confirm it.
<b>abstain</b>: no value, because it is not on the page or cannot be read.</p>
<form id="f"><fieldset>
 <p><label>Page image or PDF <input type="file" id="file" accept="image/*,application/pdf" required></label></p>
 <p><label><input type="radio" name="mode" value="bill" checked> Purchase bill fields</label>
    <label><input type="radio" name="mode" value="ask"> My own question</label></p>
 <p><label>Question <input type="text" id="q" maxlength="500" placeholder="What is the due date?"></label></p>
 <button>Read</button>
</fieldset></form>
<p id="msg" role="status"></p><div id="out"></div><div id="imgs"></div>
<script>
const $ = s => document.querySelector(s);
const el = (tag, text, cls) => { const e = document.createElement(tag); if (text != null) e.textContent = text;
  if (cls) e.className = cls; return e; };
$("#q").addEventListener("input", () => document.querySelector("[value=ask]").checked = true);
$("#f").addEventListener("submit", async ev => {
  ev.preventDefault();
  const file = $("#file").files[0]; if (!file) return;
  const mode = document.querySelector("[name=mode]:checked").value;
  const p = new URLSearchParams({mode}); if (mode === "ask") p.append("q", $("#q").value);
  $("#out").replaceChildren(); $("#imgs").replaceChildren(); $("#msg").textContent = "Reading...";
  try {
    const res = await fetch("/api/read?" + p, {method: "POST", headers: {"X-Parchi": "1"}, body: file});
    const data = await res.json();
    if (!res.ok) { $("#msg").textContent = data.error; return; }
    const n = s => data.answers.filter(a => a.status === s).length;
    $("#msg").textContent = `${n("accept")} accept, ${n("review")} review, ${n("abstain")} abstain` +
      (data.fitted ? "" : " (thresholds not yet calibrated)");
    const pages = await Promise.all(data.images.map(src => new Promise(ok => {
      const im = new Image(); im.onload = () => ok(im); im.src = src; })));
    const order = {review: 0, abstain: 1, accept: 2};
    for (const a of [...data.answers].sort((x, y) => order[x.status] - order[y.status])) {
      const card = el("article", null, a.status);
      card.append(el("div", a.status, "status"));
      card.append(el("div", (mode === "bill" ? a.label : a.question) + ": " + (a.value ?? "(no value)")));
      const ul = el("ul"); for (const r of a.reasons) ul.append(el("li", r)); card.append(ul);
      $("#out").append(card);
    }
    for (const im of pages) $("#imgs").append(im);
  } catch (e) { $("#msg").textContent = "The server did not answer: " + e.message; }
});
</script></body></html>
"""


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
