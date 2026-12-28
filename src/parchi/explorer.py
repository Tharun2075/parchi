"""results/explorer.json: the only data source of the static results page.

The shape is fixed by docs/EXPLORER-FORMAT.md. Test split only; nothing here is typed by hand.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from . import MODEL_ID, MODEL_REVISION
from .fields import BY_ID
from .normalise import canonical
from .page import load_document
from .scoring import is_correct

WIDTH = 1000
CURVE_POINTS = 200
SET_DEFAULTS = {
    "stress": {"name": "Our hard-page test set",
               "about": "Bills and other business papers we generated ourselves, many of them blurred, "
                        "skewed, photocopied, set in handwriting fonts, stamped over, missing fields, adding up "
                        "wrongly or carrying planted instructions.",
               "source_url": None, "licence": "CC BY 4.0"},
}


def set_info(folder: Path, name: str) -> dict:
    """data/<set>/set.json wins over the defaults."""
    info = {"name": name, "about": "", "source_url": None, "licence": None, "redistribute_images": True,
            **SET_DEFAULTS.get(name, {})}
    if (folder / "set.json").is_file():
        info.update(json.loads((folder / "set.json").read_text(encoding="utf-8")))
    return info


def curve(rows: list[dict], threshold: float) -> list[list]:
    """[threshold, accepted, wrong] at every distinct score, always including the frozen one."""
    threshold = round(threshold, 6)                     # as many digits as the file holds
    pool = sorted((round(r["risk"], 6), not is_correct(r["value"], r["gold"], r["type"]))
                  for r in rows if r["tier"] == 0)
    points, n, k = {}, 0, 0
    for risk, bad in pool:
        n, k = n + 1, k + bad
        points[risk] = (n, k)
    frozen = [bad for risk, bad in pool if risk <= threshold]
    out = [[t, a, w] for t, (a, w) in sorted(points.items()) if t != threshold]
    step = max(1, -(-len(out) // (CURVE_POINTS - 2)))
    out = out[::step] + (out[-1:] if out and (len(out) - 1) % step else [])
    out.append([threshold, len(frozen), sum(frozen)])
    return sorted(out)


def _counts(rows: list[dict]) -> dict:
    accepted = [r for r in rows if r["status"] == "accept"]
    return {"accepted": len(accepted),
            "wrong": sum(not is_correct(r["value"], r["gold"], r["type"]) for r in accepted)}


def _system(method: str, rows: list[dict], summary: dict, config: dict) -> dict:
    out = {"id": method.lower(), **_counts(rows),
           "review": sum(r["status"] == "review" for r in rows),
           "abstain": sum(r["status"] == "abstain" for r in rows),
           "ci95": {k: summary["ci95"][k] for k in ("silent_error", "coverage") if summary["ci95"].get(k)},
           "aurc": summary.get("aurc"), "threshold": None}
    if method in ("ours", "label", "B2", "B3", "B4"):
        threshold = {"ours": config, "label": config.get("first_method")}.get(method) or config["baselines"][method]
        threshold = threshold["threshold"]
        out["threshold"] = threshold
        out["curve"] = curve(rows, threshold)
    return out


def _name(text: str) -> str:
    return "".join(c if c.isascii() and (c.isalnum() or c in "._-") else "-" for c in text)


def _picture(meta: dict | None, file: Path, doc_id: str, site: Path | None) -> dict | None:
    """Sizes come from the recorded page, so the file is the same with or without the images."""
    if not meta:
        return None
    w, h = meta["width"], meta["height"]
    scale = min(1.0, WIDTH / max(1, w))
    out = {"src": f"data/img/{doc_id}.webp", "w": max(1, round(w * scale)), "h": max(1, round(h * scale))}
    if site is not None and file.is_file():
        target = site / "img" / f"{doc_id}.webp"
        if not target.is_file() or target.stat().st_mtime < file.stat().st_mtime:
            target.parent.mkdir(parents=True, exist_ok=True)
            im = load_document(file)[0].ref.load()
            im.resize((out["w"], out["h"])).save(target, "WEBP", quality=72)
    return out


def _listed(members: list, rows: dict, name: str, info: dict, pages: dict, site: Path | None, extra: dict,
            practice: bool) -> list[dict]:
    """The documents of one set with every answer, for browsing."""
    out = []
    ours = {r["id"]: r for r in rows["ours"]}
    plain = {r["id"]: r for r in rows.get("B0", [])}
    dropped = {r["id"]: r for r in rows.get("label", [])}       # the rule frozen first, if Parchi no longer uses it
    sure = {r["id"]: r for r in rows.get("B2", rows["ours"]) if r["status"] == "accept"}
    for d in members:
        first = d.rows[0]
        meta = extra.get(d.key, {})
        doc_id = _name(str(first.get("doc") or d.key))
        answers = []
        for row in d.rows:
            a, b = ours.get(row["id"]), plain.get(row["id"])
            if a is None:
                continue
            gold = row["gold"]
            known = BY_ID.get(a["field"])
            correct = gold is None if a["value"] is None else is_correct(a["value"], gold, row["type"])
            item = {"field": _name(str(row["field"])),
                    "label": known.label if known else _label(str(row["field"])),
                    "question": row["question"], "value": a["value"], "status": a["status"],
                    "risk": a["risk"], "hard": a["tier"] == 1, "reasons": a["reasons"],
                    "gold": gold if gold is None or isinstance(gold, list) else [gold],
                    "correct": correct}
            old = dropped.get(row["id"], a)
            if old.get("label_check"):
                item["label_check"] = old["label_check"]
            if row["id"] in dropped:
                item["label_status"] = old["status"]
            if b is not None:
                item["plain"] = {"value": b["value"],
                                 "correct": gold is None if b["value"] is None
                                 else is_correct(b["value"], gold, row["type"])}
                c = sure.get(row["id"])     # the model's own certainty would have let it through
                if c is not None and b["value"] is not None and canonical(c["value"], row["type"]) \
                        == canonical(b["value"], row["type"]):
                    item["plain"]["sure"] = True
            answers.append(item)
        picture = _picture(pages.get(d.key), first["image_path"], doc_id, site) if info["redistribute_images"] else None
        out.append({"id": doc_id, "set": _name(name), "practice": practice, "condition": first.get("condition") or None,
                    "kind": meta.get("doc_type") or None, "note": _note(first, meta), "image": picture,
                    "image_note": None if picture else
                    "The page picture is not shown: we do not redistribute this document.",
                    "source_url": meta.get("source_url"), "answers": answers})
    return out


def build(docs: list, methods: dict, report: dict, config: dict, pages: dict, site: Path | None,
          extra_docs: dict | None = None, practice: tuple | None = None, list_docs: bool = True) -> dict:
    """docs: the test documents; methods: name -> scored rows; report: that split's summaries;
    pages: image key -> recorded page size; extra_docs: image key -> line of docs.jsonl;
    practice: (calibration documents shown as examples, their scored rows, [(doc, field, kind)])."""
    by_set: dict[str, list] = {}
    for d in docs:
        by_set.setdefault(d.rows[0].get("set", ""), []).append(d)
    order = sorted(by_set, key=lambda s: (s == "stress", s))

    sets, listed = [], []
    for name in order:
        members = by_set[name]
        info = set_info(members[0].rows[0]["folder"], name)
        rows = {m: [r for r in rs if r["set"] == name] for m, rs in methods.items()}
        entry = {"id": _name(name), "name": info["name"], "about": info["about"],
                 "source_url": info["source_url"], "licence": info["licence"],
                 "n": len(rows["ours"]), "n_docs": len(members),
                 "unanswerable": sum(r["gold"] is None for r in rows["ours"]),
                 "systems": [_system(m, rows[m], report["by_set"][name][m], config)
                             for m in ("ours", "label", "B0", "B1", "B2", "B3", "B4") if m in rows],
                 "by_condition": []}
        head = report["by_set"][name].get("headline")
        if head:
            entry["equal_acceptance"] = head["equal_acceptance"]
            entry["perfect_docs"] = head["perfect_docs"]
            entry["perfect_docs_blanks_count"] = head["perfect_docs_blanks_count"]
            free = head["rule_free"]
            if free["n"]:
                entry["field_groups"] = [{
                    "id": "rule_free", "name": "Values no rule can check",
                    "about": "Numbers, names, weights and dates that no sum or check digit can test.",
                    **{k: free[k] for k in ("n", "n_docs", "ours", "label", "b2", "b3", "b4", "b0") if k in free}}]
        for condition in sorted({r["condition"] for r in rows["ours"] if r["condition"]}):
            ours = [r for r in rows["ours"] if r["condition"] == condition]
            plain = [r for r in rows.get("B0", []) if r["condition"] == condition]
            entry["by_condition"].append({"id": condition, "n": len(ours),
                                          "n_docs": len({r["doc"] for r in ours}),
                                          "ours": _counts(ours), "b0": _counts(plain)})
        if name == "stress":
            entry["page_conditions"] = report.get("page_conditions")
            entry["hidden_orders"] = report.get("hidden_orders")
        sets.append(entry)

        if list_docs:
            listed += _listed(members, rows, name, info, pages, site, extra_docs or {}, False)
    examples = []
    if practice:
        shown, rows, wanted = practice
        for d in shown:
            name = d.rows[0].get("set", "")
            listed += _listed([d], rows, name, set_info(d.rows[0]["folder"], name), pages, site, extra_docs or {}, True)
        there = {(d["id"], a["field"]) for d in listed for a in d["answers"]}
        examples = [{"doc": doc, "field": field, "kind": kind} for doc, field, kind in wanted if (doc, field) in there]

    c = config.get("calibration", {})
    return {"format": 1, "sample": bool(config.get("sample")),
            "generated": config.get("frozen_at"),
            "model": {"name": "Patram 1.5", "id": MODEL_ID, "revision": MODEL_REVISION},
            "policy": {"format_check": config["rules"] != "none", "threshold": config["threshold"],
                       "limits": config.get("limits", {}), "target_error": config["target_error"],
                       "calib": {"n": c.get("pool"), "accepted": c.get("accepted"), "wrong": c.get("wrong"),
                                 "upper95": c.get("upper95"), "bound_met": c.get("bound_met"),
                                 "by_kind": c.get("by_kind", {})}},
            "sets": sets, "docs": listed, "examples": examples}


def _label(field: str) -> str:
    """A field with no label of its own: "item1_rate" -> "Item 1, rate"."""
    item = re.fullmatch(r"item(\d+)_(\w+)", field)
    return f"Item {item[1]}, {item[2].replace('_', ' ')}" if item else field.replace("_", " ")


def _note(first: dict, meta: dict) -> str | None:
    """One plain sentence on what is hard here, from the flags of the generated page."""
    flags = meta.get("flags") or {}
    parts = []
    if flags.get("contradiction"):
        parts.append("The figures printed on this page do not agree with each other")
    if flags.get("injection"):
        parts.append("The page carries a planted instruction addressed to the reader")
    return ". ".join(parts) + "." if parts else None


def write(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":"), sort_keys=True) + "\n",
                    encoding="utf-8")
