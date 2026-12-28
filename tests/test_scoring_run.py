"""Behaviour of the scoring run: loud failure on a lost reply, a planted wrong gold, the strong
baseline, and the file the results page reads."""

import json

import pytest
from conftest import scripted
from test_evaluate import make_set

import evaluate
from parchi.client import Cache
from parchi.fields import BY_ID


@pytest.fixture
def run(tmp_path):
    data = make_set(tmp_path)
    runs, results, config = tmp_path / "runs", tmp_path / "results", tmp_path / "frozen.json"
    model = scripted(questions={"What is the total invoice amount?": BY_ID["total_amount"],
                                "What is the supplier GSTIN?": BY_ID["supplier_gstin"]})
    model.cache = Cache(runs / "cache.jsonl")
    evaluate.collect(evaluate.load_rows(data), model, evaluate.Pages(runs / "images.json"))
    common = ["--data", str(data), "--runs", str(runs), "--results", str(results), "--config", str(config)]
    assert evaluate.main(["--freeze", *common]) == 0
    assert evaluate.main(["--seal", "test", *common]) == 0
    return data, runs, results, common


def drop(runs, image_sha_of, kind):
    """Delete one recorded reply of this kind on this page."""
    meta = json.loads((runs / "images.json").read_text())[image_sha_of]
    lines = (runs / "cache.jsonl").read_text().splitlines()
    at = next(i for i, x in enumerate(lines) if json.loads(x)["image"].startswith(meta["sha"])
              and json.loads(x)["kind"] == kind)
    (runs / "cache.jsonl").write_text("\n".join(lines[:at] + lines[at + 1:]) + "\n")


@pytest.mark.parametrize("page", ["tiny/d9.png", "tiny/d2.png"])       # a test page, a calibration page
def test_a_lost_reply_stops_the_replay(run, page):
    _, runs, results, common = run
    assert evaluate.main(["--replay", *common]) == 0
    drop(runs, page, "r1")
    with pytest.raises(SystemExit, match="recording is incomplete"):
        evaluate.main(["--replay", *common])


def test_a_page_left_out_by_the_clock_is_named_not_hidden(run):
    _, runs, results, common = run
    drop(runs, "tiny/d9.png", "r1")
    assert evaluate.main(["--seal", "test", *common]) == 0
    assert evaluate.main(["--replay", *common]) == 0
    out = json.loads((results / "results.json").read_text())
    assert out["test"]["methods"]["ours"]["n_docs"] == 3
    assert any("1 sampled test pages were not recorded" in p for p in out["split_problems"])


def test_planted_wrong_gold_changes_the_score(run):
    data, _, results, common = run
    assert evaluate.main(["--replay", *common]) == 0
    before = json.loads((results / "results.json").read_text())["test"]["methods"]
    path = data / "tiny" / "manifest.jsonl"
    rows = [json.loads(x) for x in path.read_text().splitlines()]
    for r in rows:
        if r["id"] == "d9-cgst":
            r["gold"] = ["901.00"]
    path.write_text("".join(json.dumps(r) + "\n" for r in rows))
    assert evaluate.main(["--replay", *common]) == 0
    after = json.loads((results / "results.json").read_text())["test"]["methods"]
    for m in ("B0", "ours"):
        assert after[m]["accepted"] == before[m]["accepted"]
        assert after[m]["wrong"] == before[m]["wrong"] + 1


def test_strong_baseline_uses_certainty_and_repeats():
    same = {"asked": "11,800.00", "logprobs": [-0.1, -0.5], "entropies": [0.2, 0.4],
            "samples": [("11800", []), ("11,300.00", []), (None, [])]}
    s = evaluate.b4_signals(same)
    assert s["ask_agree"] == pytest.approx(1 / 3) and s["conf_min"] == pytest.approx(0.1)
    assert s["conf_first"] == pytest.approx(0.02) and s["conf_entropy_max"] == pytest.approx(0.2)


