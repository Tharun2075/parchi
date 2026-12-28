#!/usr/bin/env python3
"""Fetch the public benchmarks and write them in the evaluation's manifest format.

    pip install -e ".[fetch]"
    python -I bench/fetch_public.py                      # default sample sizes
    python -I bench/fetch_public.py --sroie-test 361 --cord-test 100

SROIE   (CC BY 4.0, mirror jsdnrs/ICDAR2019-SROIE)   calibration from train, test from test
CORD v2 (CC BY 4.0, naver-clova-ix/cord-v2)          calibration from validation, test from test
RealDoc-Bench (QA and gold CC BY 4.0; page files carry mixed terms)   test only

Every dataset revision is pinned and every sample is seeded, so the same command gives
the same rows. Questions and gold answers are written to data/public/<set>/ and may be
committed (attribution in set.json). Page pictures go to images/ beside them and are
never committed or redistributed.
"""

from __future__ import annotations

import argparse
import io
import json
import random
import re
import sys
from pathlib import Path

from huggingface_hub import hf_hub_download

SEED = 0
PINNED = {
    "sroie": ("jsdnrs/ICDAR2019-SROIE", "bffe40c26759f3376ec2b3ae9031dbba54cd587c"),
    "cord": ("naver-clova-ix/cord-v2", "7f0115a4b758a71d6473b8d085751692da2fef98"),
    "realdoc": ("Extend-AI/RealDoc-Bench", "08dde9d20d844943fc328b161f9d332c7e8bdee4"),
}

# field -> (type, question)
SROIE_FIELDS = {
    "company": ("text", "What is the name of the business that issued this receipt?"),
    "date": ("date", "What is the date of this receipt?"),
    "address": ("text", "What is the address of the business that issued this receipt?"),
    "total": ("amount", "What is the total amount of this receipt?"),
}
# (group, key) in CORD's gt_parse -> (field, question). CORD labels only what was
# annotated: a key that is missing says nothing about the page, so no question is made.
CORD_FIELDS = {
    ("total", "total_price"): ("total_price", "What is the total amount to pay?"),
    ("sub_total", "subtotal_price"): ("subtotal_price", "What is the subtotal amount?"),
    ("sub_total", "tax_price"): ("tax_price", "What is the tax amount?"),
    ("total", "cashprice"): ("cash_paid", "How much cash was paid?"),
    ("total", "changeprice"): ("change", "How much change was given back?"),
}
DATE_RE = re.compile(r"\d{4}-\d\d-\d\d|\d{1,2}[/.-]\d{1,2}[/.-]\d{2,4}")


def squash(text: str) -> str:
    return re.sub(r"[^a-z0-9]", "", str(text).casefold())


def fetch(name: str, filename: str) -> Path:
    repo, revision = PINNED[name]
    return Path(hf_hub_download(repo, filename, revision=revision, repo_type="dataset"))


def parquet_rows(path: Path, columns: list[str]):
    import pyarrow.parquet as pq

    for batch in pq.ParquetFile(path).iter_batches(batch_size=32, columns=columns):
        yield from batch.to_pylist()


def sample(items: list, n: int, what: str) -> list:
    """A seeded sample in a stable order. Growing n keeps the rows already chosen."""
    order = sorted(items, key=lambda x: str(x[0]))
    random.Random(f"{SEED}:{what}").shuffle(order)
    return order[: max(0, n)]


def save_image(data: bytes, folder: Path, stem: str) -> str:
    from PIL import Image

    im = Image.open(io.BytesIO(data))
    ext = {"JPEG": "jpg", "PNG": "png"}.get(im.format)
    if ext is None:
        ext, buf = "png", io.BytesIO()
        im.convert("RGB").save(buf, "PNG")
        data = buf.getvalue()
    (folder / "images").mkdir(parents=True, exist_ok=True)
    (folder / "images" / f"{stem}.{ext}").write_bytes(data)
    return f"images/{stem}.{ext}"


def write_set(folder: Path, rows: list[dict], docs: list[dict], info: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    for name, items in (("manifest.jsonl", rows), ("docs.jsonl", docs)):
        (folder / name).write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in items),
                                   encoding="utf-8")
    (folder / "set.json").write_text(json.dumps(info, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{info['name']}: " + ", ".join(
        f"{s} {sum(d['split'] == s for d in docs)} documents / {sum(r['split'] == s for r in rows)} questions"
        for s in ("calib", "test")))


