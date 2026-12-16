"""Checks every number stated in README.md against a fresh run of the analysis. Exit code 0 = all match.

  python tools/prove.py
"""
import json
import pathlib
import subprocess
import sys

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

# (text that must appear in README.md, key in results/numbers.json whose value it states)
CLAIMS = [
    ("{} real job postings", "n_postings"),
    ("{} publish a salary", "n_salaried"),
    ("{} companies", "n_clusters"),
    ("| M1: level alone | {} |", "M1_r2"),
    ("| M2: plus work mode and region | {} |", "M2_r2"),
    ("| M3: plus 12 skill tags | {} |", "M3_r2"),
    ("skills add {} to R²", "skill_r2_increment"),
    ("adjusted R² changes by {}", "adj_r2_change_skills"),
    ("Wald F = {}", "wald_F"),
    ("p = {} for the 12 skills together", "wald_p"),
    ("smallest Holm-adjusted p = {}", "min_holm_p"),
    ("permutation p = {}", "perm_p"),
    ("raw premiums of {}", "raw_premium_range"),
    ("{} bootstrap resamples", "boot_reps"),
    ("{} shuffles", "perm_reps"),
]


def main():
    p = subprocess.run([sys.executable, "-m", "analysis.run"], cwd=ROOT, capture_output=True, text=True)
    print(("ok  " if p.returncode == 0 else "FAIL") + " python -m analysis.run  (" + p.stdout.strip() + ")")
    if p.returncode:
        print(p.stderr[-800:])
        return 1
    n = json.loads((ROOT / "results" / "numbers.json").read_text(encoding="utf-8"))
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    bad = 0
    for template, key in CLAIMS:
        text = template.format(n[key])
        ok = text in readme
        bad += not ok
        print(f"{'ok  ' if ok else 'FAIL'} README states '{text}'")
    print(f"\n{len(CLAIMS) - bad} of {len(CLAIMS)} README numbers match the analysis")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
