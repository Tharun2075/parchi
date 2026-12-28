"""Build the two-page write-up.  python docs/writeup/build.py [--results FILE] [--out DIR] [--final]
Needs Chrome and playwright. --browser URL uses a running headless Chrome; without it one is started.
Draft: empty slots print a red TBD. --final: stops, and writes no PDF, while a slot is empty."""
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
from slots import ROOT, SETS, Slots          # noqa: E402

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


def html(slots):
    s = (HERE / "writeup.html").read_text()
    s = s.replace("{{TRIED}}", "".join(f'<tr class="{k}"><td>{name}</td><td>{calls}</td><td>{wrong}</td></tr>'
                                       for k, name, _, calls, wrong in slots.tried_rows()))
    s = s.replace("{{ROWS}}", "".join(
        f'<tr class="{k}"><td>{name}</td><td>{{{{{k}_acc_n}}}}</td><td>{{{{{k}_w_b2}}}}</td><td>{{{{{k}_w_b4}}}}</td><td>{{{{{k}_w_ours}}}}</td>'
        f'<td>{{{{{k}_acc}}}}</td><td>{{{{{k}_err}}}} ({{{{{k}_err_ci}}}})</td><td>{{{{{k}_n}}}} ({{{{{k}_docs}}}})</td></tr>' for k, name in SETS.items()))
    s = s.replace("{{CHART}}", slots.chart(338, 196, 12.8, L=44) + slots.legend(12.8))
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
    for name, box in {"missing": (500, 0, 1000, 150), "row": (100, 0, 905, 180)}.items():
        Image.open(HERE / f"img/{name}.jpg").crop(box).save(HERE / f"img/{name}-tight.jpg", quality=92)
    slots = Slots(a.results)
    page_html = html(slots)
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


if __name__ == "__main__":
    main()