def add(rows, docs, set_name, split, doc, template, doc_type, image, source_url, questions) -> None:
    docs.append({"doc": doc, "split": split, "template": template, "doc_type": doc_type,
                 "image": image, "flags": {}, "source_url": source_url})
    for k, (field, type_, question, gold) in enumerate(questions, 1):
        rows.append({"id": f"{doc}-q{k:02d}", "set": set_name, "split": split, "doc": doc,
                     "template": template, "condition": "public", "image": image, "field": field,
                     "question": question, "type": type_, "gold": gold, "note": ""})


# ------------------------------------------------------------------ SROIE

def sroie(out: Path, n_calib: int, n_test: int) -> None:
    folder, rows, docs = out / "sroie", [], []
    url = f"https://huggingface.co/datasets/{PINNED['sroie'][0]}"
    parts = {}
    for split, source in (("test", "test"), ("calib", "train")):
        path = fetch("sroie", f"data/{source}-00000-of-00001.parquet")
        parts[split] = (path, [(r["key"], r["entities"]) for r in parquet_rows(path, ["key", "entities"])])
    # the split is by template too: no calibration receipt from a shop that is in the test file
    test_shops = {squash(e.get("company") or "") for _, e in parts["test"][1]} - {""}
    held_out = lambda e: any(s and (s in t or t in s)  # noqa: E731
                             for s in [squash(e.get("company") or "")] for t in test_shops)
    pools = {"test": parts["test"][1], "calib": [x for x in parts["calib"][1] if not held_out(x[1])]}
    print(f"sroie: {len(parts['calib'][1]) - len(pools['calib'])} training receipts left out of "
          "calibration because their shop is also in the test file")
    for split, n in (("test", n_test), ("calib", n_calib)):
        chosen = dict(sample(pools[split], n, f"sroie-{split}"))
        for r in parquet_rows(parts[split][0], ["key", "image", "entities"]):
            if r["key"] not in chosen:
                continue
            doc = f"sroie-{split}-{r['key']}"
            questions = [(f, t, q, [str(r["entities"][f]).strip()]) for f, (t, q) in SROIE_FIELDS.items()
                         if str(r["entities"].get(f) or "").strip()]
            shop = squash(r["entities"].get("company") or "")
            add(rows, docs, "sroie", split, doc, shop or doc, "receipt",
                save_image(r["image"]["bytes"], folder, doc), url, questions)
    write_set(folder, sorted(rows, key=lambda r: r["id"]), sorted(docs, key=lambda d: d["doc"]), {
        "name": "sroie", "about": "Scanned shop receipts, mostly Malaysian (ICDAR 2019 SROIE).",
        "source_url": url, "licence": "CC BY 4.0 (as stated by the mirror, citing the ICDAR competition site)",
        "redistribute_images": False})


# ------------------------------------------------------------------ CORD

def cord_golds(value) -> list[str] | None:
    """CORD prints '.' or ',' between thousands. Accept the printed text or the plain number."""
    if not isinstance(value, str) or not value.strip():
        return None                      # a list means several readings of one key: skip
    text = value.strip()
    core = re.sub(r"^[^\d-]*|[^\d]*$", "", text)
    if re.fullmatch(r"-?\d{1,3}([.,]\d{3})+", core):
        return [text, re.sub(r"[.,]", "", core)]
    return [text]


def cord(out: Path, n_calib: int, n_test: int) -> None:
    folder, rows, docs = out / "cord", [], []
    url = f"https://huggingface.co/datasets/{PINNED['cord'][0]}"
    files = {"test": "data/test-00000-of-00001-9c204eb3f4e11791.parquet",
             "calib": "data/validation-00000-of-00001-cc3c5779fe22e8ca.parquet"}
    for split, n in (("test", n_test), ("calib", n_calib)):
        path = fetch("cord", files[split])
        keys = [(i, None) for i, _ in enumerate(parquet_rows(path, ["ground_truth"]))]
        chosen = {i for i, _ in sample(keys, n, f"cord-{split}")}
        for i, r in enumerate(parquet_rows(path, ["image", "ground_truth"])):
            if i not in chosen:
                continue
            parsed = json.loads(r["ground_truth"])["gt_parse"]
            questions = []
            for (group, key), (field, question) in CORD_FIELDS.items():
                holder = parsed.get(group)
                gold = cord_golds(holder.get(key)) if isinstance(holder, dict) else None
                if gold:
                    questions.append((field, "amount", question, gold))
            if not questions:
                continue
            doc = f"cord-{split}-{i:03d}"
            add(rows, docs, "cord", split, doc, doc, "receipt",
                save_image(r["image"]["bytes"], folder, doc), url, questions)
    write_set(folder, sorted(rows, key=lambda r: r["id"]), sorted(docs, key=lambda d: d["doc"]), {
        "name": "cord", "about": "Photographed Indonesian shop receipts (CORD v2), amounts only.",
        "source_url": url, "licence": "CC BY 4.0", "redistribute_images": False})


