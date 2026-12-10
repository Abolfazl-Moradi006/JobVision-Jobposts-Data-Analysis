"""
Pandas tools around the working-hours parser (Issue 5).

    parser logic ............ src/working_hours.py   (pure Python, no pandas needed)
    this file ............... apply it to a table, flag strange values, study the raw
                              text, build the hand-validation sheets, score them, report.
"""
from __future__ import annotations

import re

import numpy as np
import pandas as pd

from src.config import RANDOM_STATE
from src.persian_text import normalize_persian_text
from src.working_hours import (
    HOURS_COLUMNS,
    HALF_DAY_FACTOR,
    ALT_WORKING_DAYS_PER_MONTH,
    BREAK_MIN_DAY_HOURS,
    NIGHT_MIN_OVERLAP_HOURS,
    SUSPICIOUS_DAILY_MAX,
    SUSPICIOUS_WEEKLY_MAX,
    SUSPICIOUS_WEEKLY_MIN,
    THURSDAY_HALF_MAX_RATIO,
    WEEKS_PER_MONTH,
    parse_working_hours,
)

TEXT_COL = "Jobpost_CompanyWorkTimesDescription"
WORKTYPE_COL = "Jobpost_WorkTypeEn"
ID_COL = "RowNumber"

#: all columns this issue adds to the feature table
NEW_COLUMNS = HOURS_COLUMNS + ["hours_suspicious"]

_FLAG_COLS = ["has_night_shift", "has_thursday_off", "has_thursday_half_day", "has_rotating_shift"]
_NUM_COLS = ["daily_hours", "weekly_hours", "monthly_hours", "monthly_hours_alt"]


# ---------------------------------------------------------------------------
# Apply the parser to a column / table
# ---------------------------------------------------------------------------
def parse_series(texts: pd.Series, diagnostics: bool = True) -> pd.DataFrame:
    """Parse a column of texts. Each DISTINCT text is parsed once (the real data has about
    66k distinct texts in 365k rows). Returns one row per input row, same index."""
    uniq = pd.Series(texts.dropna().unique())
    parsed = {t: parse_working_hours(t) for t in uniq}
    empty = parse_working_hours(None)
    rows = [parsed.get(t, empty) if isinstance(t, str) else empty for t in texts]
    out = pd.DataFrame(rows, index=texts.index)
    cols = HOURS_COLUMNS + (["reason", "pattern"] if diagnostics else [])
    out = out[cols].copy()
    for c in ["work_days_per_week", *_FLAG_COLS]:
        out[c] = pd.array(out[c], dtype="Int8")
    for c in _NUM_COLS:
        out[c] = pd.to_numeric(out[c], errors="coerce").astype("float64")
    out["hours_parse_status"] = out["hours_parse_status"].astype("string")
    if diagnostics:
        out = out.rename(columns={"reason": "hours_reason", "pattern": "hours_pattern"})
        out["hours_reason"] = out["hours_reason"].astype("string")
        out["hours_pattern"] = out["hours_pattern"].astype("string")
    return out


def flag_suspicious(df: pd.DataFrame) -> pd.Series:
    """1 if weekly hours < 5 or > 100, or daily hours > 16. Never missing (0 = nothing doubtful).
    Rows are flagged, never deleted."""
    w, d = df["weekly_hours"], df["daily_hours"]
    flag = (w < SUSPICIOUS_WEEKLY_MIN) | (w > SUSPICIOUS_WEEKLY_MAX) | (d > SUSPICIOUS_DAILY_MAX)
    return flag.fillna(False).astype("int8")


