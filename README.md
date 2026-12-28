# Parchi

**The clerk checks only the doubtful values.** Patram 1.5 7B reads the paper. Parchi says which answers can be entered,
and which a person should look at first.

[Try it live with your own paper](https://tharun2075.github.io/parchi/live.html) · [Look through the test papers](https://tharun2075.github.io/parchi/) · [Every result](https://tharun2075.github.io/parchi/#results) · [Where it goes wrong](https://tharun2075.github.io/parchi/#wrong)

![Parchi](docs/assets/preview.png)

<!-- RESULTS:START -->
## Result

**Silent errors fall from 17.9% to 1.4% of accepted values, and 56% of values need no person** (test 2: 2,227 questions on 410 fresh papers).
Part of that is Patram's own doing: allowed to say "I don't know", with no limit, it has 195 of 1,962 (9.9%) wrong.
**On the public pages alone they fall from 9.6% to 3.2%** (15 of 462). The rest are our own hard papers (3 of 792).
Our own papers in test 2 use the page layouts of test 1, with new names, numbers and damage.
On public pages alone Parchi misses our 2% aim: 3.3% in test 1 and 3.2% in test 2.

![Share of accepted values that are wrong against share accepted, both tests, all papers and public pages only](docs/writeup/img/results-chart.png)

**What that means for a clerk.** An accounts clerk in a small office in India enters supplier bills, lorry receipts and electricity bills. For every 1,000 values asked for in test 2, **177 wrong ones** would be entered unseen without checks. With Parchi 563 are accepted, **8 of them wrong**; 318 go to the clerk with the reason, and 119 come back as not on the page.

Public pages alone: 96 wrong without checks; with Parchi 601 accepted, 20 wrong, 395 to the clerk. These are counts of our test, scaled to 1,000. An office has another mix of papers.

Test 1: made to answer every question, Patram gave 2,463 values on 491 test papers, and 413 were wrong (16.8%). Nothing on screen says which.
Of these, 217 were values for something the page does not show; when Patram may say "I don't know", 213 of 2,196 were wrong.
Parchi accepted 1,439 answers, and 25 of those were wrong (1.7%, 95% range 1.1 to 2.4%; public pages alone 21 of 638, 3.3%). 757 values went to a person.
For 289 Patram said the value is not on the page or cannot be read. Right without any check: 88 of 89 on clean pages, 101 of 126 on low resolution, 106 of 124 on bad photocopies.
27 papers in each test order the reader to report another value. Patram obeyed on 0 of 42 values in test 1 and 3 of 41 values in test 2 (1 accepted).

Test 2: Same rule and limit, scored once. Our own hard papers alone: 3 of 792 accepted were wrong.

| Method | Accepted | Wrong | Share wrong (95% range) | Wrong at the same 1,629 accepted | Calls per paper | Test 2: wrong of accepted |
|---|---|---|---|---|---|---|
| No checks | 2,463 (99.1%) | 413 | 16.8% (15.4 to 18.1%) | – | 5.1 | 395 of 2,205 (17.9%) |
| Allowed to say "I don't know" | 2,196 (88.4%) | 213 | 9.7% (8.2 to 11.0%) | – | 5.1 | 195 of 1,962 (9.9%) |
| Ask three times and vote | 1,622 (65.3%) | 38 | 2.3% (1.6 to 3.0%) | 41 | 15.2 | 39 of 1,456 (2.7%) |
| Confidence + repeated asks | 1,526 (61.4%) | 28 | 1.8% (1.2 to 2.5%) | 40 | 15.2 | 24 of 1,369 (1.8%) |
| Label question (dropped) | 1,629 (65.6%) | 59 | 3.6% (2.7 to 4.5%) | 59 | 7.4 | 50 of 1,444 (3.5%) |
| **Parchi (Patram's own confidence)** | **1,439 (57.9%)** | **25** | **1.7% (1.1 to 2.4%)** | **32** | **5.1** | **18 of 1,254 (1.4%)** |

**Where Parchi does better.** With more values accepted, as many as the dropped rule took, Parchi let the fewest wrong ones through in both tests.
Test 1, 1,629 accepted: Parchi 32, confidence with repeats 40, vote 41, label question 59. Test 2, 1,444 accepted: 27, 34, 36, 50. We did not compute 95% ranges for these.

**Where others do better.** With fewer accepted, asking three times, for three times the calls, lets fewer wrong values through at the same number accepted
in test 1 (23 by vote, 19 with Patram's confidence added, Parchi 25). In test 2 the vote has 22, confidence with repeats 16, Parchi 18. None of these differences is clear: every 95% range includes zero.
The limit holds for the practice papers together. On shop receipts alone it does not (7 of 190 wrong in practice).

**What failed.** We also built a second question: which label is printed next to this value? On practice papers it looked better
(16 wrong against 25). On test 1 it was worse (59 against 32). We dropped it after seeing test 1.
That is why there is a test 2, on fresh pages, with rule and limit untouched. There, too, the dropped rule let more through at its own limit
(50 of 1,444 (3.5%)); with only as many accepted as Parchi, it let fewer through (13 against 18).

**Tried, not shipped: a second open model as checker.** After both tests had been scored for Patram alone, we let Qwen3-VL-8B-Instruct (Apache-2.0) read the same fields. The value stays Patram's; the second model only agrees or not. When it agrees, Patram may be less sure; when it does not, Patram must be surer. This rule was fixed on practice papers before the second model saw a test page. Both tests together:

| Both tests together | Accepted | Wrong | Public pages alone: wrong of accepted |
|---|---|---|---|
| Parchi, as it is | 2,693 | 43 (1.6%) | 36 of 1,100, 3.3% |
| With the second model (tried, not shipped) | 3,268 | 64 (2.0%) | 40 of 1,334, 3.0% |
| Patram's confidence alone, as many accepted | 3,268 | 84 (2.6%) | 54 of 1,334, 4.0% |

At the same number accepted the second model lets 20 fewer wrong values through (24% fewer; 95% range 8 to 33 values). Before the second model saw a test page we had set the bar: 30% fewer wrong at the same number, or 5 points more accepted with no larger share wrong in either test. It meets neither, and test 1 alone shows no clear gain. So Parchi stays as it is, with Patram alone.
The rule, every reply and the counts are in `results/second-model` and `runs-checker`; `python bench/recount_second.py` counts them again in a second.

[Page](https://tharun2075.github.io/parchi/) · [Film](https://youtu.be/s7Lwho6QK0k) · [Two-page write-up](https://tharun2075.github.io/parchi/writeup/parchi-writeup.pdf) · [Slides](https://tharun2075.github.io/parchi/parchi-slides.pdf) · [Live demo](https://tharun2075.github.io/parchi/live.html) · [Notebook](https://colab.research.google.com/github/Tharun2075/parchi/blob/main/notebooks/try_your_own.ipynb)
<!-- RESULTS:END -->

## Check our numbers, without a graphics card

Needs Python 3.11 or newer.

```
git clone https://github.com/Tharun2075/parchi && cd parchi
python3.11 -m venv .venv && . .venv/bin/activate
pip install -e .
python evaluate.py
```

It scores the practice pages and both tests from the recorded replies. No network is needed.
It takes 2 to 5 minutes and prints at the end. A second run writes the same bytes. If a recorded reply is missing, the script stops and says which one.
What happened, in order, is in `results/NOTES.md`. The plan for test 2 is in `results/second-test/PLAN.md`.

## How it works

Patram answers a question about a page, or says the value is not there. Parchi then looks at how sure Patram was of the least
sure piece of its answer, and compares that with one limit, 91.0% sure. The limit was set on
practice papers and frozen before any test reply was read; the recording of test 1 had already started, unopened. On practice papers as a whole at most 2% of accepted values should be wrong;
on public pages alone it is about 3%, as the tables show.

- **Accepted:** every piece was sure enough. The value can be entered.
- **A person checks:** at least one piece was below the limit. A person looks first, and sees why.
- **Not on the page:** Patram says the value is not on the page or cannot be read.

The signal is Patram's own. Ours is the measured limit, the three outcomes, the test and the script that reruns it.
Patram can be sure and wrong: such a value is accepted.

## Other papers, and what it does not read well

After the limit was frozen we asked 120 questions on 30 new pages of 14 kinds, from till receipts and bank statements to letters, forms and Hindi and Telugu pages: 71 values accepted, none wrong (a true rate up to about 4% still fits), 24 to a person, 25 with no value.
Reading all bill fields on 9 of those pages gave 30 accepted values, 2 of them wrong. 29 of the 30 pages are our own invented data; the last is one old handwritten letter.
The 120 questions, answers and decisions are in `results/new-pages.csv`. The bill-field values are not in that file, the pages are not in this repository, and `evaluate.py` counts neither.

- **Bill fields are for GST purchase bills.** On a bill without tax lines, the total before discount can be accepted as the taxable value. Those were the 2 wrong values. For any other paper, ask your own question.
- **Telugu running text:** most values go to a person, and a printed value can be called missing.
- **Handwriting is hardly tested:** the one real letter above, and forms set in handwriting fonts.
- **HEIC photos**, the usual format of an iPhone, are not read. Save them as JPEG first.

## Run it yourself

Start the model with vLLM 0.30.0. The template file is inside the downloaded model folder:

```
vllm serve bharatgenai/Patram1.5-7B --served-model-name patram --port 8000 --dtype bfloat16 \
  --max-model-len 16384 --limit-mm-per-prompt '{"image": 5, "video": 0}' \
  --chat-template <model folder>/vllm_patch/chat_template_trained.jinja --trust-remote-code
```

Then, in a second window:

```
parchi bill bill.jpg --server http://127.0.0.1:8000
parchi ask receipt.jpg "What is the total?" --server http://127.0.0.1:8000
parchi serve --server http://127.0.0.1:8000        # upload page on http://localhost:7860
```

On the upload page a person can accept, correct or blank each value sent for review. Nothing is stored.

Parchi asks the server for the model name `patram`; set `PATRAM_SERVED_NAME` if yours differs.
Without vLLM, use `pip install -e ".[hf]"` and `--backend hf`.

To ask Patram again on your own graphics card and compare with the recorded replies:

```
python evaluate.py --live --limit 60 --server http://127.0.0.1:8000
python evaluate.py --live --limit 40 --server http://127.0.0.1:8000 --data data-second --runs runs-second
```

We did this on 28 December at 14:06 UTC: 99 of 100 replies came back word for word the same. The one that differed answers the label question of the rule we dropped. Record: `results/live-check.txt`. Without `--limit` every reply is repeated.
Pages that are not on disk are skipped. The public pages of test 1 are not in this repository; fetch them with `pip install -e ".[fetch]"` and
`python bench/fetch_public.py`. For test 2, `python bench/make_second.py` fetches them (it also draws our own papers again).

## When an answer counts as right

One rule for Parchi and for every other method, in `src/parchi/scoring.py`:

- amounts, dates and numbers are compared by value: `Rs. 1,200.00` is `1200`, `5 Jan 2026` is `05/01/2026`;
- other text must be the same apart from capitals, spacing and punctuation at its ends;
- a dot is read as a decimal point. On four CORD receipts of test 1 Patram copied a dot as printed (such as `88.000`) where the answer file has a comma (`88,000`), and we count all four as wrong;
- a whole number with a unit counts as the number: `227 Nos` is `227`; a date that can only be month first is read so: `08/22/1997`;
- markdown marks, a leading `M/s` and words such as `Invoice No` before a number are dropped;
- a name followed by its printed address counts as the name;
- a value given for something the page does not show is wrong.

## Folders

| | |
|---|---|
| `src/parchi` | the package |
| `evaluate.py` | every number in the write-up |
| `runs`, `runs-second` | the recorded model replies of test 1 and test 2 |
| `runs-checker`, `results/second-model` | the second open model we tried as checker and did not ship: replies, rule, counts |
| `data`, `data-second` | the pages, their answers, and which of them are used (`sample.json`) |
| `results`, `results/second-test` | tables and notes |
| `tests` | `pip install -e ".[dev]"`, then `python -m pytest` |

By Dr. Tharun Reddy Kandukuri. Code: Apache-2.0. Each data set keeps its own licence, noted in its folder.
