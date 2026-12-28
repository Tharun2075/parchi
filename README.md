# Parchi

**The clerk checks only the doubtful values.** Patram 1.5 7B reads the paper. Parchi says which answers can be entered,
and which a person should look at first.

![Parchi](docs/assets/preview.png)

<!-- RESULTS:START -->
## Result

The test is not scored yet. The build fills this part from `results/results.json`.
<!-- RESULTS:END -->

## Check our numbers, without a graphics card

```
git clone https://github.com/Tharun2075/parchi && cd parchi
pip install -e .
python evaluate.py
```

It scores the practice pages and both tests from the recorded replies. No network is needed.
It takes 2 to 5 minutes and prints at the end. A second run writes the same bytes. If a recorded reply is missing, the script stops and says which one.
What happened, in order, is in `results/NOTES.md`. The plan for test 2 is in `results/second-test/PLAN.md`.

## How it works

Patram answers a question about a page, or says the value is not there. Parchi then looks at how sure Patram was of the least
sure piece of its answer, and compares that with one limit. The limit was set on
practice papers and frozen before any test reply was read. On practice papers as a whole at most 2% of accepted values should be wrong;
on public pages alone it is about 3%, as the tables show.

- **Accepted:** every piece was sure enough. The value can be entered.
- **A person checks:** at least one piece was below the limit. A person looks first, and sees why.
- **Not on the page:** Patram says the value is not on the page or cannot be read.

The signal is Patram's own. Ours is the measured limit, the three outcomes, the test and the script that reruns it.
Patram can be sure and wrong: such a value is accepted.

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

Parchi asks the server for the model name `patram`; set `PATRAM_SERVED_NAME` if yours differs.
Without vLLM, use `pip install -e ".[hf]"` and `--backend hf`.

To ask Patram again on your own graphics card and compare with the recorded replies:

```
python evaluate.py --live --limit 60 --server http://127.0.0.1:8000
python evaluate.py --live --limit 40 --server http://127.0.0.1:8000 --data data-second --runs runs-second
```

We did this on 28 December at 13:33 UTC: 100 of 100 replies came back word for word the same. Without `--limit` every reply is repeated.
Pages that are not on disk are skipped. The public pages of test 1 are not in this repository; fetch them with `pip install -e ".[fetch]"` and
`python bench/fetch_public.py`.

## When an answer counts as right

One rule for Parchi and for every other method, in `src/parchi/scoring.py`:

- amounts, dates and numbers are compared by value: `Rs. 1,200.00` is `1200`, `5 Jan 2026` is `05/01/2026`;
- other text must be the same apart from capitals, spacing and punctuation at its ends;
- a dot is read as a decimal point. On four CORD receipts of test 1 Patram copied `88.000` as printed, the answer file says `88,000`, and we count it as wrong;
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
| `data`, `data-second` | the pages, their answers, and which of them are used (`sample.json`) |
| `results`, `results/second-test` | tables and notes |
| `tests` | `pip install -e ".[dev]"`, then `python -m pytest` |

By Dr. Tharun Reddy Kandukuri. Code: Apache-2.0. Each data set keeps its own licence, noted in its folder.
