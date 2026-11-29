import json
import pandas as pd

def safe_json_loads(x):
    """Return (parsed_list, status). status is 'ok', 'missing' or 'failed'."""
    # Missing: null, NaN, empty string
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return None, "missing"
    s = str(x).strip()
    if s == "" or s.lower() in {"null", "none", "nan"}:
        return None, "missing"

    # Real JSON parsing (never split on commas)
    try:
        obj = json.loads(s)
    except (json.JSONDecodeError, TypeError):
        return None, "failed"

    # Normalize the shape: we expect a list of dicts
    if isinstance(obj, dict):
        obj = [obj]
    if not isinstance(obj, list):
        return None, "failed"
    if len(obj) == 0:           # "[]" means nothing was specified
        return None, "missing"
    return obj, "ok"


def extract_education(records):
    """From a list of dicts, return (degree_levels, field_types) as lists of strings."""
    if not records:
        return [], []
    degrees, fields = [], []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        d = rec.get("DegreeLevel")
        f = rec.get("FieldType")
        if isinstance(d, str) and d.strip():
            degrees.append(d.strip())
        if isinstance(f, str) and f.strip():
            fields.append(f.strip())
    return degrees, fields


DEGREE_ORDER = {
    "کاردانی": 1,         # associate
    "کارشناسی": 2,        # bachelor
    "کارشناسی ارشد": 3,   # master
    "دکترا": 4,           # doctorate
}

def encode_degrees(degrees):
    """From a list of degree strings, return (min_level, max_level). NaN if none."""
    codes = [DEGREE_ORDER[d] for d in degrees if d in DEGREE_ORDER]
    if not codes:
        return float("nan"), float("nan")
    return min(codes), max(codes)