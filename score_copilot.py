from collections import Counter
from bench_gen import make_cases
from copilot import run_investigation

FAULT_TO_TOOL = {"threshold_change": "threshold", "missingness_spike": "missingness"}
FAULT_TO_RUNBOOK = {"threshold_change": "RB-001", "missingness_spike": "RB-002"}


def classify(predicted, truth):
    if truth is None:
        return "clean_ok" if not predicted else "false_alarm"
    if not predicted:
        return "abstained"
    if truth in predicted:
        return "correct" if len(predicted) == 1 else "false_accusation"
    return "wrong"


if __name__ == "__main__":
    # self-tests
    assert classify(["threshold_change"], "threshold_change") == "correct"
    assert classify([], "threshold_change") == "abstained"
    assert classify(["missingness_spike"], "threshold_change") == "wrong"
    assert classify(["threshold_change", "feature_drift"], "threshold_change") == "false_accusation"
    assert classify([], None) == "clean_ok"
    assert classify(["feature_drift"], None) == "false_alarm"
    print("self-tests passed")

    outcomes = Counter()
    rb_ok = rb_total = 0
    for bundle, truth in make_cases():
        out = run_investigation(bundle)
        outcome = classify(out["predicted_faults"], truth)
        outcomes[(truth, outcome)] += 1
        print(
            bundle["incident_id"],
            "| truth:",
            truth,
            "| predicted:",
            out["predicted_faults"],
            "|",
            outcome,
        )

        if outcome == "correct":  # did it also pick the right runbook?
            rb_total += 1
            got = [
                m["runbook"]
                for m in out["matches"]
                if m["tool"] == FAULT_TO_TOOL[truth]
            ]
            if got and got[0] == FAULT_TO_RUNBOOK[truth]:
                rb_ok += 1

    print("\nOUTCOMES")
    for (truth, outcome), n in sorted(
        outcomes.items(), key=lambda kv: (str(kv[0][0]), kv[0][1])
    ):
        print(f"  {str(truth):18} {outcome:17} {n}")

    fault_cases = sum(n for (truth, _), n in outcomes.items() if truth is not None)
    clean_cases = sum(n for (truth, _), n in outcomes.items() if truth is None)

    detection_rate = (
        sum(
            n
            for (truth, outcome), n in outcomes.items()
            if truth is not None and outcome in ("correct", "false_accusation")
        )
        / fault_cases
    )

    false_alarm_rate = (
        sum(
            n
            for (truth, outcome), n in outcomes.items()
            if truth is None and outcome == "false_alarm"
        )
        / clean_cases
    )

    print(f"\ndetection rate:   {detection_rate:.2f}")
    print(f"false alarm rate: {false_alarm_rate:.2f}")
    print(f"right runbook on correct cases: {rb_ok}/{rb_total}")