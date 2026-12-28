"""Usual names of each asked field on Indian bills, challans, lorry receipts, orders and power bills.
Written 2026-12-28 10:47Z from general knowledge, before any answer to a backward question was seen. Do not tune."""
import re
# "=x": only when the label is exactly x (short words that also stand inside other labels)
N = {
"total_amount": "grand total|total amount|invoice total|bill total|bill amount|net amount|net payable|amount payable|total payable|payable|invoice value|total value|total due|amount due|current bill|net bill|balance due|order total|order value|to pay|total rs|total inr|total freight|=total|=amount|=rs|=net total|total invoice|total bill|total order",
"vehicle_number": "vehicle|truck|lorry no|lorry number|=lorry|veh no|motor vehicle|registration no",
"supplier_gstin": "gstin|gst no|gst number|gst in|gst reg|gst registration|=gst|gst tin",
"buyer_gstin": "gstin|gst no|gst number|gst in|gst reg|gst registration|=gst|gst tin",
"invoice_number": "invoice no|invoice number|inv no|inv number|=invoice|=no|=number|bill no|bill number|=bill|tax invoice no|=sl no|serial no|cash memo no|memo no|voucher no|=invoice id|document no",
"invoice_reference": "invoice no|invoice number|inv no|party invoice|=invoice|invoice ref|reference invoice|against invoice|party inv|bill no|=ref no|=reference",
"invoice_date": "invoice date|inv date|=date|=dated|=dt|date of invoice|bill date|date of issue|issue date|invoice dt",
"taxable_value": "taxable|sub total|subtotal|total before tax|assessable value|=total|=basic amount|basic value|amount before tax|net value|value of goods|=amount|=total amount",
"po_number": "po no|po number|p o no|p o number|purchase order|order no|order number|=po|=order|buyer s order|your order|against order|po ref|order ref",
"po_date": "po date|p o date|order date|=date|=dated|date of order|purchase order date|=dt",
"due_date": "due date|payment due|pay by|due on|due by|last date|payable by|pay before|=due",
"buyer_name": "buyer|bill to|billed to|=m s|=to|customer|=name|party|consignee|ship to|sold to|despatched to|dispatched to|deliver to|delivered to|messrs|consumer name|client|receiver|recipient|invoice to|bill for",
"supplier_name": "supplier|vendor|seller|=from|sold by|issued by|=for|consignor|company|=m s|transporter|=to|proprietor|tax invoice|authorised signatory|name of supplier|manufacturer|bill from|delivery challan",
"discount_amount": "discount|=disc|less discount|trade disc|cash disc|rebate|disc amt|disc amount|=less",
"eway_bill_number": "e way|eway|ewb|way bill",
"lr_number": "lr no|l r no|gr no|g r no|lr number|gr number|lorry receipt|consignment no|consignment note|docket no|=lr|=gr|=l r|=g r|bilty|g r l r|l r g r|goods receipt|cn no|c n no|=no",
"lr_date": "=date|=dated|=dt|lr date|gr date|l r date|g r date|booking date|date of booking|consignment date",
"actual_weight": "actual w|actual weight|act wt|actual|=weight|=wt",
"charged_weight": "charged w|chargeable|charge wt|charge weight|chg wt|charged|billed weight",
"consignee_name": "consignee|=to|receiver|deliver to|delivery to|ship to|=m s",
"consignor_name": "consignor|=from|sender|shipper|=m s",
"challan_number": "challan no|challan number|dc no|d c no|dc number|=challan|=dc|delivery note no|delivery challan|=no|=number|dn no",
"challan_date": "=date|=dated|=dt|challan date|dc date|d c date|delivery date|date of challan|despatch date|dispatch date",
"net_weight": "net weight|net wt|net kg|=net|=nett|nett w",
"gross_weight": "gross|=laden weight|loaded weight|laden wt",
"tare_weight": "tare|unladen|empty weight|empty wt",
"delivery_date": "delivery date|deliver by|delivery by|delivery due|date of delivery|required by|expected delivery|delivery before|deliver on|=delivery|delivery schedule|need by",
"seal_number": "seal",
"consumer_number": "consumer no|consumer number|service no|service number|service consumer|account no|account number|customer id|customer no|ca no|ca number|k no|usc no|connection no|consumer id|=consumer|=account|rr no|contract account",
"bill_date": "bill date|date of bill|=date|=dated|billing date|issue date|date of issue|invoice date",
"bill_number": "bill no|bill number|=bill|invoice no|invoice number|=no|bill id",
"present_reading": "present|current reading|closing reading|curr reading|new reading|final reading|latest reading",
"previous_reading": "previous|past reading|opening reading|prev reading|old reading|last reading|initial reading",
"reading_date": "reading date|date of reading|meter read|read date|present reading date|=date|reading on|reading taken",
"sanctioned_load": "sanctioned|=load|=load kw|contract load|contracted load|contract demand|sanction load",
"connected_load": "connected|=load|=load kw",
"cgst": "cgst|central gst|central tax|=c gst|central goods",
"sgst": "sgst|state gst|state tax|=s gst|utgst|state goods",
"igst": "igst|integrated gst|integrated tax|=i gst|integrated goods",
"advance_amount": "advance|adv paid|=adv|amount paid|amount received|less paid|=paid|=received",
"advance_paid": "advance|adv paid|=adv|amount paid|amount received|less paid|=paid|=received",
"balance_amount": "balance|amount due|to pay|=due|net payable",
"amount_in_words": "in words|=rupees|=words|amount words|amount chargeable",
"packages": "packages|pkgs|pkg|packets|=pcs|=nos|articles|no of pack|no of boxes|no of bags|=qty|=quantity",
"quotation_date": "quotation date|quote date|qtn date|quotation dt|=date|=dated|quotation dated",
"quotation_number": "quotation|quote|qtn|=ref no|your ref|offer no",
"security_deposit": "security|deposit",
"weighment_slip_number": "weighment|weigh slip|slip no|weighbridge|=slip|ticket no|wb no|kanta",
"round_off": "round|r off|rounding",
"from_city": "=from|origin|booking station|from station|from city|loading point|=station|source|booked from|place of loading|dispatch from",
"to_city": "=to|destination|to station|to city|unloading point|delivery at|delivery station|place of delivery",
"freight_amount": "freight|=hire|lorry hire|truck hire|transport charges",
"meter_number": "meter no|meter number|meter sl|meter serial|=meter|meter id",
"units_consumed": "units|consumption|energy consumed|=kwh|consumed",
"arrears": "arrear|previous balance|previous due|old balance|outstanding|past dues|previous dues",
"qty": "qty|quantity|=nos|=pcs|=units|=no",
"rate": "rate|unit price|price|=mrp|cost per",
"amount": "amount|=total|=value|=amt|taxable value|line total|=rs|total price",
"hsn": "hsn|=sac|hs code",
}
def norm(s): return " ".join(w for w in re.sub(r"[^a-z0-9]+", " ", str(s).lower()).split() if not w.isdigit())
def judge(field, value, reply, names=N):
    """'' fits, 'other' another label, 'not printed', 'echo' only the value or nothing came back (says nothing, not a flag)."""
    r = norm(reply); f = re.sub(r"^item\d+_", "", field)
    if "not printed" in r: return "not printed"
    v = norm(value); squash = lambda s: re.sub(r"[^a-z0-9]", "", str(s).lower())
    if not r or r == v or squash(reply) == squash(value): return "echo"
    for n in names[f].split("|"):
        if n.startswith("="):
            if r == norm(n[1:]) or r in (norm(n[1:]) + " rs", norm(n[1:]) + " inr"): return ""
        elif re.search(r"\b" + re.escape(norm(n)), r): return ""
    return "other"
