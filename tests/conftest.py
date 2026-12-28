import pytest
from PIL import Image, ImageDraw

from parchi.client import Model, StubBackend

# what a model that reads this bill correctly would say
BILL = {
    "supplier_name": "Sharma Traders", "buyer_name": "Gupta Stores",
    "supplier_gstin": "27AAPFU0939F1ZV", "buyer_gstin": "29AAGCB7383J1Z4",
    "invoice_number": "ST/2026/118", "invoice_date": "05-12-2026", "taxable_value": "10,000.00",
    "cgst": "900.00", "sgst": "900.00", "igst": None, "round_off": None, "total_amount": "11,800.00",
    "amount_in_words": "Rupees Eleven Thousand Eight Hundred Only",
}


# the label printed beside each value
LABELS = {"supplier_name": "Supplier", "buyer_name": "Buyer", "supplier_gstin": "GSTIN", "buyer_gstin": "Buyer GSTIN",
          "invoice_number": "Invoice No.", "invoice_date": "Invoice Date", "taxable_value": "Taxable Value",
          "cgst": "CGST @ 9%", "sgst": "SGST @ 9%", "total_amount": "Grand Total", "amount_in_words": "Amount in words"}


def scripted(bill=BILL, questions=None, labels=LABELS):
    """A stub model: `bill` is what it answers, `labels` what it names when a value is handed back.
    CGST and SGST print the same amount, so the label question about that amount names the one asked last."""
    from parchi.fields import BILL_FIELDS

    by_question = {f.question: f for f in BILL_FIELDS}
    by_question.update(questions or {})

    def answer(req):
        if req.kind == "r8":
            value = req.prompt.split('value "')[1].split('"?')[0]
            named = [labels[k] for k, v in bill.items() if v == value and k in labels]
            return " / ".join(named) or "not printed"
        field = next((f for q, f in by_question.items() if q in req.prompt), None)
        value = bill.get(field.id) if field else None
        return "I don't know" if value is None else str(value)

    return Model(StubBackend(answer))


@pytest.fixture
def bill_image(tmp_path):
    im = Image.new("RGB", (600, 800), "white")
    draw = ImageDraw.Draw(im)
    for i, (k, v) in enumerate(BILL.items()):
        draw.text((30, 30 + i * 30), f"{k}: {v}", fill="black")
    path = tmp_path / "bill.png"
    im.save(path)
    return path
