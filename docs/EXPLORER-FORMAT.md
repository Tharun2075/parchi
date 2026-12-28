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
    "threshold": 0.12,                  // accept when risk <= threshold, for every kind of paper (risk is on one scale)
    "limits": {"business paper": 0.6, "any other paper": 0.12},   // the limit on Patram's own doubt per kind; {} = one for all
    "target_error": 0.02,
    "calib": {"n": 0, "accepted": 0, "wrong": 0, "upper95": 0.0, "bound_met": true},  // choose_threshold()
    "format_check": true                // is check 3 (GSTIN check digit etc.) in the frozen method? false removes it from the page
  },

  "sets": [                             // public set(s) first, then "stress". Test split only.
    {
      "id": "stress",
      "name": "Our hard-page test set", // short, plain
      "about": "One plain sentence: what these documents are.",
      "source_url": null,               // optional; public sets: where they come from
      "licence": null,                  // optional; short name
      "n": 0, "n_docs": 0, "unanswerable": 0,        // questions, documents, questions with no answer on the page

      "systems": [                      // ids fixed: ours, b0, b1, b2, b3, b4. Leave out what was not run.
        {
          "id": "ours",
          "accepted": 0, "wrong": 0, "review": 0, "abstain": 0,       // counts at the frozen setting
          "ci95": {"silent_error": [0.0, 0.0], "coverage": [0.0, 0.0]},  // as in scoring.summarise(); optional
          "aurc": 0.0,                  // optional
          "threshold": 0.12,            // the frozen setting on this system's own scale; null for b0, b1
          "curve": [[0.01, 40, 0], [0.02, 55, 1]]
          // [threshold, accepted, wrong] counts, rising threshold, one point per distinct score.
          // Must contain a point at the frozen setting. At most ~200 points: thin the rest.
          // Hard rules stay on along the curve: for "ours" count only tier 0 rows with risk <= t.
          // b0 and b1 have no score to move: leave "curve" out, the page draws one point.
        }
      ],

      // the results row: b2, b3 (ask three times, take the majority) and b4 (confidence and repeated asks) at the SAME number of accepted answers as ours. Set ids start with stress, sroie, cord, realdoc.
      "equal_acceptance": {"ours": {"accepted": 0, "wrong": 0}, "b2": {"accepted": 0, "wrong": 0}, "b3": {}, "b4": {},
                           "b2_minus_ours_wrong_ci95": [0, 0]},       // the same for b3 and b4

      // optional: papers on which EVERY asked value was accepted and right, at the same number of accepted answers
      "perfect_docs": {"ours": 0, "b2": 0, "b3": 0, "b4": 0, "of": 0},
      "perfect_docs_blanks_count": {},  // the same, where a blank for a value that is not on the paper is fine too

      // optional: the same counts for a group of fields, e.g. values that no sum or check digit can test.
      // b2 = "Model certainty only" at the same number of accepted answers as ours (or the closest it can get).
      "field_groups": [
        {"id": "rule_free", "name": "Values no rule can check", "about": "Vehicle numbers, meter readings, weights, dates.",
         "n": 0, "n_docs": 0,
         "ours": {"accepted": 0, "wrong": 0}, "b2": {"accepted": 0, "wrong": 0}, "b0": {"accepted": 0, "wrong": 0}}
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
          "status": "accept",           // accept | review | abstain, at the frozen setting
          "risk": 0.03,
          "hard": false,                // true = held by the label question or a format check, so no limit can accept it
          "reasons": ["Patram was sure of the characters it wrote"],
          "gold": ["1,500.00"],         // null = not on the page, or unreadable
          "correct": true,              // value given: does it match gold. abstain: true when gold is null
          "plain": {"value": "1,500.00", "correct": true},  // B0: what the model says with no checks. optional

          // optional: the label question, "what label is printed for this value?". Leave it out where it was not asked.
          "label_check": {"reply": "PO NUMBER", "flag": true}     // reply = Patram's words, null or "Not printed" = no flag
        }
      ]
    }
  ],

  // the ready example buttons; kind: caught | missed | held_right
  "examples": [{"doc": "stress-calib-106", "field": "invoice_number", "kind": "caught"}]
}
```

## Checks worth making in evaluate.py
- `ours` at the frozen setting = the statuses in `docs`, when every document of the set is listed.
- The curve point at the frozen setting has the same accepted and wrong as the system's own counts.
- `accepted + review + abstain = n` for every system.

## Pictures
WebP or JPEG, about 1000 px wide, under ~150 KB each. The page loads only the one being looked at.
Public documents: a picture only if the licence allows it; otherwise `"image": null` with `image_note`.

## Optional, added 10:25Z: `plain.sure`
Per answer, inside `plain`: `"sure": true` when baseline B2 (the model's own certainty, same threshold rule) would have accepted
the plain answer. The page uses it to choose an example when the file names none.
