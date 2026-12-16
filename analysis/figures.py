"""The four figures, as SVG. Fixed fonts, no dates in the files, so a rerun writes the same bytes."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from .data import LEVELS  # noqa: E402

plt.rcParams.update({
    "svg.hashsalt": "latam-salary-paper",
    "svg.fonttype": "path",
    "font.family": "DejaVu Sans",
    "font.size": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
})
BLUE, GREY, RED = "#2f6fb3", "#9aa3ad", "#b3402f"


def _save(fig, path):
    fig.savefig(path, format="svg", bbox_inches="tight", metadata={"Date": None, "Creator": None})
    plt.close(fig)


def salary_by_level(s, path):
    fig, ax = plt.subplots(figsize=(6.0, 3.2))
    rng = np.random.default_rng(1)
    for i, lv in enumerate(LEVELS):
        v = s.loc[s["level"] == lv, "salary"].to_numpy()
        ax.scatter(i + rng.uniform(-0.18, 0.18, len(v)), v, s=10, alpha=0.55, color=BLUE, linewidths=0)
        ax.hlines(np.median(v), i - 0.3, i + 0.3, color=RED, lw=2)
        ax.text(i + 0.33, np.median(v), f"{np.median(v):,.0f}", va="center", fontsize=8, color=RED)
    ax.set_yscale("log")
    ax.set_yticks([500, 1000, 2000, 4000, 8000])
    ax.set_yticklabels(["500", "1,000", "2,000", "4,000", "8,000"])
    ax.set_xticks(range(len(LEVELS)))
    ax.set_xticklabels([f"{lv}\n(n = {(s['level'] == lv).sum()})" for lv in LEVELS])
    ax.set_ylabel("Posted salary, USD a month (log scale)")
    _save(fig, path)


def r2_by_model(values, lo, hi, path):
    fig, ax = plt.subplots(figsize=(6.0, 2.4))
    labels = ["M1: level", "M2: + work mode, region", "M3: + 12 skill tags"]
    v = [values["M1"], values["M2"], values["M3"]]
    y = np.arange(3)[::-1]
    ax.barh(y, v, color=[GREY, BLUE, BLUE], height=0.55)
    ax.errorbar(v, y, xerr=[np.array(v) - lo, hi - np.array(v)], fmt="none", ecolor="black", capsize=3, lw=1)
    for yi, vi in zip(y, v):
        ax.text(0.01, yi, f"{vi:.3f}", va="center", color="white", fontsize=8, fontweight="bold")
    ax.set_yticks(y)
    ax.set_yticklabels(labels)
    ax.set_xlim(0, 0.8)
    ax.set_xlabel("R squared of log salary (bars: full sample; lines: 95% company bootstrap interval)")
    _save(fig, path)


def skill_effects(ct, path):
    fig, ax = plt.subplots(figsize=(6.0, 3.8))
    ct = ct.sort_values("raw_premium")
    y = np.arange(len(ct))
    eff = np.exp(ct["b"].to_numpy()) - 1
    lo = np.exp(ct["lo"].to_numpy()) - 1
    hi = np.exp(ct["hi"].to_numpy()) - 1
    ax.axvline(0, color="black", lw=0.8)
    ax.scatter(ct["raw_premium"] * 100, y + 0.18, marker="D", s=22, color=GREY, label="raw premium (median with the skill vs all)")
    ax.errorbar(eff * 100, y - 0.18, xerr=[(eff - lo) * 100, (hi - eff) * 100], fmt="o", ms=4, color=BLUE, capsize=2,
                lw=1, label="adjusted effect, M3, with 95% cluster-robust interval")
    ax.set_yticks(y)
    ax.set_yticklabels(ct["skill"])
    ax.set_xlabel("Difference in posted salary, %")
    ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=1, fontsize=7, frameon=False)
    _save(fig, path)


def permutation(observed, shuffled, path):
    fig, ax = plt.subplots(figsize=(6.0, 2.4))
    ax.hist(shuffled, bins=40, color=GREY)
    ax.axvline(observed, color=RED, lw=2)
    ax.text(observed, ax.get_ylim()[1] * 0.9, "  observed", color=RED, fontsize=8)
    ax.set_xlabel("R squared added by the 12 skill tags, when skills are shuffled within each level")
    ax.set_ylabel("Shuffles")
    _save(fig, path)
