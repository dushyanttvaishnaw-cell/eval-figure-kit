# eval-figure-kit

**Report-ready charts of real AI benchmark results, built from one style guide and checked before they ship.**

eval-figure-kit turns data files into publication-quality figures for long technical reports, such as AI model evaluation write-ups. Every chart follows one style guide, and every figure is checked for titles, units, captions, sources, data errors, and color accessibility before it is released.

The example figures use **real benchmark results from [Epoch AI](https://epoch.ai/benchmarks)** for hundreds of AI models.

![GPQA Diamond best score over time by company](output/figures/fig2_frontier_over_time.png)

---

## Table of contents

- [What it does](#what-it-does)
- [The figures](#the-figures)
- [Data](#data)
- [How it works](#how-it-works)
- [Quick start](#quick-start)
- [Figure checks](#figure-checks)
- [Color accessibility](#color-accessibility)
- [Adding a figure](#adding-a-figure)
- [Project structure](#project-structure)
- [Credits and license](#credits-and-license)

---

## What it does

- **One style guide for every chart.** Colors, fonts, sizes and rules live in [`style_guide.yaml`](style_guide.yaml). Change a value once and every figure updates.
- **Figures are described, not hand-styled.** Each figure is a short entry in [`figures.yaml`](figures.yaml): data file, chart type, columns, title, axis labels, caption, source.
- **Every figure is checked before release.** The build fails on missing titles, captions or units, wrong column names, empty values, percentages outside 0 to 100, estimates outside their confidence intervals, duplicate rows, off-palette colors, low contrast, and colors that color-blind readers can't tell apart.
- **Traceable numbers.** Each figure exports the exact values it plotted (`output/figure_data/*.json`), and every chart CSV is built from Epoch AI's files by one script, so any number can be traced back to its source.
- **Editable output.** Each figure is saved as SVG (text stays editable, e.g. in Figma) and PNG.

## The figures

| # | Figure | Chart type | Finding |
|---|---|---|---|
| 1 | ![](output/figures/fig1_scores_with_ci.png) | Grouped bars with 95% intervals | GPT-5 (high) scores highest of five 2025 reasoning models on GPQA Diamond, MATH Level 5 and OTIS Mock AIME. Four of the five score above 96% on MATH Level 5, so that test barely separates them. |
| 2 | ![](output/figures/fig2_frontier_over_time.png) | Step lines, labeled at the ends | Best GPQA Diamond score to date for five major AI companies, January 2024 to November 2026. All five ended 2026 between 93.2% and 96.8%. |
| 3 | ![](output/figures/fig3_compute_vs_score.png) | Scatter, log scale | At the same training compute, newer models score higher on GPQA Diamond (82 models with compute estimates). |
| 4 | ![](output/figures/fig4_best_by_org_year.png) | Annotated heatmap | Every company's best GPQA Diamond score rose each year from 2024 to 2026. |
| 5 | ![](output/figures/fig5_reasoning_effort.png) | Dumbbell (low vs. high) | Running the same model at its highest reasoning setting instead of its lowest raised OTIS Mock AIME scores by 14 to 62 points. |

Full captions are in [`output/captions.md`](output/captions.md).

## Data

| | |
|---|---|
| **Source** | Epoch AI, [Capabilities & benchmarking](https://epoch.ai/benchmarks) |
| **Download** | https://epoch.ai/data/benchmark_data.zip |
| **Snapshot date** | November 29, 2026 |
| **Benchmarks** | GPQA Diamond (344 results), OTIS Mock AIME (322), MATH Level 5 (108), SWE-bench Verified (35) |
| **License** | CC BY 4.0 (credit Epoch AI) |

The trimmed snapshot is in [`data/epoch/`](data/epoch/), described in [`data/epoch/SOURCE.md`](data/epoch/SOURCE.md). To pull fresh data:

```bash
python scripts/fetch_epoch_data.py      # download Epoch AI's latest benchmark files
python scripts/prepare_figure_data.py   # rebuild one CSV per figure
python -m figkit figures.yaml           # rebuild and check every figure
```

After a refresh, re-read the titles and captions: they state findings from the November 2026 snapshot.

## How it works

```
data/epoch/*.csv                 Epoch AI's benchmark results (trimmed snapshot)
        |
        |  scripts/prepare_figure_data.py
        v
data/figures/*.csv               one tidy CSV per figure
        |
        |  python -m figkit figures.yaml   (styles from style_guide.yaml)
        v
output/figures/*.svg, *.png      final figures
output/figure_data/*.json        exact values plotted, for review
output/captions.md               numbered captions
output/lint_report.md            what passed and what to fix
```

## Quick start

```bash
git clone https://github.com/dushyanttvaishnaw-cell/eval-figure-kit.git
cd eval-figure-kit
pip install -r requirements.txt

python -m figkit figures.yaml            # build all figures into output/
python -m figkit figures.yaml --strict   # exit with an error if any check fails (used in CI)
pytest -q                                # 16 tests
```

## Figure checks

| Check | What it catches |
|---|---|
| Title | Missing, or longer than the style guide allows |
| Axis labels | Missing, or no unit in parentheses (e.g. `Accuracy (%)`) |
| Caption and source | Missing caption, missing source note |
| Columns | Column names that are not in the data file |
| Values | Empty cells, percentages outside 0 to 100, duplicate rows |
| Intervals | An estimate that falls outside its own confidence interval |
| Colors | Off-palette colors, contrast below 3:1, colors too similar for color-blind readers |

[`examples/broken_figures.yaml`](examples/broken_figures.yaml) shows the checks catching mistakes:

```
$ python -m figkit examples/broken_figures.yaml --out output_broken
Built 1 figure(s). 3 error(s), 1 warning(s).
  [error] missing_units_and_caption: Figure has no caption.
  [warning] missing_units_and_caption: No source note (where the data came from).
  [error] missing_units_and_caption: y_label 'Accuracy' has no unit in parentheses, e.g. 'Accuracy (%)'.
  [error] wrong_column_name: Columns not found in ../data/figures/fig2_frontier_over_time.csv: release_date_decimal.
```

## Color accessibility

The palette was chosen with the checks in [`figkit/color.py`](figkit/color.py):

- Every series color has at least **3:1 contrast** on white (WCAG 2.1 non-text contrast).
- Every pair of colors stays at least **Delta E 12** apart under simulated **protanopia, deuteranopia and tritanopia** (Machado et al. 2009 matrices, CIELAB distance). The worst pair in the current palette is about 18.6.
- Heatmap labels switch between dark and white text, whichever has more contrast on that cell.

## Adding a figure

1. Add a function to [`scripts/prepare_figure_data.py`](scripts/prepare_figure_data.py) that writes the figure's CSV.
2. Add an entry to [`figures.yaml`](figures.yaml):

```yaml
- id: my_figure
  type: bar_ci            # bar_ci, line, scatter, heatmap or dumbbell
  data: data/figures/my_figure.csv
  x: benchmark
  y: score_pct
  series: model
  ci_low: ci_low_pct
  ci_high: ci_high_pct
  title: One-sentence takeaway
  x_label: Benchmark (Epoch AI run)
  y_label: Accuracy (%)
  caption: What is plotted, how intervals were computed, and the main finding.
  source: Epoch AI, Capabilities & benchmarking (CC BY 4.0)
```

3. Run `python -m figkit figures.yaml --strict`.

## Project structure

```
figkit/
  style.py       loads style_guide.yaml into matplotlib
  charts.py      chart templates: bar_ci, line, scatter, heatmap, dumbbell
  checks.py      title, label, caption, data and color checks
  color.py       contrast ratio, color-blind simulation, Delta E
  build.py       command line tool: build, export, captions, report
scripts/
  fetch_epoch_data.py      downloads fresh data from Epoch AI
  prepare_figure_data.py   builds one CSV per figure
data/epoch/      Epoch AI snapshot + SOURCE.md
data/figures/    per-figure CSVs
examples/        a deliberately broken figure list
tests/           pytest suite
.github/workflows/figures.yml   runs tests + strict build on every push
```

## Credits and license

- **Data:** Epoch AI, "Capabilities & benchmarking", https://epoch.ai/benchmarks, CC BY 4.0.
- **Code:** MIT License. See [LICENSE](LICENSE).

Companion projects: [Figure-Review-Tracker](https://github.com/dushyanttvaishnaw-cell/Figure-Review-Tracker) checks these figures against the source data, and [eval-report-d3](https://github.com/dushyanttvaishnaw-cell/Uncertainty-in-R) shows them as an interactive report.
