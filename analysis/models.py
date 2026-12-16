"""The regressions, tests and resampling used in the paper."""
import re

import numpy as np
import pandas as pd
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests

from .data import LEVELS

LEVEL_BASE, MODE_BASE, REGION_BASE = "junior", "Hybrid", "Chile"
MODES = ["Hybrid", "Remote", "On-site"]
REGIONS = ["Chile", "Rest of Latin America", "Outside Latin America"]


def skill_column(skill):
    return "skill: " + skill


def top_skills(s, min_postings):
    counts = pd.Series([k for ks in s["skills"] for k in ks]).value_counts()
    chosen = counts[counts >= min_postings]
    # order: most postings first, then name, so the tables are stable
    return sorted(chosen.index, key=lambda k: (-chosen[k], k.lower()))


def design(s, blocks, skills=()):
    """Design matrix with a constant. blocks: subset of {"level", "mode", "region"}."""
    X = pd.DataFrame({"const": 1.0}, index=s.index)
    if "level" in blocks:
        for lv in LEVELS:
            if lv != LEVEL_BASE:
                X[f"level: {lv}"] = (s["level"] == lv).astype(float)
    if "mode" in blocks:
        for m in MODES:
            if m != MODE_BASE:
                X[f"work mode: {m}"] = (s["mode"] == m).astype(float)
    if "region" in blocks:
        for r in REGIONS:
            if r != REGION_BASE:
                X[f"region: {r}"] = (s["region"] == r).astype(float)
    for k in skills:
        X[skill_column(k)] = s["skills"].apply(lambda ks, k=k: k in ks).astype(float)
    return X


def fit(y, X, groups, weights=None):
    model = sm.WLS(y, X, weights=weights) if weights is not None else sm.OLS(y, X)
    return model.fit(cov_type="cluster", cov_kwds={"groups": pd.factorize(groups)[0]})


def r2(y, X, weights=None):
    """R squared only (fast path for the resampling)."""
    beta, *_ = np.linalg.lstsq(X, y, rcond=None) if weights is None else np.linalg.lstsq(
        X * np.sqrt(weights)[:, None], y * np.sqrt(weights), rcond=None)
    resid = y - X @ beta
    if weights is None:
        return 1 - resid @ resid / ((y - y.mean()) @ (y - y.mean()))
    ybar = np.average(y, weights=weights)
    return 1 - (weights * resid**2).sum() / (weights * (y - ybar) ** 2).sum()


def joint_wald(res, names):
    """Cluster-robust Wald test that all the named coefficients are zero (F form)."""
    cols = list(res.params.index)
    R = np.zeros((len(names), len(cols)))
    for i, n in enumerate(names):
        R[i, cols.index(n)] = 1.0
    t = res.wald_test(R, use_f=True, scalar=True)
    return float(np.squeeze(t.statistic)), float(t.pvalue), int(t.df_num), int(t.df_denom)


def holm(pvalues):
    return multipletests(pvalues, method="holm")[1]


def coef_table(res, names):
    ci = res.conf_int()
    rows = []
    for n in names:
        rows.append({"term": n, "b": res.params[n], "se": res.bse[n], "lo": ci.loc[n, 0], "hi": ci.loc[n, 1],
                     "p": res.pvalues[n]})
    return pd.DataFrame(rows)


def company_bootstrap(s, skills, reps, seed, y_col="log_salary"):
    """Resample whole companies with replacement; R squared of M1, M2, M3 and the skill increment."""
    rng = np.random.default_rng(seed)
    companies = s["company"].unique()
    by_company = {c: np.flatnonzero(s["company"].to_numpy() == c) for c in companies}
    X1 = design(s, {"level"}).to_numpy()
    X2 = design(s, {"level", "mode", "region"}).to_numpy()
    X3 = design(s, {"level", "mode", "region"}, skills).to_numpy()
    y = s[y_col].to_numpy()
    out = []
    for _ in range(reps):
        idx = np.concatenate([by_company[c] for c in rng.choice(companies, size=len(companies), replace=True)])
        a, b, c = (r2(y[idx], X[idx]) for X in (X1, X2, X3))
        out.append((a, b, c, c - b))
    return np.array(out)


def permutation_test(s, skills, reps, seed, y_col="log_salary"):
    """Shuffle the skill lists between postings of the same level, keeping everything else fixed.
    Returns the observed skill increment in R squared, the shuffled increments, and the p-value."""
    rng = np.random.default_rng(seed)
    y = s[y_col].to_numpy()
    X2 = design(s, {"level", "mode", "region"}).to_numpy()
    base = r2(y, X2)
    observed = r2(y, design(s, {"level", "mode", "region"}, skills).to_numpy()) - base
    groups = [np.flatnonzero(s["level"].to_numpy() == lv) for lv in LEVELS]
    shuffled = []
    skill_lists = s["skills"].to_numpy()
    for _ in range(reps):
        perm = np.arange(len(s))
        for g in groups:
            perm[g] = rng.permutation(g)
        t = s.copy()
        t["skills"] = skill_lists[perm]
        shuffled.append(r2(y, design(t, {"level", "mode", "region"}, skills).to_numpy()) - base)
    shuffled = np.array(shuffled)
    p = (1 + (shuffled >= observed).sum()) / (1 + reps)
    return observed, shuffled, p


def safe_name(term):
    return re.sub(r"[^a-z0-9]+", "_", term.lower()).strip("_")
