import csv
import math
from pathlib import Path

from bench_gen import make_cases

OUT = Path(__file__).parent / "samples"
PICKS = {"CASE-02": "threshold_fault", "CASE-08": "missingness_fault"}


def blank_if_missing(v):
    return "" if (v is None or (isinstance(v, float) and math.isnan(v))) else v


def write_predictions(path, y_true, scores):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["y_true", "score"])
        for y, s in zip(y_true, scores):
            w.writerow([y, round(s, 6)])


def write_features(path, data):
    names = list(data)
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(names)
        for i in range(len(data[names[0]])):
            w.writerow([blank_if_missing(data[n][i]) for n in names])


if __name__ == "__main__":
    for bundle, _truth in make_cases():      # the truth is ignored: sample files carry no label
        name = PICKS.get(bundle["incident_id"])
        if not name:
            continue
        folder = OUT / name
        folder.mkdir(parents=True, exist_ok=True)
        write_predictions(folder / "predictions.csv", bundle["y_true"], bundle["scores"])
        write_features(folder / "baseline.csv", bundle["baseline_data"])
        write_features(folder / "current.csv", bundle["current_data"])
        (folder / "thresholds.txt").write_text(
            f"old_threshold={bundle['old_threshold']}\nnew_threshold={bundle['new_threshold']}\n")
        print("wrote", folder)