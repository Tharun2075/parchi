# What the results page reads

One file, `docs/data/explorer.json`, written by `evaluate.py`. Pictures go to `docs/data/img/`.
The page types no number of its own. It divides counts to show a share and draws the rest as given.
Any key marked *optional* may be left out or `null`: the page then says "not measured" or leaves the part out. Never fill a gap with 0.

```jsonc
{
  "format": 1,
  "sample": false,                      // true = made-up data; the page shows a "sample data" banner
  "generated": "2026-12-28T15:10Z",
  "model": {"name": "Patram 1.5", "id": "<hf id>", "revision": "<sha>"},      // id, revision optional

  "policy": {                           // the setting frozen on the practice (calib) documents
    "threshold": 0.090081,              // accept when risk <= threshold. risk = Patram's own doubt about the least sure piece of the value
    "limits": {},                       // always empty: one limit for every kind of paper. The page does not read it
    "target_error": 0.02,
    "calib": {"n": 0, "accepted": 0, "wrong": 0, "upper95": 0.0, "bound_met": true},  // choose_threshold()
    "format_check": false               // always false: the shipped rule has no check digit. The page does not read it
  },

  // The two tests, and the practice papers for comparison. Counts over ALL sets of that test together.
  // Leave "second" out until it is scored: the page then says "Test 2 is being scored". Never write zeros for it.
  "tests": [
    {
      "id": "first",                    // practice | first | second
      "name": "Test 1",                 // short, plain; shown as the table's heading
      "n": 0, "n_docs": 0, "unanswerable": 0,
      "systems": {                      // keys: ours, label, b0, b1, b3, b4. A key left out = no row
        "ours": {"accepted": 0, "wrong": 0, "review": 0, "abstain": 0, "ci95": {"silent_error": [0.0, 0.0]}}
      },
      // wrong answers when every rule accepts as many as the dropped rule did at its own limit
      "equal": {"accepted": 0, "ours": 0, "label": 0, "b3": 0, "b4": 0},
      // optional: all sets of the test pooled, every way at the number Parchi accepts at its own limit (equal_acceptance() on the pooled rows).
      // The page says it in one sentence under the table, also where the others do better. Left out = no sentence.
      "at_ours": {"ours": {"accepted": 0, "wrong": 0}, "b3": {"accepted": 0, "wrong": 0}, "b4": {"accepted": 0, "wrong": 0}, "label": {"accepted": 0, "wrong": 0}}
    }
  ],

  "sets": [                             // public set(s) first, then "stress". Test split only.
    {
      "id": "stress",
      "name": "Our hard-page test set", // short, plain
      "about": "One plain sentence: what these documents are.",
      "source_url": null,               // optional; public sets: where they come from
      "licence": null,                  // optional; short name
      "n": 0, "n_docs": 0, "unanswerable": 0,        // questions, documents, questions with no answer on the page

      "systems": [                      // ids fixed: ours, label, b0, b1, b3, b4. Leave out what was not run.
                                        // ours = Patram's confidence with our limit (shipped). label = the rule we dropped:
                                        // confidence + the question about the printed label + the GSTIN check digit
        {
          "id": "ours",
          "accepted": 0, "wrong": 0, "review": 0, "abstain": 0,       // counts at the frozen setting
          "ci95": {"silent_error": [0.0, 0.0], "coverage": [0.0, 0.0]},  // as in scoring.summarise(); optional
          "aurc": 0.0,                  // optional
          "threshold": 0.090081,        // the frozen setting on this system's own scale; null for b0, b1
          "curve": [[0.01, 40, 0], [0.02, 55, 1]]
          // [threshold, accepted, wrong] counts, rising threshold, one point per distinct score.
          // Must contain a point at the frozen setting. At most ~200 points: thin the rest.
          // For "label" its hard rules stay on along the curve: count only tier 0 rows with risk <= t.
          // b0 and b1 have no score to move: leave "curve" out, the page draws one point.
        }
      ],

      // the table "Accept more, or be wrong less?": label, b3 (ask three times, take the majority) and b4 (confidence and repeated asks) at the SAME number of accepted answers as ours. Set ids start with stress, sroie, cord, realdoc.
      "equal_acceptance": {"ours": {"accepted": 0, "wrong": 0}, "label": {"accepted": 0, "wrong": 0}, "b3": {}, "b4": {},
                           "label_minus_ours_wrong_ci95": [0, 0]},    // the same for b3 and b4

      // optional: papers on which EVERY asked value was accepted and right, at the same number of accepted answers
      "perfect_docs": {"ours": 0, "label": 0, "b3": 0, "b4": 0, "of": 0},
      "perfect_docs_blanks_count": {},  // the same, where a blank for a value that is not on the paper is fine too

      // optional: the same counts for a group of fields, e.g. values that no sum or check digit can test.
      // label, b3, b4 at the same number of accepted answers as ours (or the closest they can get); b0 as it is.
      "field_groups": [
        {"id": "rule_free", "name": "Values no rule can check", "about": "Vehicle numbers, meter readings, weights, dates.",
         "n": 0, "n_docs": 0,
         "ours": {"accepted": 0, "wrong": 0}, "label": {"accepted": 0, "wrong": 0}, "b3": {}, "b4": {}, "b0": {"accepted": 0, "wrong": 0}}
      ],

      "by_condition": [                 // one row per page condition (or document type for public sets)
        {"id": "blur", "n": 0, "n_docs": 0,
         "ours": {"accepted": 0, "wrong": 0}, "b0": {"accepted": 0, "wrong": 0}}
      ]
    }
  ],

  "docs": [                             // test documents to browse. ALL stress test documents if we can
    {
      "id": "stress-test-001",          // used in the link: #doc=stress-test-001 ; letters, digits, . _ -
      "set": "stress",
      "practice": false,                // true: a calibration page shown as an example, never counted in "sets"
      "condition": "blur",              // clean blur skew photocopy lowres handwriting stamp missing contradiction
      "kind": "invoice",                // optional: invoice, po, challan, power, lr, receipt ...
      "note": "Lines add up to 1,200.00 but the page prints 1,500.00",   // optional: one plain sentence, what is hard here
      "image": {"src": "data/img/stress-test-001.webp", "w": 1000, "h": 1414},
      "image_note": null,               // when image is null because the licence forbids it: say so here
      "source_url": null,               // optional, public documents
      "answers": [
        {
          "field": "total_amount",      // unique within the document; used in the link: &field=total_amount
          "label": "total amount",      // optional; the page falls back to the question
          "question": "What is the grand total?",
          "value": "1,500.00",          // as written on the page. For abstain: null
          "status": "accept",           // accept | review | abstain: what the shipped rule decides
          "risk": 0.03,
          "hard": false,                // true = no limit can accept it. The shipped rule has no such case, so false
          "reasons": ["Patram was sure of the characters it wrote"],
          "gold": ["1,500.00"],         // null = not on the page, or unreadable
          "correct": true,              // value given: does it match gold. abstain: true when gold is null
          "plain": {"value": "1,500.00", "correct": true},  // B0: what the model says with no checks. optional

          // optional: what the DROPPED rule asked and decided. It changes nothing in status, risk or reasons.
          "label_check": {"reply": "PO NUMBER", "flag": true},    // Patram's words for the printed label; flag = it named another field
          "label_status": "review"      // accept | review | abstain
        }
      ]
    }
  ],

  // the ready example buttons; kind: caught | missed | held_right
  "examples": [{"doc": "stress-calib-106", "field": "invoice_number", "kind": "caught"}]
}
```

## Papers the page names
`TOLD` in `docs/assets/app.js` holds two papers told as a story, with the part of the picture to show:
- `stress-test-044`, field `lr_number`: shown under "What we tried and dropped" only while `status` is `review` and `label_status` is `accept`, and the value is wrong.
- `stress-test-132`, field `invoice_number`: shown under "Where it goes wrong" only while `status` is `accept` and the value is wrong.
If the file no longer says so, the page picks another paper that does, or leaves the part out.
An entry in `examples` is dropped the same way when the shipped rule no longer decides it like that.

## Checks worth making in evaluate.py
- `ours` at the frozen setting = the statuses in `docs`, when every document of the set is listed.
- The curve point at the frozen setting has the same accepted and wrong as the system's own counts.
- `accepted + review + abstain = n` for every system.

## Pictures
WebP or JPEG, about 1000 px wide, under ~150 KB each. The page loads only the one being looked at.
Public documents: a picture only if the licence allows it; otherwise `"image": null` with `image_note`.

## Optional: `plain.sure`
Older files carry `"sure"` inside `plain`. The page no longer reads it.
