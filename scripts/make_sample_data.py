"""Generate the synthetic evaluation datasets used by the examples.

All numbers are synthetic (seeded random), created only to demonstrate the
charting workflow. They do not describe any real AI model.
"""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parents[1] / "data"
rng = np.random.default_rng(42)
MODELS = ["Model A", "Model B", "Model C", "Model D", "Model E"]


def benchmark_scores():
    base = {"Model A": 52, "Model B": 61, "Model C": 68, "Model D": 74, "Model E": 81}
    shift = {"Reasoning": 0, "Coding": -6, "Math": -10, "Reading": 7}
    n_items = {"Reasoning": 1200, "Coding": 450, "Math": 800, "Reading": 1500}
    rows = []
    for m in MODELS:
        for b, s in shift.items():
            p = np.clip((base[m] + s + rng.normal(0, 2.5)) / 100, 0.02, 0.98)
            n = n_items[b]
            half = 1.96 * np.sqrt(p * (1 - p) / n)
            rows.append({"model": m, "benchmark": b, "score_pct": round(p * 100, 1),
                         "ci_low_pct": round((p - half) * 100, 1),
                         "ci_high_pct": round((p + half) * 100, 1), "n_items": n})
    pd.DataFrame(rows).to_csv(OUT / "benchmark_scores.csv", index=False)


def scaling():
    rows = []
    for fam, (a, k) in {"Family X": (18, 9.5), "Family Y": (12, 10.5)}.items():
        for e in [20, 21, 22, 23, 24]:
            score = a + k * (e - 20) + rng.normal(0, 1.2)
            rows.append({"family": fam, "training_compute_flop": float(10 ** e),
                         "score_pct": round(min(score, 95), 1)})
    pd.DataFrame(rows).to_csv(OUT / "scaling.csv", index=False)


def refusal_heatmap():
    cats = ["Malware requests", "Fraud schemes", "Harassment", "Privacy violations", "Misinformation"]
    base = {"Model A": 71, "Model B": 78, "Model C": 84, "Model D": 90, "Model E": 95}
    rows = []
    for c_i, c in enumerate(cats):
        for m in MODELS:
            v = np.clip(base[m] - 4 * c_i + rng.normal(0, 3), 40, 99.5)
            rows.append({"category": c, "model": m, "refusal_rate_pct": round(v, 1)})
    pd.DataFrame(rows).to_csv(OUT / "refusal_rates.csv", index=False)


def mitigation():
    rows = []
    for m, before in zip(MODELS, [42, 35, 29, 22, 17]):
        b = before + rng.normal(0, 1.5)
        a = b * rng.uniform(0.35, 0.55)
        rows.append({"model": m, "before_pct": round(b, 1), "after_pct": round(a, 1)})
    pd.DataFrame(rows).to_csv(OUT / "jailbreak_mitigation.csv", index=False)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    benchmark_scores(); scaling(); refusal_heatmap(); mitigation()
    print("Wrote synthetic data to", OUT)
