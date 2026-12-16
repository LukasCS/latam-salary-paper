"""One command: python reproduce.py

1. checks the data file's SHA-256,
2. runs the analysis (results/numbers.json, results/tables/*.md, figures/*.svg),
3. fills paper/paper.md with those results,
4. builds site/index.html and site/paper.pdf with pandoc and Typst.
"""
import json
import pathlib
import re
import shutil
import subprocess
import sys
import time

ROOT = pathlib.Path(__file__).resolve().parent
BUILD = ROOT / "build"
SITE = ROOT / "site"


def pandoc_path():
    """The pandoc shipped inside the pypandoc_binary wheel (3.9); its Typst output compiles with Typst 0.15."""
    import pypandoc
    return pypandoc.get_pandoc_path()


def fill(text, numbers, tables):
    def one(m):
        key = m.group(1)
        if key.startswith("table:"):
            return tables[key[6:]].strip()
        if key not in numbers:
            raise KeyError(f"paper uses {{{{{key}}}}} but the analysis did not produce it")
        return str(numbers[key])
    out = re.sub(r"\{\{([\w:]+)\}\}", one, text)
    left = re.findall(r"\{\{[^}]*\}\}", out)
    if left:
        raise ValueError(f"unfilled placeholders: {left}")
    return out


def run(cmd, **kw):
    subprocess.run(cmd, check=True, **kw)


def main():
    t0 = time.perf_counter()
    from analysis import run as analysis_run
    analysis_run.main()

    numbers = json.loads((ROOT / "results" / "numbers.json").read_text(encoding="utf-8"))
    tables = {p.stem: p.read_text(encoding="utf-8") for p in sorted((ROOT / "results" / "tables").glob("*.md"))}
    filled = fill((ROOT / "paper" / "paper.md").read_text(encoding="utf-8"), numbers, tables).replace("../figures/", "figures/")

    shutil.rmtree(BUILD, ignore_errors=True)
    BUILD.mkdir()
    shutil.copytree(ROOT / "figures", BUILD / "figures")
    shutil.copy(ROOT / "paper" / "refs.bib", BUILD / "refs.bib")
    (BUILD / "paper.md").write_text(filled, encoding="utf-8", newline="\n")
    (BUILD / "header.html").write_text(
        '<p class="links"><a href="paper.pdf">PDF version</a> · '
        '<a href="https://github.com/LukasCS/latam-salary-paper">code and data</a></p>\n', encoding="utf-8", newline="\n")

    pandoc = pandoc_path()
    common = [pandoc, "paper.md", "--citeproc", "--bibliography=refs.bib", "--number-sections"]
    run(common + ["--standalone", "--embed-resources", "--css=" + str(ROOT / "paper" / "style.css"),
                  "--include-before-body=header.html", "--metadata", "lang=en", "-o", "index.html"], cwd=BUILD)
    run(common + ["--standalone", "-t", "typst", "-V", "papersize=a4", "-V", "fontsize=10pt",
                  "--include-in-header=" + str(ROOT / "paper" / "pdf-tables.typ"), "-o", "paper.typ"], cwd=BUILD)

    import typst
    typst.compile(str(BUILD / "paper.typ"), output=str(BUILD / "paper.pdf"), root=str(BUILD), ignore_system_fonts=True,
                  timestamp=1796947200)  # fixed: 2026-12-11 00:00 UTC, so the PDF bytes do not change between runs

    SITE.mkdir(exist_ok=True)
    shutil.copy(BUILD / "index.html", SITE / "index.html")
    shutil.copy(BUILD / "paper.pdf", SITE / "paper.pdf")
    shutil.copy(ROOT / "results" / "numbers.json", SITE / "numbers.json")
    print(f"built site/index.html and site/paper.pdf in {time.perf_counter() - t0:.1f} s")


if __name__ == "__main__":
    sys.path.insert(0, str(ROOT))
    main()
