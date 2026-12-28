"""One more way to use Patram, on practice pages only: write out the page and put [unclear] where a character cannot be read.
No rule comes from it. Count the recorded replies:  python bench/unclear.py
Ask Patram again (about 40 minutes):                python bench/unclear.py --server http://127.0.0.1:8000"""
import json, sys, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

TOP = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOP / "src"))
OUT = TOP / "results/unclear/replies.jsonl"
PROMPT = "Read and transcribe all text on this page. Where a character cannot be read for certain, write [unclear] in its place."
ROWS = [r for r in map(json.loads, open(TOP / "data/stress/manifest.jsonl")) if r["split"] == "calib"]


def ask(server):
    from parchi.client import Request, VLLMBackend
    from parchi.page import load_document
    back = VLLMBackend(server, "patram")

    def one(d):
        t = time.time()
        page = load_document(TOP / "data/stress" / d[1])[0]
        text = back.generate(Request("ocr", PROMPT, page.ref, 2000, 0.0, 0, False)).text
        return {"doc": d[0], "text": text, "s": round(time.time() - t, 2)}

    docs = sorted({(r["doc"], r["image"]) for r in ROWS})
    with ThreadPoolExecutor(6) as ex:
        replies = list(ex.map(one, docs))
    OUT.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in replies))


def count():
    from parchi.scoring import is_correct
    said = {r["id"]: r["value"] for r in map(json.loads, open(TOP / "results/predictions.jsonl"))}
    misread = [r for r in ROWS if r["gold"] and said[r["id"]] and not is_correct(said[r["id"]], r["gold"], r["type"])]
    replies = {r["doc"]: r["text"] for r in map(json.loads, open(OUT))}
    hidden = {r["doc"]: r["field"] for r in ROWS if "unreadable" in r["note"]}
    marked = {d: t.count("[unclear]") for d, t in replies.items() if "[unclear]" in t}
    return {"papers": len(replies), "papers_with_a_value_hidden_under_ink": len(hidden), "papers_marked": len(marked),
            "marks": sum(marked.values()), "marked_and_hidden": len(set(marked) & set(hidden)),
            "misread_values": len(misread), "misread_values_on_marked_papers": sum(r["doc"] in marked for r in misread),
            "marked_papers": {d: {"marks": n, "hidden_value": hidden.get(d)} for d, n in sorted(marked.items())}}


if __name__ == "__main__":
    if "--server" in sys.argv:
        ask(sys.argv[sys.argv.index("--server") + 1])
    said = count()
    (OUT.parent / "count.json").write_text(json.dumps(said, indent=1) + "\n")
    print(json.dumps(said, indent=1))
