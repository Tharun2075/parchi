#!/usr/bin/env python3
"""Counts the second-model result again without the code that made it (nothing from checker.py or second_model.py).

It reads the manifests, the sealed page lists, both recordings and the two limits, and does its own joining, doubt and
decision. Shared with the rest of the repository: how a reply is cut to its value, and the scoring rule."""

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from parchi.fields import BILL_FIELDS, field_id                  # noqa: E402
from parchi.normalise import infer_type                          # noqa: E402
from parchi.reads import extract_answer                          # noqa: E402
from parchi.scoring import is_correct                            # noqa: E402

ASK = ("{}\nAnswer with only the value, exactly as printed. If the answer is not on the page or cannot be read, "
       "say \"I don't know\".")
BILL = {f.id: f.type for f in BILL_FIELDS}


def lines(path):
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.strip():
                yield json.loads(line)


def replies(path):
    """(picture, question) -> reply, first asks at temperature 0 only."""
    return {(r["image"].split(":")[0], r["prompt"]): r for r in lines(path)
            if r["kind"] == "r1" and r["params"]["temperature"] == 0}


def read(reply):
    """(value, 1 - the lowest token probability of the value)."""
    value, span = extract_answer(reply["text"])
    if value is None:
        return None, 1.0
    low, at = 0.0, 0
    for piece, logprob, *_ in reply["tok"]:
        if piece.strip() and not piece.startswith("<|") and (span is None or (at < span[1] and at + len(piece) > span[0])):
            low = min(low, logprob)
        at += len(piece)
    return value, round(1 - math.exp(low), 6)


def main():
    rule = json.loads((ROOT / "src/parchi/checker.json").read_text())
    frozen = json.loads((ROOT / "src/parchi/frozen.json").read_text())["baselines"]["B2"]["threshold"]
    total = {}
    for part, data, runs, split, record in (("Practice", "data", "runs", "calib", "calib"), ("Test 1", "data", "runs", "test", "test"),
                                            ("Test 2", "data-second", "runs-second", "test", "second")):
        if not (ROOT / "runs-checker" / f"{record}.jsonl").is_file():
            continue
        pages = set(json.loads((ROOT / runs / "scored_pages.json").read_text())[split]["pages"])
        sha = {k: v["sha"] for k, v in json.loads((ROOT / runs / "images.json").read_text()).items()}
        patram = replies(ROOT / runs / "cache.jsonl")
        second = replies(ROOT / "runs-checker" / f"{record}.jsonl")
        n = {"questions": 0, "today": [0, 0], "new": [0, 0]}
        for manifest in sorted((ROOT / data).rglob("manifest.jsonl")):
            seen: dict = {}
            for row in lines(manifest):
                key = (manifest.parent.relative_to(ROOT / data) / row["image"]).as_posix()
                if key not in pages:
                    continue
                n["questions"] += 1
                prompt = ASK.format(row["question"])
                value, doubt = read(patram[sha[key], prompt])
                if value is None:
                    continue
                other, other_doubt = read(second[sha[key], prompt])
                first = field_id(row["field"]) not in seen.setdefault(key, set())
                seen[key].add(field_id(row["field"]))
                kind = BILL.get(field_id(row["field"])) if first and row["set"] == "stress" else None
                yes = other is not None and any(is_correct(value, [other], t) for t in [kind or infer_type(value)])
                yes = yes and other_doubt <= rule.get("second_limit", 1)
                wrong = not is_correct(value, row["gold"], row["type"])
                for name, taken in (("today", doubt <= frozen),
                                    ("new", doubt <= rule["limit_agreed" if yes else "limit_alone"])):
                    n[name][0] += taken
                    n[name][1] += taken and wrong
        total[part] = n
        print(part, n)
    if total["Practice"]["new"] != [rule["accepted"], rule["wrong"]]:
        print("practice pages: not the counts in checker.json")
        return 1
    made = json.loads((ROOT / "results/second-model/results.json").read_text())["parts"]
    same = all([made[p][m]["accepted"], made[p][m]["wrong"]] == total[p][m] for p in made if p in total for m in ("today", "new"))
    print("same as results/second-model/results.json:", same)
    return 0 if same else 1


if __name__ == "__main__":
    raise SystemExit(main())
