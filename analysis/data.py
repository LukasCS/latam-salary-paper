"""Reads the Get on Board snapshot and builds the analysis table. Standard library and pandas only."""
import hashlib
import json
import pathlib

import numpy as np
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "getonbrd-2026-12-11.jsonl"
RAW_SHA256 = "29abdfb9f37ba4e3124e1b01cdf209899b8d47cee6c5b83b3bcfb6322c5d0303"

COUNTRY_NAMES = {
    "argentina": "AR", "canada": "CA", "chile": "CL", "colombia": "CO", "costa rica": "CR", "ecuador": "EC",
    "el salvador": "SV", "guatemala": "GT", "mexico": "MX", "peru": "PE", "united kingdom": "GB",
    "united states": "US", "uruguay": "UY",
}
OUTSIDE_LATAM = {"US", "CA", "GB"}
WORK_MODE = {"remote": "Remote", "fully remote": "Remote", "hybrid": "Hybrid", "onsite": "On-site"}
LEVELS = ["junior", "semi senior", "senior", "lead"]


def country_code(value):
    if not value:
        return None
    v = value.strip()
    return v.upper() if len(v) == 2 else COUNTRY_NAMES.get(v.lower())


def region(code):
    if code == "CL":
        return "Chile"
    if code in OUTSIDE_LATAM:
        return "Outside Latin America"
    return "Rest of Latin America"


def salary(s, how="mid"):
    """Monthly USD salary from the posted range: midpoint (default), or the lower bound."""
    if not s or s.get("currency") != "USD" or s.get("period") != "month":
        return np.nan
    lo, hi = s.get("min"), s.get("max")
    values = [v for v in (lo, hi) if v]
    if not values:
        return np.nan
    if how == "min":
        return float(lo or hi)
    return float(sum(values) / len(values))


def read_raw(path=RAW):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if digest != RAW_SHA256:
        raise SystemExit(f"data/{path.name} changed: sha256 {digest}, expected {RAW_SHA256}")
    return [json.loads(line) for line in data.decode("utf-8").splitlines() if line.strip()]


def load():
    rows = read_raw()
    records = []
    for r in rows:
        code = country_code(r.get("country"))
        records.append({
            "id": r["source_id"],
            "company": (r.get("company") or "").strip(),
            "country": code,
            "region": region(code),
            "mode": WORK_MODE.get((r.get("remote") or "").lower()),
            "level": (r.get("seniority") or "").lower() or None,
            "salary": salary(r.get("salary")),
            "salary_min": salary(r.get("salary"), how="min"),
            "skills": list(dict.fromkeys(t.strip() for t in r["tags"] if t.strip())),
            "published": (r.get("published_at") or "")[:10],
        })
    df = pd.DataFrame(records)
    df["has_salary"] = df["salary"].notna()
    return df


def salaried(df):
    """The postings that publish a salary and a level: the regression sample."""
    s = df[df["has_salary"] & df["level"].isin(LEVELS)].copy()
    s["log_salary"] = np.log(s["salary"])
    s["log_salary_min"] = np.log(s["salary_min"])
    return s.reset_index(drop=True)
