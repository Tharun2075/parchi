"""One way to call the model, three ways to run it, and a record of every call.

Backends: vLLM's OpenAI-compatible server, plain Transformers, or a stub.
The cache key is a hash of model + prompt + image + generation settings, so a
recording made with one backend can be replayed, or checked, with the other.
"""

from __future__ import annotations

import base64
import hashlib
import io
import json
import os
import threading
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

from . import MODEL_ID, MODEL_REVISION
from .page import ImageRef


@dataclass(frozen=True)
class Request:
    kind: str               # which read: r1, r2, ... (not part of the key)
    prompt: str
    image: ImageRef
    max_tokens: int = 128
    temperature: float = 0.0
    seed: int = 0
    logprobs: bool = False

    def params(self) -> dict:
        p = {"max_tokens": self.max_tokens, "temperature": self.temperature, "logprobs": self.logprobs}
        if self.temperature > 0:
            p["seed"] = self.seed
        return p

    def key(self, model: str = MODEL_ID) -> str:
        blob = json.dumps([model, self.prompt, self.image.key, self.params()],
                          sort_keys=True, ensure_ascii=False)
        return hashlib.sha256(blob.encode()).hexdigest()[:32]


@dataclass
class Response:
    text: str
    # (piece, log-probability, top alternatives' log-probabilities); pieces join back into text
    tokens: list[tuple] | None = None
    seconds: float = 0.0
    refused: str = ""         # why the server would not read this picture, if it would not


class MissingCall(RuntimeError):
    """Replay asked for a call that was never recorded."""


class BackendError(RuntimeError):
    pass


TOP_K = 5      # alternatives kept per token, so that entropy can be recomputed without the model


def _group_tokens(entries: list[tuple]) -> list[tuple]:
    """Join tokens that split one character (the rupee sign is three bytes). The weakest
    of the joined tokens gives the probabilities."""
    out, buf, lp, top = [], b"", 0.0, []
    for piece, logprob, *rest in entries:
        buf += piece
        if logprob <= lp:
            lp, top = logprob, (rest[0] if rest else [])
        try:
            out.append((buf.decode(), lp, top))
        except UnicodeDecodeError:
            continue
        buf, lp, top = b"", 0.0, []
    if buf:
        out.append((buf.decode(errors="replace"), lp, top))
    return out


class VLLMBackend:
    name = "vllm"

    def __init__(self, url: str, served_model: str | None = None, timeout: float = 600.0):
        self.url = url.rstrip("/").removesuffix("/v1")
        self.served_model = served_model or os.environ.get("PATRAM_SERVED_NAME", "patram")
        self.timeout = timeout
        self._urls: dict[str, str] = {}        # the last pages, already packed for sending
        self._lock = threading.Lock()

    def _data_url(self, image: ImageRef) -> str:
        with self._lock:
            hit = self._urls.get(image.key)
        if hit is None:
            buf = io.BytesIO()
            image.load().save(buf, "PNG")
            hit = "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
            with self._lock:
                self._urls[image.key] = hit
                while len(self._urls) > 32:
                    self._urls.pop(next(iter(self._urls)))
        return hit

    def body(self, req: Request) -> dict:
        data_url = self._data_url(req.image)
        body = {
            "model": self.served_model,
            "messages": [{"role": "user", "content": [
                {"type": "image_url", "image_url": {"url": data_url}},
                {"type": "text", "text": req.prompt},
            ]}],
            "max_tokens": req.max_tokens,
            "temperature": req.temperature,
        }
        if req.temperature > 0:
            body["seed"] = req.seed
        if req.logprobs:
            body["logprobs"] = True
            body["top_logprobs"] = TOP_K
        return body

    def healthy(self) -> bool:
        try:
            with urllib.request.urlopen(f"{self.url}/health", timeout=20) as res:
                return res.status == 200
        except OSError:
            return False

    def generate(self, req: Request) -> Response:
        payload = json.dumps(self.body(req)).encode()
        start = time.monotonic()
        last: Exception | None = None
        out = None
        for attempt in range(3):
            try:
                http = urllib.request.Request(f"{self.url}/v1/chat/completions", payload,
                                              {"Content-Type": "application/json"})
                with urllib.request.urlopen(http, timeout=self.timeout) as res:
                    out = json.load(res)
                break
            except urllib.error.HTTPError as exc:
                detail = exc.read()[:300].decode(errors="replace")
                if exc.code in (401, 403, 404):
                    raise BackendError(f"model server refused the call ({exc.code}): {detail}") from exc
                last = exc
                if exc.code < 500:
                    break
            except (urllib.error.URLError, TimeoutError, ConnectionError, json.JSONDecodeError) as exc:
                last = exc
            time.sleep(1.5 * (attempt + 1))
        if out is None:
            if isinstance(last, urllib.error.HTTPError) and self.healthy():
                return Response("", None, time.monotonic() - start, f"error {last.code}")     # it is this picture
            raise BackendError(f"cannot reach the model server at {self.url}: {last}")
        choice = out["choices"][0]
        text = choice["message"].get("content") or ""
        tokens = None
        content = (choice.get("logprobs") or {}).get("content")
        if req.logprobs and content:
            tokens = _group_tokens([
                (bytes(t["bytes"]) if t.get("bytes") is not None else t["token"].encode(), t["logprob"],
                 [alt["logprob"] for alt in t.get("top_logprobs") or []])
                for t in content])
        return Response(text, tokens, time.monotonic() - start)


