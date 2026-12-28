# Evaluation notes: what happened, in order

Times are UTC on 28 December 2026. Written as the work went along.

- 10:21 Faulty question wordings in the generated set listed (party names, one lorry-receipt total), before any result was looked at.
- 10:25 First calibration fill started. New wording was already in the manifest (file time 10:25:06).
- 10:26 Fill stopped to give the cover-test pilot the server.
- 10:30 Calibration fill restarted with one worker and the lean views. Calibration pages only.
- About 10:33 Some stress pages redrawn because ink blots were see-through (four calibration, four test pages). The record key holds a hash of the image file, so replies for the old pictures are never reused.

No test page has been sent to the model so far.
- 11:25 Before any test page was sent: the test is all 491 pages (162 stress, 150 SROIE, 79 CORD, 100 RealDoc-Bench) in one fixed, seeded, mixed order. Pages fully recorded by 14:10 are the test; later pages are left out whatever they say.
- 11:25 Three answers per question (the first ask and two repeats) are now recorded on calibration pages as well, for the vote baseline and one more candidate rule.
- 11:31Z Written before the candidate table was computed. Candidates: least sure token, highest entropy, a small logistic, and least sure token with two repeats; each with the label check on business papers and with no free rules, the GSTIN check only, or all free rules. Chosen by: mean number of wrong answers let through when 70, 80 and 90 % of the given calibration answers are accepted; exact ties go to the simpler one. Patram's own confidence, the baseline, picks its form by the same measure. One limit is used for all papers unless limits per kind of paper let a smaller share of wrong answers through on held-out calibration pages without accepting fewer.
- 11:31Z Known before this: on calibration receipts the label check made things worse (one amount is printed several times under different labels), so it is used on business papers only.
