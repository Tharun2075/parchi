"""parchi bill page.png | parchi ask page.png "question" | parchi serve"""

from __future__ import annotations

import argparse
import json
import sys

from .client import BackendError, MissingCall
from .page import BadInput

_MARK = {"accept": "ACCEPT ", "review": "REVIEW ", "abstain": "ABSTAIN"}


def _print(result: dict) -> None:
    many = len(result["pages"]) > 1
    for a in result["answers"]:
        name = a["label"] if result["mode"] == "bill" else a["question"]
        value = a["value"] if a["value"] is not None else "(no value)"
        where = f"  [page {a['page']}]" if many else ""
        print(f"{_MARK[a['status']]} {name}: {value}{where}")
        for reason in a["reasons"]:
            print(f"          - {reason}")
    if not result["fitted"]:
        print("note: no calibrated method file found; these thresholds are untested defaults", file=sys.stderr)


def main(argv=None) -> int:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--server", help="vLLM server URL (or set PATRAM_URL)")
    common.add_argument("--backend", default="auto", choices=["auto", "vllm", "hf", "stub"])
    common.add_argument("--model", help="model folder or Hub id for --backend hf")
    common.add_argument("--cache", help="keep model replies in this file")

    ap = argparse.ArgumentParser(prog="parchi", description="Read a document and say which answers "
                                 "are safe to use and which a person must see.")
    sub = ap.add_subparsers(dest="command", required=True)
    bill = sub.add_parser("bill", parents=[common], help="read the fields of a purchase bill")
    bill.add_argument("file", help="image or PDF")
    bill.add_argument("--json", action="store_true")
    ask = sub.add_parser("ask", parents=[common], help="ask questions about any document")
    ask.add_argument("file", help="image or PDF")
    ask.add_argument("question", nargs="+")
    ask.add_argument("--json", action="store_true")
    serve = sub.add_parser("serve", parents=[common], help="upload page on this computer")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=7860)
    args = ap.parse_args(argv)

    try:
        from .api import make_model, read_document

        model = make_model(args.backend, args.server, args.model, args.cache)
        if args.command == "serve":
            from .server import serve as run

            run(model, args.host, args.port)
            return 0
        result = read_document(model, args.file, args.command, getattr(args, "question", None))
        if args.json:
            print(json.dumps(result, indent=1, ensure_ascii=False))
        else:
            _print(result)
        return 0
    except BadInput as exc:
        print(f"cannot read that: {exc}", file=sys.stderr)
        return 2
    except (BackendError, MissingCall) as exc:
        print(f"model problem: {exc}", file=sys.stderr)
        return 3


if __name__ == "__main__":
    raise SystemExit(main())
