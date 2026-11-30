import json
from pathlib import Path

import pandas as pd

from figkit.build import build_all

ROOT = Path(__file__).resolve().parents[1]


def test_build_writes_all_outputs(tmp_path):
    records, issues = build_all(ROOT / "figures.yaml", out_dir=tmp_path)
    assert len(records) == 5
    assert not [i for i in issues if i.level == "error"]
    for r in records:
        assert (tmp_path / "figures" / f"{r['id']}.svg").exists()
        assert (tmp_path / "figures" / f"{r['id']}.png").exists()
    assert (tmp_path / "captions.md").exists()


def test_plotted_values_match_source(tmp_path):
    build_all(ROOT / "figures.yaml", out_dir=tmp_path)
    rec = json.loads((tmp_path / "figure_data" / "fig1_scores_with_ci.json").read_text())
    src = pd.read_csv(ROOT / "data" / "figures" / "fig1_scores_with_ci.csv")
    for p in rec["plotted"]:
        row = src[(src.model == p["model"]) & (src.benchmark == p["benchmark"])].iloc[0]
        assert p["score_pct"] == row.score_pct


def test_broken_examples_are_caught(tmp_path):
    _, issues = build_all(ROOT / "examples" / "broken_figures.yaml", out_dir=tmp_path)
    found = {(i.figure, i.check) for i in issues}
    assert ("missing_units_and_caption", "units") in found
    assert ("missing_units_and_caption", "caption") in found
    assert ("wrong_column_name", "columns") in found


def test_figure_data_traces_back_to_epoch():
    """Every Figure 1 score equals Epoch AI's score for that model, times 100."""
    fig = pd.read_csv(ROOT / "data" / "figures" / "fig1_scores_with_ci.csv")
    files = {"GPQA Diamond": "gpqa_diamond", "MATH Level 5": "math_level_5", "OTIS Mock AIME": "otis_mock_aime_2024_2025"}
    for _, r in fig.iterrows():
        src = pd.read_csv(ROOT / "data" / "epoch" / f"{files[r.benchmark]}.csv").set_index("model_version")
        assert round(100 * src.loc[r.model_version, "score"], 1) == r.score_pct


def test_frontier_never_goes_down():
    df = pd.read_csv(ROOT / "data" / "figures" / "fig2_frontier_over_time.csv")
    for _, g in df.groupby("organization"):
        assert g.sort_values("release_year").best_score_pct.is_monotonic_increasing
