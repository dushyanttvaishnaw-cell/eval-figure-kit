"""Chart templates. Each one draws on a matplotlib Axes and returns the exact
values it plotted, so a reviewer can check the figure against the source data."""
import matplotlib.colors as mcolors
import numpy as np

from .color import best_text_color


def _series_colors(style, n):
    pal = style["palette"]["categorical"]
    if n > len(pal):
        raise ValueError(f"{n} series but the palette only has {len(pal)} colors; split the figure or group series.")
    return pal[:n]


def bar_ci(ax, df, spec, style):
    """Grouped bars with confidence-interval error bars."""
    x, y, s = spec["x"], spec["y"], spec["series"]
    lo, hi = spec["ci_low"], spec["ci_high"]
    cats = list(dict.fromkeys(df[x]))
    series = list(dict.fromkeys(df[s]))
    colors = _series_colors(style, len(series))
    width = 0.8 / len(series)
    plotted = []
    for i, (name, color) in enumerate(zip(series, colors)):
        sub = df[df[s] == name].set_index(x).loc[cats]
        pos = np.arange(len(cats)) + (i - (len(series) - 1) / 2) * width
        vals = sub[y].to_numpy()
        err = np.vstack([vals - sub[lo].to_numpy(), sub[hi].to_numpy() - vals])
        ax.bar(pos, vals, width * 0.92, color=color, label=name, zorder=2)
        ax.errorbar(pos, vals, yerr=err, fmt="none", ecolor=style["type"]["text_color"],
                    elinewidth=0.9, capsize=2, zorder=3)
        for c, v, l, h in zip(cats, vals, sub[lo], sub[hi]):
            plotted.append({x: c, s: name, y: float(v), lo: float(l), hi: float(h)})
    ax.set_xticks(np.arange(len(cats)), cats)
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, spec.get("y_max", 100))
    ax.legend(ncols=min(len(series), 3), loc="lower left", bbox_to_anchor=(0, 1.0), borderaxespad=0.2)
    return plotted


def line(ax, df, spec, style):
    """Lines (optionally as steps) with direct labels at the line ends instead of a legend box."""
    x, y, s = spec["x"], spec["y"], spec["series"]
    series = list(dict.fromkeys(df[s]))
    colors = _series_colors(style, len(series))
    plotted, ends = [], []
    for name, color in zip(series, colors):
        sub = df[df[s] == name].sort_values(x)
        xs, ys = sub[x].to_numpy(), sub[y].to_numpy()
        if spec.get("step"):
            ax.step(xs, ys, where="post", color=color, linewidth=2, zorder=3)
            ax.plot(xs, ys, "o", color=color, markersize=3.2, zorder=4)
        else:
            ax.plot(xs, ys, color=color, marker="o", markersize=4.5, linewidth=2, zorder=3)
        ends.append([float(ys[-1]), name, color, float(xs[-1])])
        plotted += [{x: float(a), s: name, y: float(b)} for a, b in zip(xs, ys)]
    if spec.get("log_x"):
        ax.set_xscale("log")
    if spec.get("x_ticks"):
        ax.set_xticks(spec["x_ticks"], [str(v) for v in spec["x_ticks"]])
    ax.set_ylim(spec.get("y_min", 0), spec.get("y_max", 100))
    for ref in spec.get("reference_lines", []):
        _reference_line(ax, ref, style)
    ax.margins(x=0.02)
    left = spec.get("x_min", ax.get_xlim()[0])
    ax.set_xlim(left, ax.get_xlim()[1] + (ax.get_xlim()[1] - left) * 0.16)
    _place_end_labels(ax, ends, style)
    return plotted


def _reference_line(ax, ref, style):
    """A labeled horizontal line, e.g. the random-guessing baseline."""
    ax.axhline(ref["y"], color=style["palette"]["neutral"], linestyle="--", linewidth=1, zorder=1)
    ax.annotate(ref["label"], (0, ref["y"]), xycoords=("axes fraction", "data"), xytext=(4, 4),
                textcoords="offset points", color=style["type"]["muted_color"], fontsize=style["type"]["note_size"])


