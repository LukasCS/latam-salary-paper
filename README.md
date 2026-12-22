# Do Skill Tags Pay? A reproducible research paper

A short empirical paper that answers one question with real data: once the seniority level of a job and
where it is based are accounted for, do the skill tags on a Latin American tech job posting tell you
anything more about its posted salary? One command rebuilds every number, table and figure and writes the
paper as HTML and PDF.

**Read it:** https://lukascs.github.io/latam-salary-paper/ (HTML, with a link to the PDF). Not posted to
any preprint server.

## What it found

From 596 real job postings on the Get on Board board, 216 publish a salary, posted by 110 companies.
Log posted salary was regressed on job characteristics with company-clustered standard errors:

| Model | R² |
|:--|--:|
| M1: level alone | 0.242 |
| M2: plus work mode and region | 0.395 |
| M3: plus 12 skill tags | 0.428 |

The skills add 0.033 to R², and the adjusted R² changes by -0.002. Together the 12 skills are not
significant (cluster-robust Wald F = 0.66, p = 0.787 for the 12 skills together),
the smallest Holm-adjusted p = 0.343, and real skill lists explain salaries no better than skill lists shuffled within
each level (permutation p = 0.483, 2000 shuffles; company bootstrap with 2000 bootstrap resamples). The
raw premiums of -14% to +14% that a dashboard shows for these skills do not survive the controls.

The result is that this data cannot detect skill premiums, not that skills have no value: the sample is
small and comes from one board (section 5 of the paper lists the limits).

The numbers above come from `python -m analysis.run`; `python tools/prove.py` reruns it and checks every
one against this README.

## Why this shows the skill

- **A real question with real data**, from a finished earlier project (JobAtlas, round 2), with the
  data's checksum checked on every run.
- **Reproducible**: `python reproduce.py` goes from the raw JSON lines to `site/index.html` and
  `site/paper.pdf`. The paper's text has no number typed by hand; every number is a placeholder filled
  from `results/numbers.json`, and the build stops if a placeholder has no value.
- **Deterministic**: a fixed seed, fixed SVG hash salt, Typst's bundled fonts only and a fixed PDF date,
  so a second run writes byte-identical files. A build in Python 3.13.18 and a build in a separate
  container with Python 3.12.3 gave identical HTML, PDF, figures and numbers.
- **Careful inference**: cluster-robust standard errors, Holm correction for 12 tests, a joint Wald test,
  a company-level bootstrap, a within-level permutation test, five robustness variants and a check of
  who publishes a salary.
- **Claims tied to numbers**: `tools/see_it_run.py` also checks the statements the text makes in words
  (for example "no skill passes the Holm correction"), so a change in the data cannot leave the prose
  saying something the numbers no longer support.

## Run it

```
pip install -r requirements.txt
python reproduce.py                 # analysis + HTML + PDF, about 12 s
python tools/see_it_run.py          # rebuild twice, compare, tests, claims, the page in Chromium
python tools/prove.py               # README numbers against a fresh analysis run
```

`python tools/see_it_run.py --no-browser` skips Chromium. For Chromium:
`python -m playwright install chromium`.

Measured here on 2026-12-16:

| Check | Command | Result |
|:--|:--|:--|
| Full build | `python reproduce.py` | exit 0, about 12 s (14.1 s in the container) |
| Everything | `python tools/see_it_run.py` (in the Playwright container) | 24 of 24 checks passed |
| Everything except Chromium | `python tools/see_it_run.py --no-browser` (Python 3.13.18) | 17 of 17 checks passed |
| README numbers | `python tools/prove.py` | 15 of 15 match |
| Unit tests | `python -m pytest -q` | 9 passed |

## Layout

| Path | What it is |
|:--|:--|
| `data/getonbrd-2026-12-11.jsonl` | the 596 postings, unchanged, with `SHA256SUMS` |
| `analysis/data.py` | reads the file, checks the checksum, builds the analysis table |
| `analysis/models.py` | design matrices, clustered OLS, Wald test, Holm, bootstrap, permutation test |
| `analysis/run.py` | runs everything; writes `results/numbers.json`, `results/tables/`, `figures/` |
| `analysis/figures.py` | the four SVG figures |
| `paper/paper.md` | the paper's text with `{{placeholders}}`; `refs.bib`, `style.css`, `pdf-tables.typ` |
| `reproduce.py` | the one command |
| `site/` | the built paper: `index.html`, `paper.pdf`, `numbers.json` |
| `tools/` | `see_it_run.py`, `prove.py`, `shots.py` |
| `shots/` | screenshots of the HTML page and two PDF pages |

## Data

The data is real and public: job postings from Get on Board (getonbrd.com), as published in the
latam-job-report snapshot and read through the board's public API on 2026-12-11 by the earlier JobAtlas
project, then stored unchanged. It contains company names and job details, and no personal data. The
board could not be read again while this paper was written (the network refused the site), so the paper
uses that snapshot only. No synthetic data is used anywhere.

## Tested versions

Python 3.13.18 and Python 3.12.3 (container), numpy 2.5.3, pandas 3.0.5, scipy 1.18.1, statsmodels 0.15.0,
matplotlib 3.11.2, pandoc 3.9 (from pypandoc_binary 1.17), Typst 0.15.2 (Python package), pytest 9.1.1,
Playwright 1.66.0 with Chromium 160.0.8195.19.

The system pandoc 3.1.3 was also tried; its Typst output does not compile with Typst 0.15, which is why
the build uses the pandoc from pypandoc_binary.

## Not run yet

- The GitHub Actions workflow (`.github/workflows/check.yml`) has not run: the repository has not been
  pushed. The action SHAs are pinned but were not checked against GitHub from here.
- A fresh download of the job board: the site was not reachable from the build machine.
- Peer review: none. The paper has not been posted or submitted anywhere.

## License

Code: MIT (see `LICENSE`). Paper text and figures: CC BY 4.0. Data: postings published by Get on Board,
included unchanged for reproducibility.

Author: Lukas Brkovic Leighton.

## Screenshots

![Paper 1 title](shots/paper-1-title.png)

![Paper 2 skill effects](shots/paper-2-skill-effects.png)

![Paper 3 skill table](shots/paper-3-skill-table.png)

![Paper 4 pdf pages](shots/paper-4-pdf-pages.png)
