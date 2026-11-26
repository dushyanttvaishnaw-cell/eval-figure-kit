import json
from pathlib import Path

import pandas as pd

from figkit.build import build_all

ROOT = Path(__file__).resolve().parents[1]


def test_build_writes_all_outputs(tmp_path):
    records, issues = build_all(ROOT / "figures.yaml", out_dir=tmp_path)
    assert len(records) == 4
    assert not [i for i in issues if i.level == "error"]
    for r in records:
        assert (tmp_path / "figures" / f"{r['id']}.svg").exists()
        assert (tmp_path / "figures" / f"{r['id']}.png").exists()
    assert (tmp_path / "captions.md").exists()


def test_plotted_values_match_source(tmp_path):
    build_all(ROOT / "figures.yaml", out_dir=tmp_path)
    rec = json.loads((tmp_path / "figure_data" / "benchmark_accuracy.json").read_text())
    src = pd.read_csv(ROOT / "data" / "benchmark_scores.csv")
    for p in rec["plotted"]:
        row = src[(src.model == p["model"]) & (src.benchmark == p["benchmark"])].iloc[0]
        assert p["score_pct"] == row.score_pct


def test_broken_examples_are_caught(tmp_path):
    _, issues = build_all(ROOT / "examples" / "broken_figures.yaml", out_dir=tmp_path)
    found = {(i.figure, i.check) for i in issues}
    assert ("missing_units_and_caption", "units") in found
    assert ("missing_units_and_caption", "caption") in found
    assert ("wrong_column_name", "columns") in found
