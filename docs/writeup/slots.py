"""Named slots for the write-up and the slides. Every measured number comes from a results file.

A slot whose key is not there prints a red TBD. With final=True a build must stop if `missing` is not empty.
Sources: results.json and curves.json (written by evaluate.py), dropped.json (checks tried on calibration papers),
examples.json (examples.py), words.json, docs/data/links.json."""
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NOTHING = object()

SETS = {"sroie": "SROIE", "cord": "CORD v2", "realdoc": "RealDoc-Bench", "stress": "Our stress papers", "all": "All test papers"}
CONDITIONS = {"clean": "clean pages", "blur": "blur", "skew": "tilted photos", "photocopy": "bad photocopies",
              "lowres": "low resolution", "handwriting": "handwriting", "stamp": "stamps", "missing": "missing values",
              "contradiction": "totals that contradict", "injection": "orders hidden on the page"}
RIVAL = {"b2": "Patram's own confidence", "b4": "confidence plus repeated asks"}

# the checks tried on calibration papers: id in dropped.json, name, what it asks. The kept one stands last.
TRIED = [("own", "Token certainty alone", "How sure was Patram of its weakest token?"),
         ("format", "Format checks (no model)", "Check digit, commas and sums right?"),
         ("r2", "Answer as JSON", "Same value when asked for JSON?"),
         ("r4", "Copy out the line", "Same value in the copied line?"),
         ("r5", "Read an enlarged cut", "Same value when enlarged?"),
         ("r3", "Page to Markdown", "Is the value in the page text?"),
         ("r6", "Say if it is there", "Printed, unreadable or absent?"),
         ("cover", "Cover a strip, ask again", "Does the answer go away?"),
         ("repeats", "Ask {n} times more (baseline)", "Same answer each time?"),
         ("r8", "Name the value's label", "Is it a label of the field we asked for?")]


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