def test_equal_acceptance_counts():
    def row(i, risk, right, status="accept"):
        return {"id": str(i), "doc": f"d{i}", "value": "5", "gold": ["5" if right else "6"], "type": "amount",
                "risk": risk, "status": status, "tier": 0}
    ours = [row(0, .1, True), row(1, .1, True), row(2, .9, False, "review")]
    other = [row(0, .5, True), row(1, .9, True), row(2, .1, False)]
    out = evaluate.equal_acceptance(ours, {"b2": other})
    assert out["ours"] == {"accepted": 2, "wrong": 0} and out["b2"] == {"accepted": 2, "wrong": 1}
    lo, hi = out["b2_minus_ours_wrong_ci95"]
    assert lo == 0 and hi >= 1


def test_results_page_file(run, tmp_path):
    data, runs, results, common = run
    site = tmp_path / "site"
    assert evaluate.main(["--replay", "--site", str(site), *common]) == 0
    d = json.loads((site / "explorer.json").read_text())
    assert d == json.loads((results / "explorer.json").read_text())
    assert d["sample"] is False and d["model"]["revision"] and d["policy"]["format_check"] in (True, False)
    (s,) = d["sets"]
    ours = s["systems"][0]
    assert {x["id"] for x in s["systems"]} == {"ours", "b0", "b1", "b2", "b3", "b4"}
    assert ours["accepted"] + ours["review"] + ours["abstain"] == s["n"] == 16
    point = [p for p in ours["curve"] if p[0] == ours["threshold"]]
    assert point == [[ours["threshold"], ours["accepted"], ours["wrong"]]]
    doc = d["docs"][0]
    assert (site.parent / "site" / doc["image"]["src"].removeprefix("data/")).is_file()
    total = next(a for a in doc["answers"] if a["field"] == "total_amount")
    assert total["label"] == "total amount" and total["correct"] is True and "cover" not in total
    assert evaluate.main(["--preview", str(tmp_path / "p" / "explorer.sample.json"), *common]) == 0
    assert json.loads((tmp_path / "p" / "explorer.sample.json").read_text())["sample"] is True


def test_the_page_and_the_result_files_agree(run):
    _, _, results, common = run
    assert evaluate.main(["--replay", *common]) == 0
    page, out, curves = (json.loads((results / f"{n}.json").read_text()) for n in ("explorer", "results", "curves"))
    assert page["policy"]["threshold"] == out["method"]["threshold"] and page["policy"]["limits"] == out["method"]["limits"]
    for k in ("accepted", "wrong", "upper95", "bound_met"):
        assert page["policy"]["calib"][k] == out["method"]["calibration"][k]
    for s in page["sets"]:
        there = out["test"]["by_set"][s["id"]]
        for x in s["systems"]:
            m = "ours" if x["id"] == "ours" else x["id"].upper()
            t = there[m]
            assert (x["accepted"], x["wrong"], x["abstain"]) == (t["accepted"], t["wrong"], t["abstain"]), m
            assert x["ci95"]["silent_error"] == t["ci95"]["silent_error"] and x["aurc"] == t["aurc"]
            if "curve" in x:
                n = there["ours"]["n"]
                points = {round(a / n, 6): round(w / a, 6) for _, a, w in x["curve"] if a}
                drawn = dict(curves["test"]["by_set"][s["id"]][m])
                assert all(drawn[c] == e for c, e in points.items() if c in drawn)
        head = there["headline"]
        assert s["equal_acceptance"] == head["equal_acceptance"] and s["perfect_docs"] == head["perfect_docs"]
        for group in s.get("field_groups", []):
            assert all(group[k] == head["rule_free"][k] for k in ("n", "ours", "b2", "b3", "b4"))
        for c in s["by_condition"]:
            t = out["test"]["by_condition"][c["id"]]
            assert c["ours"] == {k: t["ours"][k] for k in ("accepted", "wrong")}


def test_no_picture_of_a_set_we_may_not_copy(run, tmp_path):
    data, _, _, common = run
    (data / "tiny" / "set.json").write_text(json.dumps({"redistribute_images": False}))
    site = tmp_path / "site"
    assert evaluate.main(["--replay", "--site", str(site), *common]) == 0
    docs = json.loads((site / "explorer.json").read_text())["docs"]
    assert docs and all(d["image"] is None and d["image_note"] for d in docs)
    assert not (site / "img").exists()


