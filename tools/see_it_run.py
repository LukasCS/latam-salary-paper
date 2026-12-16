"""One command that rebuilds the paper and checks it. Exit code 0 = every check passed.

  python tools/see_it_run.py              all checks, including the HTML page in Chromium (needs Playwright)
  python tools/see_it_run.py --no-browser everything except Chromium
"""
import functools
import hashlib
import http.server
import json
import pathlib
import re
import subprocess
import sys
import threading
import time

# Windows: npm and npx are .cmd files that subprocess finds only by full path, and program
# output is UTF-8 while Python reads it as the Windows code page by default.
if sys.platform == "win32":
    import shutil as _shutil
    _subprocess_run = subprocess.run
    _subprocess_popen = subprocess.Popen

    def _win_args(cmd, kw):
        if isinstance(cmd, (list, tuple)) and cmd and not kw.get("shell"):
            found = _shutil.which(str(cmd[0]))
            if found:
                cmd = [found, *cmd[1:]]
        if kw.get("text") or kw.get("universal_newlines"):
            kw.setdefault("encoding", "utf-8")
            kw.setdefault("errors", "replace")
        return cmd, kw

    def _run(cmd, *args, **kw):
        cmd, kw = _win_args(cmd, kw)
        return _subprocess_run(cmd, *args, **kw)

    class _Popen(_subprocess_popen):
        def __init__(self, cmd, *args, **kw):
            cmd, kw = _win_args(cmd, kw)
            super().__init__(cmd, *args, **kw)

    subprocess.run = _run
    subprocess.Popen = _Popen


ROOT = pathlib.Path(__file__).resolve().parent.parent
OUTPUTS = ["site/index.html", "site/paper.pdf", "site/numbers.json", "results/tables/table1.md",
           "results/tables/table2.md", "results/tables/table3.md", "results/tables/table4.md",
           "figures/fig1-salary-by-level.svg", "figures/fig2-skill-effects.svg",
           "figures/fig3-variance-explained.svg", "figures/fig4-permutation.svg"]
results = []


def check(name, ok, detail=""):
    results.append(bool(ok))
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + (f"  ({detail})" if detail else ""), flush=True)
    return ok


def digests():
    return {p: hashlib.sha256((ROOT / p).read_bytes()).hexdigest() for p in OUTPUTS}


def rebuild():
    t0 = time.perf_counter()
    p = subprocess.run([sys.executable, "reproduce.py"], cwd=ROOT, capture_output=True, text=True)
    return p.returncode, time.perf_counter() - t0, (p.stdout + p.stderr).strip()


def claims(n):
    """Statements the paper's text makes in words. If a rerun ever changed the numbers, these would catch it."""
    f = lambda k: float(str(n[k]).replace("< ", "").replace("%", "").replace(",", ""))  # noqa: E731
    return [
        ("skills jointly insignificant (Wald p > 0.05)", f("wald_p") > 0.05),
        ("no skill passes Holm (smallest Holm p > 0.05)", n["n_skill_holm_p05"] == 0 and f("min_holm_p") > 0.05),
        ("adjusted R squared does not rise with skills", f("adj_r2_change_skills") <= 0),
        ("permutation test not significant", f("perm_p") > 0.05),
        ("no robustness variant has a Holm-significant skill", n["robust_any_holm_sig"] == 0),
        ("exactly one raw p < 0.05 and one interval excluding zero (text says 'has', 'the one')",
         n["n_skill_raw_p05"] == 1 and n["n_skill_ci_excludes_zero"] == 1),
        ("logit: on-site and outside-region not significant at 5%",
         f("logit_on_site_p") > 0.05 and f("logit_outside_latin_america_p") > 0.05),
        ("outside Latin America premium significant in M2", f("M2_outside_latin_america_p") < 0.05),
        ("level, mode and region explain more than skills add", f("context_r2_increment") > f("skill_r2_increment")),
    ]


