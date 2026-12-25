import csv
import io
import math

MAX_ROWS = 50_000            # rows per file
MAX_COLUMNS = 200
MIN_PREDICTION_ROWS = 20
MAX_ERRORS_SHOWN = 5
MISSING_TOKENS = {"", "na", "n/a", "nan", "null", "none"}


def _read(text, what, errors):
    """CSV text -> (header, [(line_number, row_dict), ...]); adds readable errors."""
    if not text or not text.strip():
        errors.append(f"{what}: the file is empty")
        return None, []
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        errors.append(f"{what}: no header row found")
        return None, []
    reader.fieldnames = [h.strip() for h in reader.fieldnames]
    header = reader.fieldnames
    if len(set(header)) != len(header):
        errors.append(f"{what}: duplicate column names in the header")
        return None, []
    rows = []
    for line, row in enumerate(reader, start=2):      # line 2 is the first data row
        if line - 1 > MAX_ROWS:
            errors.append(f"{what}: more than {MAX_ROWS} rows")
            return None, []
        if None in row:                                # more cells than the header has
            errors.append(f"{what}: line {line} has more cells than the header")
            continue
        rows.append((line, row))
    return header, rows


def _cap(errors):
    if len(errors) <= MAX_ERRORS_SHOWN:
        return errors
    return errors[:MAX_ERRORS_SHOWN] + [f"...and {len(errors) - MAX_ERRORS_SHOWN} more problems"]


def parse_label(raw):
    if raw is None:
        return None
    s = str(raw).strip()
    if s in {"0", "0.0"}:
        return 0
    if s in {"1", "1.0"}:
        return 1
    return None


def parse_score(raw):
    if raw is None:
        return None
    s = str(raw).strip()
    if not s:
        return None
    try:
        val = float(s)
    except ValueError:
        return None
    if math.isnan(val) or not math.isfinite(val):
        return None
    if 0.0 <= val <= 1.0:
        return val
    return None


def convert_cell(raw):
    if raw is None:
        return None
    s = str(raw).strip()
    if s.lower() in MISSING_TOKENS:
        return None
    try:
        val = float(s)
        if math.isfinite(val):
            return val
    except ValueError:
        pass
    return s

def parse_predictions(text):
    errors = []
    header, rows = _read(text, "predictions", errors)
    if header is None:
        return None, None, errors
    for needed in ("y_true", "score"):
        if needed not in header:
            errors.append(f"predictions: missing column '{needed}' (found: {', '.join(header)})")
    if errors:
        return None, None, errors
    y_true, scores = [], []
    for line, row in rows:
        label, score = parse_label(row["y_true"]), parse_score(row["score"])
        if label is None:
            errors.append(f"predictions: line {line}: y_true must be 0 or 1, got '{row['y_true']}'")
        if score is None:
            errors.append(f"predictions: line {line}: score must be a number from 0 to 1, got '{row['score']}'")
        if label is not None and score is not None:
            y_true.append(label)
            scores.append(score)
    if not errors:
        if len(y_true) < MIN_PREDICTION_ROWS:
            errors.append(f"predictions: need at least {MIN_PREDICTION_ROWS} rows, got {len(y_true)}")
        if len(set(y_true)) < 2:
            errors.append("predictions: y_true must contain both 0 and 1")
    if errors:
        return None, None, _cap(errors)
    return y_true, scores, []


def parse_features(text, what):
    errors = []
    header, rows = _read(text, what, errors)
    if header is None:
        return None, errors
    if len(header) > MAX_COLUMNS:
        errors.append(f"{what}: more than {MAX_COLUMNS} columns")
    if not rows:
        errors.append(f"{what}: no data rows")
    if errors:
        return None, _cap(errors)
    data = {h: [] for h in header}
    for _line, row in rows:
        for h in header:
            data[h].append(convert_cell(row.get(h)))
    return data, []


def _threshold(value, name, errors):
    if value is None:
        return None
    try:
        t = float(value)
    except (TypeError, ValueError):
        errors.append(f"{name} must be a number, got '{value}'")
        return None
    if not (0 <= t <= 1) or math.isnan(t):
        errors.append(f"{name} must be between 0 and 1, got {t}")
        return None
    return t


def build_bundle(pred_text=None, base_text=None, cur_text=None, old_threshold=None, new_threshold=None):
    """Whatever the user provides becomes a bundle; tools lacking data end up under NOT CHECKED."""
    errors = []
    bundle = {"incident_id": "UPLOAD"}
    if pred_text is None and base_text is None and cur_text is None:
        return None, ["no data provided: upload predictions and/or baseline and current feature files"]
    if pred_text is not None:
        y_true, scores, errs = parse_predictions(pred_text)
        errors += errs
        bundle["y_true"], bundle["scores"] = y_true, scores
    bundle["old_threshold"] = _threshold(old_threshold, "old_threshold", errors)
    bundle["new_threshold"] = _threshold(new_threshold, "new_threshold", errors)
    if base_text is not None:
        bundle["baseline_data"], errs = parse_features(base_text, "baseline")
        errors += errs
    if cur_text is not None:
        bundle["current_data"], errs = parse_features(cur_text, "current")
        errors += errs
    if errors:
        return None, errors
    return bundle, []