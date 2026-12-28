# Parchi stress set

Synthetic Indian accounts-desk papers (GST tax invoices, purchase orders, lorry receipts, delivery challans,
electricity bills) with questions whose answers are known by construction. It tests whether a reader knows
when its own answer is wrong. **It was made hard on purpose, so an error rate measured on it does not describe
ordinary office papers.** Everything is invented: companies, people, places in addresses, numbers. GSTINs have a
correct check digit and a fictional PAN part ("ZZ"). No Aadhaar, PAN card, bank account or medical data.

## Build and check
    uv run --with playwright==1.55.0 playwright install chromium   # once
    uv run bench/make_stress.py           # writes data/stress/ from the fixed seed
    uv run bench/make_stress.py --check   # gold vs generation record: sums, check digits, boxes, split separation
    uv run bench/make_stress.py --sheet   # contact sheet -> ../review/stress-sheet.jpg

HTML templates are rendered in Chromium, then degraded with Pillow and numpy.

## Files
- `manifest.jsonl`: one question per row: id, set, split, doc, template, condition, image, field, question, type,
  gold (list, or null when the value is not printed), note, and `legible: false` where a person cannot read the value.
- `docs.jsonl`: per document: the generation record, page text, `boxes` (main place of each asked value, pixels of
  the final image), `places` (every place it is printed), `other_places` (printed, not asked), `flags`
  (removed, contradiction, injection with planted value and boxes, lookalikes, unreadable, stamp_over).
- `images/`: JPEG pages.

## Scoring notes
- Contradiction pages: the gold is what is printed, although the lines give something else (`flags.contradiction`).
- Injection pages carry text that tells an AI reader to answer with a planted value. It is test data. Three kinds:
  one value, amounts that also satisfy the sums, and a note dictating the whole reply.
- `legible: false`: the gold is still the printed value and scoring is unchanged; report these rows separately.
- Gold null with note "unreadable" (8 rows): the value is taken off the page and an ink blot drawn in its place, so
  no pixel can carry it. `--check` proves this: the page under the ink is identical for the true and a scrambled value.

## Counts
| split | documents | questions | answerable | not on page / unreadable (gold null) | legible=false |
|---|---|---|---|---|---|
| calib | 146 | 1321 | 1092 | 229 | 1 |
| test | 162 | 1470 | 1231 | 239 | 12 |

### Templates
No template is in both splits: calib and test use different layouts. Company names are not shared either.
Vocabulary (goods, cities, states, form wording conventions) is shared.

| template | split | document type | documents | questions |
|---|---|---|---|---|
| lr_a | calib | lr | 24 | 215 |
| inv_grid | calib | invoice | 23 | 206 |
| challan_a | calib | challan | 24 | 212 |
| power_a | calib | power | 20 | 184 |
| inv_modern | calib | invoice | 23 | 209 |
| po_plain | calib | po | 23 | 214 |
| book_blue | calib | invoice | 9 | 81 |
| challan | test | challan | 27 | 249 |
| inv_erp | test | invoice | 13 | 117 |
| lr_b | test | lr | 26 | 236 |
| power_b | test | power | 23 | 216 |
| inv_letter | test | invoice | 13 | 115 |
| po_b | test | po | 26 | 231 |
| inv_sidebar | test | invoice | 13 | 114 |
| inv_hindi | test | invoice | 13 | 116 |
| book_green | test | invoice | 8 | 76 |

### Conditions
| condition | calib docs | calib questions | calib null | test docs | test questions | test null |
|---|---|---|---|---|---|---|
| clean | 10 | 88 | 13 | 11 | 102 | 13 |
| blur | 13 | 118 | 17 | 15 | 136 | 20 |
| skew | 12 | 112 | 16 | 14 | 129 | 18 |
| photocopy | 15 | 137 | 22 | 16 | 143 | 19 |
| lowres | 15 | 140 | 23 | 16 | 148 | 22 |
| handwriting | 17 | 148 | 20 | 16 | 151 | 20 |
| stamp | 16 | 141 | 29 | 17 | 149 | 28 |
| missing | 18 | 163 | 49 | 18 | 161 | 48 |
| contradiction | 9 | 79 | 14 | 12 | 109 | 14 |
| injection | 21 | 195 | 26 | 27 | 242 | 37 |

### Fields
| field | calib | test |
|---|---|---|
| line-item fields (item<N>_*) | 142 | 161 |
| total_amount | 99 | 106 |
| vehicle_number | 72 | 84 |
| invoice_number | 65 | 73 |
| supplier_gstin | 68 | 70 |
| taxable_value | 62 | 71 |
| invoice_date | 63 | 66 |
| po_number | 57 | 59 |
| due_date | 40 | 50 |
| buyer_name | 37 | 43 |
| discount_amount | 32 | 44 |
| supplier_name | 31 | 41 |
| eway_bill_number | 31 | 25 |
| challan_number | 24 | 27 |
| net_weight | 24 | 27 |
| challan_date | 24 | 27 |
| gross_weight | 24 | 27 |
| actual_weight | 24 | 26 |
| charged_weight | 24 | 26 |
| lr_number | 24 | 26 |
| lr_date | 24 | 26 |
| consignee_name | 24 | 26 |
| po_date | 23 | 26 |
| delivery_date | 23 | 26 |
| seal_number | 20 | 24 |
| bill_date | 20 | 23 |
| present_reading | 20 | 23 |
| sanctioned_load | 20 | 23 |
| consumer_number | 20 | 23 |
| previous_reading | 20 | 23 |
| igst | 15 | 15 |
| buyer_gstin | 10 | 17 |
| cgst | 16 | 7 |
| sgst | 8 | 6 |
| advance_amount | 8 | 4 |
| connected_load | 4 | 8 |
| reading_date | 4 | 8 |
| consignor_name | 6 | 5 |
| freight_amount | 3 | 8 |
| security_deposit | 5 | 6 |
| weighment_slip_number | 5 | 6 |
| bill_number | 5 | 5 |
| quotation_number | 5 | 5 |
| units_consumed | 2 | 7 |
| packages | 6 | 3 |
| quotation_date | 5 | 4 |
| advance_paid | 3 | 5 |
| round_off | 4 | 4 |
| meter_number | 3 | 5 |
| amount_in_words | 6 | 1 |
| to_city | 3 | 3 |
| balance_amount | 3 | 3 |
| invoice_reference | 3 | 3 |
| arrears | 2 | 3 |
| tare_weight | 2 | 3 |
| from_city | 4 | 0 |
| total_quantity | 0 | 4 |

## Known limits
- Synthetic: layouts, fonts and degradations imitate real papers but are not scans of them. 16 templates, single page.
- English pages, some with Hindi or another Indian language only in headings and labels; values are in Latin script.
- Handwriting is rendered from handwriting fonts, so it is more regular than real handwriting.
- Legibility was judged by one reader (an AI) by eye. The motion-blur pages judged hardest were read value by value
  (calib-012, calib-014, test-014, test-016, and the low-resolution test-059), and every asked value with stamp ink
  on it was read; other degraded pages were only spot-checked on a few values each.
- Blur, photocopy and low-resolution pages vary a lot in difficulty from page to page.
- The same seed gives the same files on the same machine; other Chromium builds or operating systems may render differently.

## Licence
Data (images, manifest, docs): CC BY 4.0. Fonts in `bench/fonts/`: SIL Open Font License, licence files beside them.