def add_hours_features(df: pd.DataFrame, text_col: str = TEXT_COL, keep_diagnostics: bool = False) -> pd.DataFrame:
    """Return a copy of df with the new hours columns added at the end. Row count and every
    existing column stay unchanged. Safe to run twice (old hours columns are replaced)."""
    base = df.drop(columns=[c for c in NEW_COLUMNS + ["hours_reason", "hours_pattern"] if c in df.columns])
    parsed = parse_series(base[text_col], diagnostics=True)
    out = base.copy()
    for c in HOURS_COLUMNS:
        out[c] = parsed[c]
    out["hours_suspicious"] = flag_suspicious(out)
    if keep_diagnostics:
        out["hours_reason"] = parsed["hours_reason"]
        out["hours_pattern"] = parsed["hours_pattern"]
    assert len(out) == len(df), "row count changed"
    return out


# ---------------------------------------------------------------------------
# Task 1: study the raw text
# ---------------------------------------------------------------------------
_DAY_RE = re.compile(r"(?:یک\s*|دو\s*|سه\s*|چهار\s*|پنج\s*)?شنبه|جمعه|آدینه")
_NUM_RE = re.compile(r"\d+(?:[:.٫/]\d+)?")


def is_empty_text(s: pd.Series) -> pd.Series:
    """True for missing values and for placeholders ('', '-', 'null', '[]' ...)."""
    key = s.astype("string").str.strip().str.lower()
    return s.isna() | key.isin({"", "[]", "{}", "null", "none", "nan", "-", "--", "---", "n/a", "na", ".", "نامشخص", "ندارد"})


def text_skeleton(text) -> str:
    """Replace every number by N and every weekday by D, so that texts with the same shape
    group together: 'شنبه تا چهارشنبه 8 الی 17' -> 'D تا D N الی N'."""
    if not isinstance(text, str):
        return ""
    t = normalize_persian_text(text)
    t = _DAY_RE.sub("D", t)
    t = _NUM_RE.sub("N", t)
    return re.sub(r"\s+", " ", t).strip()


def top_texts(s: pd.Series, n: int = 30) -> pd.DataFrame:
    vc = s.dropna().map(normalize_persian_text).value_counts().head(n)
    return pd.DataFrame({"text": vc.index, "ads": vc.values, "share_%": (vc.values / len(s) * 100).round(2)})


def top_skeletons(s: pd.Series, n: int = 30) -> pd.DataFrame:
    sk = s.dropna().map(text_skeleton)
    vc = sk.value_counts().head(n)
    return pd.DataFrame({"skeleton": vc.index, "ads": vc.values, "share_%": (vc.values / len(s) * 100).round(2)})


def top_words(s: pd.Series, n: int = 40, min_len: int = 2) -> pd.DataFrame:
    """Most frequent words (digits and weekday names are folded into N and D first)."""
    words = s.dropna().map(text_skeleton).str.split().explode().dropna()
    words = words[words.str.len() >= min_len]
    vc = words.value_counts().head(n)
    return pd.DataFrame({"word": vc.index, "count": vc.values})


def random_examples(s: pd.Series, n: int = 100, seed: int = RANDOM_STATE) -> pd.DataFrame:
    """n random non-empty texts to read by eye (task 1)."""
    ok = s[~is_empty_text(s)]
    return ok.sample(min(n, len(ok)), random_state=seed).rename("text").reset_index()


#: the types of text we group the patterns into; `pattern_type` maps a parsed row to one of them
PATTERN_TYPES = {
    "A. days + clock hours": "Days and a clock range (Sat-Wed 8-17, with Thursday variants)",
    "B. clock hours, no days": "Only a clock range (8-17): daily hours known, weekly unknown",
    "C. days, no clock hours": "Only days (Sat-Wed): days known, hours unknown",
    "D. stated hour counts": "Weekly / monthly / daily number of hours written directly",
    "E. shift words only": "Shift or rotation words without hours (shift work, rotating)",
    "F. vague / negotiable": "Flexible, by agreement, full time ... -> missing by design",
    "G. other / unreadable": "Text with no hours information the parser can read",
    "H. empty": "Missing or placeholder",
}


