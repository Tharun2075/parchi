"""Build the two-page write-up.  python docs/writeup/build.py [--results FILE] [--out DIR] [--final]
Needs Chrome and playwright. --browser URL uses a running headless Chrome; without it one is started.
Draft: empty slots print a red TBD. --final: stops, and writes no PDF, while a slot is empty; else it also fills the result part
of README.md. With another --out nothing in the project changes: the README copy and its chart land there too."""
import argparse
import base64
import re
import subprocess
import sys
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from slots import CASES, CONDITIONS, EVENTS, ROOT, SETS, Slots          # noqa: E402

FONTS = (("Bricolage", "200 800", "bricolage-grotesque"), ("Atkinson", "400", "atkinson-400"), ("Atkinson", "700", "atkinson-700"),
         ("Mono", "400", "jetbrains-mono"), ("Rupee", "400", "noto-sans-rupee"))


def data_uri(path, kind):
    return f"data:{kind};base64," + base64.b64encode(Path(path).read_bytes()).decode()


def font_css():
    return "".join(f"@font-face{{font-family:{f};font-weight:{w};src:url({data_uri(ROOT / 'docs/assets/fonts' / (n + '.woff2'), 'font/woff2')})}}"
                   for f, w, n in FONTS)


def stop_if_unfinished(slots, final):
    for p in slots.problems:
        print("PROBLEM", p)
    if slots.missing:
        print(f"{len(slots.missing)} empty slots:")
        for k, v in slots.missing.items():
            print(f"  {k:22} {v}")
    if final and (slots.missing or slots.problems):
        raise SystemExit("FAIL --final: fill every empty slot and clear every problem above. No PDF was written.")


def condition_table(slots):
    """How often Patram is right without any check, and what Parchi then lets through."""
    row = lambda c: (f"<tr><td>{CONDITIONS[c][0].upper() + CONDITIONS[c][1:]} ({{{{cond_{c}_docs}}}})</td><td>{{{{cond_{c}_right_n}}}} of {{{{cond_{c}_printed}}}}</td>"          # noqa: E731
                     f"<td>{{{{cond_{c}_wrong}}}} of {{{{cond_{c}_acc_n}}}}</td></tr>")
    return ('<table class="n keep"><tr><th>Page (papers)</th><th>Right, no check</th><th class="nw">Wrong of accepted</th></tr>'
            + "".join(map(row, CONDITIONS)) + "</table>")


def chart_picture(tab, slots, name):
    """The result chart as a picture for README.md, twice the size so that it stays sharp."""
    tab.set_content(f'<style>{font_css()}body{{margin:0}}#c{{zoom:2;width:640px;padding:16px;background:#faf6ee;font:400 14px Atkinson;color:#1c1517}}'
                    f'.legend{{display:flex;gap:0 16px;flex-wrap:wrap;margin-top:6px}}.legend span{{display:flex;align-items:center;gap:6px}}svg{{font-family:Atkinson}}</style>'
                    f'<div id="c">{slots.chart(608, 300, 14)}{slots.legend(14)}</div>')
    tab.evaluate("document.fonts.ready")
    tab.locator("#c").screenshot(path=str(name))


def fill_readme(slots, target, picture):
    """Put the result between the two marks of README.md. target is README.md itself, or a copy to look at."""
    page = (ROOT / "README.md").read_text(encoding="utf-8")
    head, rest = page.split("<!-- RESULTS:START -->")
    target.write_text(head + "<!-- RESULTS:START -->\n" + slots.readme(picture) + "\n" + rest[rest.index("<!-- RESULTS:END -->"):], encoding="utf-8")
    print("README:", target)


