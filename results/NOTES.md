# Evaluation notes: what happened, in order

Times are UTC on 28 December 2026. Written as the work went along.

- 10:21 Faulty question wordings in the generated set listed (party names, one lorry-receipt total), before any result was looked at.
- 10:25 First calibration fill started. New wording was already in the manifest (file time 10:25:06).
- 10:26 Fill stopped to give the cover-test pilot the server.
- 10:30 Calibration fill restarted with one worker and the lean views. Calibration pages only.
- About 10:33 Some stress pages redrawn because ink blots were see-through (four calibration, four test pages). The record key holds a hash of the image file, so replies for the old pictures are never reused.

- 10:33 No test page had been sent to the model at this point.
- 11:25 Before any test page was sent: the test is all 491 pages (162 stress, 150 SROIE, 79 CORD, 100 RealDoc-Bench) in one fixed, seeded, mixed order. Pages fully recorded by 14:10 are the test; later pages are left out whatever they say.
- 11:25 Three answers per question (the first ask and two repeats) are now recorded on calibration pages as well, for the vote baseline and one more candidate rule.
- 11:31Z Written before the candidate table was computed. Candidates: least sure token, highest entropy, a small logistic, and least sure token with two repeats; each with the label check on business papers and with no free rules, the GSTIN check only, or all free rules. Chosen by: mean number of wrong answers let through when 70, 80 and 90 % of the given calibration answers are accepted; exact ties go to the simpler one. Patram's own confidence, the baseline, picks its form by the same measure. One limit is used for all papers unless limits per kind of paper let a smaller share of wrong answers through on held-out calibration pages without accepting fewer.
- 11:31Z Known before this: on calibration receipts the label check made things worse (one amount is printed several times under different labels), so it is used on business papers only.
- 11:36 Calibration recording complete: 226 pages, 1,622 questions, 1,409 answers given, 93 of them wrong. The test recording started; its replies are not opened before the go.
- 11:52 An independent script (own code, no shared scoring) was compared with evaluate.py on calibration. One answer differed: the pipeline judged the printed label only by the first 120 characters of a long reply. Corrected to the whole reply, before the freeze. After that: 0 differences.
- 11:53 First freeze, on calibration pages only: least sure token, label question on business papers, GSTIN check digit, one limit per kind of paper.
- 11:56:42Z Frozen again. Parchi's rule and limits did not change; only the rival "Patram's own confidence" did. Limits per kind made its ranking worse (20.33 against 18.33 wrong on average), so it keeps one limit, the form that is stronger for it. Each rival now gets the form that is better for that rival.
- Known at the freeze: the 2 % limit with 95 % certainty is met for business papers (13 wrong of 1,034). It is not met for any other paper (3 wrong of 179, upper bound 4.3 %); there the limit is where 2 % was observed.
- Known at the freeze, at equal numbers accepted on calibration (70/80/90 %): Parchi lets 6/9/28 wrong answers through, Patram's own confidence 7/16/32. The whole gain is on our own generated business papers; on SROIE and CORD receipts there is no gain at any share. These figures come from the pages the limits were set on, so they flatter Parchi; the test decides.
- Written before any test reply was opened. The results file will also show, whatever they say: (1) "Patram's own confidence + GSTIN check, no label question", on calibration and test, so that what the check digit catches (15 wrong, 0 right on calibration) is not credited to the label question; and the same with neither check; (2) right answers without any check per page condition, next to clean pages, with counts; (3) on papers with a hidden order, how many answers followed it and how many of those were accepted; (4) wrong answers at an equal number accepted, for all sets together and for business papers alone, with every place named where Parchi has no gain. None of these changes the frozen rule.

## Changes after the freeze
The method was frozen at 11:56 UTC on 28 December 2026 (calibration pages sealed 11:56:32, method 11:56:42). One fix to
the code that decides came after it, at 12:10 UTC, in its own commit. No test reply had been read and no test score
computed by then; the test pages were still being recorded, and the recording program shows only counts.

- **What was wrong:** when the server could not answer the label question, the value was treated as if the check had
  passed. A failed check now sends the value to review.
- **How it was found:** an automatic code review of the freeze commit. It did not come from any result.
- **Does it change a number?** On calibration no: 0 of 1660 label questions failed there, and the code before and after gives the
  same method and the same table on all 226 pages. For the test both versions are run on the same recorded replies.
- **Seal times:** 11:56:32 is the seal in use. That comparison wrote a second one at 12:12:39 with the same 226 pages; it was undone.
- In the same commit, for people who run the tool: PDF pages are drawn one at a time, and only common picture formats open.
