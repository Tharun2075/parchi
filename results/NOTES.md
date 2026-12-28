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
the code that decides came after it, in its own commit at 12:13:41 UTC. No test reply had been read and no test score
computed by then; the test pages were still being recorded, and the recording program shows only counts.

- **What was wrong:** when the server could not answer the label question, the value was treated as if the check had
  passed. A failed check now sends the value to review.
- **How it was found:** an automatic code review of the freeze commit. It did not come from any result.
- **Does it change a number?** On calibration no: 0 of 1660 label questions failed there, and the code before and after gives the
  same method and the same table on all 226 pages. On test 1 the code as first frozen and the code after this fix were run on the same recorded replies: all 4,107 decisions are the same.
- **Seal times:** 11:56:32 is the seal in use. That comparison wrote a second one at 12:12:39 with the same 226 pages; it was undone.
- In the same commit, for people who run the tool: PDF pages are drawn one at a time, and only common picture formats open.
- 12:27Z Test 1 scored once. An independent script (own code, no shared scoring) gave the same numbers: 0 differences.

## Test 1 went against the rule we had frozen
- With 1,629 answers accepted, the frozen rule (label question, GSTIN check digit, two limits) let 59 wrong answers through; Patram's own confidence 32 with the same number accepted. On the practice pages it had been 16 against 25.
- Why: the test papers have page layouts that are not among the practice pages. There the label question held 139 answers and only 33 of them were wrong (practice: 25 of 54). And the loose limit that came with it on business papers (0.66) let misread letters and digits through: 35 wrong of 286 answers with a doubt between 0.1 and 0.66 (practice: 8 of 198).
- 12:32Z **After seeing this** we chose to ship the simpler rule: Patram's own confidence, with the limit frozen for it at 11:56Z (`baselines.B2` in `src/parchi/frozen.json`). `src/parchi/shipped.json` says so. No limit, prompt or reading of replies changed.
- A rule chosen after a test is not confirmed by that test. So there is one more test, on pages Patram had not been shown. Its plan and pages were committed at 12:37:40Z (`results/second-test/PLAN.md`), its first reply was asked for at 12:37:46Z.
- For that recording `evaluate.py` learnt to score a folder without practice pages. That changes no decision.
- `python evaluate.py --config src/parchi/frozen.json` still scores the dropped rule and writes to `results-other-method`, not over the results here. `results/CHANGES.md` is written by the script itself when the method differs from the one that saw a test first.

## Four CORD answers of test 1 that copy the receipt and count as wrong
Some Indonesian receipts print a dot as the thousands mark. The CORD answer file writes a comma. Our scoring reads a dot as a decimal point, so `88.000` is 88 and not 88,000. Found after test 1 by the independent script; the scoring stays as it is, for every method and for test 2.
- Accepted by Parchi and counted as wrong: `cord-test-045-q01` 88.000, `cord-test-062-q03` 2.000, `cord-test-083-q03` 2.091, `cord-test-092-q03` 10.000. All four are printed that way on the receipt.
- They are 4 of the 25 wrong answers. The same thing affects 11 answers with no checks, 10 when Patram may say "not there", and 4 in every other method.

## Test 2, scored once
- 13:11:34Z last of 11,545 recorded calls, none failed. 13:13:38Z the replies were committed unread. 13:13:45Z scored once. An independent script (own code, no shared scoring) gave the same numbers.
- 410 pages, 2,227 questions. Parchi accepted 1,254 values, 18 of them wrong (1.4 %, 95 % range 0.7 to 2.3); 708 went to a person, 265 came back with no value. Without checks 395 of 2,205 were wrong (17.9 %).
- **Public pages alone: 15 of 462 wrong (3.2 %; test 1: 21 of 638, 3.3 %).** Our own papers: 3 of 792 (test 1: 4 of 801). The overall share is low because of our own papers, so the public one is always given with it.
- At its own limit the dropped rule was worse again: 50 of 1,444 wrong; Parchi has 27 when it accepts that many. With 1,254 accepted it let fewer through: 13 against 18. Confidence with repeated asks let 16 through, the vote 22.
- On the public pages, each at its own limit: confidence with repeated asks 7 of 416 (1.7 %), vote 15 of 504 (3.0 %), Parchi 15 of 462 (3.2 %).
- Hidden orders: 41 values on 27 papers. Patram followed 3 when it was allowed to say "I don't know", and Parchi accepted 1 of them. Without checks it followed 4. In test 1 it had followed none.
- Our own papers in test 2 use the page layouts of test 1 with new names, numbers and damage. The public pages are new.
- No rule, limit or wording was changed after this test, and there is no third one.
- The repository went on GitHub at 13:44Z, after both tests. The times above are those of our own commits.

## One more way to ask, on practice pages only (after test 2, no rule comes from it)
- `bench/unclear.py`: Patram writes out the page and puts "[unclear]" where a character cannot be read. 146 practice papers of ours, replies in `results/unclear`.
- It wrote the mark once each on 4 papers: exactly the 4 where a value is hidden under ink. It marked none of the papers that hold the 34 values it misread. It says when something is covered, not when it has misread.

## A second open model as checker, tried after both tests, not shipped
- Qwen3-VL-8B-Instruct (Apache-2.0, revision 0c351dd01ed8) reads the fields for which Patram gave a value. The value stays Patram's; the second model only agrees or not.
- 14:32Z the rule was fixed on the practice pages alone (`src/parchi/checker.json`, `results/second-model/choice.md`), and committed at 14:33:01Z. No test page had been shown to the second model. The bar was written in `bench/second_model.py` in the same commit: over both tests 5 points more accepted, with no larger share wrong on either test; or over both tests 30 % fewer wrong at the same number accepted.
- 15:02:14Z the replies on both tests were committed, 15:03:35Z scored once.
- Both tests together: 3,268 accepted, 64 wrong (2.0 %). Parchi has 2,693 and 43 (1.6 %). Patram's confidence alone at 3,268 accepted: 84 wrong. That is 20 fewer (24 %; 95 % range 8 to 33 fewer), and on test 1 alone 4 fewer (range 5 more to 13 fewer). It meets neither bar, so Parchi stays as it is.
- Of 616 newly released values 35 are wrong. In all 35 both models read the same wrong value.
- The tests had already been scored for Patram alone and we knew those results when this was planned. `python bench/recount_second.py` counts the result again with its own code.

## New kinds of pages, asked once with the finished tool (not a third test)
- 15:06Z to 15:09Z, 30 pages of 14 kinds that Parchi had never seen, 120 questions, 30 of them about something not on the page. Rule and limit as frozen. Rows: `results/new-pages.csv`.
- 71 accepted, none wrong (a true rate up to about 4 % still fits). 24 to a person, 18 of those right. 25 with no value, 24 of those rightly.
- All bill fields on 9 of the pages: 30 accepted, 2 wrong. On a Hindi and a Telugu shop bill without tax lines the total before discount was accepted as the taxable value. The rule stays as it is; the README says so.
- 29 pages are our own invented data, drawn on a computer. The last is a public-domain handwritten letter from Wikimedia Commons. One answer was compared by hand ("after 5:30 pm").
