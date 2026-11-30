import json
import pandas as pd
import re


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


def extract_software_skills(records):
    """From a list of dicts, return (names, levels) as lists of strings.
    Name = TitleEn, or TitleFa when TitleEn is empty. Level is the raw Persian label."""
    if not records:
        return [], []
    names, levels = [], []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        en = rec.get("TitleEn")
        fa = rec.get("TitleFa")
        if isinstance(en, str) and en.strip():
            name = en.strip()
        elif isinstance(fa, str) and fa.strip():
            name = fa.strip()
        else:
            continue                      # no usable name, skip this record
        lvl = rec.get("Level")
        names.append(name)
        levels.append(lvl.strip() if isinstance(lvl, str) and lvl.strip() else None)
    return names, levels




_PERSIAN_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩", "01234567890123456789")

def level_to_percent(level):
    """'متوسط ۵۰٪' -> 50. Returns None if no number is found."""
    if not isinstance(level, str):
        return None
    m = re.search(r"\d+", level.translate(_PERSIAN_DIGITS))
    return int(m.group()) if m else None

def extract_languages(records):
    """Return (names, levels_pct) as aligned lists. Name = Languages_TitleEn, or Languages_TitleFa if empty."""
    if not records:
        return [], []
    names, pcts = [], []
    for rec in records:
        if not isinstance(rec, dict):
            continue
        en, fa = rec.get("Languages_TitleEn"), rec.get("Languages_TitleFa")
        if isinstance(en, str) and en.strip():
            name = en.strip()
        elif isinstance(fa, str) and fa.strip():
            name = fa.strip()
        else:
            continue
        names.append(name)
        pcts.append(level_to_percent(rec.get("Level")))
    return names, pcts




# src/parsers.py
def split_comma_list(x):
    """Comma-separated text -> unique stripped items, order kept. [] if missing."""
    if x is None or (isinstance(x, float) and pd.isna(x)):
        return []
    s = str(x).strip()
    if s == "" or s.lower() in {"null", "none", "nan"}:
        return []
    return list(dict.fromkeys(p.strip() for p in s.split(",") if p.strip()))