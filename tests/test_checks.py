import pandas as pd

from figkit.checks import check_data, check_spec
from pathlib import Path

from figkit.style import load_style

STYLE = load_style(Path(__file__).resolve().parents[1] / "style_guide.yaml")
BASE = {"id": "f", "type": "bar_ci", "title": "T", "caption": "C.", "source": "S",
        "x_label": "Benchmark (suite)", "y_label": "Accuracy (%)", "data": "d.csv",
        "x": "b", "y": "score_pct", "series": "m", "ci_low": "lo_pct", "ci_high": "hi_pct"}


def checks(issues):
    return {i.check for i in issues}


def test_clean_spec_passes():
    assert check_spec(BASE, STYLE) == []


def test_missing_unit_is_flagged():
    assert "units" in checks(check_spec({**BASE, "y_label": "Accuracy"}, STYLE))


def test_missing_caption_is_flagged():
    assert "caption" in checks(check_spec({**BASE, "caption": ""}, STYLE))


def test_estimate_outside_interval_is_flagged():
    df = pd.DataFrame({"b": ["x"], "m": ["A"], "score_pct": [50], "lo_pct": [55], "hi_pct": [60]})
    assert "interval" in checks(check_data(BASE, df))


def test_percent_out_of_range_is_flagged():
    df = pd.DataFrame({"b": ["x"], "m": ["A"], "score_pct": [130], "lo_pct": [120], "hi_pct": [140]})
    assert "range" in checks(check_data(BASE, df))


def test_missing_column_is_flagged():
    df = pd.DataFrame({"b": ["x"], "score_pct": [50]})
    assert "columns" in checks(check_data(BASE, df))
