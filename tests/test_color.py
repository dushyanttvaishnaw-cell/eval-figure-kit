import pytest

from figkit.color import best_text_color, contrast_ratio, delta_e, min_pairwise_delta_e
from pathlib import Path

from figkit.style import load_style


def test_contrast_black_white_is_21():
    assert contrast_ratio("#000000", "#FFFFFF") == pytest.approx(21.0, rel=1e-3)


def test_contrast_is_symmetric():
    assert contrast_ratio("#3B3B98", "#FFFFFF") == pytest.approx(contrast_ratio("#FFFFFF", "#3B3B98"))


def test_red_green_collapse_for_deuteranopia():
    # pure red vs a matched green look very different normally, much closer under deuteranopia
    assert delta_e("#D55E00", "#5E8C00", "deuteranopia") < delta_e("#D55E00", "#5E8C00")


def test_style_palette_meets_rules():
    style = load_style(Path(__file__).resolve().parents[1] / "style_guide.yaml")
    pal, rules = style["palette"]["categorical"], style["rules"]
    for c in pal:
        assert contrast_ratio(c, style["canvas"]["background"]) >= rules["min_contrast_vs_background"]
    d, _, _ = min_pairwise_delta_e(pal)
    assert d >= rules["min_cvd_delta_e"]


def test_best_text_color():
    assert best_text_color("#23235E") == "#FFFFFF"
    assert best_text_color("#EEF0FA") == "#1F2330"