class HFBackend:
    """Plain Transformers, for reviewers who do not run vLLM."""

    name = "hf"

    def __init__(self, model_path: str | None = None, device: str | None = None,
                 dtype: str = "bfloat16", load_in_4bit: bool = False):
        """4-bit saves memory on a small GPU; its answers can differ from the recorded ones."""
        import torch
        from transformers import AutoModelForImageTextToText, AutoProcessor

        path = model_path or os.environ.get("PATRAM_MODEL", MODEL_ID)
        token = os.environ.get("HF_TOKEN")
        pin = {} if os.path.isdir(path) or path != MODEL_ID else {"revision": MODEL_REVISION}
        self.torch = torch
        if device is None:
            device = "cuda:0" if torch.cuda.is_available() else "cpu"
        self.processor = AutoProcessor.from_pretrained(path, trust_remote_code=True, token=token, **pin)
        options = {"torch_dtype": getattr(torch, dtype)}
        if load_in_4bit:            # the vision tower, adapter and head stay as they are
            from transformers import BitsAndBytesConfig
            options["quantization_config"] = BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_compute_dtype=options["torch_dtype"],
                llm_int8_skip_modules=["lm_head", "vision_tower", "adapter"])
        self.model = AutoModelForImageTextToText.from_pretrained(
            path, trust_remote_code=True, device_map=device, token=token, **pin, **options).eval()
        self.lock = threading.Lock()

    def inputs(self, req: Request):
        messages = [{"role": "user", "content": [
            {"type": "image", "image": req.image.load()},
            {"type": "text", "text": req.prompt}]}]
        batch = self.processor.apply_chat_template(
            messages, add_generation_prompt=True, tokenize=True, return_dict=True, return_tensors="pt")
        batch = batch.to(self.model.device)
        if "pixel_values" in batch:
            batch["pixel_values"] = batch["pixel_values"].to(self.model.dtype)
        return batch

    def generate(self, req: Request) -> Response:
        torch = self.torch
        start = time.monotonic()
        with self.lock, torch.inference_mode():
            batch = self.inputs(req)
            kwargs = {"max_new_tokens": req.max_tokens, "do_sample": req.temperature > 0,
                      "return_dict_in_generate": True, "output_scores": req.logprobs}
            if req.temperature > 0:
                torch.manual_seed(req.seed)
                kwargs["temperature"] = req.temperature
            out = self.model.generate(**batch, **kwargs)
            ids = out.sequences[0, batch["input_ids"].shape[1]:].tolist()
            tok = self.processor.tokenizer
            text = tok.decode(ids, skip_special_tokens=True)
            tokens = None
            if req.logprobs:
                tokens, shown = [], ""
                special = set(tok.all_special_ids)
                for i, (token_id, scores) in enumerate(zip(ids, out.scores)):
                    if token_id in special:
                        continue
                    dist = torch.log_softmax(scores[0].float(), -1)
                    lp = dist[token_id].item()
                    top = dist.topk(TOP_K).values.tolist()
                    upto = tok.decode(ids[: i + 1], skip_special_tokens=True)
                    if upto.endswith("\ufffd"):
                        tokens.append(("", lp, top))
                        continue
                    tokens.append((upto[len(shown):], lp, top))
                    shown = upto
        return Response(text, tokens, time.monotonic() - start)


