from sklearn.datasets import make_classification
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from diagnostics import simulate_missingness_fault, columns_to_dict
from incident_data import FORBIDDEN_KEYS


def threshold_case(seed, old, new):
    X, y = make_classification(
        n_samples=3000,
        n_features=6,
        n_informative=4,
        weights=[0.8, 0.2],
        random_state=seed,
    )
    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.3, random_state=seed, stratify=y
    )
    model = LogisticRegression(max_iter=1000).fit(X_tr, y_tr)
    cols = columns_to_dict(X_te)
    half = len(X_te) // 2
    # features are unchanged: baseline and current are two halves of the same data
    return {
        "y_true": y_te.tolist(),
        "scores": model.predict_proba(X_te)[:, 1].tolist(),
        "old_threshold": old,
        "new_threshold": new,
        "baseline_data": {k: v[:half] for k, v in cols.items()},
        "current_data": {k: v[half:] for k, v in cols.items()},
    }


def missingness_case(seed, rate):
    m = simulate_missingness_fault(seed=seed, missing_rate=rate)
    return {
        "y_true": m["y_true"],
        "scores": m["scores"],
        "old_threshold": 0.5,
        "new_threshold": 0.5,
        "baseline_data": m["baseline_data"],
        "current_data": m["current_data"],
    }


def make_cases():
    specs = []
    for i, seed in enumerate(range(1, 7)):
        specs.append(
            (threshold_case(seed, 0.5, [0.65, 0.75, 0.85][i % 3]), "threshold_change")
        )
    for i, seed in enumerate(range(11, 17)):
        specs.append(
            (missingness_case(seed, [0.1, 0.3, 0.5][i % 3]), "missingness_spike")
        )
    for seed in range(21, 27):
        specs.append((threshold_case(seed, 0.5, 0.5), None))  # nothing injected
    cases = []
    for n, (bundle, truth) in enumerate(specs, start=1):
        bundle["incident_id"] = f"CASE-{n:02d}"  # neutral id, no hint about the fault
        cases.append((bundle, truth))
    return cases


if __name__ == "__main__":
    cases = make_cases()
    for bundle, truth in cases:
        assert not (FORBIDDEN_KEYS & set(bundle)), bundle["incident_id"]
    print(len(cases), "cases generated, no ground truth in any bundle: OK")