# slot -> (file, key, format)
SLOTS = {
    "target": ("results", "method.target_error", pct0),
    "cal_rows": ("results", "method.calibration_rows", count),
    "cal_docs": ("results", "method.calibration_docs", count),
    "cal_accepted": ("results", "method.calibration.accepted", count),
    "cal_wrong": ("results", "method.calibration.wrong", count),
    "cal_upper": ("results", "method.calibration.upper95", pct),
    "frozen_at": ("results", "method.frozen_at", clock),
    "person": ("results", "test.methods.ours.to_person", pct),
    "unanswerable": ("results", "test.methods.ours.unanswerable", count),
    "abstain_right": ("results", "test.methods.ours.abstain_right", count),
    "calls": ("results", "test.methods.ours.calls_per_page", one),
    "seconds": ("results", "test.methods.ours.seconds_per_page", one),
    "b0_err": ("results", "test.methods.B0.silent_error", pct),
    "at_target_ours": ("results", "test.methods.ours.coverage_at_2pct", pct),
    "at_target_b2": ("results", "test.methods.B2.coverage_at_2pct", pct),
    "at_target_b4": ("results", "test.methods.B4.coverage_at_2pct", pct),
    "perfect_ours": ("results", "test.headline.perfect_docs.ours", count),
    "perfect_b2": ("results", "test.headline.perfect_docs.b2", count),
    "perfect_of": ("results", "test.headline.perfect_docs.of", count),
    "free_n": ("results", "test.headline.rule_free.n", count),
    "free_ours": ("results", "test.headline.rule_free.ours.wrong", count),
    "free_b2": ("results", "test.headline.rule_free.b2.wrong", count),
    "with_acc": ("results", "ablations.full.coverage", pct),
    "with_err": ("results", "ablations.full.silent_error", pct),
    "ex_missing_answer": ("examples", "missing.answer", text),
    "ex_missing_sure": ("examples", "missing.lowest_token_probability", pct),
    "ex_missing_label": ("examples", "missing.label_reply", text),
    "ex_digit_answer": ("examples", "digit.answer", text),
    "ex_digit_gold": ("examples", "digit.gold.0", text),
    "ex_digit_label": ("examples", "digit.label_reply", text),
    "ex_held_answer": ("examples", "held.answer", text),
    "ex_held_gold": ("examples", "held.gold.0", text),
    "ex_held_label": ("examples", "held.label_reply", text),
    "ex_row_answer": ("examples", "row.answer", text),
    "ex_row_gold": ("examples", "row.gold.0", text),
    "ex_row_sure": ("examples", "row.lowest_token_probability", pct),
    "ex_row_label": ("examples", "row.label_reply", text),
    "receipt_answers": ("words", "receipts.answers", count),
    "receipt_wrong": ("words", "receipts.wrong", count),
    "receipt_own": ("words", "receipts.own", count),
    "receipt_label": ("words", "receipts.label", one),
    "tried_answers": ("dropped", "answers", count),
    "tried_wrong": ("dropped", "wrong_all", count),
    "tried_papers": ("dropped", "papers", count),
    "tried_accepted": ("dropped", "accepted", count),
    "fail_1": ("words", "fail_1", text),
    "fail_2": ("words", "fail_2", text),
    "link_repo": ("links", "repo", text),
    "link_video": ("links", "video", text),
}
for _s in SETS:
    _m = "test.methods" if _s == "all" else f"test.by_set.{_s}"
    _h = "test.headline" if _s == "all" else f"test.by_set.{_s}.headline"
    SLOTS.update({
        f"{_s}_n": ("results", f"{_m}.ours.n", count), f"{_s}_docs": ("results", f"{_m}.ours.n_docs", count),
        f"{_s}_acc": ("results", f"{_m}.ours.coverage", pct), f"{_s}_err": ("results", f"{_m}.ours.silent_error", pct),
        f"{_s}_err_ci": ("results", f"{_m}.ours.ci95.silent_error", span),
        f"{_s}_acc_n": ("results", f"{_h}.equal_acceptance.ours.accepted", count),
        f"{_s}_w_ours": ("results", f"{_h}.equal_acceptance.ours.wrong", count),
        f"{_s}_w_b2": ("results", f"{_h}.equal_acceptance.b2.wrong", count),
        f"{_s}_w_b4": ("results", f"{_h}.equal_acceptance.b4.wrong", count)})