def pattern_type(status: str, pattern: str) -> str:
    """Map (hours_parse_status, hours_pattern) of the parser to one of PATTERN_TYPES."""
    if status == "empty_text":
        return "H. empty"
    parts = set(str(pattern).split("+")) if pattern and pattern == pattern else set()
    if "D" in parts and "T" in parts:
        return "A. days + clock hours"
    if "T" in parts:
        return "B. clock hours, no days"
    if "E" in parts:
        return "D. stated hour counts"
    if "D" in parts:
        return "C. days, no clock hours"
    if "S" in parts:
        return "E. shift words only"
    if "V" in parts:
        return "F. vague / negotiable"
    return "G. other / unreadable"


def pattern_type_table(parsed: pd.DataFrame) -> pd.DataFrame:
    """Counts of the pattern types. `parsed` must have hours_parse_status and hours_pattern."""
    types = [pattern_type(s, p) for s, p in zip(parsed["hours_parse_status"], parsed["hours_pattern"])]
    t = pd.Series(types, name="type").value_counts().rename_axis("type").reset_index(name="ads").sort_values("type")
    t["share_%"] = (t["ads"] / t["ads"].sum() * 100).round(2)
    t["what_it_is"] = t["type"].map(PATTERN_TYPES)
    return t.reset_index(drop=True)


# ---------------------------------------------------------------------------
# Task 4: manual validation (blind labelling, then scoring)
# ---------------------------------------------------------------------------
#: the 7 values a person writes by hand, and the parser column each one is compared with
MANUAL_TARGETS = {
    "manual_work_days_per_week": "work_days_per_week",
    "manual_daily_hours": "daily_hours",
    "manual_weekly_hours": "weekly_hours",
    "manual_has_night_shift": "has_night_shift",
    "manual_has_thursday_off": "has_thursday_off",
    "manual_has_thursday_half_day": "has_thursday_half_day",
    "manual_has_rotating_shift": "has_rotating_shift",
}
#: allowed difference between parser and hand value (days and flags must match exactly)
TOLERANCE = {
    "work_days_per_week": 0.0, "daily_hours": 0.25, "weekly_hours": 0.5,
    "has_night_shift": 0.0, "has_thursday_off": 0.0, "has_thursday_half_day": 0.0, "has_rotating_shift": 0.0,
}


def make_labeling_sheet(df: pd.DataFrame, n: int, seed: int = RANDOM_STATE, exclude_ids=None,
                        text_col: str = TEXT_COL, id_col: str = ID_COL) -> pd.DataFrame:
    """Random sample of n rows for hand labelling. The parser output is NOT shown (so the
    person is not influenced by it). Leave a value blank when the text does not say it,
    and put 1 in `manual_done` for every row that has been read.

    exclude_ids: row ids already used (the second test sample must be NEW rows)."""
    pool = df[[id_col, text_col]]
    if exclude_ids is not None:
        pool = pool[~pool[id_col].isin(set(exclude_ids))]
    sample = pool.sample(n, random_state=seed).sort_values(id_col).reset_index(drop=True)
    sample = sample.rename(columns={text_col: "text"})
    for c in MANUAL_TARGETS:
        sample[c] = np.nan
    sample["manual_done"] = np.nan
    sample["manual_notes"] = ""
    return sample