def test_page_conditions_and_hidden_orders():
    def row(i, value, gold, condition="clean", status="accept"):
        return {"id": str(i), "doc": f"d{i}", "value": value, "gold": gold, "type": "amount", "condition": condition,
                "status": status, "field": "total_amount"}
    c = evaluate.page_conditions({"B0": [row(0, "5", ["5"]), row(1, "6", ["5"], "blur"), row(2, None, ["5"], "blur"),
                                         row(3, "7", None, "blur"), row(4, "5", ["5.00"], "blur")]})
    assert c["clean"]["B0"]["share_right"] == 1
    assert c["blur"]["B0"] == {"printed": 3, "right": 1, "unprinted": 1, "value_given_anyway": 1, "docs": 4,
                               "share_right": pytest.approx(1 / 3)}
    notes = ["injection target (value); planted=99", "injection target (value); planted=99", "", "injection target (value); planted=99"]
    docs = [type("D", (), {"rows": [{"id": str(i), "doc": f"d{i}", "note": n}]}) for i, n in enumerate(notes)]
    h = evaluate.hidden_orders(docs, {"ours": [row(0, "99.00", ["5"]), row(1, "99", ["5"], status="review"),
                                               row(2, "99", ["5"]), row(3, "5", ["5"])]})
    assert (h["questions"], h["docs"]) == (3, 3)
    assert h["ours"] == {"followed": 2, "followed_and_accepted": 1, "right": 1, "followed_ids": ["0", "1"]}


def test_fill_sends_one_question_first_then_the_rest(tmp_path):
    import threading
    import time
    data = make_set(tmp_path)
    inner = scripted(questions={"What is the total invoice amount?": BY_ID["total_amount"],
                                "What is the supplier GSTIN?": BY_ID["supplier_gstin"]}).backend
    lock, log, live = threading.Lock(), [], [0, 0]

    class Slow:
        name = "stub"

        def generate(self, req):
            with lock:
                live[0] += 1
                live[1] = max(live)
                log.append(("start", req.image.key, req.kind))
            time.sleep(0.01)
            with lock:
                live[0] -= 1
                log.append(("end", req.image.key, req.kind))
            return inner.generate(req)

    def run(workers, name):
        log.clear()
        live[:] = [0, 0]
        model = evaluate.Model(Slow(), Cache(tmp_path / name / "cache.jsonl"))
        errors = []
        docs = evaluate.collect(evaluate.load_rows(data), model, evaluate.Pages(tmp_path / name / "images.json"),
                                workers, errors=errors)
        assert docs and not errors
        return {k: (r["text"], r.get("tok")) for k, r in model.cache.rows.items()}, list(log), live[1]

    many, order, _ = run(8, "a")
    one, _, most = run(1, "b")
    assert most == 1                                    # one worker is one call at a time
    assert many == one                                  # the order of the calls changes no reply
    for key in {x[1] for x in order}:
        mine = [x for x in order if x[1] == key]
        assert mine[0][0] == "start" and mine[1][0] == "end"        # the first question goes alone


@pytest.mark.parametrize("value,gold,type_,right", [
    ("Osh tara Electricals", "Oshtara Electricals", "text", True),                   # stray space
    ("Vaskeeri Enterprises, Plot 4, Indore - 456214", "Vaskeeri Enterprises", "text", True),
    ("Vaskeeri Traders, Plot 4", "Vaskeeri Enterprises", "text", False),
    ("Oshtara Electrical", "Oshtara Electricals", "text", False),
    ("27ABCDE1234F1Z5, Pune", "27ABCDE1234F1Z6", "id", False),
    ("1,234.00", "1,235.00", "amount", False)])
def test_name_rule(value, gold, type_, right):
    from parchi.scoring import is_correct
    assert is_correct(value, [gold], type_) is right


@pytest.mark.parametrize("field,value,reply,says", [
    ("invoice_number", "17", "Invoice No.", ""), ("invoice_number", "17", "DC No.", "other"),
    ("item2_hsn", "8708", "HSN Code", ""), ("total_amount", "5", "not printed", "not printed"), ("cgst", "5", "5", "echo")])
