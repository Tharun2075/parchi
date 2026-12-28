"""The purchase-bill fields a clerk types into the books."""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import label_names


@dataclass(frozen=True)
class Field:
    id: str
    label: str
    type: str
    question: str


BILL_FIELDS = [
    Field("supplier_name", "supplier name", "text", "What is the name of the supplier who issued this bill?"),
    Field("supplier_gstin", "supplier GSTIN", "id", "What is the GSTIN of the supplier?"),
    Field("buyer_name", "buyer name", "text", "What is the name of the buyer this bill is made out to?"),
    Field("buyer_gstin", "buyer GSTIN", "id", "What is the GSTIN of the buyer?"),
    Field("invoice_number", "invoice number", "id", "What is the invoice number?"),
    Field("invoice_date", "invoice date", "date", "What is the invoice date?"),
    Field("taxable_value", "taxable value", "amount", "What is the total taxable value?"),
    Field("cgst", "CGST amount", "amount", "What is the CGST amount?"),
    Field("sgst", "SGST amount", "amount", "What is the SGST amount?"),
    Field("igst", "IGST amount", "amount", "What is the IGST amount?"),
    Field("round_off", "round off", "amount", "What is the round off amount?"),
    Field("total_amount", "total amount", "amount", "What is the grand total amount of the bill?"),
    Field("amount_in_words", "amount in words", "text", "What is the total amount in words?"),
]
BY_ID = {f.id: f for f in BILL_FIELDS}
# names other parts of the project might use for the same field
ALIASES = {"total": "total_amount", "grand_total": "total_amount", "invoice_no": "invoice_number",
           "date": "invoice_date", "taxable": "taxable_value", "vendor_name": "supplier_name",
           "vendor_gstin": "supplier_gstin", "cgst_amount": "cgst", "sgst_amount": "sgst",
           "igst_amount": "igst", "total_in_words": "amount_in_words", "words": "amount_in_words"}


# Identifiers: on one paper no two of them can be the same number.
ID_FIELDS = {"supplier_gstin", "buyer_gstin", "invoice_number", "po_number", "challan_number", "lr_number",
             "eway_bill_number", "vehicle_number", "seal_number", "quotation_number", "weighment_slip_number",
             "consumer_number", "meter_number"}
DATE_FIELDS = {"invoice_date", "due_date", "po_date", "challan_date", "lr_date", "bill_date", "delivery_date",
               "quotation_date", "reading_date"}

# How a question names a field of a business paper. Totals, plain dates, names and addresses are left out on
# purpose: shop receipts have them too, and there one amount is printed under several labels.
_NAMED = [(field, re.compile(rf"\b(?:{words})\b")) for field, words in {
    "buyer_gstin": r"(?:buyer|customer|consignee|recipient)(?: s)? gst(?:in| no| number)|gst(?:in| no| number) of the "
                   r"(?:buyer|customer|consignee|recipient)",
    "supplier_gstin": r"gst(?:in| no| number)",
    "invoice_number": r"invoice (?:number|no)", "invoice_date": r"invoice date|date of the invoice",
    "bill_number": r"bill (?:number|no)", "bill_date": r"bill date|date of the bill",
    "due_date": r"due date", "taxable_value": r"taxable (?:value|amount)",
    "po_number": r"(?:purchase order|po) (?:number|no)", "po_date": r"(?:purchase order|po) date|date of the purchase order",
    "challan_number": r"challan (?:number|no)", "challan_date": r"challan date|date of the challan",
    "lr_number": r"(?:lorry receipt|lr|gr)(?: lr)?(?: gr)? (?:number|no)", "lr_date": r"(?:lr|gr) date|booking date",
    "eway_bill_number": r"e ?way bill(?: number| no)?", "vehicle_number": r"(?:vehicle|truck|lorry) (?:number|no)",
    "seal_number": r"seal (?:number|no)", "quotation_number": r"quotation (?:number|no)",
    "quotation_date": r"quotation date|date of the quotation",
    "consumer_number": r"consumer(?: service)? (?:number|no)", "meter_number": r"meter (?:number|no)",
    "present_reading": r"present (?:meter )?reading", "previous_reading": r"previous (?:meter )?reading",
    "sanctioned_load": r"sanctioned load", "connected_load": r"connected load", "units_consumed": r"units (?:were )?consumed",
    "net_weight": r"net weight", "gross_weight": r"gross weight", "tare_weight": r"tare weight",
    "actual_weight": r"actual weight", "charged_weight": r"(?:charged|chargeable) weight",
    "consignee_name": r"consignee", "consignor_name": r"consignor",
    "cgst": r"cgst", "sgst": r"sgst", "igst": r"igst", "round_off": r"round off",
    "discount_amount": r"discount amount", "advance_amount": r"advance amount", "security_deposit": r"security deposit",
    "amount_in_words": r"in words", "hsn": r"hsn(?: code)?",
}.items()]


def known_field(name: str | None, question: str = "") -> str | None:
    """The field of a business paper an answer is for, if we know the labels such papers print for it.
    name: what the asker calls the field. Without a name, the question must name one field and no other."""
    if name:
        name = re.sub(r"^item\d+_", "", name)
        return name if name in label_names.N else None
    text = " ".join(re.sub(r"[^a-z0-9]+", " ", question.casefold()).split())
    found = []
    for field, words in _NAMED:              # words already taken by a longer name do not count twice
        if words.search(text):
            found.append(field)
            text = words.sub(" ", text)
    return found[0] if len(found) == 1 else None


def paper_kind(name: str | None) -> str:
    """Which limit an answer falls under: what the asker calls the field tells the kind of paper."""
    return "business paper" if name and known_field(name) else "any other paper"


def field_id(name: str) -> str:
    return ALIASES.get(name, name)
