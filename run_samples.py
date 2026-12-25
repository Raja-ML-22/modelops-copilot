from pathlib import Path

from copilot import run_investigation
from user_input import build_bundle

SAMPLES = Path(__file__).parent / "samples"


def read(path):
    return Path(path).read_text(encoding="utf-8")


def thresholds(folder):
    return dict(item.split("=") for item in read(folder / "thresholds.txt").split())


def investigate_folder(name, with_features=True):
    folder = SAMPLES / name
    th = thresholds(folder)
    bundle, errors = build_bundle(
        read(folder / "predictions.csv"),
        read(folder / "baseline.csv") if with_features else None,
        read(folder / "current.csv") if with_features else None,
        th["old_threshold"], th["new_threshold"],
    )
    if errors:
        return None, errors
    return run_investigation(bundle), []


BAD_INPUTS = {
    "label 2": "y_true,score\n" + "2,0.5\n" * 25,
    "score 1.5": "y_true,score\n" + "1,1.5\n" * 25,
    "wrong column name": "label,score\n1,0.5\n",
    "one class only": "y_true,score\n" + "1,0.5\n" * 25,
    "empty file": "",
}

if __name__ == "__main__":
    for name in ("threshold_fault", "missingness_fault"):
        out, errors = investigate_folder(name)
        print("=" * 60)
        print(name, "| predicted:", out["predicted_faults"] if out else errors)
        if out:
            print(out["report"])

    out, errors = investigate_folder("missingness_fault", with_features=False)
    print("=" * 60)
    print("missingness_fault WITHOUT feature files | predicted:", out["predicted_faults"], "| not run:", list(out["not_run"]))

    print("=" * 60)
    for label, text in BAD_INPUTS.items():
        bundle, errors = build_bundle(text, None, None, "0.5", "0.7")
        print(label, "->", "accepted?!" if bundle else errors[:2])