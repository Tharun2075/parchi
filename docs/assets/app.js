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
};
const KIND = { invoice: "Invoice", po: "Purchase order", challan: "Delivery challan", power: "Electricity bill", lr: "Lorry receipt", receipt: "Receipt" };
/* One line per test set in the results row. A set that is not in the file yet keeps an empty slot. */
const ROWS = [["Our papers", /^stress/i], ["SROIE", /^sroie/i], ["CORD", /^cord/i], ["RealDoc-Bench", /^realdoc/i]];
const SYSTEM = {
  ours: ["Parchi", "Patram\u2019s own confidence, plus the checks listed above.", "var(--accent)", ""],
  b2: ["Patram\u2019s own confidence", "Accept when Patram was sure of the characters it wrote.", "var(--chart-2)", "8 4"],
  b4: ["Confidence and repeated asks", "Patram\u2019s own confidence, plus how often it repeats its answer when asked again.", "var(--chart-4)", "2 4"],
  b3: ["Majority of repeated answers", "Take the answer that comes back most often.", "var(--chart-5)", "10 3 2 3"],
  b1: ["Allowed to say \u201cI don\u2019t know\u201d", "Accept every answer the model does give.", "var(--chart-5)", null],
  b0: ["No checks", "Accept every answer.", "var(--chart-5)", null],
};
const ORDER = ["ours", "b2", "b4", "b3", "b1", "b0"];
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
const tested = (d) => !d.practice;      // practice pages are shown as examples and never counted
function tally(doc, how) {
  const c = { accept: 0, review: 0, abstain: 0 };
  for (const a of doc.answers) c[how(a)]++;
  return c;
}
const tallyText = (c) => ["accept", "review", "abstain"].filter((k) => c[k]).map((k) => c[k] + " " + WORDS[k]).join(", ");
const system = (set, id) => (set.systems || []).find((x) => x.id === id);

const stamp = (status) => h("span", { class: "stamp " + status }, icon(status), status);
/* The label question: "what label is printed for this value?" Only asked on business papers. */
const flagged = (a) => !!(a.label_check && a.label_check.flag);
function backwards(a) {
  const c = a.label_check;
  if (!c || a.value === null || a.value === undefined) return null;
  const none = !c.reply || /^not printed/i.test(c.reply);
  return h("div", { class: "back" },
    h("p", null, h("span", null, "Asked backwards"), "What label is printed for ", h("q", null, String(a.value)), "?"),
    h("p", null, h("span", null, "Patram"), none ? "Not printed." : h("q", null, String(c.reply))),
    h("p", { class: "so" }, c.flag ? "That is another field, so the value goes to a person." : none ? "That alone does not hold a value back." : "That does not name another field, so this check holds nothing back."));
}

/* ---------- explorer ---------- */
const groupOf = (d) => d.practice ? "practice" : d.set === "stress" || !d.set ? d.condition || "other" : "set:" + d.set;
function groupName(key) {
  if (key === "practice") return "Practice pages";
  if (key.startsWith("set:")) { const x = (data.sets || []).find((v) => v.id === key.slice(4)); return x ? x.name : key.slice(4); }
  return CONDITION[key] ? CONDITION[key][0] : cap(key.replace(/_/g, " "));
}
const docName = (d) => (d.practice ? "Practice page, " + (KIND[d.kind] || d.kind || "document").toLowerCase() : KIND[d.kind] || cap(d.kind || "Document")) + " " + d.id.replace(/^stress-(test|calib)-/, "");

