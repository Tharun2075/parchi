"""Pictures and recorded replies used in the write-up and the slides.
Calibration papers only. Reads data/ and runs/, writes only docs/writeup/examples.json and img/.
Run from the repo root: python docs/writeup/examples.py"""
import json
import math
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT / "src"))
from parchi.reads import extract_answer          # noqa: E402

PAGES = ROOT / "data/stress/images"
WANT = {"missing": ("stress-calib-106", "invoice_number"), "row": ("stress-calib-033", "item3_qty"),
        "digit": ("stress-calib-076", "invoice_date"), "held": ("stress-calib-029", "sgst")}
CROPS = {"missing": ("stress-calib-106", (30, 180, 1030, 370)),
          "row": ("stress-calib-033", (0, 300, 1048, 480))}

images = json.loads((ROOT / "runs/images.json").read_text())
sha = {v["sha"]: Path(k).stem for k, v in images.items()}
rows = {}
for line in (ROOT / "data/stress/manifest.jsonl").open():
    r = json.loads(line)
    if r["split"] == "calib":
        rows[(Path(r["image"]).stem, r["field"])] = r
out = {k: {"doc": d, "field": f, "question": rows[(d, f)]["question"], "gold": rows[(d, f)]["gold"]}
       for k, (d, f) in WANT.items()}
for line in (ROOT / "runs/cache.jsonl").open():
    try:
        c = json.loads(line)
    except json.JSONDecodeError:                 # a line still being written
        continue
    page, view = c["image"].split(":")[0], c["image"].split(":")[2:]
    for e in out.values():
        if sha.get(page) != e["doc"] or view != ["full", "x1"]:
            continue
        if c["kind"] == "r1" and c["prompt"].startswith(e["question"]):
            e["answer"] = extract_answer(c["text"])[0]
            e["lowest_token_probability"] = round(math.exp(min(t[1] for t in c["tok"])), 4)
            e["record_answer"] = c["k"]
        if c["kind"] == "r8" and e.get("answer") and f'"{e["answer"]}"' in c["prompt"]:
            e["label_reply"], e["record_label"] = c["text"].strip(), c["k"]
(HERE / "examples.json").write_text(json.dumps(out, indent=1, ensure_ascii=False) + "\n")
print(json.dumps(out, indent=1, ensure_ascii=False))
for name, (doc, box) in CROPS.items():
    Image.open(PAGES / f"{doc}.jpg").convert("RGB").crop(box).save(HERE / "img" / f"{name}.jpg", quality=90)
