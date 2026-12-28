import io
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

import pytest
from conftest import BILL, scripted
from PIL import Image

from parchi.api import read_document
from parchi.client import Cache, MissingCall, Model, Request, Response, StubBackend, _group_tokens
from parchi.page import BadInput, ImageRef, Page, load_document
from parchi.policy import DEFAULT_CONFIG
from parchi.server import handler_for


def by_field(result):
    return {a["field"]: a for a in result["answers"]}


def test_clean_bill_is_accepted(bill_image):
    out = by_field(read_document(scripted(), bill_image, "bill", config=DEFAULT_CONFIG))
    for name in ("total_amount", "cgst", "supplier_gstin", "invoice_date", "invoice_number"):
        assert out[name]["status"] == "accept", (name, out[name])
        assert out[name]["value"] == BILL[name]
    assert out["igst"]["status"] == "abstain" and out["igst"]["value"] is None


def test_contradicting_total_goes_to_a_person(bill_image):
    bill = {**BILL, "total_amount": "11,300.00", "amount_in_words": None}
    out = by_field(read_document(scripted(bill), bill_image, "bill", config=DEFAULT_CONFIG))
    assert out["total_amount"]["status"] == "review"
    assert any("Total does not equal" in r for r in out["total_amount"]["reasons"])


@pytest.mark.parametrize("size,colour", [((600, 800), "white"), ((600, 800), "black"), ((1, 1), "white"),
                                         ((3000, 20), "white")])
def test_blank_and_tiny_pages_are_not_sent_to_the_model(tmp_path, size, colour):
    path = tmp_path / "x.png"
    Image.new("RGB", size, colour).save(path)
    def explode(req):
        raise AssertionError("the model must not be called")
    out = read_document(Model(StubBackend(explode)), path, "bill", config=DEFAULT_CONFIG)
    assert {a["status"] for a in out["answers"]} == {"abstain"}
    assert all("blank" in r or "small" in r for a in out["answers"] for r in a["reasons"])


def test_picture_of_no_document_abstains(tmp_path):
    path = tmp_path / "noise.png"
    Image.effect_noise((300, 300), 90).convert("RGB").save(path)
    out = read_document(Model(StubBackend()), path, "ask", ["What is the total?"], DEFAULT_CONFIG)
    assert out["answers"][0]["status"] == "abstain"


@pytest.mark.parametrize("data", [b"", b"hello", b"%PDF-1.4 broken", b"\x89PNG\r\n\x1a\n\x00"])
def test_hostile_files_give_a_clear_message(data):
    with pytest.raises(BadInput):
        load_document(data)


@pytest.mark.parametrize("brand", [b"heic", b"mif1"])
def test_iphone_photo_gets_its_own_message(brand):
    with pytest.raises(BadInput, match="HEIC.*Save it as JPEG and try again"):
        load_document(b"\x00\x00\x00\x18ftyp" + brand + b"\x00" * 40)


def test_different_pages_name_their_values(tmp_path):
    path = tmp_path / "two.pdf"
    pages = [Image.effect_noise((300, 400), 90).convert("RGB") for _ in range(3)]
    pages[0].save(path, save_all=True, append_images=pages[1:])
    said = iter(("10.00", "12.00", "10.00"))

    def reply(req):
        text = next(said)
        return Response(text, [(text, -0.0001, [-0.0001, -9.0])], 0.1)
    out = read_document(Model(StubBackend(reply)), path, "ask", ["What is the total?"], DEFAULT_CONFIG)["answers"][0]
    assert out["status"] == "review"
    assert out["reasons"] == ["Different pages give different values (page 1: 10.00, page 2: 12.00, page 3: 10.00); "
                              "check which page you mean"]


def test_missing_file_and_empty_question(tmp_path, bill_image):
    with pytest.raises(BadInput):
        load_document(tmp_path / "nope.png")
    with pytest.raises(BadInput):
        read_document(scripted(), bill_image, "ask", ["   "], DEFAULT_CONFIG)


def test_pdf_pages(tmp_path):
    path = tmp_path / "two.pdf"
    pages = [Image.effect_noise((300, 400), 90).convert("RGB") for _ in range(2)]
    pages[0].save(path, save_all=True, append_images=pages[1:])
    loaded = load_document(path)
    assert len(loaded) == 2 and loaded[0].ref.key != loaded[1].ref.key
    assert max(loaded[1].ref.load().size) == 2000


def test_pdf_pages_can_be_drawn_from_many_threads(tmp_path):
    from concurrent.futures import ThreadPoolExecutor
    path = tmp_path / "four.pdf"
    pages = [Image.effect_noise((300, 400), 90).convert("RGB") for _ in range(4)]
    pages[0].save(path, save_all=True, append_images=pages[1:])
    loaded = load_document(path)
    alone = [p.ref.load().tobytes() for p in loaded]
    with ThreadPoolExecutor(8) as pool:
        together = list(pool.map(lambda i: loaded[i % 4].ref.load().tobytes(), range(24)))
    assert all(got == alone[i % 4] for i, got in enumerate(together))


