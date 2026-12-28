"""Builds data-second/: a second test of pages that are not in data/.

The first test (data/) was scored and then used to decide which of the frozen rules to
recommend. A rule picked that way has to be checked on pages that played no part in the pick,
so this script gathers new ones: the next SROIE, CORD and RealDoc-Bench pages in the same
seeded order, and papers of our own from the same generator with a new seed. The page layouts
are those of the first test; the names, numbers, damage and hidden orders are new.

A public page that looks almost the same as a page used before (the same blank form, the same
shop roll), has the same answers as one, or is in this set twice is left out. The list is in
data-second/left_out.json. All of this happens before the model sees any page.

  python bench/make_second.py
"""
from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "bench"))
import fetch_public as F  # noqa: E402
import make_stress as M  # noqa: E402

OUT = ROOT / "data-second"
SEED = 20261229
FIRST_NUMBER = 501                       # our second papers are stress-test-501 onwards
MORE = {"sroie": 150, "cord": 20, "realdoc": 100}
SAME_LOOK = 10                           # of 256 bits that may differ


def jsonl(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def public() -> None:
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td)
        F.sroie(tmp, 0, 150 + MORE["sroie"])
        F.cord(tmp, 0, 80 + MORE["cord"])
        F.realdoc(tmp, 100 + MORE["realdoc"])
        for name in MORE:
            used = {d["doc"] for d in jsonl(ROOT / "data" / "public" / name / "docs.jsonl")}
            docs = [d for d in jsonl(tmp / name / "docs.jsonl") if d["doc"] not in used]
            keep = {d["doc"] for d in docs}
            rows = [r for r in jsonl(tmp / name / "manifest.jsonl") if r["doc"] in keep]
            folder = OUT / "public" / name
            (folder / "images").mkdir(parents=True, exist_ok=True)
            for d in docs:
                (folder / d["image"]).write_bytes((tmp / name / d["image"]).read_bytes())
            F.write_set(folder, rows, docs, json.loads((tmp / name / "set.json").read_text(encoding="utf-8")))


def ours() -> None:
    """The generator of the first test, unchanged, with another seed and only its test layouts."""
    M.OUT, M.SEED = OUT / "stress", SEED
    M.COUNTS = {"test": M.COUNTS["test"]}
    M.MOTION_PX, M.ILLEGIBLE = {}, {}    # hand notes on single pages of the first test
    first = M.plan
    M.plan = lambda: [(split, n + FIRST_NUMBER - 1, *rest) for split, n, *rest in first()]
    M.build()


def look(path: Path) -> int:
    """256 bits: is each cell of a 16 x 17 grey picture darker than the one to its right."""
    px = list(Image.open(path).convert("L").resize((17, 16)).tobytes())
    return sum((px[r * 17 + c] > px[r * 17 + c + 1]) << (r * 16 + c) for r in range(16) for c in range(16))


def answers(folder: Path) -> dict[str, str]:
    out: dict[str, list] = {}
    for r in jsonl(folder / "manifest.jsonl"):
        out.setdefault(r["doc"], []).append([r["question"], r["gold"]])
    return {doc: json.dumps(sorted(v, key=str), sort_keys=True) for doc, v in out.items()}


def leave_out() -> None:
    left = []
    for name in MORE:
        first, folder = ROOT / "data" / "public" / name, OUT / "public" / name
        seen = [(d["doc"], look(first / d["image"]), "used before") for d in jsonl(first / "docs.jsonl")]
        gold, gold_first = answers(folder), {v: k for k, v in answers(first).items()}
        kept = []
        for d in jsonl(folder / "docs.jsonl"):
            bits, why = look(folder / d["image"]), None
            near = min(((bits ^ b).bit_count(), doc, where) for doc, b, where in seen)
            if near[0] <= SAME_LOOK:
                why = f"looks like {near[1]} ({near[2]}), {near[0]} of 256 bits differ"
            elif gold[d["doc"]] in gold_first:
                why = f"same questions and answers as {gold_first[gold[d['doc']]]} (used before)"
            if why:
                left.append({"doc": d["doc"], "why": why})
                (folder / d["image"]).unlink()
            else:
                kept.append(d["doc"])
                seen.append((d["doc"], bits, "also in this set"))
        rows = [r for r in jsonl(folder / "manifest.jsonl") if r["doc"] in kept]
        docs = [d for d in jsonl(folder / "docs.jsonl") if d["doc"] in kept]
        F.write_set(folder, rows, docs, json.loads((folder / "set.json").read_text(encoding="utf-8")))
    (OUT / "left_out.json").write_text(json.dumps(left, indent=1) + "\n", encoding="utf-8")
    print(f"{len(left)} public pages left out for being too close to another page")


if __name__ == "__main__":
    ours()
    public()
    leave_out()