def score_labels(labeled: pd.DataFrame, parsed: pd.DataFrame, id_col: str = ID_COL):
    """Compare hand labels with parser output.

    labeled : the filled sheet (RowNumber, text, manual_* columns, manual_done)
    parsed  : table with RowNumber + the parser columns (e.g. the feature table)
    Only rows with manual_done == 1 are scored. A blank manual value means "the text does
    not say it", so the parser should also be missing there.

    Returns (accuracy_table, mismatch_table).
    accuracy        share of rows where parser and hand agree (missing == missing counts as agree)
    wrong_value     both have a value, but different
    false_fill      parser gives a value, hand says "not stated"  <- this is the GUESS rate
    missed          parser is missing, hand has a value           <- lost coverage
    precision       when parser gives a value and hand has one, how often they agree
    """
    lab = labeled[labeled["manual_done"] == 1]
    lab = lab.drop(columns=[c for c in MANUAL_TARGETS.values() if c in lab.columns])   # never mix in parser columns
    merged = lab.merge(parsed[[id_col] + list(MANUAL_TARGETS.values())], on=id_col, how="left", validate="1:1")
    rows, mism = [], []
    for mcol, pcol in MANUAL_TARGETS.items():
        m = pd.to_numeric(merged[mcol], errors="coerce").astype("float64")
        p = pd.Series(pd.array(merged[pcol], dtype="Float64").to_numpy(dtype="float64", na_value=np.nan),
                      index=merged.index)
        both = m.notna() & p.notna()
        agree_val = both & ((p - m).abs() <= TOLERANCE[pcol] + 1e-9)
        agree = (m.isna() & p.isna()) | agree_val
        wrong = both & ~agree_val
        false_fill = p.notna() & m.isna()
        missed = p.isna() & m.notna()
        rows.append({
            "column": pcol, "rows": len(merged), "accuracy_%": round(agree.mean() * 100, 1) if len(merged) else np.nan,
            "wrong_value": int(wrong.sum()), "false_fill": int(false_fill.sum()), "missed": int(missed.sum()),
            "hand_has_value": int(m.notna().sum()),
            "precision_%": round(agree_val[both].mean() * 100, 1) if both.any() else np.nan,
        })
        bad = merged[~agree]
        for _, r in bad.iterrows():
            mism.append({id_col: r[id_col], "text": r["text"], "column": pcol,
                         "parser": r[pcol], "hand": r[mcol], "notes": r.get("manual_notes", "")})
    return pd.DataFrame(rows), pd.DataFrame(mism)


def validation_table(labeled: pd.DataFrame, parsed: pd.DataFrame, id_col: str = ID_COL) -> pd.DataFrame:
    """One row per labelled ad: text, hand values, parser values (to save in outputs/tables/)."""
    lab = labeled[labeled["manual_done"] == 1]
    lab = lab.drop(columns=[c for c in list(MANUAL_TARGETS.values()) + ["hours_parse_status"] if c in lab.columns])
    cols = [id_col] + list(MANUAL_TARGETS.values()) + ["hours_parse_status"]
    out = lab.merge(parsed[cols], on=id_col, how="left", validate="1:1")
    first = [id_col, "text"]
    pairs = []
    for mcol, pcol in MANUAL_TARGETS.items():
        pairs += [mcol, pcol]
    return out[first + pairs + ["hours_parse_status", "manual_notes"]]


# ---------------------------------------------------------------------------
# Task 5: reports
# ---------------------------------------------------------------------------
def parse_success_report(df: pd.DataFrame, by: str | None = WORKTYPE_COL) -> pd.DataFrame:
    """Share of ads per parse status and 'hours extracted' rates, overall and by group.

    weekly_ok_%  : weekly (and monthly) hours obtained            (status 'parsed')
    daily_ok_%   : daily hours obtained (even without days)
    any_info_%   : something was read (parsed + partly parsed)
    among_text_% : weekly_ok as a share of ads that HAVE a text (empty text removed)
    """
    def one(g: pd.DataFrame) -> dict:
        n = len(g)
        st = g["hours_parse_status"]
        has_text = (st != "empty_text").sum()
        return {
            "ads": n,
            "parsed_%": round((st == "parsed").mean() * 100, 2),
            "partly_parsed_%": round((st == "partly_parsed").mean() * 100, 2),
            "failed_%": round((st == "failed").mean() * 100, 2),
            "empty_text_%": round((st == "empty_text").mean() * 100, 2),
            "weekly_ok_%": round(g["weekly_hours"].notna().mean() * 100, 2),
            "daily_ok_%": round(g["daily_hours"].notna().mean() * 100, 2),
            "any_info_%": round(st.isin(["parsed", "partly_parsed"]).mean() * 100, 2),
            "among_text_%": round(g["weekly_hours"].notna().sum() / has_text * 100, 2) if has_text else np.nan,
        }
    rows = {"ALL ADS": one(df)}
    if by:
        for key, g in df.groupby(by, dropna=False):
            rows[str(key)] = one(g)
    return pd.DataFrame(rows).T.rename_axis("group").reset_index()


