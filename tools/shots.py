"""Screenshots for shots/: the HTML paper in Chromium and two PDF pages, each 1280x800.
Run after python reproduce.py (needs Playwright and Chromium)."""
import base64
import pathlib

import typst
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
SHOTS = ROOT / "shots"


def pdf_pages_png(pages):
    """Renders the same Typst file the PDF comes from, as PNG pages."""
    build = ROOT / "build"
    out = build / "pages"
    out.mkdir(exist_ok=True)
    typst.compile(str(build / "paper.typ"), output=str(out / "p{p}.png"), root=str(build), format="png", ppi=110,
                  ignore_system_fonts=True)
    return [out / f"p{p}.png" for p in pages]


def main():
    SHOTS.mkdir(exist_ok=True)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto((ROOT / "site" / "index.html").as_uri())
        page.screenshot(path=str(SHOTS / "paper-1-title.png"))
        page.locator("figure").nth(1).scroll_into_view_if_needed()
        page.evaluate("document.querySelectorAll('figure')[1].scrollIntoView({block: 'center'})")
        page.screenshot(path=str(SHOTS / "paper-2-skill-effects.png"))
        page.evaluate("document.querySelectorAll('table')[2].scrollIntoView({block: 'start'})")
        page.evaluate("window.scrollBy(0, -20)")
        page.screenshot(path=str(SHOTS / "paper-3-skill-table.png"))
        imgs = "".join(f'<img src="data:image/png;base64,{base64.b64encode(p.read_bytes()).decode()}">'
                       for p in pdf_pages_png([1, 6]))
        page.set_content("<style>body{margin:0;background:#525659;display:flex;gap:28px;justify-content:center;"
                         "align-items:flex-start;padding:20px 0;height:760px;overflow:hidden}"
                         "img{height:760px;box-shadow:0 2px 8px #0008}</style>" + imgs)
        page.screenshot(path=str(SHOTS / "paper-4-pdf-pages.png"))
        browser.close()
    print("wrote", ", ".join(sorted(p.name for p in SHOTS.glob("*.png"))))


if __name__ == "__main__":
    main()