def test_postscript_is_not_opened():
    eps = b"%!PS-Adobe-3.0 EPSF-3.0\n%%BoundingBox: 0 0 100 100\n%%EndComments\nshowpage\n"
    with pytest.raises(BadInput):
        load_document(eps)


def test_zoom_crop_and_key(bill_image):
    ref = load_document(bill_image)[0].ref
    band = ref.crop((0.0, 0.25, 1.0, 0.5), 2.0)
    assert band.load().size == (1200, 400) and band.key != ref.key
    assert Page.from_meta(load_document(bill_image)[0].meta()).ref.key == ref.key


def test_cache_records_and_replays(tmp_path):
    calls = []
    def answer(req):
        calls.append(req)
        return Response("₹5", [("₹5", -0.123456789)], 1.5)
    ref = ImageRef("abc")
    req = Request("r1", "what?", ref, logprobs=True)
    live = Model(StubBackend(answer), Cache(tmp_path / "c.jsonl"))
    first, key = live(req)
    live(req)
    assert len(calls) == 1
    again, same_key = Model(None, Cache(tmp_path / "c.jsonl"))(req)
    assert (again.text, again.tokens, same_key) == (first.text, first.tokens, key)
    assert req.key() != Request("r1", "what?", ImageRef("abd"), logprobs=True).key()
    assert req.key() != Request("r1", "why?", ref, logprobs=True).key()
    assert req.key() != Request("b3", "what?", ref, logprobs=True, temperature=0.7, seed=2).key()
    with pytest.raises(MissingCall):
        Model(None, Cache(tmp_path / "c.jsonl"))(Request("r1", "unseen", ref))


def test_cache_survives_a_cut_off_line(tmp_path):
    path = tmp_path / "c.jsonl"
    path.write_text('{"k":"a","text":"1"}\n{"k":"b","te')
    assert list(Cache(path).rows) == ["a"]


def test_rupee_sign_split_across_tokens():
    a, b, c = "₹".encode()[0:1], "₹".encode()[1:2], "₹".encode()[2:]
    assert _group_tokens([(a, -0.1), (b, -0.5, [-0.5, -1.0]), (c, -0.2), (b"5", -0.1)]) == [("₹", -0.5, [-0.5, -1.0]), ("5", -0.1, [])]


@pytest.fixture
def server():
    httpd = ThreadingHTTPServer(("127.0.0.1", 0), handler_for(scripted(), "127.0.0.1", DEFAULT_CONFIG))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{httpd.server_address[1]}"
    httpd.shutdown()
    httpd.server_close()


def post(url, data, headers={"X-Parchi": "1"}):
    try:
        with urllib.request.urlopen(urllib.request.Request(url, data, headers, method="POST")) as res:
            return res.status, json.load(res)
    except urllib.error.HTTPError as exc:
        return exc.code, json.load(exc)


def test_server(server, bill_image):
    assert b"Parchi" in urllib.request.urlopen(server + "/").read()
    assert urllib.request.urlopen(server + "/fonts/atkinson-400.woff2").read()[:4] == b"wOF2"
    for path in ("/fonts/../style.css", "/fonts/LICENSES.html"):
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(server + path)
    status, out = post(server + "/api/read?mode=bill", bill_image.read_bytes())
    assert all("kind" in a["signals"] for a in out["answers"])         # the page tells "read" from "blank" by it
    assert status == 200 and out["images"][0].startswith("data:image/jpeg")
    assert {a["status"] for a in out["answers"]} <= {"accept", "review", "abstain"}
    assert post(server + "/api/read?mode=bill", b"junk")[0] == 400
    assert post(server + "/api/read?mode=ask", bill_image.read_bytes())[0] == 400
    assert post(server + "/api/read?mode=nope", bill_image.read_bytes())[0] == 400
    assert post(server + "/api/read?mode=bill", b"junk", {})[0] == 403


def test_large_image_is_refused():
    buf = io.BytesIO()
    Image.new("1", (10000, 7000)).save(buf, "PNG")
    with pytest.raises(BadInput):
        load_document(buf.getvalue())


def test_every_call_sends_its_temperature(tmp_path):
    """The model repository's own default is 0.2, so 0 has to be sent, not left out."""
    from parchi.client import VLLMBackend
    path = tmp_path / "a.png"
    Image.new("RGB", (40, 40), "white").save(path)
    ref = load_document(path)[0].ref
    backend = VLLMBackend("http://127.0.0.1:9")
    for temperature in (0.0, 0.7):
        assert backend.body(Request("r1", "what?", ref, temperature=temperature))["temperature"] == temperature


def test_planner_lists_only_the_calls_not_recorded(tmp_path):
    from parchi.client import Planner
    model = Model(StubBackend(lambda req: Response("5", [], 0.1)), Cache(tmp_path / "c.jsonl"))
    ref = ImageRef("abc")
    known, new = Request("r1", "a?", ref), Request("r1", "b?", ref)
    model(known)
    plan = Planner(model)
    assert plan(known)[0].text == "5" and plan(new)[0].text == ""
    assert list(plan.wanted.values()) == [new] and model.new_calls == 1