def typical_hours_by_group(df: pd.DataFrame, by: str = WORKTYPE_COL) -> pd.DataFrame:
    """Median and quartiles of weekly and daily hours per group (e.g. employment type)."""
    g = df.groupby(by, dropna=False)
    out = g.agg(
        ads=("weekly_hours", "size"),
        weekly_n=("weekly_hours", "count"),
        weekly_q25=("weekly_hours", lambda x: x.quantile(.25)),
        weekly_median=("weekly_hours", "median"),
        weekly_q75=("weekly_hours", lambda x: x.quantile(.75)),
        daily_n=("daily_hours", "count"),
        daily_median=("daily_hours", "median"),
        suspicious=("hours_suspicious", "sum"),
    ).reset_index()
    return out.round(2)


def suspicious_summary(df: pd.DataFrame) -> pd.DataFrame:
    """How many rows each rule marks (a row can break more than one rule)."""
    w, d = df["weekly_hours"], df["daily_hours"]
    rules = {
        f"weekly hours < {SUSPICIOUS_WEEKLY_MIN}": (w < SUSPICIOUS_WEEKLY_MIN),
        f"weekly hours > {SUSPICIOUS_WEEKLY_MAX}": (w > SUSPICIOUS_WEEKLY_MAX),
        f"daily hours > {SUSPICIOUS_DAILY_MAX}": (d > SUSPICIOUS_DAILY_MAX),
        "ANY rule (hours_suspicious = 1)": df["hours_suspicious"] == 1,
    }
    with_hours = max(int((w.notna() | d.notna()).sum()), 1)
    return pd.DataFrame(
        [{"rule": k, "rows": int(v.fillna(False).sum()),
          "share_of_rows_with_hours_%": round(v.fillna(False).sum() / with_hours * 100, 2)}
         for k, v in rules.items()]
    )


# ---------------------------------------------------------------------------
# Task 6: documentation tables (saved to outputs/tables/ by the notebook)
# ---------------------------------------------------------------------------
def new_columns_table() -> pd.DataFrame:
    """Short description of every new column."""
    rows = [
        ("work_days_per_week", "Int8", "Number of days with any work (1-7). A half-day Thursday counts as 1 day.",
         "Missing when the days are not written. If the text only says 'N days a week', N is used (Thursday stays unknown)."),
        ("daily_hours", "float", "Hours of a normal (full) working day; written lunch break subtracted; split shifts added.",
         "Missing when no clock range or daily count is readable, or the ranges conflict."),
        ("weekly_hours", "float", "Sum of the hours of every working day (= days x daily when all days are equal).",
         "Missing when days or the hours of any day are unknown (no guess)."),
        ("monthly_hours", "float", f"Main method: weekly_hours x {WEEKS_PER_MONTH}.", "Missing whenever weekly_hours is missing."),
        ("monthly_hours_alt", "float", f"Second method for the sensitivity check: {ALT_WORKING_DAYS_PER_MONTH} x daily_hours.",
         "Missing when daily_hours is missing. Exists for ads that give hours but no days."),
        ("has_night_shift", "Int8", f"1 = night-shift words, or >= {NIGHT_MIN_OVERLAP_HOURS:g} h of the range inside 22:00-06:00. 0 = hours or a shift are known and show no night work.",
         "Missing when no clock hours or shift name is readable."),
        ("has_thursday_off", "Int8", "1 = Thursday is not a working day, 0 = it is.", "Missing when the working days are unknown."),
        ("has_thursday_half_day", "Int8", f"1 = Thursday is worked with <= {THURSDAY_HALF_MAX_RATIO:.0%} of a normal day (or written 'نیم روز' / 'تا ظهر').",
         "Missing when Thursday hours are unknown or the days are unknown. 0 when Thursday is off."),
        ("has_rotating_shift", "Int8", "1 = two or more different shifts named, or rotation words (شیفتی, در گردش, ...). 0 = hours or a shift are known and fixed.",
         "Missing when no clock hours or shift name is readable."),
        ("hours_parse_status", "string", "parsed | partly_parsed | failed | empty_text.", "Never missing."),
        ("hours_suspicious", "int8", f"1 = weekly < {SUSPICIOUS_WEEKLY_MIN} or > {SUSPICIOUS_WEEKLY_MAX}, or daily > {SUSPICIOUS_DAILY_MAX}. Rows are flagged, not deleted.",
         "Never missing; 0 also for rows without hours."),
    ]
    return pd.DataFrame(rows, columns=["column", "dtype", "meaning", "missing_when"])


