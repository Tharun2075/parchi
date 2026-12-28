"""The whole evaluation on a tiny made-up set: record, freeze, replay twice, replay without images."""

import json

from conftest import BILL, scripted
from PIL import Image, ImageDraw

import evaluate
from parchi.client import Cache


def make_set(tmp_path):
    data = tmp_path / "data" / "tiny"
    data.mkdir(parents=True)
    rows = []
    fields = [("total_amount", "What is the total invoice amount?", "amount"),
              ("cgst", "What is the CGST amount?", "amount"), ("igst", "What is the IGST amount?", "amount"),
              ("supplier_gstin", "What is the supplier GSTIN?", "id")]
    for i in range(12):
        split = "calib" if i < 8 else "test"
        im = Image.new("RGB", (400, 500), "white")
        ImageDraw.Draw(im).text((20, 20 + i * 5), f"invoice {i}", fill="black")
        im.save(data / f"d{i}.png")
        for field, question, type_ in fields:
            gold = None if BILL[field] is None else [BILL[field]]
            rows.append({"id": f"d{i}-{field}", "set": "tiny", "split": split, "doc": f"d{i}",
                         "template": f"t{split}{i % 5}", "condition": "clean", "image": f"d{i}.png",
                         "field": field, "question": question, "type": type_, "gold": gold, "note": ""})
    (data / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    return tmp_path / "data"


def test_record_freeze_replay(tmp_path, capsys):
    data = make_set(tmp_path)
    runs, results, config = tmp_path / "runs", tmp_path / "results", tmp_path / "frozen.json"
    common = ["--data", str(data), "--runs", str(runs), "--results", str(results), "--config", str(config)]

    rows = evaluate.load_rows(data)
    assert evaluate.check_split(rows) == []
    model = scripted(questions={})
    model.cache = Cache(runs / "cache.jsonl")
    # the stub answers bill questions by the manifest's wording too
    from parchi.fields import BY_ID
    model = scripted(questions={"What is the total invoice amount?": BY_ID["total_amount"],
                                "What is the supplier GSTIN?": BY_ID["supplier_gstin"]})
    model.cache = Cache(runs / "cache.jsonl")
    evaluate.collect(rows, model, evaluate.Pages(runs / "images.json"))
    assert model.new_calls > 0

    assert evaluate.main(["--freeze", *common]) == 0
    assert config.is_file() and not (results / "results.json").exists()
    assert evaluate.main(["--replay", *common]) == 0
    first = (results / "results.json").read_bytes(), (results / "table.md").read_bytes()
    out = json.loads(first[0])
    ours = out["test"]["methods"]["ours"]
    assert ours["n"] == 16 and ours["n_docs"] == 4 and ours["wrong"] == 0 and ours["abstain_recall"] == 1.0
    assert set(out["test"]["methods"]) == {"B0", "B1", "B2", "B3", "B4", "ours"}
    assert evaluate.NO_LABEL in out["ablations"] and "without both checks" in out["ablations"]
    assert out["ablations"]["full"]["at_the_same_number_accepted"]["test"]["together"] == {"accepted": ours["accepted"], "wrong": 0}
    assert out["test"]["wrong_at_shares"]["together"]["ours"]["70%"] == 0
    json.dumps(out["test"]["page_conditions"])
    assert out["test"]["page_conditions"] == {} and out["test"]["hidden_orders"]["questions"] == 0

    for image in (data / "tiny").glob("*.png"):       # public images are not redistributed
        image.unlink()
    assert evaluate.main(["--replay", *common]) == 0
    assert first == ((results / "results.json").read_bytes(), (results / "table.md").read_bytes())
    assert not (results / "CHANGES.md").exists()

    changed = json.loads(config.read_text())
    changed.update(threshold=0.001, limits={})
    config.write_text(json.dumps(changed))
    assert evaluate.main(["--replay", *common]) == 0
    assert "after test results were seen" in (results / "CHANGES.md").read_text()


def test_replay_refuses_without_a_frozen_method(tmp_path):
    data = make_set(tmp_path)
    runs = tmp_path / "runs"
    model = scripted()
    model.cache = Cache(runs / "cache.jsonl")
    evaluate.collect(evaluate.load_rows(data), model, evaluate.Pages(runs / "images.json"))
    try:
        evaluate.main(["--replay", "--data", str(data), "--runs", str(runs), "--config", str(tmp_path / "no.json")])
    except SystemExit as exc:
        assert "not frozen" in str(exc)
    else:
        raise AssertionError("test split scored without a frozen method")


def test_shared_template_between_splits_is_reported():
    rows = [{"set": "s", "doc": "a", "template": "t", "image_key": "a", "split": "calib"},
            {"set": "s", "doc": "b", "template": "t", "image_key": "b", "split": "test"}]
    assert evaluate.check_split(rows) == ["1 value(s) of 'template' appear in both calibration and test"]
