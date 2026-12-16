"""Fast checks of the data reading, the statistics helpers and the paper filling."""
import json
import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from analysis.data import LEVELS, country_code, load, region, salaried, salary  # noqa: E402
from analysis.models import design, holm, r2, top_skills  # noqa: E402
import reproduce  # noqa: E402


def test_data_file_and_counts():
    df = load()
    assert len(df) == 596
    assert int(df["has_salary"].sum()) == 216
    assert df["company"].nunique() == 151


def test_salary_midpoint_and_lower_bound():
    s = {"currency": "USD", "period": "month", "min": 2000, "max": 3000}
    assert salary(s) == 2500
    assert salary(s, how="min") == 2000
    assert salary({"currency": "USD", "period": "month", "min": 1800, "max": None}) == 1800
    assert np.isnan(salary({"currency": "CLP", "period": "month", "min": 1, "max": 2}))
    assert np.isnan(salary(None))


def test_country_and_region():
    assert country_code("Chile") == "CL"
    assert country_code("mx") == "MX"
    assert region("CL") == "Chile"
    assert region("US") == "Outside Latin America"
    assert region("PE") == "Rest of Latin America"


def test_salaried_sample_has_known_levels_only():
    s = salaried(load())
    assert set(s["level"]) <= set(LEVELS)
    assert np.allclose(np.exp(s["log_salary"]), s["salary"])


def test_holm_matches_hand_calculation():
    # sorted p 0.01, 0.02, 0.04 with m = 3: 0.03, 0.04, max(0.04, 0.04) = 0.04
    assert np.allclose(holm(np.array([0.04, 0.01, 0.02])), [0.04, 0.03, 0.04])


def test_r2_matches_numpy_correlation_for_one_regressor():
    rng = np.random.default_rng(0)
    x = rng.normal(size=200)
    y = 2 * x + rng.normal(size=200)
    X = np.column_stack([np.ones(200), x])
    assert r2(y, X) == pytest.approx(np.corrcoef(x, y)[0, 1] ** 2)


def test_design_has_one_column_per_non_base_category():
    s = salaried(load())
    X = design(s, {"level", "mode", "region"}, top_skills(s, 20))
    assert "const" in X.columns
    assert "level: junior" not in X.columns and "work mode: Hybrid" not in X.columns
    assert len([c for c in X.columns if c.startswith("skill: ")]) == 12


def test_fill_refuses_unknown_and_leftover_placeholders():
    assert reproduce.fill("a {{x}} b {{table:t}}", {"x": 1}, {"t": "| t |"}) == "a 1 b | t |"
    with pytest.raises(KeyError):
        reproduce.fill("{{missing}}", {}, {})


def test_paper_uses_only_numbers_the_analysis_writes():
    numbers = json.loads((ROOT / "results" / "numbers.json").read_text(encoding="utf-8"))
    tables = {p.stem: p.read_text(encoding="utf-8") for p in (ROOT / "results" / "tables").glob("*.md")}
    text = reproduce.fill((ROOT / "paper" / "paper.md").read_text(encoding="utf-8"), numbers, tables)
    assert "{{" not in text
