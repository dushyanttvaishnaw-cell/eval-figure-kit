"""Checks run on every figure before it is released. Each returns a list of Issues."""
import re
from dataclasses import dataclass

from .color import contrast_ratio, min_pairwise_delta_e

UNIT_PATTERN = re.compile(r"\(([^)]+)\)")


@dataclass
class Issue:
    figure: str
    level: str  # "error" blocks release, "warning" needs a look
    check: str
    message: str


def _req(spec, key):
    return spec.get(key) not in (None, "")


def check_spec(spec, style):
    fid, rules, out = spec["id"], style["rules"], []
    if not _req(spec, "title"):
        out.append(Issue(fid, "error", "title", "Figure has no title."))
    elif len(spec["title"]) > rules["max_title_chars"]:
        out.append(Issue(fid, "warning", "title", f"Title is {len(spec['title'])} characters; limit is {rules['max_title_chars']}."))
    if not _req(spec, "caption"):
        out.append(Issue(fid, "error", "caption", "Figure has no caption."))
    if not _req(spec, "source"):
        out.append(Issue(fid, "warning", "source", "No source note (where the data came from)."))
    labels = {"x_label": spec.get("x_label"), "y_label": spec.get("y_label")}
    if spec["type"] == "heatmap":
        labels = {"colorbar_label": spec.get("colorbar_label")}
    for key, text in labels.items():
        if not text:
            out.append(Issue(fid, "error", "axis_label", f"Missing {key}."))
        elif rules["require_units_in_axis_labels"] and not UNIT_PATTERN.search(text) and key != "x_label_categorical":
            if not spec.get(f"{key}_no_unit"):
                out.append(Issue(fid, "error", "units", f"{key} '{text}' has no unit in parentheses, e.g. 'Accuracy (%)'."))
    return out


def check_data(spec, df):
    fid, out = spec["id"], []
    cols = [spec.get(k) for k in ("x", "y", "series", "ci_low", "ci_high", "row", "col", "value", "category", "start", "end")]
    cols = [c for c in cols if c]
    missing = [c for c in cols if c not in df.columns]
    if missing:
        return [Issue(fid, "error", "columns", f"Columns not found in {spec['data']}: {', '.join(missing)}.")]
    nulls = df[cols].isna().sum()
    for c, n in nulls[nulls > 0].items():
        out.append(Issue(fid, "error", "missing_values", f"{n} empty value(s) in column '{c}'."))
    for c in cols:
        if c.endswith("_pct"):
            bad = df[(df[c] < 0) | (df[c] > 100)]
            if len(bad):
                out.append(Issue(fid, "error", "range", f"'{c}' has {len(bad)} value(s) outside 0-100."))
    if spec["type"] == "bar_ci":
        y, lo, hi = spec["y"], spec["ci_low"], spec["ci_high"]
        bad = df[(df[lo] > df[y]) | (df[hi] < df[y])]
        if len(bad):
            out.append(Issue(fid, "error", "interval", f"{len(bad)} row(s) where the estimate is outside its confidence interval."))
    keys = [spec[k] for k in ("x", "series", "row", "col", "category") if spec.get(k)]
    if keys and spec["type"] not in ("line", "scatter") and df.duplicated(subset=keys).any():
        out.append(Issue(fid, "error", "duplicates", f"Duplicate rows for the same {' + '.join(keys)}."))
    return out


def check_colors(spec, style, used):
    fid, rules, out = spec["id"], style["rules"], []
    bg = style["canvas"]["background"]
    allowed = set(c.upper() for c in style["palette"]["categorical"] + [style["palette"]["neutral"]])
    for c in used:
        if c.upper() not in allowed:
            out.append(Issue(fid, "error", "palette", f"Color {c} is not in the style guide palette."))
        cr = contrast_ratio(c, bg)
        if cr < rules["min_contrast_vs_background"] and c.upper() != style["palette"]["neutral"].upper():
            out.append(Issue(fid, "error", "contrast", f"{c} has {cr:.2f}:1 contrast on the background; needs {rules['min_contrast_vs_background']}:1."))
    if len(used) > 1:
        d, cond, pair = min_pairwise_delta_e(used)
        if d < rules["min_cvd_delta_e"]:
            out.append(Issue(fid, "warning", "color_blind",
                             f"{pair[0]} and {pair[1]} are hard to tell apart under {cond} (Delta E {d:.1f})."))
    return out