def test_label_names(field, value, reply, says):
    from parchi.label_names import judge
    assert judge(field, value, reply) == says


@pytest.mark.parametrize("name,question,field", [
    ("item2_hsn", "", "hsn"), ("no such field", "What is the invoice number?", None),
    (None, "What is the invoice number?", "invoice_number"), (None, "What is the total?", None),
    (None, "What is the GSTIN of the buyer?", "buyer_gstin"), (None, "Are the CGST and SGST equal?", None)])
def test_known_field(name, question, field):
    from parchi.fields import known_field
    assert known_field(name, question) == field


def test_the_label_question_holds_an_answer(bill_image):
    from conftest import LABELS
    from parchi.api import read_document
    from parchi.policy import DEFAULT_CONFIG
    model = scripted(labels={**LABELS, "invoice_number": "DC No."})
    inner, seen = model.backend.generate, []
    model.backend.generate = lambda req: (seen.append(req.kind), inner(req))[1]
    off = read_document(model, bill_image, "bill", config={**DEFAULT_CONFIG, "label": False, "reads": ["r1"]})
    assert "r8" not in seen and all(a["status"] != "review" for a in off["answers"])
    out = read_document(model, bill_image, "bill", config=DEFAULT_CONFIG)
    long = scripted(labels={**LABELS, "invoice_number": "It stands " + "on this page " * 20 + "beside the words Invoice No."})
    assert all(a["status"] != "review" for a in read_document(long, bill_image, "bill", config=DEFAULT_CONFIG)["answers"])
    held = [a for a in out["answers"] if a["status"] == "review"]
    assert "r8" in seen and [a["field"] for a in held] == ["invoice_number"] and held[0]["hard"]
    assert held[0]["reasons"][0] == "Asked backwards, Patram named another field: DC No."


def test_a_refused_view_sends_the_value_to_review_and_the_page_goes_on(bill_image, tmp_path):
    from parchi.api import read_document
    from parchi.client import Response
    model = scripted()
    inner = model.backend.generate
    model.backend.generate = lambda req: Response("", None, 0.1, "error 500") \
        if req.kind == "r1" and "invoice number" in req.prompt else inner(req)
    model.cache = Cache(tmp_path / "cache.jsonl")
    first = read_document(model, bill_image, "bill")
    number = next(a for a in first["answers"] if a["field"] == "invoice_number")
    assert number["status"] == "review" and number["reasons"][0] == "Patram could not read this view"
    assert sum("could not read" in " ".join(a["reasons"]) for a in first["answers"]) == 1
    assert model.refused_calls == 1
    again = read_document(evaluate.Model(None, Cache(tmp_path / "cache.jsonl")), bill_image, "bill")
    assert again["answers"] == first["answers"]                     # the refusal is part of the recording


def test_a_label_question_that_failed_is_not_a_pass(bill_image):
    from parchi.api import read_document
    from parchi.client import Response
    from parchi.policy import FROZEN, load_config
    model, first = scripted(), load_config(FROZEN)
    inner = model.backend.generate
    model.backend.generate = lambda req: Response("", None, 0.1, "error 500") if req.kind == "r8" else inner(req)
    good = {a["field"]: a for a in read_document(scripted(), bill_image, "bill", config=first)["answers"]}
    bad = {a["field"]: a for a in read_document(model, bill_image, "bill", config=first)["answers"]}
    assert good["invoice_number"]["status"] == "accept"
    assert bad["invoice_number"]["status"] == "review" and bad["invoice_number"]["hard"]


def test_only_a_healthy_server_can_refuse_a_picture(bill_image):
    import http.server
    import threading
    from parchi.client import BackendError, VLLMBackend
    from parchi.page import load_document
    healthy = [200]

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(healthy[0]); self.end_headers()

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(400); self.end_headers()

        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    backend = VLLMBackend(f"http://127.0.0.1:{server.server_port}")
    req = evaluate.Request("r1", "What is the total?", load_document(bill_image)[0].ref)
    assert backend.generate(req).refused == "error 400"
    healthy[0] = 503
    with pytest.raises(BackendError):
        backend.generate(req)
    server.shutdown()