class Slots:
    def __init__(self, results: Path | None = None):
        results = Path(results or ROOT / "results/results.json")
        read = lambda p: json.loads(p.read_text()) if p.is_file() else {}          # noqa: E731
        near = lambda name, home: read(results.with_name(name)) or read(home)      # noqa: E731  a trial may bring its own
        self.data = {"results": read(results), "curves": read(results.with_name("curves.json")),
                     "dropped": near("dropped.json", ROOT.parent / "pilot/dropped.json"),
                     "examples": read(HERE / "examples.json"), "words": near("words.json", HERE / "words.json"),
                     "links": read(ROOT / "docs/data/links.json")}
        self.missing: dict[str, str] = {}
        self.problems: list[str] = []
        reads = self.raw("results", "method.reads")
        if reads is not NOTHING and set(reads) != {"r1", "r8"}:
            self.problems.append(f"the text says: one question and one backward question (r1, r8), but method.reads is {reads}. "
                                 "Fix: change section 2 and slides 3 to 5")
        if self.raw("words", "repeat_veto") is True:
            self.problems.append("repeats joined the method. Fix by hand: \"kept one\" (section 2, slide 5), the slide 3 drawing and title, "
                                 "and the word baseline in the tried table; then remove this check")
        if results.with_name("CHANGES.md").is_file():
            self.problems.append("results/CHANGES.md exists: the method changed after the test was scored, so "
                                 "\"scored once\" is not true. Fix: change that sentence in both files")
        kept, own = self.tried("r8"), self.tried("own")
        if kept and own:
            better = [n for k, n, _ in TRIED if k != "r8" and (t := self.tried(k)) and t[1] <= kept[1] and t[0] <= kept[0]]
            if better:
                self.problems.append(f"dropped.json: {', '.join(better)} did as well as the kept check for no more calls. "
                                     "Fix: the text cannot say that the kept check earned its place")

    def tried(self, k):
        """(calls per answer, wrong let through) of one check that was tried."""
        at = {"own": "own", "format": "more.zero_call_checks"}.get(k, f"checks.{k}")
        v = [self.raw("dropped", f"{at}.{x}") for x in ("calls", "wrong")]
        return None if NOTHING in v or None in v else v

    def tried_rows(self):
        out = []
        for k, name, asks in TRIED:
            t = self.tried(k)
            n = self.raw("dropped", "checks.repeats.n")
            name = name.replace("{n} times", {1: "once", 2: "two times", 8: "eight times"}.get(n, "two times"))
            where = "dropped.json: " + {"own": "own", "format": "more.zero_call_checks"}.get(k, f"checks.{k}")
            out.append((k, name, asks, *((f"{t[0]:.2g}", f"{t[1]:.0f}") if t else
                                         (self.need(f"tried_{k}", where + ".{calls, wrong}"),) * 2)))
        return out

    def raw(self, file, key):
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
        if name not in SLOTS:
            raise SystemExit(f"unknown slot {name}")
        file, key, fmt = SLOTS[name]
        v = self.raw(file, key)
        if v is NOTHING or (v is None and file in ("words", "links", "examples")):
            return self.need(name, f"{file}.json: {key}")
        return fmt(v).replace("&", "&amp;").replace("<", "&lt;")

    def fill(self, s):
        return re.sub(r"\{\{(\w+)\}\}", lambda m: self(m[1]), s)

    # ---- sentences chosen by the numbers, so that they are true whichever way the result falls
    def _duel(self, part, rival):
        h = "test.headline" if part == "all" else f"test.by_set.{part}.headline"
        ci = self.raw("results", f"{h}.equal_acceptance.{rival}_minus_ours_wrong_ci95")
        w, o = (self.raw("results", f"{h}.equal_acceptance.{x}.wrong") for x in (rival, "ours"))
        if NOTHING in (ci, w, o):
            return None
        side = "same" if not ci or ci[0] is None or ci[0] <= 0 <= ci[1] else "better" if ci[0] > 0 else "worse"
        return side, w, o

    def say_verdict_title(self):
        d = self._duel("all", "b2")
        if d is None:
            return self.need("verdict_title", "results.json: test.headline.equal_acceptance",
                             "TBD: result sentence, chosen by the numbers")
        return {"better": "At the same share accepted, Parchi lets fewer wrong values through",
                "same": "At the same share accepted, we could not show a clear gain",
                "worse": "At the same share accepted, Patram's own confidence did better"}[d[0]]

    def say_verdict(self):
        d = [self._duel("all", r) for r in RIVAL]
        if None in d:
            return self.need("verdict", "results.json: test.headline.equal_acceptance",
                             "TBD: result sentence, chosen by the numbers")
        end = {"better": "Parchi did better, beyond chance", "same": "too close to call", "worse": "Parchi did worse, beyond chance"}
        (s1, w1, o1), (s2, w2, o2) = d
        return (f"With the same number accepted, Parchi let {o1:,.5g} wrong values through and {RIVAL['b2']} {w1:,.5g}: {end[s1]}. "
                f"Against {RIVAL['b4']} it was {o2:,.5g} to {w2:,.5g}: {end[s2]}.")

    def say_losses(self):
        out = []
        for word, text in (("worse", "Parchi did worse"), ("same", "No clear gain")):
            for r in RIVAL:
                duels = {p: self._duel(p, r) for p in list(SETS)[:-1]}
                if None in duels.values():
                    return self.need("losses", "results.json: test.by_set.*.headline.equal_acceptance",
                                     "TBD: where a baseline did as well or better")
                hit = [SETS[p].replace("Our", "our") for p, d in duels.items() if (d[0] if d[0] in ("better", "same") else "worse") == word]
                if hit:
                    out.append(f"{text} against {RIVAL[r]} on {', '.join(hit)}.")
        return " ".join(out) or "None of the four sets, taken alone, showed a baseline doing as well as Parchi."

    def say_losses_short(self):
        d = {p: [self._duel(p, r) for r in RIVAL] for p in list(SETS)[:-1]}
        if any(x is None for v in d.values() for x in v):
            return self.need("losses_short", "results.json: test.by_set.*.headline.equal_acceptance",
                             "TBD: sets without a clear gain")
        bad = [SETS[p].replace("Our", "our") for p, v in d.items() if any(x[0] != "better" for x in v)]
        return ("No clear gain over at least one baseline on: " + ", ".join(bad) + ".") if bad else \
            "Each of the four sets shows a gain over both baselines."

    def say_worst(self):
        c = self.raw("results", "test.by_condition")
        if c is NOTHING:
            return self.need("worst", "results.json: test.by_condition.*.ours")
        rows = [(v["ours"]["silent_error"], v["ours"]["wrong"], v["ours"]["accepted"], CONDITIONS[k])
                for k, v in c.items() if k in CONDITIONS and v["ours"]["accepted"] >= 20 and v["ours"]["wrong"]]
        rows.sort(reverse=True)
        return ", ".join(f"{name} ({w} wrong of {a} accepted)" for _, w, a, name in rows[:3]) or "none with a wrong accepted value"

    def say_aim(self):
        e, t = self.raw("results", "test.methods.ours.silent_error"), self.raw("results", "method.target_error")
        if NOTHING in (e, t):
            return self.need("aim", "results.json: test.methods.ours.silent_error, method.target_error",
                             "TBD: aim met or missed")
        if e is None:
            return "No value was accepted."
        return f"That meets our aim of {pct0(t)}." if e <= t else f"That misses our aim of {pct0(t)}."

    def say_bound(self):
        b = self.raw("results", "method.calibration.bound_met")
        if b is NOTHING:
            return self.need("bound", "results.json: method.calibration.bound_met", "TBD: bound met or not")
        return "The aim was met there." if b else "That bound could not meet the aim, so we set the limit by the observed error."

    def say_abstain_rule(self):
        rules = {"ask_idk": "Patram says that it does not know, or gives no value", "never": "Patram gives no value",
                 "none": "Patram gives no value"}
        r = self.raw("results", "method.abstain_rule")
        return rules[r] if r in rules else self.need(
            "abstain_rule", f"results.json: method.abstain_rule (sentences exist for {', '.join(rules)})", "TBD: rule for leaving a value blank")

    def say_decision(self):
        d = self.raw("words", "decision")
        limit = " Otherwise Patram's certainty decides: below the limit, a person looks."
        text = {"token": "If it is the label of another field, a person looks, however sure Patram was." + limit.replace("certainty", "least certain token"),
                "entropy": "If it is the label of another field, a person looks, however sure Patram was." + limit,
                "logistic": "A small logistic model turns the certainty and the label reply into one risk of being wrong. "
                            "Below the limit, Parchi accepts; above it, a person looks."}
        return text[d] if d in text else self.need("decision", "words.json: decision (token, entropy or logistic)", "TBD: how the two are joined")

    def say_rules(self):
        """The free rules that the calibration choice kept: words.json rules, a list; [] means none."""
        names = {"gstin": "GSTIN check digit", "commas": "comma places in amounts", "sums": "sums on the bill",
                 "same": "one number for two fields"}
        r = self.raw("words", "rules")
        if r is NOTHING or r is None:
            return self.need("rules", "words.json: rules (list of gstin, commas, sums, same; [] = none)", "TBD: free rules, or none.")
        return "Checks that cost no call: " + ", ".join(names[x] for x in r) + ". If one fails, a person looks." if r else "No other rule is used."

    def say_free_line(self):
        """Only worth a line when rules are part of the method."""
        if self.raw("words", "rules") == []:
            return ""
        return self.fill("<li><b>Values no rule can check</b> (vehicle numbers, weights, dates): {{free_ours}} wrong against {{free_b2}}, "
                         "of {{free_n}} questions.</li>")

    def say_tried_note(self):
        kept, own = self.tried("r8"), self.tried("own")
        ci = self.raw("dropped", "checks.r8.minus_own_ci95")
        if not kept or not own or ci is NOTHING:
            return self.need("tried_note", "dropped.json: own, checks.r8.{calls, wrong, minus_own_ci95}", "TBD: what the kept check gained")
        if kept[1] >= own[1]:
            return f"On these papers the label question brought no gain ({kept[1]:.3g} wrong, {own[1]:.3g} without it)."
        s = f"On these papers the label question let {kept[1]:.3g} wrong values through instead of {own[1]:.3g}. "
        s += f"The 95% range of the change is {ci[0]:.3g} to {ci[1]:.3g}"
        return s + (", all below zero." if ci[1] < 0 else ": a likely gain, not a proven one.")

    def say_repeat_line(self):
        r = self.raw("words", "repeat_veto")
        if r is NOTHING or r is None:
            return self.need("repeat_line", "words.json: repeat_veto (true or false)", "TBD: repeats part of the method, or not.")
        return "Parchi also asks the question again; another answer sends it to a person." if r else ""

    def _without(self, what, fmt):
        v = self.raw("results", f"ablations.without read r8.{what}")
        return self.need(f"without_{what}", f"results.json: ablations[\"without read r8\"].{what}") if v is NOTHING else fmt(v)

    def say_without_acc(self):
        return self._without("coverage", pct)

    def say_without_err(self):
        return self._without("silent_error", pct)

    # ---- the chart: same drawing as the results page (docs/assets/app.js, drawChart)
    def chart(self, W, H, px, L=52, B=None):
        c, r = self.raw("curves", "test"), self.raw("results", "test.methods")
        T, R, B = px * 2.1, 10, B or px * 3.4
        if NOTHING in (c, r):
            self.need("chart", "curves.json: test.*, results.json: test.methods.*")
            return (f'<svg viewBox="0 0 {W} {H}" width="{W}" height="{H}"><rect x="2" y="2" width="{W-4}" height="{H-4}" '
                    f'fill="none" stroke="#b3201f" stroke-width="2" stroke-dasharray="8 6"/><text x="{W/2}" y="{H/2}" '
                    f'text-anchor="middle" fill="#b3201f" font-size="{px*1.4}" font-weight="700">TBD: chart from curves.json</text></svg>')
        n, lines = r["ours"]["n"], {}
        style = {"ours": ("#7d1a3a", "", "Parchi"), "B2": ("#0f7a80", "8 4", "Patram's own confidence"),
                 "B4": ("#6b7a99", "2 4", "Confidence + repeated asks")}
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
            col, dash, _ = style[k]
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
                     f'<text x="{x(a)-q:.1f}" y="{y(e)-px*.7:.1f}" text-anchor="end" fill="#1c1517">No checks</text>')
        return "".join(s) + "</svg>"

    @staticmethod
    def legend(px):
        key = lambda c, d, w: (f'<svg width="{px*2.2:.0f}" height="{px*.7:.0f}" viewBox="0 0 26 8"><path d="M1 4H25" stroke="{c}" '   # noqa: E731
                               f'stroke-width="{w}" stroke-dasharray="{d}"/></svg>')
        return ('<div class="legend">' + "".join(f"<span>{key(c, d, w)}{t}</span>" for c, d, w, t in (
            ("#7d1a3a", "", 3.5, "Parchi"), ("#0f7a80", "8 4", 2.5, "Patram's own confidence"),
            ("#6b7a99", "2 4", 2.5, "Confidence + repeated asks"))) + "</div>")