def scatter(ax, df, spec, style):
    """Points colored by a category, with optional log-scale x and labels for named points."""
    x, y, s = spec["x"], spec["y"], spec["series"]
    series = sorted(df[s].astype(str).unique()) if spec.get("sort_series") else list(dict.fromkeys(df[s].astype(str)))
    colors = _series_colors(style, len(series))
    plotted = []
    for name, color in zip(series, colors):
        sub = df[df[s].astype(str) == name]
        ax.scatter(sub[x], sub[y], s=26, color=color, alpha=0.9, edgecolor="white", linewidth=0.5, label=name, zorder=3)
        ids = sub[spec["id_column"]] if spec.get("id_column") else [None] * len(sub)
        for a, b, i in zip(sub[x], sub[y], ids):
            rec = {x: float(a), s: name, y: float(b)}
            if i is not None:
                rec[spec["id_column"]] = i
            plotted.append(rec)
    lab = spec.get("label_points")
    if lab:
        for _, r in df[df[lab["column"]].isin(lab["values"])].iterrows():
            ax.annotate(r[lab["column"]], (r[x], r[y]), xytext=(5, 4), textcoords="offset points",
                        fontsize=style["type"]["note_size"], color=style["type"]["text_color"])
    if spec.get("log_x"):
        ax.set_xscale("log")
    ax.set_ylim(spec.get("y_min", 0), spec.get("y_max", 100))
    for ref in spec.get("reference_lines", []):
        _reference_line(ax, ref, style)
    ax.legend(ncols=len(series), loc="lower left", bbox_to_anchor=(0, 1.0), borderaxespad=0.2,
              title=spec.get("legend_title"), title_fontsize=style["type"]["tick_size"], alignment="left")
    return plotted


def _place_end_labels(ax, ends, style, min_gap_pt=None):
    """Direct labels at line ends, nudged apart vertically so they never overlap."""
    size = style["type"]["tick_size"]
    min_gap_pt = min_gap_pt or size * 1.35
    lo, hi = ax.get_ylim()
    ax_h_pt = ax.get_position().height * ax.figure.get_figheight() * 72
    to_pt = ax_h_pt / (hi - lo)
    # stack labels downward from the highest line end so they stay inside the plot
    ends.sort(key=lambda e: e[0], reverse=True)
    placed = []
    for yv, *_ in ends:
        p = (yv - lo) * to_pt
        if placed and placed[-1] - p < min_gap_pt:
            p = placed[-1] - min_gap_pt
        placed.append(p)
    for (yv, name, color, xv), p in zip(ends, placed):
        ax.annotate(name, (xv, yv), xytext=(8, p - (yv - lo) * to_pt), textcoords="offset points",
                    va="center", color=color, fontweight="bold", fontsize=size)


def heatmap(ax, df, spec, style):
    """Annotated heatmap on the style guide's sequential ramp; label color adapts to the cell."""
    r, c, v = spec["row"], spec["col"], spec["value"]
    table = df.pivot(index=r, columns=c, values=v)
    table = table.loc[list(dict.fromkeys(df[r])), list(dict.fromkeys(df[c]))]
    cmap = mcolors.LinearSegmentedColormap.from_list("seq", style["palette"]["sequential"])
    vmin, vmax = spec.get("vmin", float(table.min().min())), spec.get("vmax", float(table.max().max()))
    norm = mcolors.Normalize(vmin, vmax)
    im = ax.imshow(table.to_numpy(), cmap=cmap, norm=norm, aspect="auto")
    dec = style["rules"]["decimals"]["percent"]
    plotted = []
    for i, row in enumerate(table.index):
        for j, col in enumerate(table.columns):
            val = float(table.iloc[i, j])
            fill = mcolors.to_hex(cmap(norm(val)))
            ax.text(j, i, f"{val:.{dec}f}", ha="center", va="center",
                    color=best_text_color(fill), fontsize=style["type"]["tick_size"])
            plotted.append({r: row, c: col, v: val})
    ax.set_xticks(range(len(table.columns)), table.columns)
    ax.set_yticks(range(len(table.index)), table.index)
    ax.tick_params(length=0)
    ax.grid(False)
    for sp in ax.spines.values():
        sp.set_visible(False)
    cb = ax.figure.colorbar(im, ax=ax, fraction=0.04, pad=0.02)
    cb.set_label(spec["colorbar_label"])
    cb.outline.set_visible(False)
    return plotted


def dumbbell(ax, df, spec, style):
    """Before/after comparison: one row per item, a dot for each state joined by a line."""
    cat, a, b = spec["category"], spec["start"], spec["end"]
    ca, cb = style["palette"]["neutral"], style["palette"]["categorical"][0]
    d = df.iloc[::-1].reset_index(drop=True)
    ys = np.arange(len(d))
    ax.hlines(ys, d[b], d[a], color=style["palette"]["grid"], linewidth=3, zorder=1)
    ax.scatter(d[a], ys, color=ca, s=46, zorder=2, label=spec.get("start_label", a))
    ax.scatter(d[b], ys, color=cb, s=46, zorder=3, label=spec.get("end_label", b))
    ax.set_yticks(ys, d[cat])
    ax.grid(axis="y", visible=False)
    ax.set_xlim(spec.get("x_min", 0), spec.get("x_max", 100) * 1.02)
    ax.set_xticks([v for v in ax.get_xticks() if v <= spec.get("x_max", 100)])
    ax.legend(ncols=2, loc="lower left", bbox_to_anchor=(0, 1.0), borderaxespad=0.2)
    return [{cat: k, a: float(p), b: float(q)} for k, p, q in zip(df[cat], df[a], df[b])]


CHARTS = {"bar_ci": bar_ci, "line": line, "scatter": scatter, "heatmap": heatmap, "dumbbell": dumbbell}