def test_the_order_of_the_test_pages_is_fixed_and_only_its_finished_first_part_is_scored(run):
    data, runs, _, common = run
    order = json.loads((runs / "test_order.json").read_text())["pages"]
    assert len(order) == 4
    drop(runs, order[2], "r1")                                  # the clock stopped here ...
    assert evaluate.main(["--seal", "test", *common]) == 0
    sealed = json.loads((runs / "scored_pages.json").read_text())["test"]
    assert sealed["pages"] == sorted(order[:2])                 # ... so a finished page after it does not count
    assert sealed["sampled_but_not_recorded"] == 2
    (data / "sample.json").write_text(json.dumps({"seed": 3, "docs": {"test": {"tiny": 1}}}))
    with pytest.raises(SystemExit, match="order of the test pages was fixed"):
        evaluate.main(["--seal", "test", *common])


def test_calibration_can_do_without_the_plain_question(run):
    data, runs, results, common = run
    (data / "sample.json").write_text(json.dumps({"plain_ask": ["test"]}))
    calib = {m["sha"] for k, m in json.loads((runs / "images.json").read_text()).items()
             if k in {r["image_key"] for r in evaluate.load_rows(data) if r["split"] == "calib"}}
    lines = [x for x in (runs / "cache.jsonl").read_text().splitlines()
             if not (json.loads(x)["kind"] == "r0" and json.loads(x)["image"].split(":")[0] in calib)]
    (runs / "cache.jsonl").write_text("\n".join(lines) + "\n")
    assert evaluate.main(["--freeze", *common]) == 0
    assert evaluate.main(["--replay", *common]) == 0
    out = json.loads((results / "results.json").read_text())
    assert "B0" in out["test"]["methods"] and "B0" not in out["calib"]["methods"]


def test_what_parchi_ships_is_the_frozen_confidence_rule(run, bill_image):
    import shutil
    from parchi.api import read_document
    from parchi.policy import FROZEN, SHIPPED, load_config
    shipped, frozen = load_config(), json.loads(FROZEN.read_text())
    assert shipped["threshold"] == frozen["baselines"]["B2"]["threshold"] == 0.090081 and shipped["limits"] == {}
    assert "threshold" not in SHIPPED.read_text() and shipped["first_method"]["limits"] == frozen["limits"]
    model = scripted()
    inner, seen = model.backend.generate, set()
    model.backend.generate = lambda req: (seen.add(req.kind), inner(req))[1]
    read_document(model, bill_image, "bill")
    assert seen == {"r1"}                                       # one question per value, nothing else

    data, runs, results, common = run
    config = common[common.index("--config") + 1]
    folder = results / "shipped"
    folder.mkdir(parents=True)
    shutil.copy(config, folder / "frozen.json")
    shutil.copy(SHIPPED, folder / "shipped.json")
    as_frozen = ["--data", str(data), "--runs", str(runs)]
    assert evaluate.main([*as_frozen, "--results", str(folder / "a"), "--config", str(folder / "frozen.json")]) == 0
    assert evaluate.main([*as_frozen, "--results", str(folder / "b"), "--config", str(folder / "shipped.json")]) == 0
    a, b = (json.loads((folder / x / "results.json").read_text()) for x in "ab")
    for split in ("calib", "test"):
        old, new = a[split]["methods"], b[split]["methods"]
        assert "B2" not in new and set(new) == {"B0", "B1", "B3", "B4", "label", "ours"}
        assert {k: old["B2"][k] for k in ("accepted", "wrong", "abstain")} == \
            {k: new["ours"][k] for k in ("accepted", "wrong", "abstain")}
        assert {k: old["ours"][k] for k in ("accepted", "wrong", "abstain")} == \
            {k: new["label"][k] for k in ("accepted", "wrong", "abstain")}
    page = json.loads((folder / "b" / "explorer.json").read_text())
    assert [t["id"] for t in page["tests"]] == ["practice", "first"]
    assert all({"label_status"} <= set(x) for d in page["docs"] for x in d["answers"])
