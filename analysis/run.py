"""Runs the whole analysis: every number, table and figure in the paper comes from here.

python -m analysis.run    writes results/numbers.json, results/tables/*.md and figures/*.svg
"""
import json
import pathlib
import time

import numpy as np
import pandas as pd
import statsmodels.api as sm

from . import figures
from .data import LEVELS, load, salaried
from .models import (MODES, REGIONS, coef_table, company_bootstrap, design, fit, holm, joint_wald,
                     permutation_test, r2, skill_column, top_skills)

ROOT = pathlib.Path(__file__).resolve().parent.parent
RESULTS = ROOT / "results"
FIGURES = ROOT / "figures"
MIN_SKILL_POSTINGS = 20
BOOT_REPS = 2000
PERM_REPS = 2000
SEED = 20261211


def pct(x, nd=1):
    return f"{100 * x:.{nd}f}%"


def usd(x):
    return f"{x:,.0f}"


def num(x, nd=3):
    return f"{x:.{nd}f}"


def pval(p):
    return "< 0.001" if p < 0.001 else f"{p:.3f}"


def md_table(header, rows, align):
    out = ["| " + " | ".join(header) + " |", "|" + "|".join(":--" if a == "l" else "--:" for a in align) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def skill_variant(s, skills, y_col="log_salary", weights=None):
    """Skill block on top of level, work mode and region: R squared increment, joint Wald test, Holm."""
    y = s[y_col]
    X2 = design(s, {"level", "mode", "region"})
    X3 = design(s, {"level", "mode", "region"}, skills)
    w = None if weights is None else weights.to_numpy()
    m3 = fit(y, X3, s["company"], weights=w)
    names = [skill_column(k) for k in skills]
    F, p, d1, d2 = joint_wald(m3, names)
    adj = holm(m3.pvalues[names].to_numpy())
    inc = r2(y.to_numpy(), X3.to_numpy(), w) - r2(y.to_numpy(), X2.to_numpy(), w)
    return {"n": int(len(s)), "clusters": int(s["company"].nunique()), "skills": len(skills), "r2_increment": inc,
            "wald_F": F, "wald_p": p, "wald_df": [d1, d2], "min_holm_p": float(adj.min()),
            "n_significant_holm": int((adj < 0.05).sum()), "min_raw_p": float(m3.pvalues[names].min())}


def main():
    t0 = time.perf_counter()
    RESULTS.mkdir(exist_ok=True)
    (RESULTS / "tables").mkdir(exist_ok=True)
    FIGURES.mkdir(exist_ok=True)
    df = load()
    s = salaried(df)
    n = {}

    # ------------------------------------------------------------------ sample
    n["n_postings"] = len(df)
    n["n_companies_all"] = int(df["company"].nunique())
    n["n_salaried"] = int(df["has_salary"].sum())
    n["n_sample"] = len(s)
    n["n_clusters"] = int(s["company"].nunique())
    n["disclosure_rate"] = pct(df["has_salary"].mean())
    n["median_salary"] = usd(s["salary"].median())
    n["p25_salary"] = usd(s["salary"].quantile(0.25))
    n["p75_salary"] = usd(s["salary"].quantile(0.75))
    top_company = s["company"].value_counts()
    n["largest_company_postings"] = int(top_company.iloc[0])
    n["largest_company_share"] = pct(top_company.iloc[0] / len(s))
    n["n_companies_one_posting"] = int((top_company == 1).sum())
    n["published_first"] = df["published"].min()
    n["published_last"] = df["published"].max()

    rows = []
    for col, values, label in (("level", LEVELS, "Level"), ("mode", MODES, "Work mode"), ("region", REGIONS, "Region")):
        for v in values:
            g = df[df[col] == v]
            gs = s[s[col] == v]
            rows.append([f"{label}: {v}", len(g), int(g["has_salary"].sum()), pct(g["has_salary"].mean()),
                         usd(gs["salary"].median()) if len(gs) else "n/a"])
    rows.append(["All postings", len(df), n["n_salaried"], n["disclosure_rate"], n["median_salary"]])
    (RESULTS / "tables" / "table1.md").write_text(md_table(
        ["Group", "Postings", "With salary", "Share with salary", "Median salary (USD a month)"], rows,
        "lrrrr") + "\n", encoding="utf-8", newline="\n")

    # ------------------------------------------------------------------ models 1 to 3
    skills = top_skills(s, MIN_SKILL_POSTINGS)
    n["n_skills"] = len(skills)
    n["skills_list"] = ", ".join(skills)
    n["min_skill_postings"] = MIN_SKILL_POSTINGS
    y = s["log_salary"]
    specs = {"M1": design(s, {"level"}), "M2": design(s, {"level", "mode", "region"}),
             "M3": design(s, {"level", "mode", "region"}, skills)}
    res = {k: fit(y, X, s["company"]) for k, X in specs.items()}
    for k, r in res.items():
        n[f"{k}_r2"] = num(r.rsquared)
        n[f"{k}_adj_r2"] = num(r.rsquared_adj)
    n["skill_r2_increment"] = num(res["M3"].rsquared - res["M2"].rsquared)
    n["context_r2_increment"] = num(res["M2"].rsquared - res["M1"].rsquared)
    n["adj_r2_change_skills"] = num(res["M3"].rsquared_adj - res["M2"].rsquared_adj)

    terms = [c for c in specs["M2"].columns if c != "const"]
    rows = []
    for t in ["const"] + terms:
        cells = [t.replace("const", "constant (junior, hybrid, Chile)")]
        for k in ("M1", "M2", "M3"):
            r = res[k]
            cells.append(f"{r.params[t]:.3f} ({r.bse[t]:.3f})" if t in r.params else "")
        rows.append(cells)
    rows.append(["skill indicators"] + ["no", "no", f"{len(skills)}, Table 3"])
    rows.append(["R squared"] + [n[f"{k}_r2"] for k in ("M1", "M2", "M3")])
    rows.append(["adjusted R squared"] + [n[f"{k}_adj_r2"] for k in ("M1", "M2", "M3")])
    rows.append(["postings / companies"] + [f"{n['n_sample']} / {n['n_clusters']}"] * 3)
    (RESULTS / "tables" / "table2.md").write_text(md_table(["Term", "M1", "M2", "M3"], rows, "lrrr") + "\n", encoding="utf-8", newline="\n")

    for t in terms:
        key = t.split(": ")[1].replace(" ", "_").replace("-", "_").lower()
        b = res["M2"].params[t]
        n[f"M2_{key}_b"] = num(b)
        n[f"M2_{key}_pct"] = pct(np.exp(b) - 1, 0)
        n[f"M2_{key}_p"] = pval(res["M2"].pvalues[t])
    n["M1_junior_median_fit"] = usd(np.exp(res["M1"].params["const"]))
    n["M1_lead_ratio"] = f"{np.exp(res['M1'].params['level: lead']):.1f}"

    # ------------------------------------------------------------------ skills
    names = [skill_column(k) for k in skills]
    ct = coef_table(res["M3"], names)
    ct["holm"] = holm(ct["p"].to_numpy())
    F, p, d1, d2 = joint_wald(res["M3"], names)
    n["wald_F"] = f"{F:.2f}"
    n["wald_p"] = pval(p)
    n["wald_df1"], n["wald_df2"] = d1, d2
    n["n_skill_raw_p05"] = int((ct["p"] < 0.05).sum())
    n["n_skill_holm_p05"] = int((ct["holm"] < 0.05).sum())
    n["min_holm_p"] = pval(ct["holm"].min())
    raw_sig = ct[ct["p"] < 0.05]
    n["raw_sig_skills"] = ", ".join(t.replace("skill: ", "") for t in raw_sig["term"]) or "none"
    if len(raw_sig):
        first = raw_sig.iloc[0]
        n["raw_sig_first_skill"] = first["term"].replace("skill: ", "")
        n["raw_sig_first_pct"] = pct(np.exp(first["b"]) - 1, 0)
        n["raw_sig_first_p"] = pval(first["p"])
        n["raw_sig_first_holm"] = pval(first["holm"])

    overall_median = s["salary"].median()
    raw = []
    for k in skills:
        with_k = s[s["skills"].apply(lambda ks, k=k: k in ks)]
        raw.append(with_k["salary"].median() / overall_median - 1)
    ct["raw_premium"] = raw
    ct["skill"] = [t.replace("skill: ", "") for t in ct["term"]]
    ct["n"] = [int(s["skills"].apply(lambda ks, k=k: k in ks).sum()) for k in skills]
    n["raw_premium_range"] = f"{pct(min(raw), 0)} to +{pct(max(raw), 0)}"
    n["raw_premium_max_skill"] = ct.loc[ct["raw_premium"].idxmax(), "skill"]
    n["raw_premium_max"] = "+" + pct(ct["raw_premium"].max(), 0)
    adj_of_max = ct.loc[ct["raw_premium"].idxmax(), "b"]
    n["raw_premium_max_adjusted"] = ("+" if adj_of_max >= 0 else "") + pct(np.exp(adj_of_max) - 1, 0)
    best = ct.loc[ct["hi"].idxmax()]
    n["max_ci_upper_skill"] = best["skill"]
    n["max_ci_upper"] = "+" + pct(np.exp(best["hi"]) - 1, 0)
    n["n_skill_ci_excludes_zero"] = int(((ct["lo"] > 0) | (ct["hi"] < 0)).sum())
    rows = [[r.skill, r.n, pct(r.raw_premium, 0), f"{r.b:.3f}", f"{r.se:.3f}",
             f"{pct(np.exp(r.lo) - 1, 0)}\u00a0to\u00a0{pct(np.exp(r.hi) - 1, 0)}", pval(r.p), pval(r.holm)]
            for r in ct.itertuples()]
    (RESULTS / "tables" / "table3.md").write_text(md_table(
        ["Skill", "Salaried postings", "Raw premium", "b (log)", "Cluster SE", "95% CI, % effect", "p", "Holm p"],
        rows, "lrrrrrrr") + "\n", encoding="utf-8", newline="\n")

    # ------------------------------------------------------------------ resampling
    boot = company_bootstrap(s, skills, BOOT_REPS, SEED)
    lo, hi = np.percentile(boot, [2.5, 97.5], axis=0)
    for i, k in enumerate(["M1", "M2", "M3", "skill_inc"]):
        n[f"boot_{k}_lo"], n[f"boot_{k}_hi"] = num(lo[i]), num(hi[i])
    n["boot_reps"] = BOOT_REPS
    obs, shuffled, perm_p = permutation_test(s, skills, PERM_REPS, SEED)
    n["perm_observed"] = num(obs)
    n["perm_median"] = num(float(np.median(shuffled)))
    n["perm_p95"] = num(float(np.percentile(shuffled, 95)))
    n["perm_p"] = f"{perm_p:.3f}"
    n["perm_reps"] = PERM_REPS
    n["seed"] = SEED

    # ------------------------------------------------------------------ robustness
    variants = {}
    variants["Main: midpoint salary, all companies"] = skill_variant(s, skills)
    variants["Lower bound of the range"] = skill_variant(s, skills, y_col="log_salary_min")
    biggest = top_company.index[0]
    s_wo = s[s["company"] != biggest].reset_index(drop=True)
    variants["Without the company with most salaried postings"] = skill_variant(s_wo, skills)
    weights = 1 / s.groupby("company")["company"].transform("count")
    variants["Each company weighted equally"] = skill_variant(s, skills, weights=weights)
    skills15 = top_skills(s, 15)
    variants[f"Skills in 15 or more postings ({len(skills15)} skills)"] = skill_variant(s, skills15)
    n["n_skills_15"] = len(skills15)
    rows = [[k, v["n"], v["skills"], num(v["r2_increment"]), f"{v['wald_F']:.2f}", pval(v["wald_p"]),
             pval(v["min_holm_p"]), v["n_significant_holm"]] for k, v in variants.items()]
    (RESULTS / "tables" / "table4.md").write_text(md_table(
        ["Variant", "Postings", "Skills", "R squared added by skills", "Joint F", "Joint p", "Smallest Holm p",
         "Skills with Holm p < 0.05"], rows, "lrrrrrrr") + "\n", encoding="utf-8", newline="\n")
    n["robust_max_increment"] = num(max(v["r2_increment"] for v in variants.values()))
    n["robust_min_wald_p"] = pval(min(v["wald_p"] for v in variants.values()))
    n["robust_any_holm_sig"] = sum(v["n_significant_holm"] for v in variants.values())

    # ------------------------------------------------------------------ who publishes a salary
    d = df[df["level"].isin(LEVELS)].reset_index(drop=True)
    Xd = design(d, {"level", "mode", "region"})
    logit = sm.Logit(d["has_salary"].astype(float), Xd).fit(disp=0, cov_type="cluster",
                                                             cov_kwds={"groups": pd.factorize(d["company"])[0]})
    for t in ["work mode: On-site", "work mode: Remote", "region: Outside Latin America",
              "region: Rest of Latin America"]:
        key = t.split(": ")[1].replace(" ", "_").replace("-", "_").lower()
        n[f"logit_{key}_or"] = f"{np.exp(logit.params[t]):.2f}"
        n[f"logit_{key}_p"] = pval(logit.pvalues[t])
    lv = [c for c in Xd.columns if c.startswith("level: ")]
    R = np.zeros((len(lv), len(Xd.columns)))
    for i, c in enumerate(lv):
        R[i, list(Xd.columns).index(c)] = 1
    wt = logit.wald_test(R, scalar=True)
    n["logit_level_p"] = pval(float(wt.pvalue))
    n["n_logit"] = len(d)

    # ------------------------------------------------------------------ figures
    figures.salary_by_level(s, FIGURES / "fig1-salary-by-level.svg")
    figures.r2_by_model({k: res[k].rsquared for k in res}, lo[:3], hi[:3], FIGURES / "fig3-variance-explained.svg")
    figures.skill_effects(ct, FIGURES / "fig2-skill-effects.svg")
    figures.permutation(obs, shuffled, FIGURES / "fig4-permutation.svg")

    (RESULTS / "numbers.json").write_text(json.dumps(n, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print(f"analysis done in {time.perf_counter() - t0:.1f} s: {len(n)} numbers, 4 tables, 4 figures")


if __name__ == "__main__":
    main()