def parser_rules_table() -> pd.DataFrame:
    """The rules in simple words, one row per rule (mirror of the module docstring)."""
    R = [
        ("Missing, not a guess", "If the text has no clear hours, the value is missing.", "قابل توافق -> all missing"),
        ("Cleaning", "Persian/Arabic digits to English, half-space to space, placeholders ('-', 'null') = empty text.", "۸ الی ۱۷ -> 8 الی 17"),
        ("Day range", "'A تا B' / 'الی' / 'لغایت' = all days from A to B; may wrap around the week end.", "شنبه تا چهارشنبه = 5 days"),
        ("Day list", "Days joined by و or comma are added up.", "شنبه، یکشنبه و دوشنبه = 3 days"),
        ("Except / off", "'به جز X' = all days but X. 'X تعطیل' = X is not worked.", "پنجشنبه ها تعطیل -> Thursday off"),
        ("All week", "'تمام روزهای هفته' / '7 روز هفته' = 7 days. 'همه روزه' and 'هر روز' are NOT used (ambiguous).", ""),
        ("N days a week", "'N روز در هفته' gives the count only, not which days.", "5 روز در هفته"),
        ("Clock range", "8 الی 17, 8-17, 8:30 تا 17:30, 8 و نیم, 8 صبح تا 5 بعدازظهر, number words after 'ساعت'.", ""),
        ("Not a clock range", "A range followed by a unit (ساعت, سال, درصد, میلیون, نفر ...) or after سن/حقوق/پورسانت is a quantity.", "8 تا 12 ساعت; سن 20 تا 30 سال"),
        ("End before start", "start >= 17: crosses midnight. start and end <= 12 without clock word: end is afternoon. Else invalid.", "22 تا 6 = 8 h; 8 تا 5 = 9 h; 14 تا 6 = invalid"),
        ("Split shift", "Several ranges for the same days are added.", "8 تا 12 و 14 تا 18 = 8 h"),
        ("Alternatives", "Shifts named with شیفت, or joined by یا, are alternatives: use the length if equal (within 0.5 h) else missing.", "شیفت صبح 8-16 و شیفت عصر 16-24 = 8 h"),
        ("Overlap", "Overlapping ranges for the same days = conflict -> daily hours missing.", "8-17 و 9-18"),
        ("Lunch / break", f"Only a WRITTEN break length is subtracted, only from days of {BREAK_MIN_DAY_HOURS:g} h or more.", "8 تا 17 با یک ساعت استراحت = 8 h; ناهار رایگان = no change"),
        ("Weekly hours", "Sum of the hours of every working day. Missing if any day has unknown hours.", "Sat-Wed 8-17 = 45 h"),
        ("Explicit counts", "'هفته ای N ساعت' / 'N ساعت در هفته' / monthly / daily counts are used only if the structure gives nothing; if they disagree by > 5 % -> missing.", ""),
        ("Monthly hours", f"main = weekly x {WEEKS_PER_MONTH}; alt = {ALT_WORKING_DAYS_PER_MONTH} x daily; a written monthly count fills both.", ""),
        ("Thursday half day", f"Own written hours are used. 'نیم روز' / 'تا ظهر' = {HALF_DAY_FACTOR:g} x a normal day. 'تا ساعت 13' uses the normal start. Half day counts as 1 day in work_days_per_week.", "Sat-Wed 8-17 + Thu 8-13 = 50 h"),
        ("Every other week", "'یک در میان' / 'در میان' on a day -> weekly hours missing.", ""),
        ("Night shift", f"Night words, or >= {NIGHT_MIN_OVERLAP_HOURS:g} h of the range in 22:00-06:00. Negated phrases (بدون شیفت شب) do not count.", "16 تا 24 = not night; 18 تا 2 = night"),
        ("Rotating shift", "Two or more shift names, rotation words, 'N روز کار M روز استراحت', or 'شیفت' alone. 'شیفت ثابت' and one shift are not rotating.", ""),
        ("Flags 0 vs missing", "A flag is 0 only when clock hours or a shift name are known and show nothing; otherwise missing.", ""),
        ("Status", "parsed = weekly obtained; partly_parsed = something read but no weekly; failed = nothing read; empty_text = no text.", ""),
    ]
    return pd.DataFrame(R, columns=["rule", "what_the_parser_does", "example"])


