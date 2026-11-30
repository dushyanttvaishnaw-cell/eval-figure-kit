"""Turn the Epoch AI benchmark files in data/epoch/ into one tidy CSV per figure.

    python scripts/prepare_figure_data.py

Every number in data/figures/ comes from data/epoch/ through the steps below,
so a reviewer can trace any value on a chart back to Epoch's file.
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC, OUT = ROOT / "data" / "epoch", ROOT / "data" / "figures"
EFFORT = ["none", "minimal", "low", "medium", "high", "xhigh", "max"]

# Readable names for the models shown in Figure 1 (Epoch's model_version -> label).
FIG1_MODELS = {
    "gpt-5-2025-08-07_high": "GPT-5 (high)",
    "claude-sonnet-4-5-20250929_32K": "Claude Sonnet 4.5 (32K)",
    "qwen3-max-2025-09-23": "Qwen3-Max",
    "DeepSeek-R1-0528": "DeepSeek-R1 (May 2025)",
    "grok-3-mini-beta_high": "Grok 3 Mini (high)",
}
BENCHMARKS = {"gpqa_diamond": "GPQA Diamond", "math_level_5": "MATH Level 5", "otis_mock_aime_2024_2025": "OTIS Mock AIME"}
FIG2_ORGS = ["OpenAI", "Google DeepMind", "Anthropic", "Alibaba", "DeepSeek"]
FIG4_ORGS = ["OpenAI", "Google DeepMind", "Anthropic", "xAI", "Alibaba", "DeepSeek", "Meta AI"]


def load(name):
    df = pd.read_csv(SRC / f"{name}.csv")
    df["release_date"] = pd.to_datetime(df["release_date"], errors="coerce")
    return df


def pct(x):
    return (100 * x).round(1) if hasattr(x, "round") else round(100 * float(x), 1)


def fig1_scores_with_ci():
    rows = []
    for key, label in BENCHMARKS.items():
        df = load(key).set_index("model_version")
        for mv, name in FIG1_MODELS.items():
            r = df.loc[mv]
            half = 1.96 * r["stderr"]
            rows.append({"model": name, "benchmark": label, "score_pct": pct(r["score"]),
                         "ci_low_pct": pct(max(r["score"] - half, 0)), "ci_high_pct": pct(min(r["score"] + half, 1)),
                         "model_version": mv})
    return pd.DataFrame(rows)


def fig2_frontier_over_time(start="2024-01-01"):
    """Each company's best score among ALL models it had released by each date.

    The running best is computed over the full history, then shown from `start`
    onward. The first point of each line carries in the best score from before `start`.
    """
    g = load("gpqa_diamond").dropna(subset=["release_date"])
    g = g[g["organization"].isin(FIG2_ORGS)]
    t0 = pd.Timestamp(start)
    rows = []
    for org in FIG2_ORGS:
        s = g[g["organization"] == org].sort_values(["release_date", "score"])
        s = s.assign(best=s["score"].cummax())
        before = s[s["release_date"] < t0]
        if len(before):
            r = before.loc[before["score"].idxmax()]
            rows.append({"organization": org, "release_date": t0.date().isoformat(), "release_year": float(t0.year),
                         "best_score_pct": pct(r["score"]), "set_by": r["model_version"] + " (released before 2024)"})
        after = s[s["release_date"] >= t0]
        prev = before["score"].max() if len(before) else -1
        for _, r in after.iterrows():
            if r["best"] > prev:
                d = r["release_date"]
                rows.append({"organization": org, "release_date": d.date().isoformat(),
                             "release_year": round(d.year + (d.dayofyear - 1) / 365.25, 3),
                             "best_score_pct": pct(r["best"]), "set_by": r["model_version"]})
                prev = r["best"]
    # several reasoning settings of one model can share a release date: keep the best one per day
    return pd.DataFrame(rows).drop_duplicates(["organization", "release_date"], keep="last").reset_index(drop=True)


def fig3_compute_vs_score():
    g = load("gpqa_diamond").dropna(subset=["training_compute_flop", "release_date"])
    g = g[g["release_date"] >= "2023-01-01"]
    # one point per model: its best GPQA score across reasoning settings
    g["base_model"] = g["model_version"].str.replace(r"_(%s)$" % "|".join(EFFORT), "", regex=True)
    best = g.sort_values("score").groupby("base_model").tail(1)
    out = best.assign(release_year=best["release_date"].dt.year.astype(str), score_pct=pct(best["score"]))
    return out[["base_model", "organization", "release_year", "training_compute_flop", "score_pct"]].sort_values("training_compute_flop")


def fig4_best_by_org_year():
    g = load("gpqa_diamond").dropna(subset=["release_date"])
    g = g[g["organization"].isin(FIG4_ORGS) & (g["release_date"].dt.year >= 2024)]
    t = g.groupby([g["organization"], g["release_date"].dt.year.rename("year")])["score"].max().reset_index()
    t["year"] = t["year"].astype(str)
    full = pd.MultiIndex.from_product([FIG4_ORGS, sorted(t["year"].unique())], names=["organization", "year"]).to_frame(index=False)
    t = full.merge(t, how="left")
    t["best_score_pct"] = pct(t["score"])
    return t.drop(columns="score")


def fig5_reasoning_effort():
    a = load("otis_mock_aime_2024_2025")
    a["setting"] = a["model_version"].str.extract(r"_(%s)$" % "|".join(EFFORT))[0]
    a = a.dropna(subset=["setting"])
    a["base_model"] = a["model_version"].str.replace(r"_(%s)$" % "|".join(EFFORT), "", regex=True)
    a["rank"] = a["setting"].map({s: i for i, s in enumerate(EFFORT)})
    rows = []
    for base, s in a.groupby("base_model"):
        lo, hi = s.loc[s["rank"].idxmin()], s.loc[s["rank"].idxmax()]
        if lo["setting"] in ("none", "minimal") and hi["rank"] >= EFFORT.index("high"):
            rows.append({"model": base, "low_setting": lo["setting"], "high_setting": hi["setting"],
                         "low_effort_pct": pct(lo["score"]), "high_effort_pct": pct(hi["score"]),
                         "release_date": hi["release_date"].date().isoformat()})
    df = pd.DataFrame(rows).sort_values("release_date").tail(10)  # the 10 most recent models
    df["gain_pts"] = (df["high_effort_pct"] - df["low_effort_pct"]).round(1)
    return df.sort_values("gain_pts", ascending=False).reset_index(drop=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    for name, fn in [("fig1_scores_with_ci", fig1_scores_with_ci), ("fig2_frontier_over_time", fig2_frontier_over_time),
                     ("fig3_compute_vs_score", fig3_compute_vs_score), ("fig4_best_by_org_year", fig4_best_by_org_year),
                     ("fig5_reasoning_effort", fig5_reasoning_effort)]:
        df = fn()
        # fixed precision so the files are identical on every machine and pandas version
        df.to_csv(OUT / f"{name}.csv", index=False, float_format="%.10g")
        print(f"{name}: {len(df)} rows")
