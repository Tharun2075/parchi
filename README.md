# Parchi

Patram reads the paper. Parchi says which answers are safe to use and which a person must see.

Patram 1.5 7B answers a question about a page, but it does not say when it is wrong. Parchi looks at
how certain Patram was of each answer. On business papers it also hands the answer back and asks which
label is printed for it: if Patram names the label of another field, a person looks. Every value gets
one of three marks:

- **accept**: use it;
- **review**: a person looks at it, with the reasons;
- **abstain**: the page does not seem to hold it.

No other model takes part.

## Check our numbers without a GPU

```
pip install -e .
python evaluate.py --replay
```

This scores the recorded model replies in `runs/cache.jsonl` and writes the published tables to
`results/`. It takes no network and no GPU. A second run writes the same bytes. If a recorded reply
is missing, the script stops and says which one.

`evaluate.py` is the only source of numbers. The method was chosen on the calibration pages and
frozen in `src/parchi/frozen.json` before the test pages were scored; what happened, in order, is in
`results/NOTES.md`.

## Read your own page

With a vLLM server that holds the model:

```
parchi --help
parchi bill bill.jpg --server http://127.0.0.1:8000
parchi ask receipt.jpg "What is the total?" --server http://127.0.0.1:8000
parchi serve --server http://127.0.0.1:8000        # upload page on http://localhost:7860
```

Without vLLM, use `pip install -e ".[hf]"` and `--backend hf`.
If the model server will not take a picture, that value goes to review with the reason
"Patram could not read this view", and the rest of the page is still read.

## When an answer counts as right

One rule for Parchi and for every baseline, in `src/parchi/scoring.py`:

- amounts, dates and numbers are compared by value: `Rs. 1,200.00` is `1200`, `5 Jan 2026` is `05/01/2026`;
- other text must be the same apart from capitals, punctuation and spacing;
- a name followed by its printed address counts as the name;
- a value given for something the page does not show is wrong.

The rule was set on calibration pages and is not loosened after the test is opened.

## Folders

| | |
|---|---|
| `src/parchi` | the package |
| `evaluate.py` | every number in the write-up |
| `runs` | the recorded model replies |
| `data` | the pages, their answers, and which of them are used (`sample.json`) |
| `results` | tables and notes |
| `tests` | `python -m pytest` |

Code: Apache-2.0. Each data set keeps its own licence, noted in its folder.