def html(slots):
    s = (HERE / "writeup.html").read_text()
    s = s.replace("{{METHODS}}", "".join(f'<tr class="{k}"><td>{name}</td><td>{acc}</td><td>{wrong}: {share}</td><td>{same}</td><td>{calls}</td><td>{second}</td></tr>'
                                         for k, name, acc, wrong, share, same, calls, second in ((k, n.replace("Patram's own", "own"), a.split(" (")[0], *rest) for k, n, a, *rest in slots.method_rows())))
    s = s.replace("{{CONDITIONS}}", condition_table(slots))
    s = s.replace("{{EVENTS}}", "".join(f"<tr><td>{at}</td><td>{what[0].upper() + what[1:]}.</td></tr>" for at, what in EVENTS))
    s = s.replace("{{ROWS}}", "".join(
        f'<tr class="{k}"><td>{name}</td><td>{{{{{k}_acc_n}}}} of {{{{{k}_n}}}}</td><td>{{{{{k}_wrong}}}}: {{{{{k}_err}}}} ({{{{{k}_err_ci}}}})</td></tr>' for k, name in SETS.items()))
    s = s.replace("{{CHART}}", slots.chart(338, 190, 12.8, L=44) + slots.legend(11).replace("With label question (dropped)", "Label question (dropped)").replace("Confidence + repeated asks", "+ repeats").replace('class="legend"', 'class="legend" style="font-size:12.7px;gap:0 8px;white-space:nowrap"'))
    s = slots.fill(s).replace("/*FONTS*/", font_css()).replace("LOGO", data_uri(ROOT / "docs/assets/logo.svg", "image/svg+xml"))
    return re.sub(r'src="(img/[^"]+)"', lambda m: f'src="{data_uri(HERE / m[1], "image/jpeg")}"', s)


CHECK = """()=>{const out=[];document.querySelectorAll('.page').forEach((p,i)=>{const b=p.getBoundingClientRect(),lim=b.bottom-7*96/25.4+2;
 let low=0;p.querySelectorAll('*').forEach(e=>{const r=e.getBoundingClientRect();if(!r.width)return;low=Math.max(low,r.bottom);
 if(r.right>b.right-12*96/25.4+2)out.push(`page ${i+1}: sticks out at the right: ${e.tagName} ${e.textContent.slice(0,40)}`);
 if([...e.childNodes].some(n=>n.nodeType==3&&n.textContent.trim())){const s=parseFloat(getComputedStyle(e).fontSize)*.75*(e.ownerSVGElement?e.ownerSVGElement.getBoundingClientRect().width/e.ownerSVGElement.viewBox.baseVal.width:1);
 if(s<9.5)out.push(`page ${i+1}: ${s.toFixed(1)} pt: ${e.textContent.slice(0,40)}`)}});
 if(low>lim)out.push(`page ${i+1}: ${(low-lim).toFixed(0)} px too long`);out.push(`note page ${i+1}: ${(lim-low).toFixed(0)} px free`)});return out}"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results")
    ap.add_argument("--out", type=Path, default=HERE)
    ap.add_argument("--browser")
    ap.add_argument("--final", action="store_true")
    a = ap.parse_args()
    real = a.out.resolve() == HERE
    if a.final and real and a.results:
        raise SystemExit("FAIL --final: only results/results.json may fill the real files. Fix: leave out --results, or give another --out")
    Image.open(ROOT / f"data/stress/images/{CASES['digit'][0]}.jpg").convert("RGB").crop((36, 24, 436, 168)).save(HERE / "img/digit-tight.jpg", quality=92)
    slots = Slots(a.results)
    page_html = html(slots)
    slots.readme("")
    stop_if_unfinished(slots, a.final)
    name = a.out / ("parchi-writeup.pdf" if a.final else "parchi-writeup-draft.pdf")
    with sync_playwright() as p:
        chrome = p.chromium.connect_over_cdp(a.browser) if a.browser else p.chromium.launch(channel="chrome")
        tab = (chrome.contexts[0] if a.browser else chrome).new_page()
        tab.set_viewport_size({"width": 794, "height": 1123})
        tab.set_content(page_html)
        tab.evaluate("document.fonts.ready")
        tab.wait_for_timeout(400)
        found = tab.evaluate(CHECK)
        tab.pdf(path=str(name), prefer_css_page_size=True, print_background=True)
        if a.final or not real:
            chart_picture(tab, slots, (HERE / "img" if real else a.out) / "results-chart.png")
        tab.close()
        if not a.browser:
            chrome.close()
    pages = int(re.search(r"Pages:\s+(\d+)", subprocess.run(["pdfinfo", name], capture_output=True, text=True).stdout)[1])
    bad = [f for f in found if not f.startswith("note")] + ([f"{pages} pages, the limit is 2"] if pages > 2 else [])
    print("\n".join(found))
    print(name, pages, "pages,", "FAIL" if bad else "layout PASS")
    if bad and a.final:
        name.unlink()
        raise SystemExit("FAIL --final: fix the layout faults above. No PDF was kept.")
    if a.final or not real:
        fill_readme(slots, ROOT / "README.md" if real else a.out / "README.md", "docs/writeup/img/results-chart.png" if real else "results-chart.png")


if __name__ == "__main__":
    main()