def browser_checks(n):
    from playwright.sync_api import sync_playwright

    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0),
                                             functools.partial(Quiet, directory=str(ROOT / "site")))
    port = server.server_address[1]
    threading.Thread(target=server.serve_forever, daemon=True).start()
    errors = []
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1280, "height": 800})
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            t0 = time.perf_counter()
            page.goto(f"http://127.0.0.1:{port}/index.html", wait_until="load")
            check("HTML page loads in Chromium", page.title().startswith("Do Skill Tags Pay"),
                  f"{time.perf_counter() - t0:.2f} s")
            imgs = page.evaluate("[...document.images].map(i => i.naturalWidth)")
            check("all figures render", len(imgs) == 4 and all(w > 0 for w in imgs), f"{len(imgs)} images")
            caps = page.evaluate("""[...document.querySelectorAll('figcaption, table caption')]
                .map(e => getComputedStyle(e, '::before').content)""")
            check("figures and tables are numbered",
                  sum('"Figure "' in c for c in caps) == 4 and sum('"Table "' in c for c in caps) == 4,
                  f"{len(caps)} captions")
            body = page.inner_text("body")
            check("abstract states the headline numbers",
                  f"F = {n['wald_F']}, p = {n['wald_p']}" in body and f"permutation p = {n['perm_p']}" in body)
            refs = page.locator(".csl-entry").count()
            check("reference list rendered", refs == 7, f"{refs} entries")
            resp = page.request.get(f"http://127.0.0.1:{port}/paper.pdf")
            check("PDF link works from the page", page.locator('a[href="paper.pdf"]').count() == 1 and resp.ok
                  and resp.body()[:4] == b"%PDF", f"HTTP {resp.status}")
            browser.close()
    finally:
        server.shutdown()
    check("no script or console errors", not errors, "; ".join(errors[:3]))


def main():
    no_browser = "--no-browser" in sys.argv
    code, secs, out = rebuild()
    check("python reproduce.py runs", code == 0, f"{secs:.1f} s" if code == 0 else out[-400:])
    if code:
        return 1
    first = digests()
    code, secs, _ = rebuild()
    second = digests()
    changed = [p for p in OUTPUTS if first[p] != second[p]]
    check("a second run writes identical files", code == 0 and not changed,
          f"{len(OUTPUTS)} files compared" + (f", changed: {changed}" if changed else ""))

    n = json.loads((ROOT / "results" / "numbers.json").read_text(encoding="utf-8"))
    html = (ROOT / "site" / "index.html").read_text(encoding="utf-8")
    check("no unfilled placeholders in the HTML", "{{" not in html)
    md = (ROOT / "paper" / "paper.md").read_text(encoding="utf-8")
    keys = sorted(set(re.findall(r"\{\{(\w+)\}\}", md)))
    text = re.sub(r"<[^>]+>", " ", html)
    text = re.sub(r"\s+", " ", text).replace("&gt;", ">").replace("&lt;", "<").replace("−", "-")
    missing = [k for k in keys if str(n[k]) not in text]
    check("every number the text uses appears in the HTML", not missing, f"{len(keys)} numbers"
          + (f", missing {missing}" if missing else ""))
    check("4 figures and 4 tables in the HTML", html.count("<figure") == 4 and html.count("<table") == 4)
    check("citations resolved", "???" not in html and html.count('class="csl-entry"') == 7)
    pdf = (ROOT / "site" / "paper.pdf").read_bytes()
    pages = len(re.findall(rb"/Type\s*/Page(?![s\w])", pdf))
    check("PDF written", pdf[:5] == b"%PDF-" and pages >= 5, f"{len(pdf):,} bytes, {pages} pages")
    for name, ok in claims(n):
        check(f"claim in the text holds: {name}", ok)
    p = subprocess.run([sys.executable, "-m", "pytest", "-q"], cwd=ROOT, capture_output=True, text=True)
    check("unit tests pass", p.returncode == 0, p.stdout.strip().splitlines()[-1] if p.stdout else p.stderr[-200:])
    if not no_browser:
        browser_checks(n)
    passed = sum(results)
    print(f"\n{passed} of {len(results)} checks passed")
    return 0 if all(results) else 1


if __name__ == "__main__":
    sys.exit(main())
