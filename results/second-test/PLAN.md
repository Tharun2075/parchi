# Second test: the plan, written before Patram saw any of these pages

Written 2026-12-28T12:36Z. The commit that adds this file comes before the commit that adds the replies.

## Why there is a second test
The rule we froze at 11:56Z (Patram's own confidence, plus asking Patram which printed label stands beside the value)
let fewer mistakes through than Patram's own confidence alone on the practice pages. On the first test it let more
through: 59 against 32, with the same 1,629 answers accepted. So at 12:32Z, **after seeing the first test**, we chose
to recommend the simpler rule. A rule chosen after a test is not confirmed by that test. This one checks the choice.

## The rule being checked
Patram's own confidence, exactly as frozen at 11:56Z in `src/parchi/frozen.json` (`baselines.B2`): accept when the doubt
of the least sure character group is 0.090081 or less, otherwise send the value to a person; when Patram says the
value is not there, abstain. No label question. No check digit.
sha256 of frozen.json: `df740ac041214a23590efe87b83d5b138f452ff88db02cf2e116a25b70b6edc8`

## The pages
`python bench/make_second.py`, seed 20261229. Papers of our own come from the unchanged generator with the page layouts of
the first test, which are not among the practice pages. Public pages are the next ones in the same seeded order.
22 public pages were left out for looking like an earlier page (`data-second/left_out.json`).

| set | pages | questions | not on the page | sha256 of the questions |
|---|---|---|---|---|
| papers we generated (numbers 501 to 662) | 162 | 1458 | 237 | `7a21515f0a194f79` |
| SROIE receipts | 140 | 560 | 0 | `7f65b286fe4f8932` |
| CORD receipts | 20 | 68 | 0 | `a91e1f6089c35910` |
| RealDoc-Bench pages | 88 | 141 | 0 | `9b651a0d5cac47b5` |

Total: 410 pages, 2227 questions. Repeated asks use seed 8.

## What will be reported, whatever it says
1. Wrong among accepted, share accepted, sent to a person and abstained for the rule above, with 95 % intervals.
2. The same for every other method at its own frozen limit: no checks, allowed to say "I don't know", ask again and
   vote, confidence with repeated asks, and the label rule we dropped.
3. All of them at the same number of accepted answers.
4. As a separate line, the rule above plus the GSTIN check digit. It is not the rule we recommend.

If the recording is stopped early, only the pages fully recorded in the order fixed by the seed are scored, and the count is stated.

Scored once. No third test, and no change to the limit, the prompt, the reading of replies or the rule after this,
whatever the result is.
