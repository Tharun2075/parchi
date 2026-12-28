"""Invented business records. Everything here is made up; values are consistent by construction."""
import datetime as dt
from decimal import Decimal, ROUND_HALF_UP

B36 = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"
ALPHA = "ABCDEFGHJKLMNPQRSTUVWXYZ"


def gstin_check_digit(first14: str) -> str:
    total = 0
    for i, ch in enumerate(first14):
        p = B36.index(ch) * (2 if i % 2 else 1)
        total += p // 36 + p % 36
    return B36[(36 - total % 36) % 36]


def make_gstin(rng, code: str) -> str:
    # PAN part is impossible on purpose: "ZZ" prefix and a holder-type letter (4th) that does not exist.
    pan = "ZZ" + rng.choice(ALPHA) + rng.choice("XQY") + rng.choice(ALPHA) + f"{rng.randrange(10000):04d}" + rng.choice(ALPHA)
    body = f"{code}{pan}{rng.choice('123')}Z"
    return body + gstin_check_digit(body)


def q2(x) -> Decimal:
    return Decimal(x).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def inr(x, paise=True) -> str:
    x = q2(x)
    sign = "-" if x < 0 else ""
    whole, frac = f"{abs(x):.2f}".split(".")
    head, tail = whole[:-3], whole[-3:]
    groups = []
    while len(head) > 2:
        groups.insert(0, head[-2:])
        head = head[:-2]
    if head:
        groups.insert(0, head)
    return sign + ",".join(groups + [tail]) + (f".{frac}" if paise else "")


ONES = ("Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen Fifteen "
        "Sixteen Seventeen Eighteen Nineteen").split()
TENS = "_ _ Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety".split()


