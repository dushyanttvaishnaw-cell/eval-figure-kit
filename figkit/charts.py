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
    ax.legend(ncols=min(len(series), 5), loc="lower left", bbox_to_anchor=(0, 1.0), borderaxespad=0.2)
    return plotted


def line(ax, df, spec, style):
    """Lines with markers and direct labels at the line ends (no separate legend box)."""
    x, y, s = spec["x"], spec["y"], spec["series"]
    series = list(dict.fromkeys(df[s]))
    colors = _series_colors(style, len(series))
    plotted = []
    ends = []
    for name, color in zip(series, colors):
        sub = df[df[s] == name].sort_values(x)
        ax.plot(sub[x], sub[y], color=color, marker="o", markersize=4.5, linewidth=2, zorder=3)
        last = sub.iloc[-1]
        ends.append([float(last[y]), name, color, float(last[x])])
        plotted += [{x: float(a), s: name, y: float(b)} for a, b in zip(sub[x], sub[y])]
    if spec.get("log_x"):
        ax.set_xscale("log")
    ax.set_ylim(0, spec.get("y_max", 100))
    ax.margins(x=0.14)
    _place_end_labels(ax, ends, style)
    return plotted


def _place_end_labels(ax, ends, style, min_gap_pt=None):
    """Direct labels at line ends, nudged apart vertically so they never overlap."""
    size = style["type"]["tick_size"]
    min_gap_pt = min_gap_pt or size * 1.35
    lo, hi = ax.get_ylim()
    ax_h_pt = ax.get_position().height * ax.figure.get_figheight() * 72
    to_pt = ax_h_pt / (hi - lo)
    ends.sort(key=lambda e: e[0])
    placed = []
    for yv, *_ in ends:
        p = (yv - lo) * to_pt
        if placed and p - placed[-1] < min_gap_pt:
            p = placed[-1] + min_gap_pt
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
    ax.set_xlim(0, spec.get("x_max", 100))
    ax.legend(ncols=2, loc="lower right")
    return [{cat: k, a: float(p), b: float(q)} for k, p, q in zip(df[cat], df[a], df[b])]


CHARTS = {"bar_ci": bar_ci, "line": line, "heatmap": heatmap, "dumbbell": dumbbell}