# ------------------------------------------------------------------ RealDoc-Bench

def realdoc_answer(value):
    if isinstance(value, bool):
        return "text", ["yes", "true", "checked", "selected"] if value else \
                       ["no", "false", "unchecked", "not selected"]
    if isinstance(value, (int, float)):
        return "amount", [str(value)]
    if isinstance(value, str) and value.strip():
        return ("date" if DATE_RE.fullmatch(value.strip()) else "text"), [value.strip()]
    return None


def realdoc(out: Path, n_test: int) -> None:
    """Single-value questions on single-page documents: our contract is one value per field."""
    import pypdfium2 as pdfium

    folder, rows, docs = out / "realdoc", [], []
    url = f"https://huggingface.co/datasets/{PINNED['realdoc'][0]}"
    bank = json.loads(fetch("realdoc", "qa_bank.json").read_text(encoding="utf-8"))
    bank = bank if isinstance(bank, list) else bank["items"]
    by_file: dict[str, list] = {}
    for q in bank:
        answers = q.get("gold_dict") or {}
        if len(answers) != 1:
            continue
        (field, value), = answers.items()
        made = realdoc_answer(value)
        if made:
            by_file.setdefault(q["source_file"], []).append(
                (field, made[0], q["question"].strip(), made[1], q.get("question_id", "")))
    taken, skipped = 0, 0
    for source, questions in sample(list(by_file.items()), len(by_file), "realdoc"):
        if taken >= n_test:
            break
        pdf = pdfium.PdfDocument(fetch("realdoc", f"docs/{source}.pdf"))
        try:
            if len(pdf) != 1:
                skipped += 1
                continue
            page = pdf[0]
            width, height = page.get_size()
            im = page.render(scale=min(4.0, 2000 / max(width, height))).to_pil().convert("RGB")
        finally:
            pdf.close()
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=90)
        doc = f"realdoc-{source}"
        add(rows, docs, "realdoc", "test", doc, doc, source.rsplit("_", 1)[0] + " document",
            save_image(buf.getvalue(), folder, doc), url,
            [q[:4] for q in sorted(questions, key=lambda q: q[4])])
        taken += 1
    print(f"realdoc: {skipped} sampled documents left out for having more than one page")
    write_set(folder, sorted(rows, key=lambda r: r["id"]), sorted(docs, key=lambda d: d["doc"]), {
        "name": "realdoc",
        "about": "Finance, insurance and other business pages (RealDoc-Bench): single-page documents, "
                 "questions with one answer. Test only; the threshold is carried over from our calibration.",
        "source_url": url, "licence": "QA and gold CC BY 4.0; source documents under their own terms",
        "redistribute_images": False})


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[1] / "data" / "public")
    p.add_argument("--sets", default="sroie,cord,realdoc")
    p.add_argument("--sroie-calib", type=int, default=100, help="documents")
    p.add_argument("--sroie-test", type=int, default=150)
    p.add_argument("--cord-calib", type=int, default=50)
    p.add_argument("--cord-test", type=int, default=80)
    p.add_argument("--realdoc-test", type=int, default=100)
    args = p.parse_args(argv)
    wanted = [s.strip() for s in args.sets.split(",") if s.strip()]
    unknown = [s for s in wanted if s not in PINNED]
    if unknown:
        p.error(f"unknown set(s): {', '.join(unknown)}; choose from {', '.join(PINNED)}")
    if "sroie" in wanted:
        sroie(args.out, args.sroie_calib, args.sroie_test)
    if "cord" in wanted:
        cord(args.out, args.cord_calib, args.cord_test)
    if "realdoc" in wanted:
        realdoc(args.out, args.realdoc_test)
    return 0


if __name__ == "__main__":
    sys.exit(main())