def _words(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + (f" {ONES[n % 10]}" if n % 10 else "")
    for size, name in ((10000000, "Crore"), (100000, "Lakh"), (1000, "Thousand"), (100, "Hundred")):
        if n >= size:
            return f"{_words(n // size)} {name}" + (f" {_words(n % size)}" if n % size else "")


def amount_words(n) -> str:
    return f"Rupees {_words(int(n))} Only"


# city, state, GST state code, PIN lead, regional language, vehicle prefix
CITIES = [("Nagpur", "Maharashtra", "27", "44", "mr", "MH"), ("Pune", "Maharashtra", "27", "41", "mr", "MH"),
          ("Surat", "Gujarat", "24", "39", "gu", "GJ"), ("Rajkot", "Gujarat", "24", "36", "gu", "GJ"),
          ("Coimbatore", "Tamil Nadu", "33", "64", "ta", "TN"), ("Madurai", "Tamil Nadu", "33", "62", "ta", "TN"),
          ("Warangal", "Telangana", "36", "50", "te", "TS"), ("Vijayawada", "Andhra Pradesh", "37", "52", "te", "AP"),
          ("Indore", "Madhya Pradesh", "23", "45", "hi", "MP"), ("Kanpur", "Uttar Pradesh", "09", "20", "hi", "UP"),
          ("Jaipur", "Rajasthan", "08", "30", "hi", "RJ"), ("Hubballi", "Karnataka", "29", "58", "", "KA")]
CODES = {"mr": "कर बीजक", "gu": "કર ભરતિયું", "ta": "வரி விலைப்பட்டியல்", "te": "పన్ను ఇన్వాయిస్", "hi": "कर चालान"}
LANG = {
    "mr": dict(tax_invoice="कर बीजक · ", desc="(तपशील)", total="/ एकूण", invoice="(बीजक)", bill="बिल", order="खरेदी आदेश", power="वीज देयक"),
    "gu": dict(tax_invoice="કર ભરતિયું · ", desc="(વિગત)", total="/ કુલ", invoice="(ભરતિયું)", bill="બિલ", order="ખરીદી ઓર્ડર", power="વીજળી બિલ"),
    "ta": dict(tax_invoice="வரி விலைப்பட்டியல் · ", desc="(விவரம்)", total="/ மொத்தம்", invoice="(விலைப்பட்டியல்)", bill="ரசீது", order="கொள்முதல் ஆணை", power="மின் கட்டண ரசீது"),
    "te": dict(tax_invoice="పన్ను ఇన్వాయిస్ · ", desc="(వివరణ)", total="/ మొత్తం", invoice="(ఇన్వాయిస్)", bill="బిల్లు", order="కొనుగోలు ఆర్డర్", power="విద్యుత్ బిల్లు"),
    "hi": dict(tax_invoice="कर चालान · ", desc="(विवरण)", total="/ कुल", invoice="(बीजक)", bill="बिल", order="क्रय आदेश", power="बिजली बिल"),
}
NOLANG = {k: "" for k in LANG["hi"]}

STEMS = ("Quorvane Zentavi Mirrovel Plumeora Karvelon Oshtara Nivrela Drumek Sarvolin Brimora Teksavi Velqora "
         "Jhilmora Pravolt Kinzari Tovanta Ulmera Yashvolt Morzeni Daxuma Ferrovia-K Gulmavi Hastrel Ivorane "
         "Lomqira Nuvatra Peravo Rinvolka Sundrova Vaskeeri Wynaro Aranvik Belqari Corvika Ekvanta").split()
TEST_STEMS = ("Vantrika Olvaris Quintrel Samvrel Dovanta Hexmora Jorqevi Kivrani Lumvesta Mervuni Nolvaro "
              "Pexmira Rovakin Sovrelli Tamvora Uvanthi Vexaro Wilvora Xanvira Yevolto Zumirva Braviken Crelvona "
              "Dhruvexa Elvoqa Fenvari Gorvessa Hilvanto Ixorvi Jaltrova Korvexa Lirvona Mothvari Nexvila Orvakta").split()
assert len(TEST_STEMS) == len(STEMS)  # same length: the random draws, and so everything but the names, stay put
TRADES = {
    "hardware": ("Hardware Stores", 18, [("MS Hex Bolt", ["M8x40", "M8x50", "M10x40", "M12x60"], "7318", "Kg", 85, 190),
                                        ("SS Door Hinge", ["3 inch", "4 inch", "5 inch"], "8302", "Pcs", 28, 95),
                                        ("GI Binding Wire", ["18G", "20G"], "7217", "Kg", 70, 110),
                                        ("Wood Screw", ["35x6", "50x8", "75x8"], "7318", "Box", 120, 420),
                                        ("Tower Bolt", ["6 inch", "8 inch", "10 inch"], "8302", "Pcs", 45, 160),
                                        ("Cutting Wheel", ["4 inch", "7 inch", "14 inch"], "6804", "Pcs", 18, 210)]),
    "electrical": ("Electricals", 18, [("FR Cable 90m", ["1.0 sqmm", "1.5 sqmm", "2.5 sqmm", "4.0 sqmm"], "8544", "Coil", 890, 3900),
                                       ("MCB SP C-curve", ["6A", "16A", "32A"], "8536", "Nos", 105, 260),
                                       ("LED Batten", ["20W", "36W", "40W"], "9405", "Nos", 160, 420),
                                       ("Modular Switch", ["6A 1way", "16A 1way", "6A 2way"], "8536", "Nos", 32, 140),
                                       ("Ceiling Fan 1200mm", ["brown", "white"], "8414", "Nos", 1150, 2400)]),
    "plumbing": ("Pipes and Fittings", 18, [("CPVC Pipe 3m", ["1/2 inch", "3/4 inch", "1 inch"], "3917", "Len", 190, 620),
                                            ("Brass Elbow", ["1/2 inch", "3/4 inch"], "7412", "Nos", 48, 135),
                                            ("Ball Valve", ["15mm", "20mm", "25mm"], "8481", "Nos", 110, 480),
                                            ("Solvent Cement", ["100 ml", "250 ml"], "3506", "Tin", 65, 240)]),
    "stationery": ("Stationers", 18, [("A4 Copier Paper", ["70 gsm", "75 gsm", "80 gsm"], "4802", "Ream", 210, 340),
                                      ("Box File", ["blue", "green"], "4820", "Nos", 55, 120),
                                      ("Ball Pen Pack of 10", ["blue", "black", "red"], "9608", "Pkt", 40, 95),
                                      ("Stapler Pin", ["No.10", "24/6"], "8305", "Box", 8, 35),
                                      ("Toner Cartridge", ["12A", "88A", "78A"], "8443", "Nos", 380, 1450)]),
    "grocery": ("Trading Company", 5, [("Sona Masuri Rice 26kg", ["raw", "steam"], "1006", "Bag", 1150, 1780),
                                       ("Toor Dal 30kg", ["grade A", "grade B"], "0713", "Bag", 3100, 4600),
                                       ("Turmeric Powder", ["500 g", "1 kg"], "0910", "Pkt", 95, 260),
                                       ("Jaggery Block", ["5 kg", "10 kg"], "1701", "Nos", 260, 720),
                                       ("Red Chilli Whole", ["Teja", "Byadgi"], "0904", "Kg", 180, 390)]),
    "packaging": ("Polymers", 18, [("LDPE Bag", ["8x10", "10x12", "12x16"], "3923", "Kg", 120, 185),
                                   ("BOPP Tape", ["48mm x 65m", "72mm x 65m"], "3919", "Roll", 28, 78),
                                   ("Corrugated Box", ["3 ply 12in", "5 ply 18in"], "4819", "Nos", 14, 66),
                                   ("Stretch Film Roll", ["18 inch", "20 inch"], "3920", "Roll", 210, 520)]),
}
BUYER_SUFFIX = ["Enterprises", "Constructions", "Agencies", "Institute of Skills", "Foods Pvt Ltd", "Engineering Works",
                "Distributors", "& Sons", "Infra Projects LLP", "Residency"]
STREETS = ["Plot 14, Sample Industrial Area", "Shop 7, Demo Market Yard", "D.No 4-21, Example Nagar", "22 Placeholder Road",
           "Unit 9, Mock Trade Centre", "3rd Cross, Specimen Colony", "H.No 118, Trial Layout", "Gala 5, Fictive Estate"]


def address(rng, city):
    name, state, code, pin, lang, veh = city
    return dict(addr=rng.choice(STREETS), city=name, state=state, code=code, pin=f"{pin}{rng.randrange(10000):04d}", lang=lang, veh=veh)


def company(rng, suffix, city, stem=None):
    stem = stem or rng.choice(STEMS)
    p = address(rng, city)
    p.update(name=f"{stem} {suffix}", stem=stem, gstin=make_gstin(rng, city[2]), phone=f"00000-{rng.randrange(100000):05d}",
             email=f"accounts@{stem.lower().replace('-', '')}.example")
    return p


DATEFMTS = ["%d/%m/%Y", "%d-%m-%Y", "%d-%b-%Y", "%d.%m.%y", "%d/%m/%y", "%d %b %Y", "%d-%b-%y"]


def invoice_no(rng, stem, date):
    ini = (stem[0] + stem[3]).upper()
    fy = date.year % 100 if date.month >= 4 else date.year % 100 - 1
    fy = f"{fy}-{fy + 1}"
    n = rng.randrange(3, 9800)
    return rng.choice([f"{ini}/{fy}/{n:05d}", f"INV-{date.year}-{n:04d}", f"{fy}/{n:04d}", f"{ini}{rng.choice('OIBSZ')}{n:05d}",
                       f"{ini}/{rng.choice('OQDB')}{rng.randrange(10)}/{n:04d}", f"GST-{ini}{n:06d}", f"{n:04d}/{fy}"])


def vehicle(rng, veh):
    return f"{veh} 00 {rng.choice(ALPHA)}{rng.choice(ALPHA)} {rng.randrange(1000, 9999)}"


def make_items(rng, trade, n, big):
    pool = [(f"{base} {size}", hsn, unit, lo, hi) for base, sizes, hsn, unit, lo, hi in TRADES[trade][2] for size in sizes]
    rng.shuffle(pool)
    items = []
    for desc, hsn, unit, lo, hi in pool[:n]:
        rate = q2(Decimal(rng.randrange(lo * 100, hi * 100, 5)) / 100)
        if rng.random() < 0.3:
            rate = q2(int(rate))
        qty = rng.randrange(2, 60) if hi > 800 else rng.randrange(5, 400)
        if big:
            qty *= rng.choice([7, 11, 23])
        items.append(dict(desc=desc, hsn=hsn, unit=unit, qty=qty, rate=rate, amount=q2(rate * qty)))
    return items


def record(rng, kind, n_items, handwritten=False, big=False, split="calib"):
    """A consistent record. `fields` holds the exact strings that get printed."""
    trade = rng.choice(list(TRADES))
    suffix, gst_rate, _ = TRADES[trade]
    scity = rng.choice(CITIES)
    intra = rng.random() < 0.65
    bcity = rng.choice([c for c in CITIES if c[2] == scity[2]]) if intra else rng.choice([c for c in CITIES if c[2] != scity[2]])
    stems = TEST_STEMS if split == "test" else STEMS  # no company name is in both splits
    s_stem, b_stem = rng.sample(stems, 2)
    sup = company(rng, suffix, scity, s_stem)
    buy = company(rng, rng.choice(BUYER_SUFFIX), bcity, b_stem)
    date = dt.date(2025, 10, 1) + dt.timedelta(days=rng.randrange(440))
    fmt = rng.choice(["%d/%m/%y", "%d/%m/%Y", "%d-%m-%y"] if handwritten else DATEFMTS)
    d = lambda x: x.strftime(fmt)
    f, items, taxes = {}, [], []
    meta = dict(kind=kind, trade=trade, rate=gst_rate, intra=intra, date=date.isoformat(), datefmt=fmt)

    if kind in ("invoice", "po", "challan"):
        items = make_items(rng, trade, n_items, big and kind != "challan")
        f.update(supplier_name=sup["name"], supplier_gstin=sup["gstin"], buyer_name=buy["name"], buyer_gstin=buy["gstin"])
    if kind in ("invoice", "po"):
        taxable = sum(i["amount"] for i in items)
        money = (lambda x: inr(x))
        f["taxable_value"] = money(taxable)
        if intra:
            half = q2(taxable * gst_rate / 200)
            tax_total = half * 2
            f["cgst"], f["sgst"] = money(half), money(half)
            for fld, label, long, hi in (("cgst", "CGST", "Central Tax", "केंद्रीय कर"), ("sgst", "SGST", "State Tax", "राज्य कर")):
                taxes.append(dict(field=fld, label=label, long=long, hi=hi, rate=f"{gst_rate / 2:g}"))
        else:
            tax_total = q2(taxable * gst_rate / 100)
            f["igst"] = money(tax_total)
            taxes.append(dict(field="igst", label="IGST", long="Integrated Tax", hi="एकीकृत कर", rate=f"{gst_rate:g}"))
        exact = taxable + tax_total
        total = exact.quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        ro = q2(total - exact)
        if ro:
            f["round_off"] = ("+" if ro > 0 else "") + inr(ro)
        f["total_amount"] = money(total)
        f["amount_in_words"] = amount_words(total)
    if kind == "invoice":
        f["invoice_number"] = invoice_no(rng, s_stem, date)
        f["invoice_date"] = d(date)
        if rng.random() < 0.6 and not handwritten:
            f["due_date"] = d(date + dt.timedelta(days=rng.choice([15, 30, 45])))
        if rng.random() < 0.5 and not handwritten:
            f["po_number"] = f"PO/{date.year % 100}/{rng.randrange(1, 9999):04d}"
        if rng.random() < 0.3 and not handwritten:
            f["eway_bill_number"] = " ".join(f"{rng.randrange(10000):04d}" for _ in range(3))
        if rng.random() < 0.3:
            f["vehicle_number"] = vehicle(rng, sup["veh"])
        if rng.random() < 0.5 and not handwritten:
            f["place_of_supply"] = f"{buy['state']} ({buy['code']})"
    elif kind == "po":
        f["po_number"] = f"PO/{buy['stem'][:3].upper()}/{date.year % 100}/{rng.randrange(1, 9999):04d}"
        f["po_date"] = d(date)
        f["delivery_date"] = d(date + dt.timedelta(days=rng.choice([7, 10, 21])))
        f["quotation_number"] = f"QT/{date.year % 100}/{rng.randrange(1, 9999):04d}"
        f["quotation_date"] = d(date - dt.timedelta(days=rng.choice([4, 9, 13])))
        f["advance_amount"] = inr(int(taxable * rng.choice([10, 20, 30]) / 10000) * 100 + 500)
    elif kind == "challan":
        f["challan_number"] = f"DC/{date.year % 100}/{rng.randrange(1, 9999):04d}"
        f["challan_date"] = d(date)
        f["po_number"] = f"PO/{date.year % 100}/{rng.randrange(1, 9999):04d}"
        f["vehicle_number"] = vehicle(rng, sup["veh"])
        if rng.random() < 0.5:
            f["eway_bill_number"] = " ".join(f"{rng.randrange(10000):04d}" for _ in range(3))
        f["total_quantity"] = str(sum(i["qty"] for i in items))
        tare = rng.randrange(1900, 9800, 5)
        net = rng.randrange(350, 14000, 5)
        f.update(weighment_slip_number=f"WS{rng.randrange(10**4, 10**5)}", gross_weight=str(tare + net), tare_weight=str(tare), net_weight=str(net))
    elif kind == "power":
        disc = rng.choice(["Nirvelli", "Korvana", "Tamsiri", "Ulvedi", "Mervelli-Q"] if split == "test"
                          else ["Kalvari", "Vindhora", "Sahyan", "Tungveni", "Aravelli-Q"])
        sup = company(rng, "Power Distribution Co. Ltd", scity, disc)
        buy = company(rng, rng.choice(BUYER_SUFFIX), rng.choice([c for c in CITIES if c[2] == scity[2]]), b_stem)
        prev = rng.randrange(1200, 88000)
        units = rng.randrange(84, 4200)
        energy = q2(units * Decimal(rng.randrange(520, 940)) / 100)
        fixed = q2(rng.choice([150, 320, 480, 750, 1200]))
        duty = q2(energy * Decimal("0.06"))
        arrears = q2(rng.choice([0, 0, rng.randrange(100, 5000)]))
        total = (energy + fixed + duty + arrears).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
        load = rng.choice([5, 7.5, 10, 12.5, 15, 20, 25, 40])
        f.update(supplier_name=sup["name"], buyer_name=buy["name"],
                 consumer_number=f"{rng.randrange(10**10, 10**11)}", bill_number=f"EB{rng.randrange(10**7, 10**8)}",
                 bill_date=d(date), due_date=d(date + dt.timedelta(days=rng.choice([14, 15, 21]))),
                 meter_number=f"MT{rng.randrange(10**6, 10**7)}", previous_reading=str(prev), present_reading=str(prev + units),
                 sanctioned_load=f"{load:.2f}", connected_load=f"{load + rng.choice([-2, -1.5, 1.25, 2.5, 3.75]):.2f}",
                 reading_date=d(date - dt.timedelta(days=rng.choice([3, 4, 6]))),
                 units_consumed=str(units), energy_charges=inr(energy), fixed_charges=inr(fixed), duty_amount=inr(duty),
                 arrears=inr(arrears), total_amount=inr(total))
    elif kind == "lr":
        sup = company(rng, rng.choice(["Roadlines", "Cargo Movers", "Transport Co"]), scity, s_stem)
        consignor = f"{rng.choice(stems)} {TRADES[trade][0]}"
        consignee = buy["name"]
        freight = q2(rng.randrange(900, 42000, 50))
        loading = q2(rng.randrange(60, 900, 10))
        docket = q2(rng.choice([20, 50, 75, 100]))
        actual = rng.randrange(85, 9800)
        advance = q2(int(freight * rng.choice([20, 30, 50, 60]) / 10000) * 100 + 200)
        f.update(supplier_name=sup["name"], supplier_gstin=sup["gstin"], lr_number=f"{rng.randrange(10**5, 10**6)}", lr_date=d(date),
                 consignor_name=consignor, consignee_name=consignee, from_city=scity[0], to_city=bcity[0] if bcity[0] != scity[0] else "Nashik",
                 vehicle_number=vehicle(rng, sup["veh"]), invoice_reference=invoice_no(rng, consignor, date),
                 packages=str(rng.randrange(2, 180)), goods=rng.choice(["Machine parts", "Cartons of fittings", "Bagged goods", "Coils", "Paper reams"]),
                 actual_weight=str(actual), charged_weight=str((actual // 100 + rng.choice([1, 2, 5])) * 100), freight_amount=inr(freight), loading_charges=inr(loading),
                 docket_charges=inr(docket), total_amount=inr(freight + loading + docket),
                 advance_paid=inr(advance), balance_amount=inr(freight + loading + docket - advance))
    printed_items = [dict(desc=i["desc"], hsn=i["hsn"], unit=i["unit"], qty=str(i["qty"]), rate=inr(i["rate"]), amount=inr(i["amount"])) for i in items]
    f["buyer_addr"] = f"{buy['addr']}, {buy['city']} - {buy['pin']}"
    return dict(fields=f, items=printed_items, taxes=taxes, supplier=sup, buyer=buy, meta=meta)