function shownDocs() {
  if (state.filter === "all") return data.docs;
  if (state.filter === "wrong") return data.docs.filter((d) => tested(d) && d.answers.some(missed));
  return data.docs.filter((d) => groupOf(d) === state.filter);
}
function openingDoc() {
  // A test document where the label question caught something, all three stamps appear and one bad value is held back; else the first one.
  const score = (d) => {
    const c = tally(d, (a) => a.status);
    return (shown && shown.d === d ? -9 : 0) + (tested(d) ? 9 : 0) + (d.answers.some(flagged) ? 8 : 0) + (d.image ? 4 : 0) + (c.accept ? 1 : 0) + (c.review ? 1 : 0) + (c.abstain ? 1 : 0)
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
/* The answer to open first: one the label question held back, else one held back for another reason. */
function startField(d) {
  const best = d.answers.find((a) => flagged(a) && a.correct === false) || d.answers.find(flagged) || d.answers.find((a) => a.status === "review") || d.answers[0];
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
  caught: ["review", "Wrong, and caught by asking backwards"],
  missed: ["wrong", "Wrong, and missed"],
  held_right: ["review", "Right, but held back"],
};
function named() {
  return (data.examples || []).map((e) => {
    const d = data.docs.find((x) => x.id === e.doc), a = d && d.answers.find((x) => x.field === e.field);
    return a && CASES[e.kind] ? { d, a, kind: e.kind } : null;
  }).filter(Boolean);
}
/* Top of the page: one wrong value that was held back, beside its paper. */
let shown = null;
function drawShow() {
  const all = data.docs.filter((d) => d.image).flatMap((d) => d.answers.map((a) => ({ d, a })));
  const bad = ({ a }) => a.status === "review" && a.correct === false && a.value;
  const like = ({ d, a }) => (bad({ a }) ? 16 : 0) + (flagged(a) ? 8 : 0) + (a.plain && a.plain.sure === true ? 4 : 0) + (a.status === "accept" && a.correct ? 1 : 0)
    + (String(first(a.gold) || "").length < 25 ? 2 : 0) + (d.image.h > d.image.w ? 1 : 0);
  shown = named().find((x) => x.kind === "caught" && x.d.image) || all.reduce((b, x) => !b || like(x) > like(b) ? x : b, null);
  if (!shown) return;
  const { d, a } = shown, held = bad(shown), box = a.evidence && a.evidence.box;
  fill($("show"), h("figcaption", null,
      h("p", { class: "show-q" }, a.question || a.label),
      h("p", { class: "show-a" }, h("span", null, "Patram: ", h("b", null, a.value ? String(a.value) : "no answer")), stamp(a.status)),
      backwards(a),
      held ? h("p", null, a.gold ? ["The page says ", h("q", null, String(first(a.gold))), "."] : "The page does not show the value we asked for.", " Parchi held this answer back for a person.") : truth(a, a.status)),
    h("div", { class: "show-page" }, h("div", { class: "sheet still" }, h("img", { src: d.image.src, width: d.image.w, height: d.image.h, alt: "Picture of " + docName(d) }), box ? band(box) : null)),
    h("p", { class: "show-more" }, d.practice ? h("span", { class: "tag" }, "Practice page") : null, h("a", { href: link(d.id, a.field) }, "All answers for this paper")));
  $("show").hidden = false;
  document.querySelector(".hero").classList.add("two");
}
/* Ready examples: the cases named in the file; without them, the first answer that fits each kind. */
function examples() {
  const given = named();
  if (given.length) return given.map((x) => [...CASES[x.kind], x]);
  const all = data.docs.filter(tested).flatMap((d) => d.answers.map((a) => ({ d, a })));
  const sure = ({ a }) => a.plain && a.plain.sure === true ? 2 : 0;
  const used = new Set(shown ? [shown.d.id] : []);
  const pick = (test, like) => {
    const best = all.filter(({ a }) => test(a)).reduce((b, x) => {
      const v = (like ? like(x) : 0) + (x.d.image ? 4 : 0) + (used.has(x.d.id) ? 0 : 2);
      return !b || v > b.v ? { ...x, v } : b;
    }, null);
    if (best) used.add(best.d.id);
    return best;
  };
  const held = pick((a) => a.status === "review" && a.correct === false, (x) => sure(x) + (flagged(x.a) ? 4 : 0));
  const wrong = pick(missed);
  const right = pick((a) => a.status === "review" && a.correct === true, (x) => flagged(x.a) ? 4 : 0);
  return [
    held && [...(flagged(held.a) ? CASES.caught : ["review", "Wrong, and held back"]), held],
    wrong && [...CASES.missed, wrong],
    right && [...CASES.held_right, right]].filter(Boolean);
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
    on ? backwards(a) : null,
    on && ev.line ? h("p", { class: "ev" }, "Line on the page: ", h("q", null, ev.line)) : null,
    truth(a, now),
    on && ev.box && d.image ? crop(d, ev.box) : null);
}
function crop(d, box) {
  const top = Math.max(0, box[1]), tall = Math.max(.03, Math.min(1, box[3]) - top);
  const c = h("div", { class: "crop", style: "aspect-ratio:" + d.image.w + "/" + (d.image.h * tall) },
    h("img", { src: d.image.src, width: d.image.w, height: d.image.h, alt: "This part of the page", style: "top:" + (-100 * top / tall) + "%" }));
  return c;
}
const band = (box) => h("span", { class: "band", style: "top:" + box[1] * 100 + "%;height:" + (box[3] - box[1]) * 100 + "%" });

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
          h("div", { class: "paper-note" }, h("span", { id: "where" }), whole())],
      d.source_url ? h("p", { class: "paper-note" }, h("a", { href: d.source_url }, "Where this document comes from")) : null)),
    h("div", { style: "min-width:0" },
      h("div", { class: "hard" },
        h("h3", null, d.practice && cond ? cond[0] : groupName(groupOf(d)), d.practice ? h("span", { class: "tag" }, "Practice page") : null),
        h("p", null, d.note || (cond ? cond[1] : "")),
        h("p", { class: "tally", id: "tally", role: "status" }),
        h("div", { id: "moved" })),
      h("ul", { class: "answers" }, d.answers.map((a) => answerRow(d, a))))));
  drawTally(c);
  drawBand();
}
function drawTally(c) {
  fill($("tally"), h("strong", null, cap(tallyText(c))));
  fill($("moved"), ...(state.t === null ? [] : [h("p", { class: "moved" }, "Stamped at your setting, not ours.",
    h("button", { type: "button", class: "linkbtn", onclick: () => setT(null) }, "Back to our setting"))]));
}
function drawBand() {
  const d = current();
  const a = d.answers.find((x) => x.field === state.field);
  const sheet = document.querySelector("#paper .sheet");
  if (!sheet) return;
  sheet.querySelectorAll(".band").forEach((x) => x.remove());
  const box = a && a.evidence && a.evidence.box;
  if (box) {
    sheet.append(band(box));
    const v = sheet.parentElement, y = (box[1] + box[3]) / 2 * sheet.offsetHeight;
    if (sheet.offsetHeight > v.clientHeight + 1) v.scrollTop = y - v.clientHeight / 2;
  }
  $("where").textContent = !a ? "Choose an answer to see where it was read."
    : box ? "Marked: roughly where \u201c" + (a.label || a.question) + "\u201d was read." : "";
}
function select(field) {
  state.field = state.field === field ? null : field;
  history.replaceState(null, "", link(state.doc, state.field));
  redrawAnswers();
  drawBand();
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
  const a = d.answers.find((x) => x.field === state.field);
  const box = a && a.evidence && a.evidence.box;
  const body = document.querySelector(".zoom-body");
  fill(body, h("div", { class: "zoom-in" }, h("img", { src: d.image.src, width: d.image.w, height: d.image.h, alt: "The whole page: " + docName(d) }), box ? band(box) : null));
  $("zoom").showModal();
  body.scrollTop = box ? Math.max(0, body.scrollHeight * box[1] - 80) : 0;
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

/* The same number of accepted answers for both: how many of them are wrong. One line per test set. */
function buildRow() {
  const signed = (v) => (v > 0 ? "+" : v < 0 ? "\u2212" : "") + fmt(Math.abs(v));
  const sets = data && data.sets || [];
  const rows = ROWS.map(([name, id]) => [name, sets.find((x) => id.test(x.id))]);
  for (const x of sets) if (!rows.some((r) => r[1] === x)) rows.push([x.name, x]);
  const cell = (e, id) => e && e[id] && num(e[id].wrong) && num(e[id].accepted)
    ? [h("b", null, fmt(e[id].wrong)), h("small", null, "of " + fmt(e[id].accepted) + " accepted")] : h("span", { class: "slot" }, "no result yet");
  fill($("row"), h("table", null,
    h("caption", null, "Same number of answers accepted. How many of them are wrong?"),
    h("thead", null, h("tr", null, h("th", { scope: "col" }, "Test set"), h("th", { scope: "col" }, SYSTEM.b2[0]), h("th", { scope: "col" }, "Parchi"))),
    h("tbody", null, rows.map(([name, x]) => {
      const e = x && x.equal_acceptance, r = e && e.b2_minus_ours_wrong_ci95;
      return h("tr", null, h("th", { scope: "row" }, name, x ? h("small", null, plural(x.n, "question", "questions") + ", " + plural(x.n_docs, "document", "documents")) : null,
          r && num(r[0]) && num(r[1]) ? h("small", null, "Difference: likely " + signed(r[0]) + " to " + signed(r[1])) : null),
        h("td", null, cell(e, "b2")), h("td", null, cell(e, "ours")));
    }))),
    rows.some(([, x]) => x && x.equal_acceptance) ? h("p", { class: "fine" }, "Difference: wrong answers with Patram\u2019s own confidence minus wrong answers with Parchi, as a 95% range counted by document. A range that includes 0 does not prove a difference.") : null);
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
      } }, x.name))) : null,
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
    const b2 = system(set, "b2"), q = b2 && me.accepted ? pointOf(b2, me.accepted) : null;
    if (q && num(q.wrong)) kids.push(q.accepted === me.accepted ? "Going only by how sure Patram was, the same number of accepted answers would hold " + fmt(q.wrong) + " wrong. "
      : "Going only by how sure Patram was, " + fmt(q.wrong) + " of the " + fmt(q.accepted) + " accepted would be wrong. ");
    if (b0 && num(b0.wrong)) kids.push("With no checks, " + fmt(b0.wrong) + " of " + fmt(b0.accepted) + " are wrong (" + pct(b0.wrong, b0.accepted) + ").");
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
  const ci = ours && ours.ci95 && ours.ci95.silent_error;
  if (ci) out.push("Likely range for the share of wrong answers among the accepted, at our setting: " + share(ci[0]) + " to " + share(ci[1]) + " (95% interval, counted by document).");
  if (cal && num(p.target_error)) {
    const aim = share(p.target_error).replace(".0%", "%"), up = num(cal.upper95) ? share(cal.upper95) : null;
    let t = "How our setting was chosen: on separate practice documents, never on these. The aim was at most " + aim + " wrong among accepted answers. There, " + fmt(cal.wrong) + " of " + fmt(cal.accepted) + " accepted answers were wrong.";
    if (up) t += cal.bound_met ? " That is enough to be 95% sure the share is below " + up + "." : " That is too few answers to prove the aim: we can only be 95% sure the share is below " + up + ".";
    out.push(t);
  }
  const whole = set.perfect_docs;
  if (whole && num(whole.ours)) out.unshift("Papers where every value we asked for was accepted and right: " + fmt(whole.ours) + " of " + fmt(set.n_docs) + (num(whole.b2) ? "; going only by how sure Patram was: " + fmt(whole.b2) : "") + ".");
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
  const target = data.policy && data.policy.target_error;
  if (num(target)) seen.push(target * 1.3);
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
    num(target) ? [s("line", { x1: L, x2: W - R, y1: y(target), y2: y(target), style: "stroke:var(--muted);stroke-width:1.5;stroke-dasharray:6 4" }),
      s("text", { x: L + 6, y: y(target) - 6 }, "Our aim: " + share(target).replace(".0%", "%"))] : null,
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
const withPart = (key) => { const has = (x) => x && x[key] && x[key].length; return has(curSet()) ? curSet() : (data.sets || []).find(has); };
function buildConditions() {
  const box = $("conditions"), set = withPart("by_condition");
  if (!set || !set.by_condition || !set.by_condition.length) {
    fill(box, h("p", { class: "empty" }, "Results by kind of page have not been published here yet."));
    return;
  }
  const cell = (x, of) => x && num(x.wrong) ? [fmt(x.wrong), h("small", null, "of " + fmt(of))] : "not measured";
  fill(box, h("table", null,
    h("caption", null, "By kind of page: " + set.name),
    h("thead", null, h("tr", null, h("th", { scope: "col" }, "Kind of page"), h("th", { scope: "col" }, "Accepted"),
      h("th", { scope: "col" }, "Wrong among accepted"), h("th", { scope: "col" }, "Wrong with no checks"))),
    h("tbody", null, set.by_condition.map((c) => h("tr", null,
      h("th", { scope: "row" }, data.docs && data.docs.some((d) => groupOf(d) === c.id)
        ? h("button", { type: "button", class: "linkbtn", onclick: () => { setFilter(c.id); $("bill").scrollIntoView(); $("bill").focus({ preventScroll: true }); } }, groupName(c.id)) : groupName(c.id),
        h("small", null, plural(c.n_docs, "document", "documents"))),
      h("td", null, c.ours && num(c.ours.accepted) ? [fmt(c.ours.accepted), h("small", null, "of " + fmt(c.n))] : "not measured"),
      h("td", null, cell(c.ours, c.ours && c.ours.accepted)),
      h("td", null, cell(c.b0, c.b0 && c.b0.accepted)))))),
    h("p", { class: "fine" }, "Counts at our setting. Each group is small, so read differences between groups as hints, not proof."));
}
function buildGroups() {
  const set = withPart("field_groups"), groups = set && set.field_groups;
  if (!groups || !groups.length) { fill($("groups"), ); return; }
  const cell = (x) => x && num(x.wrong) ? [fmt(x.wrong), h("small", null, "of " + fmt(x.accepted))] : "not measured";
  fill($("groups"), h("table", null,
    h("caption", null, "By kind of value: " + set.name),
    h("thead", null, h("tr", null, h("th", { scope: "col" }, "Kind of value"), h("th", { scope: "col" }, "Wrong among accepted"),
      h("th", { scope: "col" }, SYSTEM.b2[0]), h("th", { scope: "col" }, "No checks"))),
    h("tbody", null, groups.map((g) => h("tr", null, h("th", { scope: "row" }, g.name, h("small", null, [g.about, plural(g.n, "question", "questions") + "."].filter(Boolean).join(" "))),
      h("td", null, cell(g.ours)), h("td", null, cell(g.b2)), h("td", null, cell(g.b0)))))),
    h("p", { class: "fine" }, "The middle column accepts the same number of answers as Parchi, or the closest it can get."));
}
function buildMistakes(all) {
  const box = $("mistakes"), list = [];
  for (const d of (data.docs || []).filter(tested)) for (const a of d.answers) if (missed(a)) list.push([d, a]);
  if (!data.docs || !data.docs.length) { fill(box, ); return; }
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
function drawHeadline() {
  const set = (data.sets || []).find((x) => ROWS[0][1].test(x.id)) || (data.sets || [])[0], e = set && set.equal_acceptance;
  if (!e || !e.ours || !e.b2 || !e.ours.accepted || !num(e.ours.wrong) || !num(e.b2.wrong)) return;
  const same = e.ours.accepted === e.b2.accepted;
  fill($("headline"), "Test on " + plural(set.n_docs, "document", "documents") + " we made: of ", h("b", null, fmt(e.ours.accepted)), " answers accepted, ",
    h("b", null, fmt(e.ours.wrong) + (e.ours.wrong === 1 ? " is wrong" : " are wrong")), " with Parchi and ", h("b", null, fmt(e.b2.wrong)), same ? "" : " of " + fmt(e.b2.accepted), " with Patram\u2019s own confidence alone.");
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
    fill(el, url ? h("a", { href: url }, el.dataset.text) : h("span", { class: "muted" }, el.dataset.text + ": not linked yet"));
  }
}
function failed(why) {
  buildRow();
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
  if (data.sample) $("sample").hidden = false;
  if (data.policy && data.policy.format_check === false) document.documentElement.dataset.format = "off";
  const pub = (data.sets || []).filter((x) => x.source_url && (data.docs || []).some((d) => d.set === x.id)).map((x) => x.name);
  if (pub.length) $("public").textContent = " Pages from " + pub.join(" and ") + " are public test documents.";
  drawHeadline();
  if (data.docs && data.docs.length) drawShow();
  buildExplorer();
  if (data.docs && data.docs.length) drawExamples();
  if (!follow() && data.docs && data.docs.length) openDoc(openingDoc().id, null, true);
  buildRow();
  buildTradeoff();
  buildGroups();
  buildConditions();
  buildMistakes(false);
  if (data.model) $("stampline").textContent = "Outputs recorded from " + data.model.name + (data.model.id ? " (" + data.model.id + (data.model.revision ? ", version " + data.model.revision.slice(0, 8) : "") + ")" : "") + (data.generated ? ", results written " + data.generated.replace("T", " ").replace("Z", " UTC") : "") + ".";
  addEventListener("hashchange", follow);
  if (window.ResizeObserver && $("chart")) {
    let w = 0;
    new ResizeObserver(() => { const n = $("chart") && $("chart").clientWidth; if (n && n !== w) { w = n; drawChart(); } }).observe($("tradeoff"));
  }
  const at = /^#[a-z]+$/.test(location.hash) && $(location.hash.slice(1));
  if (at) at.scrollIntoView();
}
start();
