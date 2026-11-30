"""Build every figure listed in a figures.yaml file.

    python -m figkit.build figures.yaml

Writes, for each figure: SVG + PNG, the plotted values as JSON (for review),
then captions.md and lint_report.md for the whole set.
"""
import argparse
import json
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd
import yaml

from .charts import CHARTS
from .checks import check_colors, check_data, check_spec
from .style import apply_style, load_style


def _colors_for(spec, df, style):
    if spec["type"] in ("bar_ci", "line", "scatter"):
        n = df[spec["series"]].nunique()
        return style["palette"]["categorical"][:n]
    if spec["type"] == "dumbbell":
        return [style["palette"]["neutral"], style["palette"]["categorical"][0]]
    return []


def build_figure(spec, number, style, root, out):
    df = pd.read_csv(root / spec["data"])
    issues = check_spec(spec, style) + check_data(spec, df)
    if any(i.level == "error" and i.check in ("columns",) for i in issues):
        return None, issues
    issues += check_colors(spec, style, _colors_for(spec, df, style))

    c = style["canvas"]
    fig, ax = plt.subplots(figsize=(spec.get("width_in", c["width_in"]), spec.get("height_in", c["height_in"])))
    plotted = CHARTS[spec["type"]](ax, df, spec, style)
    ax.set_title(spec.get("title", ""), pad={"bar_ci": 46, "scatter": 46, "dumbbell": 30}.get(spec["type"], 12))
    if spec["type"] != "heatmap":
        ax.set_xlabel(spec.get("x_label", ""))
        ax.set_ylabel(spec.get("y_label", ""))
    if spec.get("source"):
        fig.text(0.01, 0.01, f"Source: {spec['source']}", fontsize=style["type"]["note_size"],
                 color=style["type"]["muted_color"], ha="left", va="bottom")
    fig.tight_layout(rect=(0, 0.04, 1, 1))
    # no timestamps in the files, so rebuilding unchanged figures changes nothing
    fig.savefig(out / "figures" / f"{spec['id']}.svg", dpi=c["dpi"], metadata={"Date": None})
    fig.savefig(out / "figures" / f"{spec['id']}.png", dpi=c["dpi"], metadata={"Software": None})
    plt.close(fig)

    caption = f"{style['rules']['caption_prefix']} {number}. {spec.get('caption', '').strip()}"
    record = {"id": spec["id"], "type": spec["type"], "number": number, "title": spec.get("title"), "caption": caption,
              "x_label": spec.get("x_label"), "y_label": spec.get("y_label") or spec.get("colorbar_label"),
              "source_file": spec["data"], "plotted": plotted}
    (out / "figure_data" / f"{spec['id']}.json").write_text(json.dumps(record, indent=2), encoding="utf-8")
    return record, issues


def build_all(spec_path="figures.yaml", style_path=None, out_dir="output"):
    spec_path = Path(spec_path)
    root = spec_path.parent
    cfg = yaml.safe_load(spec_path.read_text(encoding="utf-8"))
    style = load_style(style_path or root / cfg.get("style_guide", "style_guide.yaml"))
    apply_style(style)
    out = root / out_dir
    for sub in ("figures", "figure_data"):
        (out / sub).mkdir(parents=True, exist_ok=True)

    records, issues = [], []
    for n, spec in enumerate(cfg["figures"], start=1):
        rec, iss = build_figure(spec, n, style, root, out)
        issues += iss
        if rec:
            records.append(rec)

    cap = ["# Figure captions", ""]
    for r in records:
        cap += [f"![{r['title']}](figures/{r['id']}.svg)", "", r["caption"], ""]
    (out / "captions.md").write_text("\n".join(cap), encoding="utf-8")

    errors = [i for i in issues if i.level == "error"]
    rep = ["# Figure check report", "",
           f"{len(records)} figure(s) built, {len(errors)} error(s), {len(issues) - len(errors)} warning(s).", ""]
    if issues:
        rep += ["| Figure | Level | Check | What to fix |", "|---|---|---|---|"]
        rep += [f"| {i.figure} | {i.level} | {i.check} | {i.message} |" for i in issues]
    else:
        rep.append("All checks passed: titles, units, captions, source notes, data ranges, palette, contrast and color-blind safety.")
    (out / "lint_report.md").write_text("\n".join(rep) + "\n", encoding="utf-8")
    return records, issues


def main(argv=None):
    p = argparse.ArgumentParser(description="Build and check report figures.")
    p.add_argument("spec", nargs="?", default="figures.yaml")
    p.add_argument("--out", default="output")
    p.add_argument("--strict", action="store_true", help="exit with code 1 if any check fails (for CI)")
    a = p.parse_args(argv)
    records, issues = build_all(a.spec, out_dir=a.out)
    errors = [i for i in issues if i.level == "error"]
    print(f"Built {len(records)} figure(s). {len(errors)} error(s), {len(issues) - len(errors)} warning(s).")
    for i in issues:
        print(f"  [{i.level}] {i.figure}: {i.message}")
    return 1 if (a.strict and errors) else 0


if __name__ == "__main__":
    sys.exit(main())
