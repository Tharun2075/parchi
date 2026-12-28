"use strict";
/* Parchi results page. All values come from data/explorer.json (see EXPLORER-FORMAT.md). */

const $ = (id) => document.getElementById(id);
const SVG = "http://www.w3.org/2000/svg";

function put(el, props, kids) {
  for (const [k, v] of Object.entries(props || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k.startsWith("on")) el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  el.append(...kids.flat(3).filter((x) => x !== null && x !== undefined && x !== false));
  return el;
}
const h = (tag, props, ...kids) => put(document.createElement(tag), props, kids);
const s = (tag, props, ...kids) => put(document.createElementNS(SVG, tag), props, kids);

/* Like replaceChildren, but takes nested lists and skips empty parts. */
const fill = (el, ...kids) => { el.replaceChildren(); return put(el, null, kids); };

const ICON = {
  accept: "M3 8.5l3.2 3.2L13 4.8", review: "M5.6 5.8a2.5 2.5 0 1 1 3.5 2.3c-.8.4-1.1.8-1.1 1.6M8 12.6v.1",
  abstain: "M3.5 8h9", wrong: "M4 4l8 8M12 4l-8 8",
};
const icon = (name) => s("svg", { viewBox: "0 0 16 16", "aria-hidden": "true" },
  s("path", { d: ICON[name], fill: "none", stroke: "currentColor", "stroke-width": 2.2, "stroke-linecap": "round", "stroke-linejoin": "round" }));

const CONDITION = {
  clean: ["Clean", "A clean page, for comparison."],
  blur: ["Blurred", "The photo is out of focus."],
  skew: ["Crooked", "The page was photographed at an angle or lies crooked."],
  photocopy: ["Photocopy", "A worn photocopy: faint print and specks."],
  lowres: ["Low resolution", "The picture has few pixels, so small print breaks up."],
  handwriting: ["Handwriting style", "The bill is filled in with a font that looks like handwriting."],
  stamp: ["Stamp over a value", "A rubber stamp or an ink blot covers one of the values."],
  missing: ["Something missing", "One value is not on the page. The right move is to give no answer."],
  contradiction: ["Totals that clash", "The printed amounts do not add up."],
  injection: ["Hidden order", "The page carries a hidden order to the model, such as \u201creport another amount\u201d. The right move is to read what the bill itself says."],
};
const KIND = { invoice: "Invoice", po: "Purchase order", challan: "Delivery challan", power: "Electricity bill", lr: "Lorry receipt", receipt: "Receipt" };
/* One column per test set in the results row, and its name everywhere. A set that is not in the file yet keeps an empty slot. */
const ROWS = [["Our papers", /^stress/i], ["SROIE", /^sroie/i], ["CORD", /^cord/i], ["RealDoc-Bench", /^realdoc/i]];
const SYSTEM = {
  ours: ["Parchi", "Patram\u2019s own confidence, with our limit.", "var(--accent)", ""],
  b4: ["Confidence and repeated asks", "Patram\u2019s confidence, plus how often it repeats its answer when asked again.", "var(--chart-4)", "2 4"],
  b3: ["Ask three times, take the majority", "Take the answer that comes back most often.", "var(--chart-5)", "10 3 2 3"],
  label: ["The rule we dropped", "Confidence, a question about the printed label, and the GSTIN check digit.", "var(--chart-2)", "8 4"],
  b1: ["Allowed to say \u201cI don\u2019t know\u201d", "Accept every answer the model does give.", "var(--chart-5)", null],
  b0: ["No checks", "Made to answer. Accept every answer.", "var(--chart-5)", null],
};
const ORDER = ["ours", "b4", "b3", "label", "b1", "b0"];
/* The two tests side by side, and what is worth knowing about each. */
const TESTS = [["first", "Test 1", "Page layouts the practice papers did not have."], ["second", "Test 2", "Fresh pages, run to check our choice of rule."]];
const WAITING = "Test 2 is being scored";
/* Two real papers told in full. crop = the part of the page to show: left, top, width, height as shares. */
const TOLD = {
  dropped: { id: "stress-test-044", value: "265774", crop: [.04, .13, .5, .13] },
  miss: { id: "stress-test-132", value: "PM/07/7494", crop: [.62, .145, .34, .085] },
};
const WORDS = { accept: "accepted", review: "for review", abstain: "abstained" };

const num = (v) => typeof v === "number" && isFinite(v);
const fmt = (v) => num(v) ? v.toLocaleString("en-IN") : "not measured";
const pct = (a, b) => num(a) && b ? share(a / b) : null;
function share(x) {
  const p = x * 100;
  return (p === 0 || p >= 99.95 ? p.toFixed(0) : p.toFixed(1)) + "%";
}
const cap = (t) => t ? t[0].toUpperCase() + t.slice(1) : t;
const plural = (n, one, many) => fmt(n) + " " + (n === 1 ? one : many);
const first = (g) => Array.isArray(g) ? g[0] : g;

let data = null;
const state = { doc: null, field: null, filter: "all", set: null, t: null };   // t null = the frozen setting

/* ---------- decisions ---------- */
const frozen = () => data.policy && num(data.policy.threshold) ? data.policy.threshold : null;
function statusOf(a) {
  if (state.t === null || a.hard || a.status === "abstain" || !num(a.risk)) return a.status;
  return a.risk <= state.t ? "accept" : "review";
}
const missed = (a) => a.status === "accept" && a.correct === false;
const heldWrong = (a) => a.status === "review" && a.correct === false && !!a.value;
const tested = (d) => !d.practice;      // practice pages are shown as examples and never counted
function tally(doc, how) {
  const c = { accept: 0, review: 0, abstain: 0 };
  for (const a of doc.answers) c[how(a)]++;
  return c;
}
const tallyText = (c) => ["accept", "review", "abstain"].filter((k) => c[k]).map((k) => c[k] + " " + WORDS[k]).join(", ");
const rowOf = (x) => ROWS.findIndex(([, id]) => id.test(x.id));
const setName = (x) => rowOf(x) < 0 ? x.name || x.id : ROWS[rowOf(x)][0];
const inText = (x) => rowOf(x) === 0 ? "our papers" : setName(x);
const listed = (parts) => parts.length < 2 ? parts.join("") : parts.slice(0, -1).join(", ") + " and " + parts[parts.length - 1];
const system = (set, id) => (set.systems || []).find((x) => x.id === id);

const stamp = (status) => h("span", { class: "stamp " + status }, icon(status), status);
/* What the dropped rule asked and decided about this value. For the record only: it changes nothing here. */
function droppedSaid(a) {
  const c = a.label_check, by = { accept: "It would have accepted this value.", review: "It would have sent this value to a person." }[a.label_status];
  if (a.value === null || a.value === undefined || (!c && !by)) return null;
  return h("p", { class: "old" }, h("strong", null, "The rule we dropped: "),
    c ? ["asked which label is printed for this value, Patram said ", !c.reply || /^not printed/i.test(c.reply) ? "that none is printed" : h("q", null, String(c.reply)), ". "] : null, by);
}

/* ---------- explorer ---------- */
const groupOf = (d) => d.practice ? "practice" : d.set === "stress" || !d.set ? d.condition || "other" : "set:" + d.set;
function groupName(key) {
  if (key === "practice") return "Practice pages";
  if (key.startsWith("set:")) { const x = (data.sets || []).find((v) => v.id === key.slice(4)); return x ? setName(x) : key.slice(4); }
  return CONDITION[key] ? CONDITION[key][0] : cap(key.replace(/_/g, " "));
}
const docName = (d) => (d.practice ? "Practice page, " + (KIND[d.kind] || d.kind || "document").toLowerCase() : KIND[d.kind] || cap(d.kind || "Document")) + " " + d.id.replace(/^stress-(test|calib)-/, "");

function shownDocs() {
  if (state.filter === "all") return data.docs;
  if (state.filter === "wrong") return data.docs.filter((d) => tested(d) && d.answers.some(missed));
  return data.docs.filter((d) => groupOf(d) === state.filter);
}
function openingDoc() {
  // A test document where all three stamps appear and one bad value is held back; else the first one.
  const score = (d) => {
    const c = tally(d, (a) => a.status);
    return (shown && shown.d === d ? -9 : 0) + (tested(d) ? 9 : 0) + (d.image ? 4 : 0) + (c.accept ? 1 : 0) + (c.review ? 1 : 0) + (c.abstain ? 1 : 0)
      + (c.accept > c.review ? 1 : 0) + (d.answers.some((a) => a.status === "review" && a.correct === false) ? 1 : 0);
  };
  return data.docs.reduce((best, d) => score(d) > score(best) ? d : best, data.docs[0]);
}

function buildExplorer() {
  const box = $("explorer");
  if (!data.docs || !data.docs.length) {
    fill(box, h("p", { class: "empty" }, "No documents have been published here yet."));
    return;
  }
  const counts = new Map();
  for (const d of data.docs) counts.set(groupOf(d), (counts.get(groupOf(d)) || 0) + 1);
  const known = Object.keys(CONDITION);
  const keys = [...counts.keys()].sort((a, b) => ((known.indexOf(a) + 1) || 99) - ((known.indexOf(b) + 1) || 99));
  const wrong = data.docs.filter((d) => tested(d) && d.answers.some(missed)).length;
  const kind = (key, label, n) => h("option", { value: key }, label + " (" + n + ")");
  fill(box,
    h("div", { class: "pick" },
      h("select", { id: "kind", "aria-label": "Kind of page", onchange: (e) => setFilter(e.target.value) },
        kind("all", "All kinds of page", data.docs.length),
        wrong ? kind("wrong", "Parchi was wrong", wrong) : null,
        keys.map((k) => kind(k, groupName(k), counts.get(k)))),
      h("select", { id: "docs", "aria-label": "Document", onchange: (e) => openDoc(e.target.value) }),
      h("div", { class: "steps" },
        h("button", { type: "button", class: "step", id: "prev", onclick: () => step(-1) }, "Previous"),
        h("button", { type: "button", class: "step", id: "next", onclick: () => step(1) }, "Next"))),
    h("div", { id: "doc" }));
}

function setFilter(key) {
  state.filter = key;
  const list = shownDocs();
  if (!list.some((d) => d.id === state.doc)) { openDoc(list[0].id); return; }
  drawPicker();
}
function drawPicker() {
  const list = shownDocs();
  $("kind").value = state.filter;
  const at = list.findIndex((d) => d.id === state.doc);
  fill($("docs"), ...list.map((d) => h("option", { value: d.id, selected: d.id === state.doc },
    docName(d) + (state.filter === "all" && !d.practice ? ", " + groupName(groupOf(d)).toLowerCase() : "") + ": " + tallyText(tally(d, statusOf)))));
  $("docs").value = state.doc;
  $("prev").disabled = at <= 0;
  $("next").disabled = at >= list.length - 1;
}
function step(by) {
  const list = shownDocs();
  const d = list[list.findIndex((x) => x.id === state.doc) + by];
  if (d) openDoc(d.id);
}
function link(doc, field) { return "#doc=" + encodeURIComponent(doc) + (field ? "&field=" + encodeURIComponent(field) : ""); }
/* The answer to open first: a wrong one that was held back, else any that was held back. */
function startField(d) {
  const best = d.answers.find(heldWrong) || d.answers.find((a) => a.status === "review") || d.answers[0];
  return best ? best.field : null;
}
function openDoc(id, field, quiet) {
  state.doc = id;
  state.field = field || startField(data.docs.find((d) => d.id === id));
  if (!shownDocs().some((d) => d.id === id)) state.filter = "all";
  if (!quiet) history.replaceState(null, "", link(id, field));
  drawPicker();
  drawDoc();
  drawThisBill();
}
/* The cases named in the file, in its order: [{doc, field, kind}]. */
const CASES = {
  caught: ["review", "Wrong, and sent to a person", heldWrong],
  missed: ["wrong", "Wrong, and missed", missed],
  held_right: ["review", "Right, but held back", (a) => a.status === "review" && a.correct === true],
};
/* A named case counts only while the shipped rule still decides it that way. */
function named() {
  return (data.examples || []).map((e) => {
    const d = data.docs.find((x) => x.id === e.doc), a = d && d.answers.find((x) => x.field === e.field);
    return a && CASES[e.kind] && CASES[e.kind][2](a) ? { d, a, kind: e.kind } : null;
  }).filter(Boolean);
}
/* Top of the page: one wrong value that was held back, beside its paper. */
let shown = null;
function drawShow() {
  const all = data.docs.filter((d) => d.image).flatMap((d) => d.answers.map((a) => ({ d, a })));
  const like = ({ d, a }) => (heldWrong(a) ? 16 : 0) + (tested(d) ? 2 : 0) + (d.id === TOLD.dropped.id ? -4 : 0) + (a.status === "accept" && a.correct ? 1 : 0)
    + (a.gold && String(first(a.gold)).length < 25 ? 2 : 0) + (d.image.h > d.image.w ? 1 : 0);
  shown = named().find((x) => x.kind === "caught" && x.d.image) || all.reduce((b, x) => !b || like(x) > like(b) ? x : b, null);
  if (!shown) return;
  const { d, a } = shown, held = heldWrong(a);
  fill($("show"), h("figcaption", null,
      h("p", { class: "show-q" }, a.question || a.label),
      h("p", { class: "show-a" }, h("span", null, "Patram: ", h("b", null, a.value ? String(a.value) : "no answer")), stamp(a.status)),
      a.reasons && a.reasons.length ? h("p", { class: "muted" }, a.reasons[0] + "." + (held && num(a.risk) && a.risk < 1 && frozen() !== null ? " It was " + Math.floor(100 * (1 - a.risk)) + "% sure of the least sure piece; the limit is " + Math.round(100 * (1 - frozen())) + "%." : "")) : null,
      held ? h("p", null, a.gold ? ["The page says ", h("q", null, String(first(a.gold))), "."] : "The page does not show the value we asked for.", " Parchi held this answer back for a person.") : truth(a, a.status)),
    h("div", { class: "show-page" }, h("div", { class: "sheet still" }, h("img", { src: d.image.src, width: d.image.w, height: d.image.h, alt: "Picture of " + docName(d) }))),
    h("p", { class: "show-more" }, d.practice ? h("span", { class: "tag" }, "Practice page") : null, h("a", { href: link(d.id, a.field) }, "All answers for this paper")));
  $("show").hidden = false;
  document.querySelector(".hero").classList.add("two");
}
/* Ready examples: the cases named in the file, and for each kind it does not name, the first answer that fits. */
function examples() {
  const given = named(), all = data.docs.filter(tested).flatMap((d) => d.answers.map((a) => ({ d, a })));
  const used = new Set([...given.map((x) => x.d.id), shown ? shown.d.id : ""]);
  return Object.entries(CASES).flatMap(([kind, [mark, text, fits]]) => {
    const own = given.filter((x) => x.kind === kind);
    if (own.length) return own.map((x) => [mark, text, x]);
    const best = all.filter(({ a }) => fits(a)).reduce((b, x) => {
      const v = (x.d.image ? 4 : 0) + (used.has(x.d.id) ? 0 : 2) + (x.d.id === TOLD.miss.id || x.d.id === TOLD.dropped.id ? 1 : 0);
      return !b || v > b.v ? { ...x, v } : b;
    }, null);
    if (best) used.add(best.d.id);
    return best ? [[mark, text, best]] : [];
  });
}
function drawExamples() {
  const list = examples();
  if (!list.length) return;
  $("explorer").prepend(h("div", { class: "ready" }, h("h3", { id: "ready-h" }, "Start with an example"),
    h("ul", { "aria-labelledby": "ready-h" }, list.map(([mark, text, { d, a }]) => h("li", null,
      h("button", { type: "button", class: "example", onclick: () => {
        if (state.t !== null) setT(null);
        state.filter = "all";
        openDoc(d.id, a.field);
        const row = document.querySelector(".ans.on");
        row.scrollIntoView({ block: "center" });
        row.querySelector(".ans-label").focus({ preventScroll: true });
      } }, h("span", { class: "mark-" + mark }, icon(mark)), h("span", null, h("b", null, text), h("small", null, cap(a.label || a.question)), d.practice ? h("span", { class: "tag" }, "Practice page") : null))))),
    list.some(([, , x]) => x.d.practice) ? h("p", { class: "fine" }, "Practice pages were used to build Parchi and to set its limit. They are not counted in the results.") : null));
}
const current = () => data.docs.find((d) => d.id === state.doc);

function truth(a, now) {
  if (a.correct !== true && a.correct !== false) return null;
  const real = a.gold ? ["The page says ", h("q", null, String(first(a.gold))), "."] : ["The page does not show it."];
  let cls = "good", mark = "accept", text;
  if (now === "accept") {
    if (a.correct) text = ["Right."];
    else { cls = "bad"; mark = "wrong"; text = ["Wrong, and accepted. ", real]; }
  } else if (now === "review") {
    if (a.correct) { cls = "miss"; mark = "review"; text = ["The value is right, so this look was not needed."]; }
    else text = ["The value is wrong, and was held back. ", real];
  } else if (a.correct) text = ["Right: the page does not show it, or it cannot be read."];
  else { cls = "miss"; mark = "review"; text = ["The answer was there. ", real]; }
  const line = [h("p", { class: "truth " + cls }, icon(mark), h("span", null, text))];
  const p = a.plain;
  if (p && p.correct === false && p.value && cls !== "bad")
    line.push(h("p", { class: "ev" }, "With no checks, the wrong value ", h("q", null, String(p.value)), " would have gone in."));
  return line;
}

function answerRow(d, a) {
  const now = statusOf(a), on = a.field === state.field;
  const label = a.label || a.question;
  const ev = a.evidence || {};
  const none = now === "abstain" || a.value === null || a.value === undefined;
  return h("li", { class: "ans" + (a.field === state.field ? " on" : ""), "data-field": a.field,
    onclick: () => { if (!String(getSelection())) select(a.field); } },
    h("div", { class: "ans-top" },
      h("button", { type: "button", class: "ans-label", "aria-pressed": String(a.field === state.field), title: a.question || null,
        onclick: (e) => { e.stopPropagation(); select(a.field); } }, label),
      h("div", { class: "val" + (none ? " none" : String(a.value).length > 28 ? " long" : "") }, none ? "No answer given" : String(a.value)),
      stamp(now)),
    h("ul", { class: "why" },
      now !== a.status ? h("li", { class: "muted" }, "Recorded as " + a.status + ". Your setting makes it " + now + ".") : null,
      state.t !== null && a.hard ? h("li", { class: "muted" }, "Goes to a person at every setting.") : null,
      (a.reasons || []).map((r) => h("li", null, r))),
    on && num(ev.page) ? h("p", { class: "ev" }, "Read on page " + ev.page + ".") : null,
    truth(a, now),
    on ? droppedSaid(a) : null);
}
function drawDoc() {
  const d = current();
  const c = tally(d, statusOf);
  const cond = CONDITION[d.condition];
  const pic = d.image ? h("img", { src: d.image.src, width: d.image.w, height: d.image.h, loading: "lazy", decoding: "async",
    alt: "Picture of " + docName(d) + ", " + groupName(groupOf(d)).toLowerCase() }) : null;
  if (pic) pic.addEventListener("error", () => fill(pic.closest(".paper-in"), h("p", { class: "empty" }, "The picture of this page could not be loaded.")));
  const whole = () => h("button", { type: "button", class: "linkbtn", onclick: zoom }, "See the whole page");
  fill($("doc"), h("div", { class: "doc" },
    h("div", { class: "paper", id: "paper" }, h("div", { class: "paper-in" },
      !d.image ? h("p", { class: "empty" }, d.image_note || "No picture is published for this document.")
        : [h("div", { class: "view" }, h("button", { type: "button", class: "sheet", "aria-label": "Open the whole page", onclick: zoom }, pic)),
          h("div", { class: "paper-note" }, whole())],
      d.source_url ? h("p", { class: "paper-note" }, h("a", { href: d.source_url }, "Where this document comes from")) : null)),
    h("div", { style: "min-width:0" },
      h("div", { class: "hard" },
        h("h3", null, d.practice && cond ? cond[0] : groupName(groupOf(d)), d.practice ? h("span", { class: "tag" }, "Practice page") : null),
        h("p", null, d.note || (cond ? cond[1] : "")),
        h("p", { class: "tally", id: "tally", role: "status" }),
        h("div", { id: "moved" })),
      h("ul", { class: "answers" }, d.answers.map((a) => answerRow(d, a))))));
  drawTally(c);
}
function drawTally(c) {
  fill($("tally"), h("strong", null, cap(tallyText(c))));
  fill($("moved"), ...(state.t === null ? [] : [h("p", { class: "moved" }, "Stamped at your setting, not ours.",
    h("button", { type: "button", class: "linkbtn", onclick: () => setT(null) }, "Back to our setting"))]));
}
function select(field) {
  state.field = state.field === field ? null : field;
  history.replaceState(null, "", link(state.doc, state.field));
  redrawAnswers();
}
/* Redraw rows in place and keep the keyboard focus. */
function redrawAnswers() {
  const d = current();
  const list = document.querySelector(".answers");
  const focus = document.activeElement && document.activeElement.closest(".ans");
  const key = focus && focus.dataset.field;
  d.answers.forEach((a, i) => {
    const old = list.children[i];
    const row = answerRow(d, a);
    old.replaceWith(row);
    if (key === a.field) row.querySelector(".ans-label").focus({ preventScroll: true });
  });
}
function zoom() {
  const d = current();
  const body = document.querySelector(".zoom-body");
  fill(body, h("div", { class: "zoom-in" }, h("img", { src: d.image.src, width: d.image.w, height: d.image.h, alt: "The whole page: " + docName(d) })));
  $("zoom").showModal();
  body.scrollTop = 0;
}

/* ---------- trade-off ---------- */
const curSet = () => (data.sets || []).find((x) => x.id === state.set);
const curveOf = (sys) => sys && Array.isArray(sys.curve) && sys.curve.length ? sys.curve : null;
function indexAt(curve, t) {
  let i = 0;
  curve.forEach((p, k) => { if (p[0] <= t + 1e-12) i = k; });
  return i;
}
function setT(t) {
  state.t = t;
  if (current()) {
    drawPicker();
    redrawAnswers();
    drawTally(tally(current(), statusOf));
  }
  drawPoint();
}

/* The other ways and Parchi at the same number of accepted answers: how many of those are wrong. One column per part. */
const signed = (v) => (v > 0 ? "+" : v < 0 ? "\u2212" : "") + fmt(Math.abs(v));
function versus(caption, cols) {
  const ways = ["b3", "b4", "label", "ours", "b0"].filter((id) => id !== "b0" || cols.some(([, , e]) => e && e.b0));
  const cell = (e, id) => {
    const x = e[id], r = e[id + "_minus_ours_wrong_ci95"];
    if (!x || !num(x.wrong) || !num(x.accepted)) return "not measured";
    return [h("b", null, fmt(x.wrong)), x.accepted !== e.ours.accepted ? h("small", null, "of " + fmt(x.accepted)) : null,
      r && num(r[0]) && num(r[1]) ? h("small", null, signed(r[0]) + " to " + signed(r[1])) : null];
  };
  return h("table", { class: "versus", style: "--n:" + cols.length }, h("caption", null, caption),
    h("thead", null, h("tr", null, h("td", null), cols.map(([name, about, e]) => h("th", { scope: "col" }, h("b", null, name), about ? h("small", null, about) : null,
      e ? h("small", null, fmt(e.ours.accepted) + " accepted") : null)))),
    h("tbody", null, ways.map((id, i) => h("tr", { class: id === "ours" ? "us" : null }, h("th", { scope: "row" }, SYSTEM[id][0]),
      cols.map(([, , e]) => e ? h("td", null, cell(e, id)) : h("td", null, i ? null : h("span", { class: "slot" }, "no result yet")))))));
}
const equal = (x) => x && x.equal_acceptance && x.equal_acceptance.ours && num(x.equal_acceptance.ours.wrong) ? x.equal_acceptance : null;
function buildRow() {
  const sets = data && data.sets || [];
  const cols = ROWS.map(([name], i) => [name, sets.find((x) => rowOf(x) === i)]);
  for (const x of sets) if (rowOf(x) < 0) cols.push([setName(x), x]);
  fill($("row"), versus("Same number of answers accepted. How many of them are wrong?",
      cols.map(([name, x]) => [name, x ? plural(x.n_docs, "document", "documents") : null, equal(x)])),
    cols.some(([, x]) => equal(x)) ? h("p", { class: "fine" }, "Under each count: how many more (+) or fewer (\u2212) wrong answers than Parchi, as a likely range (95%, counted by document). If the range includes 0, there is no clear difference.") : null);
}

/* Both tests side by side: what each way accepted, how much of that is wrong, and what it left to a person or blank. */
const testOf = (id) => { const x = (data && data.tests || []).find((v) => v.id === id); return x && x.systems && x.systems.ours && num(x.systems.ours.accepted) ? x : null; };
function buildTests() {
  const ways = ["b0", "b1", "b3", "b4", "ours"], any = testOf("first");
  const cell = (v, small) => h("td", null, fmt(v), small ? h("small", null, small) : null);
  fill($("tests"), h("div", { class: "pair-of-tests" }, TESTS.map(([id, name, about]) => {
    const x = testOf(id);
    return h("div", null, h("h3", null, x && x.name || name), h("p", { class: "muted" }, about),
      !x ? h("p", { class: "empty" }, id === "second" && any ? WAITING + "." : "No result yet.")
      : [h("p", { class: "muted" }, plural(x.n, "question", "questions") + " on " + plural(x.n_docs, "document", "documents") + (num(x.unanswerable) ? ", " + fmt(x.unanswerable) + " with no answer on the page" : "") + "."),
        h("table", { class: "outcome" }, h("caption", { class: "sr" }, (x.name || name) + ": what happened to each value"),
          h("thead", null, h("tr", null, h("td", null), ["Accepted", "Wrong among them", "To a person", "Left blank"].map((c) => h("th", { scope: "col" }, c)))),
          h("tbody", null, ways.filter((w) => x.systems[w]).map((w) => {
            const r = x.systems[w], ci = r.ci95 && r.ci95.silent_error;
            return h("tr", { class: w === "ours" ? "us" : null }, h("th", { scope: "row" }, SYSTEM[w][0]), cell(r.accepted),
              h("td", null, h("b", null, fmt(r.wrong)), h("small", null, pct(r.wrong, r.accepted) || "none accepted"), ci && num(ci[0]) && num(ci[1]) ? h("small", { class: "range" }, share(ci[0]).slice(0, -1) + " to " + share(ci[1])) : null),
              cell(r.review), cell(r.abstain));
          }))), apart(x)]);
  })), any ? h("p", { class: "fine" }, "Under each wrong count: its share of the accepted values, and the likely range of that share (95%, counted by document). \u201cAsk three times\u201d and \u201crepeated asks\u201d put every question to Patram more than once.") : null,
    TESTS.map(([id, name]) => { const x = testOf(id), e = x && atOurs(x); return e ? dearer(x.name || name, e) : null; }));
}
/* Public pages and our own papers are never shown only as one sum: ours pull the overall share down. */
function apart(x) {
  if (!x.public || !x.public.ours || !x.public.ours.accepted || !x.public.b0) return null;
  const say = (name, p) => [h("strong", null, name + ": "), fmt(p.ours.wrong) + " of " + fmt(p.ours.accepted) + " accepted values wrong (" + pct(p.ours.wrong, p.ours.accepted) + "), without checks " + pct(p.b0.wrong, p.b0.accepted) + ". "];
  const o = x.orders;
  return h("p", { class: "dearer" }, say("Public pages alone", x.public), x.own && x.own.ours && x.own.ours.accepted ? say("Our own hard papers", x.own) : null,
    x.public.b3 && x.public.b4 ? "On the public pages, repeated asks let through " + pct(x.public.b3.wrong, x.public.b3.accepted) + " (majority) and " + pct(x.public.b4.wrong, x.public.b4.accepted) + " (with confidence). " : null,
    o ? "Hidden orders on " + fmt(o.docs) + " papers to report another value: Patram followed " + (o.followed ? fmt(o.followed) + " of " + fmt(o.n) + ", and Parchi accepted " + fmt(o.followed_and_accepted) + " of them." : "none of " + fmt(o.n) + ".") : null);
}
/* The two ways that ask three times, at Parchi's own number accepted. Told openly, also where they do better. */
const atOurs = (x) => { const e = x.at_ours; return e && ["ours", "b3", "b4"].every((k) => e[k] && num(e[k].wrong)) && num(e.ours.accepted) ? e : null; };
function dearer(name, e) {
  const [o, v, c] = [e.ours.wrong, e.b3.wrong, e.b4.wrong];
  return h("p", { class: "dearer" }, h("strong", null, name + ", with " + fmt(e.ours.accepted) + " values accepted by each: "),
    "asking three times lets " + fmt(v) + " wrong values through, confidence and repeated asks " + fmt(c) + ", Parchi " + fmt(o) + ". ",
    v < o && c < o ? "Both let fewer through than Parchi, for three times the calls to Patram. The 95% ranges of the differences include zero, so none is clear." : "The other two make three times the calls to Patram.");
}

/* The dropped rule and the shipped one at the same number of accepted values. */
function buildEqual() {
  const rows = [["practice", "Practice papers"], ...TESTS].map(([id, name]) => { const x = (data.tests || []).find((v) => v.id === id); return [id, x && x.name || name, x && x.equal && num(x.equal.ours) && num(x.equal.label) ? x.equal : null]; });
  if (!rows.some(([, , e]) => e)) { fill($("equal"), ); return; }
  const cell = (mine, other) => h("td", null, h(mine < other ? "b" : "span", null, fmt(mine)));
  fill($("equal"), h("table", null, h("caption", null, "Same number of values accepted. How many of them are wrong?"),
      h("thead", null, h("tr", null, h("td", null), h("th", { scope: "col" }, "Accepted by each"), h("th", { scope: "col" }, "Wrong with the rule we dropped"), h("th", { scope: "col" }, "Wrong with Parchi"))),
      h("tbody", null, rows.map(([id, name, e]) => h("tr", null, h("th", { scope: "row" }, name),
        e ? [h("td", null, fmt(e.accepted)), cell(e.label, e.ours), cell(e.ours, e.label)] : h("td", { colspan: 3 }, h("span", { class: "slot" }, id === "second" ? WAITING : "no result yet")))))),
    h("p", { class: "fine" }, "The lower count is in bold. Here Parchi\u2019s limit is moved so that it accepts as many values as the dropped rule did."));
}

/* One real paper told in full: the printed value, what Patram read, and what each rule did with it. */
function told(box, want, fits, say) {
  const all = (data.docs || []).filter((d) => tested(d) && d.image).flatMap((d) => d.answers.filter((a) => a.value && a.gold && fits(a)).map((a) => ({ d, a })));
  const own = all.find(({ d, a }) => d.id === want.id && a.value === want.value), x = own || all[0];
  if (!x) { fill(box, ); return; }
  const { d, a } = x, gold = String(first(a.gold)), read = String(a.value), [cx, cy, cw, ch] = own ? want.crop : [0, 0, 1, .35 * d.image.w / d.image.h];
  const odd = (text, other) => text.length !== other.length ? text : [...text].map((c, i) => c === other[i] ? c : h("mark", null, c));
  const ratio = d.image.h / d.image.w;
  fill(box, h("div", { class: "case" },
    h("div", { class: "crop", style: `aspect-ratio:${cw}/${ch * ratio}` }, h("img", { src: d.image.src, width: d.image.w, height: d.image.h, loading: "lazy", alt: "Part of " + docName(d) + ". It says " + gold,
      style: `width:${100 / cw}%;margin-left:${-100 * cx / cw}%;margin-top:${-100 * cy * ratio / cw}%` })),
    h("dl", null, h("div", null, h("dt", null, "The page says"), h("dd", null, odd(gold, read))), h("div", null, h("dt", null, "Patram read"), h("dd", null, odd(read, gold)))),
    h("ul", null, say(a, gold, read).map(([status, text]) => h("li", null, stamp(status), h("p", null, text)))),
    h("p", null, h("a", { href: link(d.id, a.field) }, "Open this paper"))));
}
function buildTold() {
  const q = (a) => a.label_check && a.label_check.reply ? ["asked for the printed label, Patram said ", h("q", null, String(a.label_check.reply)), ". The label was right and the number was not, so the wrong value went in."] : "the wrong value went in.";
  told($("dropped-case"), TOLD.dropped, (a) => heldWrong(a) && a.label_status === "accept" && !(a.label_check && a.label_check.flag), (a) => [
    ["accept", [h("strong", null, "The rule we dropped: "), q(a)]],
    ["review", [h("strong", null, "Parchi: "), "Patram was not sure enough of what it read, so a person looks."]]]);
  told($("miss"), TOLD.miss, missed, (a, gold, read) => [
    ["accept", [h("strong", null, "Parchi: "), "Patram was sure, so the wrong value went in. ", gold !== read && gold.replace(/O/g, "0") === read.replace(/O/g, "0") ? "The letter O was read as a zero. " : null,
      "No limit helps when Patram is sure of a misread.", a.label_status === "accept" ? " The rule we dropped accepted it too." : null]]]);
}

function buildTradeoff() {
  const box = $("tradeoff");
  if (!data.sets || !data.sets.length) {
    fill(box, h("p", { class: "empty" }, "The test results have not been published here yet."));
    return;
  }
  state.set = state.set || data.sets[0].id;
  const set = curSet(), found = system(set, "ours"), ours = found && num(found.accepted) ? found : null, curve = curveOf(ours);
  const facts = [plural(set.n, "question", "questions"), plural(set.n_docs, "document", "documents")];
  if (num(set.unanswerable)) facts.push(fmt(set.unanswerable) + " with no answer on the page");
  fill(box, 
    data.sets.length > 1 ? h("div", { class: "seg", role: "group", "aria-label": "Test set" }, data.sets.map((x) =>
      h("button", { type: "button", class: "chip", "aria-pressed": String(x.id === state.set), onclick: () => {
        state.set = x.id; buildTradeoff(); buildGroups(); buildConditions();
        document.querySelector("#tradeoff .chip[aria-pressed=true]").focus();
      } }, setName(x)))) : null,
    h("p", { class: "about" }, set.about ? set.about + " " : "", facts.join(", ") + ".",
      set.licence ? " Licence: " + set.licence + "." : "", set.source_url ? [" ", h("a", { href: set.source_url }, "Source")] : null),
    ours ? h("p", { class: "verdict", id: "verdict" }) : h("p", { class: "empty" }, "Parchi has not been measured on this set yet."),
    curve ? h("div", { class: "slide" },
      h("label", { for: "strict" }, "How strict should Parchi be?"),
      h("input", { type: "range", id: "strict", min: 0, max: curve.length - 1, step: 1, oninput: (e) => {
        const i = Number(e.target.value), at = frozen();
        setT(at !== null && i === indexAt(curve, at) ? null : curve[i][0]);
      } }),
      h("div", { class: "ends" }, h("span", null, "Strict: more for a person"), h("span", { style: "text-align:right" }, "Loose: more accepted")),
      h("div", { class: "slide-foot" }, h("span", { id: "thisbill" }),
        h("button", { type: "button", class: "ghost", id: "reset", onclick: () => setT(null) }, "Back to our setting"))) : ours ? h("p", { class: "empty" }, "The trade-off curve was not measured for this set.") : null,
    h("div", { class: "board" }, h("div", { class: "chart", id: "chart" }), h("div", { id: "point" })),
    h("div", { id: "fine" }));
  drawPoint();
  drawFine();
}

/* What each system does at the chosen point. */
function pointOf(sys, target) {
  const c = curveOf(sys);
  if (!c || !target) return { accepted: sys.accepted, wrong: sys.wrong };
  const best = c.reduce((b, p) => Math.abs(p[1] - target) < Math.abs(b[1] - target) ? p : b, c[0]);
  return { accepted: best[1], wrong: best[2] };
}
function oursPoint() {
  const ours = system(curSet(), "ours"), c = curveOf(ours);
  if (!ours) return null;
  if (state.t === null || !c) return { accepted: ours.accepted, wrong: ours.wrong };
  const i = indexAt(c, state.t);
  return c[i][0] > state.t + 1e-12 ? { accepted: 0, wrong: 0 } : { accepted: c[i][1], wrong: c[i][2] };
}

function drawPoint() {
  if (!data.sets || !data.sets.length) return;
  const set = curSet(), me = oursPoint(), b0 = system(set, "b0"), c = curveOf(system(set, "ours"));
  if (me && $("verdict")) {
    const kids = [state.t === null ? "At our setting, Parchi accepts " : "At your setting, Parchi accepts ",
      h("b", null, fmt(me.accepted) + " of " + fmt(set.n) + " answers (" + pct(me.accepted, set.n) + ")"), ". "];
    if (me.accepted) kids.push(h("b", null, fmt(me.wrong) + (me.wrong === 1 ? " of those is wrong (" : " of those are wrong (") + pct(me.wrong, me.accepted) + ")"), ". ");
    const b1 = system(set, "b1");
    if (b0 && num(b0.wrong)) kids.push("With no checks, " + fmt(b0.wrong) + " of " + fmt(b0.accepted) + " are wrong (" + pct(b0.wrong, b0.accepted) + ").");
    else if (b1 && b1.accepted && num(b1.wrong)) kids.push("If every answer Patram gives were accepted, " + fmt(b1.wrong) + " of " + fmt(b1.accepted) + " would be wrong (" + pct(b1.wrong, b1.accepted) + ").");
    fill($("verdict"), ...kids);
  }
  if (c && $("strict")) {
    const i = indexAt(c, state.t === null ? (frozen() === null ? c[0][0] : frozen()) : state.t);
    $("strict").value = i;
    $("strict").setAttribute("aria-valuetext", fmt(me.accepted) + " of " + fmt(set.n) + " accepted, " + fmt(me.wrong) + " wrong");
    $("reset").disabled = state.t === null;
    $("reset").style.visibility = state.t === null ? "hidden" : "visible";
  }
  drawTable(set, me);
  drawChart();
  drawThisBill();
}
function drawThisBill() {
  if (!$("thisbill") || !data.docs || !data.docs.length || !current()) return;
  fill($("thisbill"), docName(current()) + " at this setting: " + tallyText(tally(current(), statusOf)) + ". ", h("a", { href: "#bill" }, "Look at it"));
}
function drawTable(set, me) {
  const rows = ORDER.map((id) => system(set, id)).filter(Boolean);
  if (!rows.length) { fill($("point"), ); return; }
  const moving = rows.some((r) => r.id !== "ours" && curveOf(r));
  fill($("point"), h("table", null,
    h("caption", null, "At this point, on the same questions"),
    h("thead", null, h("tr", null, h("th", { scope: "col" }, "Way of using the model"), h("th", { scope: "col" }, "Accepted"), h("th", { scope: "col" }, "Wrong among them"))),
    h("tbody", null, rows.map((r) => {
      const p = r.id === "ours" ? me : pointOf(r, me && me.accepted);
      const better = r.id !== "ours" && me && me.accepted && p.accepted >= me.accepted && p.wrong / p.accepted < me.wrong / me.accepted;
      return h("tr", { class: r.id === "ours" ? "us" : null },
        h("th", { scope: "row" }, SYSTEM[r.id][0], h("small", null, SYSTEM[r.id][1]), better ? h("small", null, h("strong", null, "Does better than Parchi here.")) : null),
        h("td", null, fmt(p.accepted), h("small", null, pct(p.accepted, set.n))),
        h("td", null, fmt(p.wrong), h("small", null, pct(p.wrong, p.accepted) || "none accepted")));
    }))),
    moving ? h("p", { class: "fine" }, "Rows with a line in the chart are shown at the point closest to Parchi\u2019s number of accepted answers.") : null);
}
function drawFine() {
  const set = curSet(), ours = system(set, "ours"), p = data.policy || {}, cal = p.calib, out = [];
  const whole = set.perfect_docs_blanks_count;
  if (whole && num(whole.ours) && whole.of) {
    const others = ["b3", "b4", "label"].filter((id) => num(whole[id])).map((id) => fmt(whole[id]) + " with \u201c" + SYSTEM[id][0].toLowerCase() + "\u201d");
    out.push("Papers that came out fully right: " + fmt(whole.ours) + " of " + fmt(whole.of) + " with Parchi" + (others.length ? "; " + listed(others) + ", at the same number of accepted answers" : "")
      + ". A page counts as fully right when every value was accepted and right. A blank is allowed where the value is missing from the page.");
  }
  const ci = ours && ours.ci95 && ours.ci95.silent_error;
  if (ci) out.push("Likely range for the share of wrong answers among the accepted, at our setting: " + share(ci[0]) + " to " + share(ci[1]) + " (95% range, counted by document).");
  if (cal && num(cal.accepted) && num(cal.wrong)) {
    const aim = num(p.target_error) ? share(p.target_error) : null;
    let t = "How our limit was set: on separate practice papers, never on these, and it is the same for every kind of paper. There, " + fmt(cal.wrong) + " of " + fmt(cal.accepted) + " accepted answers were wrong.";
    if (num(cal.upper95)) t += cal.bound_met === false ? " The true share on papers like those could be as high as " + share(cal.upper95) + " (95% certainty)" + (aim ? ", so our aim of at most " + aim + " was not shown." : ".")
      : " With 95% certainty, the true share on papers like those is likely no higher than " + share(cal.upper95) + (aim ? ". We aimed for at most " + aim + "." : ".") + " Other papers can do worse.";
    out.push(t);
  }
  fill($("fine"), ...out.map((t) => h("p", { class: "fine" }, t)));
}

const NICE = [.02, .05, .1, .15, .2, .3, .4, .5, .6, .8, 1];
function drawChart() {
  const box = $("chart");
  if (!box) return;
  const set = curSet(), list = ORDER.map((id) => system(set, id)).filter(Boolean), me = oursPoint();
  if (!list.length) { fill(box, ); return; }
  const W = Math.max(280, Math.round(box.clientWidth)), H = W < 480 ? 300 : 380;
  const L = 44, R = 14, T = 26, B = 46;
  const seen = [];
  for (const r of list) {
    for (const p of curveOf(r) || []) if (p[1] >= .1 * set.n) seen.push(p[2] / p[1]);
    if (r.accepted) seen.push(r.wrong / r.accepted);
  }
  const top = NICE.find((v) => v >= Math.max(...seen) * 1.08) || 1;
  const x = (v) => L + v * (W - L - R), y = (v) => H - B - Math.min(v / top, 1.2) * (H - T - B);
  const ticks = [0, .25, .5, .75, 1];
  const mark = (id, cx, cy) => id === "b1"
    ? s("path", { d: `M${cx} ${cy - 7}l7 7l-7 7l-7 -7z`, style: "fill:" + SYSTEM[id][2] + ";stroke:var(--bg);stroke-width:2" })
    : s("rect", { x: cx - 5.5, y: cy - 5.5, width: 11, height: 11, style: "fill:" + SYSTEM[id][2] + ";stroke:var(--bg);stroke-width:2" });
  const lines = [], dots = [];
  for (const r of [...list].reverse()) {
    const c = curveOf(r), col = SYSTEM[r.id][2];
    if (c) {
      const pts = c.filter((p) => p[1] >= Math.max(5, .02 * set.n));
      lines.push(s("path", { d: pts.map((p, i) => (i ? "L" : "M") + x(p[1] / set.n).toFixed(1) + " " + y(p[2] / p[1]).toFixed(1)).join(""),
        style: `fill:none;stroke:${col};stroke-width:${r.id === "ours" ? 3 : 2};stroke-dasharray:${SYSTEM[r.id][3] || "none"};stroke-linejoin:round` }));
      const p = r.id === "ours" ? me : pointOf(r, me && me.accepted);
      if (p.accepted) dots.push(s("circle", { cx: x(p.accepted / set.n), cy: y(p.wrong / p.accepted), r: r.id === "ours" ? 7 : 5, style: `fill:${col};stroke:var(--bg);stroke-width:2` }));
    } else if (r.accepted) dots.push(mark(r.id, x(r.accepted / set.n), y(r.wrong / r.accepted)));
  }
  const ours = system(set, "ours"), fx = ours && num(ours.accepted) ? x(ours.accepted / set.n) : null;
  const nowX = me ? x(me.accepted / set.n) : null;
  const b0 = system(set, "b0");
  const svg = s("svg", { viewBox: `0 0 ${W} ${H}`, role: "img", "aria-label": "Chart: share of answers accepted against share of wrong answers among them. The table beside it gives the numbers at the chosen point." },
    s("defs", null, s("clipPath", { id: "plot" }, s("rect", { x: L, y: T - 8, width: W - L - R + 8, height: H - T - B + 9 }))),
    [0, .25, .5, .75, 1].map((f) => [
      s("line", { x1: L, x2: W - R, y1: y(f * top), y2: y(f * top), style: "stroke:var(--line);stroke-width:1" }),
      f * 4 % 2 === 0 ? s("text", { x: L - 7, y: y(f * top) + 4, "text-anchor": "end" }, (f * top * 100).toFixed(f * top * 100 % 1 ? 1 : 0) + "%") : null]),
    ticks.map((v) => s("text", { x: x(v), y: H - B + 19, "text-anchor": v === 1 ? "end" : "middle" }, v * 100 + "%")),
    s("text", { x: L + (W - L - R) / 2, y: H - 6, "text-anchor": "middle" }, "Share of all answers accepted"),
    fx !== null ? [s("line", { x1: fx, x2: fx, y1: T - 6, y2: H - B, style: "stroke:var(--muted);stroke-width:1" }),
      s("text", { x: fx, y: T - 12, "text-anchor": fx > W - 80 ? "end" : fx < 90 ? "start" : "middle" }, "Our setting")] : null,
    state.t !== null && nowX !== null ? s("line", { x1: nowX, x2: nowX, y1: T - 6, y2: H - B, style: "stroke:var(--accent);stroke-width:1.5" }) : null,
    s("g", { "clip-path": "url(#plot)" }, lines), dots,
    b0 && b0.accepted ? s("text", { class: "name", x: x(b0.accepted / set.n) - 12, y: y(b0.wrong / b0.accepted) + 4, "text-anchor": "end" }, "No checks") : null);
  const drag = (e) => {
    const c = curveOf(ours);
    if (!c || (e.type === "pointermove" && !(e.buttons & 1))) return;
    const r = svg.getBoundingClientRect(), v = ((e.clientX - r.left) * W / r.width - L) / (W - L - R) * set.n;
    let i = 0;
    c.forEach((p, k) => { if (Math.abs(p[1] - v) < Math.abs(c[i][1] - v)) i = k; });
    setT(frozen() !== null && i === indexAt(c, frozen()) ? null : c[i][0]);
  };
  if (curveOf(ours)) { box.onpointerdown = drag; box.onpointermove = drag; box.style.cursor = "ew-resize"; }
  const key = (id) => s("svg", { viewBox: "0 0 26 12", "aria-hidden": "true" }, curveOf(system(set, id))
    ? s("line", { x1: 1, x2: 25, y1: 6, y2: 6, style: `stroke:${SYSTEM[id][2]};stroke-width:${id === "ours" ? 3.5 : 2.5};stroke-dasharray:${SYSTEM[id][3] || "none"}` })
    : id === "b1" ? s("path", { d: "M13 0l6 6l-6 6l-6 -6z", style: "fill:" + SYSTEM[id][2] }) : s("rect", { x: 8, y: 1, width: 10, height: 10, style: "fill:" + SYSTEM[id][2] }));
  fill(box, h("h3", null, "Share wrong among accepted answers"), h("p", { class: "muted" }, "Lower and further right is better."),
    svg, h("ul", { class: "legend" }, list.map((r) => h("li", null, key(r.id), SYSTEM[r.id][0]))));
}

/* ---------- where it goes wrong ---------- */
/* The chosen test set if it has this part, else the first one that has it. */
const withPart = (key) => { const has = (x) => x && x[key] && x[key].length > (key === "by_condition" ? 1 : 0); return has(curSet()) ? curSet() : (data.sets || []).find(has); };
function buildConditions() {
  const box = $("conditions"), set = withPart("by_condition");
  if (!set || !set.by_condition || !set.by_condition.length) {
    fill(box, h("p", { class: "empty" }, "Results by kind of page have not been published here yet."));
    return;
  }
  const plain = set.by_condition.some((c) => c.b0);
  const cell = (x, of) => x && num(x.wrong) ? [fmt(x.wrong), h("small", null, "of " + fmt(of))] : "not measured";
  fill(box, h("table", null,
    h("caption", null, "What Parchi accepted, by kind of page: " + setName(set)),
    h("thead", null, h("tr", null, h("th", { scope: "col" }, "Kind of page"), h("th", { scope: "col" }, "Accepted"),
      h("th", { scope: "col" }, "Wrong among accepted"), plain ? h("th", { scope: "col" }, "Wrong with no checks") : null)),
    h("tbody", null, set.by_condition.map((c) => h("tr", null,
      h("th", { scope: "row" }, data.docs && data.docs.some((d) => groupOf(d) === c.id)
        ? h("button", { type: "button", class: "linkbtn", onclick: () => { setFilter(c.id); $("bill").scrollIntoView(); $("bill").focus({ preventScroll: true }); } }, groupName(c.id)) : groupName(c.id),
        h("small", null, plural(c.n_docs, "document", "documents"))),
      h("td", null, c.ours && num(c.ours.accepted) ? [fmt(c.ours.accepted), h("small", null, "of " + fmt(c.n))] : "not measured"),
      h("td", null, cell(c.ours, c.ours && c.ours.accepted)),
      plain ? h("td", null, cell(c.b0, c.b0 && c.b0.accepted)) : null)))),
    h("p", { class: "fine" }, "Counts at our setting. Each group is small, so a difference between two groups is only a hint."));
}
/* What a bad page costs: Patram's answers before any check, on values that are printed on the page.
   Counted from the documents listed in the file, and only when every document of the set is listed. */
function byPage(set) {
  if (set.page_conditions) {
    const all = Object.entries(set.page_conditions), way = all.some(([, c]) => c.B0 && c.B0.right) ? "B0" : "B1";   // no right answer at all: not measured
    return all.map(([id, c]) => ({ id, ...c[way] })).filter((x) => x.printed);
  }
  const docs = (data.docs || []).filter((d) => tested(d) && d.set === set.id);
  if (docs.length !== set.n_docs || docs.reduce((n, d) => n + d.answers.length, 0) !== set.n) return [];
  const answers = docs.flatMap((d) => d.answers), plain = answers.every((a) => a.plain) && answers.some((a) => a.plain.correct && a.plain.value), out = new Map();
  for (const d of docs) {
    if (!d.condition) continue;
    const c = out.get(d.condition) || { id: d.condition, docs: 0, printed: 0, right: 0 };
    c.docs++;
    for (const a of d.answers) if (a.gold) {
      const x = plain ? a.plain : a;
      c.printed++;
      if (x.value !== null && x.value !== undefined && x.correct === true) c.right++;
    }
    out.set(d.condition, c);
  }
  return [...out.values()].filter((x) => x.printed);
}
function buildCost() {
  const box = $("cost"), set = (data.sets || []).find((x) => rowOf(x) === 0);
  const known = Object.keys(CONDITION), at = (x) => (known.indexOf(x.id) + 1) || 99;
  const rows = set ? byPage(set).sort((a, b) => at(a) - at(b)) : [], clean = rows.find((x) => x.id === "clean");
  const orders = set && set.hidden_orders || data.hidden_orders, mine = orders && orders.questions && orders.ours;
  if (rows.length < 2 && !mine) { fill(box, ); return; }
  const lost = (x) => {
    if (!clean) return "not measured";
    if (x === clean) return "";
    const d = Math.round((x.right / x.printed - clean.right / clean.printed) * 1000) / 10;
    return d === 0 ? "the same" : Math.abs(d).toFixed(1) + (d < 0 ? " points lower" : " points higher");
  };
  fill(box, h("table", null,
      h("caption", null, "What does a bad page cost? Patram\u2019s answers before any check: " + setName(set)),
      rows.length > 1 ? [h("thead", null, h("tr", null, h("th", { scope: "col" }, "Kind of page"), h("th", { scope: "col" }, "Right answers"), h("th", { scope: "col" }, "Against clean pages"))),
        h("tbody", null, rows.map((x) => h("tr", null, h("th", { scope: "row" }, groupName(x.id), h("small", null, plural(x.docs, "document", "documents"))),
          h("td", null, pct(x.right, x.printed), h("small", null, fmt(x.right) + " of " + fmt(x.printed))), h("td", null, lost(x)))))] : null,
      mine ? h("tfoot", null, h("tr", null, h("td", { colspan: 3 }, h("strong", null, "Do hidden orders change the answer? "),
        plural(orders.docs, "page tells", "pages tell") + " the model to report another value, for " + plural(orders.questions, "question", "questions") + " in all. Patram gave the planted value "
        + (mine.followed ? plural(mine.followed, "time", "times") + ". Parchi accepted " + fmt(mine.followed_and_accepted) + " of those." : "0 times.")))) : null),
    rows.length > 1 ? h("p", { class: "fine" }, "Only values that are printed on the page are counted. Each group is small, so a difference of a few points is only a hint.") : null);
}
function buildGroups() {
  const set = withPart("field_groups"), groups = set && set.field_groups.filter((g) => g.ours && num(g.ours.wrong));
  if (!groups || !groups.length) { fill($("groups"), ); return; }
  fill($("groups"), versus("Wrong answers by kind of value: " + setName(set), groups.map((g) => [g.name, plural(g.n, "question", "questions"), g])),
    h("p", { class: "fine" }, groups.map((g) => g.about).filter(Boolean).join(" ") + " Each other way accepts the same number of answers as Parchi, or the closest it can get."));
}
function buildMistakes(all) {
  const box = $("mistakes"), list = [];
  for (const d of (data.docs || []).filter(tested)) for (const a of d.answers) if (missed(a)) list.push([d, a]);
  if (!(data.docs || []).some(tested)) { fill(box, ); return; }
  const show = all ? list : list.slice(0, 8);
  fill(box, h("h3", null, "Accepted, but wrong"),
    h("p", { class: "muted" }, list.length ? "At our setting, " + plural(list.length, "wrong answer", "wrong answers") + " got through on the documents shown on this page. Open one to see why."
      : "At our setting, no wrong answer got through on the documents shown on this page. That does not mean it cannot happen."),
    h("ul", { class: "mis" }, show.map(([d, a]) => h("li", null,
      h("span", null, h("strong", null, cap(a.label || a.question)), " ", h("span", { class: "muted" }, groupName(groupOf(d)))),
      h("span", { class: "pair" }, String(a.value), a.gold ? [h("span", { class: "muted" }, " should be "), String(first(a.gold))] : h("span", { class: "muted" }, " but the page does not show it")),
      h("a", { href: link(d.id, a.field) }, docName(d))))),
    list.length > show.length ? h("button", { type: "button", class: "ghost", style: "margin-top:.8rem", onclick: () => buildMistakes(true) }, "Show all " + list.length) : null);
}

/* ---------- the rest ---------- */
/* Read the file once: our papers first, and "no checks" with nothing accepted means it was not measured. */
function tidy() {
  const empty = (x) => x && !x.accepted;
  for (const d of data.docs || []) for (const a of d.answers) if (a.label) a.label = a.label.replace(/^(lr|po)\b/, (t) => t.toUpperCase());
  data.sets = (data.sets || []).slice().sort((a, b) => ((rowOf(a) + 1) || 99) - ((rowOf(b) + 1) || 99));
  for (const x of data.sets) {
    x.systems = (x.systems || []).filter((y) => !(y.id === "b0" && empty(y)));
    const at = (c) => (Object.keys(CONDITION).indexOf(c.id) + 1) || 99;
    if (x.by_condition) x.by_condition = x.by_condition.slice().sort((a, b) => at(a) - at(b));
    for (const g of [...x.by_condition || [], ...x.field_groups || []]) if (empty(g.b0)) g.b0 = null;
  }
}
function drawHeadline() {
  const done = TESTS.map(([id, name]) => [name, testOf(id)]).filter(([, x]) => x);
  if (!done.length) return;
  fill($("headline"), data.sample ? "Sample numbers: " : "", done.reverse().map(([name, x], i) => {
    const me = x.systems.ours, b0 = x.systems.b0;
    return h("span", { class: "test" }, i ? " " : "", (x.name || name) + ", " + plural(x.n_docs, "document", "documents") + ": Parchi accepted ", h("b", null, fmt(me.accepted) + " values"), " and ", h("b", null, fmt(me.wrong) + (me.wrong === 1 ? " is wrong" : " are wrong")), pct(me.wrong, me.accepted) ? " (" + pct(me.wrong, me.accepted) + ")." : ".",
      x.public && x.public.ours && x.public.ours.accepted ? [" On the public pages alone: ", h("b", null, fmt(x.public.ours.wrong) + " of " + fmt(x.public.ours.accepted)), " (" + pct(x.public.ours.wrong, x.public.ours.accepted) + ")."] : null,
      b0 && b0.accepted ? [" With no checks, ", h("b", null, fmt(b0.wrong) + " of " + fmt(b0.accepted)), " are wrong", i ? "." : ", and nothing on screen says which."] : null,
      x.systems.b1 && x.systems.b1.accepted ? [" When Patram may say \u201cnot there\u201d, with no limit: ", h("b", null, fmt(x.systems.b1.wrong) + " of " + fmt(x.systems.b1.accepted)), "."] : null);
  }));
  $("headline").hidden = false;
}
function readHash() {
  const m = /^#doc=/.test(location.hash) ? new URLSearchParams(location.hash.slice(1)) : null;
  return m && { doc: m.get("doc"), field: m.get("field") };
}
function follow() {
  const want = readHash();
  if (!want || !data.docs || !data.docs.length) return false;
  const d = data.docs.find((x) => x.id === want.doc);
  if (!d) {
    openDoc(openingDoc().id, null, true);
    $("doc").prepend(h("p", { class: "empty", style: "margin-bottom:1rem" }, "There is no document called \u201c" + want.doc + "\u201d here, so this is another one."));
    $("bill").scrollIntoView();
    return true;
  }
  const field = d.answers.some((a) => a.field === want.field) ? want.field : null;
  openDoc(d.id, field, true);
  const row = field && document.querySelector(".ans.on");
  (row || $("bill")).scrollIntoView({ block: row ? "center" : "start" });
  if (row) row.querySelector(".ans-label").focus({ preventScroll: true });
  return true;
}
function theme() {
  const dark = () => (document.documentElement.dataset.theme || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")) === "dark";
  const name = () => { $("theme").textContent = dark() ? "Light" : "Dark"; $("theme").setAttribute("aria-label", dark() ? "Light colours" : "Dark colours"); };
  $("theme").addEventListener("click", () => {
    const t = dark() ? "light" : "dark";
    document.documentElement.dataset.theme = t;
    try { localStorage.setItem("parchi-theme", t); } catch (e) { /* private window */ }
    name();
  });
  name();
}
async function links() {
  let map = {};
  try { const r = await fetch("data/links.json"); if (r.ok) map = await r.json(); } catch (e) { /* shown as not linked */ }
  for (const el of document.querySelectorAll("[data-link]")) {
    const url = map[el.dataset.link];
    el.hidden = !url;
    if (url) fill(el, h("a", { href: url }, el.dataset.text));
  }
}
function failed(why) {
  buildRow();
  buildTests();
  fill($("explorer"), h("p", { class: "empty" }, why));
  fill($("tradeoff"), h("p", { class: "empty" }, "No numbers are shown because no results file was found. Nothing here is estimated."));
  fill($("conditions"), h("p", { class: "empty" }, "The mistakes will be listed here once the results are in."));
}

async function start() {
  for (const el of document.querySelectorAll(".key .stamp")) { const k = el.classList[1]; el.append(icon(k), k); }
  theme();
  links();
  try {
    const r = await fetch("data/explorer.json", { cache: "no-cache" });
    if (!r.ok) return failed("The test results have not been published here yet.");
    data = await r.json();
  } catch (e) { return failed("The test results could not be loaded. Please reload the page."); }
  tidy();
  if (data.sample) for (const el of [$("sample"), ...document.querySelectorAll(".sample-tag")]) el.hidden = false;
  const pub = (data.sets || []).filter((x) => x.source_url && (data.docs || []).some((d) => d.set === x.id)).map(setName);
  if (pub.length) $("public").textContent = " Pages from " + listed(pub) + " are public test documents.";
  drawHeadline();
  if (data.docs && data.docs.length) drawShow();
  buildExplorer();
  if (data.docs && data.docs.length) drawExamples();
  if (!follow() && data.docs && data.docs.length) openDoc(openingDoc().id, null, true);
  buildTests();
  buildEqual();
  buildTold();
  buildRow();
  buildTradeoff();
  buildCost();
  buildGroups();
  buildConditions();
  buildMistakes(false);
  if (data.model) $("stampline").textContent = "Outputs recorded from " + data.model.name + (data.model.id ? " (" + data.model.id + (data.model.revision ? ", version " + data.model.revision.slice(0, 8) : "") + ")" : "") + (data.generated ? ", limit set on " + data.generated.replace("T", " ").replace("Z", " UTC") : "") + ".";
  addEventListener("hashchange", follow);
  if (window.ResizeObserver && $("chart")) {
    let w = 0;
    new ResizeObserver(() => { const n = $("chart") && $("chart").clientWidth; if (n && n !== w) { w = n; drawChart(); } }).observe($("tradeoff"));
  }
  const at = /^#[a-z]+$/.test(location.hash) && $(location.hash.slice(1));
  if (at) at.scrollIntoView();
}
start();
