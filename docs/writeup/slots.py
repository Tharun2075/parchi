"""Named slots for the write-up, the slides and the README. Every measured number comes from a results file.

A slot whose key is not there prints a red TBD. With --final a build stops if `missing` is not empty.
Sources: results/results.json, curves.json, explorer.json (evaluate.py), results/second-test/results.json (test 2), what_we_tried.json, words.json,
examples.json (practice papers), docs/data/links.json. Test 2: a value in words.json T2 goes before the file."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NOTHING = object()

SETS = {"sroie": "SROIE", "cord": "CORD v2", "realdoc": "RealDoc-Bench", "stress": "Our own", "all": "All papers"}
CONDITIONS = {"clean": "clean pages", "blur": "blur", "skew": "tilted photos", "photocopy": "bad photocopies",
              "lowres": "low resolution", "handwriting": "handwriting style", "stamp": "stamps", "missing": "missing values",
              "contradiction": "totals that contradict", "injection": "a hidden order"}
SHIPPED, DROPPED = "ours", "label"        # names in results.json: the rule Parchi uses, and the one with the label question
METHODS = {"B0": "No checks", "B1": "Allowed to say \"I don't know\"", "B3": "Ask three times and vote",
           "B4": "Confidence + repeated asks", "label": "Label question (dropped)",
           "ours": "Parchi (Patram's own confidence)"}        # Parchi last, as on the slide
REPO, PAGE = "https://github.com/Tharun2075/parchi", "https://tharun2075.github.io/parchi/"
# two of our own test papers shown in the text: (paper, answer in predictions.jsonl)
CASES = {"digit": ("stress-test-044", "stress-test-044-q01"), "miss": ("stress-test-132", "stress-test-132-q03")}
EVENTS = (("11:56", "both rules and limits frozen. Test 1 replies were being recorded since 11:36, not read"),
          ("12:13", "one bug fix, for a label question that gets no reply. No test reply had been read"),
          ("12:27", "test 1 scored, then label question dropped"),
          ("Then", "the pages of test 2 were fixed in a commit before the first reply, and scored once"))


def pct(x):
    return "n/a" if x is None else f"{100 * x:.1f}%"


def pct0(x):
    return "n/a" if x is None else f"{100 * x:.0f}%"


def span(x):
    return "n/a" if not x or x[0] is None else f"{100 * x[0]:.1f} to {100 * x[1]:.1f}%"


def count(x):
    return "n/a" if x is None else f"{x:,.0f}"


def one(x):
    return "n/a" if x is None else f"{x:.1f}"


def text(x):
    return str(x)


def clock(x):
    m = re.match(r"(\d{4})-(\d\d)-(\d\d)[T ](\d\d:\d\d)", str(x))
    months = "January February March April May June July August September October November December".split()
    return f"{int(m[3])} {months[int(m[2]) - 1]} {m[1]}, {m[4]} UTC" if m else str(x)


def times(x):
    return "n/a" if x is None else f"{x:.0f}"


# slot -> (file, key, format)
_B, _D, _C = f"test.methods.{SHIPPED}", f"test.methods.{DROPPED}", "method"
SLOTS = {
    "target": ("results", "method.target_error", pct0),
    "limit_sure": ("results", f"{_C}.threshold", lambda x: pct(1 - x)),
    "cal_rows": ("results", "method.calibration_rows", count),
    "cal_docs": ("results", "method.calibration_docs", count),
    "cal_accepted": ("results", f"{_C}.calibration.accepted", count),
    "cal_wrong": ("results", f"{_C}.calibration.wrong", count),
    "cal_upper": ("results", f"{_C}.calibration.upper95", pct),
    "review": ("results", f"{_B}.review", count),
    "unanswerable": ("results", f"{_B}.unanswerable", count),
    "abstain_right": ("results", f"{_B}.abstain_right", count),
    "abstained": ("results", f"{_B}.abstain", count),
    "calls": ("results", f"{_B}.calls_per_page", one),
    "seconds": ("results", f"{_B}.seconds_per_page", one),
    "b0_err": ("results", "test.methods.B0.silent_error", pct),
    "b0_wrong": ("results", "test.methods.B0.wrong", count),
    "b0_acc": ("results", "test.methods.B0.accepted", count),
    "whole": ("results", "test.headline.perfect_docs.ours", count),
    "whole_blank": ("results", "test.headline.perfect_docs_blanks_count.ours", count),
    "vote_at": ("results", "test.headline.equal_acceptance.b3.wrong", count),
    "repeat_at": ("results", "test.headline.equal_acceptance.b4.wrong", count),
    "whole_of": ("results", "test.headline.perfect_docs.of", count),
    "same_acc": ("results", "test.dropped_rule.equal.accepted", count),
    "same_parchi": ("results", "test.dropped_rule.equal.ours", count),
    "same_label": ("results", "test.dropped_rule.equal.label", count),
    "cal_same_acc": ("results", "calib.dropped_rule.equal.accepted", count),
    "cal_same_parchi": ("results", "calib.dropped_rule.equal.ours", count),
    "cal_same_label": ("results", "calib.dropped_rule.equal.label", count),
    "ex_missing_answer": ("examples", "missing.answer", text),
    "ex_missing_sure": ("examples", "missing.lowest_token_probability", pct),
    "ex_row_answer": ("examples", "row.answer", text),
    "ex_row_gold": ("examples", "row.gold.0", text),
    "ex_row_sure": ("examples", "row.lowest_token_probability", pct),
    "link_video": ("links", "video", text),
}
for _s in SETS:
    _m = f"test.methods.{SHIPPED}" if _s == "all" else f"test.by_set.{_s}.{SHIPPED}"
    SLOTS.update({f"{_s}_n": ("results", f"{_m}.n", count), f"{_s}_docs": ("results", f"{_m}.n_docs", count),
                  f"{_s}_acc": ("results", f"{_m}.coverage", pct), f"{_s}_acc_n": ("results", f"{_m}.accepted", count),
                  f"{_s}_wrong": ("results", f"{_m}.wrong", count), f"{_s}_err": ("results", f"{_m}.silent_error", pct),
                  f"{_s}_err_ci": ("results", f"{_m}.ci95.silent_error", span)})
for _k in METHODS:
    _m = f"test.methods.{_k}"
    SLOTS.update({f"{_k}_acc_n": ("results", f"{_m}.accepted", count), f"{_k}_acc": ("results", f"{_m}.coverage", pct),
                  f"{_k}_wrong": ("results", f"{_m}.wrong", count), f"{_k}_err": ("results", f"{_m}.silent_error", pct),
                  f"{_k}_ci": ("results", f"{_m}.ci95.silent_error", span), f"{_k}_calls": ("results", f"{_m}.calls_per_page", one),
                  f"{_k}_secs": ("results", f"{_m}.seconds_per_page", one)})
    if _k not in ("B0", "B1"):
        SLOTS[f"{_k}_same"] = ("results", f"test.dropped_rule.equal.{_k.lower()}", count)
for _c in CONDITIONS:                 # how the state of the page costs right answers, and what Parchi accepts there
    SLOTS.update({f"cond_{_c}_docs": ("results", f"test.page_conditions.{_c}.PLAIN.docs", count),
                  f"cond_{_c}_right_n": ("results", f"test.page_conditions.{_c}.PLAIN.right", count),
                  f"cond_{_c}_printed": ("results", f"test.page_conditions.{_c}.PLAIN.printed", count),
                  f"cond_{_c}_right": ("results", f"test.page_conditions.{_c}.PLAIN.share_right", pct0),
                  f"cond_{_c}_acc_n": ("results", f"test.by_condition.{_c}.{SHIPPED}.accepted", count),
                  f"cond_{_c}_wrong": ("results", f"test.by_condition.{_c}.{SHIPPED}.wrong", count)})


# test 2 leads the text whatever it says (settled before it was scored); test 1 stands beside it
for _s, _k, _f in (("n", f"{SHIPPED}.n", count), ("docs", f"{SHIPPED}.n_docs", count), ("acc", f"{SHIPPED}.coverage", pct0),
                   ("acc_n", f"{SHIPPED}.accepted", count), ("wrong", f"{SHIPPED}.wrong", count), ("err", f"{SHIPPED}.silent_error", pct),
                   ("err_ci", f"{SHIPPED}.ci95.silent_error", span), ("review", f"{SHIPPED}.review", count),
                   ("abstained", f"{SHIPPED}.abstain", count), ("b0_err", "B0.silent_error", pct), ("b0_wrong", "B0.wrong", count),
                   ("b0_acc", "B0.accepted", count)):
    SLOTS[f"t2_{_s}"] = ("second", f"test.methods.{_k}", _f)
for _g, _p in (("all", "k"), ("public", "kp")):          # test 2, the same counts for every 1,000 values asked for
    SLOTS[f"{_p}_unchecked"] = ("second", f"test.per_thousand.{_g}.B0.wrong", count)
    SLOTS.update({f"{_p}_{_s}": ("second", f"test.per_thousand.{_g}.{SHIPPED}.{_s}", count) for _s in ("accepted", "wrong", "review", "abstain")})
SLOTS.update({f"at_{_k}": ("second", f"test.headline.equal_acceptance.{_k.lower()}.wrong", count) for _k in ("B3", "B4", "label", "ours")})

# one user, one process, for every 1,000 values asked for (counts of test 2, scaled; nothing about time or money, we did not measure it)
THOUSAND = ("An accounts clerk in a small office in India enters supplier bills, lorry receipts and electricity bills. For every 1,000 values asked for in test 2, "
            "**{{k_unchecked}} wrong ones** would be entered unseen without checks. With Parchi {{k_accepted}} are accepted, **{{k_wrong}} of them wrong**; "
            "{{k_review}} go to the clerk with the reason, and {{k_abstain}} come back as not on the page.\n\n"
            "Public pages alone: {{kp_unchecked}} wrong without checks; with Parchi {{kp_accepted}} accepted, {{kp_wrong}} wrong, {{kp_review}} to the clerk. "
            "These are counts of our test, scaled to 1,000. An office has another mix of papers.")


CHECKER = ("After both tests had been scored for Patram alone, we let Qwen3-VL-8B-Instruct (Apache-2.0) read the same fields. "
           "The value stays Patram's; the second model only agrees or not. When it agrees, Patram may be less sure; when it does not, Patram must be surer. "
           "This rule was fixed on practice papers before the second model saw a test page. Both tests together:")
CHECKER_ROWS = (("Both tests together", "Accepted", "Wrong", "Public pages alone: wrong of accepted"),
                ("Parchi, as it is", "{{chk_today_n}}", "{{chk_today_wrong}} ({{chk_today_err}})", "{{chk_today_of_pub}}"),
                ("With the second model (tried, not shipped)", "{{chk_new_n}}", "{{chk_new_wrong}} ({{chk_new_err}})", "{{chk_new_of_pub}}"),
                ("Patram's confidence alone, as many accepted", "{{chk_same_n}}", "{{chk_same_wrong}} ({{chk_same_err}})", "{{chk_same_of_pub}}"))
CHECKER_END = ("At the same number accepted the second model lets {{chk_fewer_n}} fewer wrong values through ({{chk_fewer_pct}} fewer; 95% range {{chk_fewer_low}} to {{chk_fewer_high}} values). "
               "Before the second model saw a test page we had set the bar: 30% fewer wrong at the same number, or 5 points more accepted with no larger share wrong in either test. It meets neither, "
               "and test 1 alone shows no clear gain. So Parchi stays as it is, with Patram alone.")


def md_rows(rows):
    return "\n".join("| " + " | ".join(r) + " |" + ("" if i else "\n|---|---|---|---|") for i, r in enumerate(rows))


class Slots:
    def __init__(self, results: Path | None = None):
        results = Path(results or ROOT / "results/results.json")
        read = lambda p: json.loads(p.read_text()) if p.is_file() else {}          # noqa: E731
        near = lambda name, home: read(results.with_name(name)) or read(home)      # noqa: E731  a trial may bring its own
        self.data = {"results": read(results), "curves": read(results.with_name("curves.json")), "explorer": read(results.with_name("explorer.json")),
                     "second": read(results.with_name("second-test") / "results.json"),
                     "second_curves": read(results.with_name("second-test") / "curves.json"), "examples": read(HERE / "examples.json"),
                     "tried": read(ROOT / "results/what_we_tried.json"),
                     "checker": read(ROOT / "results/second-model/results.json"),
                     "unclear": read(ROOT / "results/unclear/count.json"),
                     "words": near("words.json", HERE / "words.json"), "links": near("links.json", ROOT / "docs/data/links.json")}
        self.missing: dict[str, str] = {}
        self.problems: list[str] = []
        if (at := self.raw("results", "method.frozen_at")) is not NOTHING and not str(at).startswith("2026-12-28T11:56"):
            self.problems.append(f"the text says frozen at 11:56 UTC on 28 December, results.json says {at}. Fix: say_events in slots.py")
        if self.raw("results", f"{_C}.calibration.bound_met") is False:
            self.problems.append("the text says that the limit met the aim on practice papers, results.json says it did not. Fix: section 2, slide 4")
        first, second = (self.raw(f, f"{_C}.threshold") for f in ("results", "second"))
        if NOTHING not in (first, second) and first != second:
            self.problems.append(f"test 2 was scored with another limit ({second}, test 1 {first}). Fix: score it again with the frozen file")

    def raw(self, file, key):
        """PLAIN in a key stands for the plain question, or, if it was not asked, the one with leave to say I don't know."""
        if "PLAIN" in key:
            v = self.raw(file, key.replace("PLAIN", "B0"))
            return self.raw(file, key.replace("PLAIN", "B1")) if v is NOTHING else v
        at = self.data[file]
        for part in key.split("."):
            if isinstance(at, list) and part.isdigit() and int(part) < len(at):
                at = at[int(part)]
            elif isinstance(at, dict) and part in at:
                at = at[part]
            else:
                return NOTHING
        return at

    def need(self, name, where, value="TBD"):
        self.missing[name] = where
        return f"<em>{value}</em>"

    def __call__(self, name):
        special = getattr(self, "say_" + name, None)
        if special:
            return special()
        if name.startswith(("pub1_", "pub2_", "own1_", "own2_", "rec0_")):
            return self.group(*name.split("_"))
        if name.startswith("unclear_"):
            return self.unclear(name[len("unclear_"):])
        if name.startswith("chk_"):
            return self.checker(*name[4:].split("_"))
        if name.startswith("tried_"):
            return self.tried(name[6:])
        if name.startswith("T2_"):
            return self.second(name[3:])
        if name.startswith("case_"):
            return self.case(*name.split("_")[1:])
        if name not in SLOTS:
            raise SystemExit(f"unknown slot {name}")
        file, key, fmt = SLOTS[name]
        v = self.raw(file, key)
        if v is NOTHING or (v is None and file in ("words", "links", "examples")):
            return self.need(name, f"{file}.json: {key}")
        return fmt(v).replace("&", "&amp;").replace("<", "&lt;")

    def fill(self, s):
        return re.sub(r"\{\{(\w+)\}\}", lambda m: self(m[1]), s)

    def group(self, who, method, what):
        """pub1_ours_err: public pages of test 1 as one group; own2: our papers of test 2; rec0: shop receipts of practice.
        what: wrong, acc, err, of (15 of 462) or full (15 of 462, 3.2%)."""
        file, part = ("second" if who[3] == "2" else "results"), ("calib" if who[3] == "0" else "test")
        sets = {"pub": ("sroie", "cord", "realdoc"), "own": ("stress",), "rec": ("sroie", "cord")}[who[:3]]
        rows = [self.raw(file, f"{part}.by_set.{s}.{method}") for s in sets]
        if NOTHING in rows:
            return self.need(f"{who}_{method}_{what}", f"{file}.json: {part}.by_set")
        wrong, acc = (sum(r[k] for r in rows) for k in ("wrong", "accepted"))
        return {"wrong": count(wrong), "acc": count(acc), "err": pct(wrong / acc), "of": f"{wrong:,} of {acc:,}",
                "full": f"{wrong:,} of {acc:,}, {pct(wrong / acc)}"}[what]

    def unclear(self, k):
        """The page written out with "[unclear]" where Patram cannot read: which practice papers it marked."""
        v = self.raw("unclear", k)
        return self.need(f"unclear_{k}", "unclear/count.json") if v is NOTHING else count(v)

    def checker(self, who, what, part="both"):
        """The second open model as checker, tried after both tests and not shipped. who: today, new, same (Patram's confidence at new's number)."""
        part = {"both": "Both tests", "pub": "Both tests, public pages", "t1": "Test 1"}[part]
        if who == "fewer":                    # wrong values fewer than Patram's confidence lets through at the same number accepted
            a, b, ci = (self.raw("checker", f"parts.{part}.{k}") for k in ("patram_same_n.wrong", "new.wrong", "ci95.fewer_wrong_same_n"))
            if NOTHING in (a, b, ci):
                return self.need(f"chk_{who}_{what}", "second-model/results.json")
            return {"n": count(a - b), "pct": pct0((a - b) / a), "low": count(abs(ci[0])), "high": count(ci[1])}[what]
        m = self.raw("checker", f"parts.{part}.{'patram_same_n' if who == 'same' else who}")
        if m is NOTHING:
            return self.need(f"chk_{who}_{what}", "second-model/results.json")
        return {"n": count(m["accepted"]), "wrong": count(m["wrong"]), "err": pct(m["wrong"] / m["accepted"]),
                "of": f"{m['wrong']:,} of {m['accepted']:,}, {pct(m['wrong'] / m['accepted'])}"}[what]

    def tried(self, k):
        """Wrong values let through by one more check at the same number accepted, on our practice papers."""
        v = self.raw("tried", k if k in ("papers", "accepted") else "own.wrong" if k == "own" else f"checks.{k}.wrong")
        return self.need(f"tried_{k}", "what_we_tried.json") if v is NOTHING else count(v)

    # ---- test 2: words.json T2 first, else results/second-test/results.json. No word here judges the result.
    def second(self, k):
        said = self.raw("words", f"T2.{k}")
        if said not in (NOTHING, None, ""):
            return str(said).replace("&", "&amp;").replace("<", "&lt;")
        r = self.raw("second", "test.methods")
        where = f"words.json: T2.{k}, or results/second-test/results.json"
        if r is NOTHING or SHIPPED not in r:
            return self.need(f"T2_{k}", where)
        if k == "sentence":
            m = r[SHIPPED]
            return (f"Test 2, on {m['n_docs']:,} fresh papers: of {m['n']:,} questions Parchi accepted {m['accepted']:,} answers, and "
                    f"{m['wrong']:,} of those were wrong ({pct(m['silent_error'])}, 95% range {span(m['ci95']['silent_error'])}).")
        if k not in METHODS:
            raise SystemExit(f"unknown slot T2_{k}")
        m = r.get(k)
        return f"{m['wrong']:,} of {m['accepted']:,} ({pct(m['silent_error'])})" if m and m.get("accepted") else "not run"

    def case(self, name, what):
        """One answer on one of our test papers whose picture is in the text: value, gold, sure (its least sure piece),
        or label (Patram's recorded reply to the label question of the dropped rule)."""
        paper, answer = CASES[name]
        lines = (ROOT / "results/predictions.jsonl").read_text().splitlines() if (ROOT / "results/predictions.jsonl").is_file() else []
        p = next((json.loads(x) for x in lines if f'"{answer}"' in x), None)
        docs = json.loads((ROOT / "results/explorer.json").read_text())["docs"] if p else []
        a = next((a for d in docs if d["id"] == paper for a in d["answers"] if a["plain"]["value"] == p["value"]), None)
        if not a:
            return self.need(f"case_{name}_{what}", f"results/predictions.jsonl and explorer.json: {answer}")
        return {"value": p["value"], "gold": a["gold"][0], "sure": pct(1 - p["signals"]["doubt_min"]), "label": self.label_reply(paper, p["value"])}[what]

    def label_reply(self, paper, value):
        sha = next((v["sha"] for k, v in json.loads((ROOT / "runs/images.json").read_text()).items() if Path(k).stem == paper), "-")
        for line in (ROOT / "runs/cache.jsonl").open(encoding="utf-8"):
            if sha in line and '"r8"' in line:
                c = json.loads(line)
                if c["kind"] == "r8" and c["image"].startswith(sha) and f'"{value}"' in c["prompt"]:
                    return c["text"].strip()
        return self.need("case_label", f"runs/cache.jsonl: label question for {value} on {paper}")

    # ---- sentences chosen by the numbers
    def say_t2_aim(self):
        return self.say_aim("second")

    def say_aim(self, file="results"):
        e, t, r = (self.raw(file, k) for k in (f"{_B}.silent_error", "method.target_error", f"{_B}.ci95.silent_error"))
        if NOTHING in (e, t, r):
            return self.need("aim", f"{file}.json: {_B}, method.target_error", "TBD: aim met or missed")
        if e > t:
            return f"That is above our aim of {pct0(t)}."
        return f"Our aim was {pct0(t)}" + ("; the range reaches above it." if r[1] > t else "; the whole range is below it.")

    def say_damage(self):
        """Right answers without any check: clean pages, then each kind of damage."""
        c = {k: self.raw("results", f"test.page_conditions.{k}.PLAIN") for k in ("clean", "blur", "skew", "photocopy", "handwriting", "lowres", "stamp")}
        if NOTHING in c.values():
            return self.need("damage", "results.json: test.page_conditions", "TBD: right answers per page condition")
        low = sorted((k for k in c if k != "clean"), key=lambda k: c[k]["share_right"])[:2]
        return "Right without any check: " + ", ".join(f"{c[k]['right']} of {c[k]['printed']} on {CONDITIONS[k]}" for k in ("clean", *low)) + "."

    def say_worst(self):
        c = self.raw("results", "test.by_set")
        if c is NOTHING:
            return self.need("worst", f"results.json: test.by_set.*.{SHIPPED}")
        rows = sorted(((v[SHIPPED]["silent_error"], k) for k, v in c.items() if v[SHIPPED]["accepted"]), reverse=True)[:2]
        return " and ".join(self.fill(f"{SETS[k]}, {{{{{k}_wrong}}}} wrong of {{{{{k}_acc_n}}}} accepted ({{{{{k}_err}}}})") for _, k in rows)

    def say_held(self):
        """What the label question held back on our own test papers."""
        docs = self.raw("explorer", "docs")
        if docs is NOTHING:
            return self.need("held", "explorer.json: docs, answers.label_check")
        f = [a["correct"] for d in docs if d["set"] == "stress" and not d.get("practice") for a in d["answers"] if (a.get("label_check") or {}).get("flag")]
        return f"On our papers it held back {f.count(True)} right values to catch {f.count(False)} wrong ones"

    def say_orders(self):
        both = [self.raw(f, "test.hidden_orders") for f in ("results", "second")]
        if NOTHING in both or not all("ours" in h for h in both):
            return self.need("orders", "results.json of both tests: test.hidden_orders", "TBD: hidden orders followed and accepted")
        said = [f"{h['ours']['followed']} of {h['questions']} values in test {i}" + (f" ({h['ours']['followed_and_accepted']} accepted)" if h["ours"]["followed"] else "")
                for i, h in enumerate(both, 1)]
        return f"{both[0]['docs']} papers in each test order the reader to report another value. Patram obeyed on {said[0]} and {said[1]}."

    def say_orders_short(self):
        """Under a picture on the slides."""
        both = [self.raw(f, "test.hidden_orders") for f in ("results", "second")]
        if NOTHING in both or not all("ours" in h for h in both):
            return self.need("orders", "results.json of both tests: test.hidden_orders")
        return f"{sum(h['ours']['followed'] for h in both)} of {sum(h['questions'] for h in both)} obeyed"

    def say_events(self):
        return "28 December, UTC. " + " ".join(f"{at}: {what}." for at, what in EVENTS if at != "Then") + " Then " + EVENTS[-1][1] + "."

    def say_link_repo(self):
        v = self.raw("links", "repo")
        return REPO if v in (NOTHING, None) else v

    def method_rows(self):
        """All methods on test 1, with one column for test 2: (key, name, accepted, wrong, share, wrong at equal number, calls, test 2)."""
        f = self.fill
        return [(k, name, f(f"{{{{{k}_acc_n}}}} ({{{{{k}_acc}}}})"), f(f"{{{{{k}_wrong}}}}"), f(f"{{{{{k}_err}}}} ({{{{{k}_ci}}}})"),
                 f(f"{{{{{k}_same}}}}") if f"{k}_same" in SLOTS else "\u2013", f(f"{{{{{k}_calls}}}}"), f(f"{{{{T2_{k}}}}}")) for k, name in METHODS.items()]

    def readme(self, picture):
        """The result part of README.md, in markdown."""
        f, link = self.fill, lambda k, here: self.raw("links", k) if self.raw("links", k) not in (NOTHING, None) else here
        bold = lambda k, x: f"**{x}**" if k == SHIPPED else x          # noqa: E731
        rows = "\n".join("| " + " | ".join(bold(k, x) for x in rest) + " |" for k, *rest in self.method_rows())
        return f(f"""## Result

**Silent errors fall from {{{{t2_b0_err}}}} to {{{{t2_err}}}} of accepted values, and {{{{t2_acc}}}} of values need no person** (test 2: {{{{t2_n}}}} questions on {{{{t2_docs}}}} fresh papers).
Part of that is Patram's own doing: allowed to say "I don't know", with no limit, it has {{{{T2_B1}}}} wrong.
**On the public pages alone they fall from {{{{pub2_B0_err}}}} to {{{{pub2_ours_err}}}}** ({{{{pub2_ours_of}}}}). The rest are our own hard papers ({{{{own2_ours_of}}}}).
Our own papers in test 2 use the page layouts of test 1, with new names, numbers and damage.
On public pages alone Parchi misses our 2% aim: {{{{pub1_ours_err}}}} in test 1 and {{{{pub2_ours_err}}}} in test 2.

![Share of accepted values that are wrong against share accepted, both tests, all papers and public pages only]({picture})

**What that means for a clerk.** {THOUSAND}

Test 1: made to answer every question, Patram gave {{{{b0_acc}}}} values on {{{{all_docs}}}} test papers, and {{{{b0_wrong}}}} were wrong ({{{{b0_err}}}}). Nothing on screen says which.
Of these, 217 were values for something the page does not show; when Patram may say "I don't know", {{{{B1_wrong}}}} of {{{{B1_acc_n}}}} were wrong.
Parchi accepted {{{{all_acc_n}}}} answers, and {{{{all_wrong}}}} of those were wrong ({{{{all_err}}}}, 95% range {{{{all_err_ci}}}}; public pages alone {{{{pub1_ours_full}}}}). {{{{review}}}} values went to a person.
For {{{{abstained}}}} Patram said the value is not on the page or cannot be read. {{{{damage}}}}
{{{{orders}}}}

Test 2: {{{{T2_sentence}}}}

| Method | Accepted | Wrong | Share wrong (95% range) | Wrong at the same {{{{same_acc}}}} accepted | Calls per paper | Test 2: wrong of accepted |
|---|---|---|---|---|---|---|
{rows}

**Where Parchi does better.** With more values accepted, as many as the dropped rule took, Parchi let the fewest wrong ones through in both tests.
Test 1, 1,629 accepted: Parchi 32, confidence with repeats 40, vote 41, label question 59. Test 2, 1,444 accepted: 27, 34, 36, 50. We did not compute 95% ranges for these.

**Where others do better.** With fewer accepted, asking three times, for three times the calls, lets fewer wrong values through at the same number accepted
in test 1 ({{{{vote_at}}}} by vote, {{{{repeat_at}}}} with Patram's confidence added, Parchi {{{{all_wrong}}}}). In test 2 the vote has {{{{at_B3}}}}, confidence with repeats {{{{at_B4}}}}, Parchi {{{{at_ours}}}}. None of these differences is clear: every 95% range includes zero.
The limit holds for the practice papers together. On shop receipts alone it does not ({{{{rec0_ours_of}}}} wrong in practice).

**What failed.** We also built a second question: which label is printed next to this value? On practice papers it looked better
({{{{cal_same_label}}}} wrong against {{{{cal_same_parchi}}}}). On test 1 it was worse ({{{{same_label}}}} against {{{{same_parchi}}}}). We dropped it after seeing test 1.
That is why there is a test 2, on fresh pages, with rule and limit untouched. There, too, the dropped rule let more through at its own limit
({{{{T2_label}}}}); with only as many accepted as Parchi, it let fewer through ({{{{at_label}}}} against {{{{at_ours}}}}).

**Tried, not shipped: a second open model as checker.** {CHECKER}

{md_rows(CHECKER_ROWS)}

{CHECKER_END}
The rule, every reply and the counts are in `results/second-model` and `runs-checker`; `python bench/recount_second.py` counts them again in a second.

[Page]({PAGE}) · {"" if self.raw("links", "video") in (NOTHING, None) else "[Film](" + self.raw("links", "video") + ") · "}[Two-page write-up]({link('writeup', 'docs/writeup/parchi-writeup.pdf')}) · {"" if self.raw("links", "slides") in (NOTHING, None) else "[Slides](" + self.raw("links", "slides") + ") · "}[Live demo]({PAGE}live.html) · [Notebook]({link('notebook', 'notebooks/try_your_own.ipynb')})""")

    # ---- accepted against wrong, both tests, public pages apart: README, page and write-up share this drawing
    def panel(self, public, W, H, px, L, col):
        """One half: Parchi at every limit (lines), at its own limit and with no checks (points with 95% ranges)."""
        g = "test.public" if public else "test.methods"
        T, R, B, top = px * 2.2, px * .9, px * 3.1, .20
        x = lambda v: L + v * (W - L - R)                                          # noqa: E731
        y = lambda v: H - B - min(v, top) / top * (H - T - B)                      # noqa: E731
        tests = [("results", "curves", "Test 1", ""), ("second", "second_curves", "Test 2", f"{px*.55:.1f} {px*.35:.1f}")]
        name = "Public pages only" if public else "All test papers"
        said = []
        for file, _, t, _d in tests:
            m, b = self.raw(file, f"{g}.ours"), self.raw(file, f"{g}.B0")
            if NOTHING in (m, b):
                return self.need("picture", f"{file}: {g}.ours and .B0")
            said.append(f'{t}: Parchi accepts {pct0(m["coverage"])}, {pct(m["silent_error"])} of them wrong; without checks {pct(b["silent_error"])} wrong.')
        s = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-size="{px}" fill="{col["muted"]}" role="img" aria-label="{name}. {" ".join(said)}">']
        for v in (0, .05, .1, .15, .2):
            s.append(f'<path d="M{L} {y(v):.1f}H{W-R}" stroke="{col["line"]}"/><text x="{L-6}" y="{y(v)+px*.35:.1f}" text-anchor="end">{100*v:g}%</text>')
        for v in (0, .25, .5, .75, 1):
            s.append(f'<text x="{x(v):.1f}" y="{H-B+px*1.25:.1f}" text-anchor="{"end" if v == 1 else "middle"}">{100*v:g}%</text>')
        s.append(f'<text x="{L+(W-L-R)/2:.0f}" y="{H-px*.45:.1f}" text-anchor="middle">Share of values accepted</text>')
        aim = self.raw("results", "method.target_error")
        s.append(f'<path d="M{L} {y(aim):.1f}H{W-R}" stroke="{col["muted"]}" stroke-dasharray="{px*.15:.1f} {px*.3:.1f}"/>'
                 + (f'<text x="{W-R}" y="{y(aim)+px*1.05:.1f}" text-anchor="end">Our aim: {pct0(aim)}</text>' if y(0) - y(aim) > px * 1.2 else
                    f'<text x="{L+5}" y="{y(aim)-px*.4:.1f}">Our aim: {pct0(aim)}</text>'))
        for file, curves, t, dash in tests:                      # a line ends where Patram gives no more values
            line = self.raw(curves, "test.public.ours" if public else "test.ours")
            n, last = self.raw(file, f"{g}.ours.n"), self.raw(file, f"{g}.B1")
            pts = [(a, e) for a, e in line if max(8 / n, .02) <= a <= last["coverage"]] + [(last["coverage"], last["silent_error"])]
            s.append(f'<path d="{"".join(f"{chr(76) if i else chr(77)}{x(a):.1f} {y(e):.1f}" for i, (a, e) in enumerate(pts))}" fill="none" stroke="{col["accent"]}" '
                     f'stroke-width="{px*.17:.1f}" stroke-dasharray="{dash}" stroke-linejoin="round"/>')
        half = px * .42
        for (file, _, t, _d), move in zip(tests, (-px * .95, px * .1)):
            for key, c, off in (("B0", col["muted"], move), ("ours", col["accent"], 0)):
                m = self.raw(file, f"{g}.{key}")
                a, e, ci = m["coverage"], m["silent_error"], m["ci95"]
                X, Y, fill = x(a) + off, y(e), col["bg"] if t == "Test 1" else c
                s.append(f'<g stroke="{c}" stroke-width="{px*.11:.1f}"><title>{t}, {"Parchi" if key == "ours" else "no checks"}: {pct(a)} accepted, {pct(e)} wrong, 95% range {span(ci["silent_error"])}</title>'
                         f'<path d="M{X:.1f} {y(ci["silent_error"][0]):.1f}V{y(ci["silent_error"][1]):.1f}"/>')
                if key == "ours":
                    s.append(f'<path d="M{x(ci["coverage"][0]):.1f} {Y:.1f}H{x(ci["coverage"][1]):.1f}"/><circle cx="{X:.1f}" cy="{Y:.1f}" r="{half:.1f}" fill="{fill}"/></g>')
                else:
                    s.append(f'<rect x="{X-half*.9:.1f}" y="{Y-half*.9:.1f}" width="{half*1.8:.1f}" height="{half*1.8:.1f}" fill="{fill}"/></g>')
        e1, e2, w1, w2 = (self.raw(f, f"{g}.{k}.silent_error") for k in ("ours", "B0") for f in ("results", "second"))
        a = self.raw("results", f"{g}.ours.coverage")
        high, far = (max(self.raw(f, f"{g}.{k}.ci95.silent_error")[1] for f in ("results", "second")) for k in ("ours", "B0"))
        s.append(f'<g fill="{col["ink"]}" text-anchor="middle"><text x="{x(a)-px*2.2:.1f}" y="{y(high)-px*1.55:.1f}" font-weight="700">Parchi</text>'
                 f'<text x="{x(a)-px*2.2:.1f}" y="{y(high)-px*.45:.1f}">{pct(e1)} and {pct(e2)} wrong</text></g>'
                 f'<g fill="{col["ink"]}" text-anchor="end"><text x="{W-R:.1f}" y="{y(far)-px*1.55:.1f}" font-weight="700">No checks</text>'
                 f'<text x="{W-R:.1f}" y="{y(far)-px*.45:.1f}">{pct(w1)} and {pct(w2)} wrong</text></g>')
        return "".join(s) + "</svg>"

    def picture(self, W, H, px, L=None, col=None):
        """Both halves, side by side while there is room, and the key."""
        col = col or {"accent": "#7d1a3a", "ink": "#1c1517", "muted": "#655a5d", "line": "#e0d6c8", "bg": "#faf6ee"}
        L, q = L or px * 2.9, px * .42
        half = "".join(f'<div><b class="ph" style="color:{col["ink"]}">{t}</b>{self.panel(p, W, H, px, L, col)}</div>' for p, t in ((False, "All test papers"), (True, "Public pages only")))
        key = "".join(f'<span><svg width="{px*2.6:.0f}" height="{px:.0f}" viewBox="0 0 {px*2.6:.0f} {px:.0f}" aria-hidden="true"><path d="M1 {px/2:.1f}H{px*2.6-1:.1f}" stroke="{col["accent"]}" stroke-width="{px*.17:.1f}" stroke-dasharray="{d}"/>'
                      f'<circle cx="{px*1.3:.1f}" cy="{px/2:.1f}" r="{q:.1f}" fill="{f}" stroke="{col["accent"]}" stroke-width="{px*.11:.1f}"/></svg>{t}</span>'
                      for t, d, f in (("Test 1", "", col["bg"]), ("Test 2", f"{px*.55:.1f} {px*.35:.1f}", col["accent"])))
        return (f'<div class="pair">{half}</div><div class="pkey">{key}<span>Up: share of accepted values that are wrong. Line: Parchi at every limit. Point: at its own. Bars: 95% ranges.</span></div>')

    # ---- the chart: same drawing as the results page (docs/assets/app.js, drawChart)
    def chart(self, W, H, px, L=52, B=None, second=False):
        c, r = self.raw("second_curves" if second else "curves", "test"), self.raw("second" if second else "results", "test.methods")
        T, R, B = px * 2.1, 10, B or px * 3.4
        if NOTHING in (c, r):
            self.need("chart", "curves.json: test.*, results.json: test.methods.*")
            return (f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}"><rect x="2" y="2" width="{W-4}" height="{H-4}" '
                    f'fill="none" stroke="#b3201f" stroke-width="2" stroke-dasharray="8 6"/><text x="{W/2}" y="{H/2}" '
                    f'text-anchor="middle" fill="#b3201f" font-size="{px*1.4}" font-weight="700">TBD: chart from curves.json</text></svg>')
        n, lines = r["ours"]["n"], {}
        style = {"ours": ("#7d1a3a", ""), "label": ("#0f7a80", "8 4"), "B4": ("#6b7a99", "2 4")}
        for k in style:
            lines[k] = [(a, e) for a, e in c.get(k, []) if a >= max(5 / n, .02)]
        target = self.raw("results", "method.target_error")
        marks = {k: (r[k]["coverage"], r[k]["silent_error"]) for k in ("B0", "ours") if r[k]["accepted"]}
        seen = [e for p in lines.values() for a, e in p if a >= .1] + [e for _, e in marks.values()] + [target * 1.3]
        top = next((v for v in (.02, .05, .1, .15, .2, .3, .4, .5, .6, .8, 1) if v >= max(seen) * 1.08), 1)
        x = lambda v: L + v * (W - L - R)                                          # noqa: E731
        y = lambda v: H - B - min(v / top, 1.05) * (H - T - B)                     # noqa: E731
        s = [f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-size="{px}" fill="#655a5d">']
        for f in (0, .25, .5, .75, 1):
            s.append(f'<path d="M{L} {y(f*top):.1f}H{W-R}" stroke="#e0d6c8"/>')
            if f in (0, .5, 1):
                s.append(f'<text x="{L-7}" y="{y(f*top)+px*.35:.1f}" text-anchor="end">{100*f*top:g}%</text>')
            s.append(f'<text x="{x(f):.1f}" y="{H-B+px*1.35:.1f}" text-anchor="{"end" if f == 1 else "middle"}">{100*f:g}%</text>')
        s.append(f'<text x="{L+(W-L-R)/2:.0f}" y="{H-px*.5:.1f}" text-anchor="middle">Share of all answers accepted</text>')
        s.append(f'<path d="M{L} {y(target):.1f}H{W-R}" stroke="#655a5d" stroke-width="1.5" stroke-dasharray="6 4"/>'
                 f'<text x="{L+6}" y="{y(target)-px*.45:.1f}">Our aim: {pct0(target)}</text>')
        for k in reversed(style):
            col, dash = style[k]
            d = "".join(f'{"L" if i else "M"}{x(a):.1f} {y(e):.1f}' for i, (a, e) in enumerate(lines[k]))
            s.append(f'<path d="{d}" fill="none" stroke="{col}" stroke-width="{px*(.26 if k == "ours" else .17):.1f}" '
                     f'stroke-dasharray="{dash}" stroke-linejoin="round"/>')
        if "ours" in marks:
            a, e = marks["ours"]
            side = "end" if a > .85 else "start" if a < .15 else "middle"
            s.append(f'<path d="M{x(a):.1f} {T-px*.4:.1f}V{H-B}" stroke="#655a5d"/><text x="{x(a):.1f}" y="{T-px*.8:.1f}" text-anchor="{side}">Our setting</text>'
                     f'<circle cx="{x(a):.1f}" cy="{y(e):.1f}" r="{px*.5:.1f}" fill="#7d1a3a" stroke="#faf6ee" stroke-width="2"/>')
        if "B0" in marks:
            a, e = marks["B0"]
            q = px * .8
            s.append(f'<rect x="{x(a)-q/2:.1f}" y="{y(e)-q/2:.1f}" width="{q}" height="{q}" fill="#655a5d" stroke="#faf6ee" stroke-width="1.5"/>'
                     f'<text x="{x(a):.1f}" y="{y(e)-px*.8:.1f}" text-anchor="{"end" if a > .9 else "middle"}" fill="#1c1517">No checks</text>')
        return "".join(s) + "</svg>"

    @staticmethod
    def legend(px):
        key = lambda c, d, w: (f'<svg width="{px*2.2:.0f}" height="{px*.7:.0f}" viewBox="0 0 26 8"><path d="M1 4H25" stroke="{c}" '   # noqa: E731
                               f'stroke-width="{w}" stroke-dasharray="{d}"/></svg>')
        return ('<div class="legend">' + "".join(f"<span>{key(c, d, w)}{t}</span>" for c, d, w, t in (
            ("#7d1a3a", "", 3.5, "Parchi"), ("#0f7a80", "8 4", 2.5, "With label question (dropped)"),
            ("#6b7a99", "2 4", 2.5, "+ repeats"))) + "</div>")
