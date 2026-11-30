"""Download the latest Epoch AI benchmark data and refresh data/epoch/.

    python scripts/fetch_epoch_data.py
    python scripts/prepare_figure_data.py
    python -m figkit figures.yaml

Keeps only the columns the figures use, rounded to 4 significant digits,
for the four benchmarks Epoch AI runs itself.
"""
import csv
import io
import urllib.request
import zipfile
from pathlib import Path

URL = "https://epoch.ai/data/benchmark_data.zip"
FILES = ["gpqa_diamond.csv", "math_level_5.csv", "otis_mock_aime_2024_2025.csv", "swe_bench_verified.csv"]
OUT = Path(__file__).resolve().parents[1] / "data" / "epoch"
COLUMNS = {"Model version": "model_version", "Best score (across scorers)": "score", "stderr": "stderr",
           "Release date": "release_date", "Organization": "organization", "Training compute (FLOP)": "training_compute_flop"}


def sig4(value):
    return "" if value == "" else format(float(value), ".4g")


def main():
    with urllib.request.urlopen(URL, timeout=60) as r:
        archive = zipfile.ZipFile(io.BytesIO(r.read()))
    OUT.mkdir(parents=True, exist_ok=True)
    for name in FILES:
        rows = list(csv.DictReader(io.TextIOWrapper(archive.open(name), encoding="utf-8")))
        rows = [r for r in rows if r.get("Best score (across scorers)")]
        with open(OUT / name, "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(COLUMNS.values())
            for r in rows:
                w.writerow([r["Model version"], sig4(r["Best score (across scorers)"]), sig4(r["stderr"] or ""),
                            r["Release date"], r["Organization"], sig4(r["Training compute (FLOP)"] or "")])
        print(f"{name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