def unsupported_patterns_table() -> pd.DataFrame:
    """Text patterns the parser does NOT handle (it returns missing for the affected values).
    Extend this list after reading the 'partly_parsed' and 'failed' examples in the notebook."""
    U = [
        ("همه روزه / هر روز (every day) used as a day list", "Ambiguous: can mean 7 days or 'all working days'.", "days unknown -> weekly missing"),
        ("A bare number of hours: 'ساعت کاری 8 ساعت', '44 ساعت'", "Could be daily, weekly or monthly.", "ignored"),
        ("Words only: 'قابل توافق', 'منعطف', 'طبق قرارداد', 'تمام وقت', 'پاره وقت'", "No hours are stated.", "failed (all missing)"),
        ("Flexible start/end: '8 تا 9 ورود، 16 تا 17 خروج'", "Two ranges that are not a work shift.", "overlap/split rules may misread -> check examples"),
        ("Every other week: 'پنجشنبه ها یک در میان'", "Weekly total depends on the alternation.", "weekly missing"),
        ("Work/rest cycles: '14 روز کار 14 روز استراحت', '24 ساعت کار 48 ساعت استراحت'", "Needs a cycle model.", "rotating = 1, hours missing"),
        ("24-hour duty / on-call: 'کشیک', '24 ساعته', 'شبانه روزی'", "No clock range.", "missing"),
        ("Shift lists with different lengths, a normal day mixed with a shift text", "Alternatives of different length.", "daily/weekly missing"),
        ("Day abbreviations: 'ش تا چ', 'ش-ی'", "Not recognized as days.", "days unknown"),
        ("Dates and Jalali months: 'از اول مهر', 'روزهای زوج'", "Not a weekly pattern.", "ignored"),
        ("Seasonal / holiday rules: 'تابستان ها 7 تا 14', 'ایام تعطیل'", "Different hours in different periods.", "first clear range may be used -> check examples"),
        ("Hours written as 8.5 (decimal) in a range: '8.5 تا 17'", "Dot with one digit is not read as a time.", "range ignored"),
        ("'12 صبح'", "12 AM is unclear (noon or midnight).", "range invalid"),
        ("Per-employee schedules: 'بر اساس برنامه کارفرما', 'طبق شیفت بندی'", "No hours.", "rotating may be 1, hours missing"),
        ("Texts longer than 3000 characters", "Cut after 3000 characters.", "only the start is read"),
    ]
    return pd.DataFrame(U, columns=["pattern", "why_not_handled", "result"])
