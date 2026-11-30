from pathlib import Path

import matplotlib as mpl
import yaml


def load_style(path="style_guide.yaml"):
    with open(path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def apply_style(style):
    """Push the style guide into matplotlib's global settings."""
    t, c = style["type"], style["canvas"]
    mpl.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": t["family"],
        "font.size": t["label_size"],
        "axes.titlesize": t["title_size"],
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "axes.labelsize": t["label_size"],
        "axes.labelcolor": t["text_color"],
        "axes.edgecolor": t["muted_color"],
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": style["palette"]["grid"],
        "grid.linewidth": 0.8,
        "xtick.labelsize": t["tick_size"],
        "ytick.labelsize": t["tick_size"],
        "xtick.color": t["muted_color"],
        "ytick.color": t["muted_color"],
        "text.color": t["text_color"],
        "legend.frameon": False,
        "legend.fontsize": t["tick_size"],
        "figure.facecolor": c["background"],
        "axes.facecolor": c["background"],
        "savefig.facecolor": c["background"],
        "svg.fonttype": "none",
        "svg.hashsalt": "figkit",  # stable element ids, so rebuilt SVGs are identical  # keep text as editable text in SVG (for Figma touch-ups)
    })