class StubBackend:
    """Stands in for the model in tests. The default says it does not know."""

    name = "stub"

    def __init__(self, answer: Callable[[Request], str | Response] | None = None):
        self.answer = answer or (lambda req: "I don't know")

    def generate(self, req: Request) -> Response:
        out = self.answer(req)
        if isinstance(out, Response):
            return out
        return Response(out, [(out, -0.05, [-0.05, -3.0])] if req.logprobs else None, 0.0)


def _rounded(tokens: list[tuple]) -> list[tuple]:
    return [(t, round(lp, 4), *([round(x, 4) for x in top] for top in rest)) for t, lp, *rest in tokens]


class Cache:
    """Append-only JSON lines; the last line for a key wins."""

    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.stamp = False                  # note the time of each reply
        self.lock = threading.Lock()
        self.rows: dict[str, dict] = {}
        if self.path.is_file():
            with self.path.open(encoding="utf-8") as fh:
                for line in fh:
                    try:
                        row = json.loads(line)
                        self.rows[row["k"]] = row
                    except (json.JSONDecodeError, KeyError, TypeError):
                        continue        # a line cut off by a killed run

    def get(self, key: str) -> Response | None:
        row = self.rows.get(key)
        if row is None:
            return None
        tokens = [tuple(t) for t in row["tok"]] if row.get("tok") is not None else None
        return Response(row["text"], tokens, row.get("s", 0.0), row.get("refused", ""))

    def put(self, key: str, req: Request, res: Response) -> None:
        row = {"k": key, "kind": req.kind, "image": req.image.key, "params": req.params(),
               "prompt": req.prompt, "text": res.text, "s": round(res.seconds, 3)}
        if res.tokens is not None:
            row["tok"] = [list(t) for t in _rounded(res.tokens)]
        if res.refused:
            row["refused"] = res.refused
        if self.stamp:
            row["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        line = json.dumps(row, ensure_ascii=False, separators=(",", ":"))
        with self.lock:
            self.rows[key] = row
            self.path.parent.mkdir(parents=True, exist_ok=True)
            with self.path.open("a", encoding="utf-8") as fh:
                fh.write(line + "\n")


class Model:
    """The model as the rest of the code sees it: cache first, then the backend."""

    def __init__(self, backend=None, cache: Cache | None = None, name: str = MODEL_ID):
        self.backend, self.cache, self.name = backend, cache, name
        self.new_calls = 0
        self.refused_calls = 0
        self._count = threading.Lock()
        self.deadline: float | None = None     # no new server calls after this time

    def __call__(self, req: Request) -> tuple[Response, str]:
        key = req.key(self.name)
        if self.cache is not None:
            hit = self.cache.get(key)
            if hit is not None:
                return hit, key
        if self.backend is None:
            raise MissingCall(f"no recorded answer for {req.kind} on {req.image.key}")
        if self.deadline is not None and time.time() > self.deadline:
            raise BackendError("stopped by the clock")
        res = self.backend.generate(req)
        if res.tokens is not None:     # what is used now must equal what a replay will read
            res.tokens = _rounded(res.tokens)
        res.seconds = round(res.seconds, 3)
        with self._count:
            self.new_calls += 1
            self.refused_calls += bool(res.refused)
        if self.cache is not None:
            self.cache.put(key, req, res)
        return res, key


class Planner:
    """Stands in for Model to list the calls a piece of code would make: recorded replies are
    given, the others are noted and answered with nothing."""

    def __init__(self, model: Model):
        self.model, self.name = model, model.name
        self.wanted: dict[str, Request] = {}

    def __call__(self, req: Request) -> tuple[Response, str]:
        key = req.key(self.name)
        hit = self.model.cache.get(key)
        if hit is None:
            self.wanted.setdefault(key, req)
        return hit or Response("", [], 0.0), key


def make_backend(kind: str, server: str | None = None, model_path: str | None = None):
    if kind == "auto":
        server = server or os.environ.get("PATRAM_URL")
        kind = "vllm" if server else "hf"
    if kind == "vllm":
        return VLLMBackend(server or os.environ.get("PATRAM_URL", "http://localhost:8000"))
    if kind == "hf":
        try:
            return HFBackend(model_path)
        except ImportError as exc:
            raise BackendError("no model to call: give --server URL (vLLM) or install "
                               "the Transformers extra with: pip install -e '.[hf]'") from exc
    if kind == "stub":
        return StubBackend()
    raise BackendError(f"unknown backend: {kind}")
