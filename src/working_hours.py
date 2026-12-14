"""
Working-hours parser for ``Jobpost_CompanyWorkTimesDescription`` (Issue 5).

The column is free Persian text such as ``شنبه تا چهارشنبه 8 الی 17``. This module
turns it into numbers: working days, daily / weekly / monthly hours, night shift,
Thursday off, Thursday half day and rotating shift.

THE RULES (written before the code, in simple words)
====================================================

0. Golden rule: DO NOT GUESS.
   If the text does not clearly say it, the value is missing (None / NaN).
   Every rule below that fills a value is a *written rule*, not a guess.
   A wrong hour here changes every Income_Per_Hour result later.

1. Cleaning first
   The text is normalized again (Persian digits -> English, half-space -> space).
   This is safe to repeat. Texts longer than 3000 characters are cut.
   Empty means: missing, blank, or a placeholder ("-", "null", "[]", ...).

2. Working days (Saturday = 0 ... Thursday = 5, Friday = 6)
   - A range: ``شنبه تا چهارشنبه`` -> Sat, Sun, Mon, Tue, Wed. A range may wrap
     around the week end (``چهارشنبه تا شنبه``).
   - A list: ``شنبه و دوشنبه و چهارشنبه`` or ``شنبه، یکشنبه`` -> those days.
   - A single day, with or without the plural ``ها``.
   - ``به جز جمعه`` / ``غیر از جمعه`` -> all days except those.
   - ``تعطیل``: ``پنجشنبه ها تعطیل`` -> that day is not worked.
   - ``تمام روزهای هفته`` / ``7 روز هفته`` -> all 7 days.
   - ``N روز در هفته`` -> N days, but WHICH days is unknown (so Thursday is unknown).
   - NOT used as "every day": ``همه روزه`` and ``هر روز`` (too ambiguous, see
     docs/Working_Hours_Parser.md).

3. Start and end time of one range
   Formats: ``8 الی 17``, ``8 تا 17``, ``8-17``, ``8:30 تا 17:30``, ``8.30 تا 17.30``,
   ``8 و نیم``, ``۸ صبح تا ۵ بعدازظهر``, ``ساعت هشت صبح تا پنج عصر``.
   - Clock words: صبح/بامداد = AM, ظهر = noon, عصر/بعدازظهر = PM, شب = night.
   - Hours must be 0-24 and minutes 0-59. Anything else is not a time.
   - A range followed by a unit (``8 تا 12 ساعت``, ``20 تا 30 سال``, ``5 تا 10 درصد``)
     is a quantity, not a clock range, and is ignored.
   - End smaller than start:
       * start >= 17  -> the shift crosses midnight (22 to 6 = 8 h, night shift).
       * start <= 12 and end <= 12, no clock word on the end -> end is an afternoon
         time written on a 12-hour clock (``8 تا 5`` = 8 to 17).
       * anything else (``14 تا 6``) -> not a valid range (no guess).
   - Start equal to end is not a valid range.

4. Daily hours
   - One range: end - start. Several ranges of the same days (``8 تا 12 و 14 تا 18``)
     are a split shift: the lengths are ADDED (the gap is not counted).
   - Overlapping ranges for the same days are a conflict -> daily hours missing.
   - If the ranges are shifts (named with ``شیفت`` or joined by ``یا``) they are
     alternatives, not a sum: daily = the shift length if all shifts are within
     30 minutes of each other, otherwise missing.
   - LUNCH / BREAK: only a break whose length is WRITTEN is subtracted
     (``1 ساعت استراحت``, ``45 دقیقه ناهار``, or a range ``12 تا 13 ناهار`` inside the
     work range). It is subtracted only from days of 6 hours or more. A break that
     is not measured (``ناهار رایگان``, ``با احتساب ناهار``) changes nothing.

5. Weekly hours = sum of the hours of every working day.
   With the same hours on every day this is working days x daily hours.
   An explicit ``هفته ای 44 ساعت`` is used only if nothing better exists.
   Weekly hours is missing whenever the days or the hours of any day are unknown.

6. Monthly hours
   - main:  ``monthly_hours = weekly_hours x 4.33``
   - alt:   ``monthly_hours_alt = 22 x daily_hours`` (daily_hours = a normal day;
     it needs only the daily hours, not the days). Used for the sensitivity check.
   - If the text gives monthly hours directly, both columns hold that number.

7. Thursday (many offices work half a day on Thursday)
   - Thursday with its own written hours: those hours are used.
   - Thursday written as ``نیم روز`` / ``نصف روز`` / ``تا ظهر`` with no hours: the
     day counts as HALF of a normal day (0.5 x daily hours).
   - Thursday written as ``تا ساعت 13`` with no start: the start of the normal day
     is used (``8 تا 17`` + ``تا 13`` -> 5 h).
   - A half day counts as ONE working day in ``work_days_per_week`` but adds only its
     own (shorter) hours to ``weekly_hours``. So ``work_days x daily`` can be larger
     than ``weekly_hours`` when there is a half day. This is on purpose.
   - ``has_thursday_half_day = 1`` when Thursday hours <= 75 % of a normal day.
   - ``has_thursday_off = 1`` when Thursday is not worked. Unknown (missing) when
     the days are not known.

8. Night shift
   ``has_night_shift = 1`` if the text says ``شیفت شب`` / ``شب کاری`` / ``نوبت شب`` or if a
   work range has 3 hours or more inside 22:00-06:00 (this includes ranges that cross
   midnight). ``بدون شیفت شب`` does not count. 0 only when clock hours or a shift name
   are known and show no night work. Otherwise missing.

9. Rotating shift
   ``has_rotating_shift = 1`` if two or more different shifts are named (morning,
   evening, night), or the text uses words like ``شیفتی``, ``در گردش``, ``چرخشی``,
   ``نوبت کاری``, ``شیفت بندی``, or a pattern such as ``14 روز کار 14 روز استراحت``,
   or the word ``شیفت`` alone without a fixed shift. ``شیفت ثابت`` and a single shift
   (``شیفت صبح``) are NOT rotating. 0 only when clock hours or a shift name are known.

10. Status (``hours_parse_status``)
    - ``empty_text``    no text
    - ``parsed``        weekly hours (and monthly hours) were obtained
    - ``partly_parsed`` something was read (days, daily hours, a flag) but weekly hours
                        could not be obtained
    - ``failed``        there is text but nothing could be read

11. The parser never raises. Any internal error returns ``failed``.
"""

from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field

from src.persian_text import normalize_persian_text

# ---------------------------------------------------------------------------
# Constants (every number used by a rule lives here, with its meaning)
# ---------------------------------------------------------------------------
WEEKS_PER_MONTH = 4.33            # main rule: monthly = weekly x 4.33
ALT_WORKING_DAYS_PER_MONTH = 22   # alt rule:  monthly_alt = 22 x daily
HALF_DAY_FACTOR = 0.5             # a half day without written hours = 0.5 x daily
THURSDAY_HALF_MAX_RATIO = 0.75    # Thursday <= 75 % of a normal day -> half day
BREAK_MIN_DAY_HOURS = 6.0         # a written break is subtracted only from days >= 6 h
NIGHT_WINDOW = ((0.0, 6.0), (22.0, 30.0))  # 22:00-06:00 (second window = next day 00-06)
NIGHT_MIN_OVERLAP_HOURS = 3.0     # hours inside the night window to call it night work
SHIFT_ALT_TOLERANCE_HOURS = 0.5   # shifts of different length by more than this -> missing
MAX_TEXT_LEN = 3000

# Suspicious-value limits (Issue 5, task 5)
SUSPICIOUS_WEEKLY_MIN = 5
SUSPICIOUS_WEEKLY_MAX = 100
SUSPICIOUS_DAILY_MAX = 16

SAT, SUN, MON, TUE, WED, THU, FRI = range(7)
ALL_DAYS = frozenset(range(7))

STATUS_PARSED = "parsed"
STATUS_PARTLY = "partly_parsed"
STATUS_FAILED = "failed"
STATUS_EMPTY = "empty_text"
STATUS_VALUES = (STATUS_PARSED, STATUS_PARTLY, STATUS_FAILED, STATUS_EMPTY)

#: output columns of the parser, in the order they are added to the feature table
HOURS_COLUMNS = [
    "work_days_per_week",
    "daily_hours",
    "weekly_hours",
    "monthly_hours",
    "monthly_hours_alt",
    "has_night_shift",
    "has_thursday_off",
    "has_thursday_half_day",
    "has_rotating_shift",
    "hours_parse_status",
]

#: texts that mean "no text" (compared after strip + lower case); also used by hours_tools
PLACEHOLDERS = {"", "[]", "{}", "null", "none", "nan", "-", "--", "---", "n/a", "na", "نامشخص", "ندارد", "."}

# ---------------------------------------------------------------------------
# Regex building blocks
# ---------------------------------------------------------------------------
# Persian / Arabic LETTERS only. The whole 0600-06FF block is not used because it also holds
# the Persian comma "،", the semicolon "؛" and the digits, which must count as word borders.
_AR = "\u0621-\u063A\u0641-\u064A\u0671-\u06D3"
_NB = f"(?<![{_AR}])"          # not preceded by a Persian letter
_NA = f"(?![{_AR}])"           # not followed by a Persian letter

_DAY_TAG = {SAT: "SAT", SUN: "SUN", MON: "MON", TUE: "TUE", WED: "WED", THU: "THU", FRI: "FRI"}
_TAG_DAY = {v: k for k, v in _DAY_TAG.items()}

# English names: (full name, abbreviation). (?<!<) and (?!>) stop them from matching a <TAG> again.
_EN_DAYS = {SAT: ("saturday", "sat"), SUN: ("sunday", "sun"), MON: ("monday", "mon"), TUE: ("tuesday", "tues?"),
            WED: ("wednesday", "wed"), THU: ("thursday", "thurs?"), FRI: ("friday", "fri")}

# order matters: English full names, then English abbreviations, then Persian compound names, plain "شنبه" last
_DAY_SUBS = (
    [(re.compile(rf"(?<!<)\b{full}s?\b(?!>)", re.I), d) for d, (full, _) in _EN_DAYS.items()]
    + [(re.compile(rf"(?<!<)\b{ab}\.(?![A-Za-z])|(?<!<)\b{ab}\b(?!>)", re.I), d) for d, (_, ab) in _EN_DAYS.items()]
) + [
    # Persian weekday names (compound first, including common typos)
    (re.compile(rf"{_NB}یک\s*شنبه{_NA}"), SUN),
    (re.compile(rf"{_NB}دو\s*شنبه{_NA}"), MON),
    (re.compile(rf"{_NB}سه\s*شنبه{_NA}"), TUE),
    (re.compile(rf"{_NB}(?:چهار\s*شنبه|چهتر\s*شنبه|چهار\s*شنه){_NA}"), WED),
    (re.compile(rf"{_NB}(?:پنج\s*شنبه|پنچ\s*شنبه|پنج\s*نبه){_NA}"), THU),
    (re.compile(rf"{_NB}(?:جمعه|آدینه){_NA}"), FRI),
    (re.compile(rf"{_NB}شنبه{_NA}"), SAT),
]
_DAY_PLURAL = re.compile(rf"(<[A-Z]{{3}}>)\s*(?:ها|های){_NA}")

# clock words -> tags (applied after the day names, so "پنج شنبه" is gone)
_MARK_SUBS = [
    (re.compile(rf"{_NB}بعد\s*از\s*ظهر{_NA}"), " PM "),      # also بعدازظهر, بعداز ظهر, بعد ازظهر
    (re.compile(rf"{_NB}عصر{_NA}"), " PM "),
    (re.compile(rf"{_NB}(?:صبح|بامداد){_NA}"), " AM "),
    (re.compile(rf"{_NB}ظهر{_NA}"), " NOON "),
    (re.compile(rf"{_NB}شب{_NA}"), " NIGHT "),
    (re.compile(r"(?<![A-Za-z])p\.?m\.?(?![A-Za-z])", re.I), " PM "),
    (re.compile(r"(?<![A-Za-z])a\.?m\.?(?![A-Za-z])", re.I), " AM "),
]

_WORD_NUM = {
    "یک": 1, "دو": 2, "سه": 3, "چهار": 4, "پنج": 5, "شش": 6, "هفت": 7, "هشت": 8,
    "نه": 9, "ده": 10, "یازده": 11, "دوازده": 12, "سیزده": 13, "چهارده": 14,
    "پانزده": 15, "شانزده": 16, "هفده": 17, "هجده": 18, "نوزده": 19, "بیست": 20,
}
_WORD_ALT = "|".join(sorted(_WORD_NUM, key=len, reverse=True))
# a number written in words is converted only in a clear clock context
_WORD_AFTER_SAAT = re.compile(rf"ساعت\s+({_WORD_ALT}){_NA}")
_WORD_BEFORE_MARK = re.compile(rf"{_NB}({_WORD_ALT})\s+(?=(?:AM|PM|NOON|NIGHT)\b)")

_CONN = r"(?:تا|الی|لغایت|to|till|until|-|–|—|_|~)"
_MK = r"(?:AM|PM|NOON|NIGHT)"


def _time_body(i: int) -> str:
    return (
        rf"(?:(?P<pre{i}>{_MK})\s*)?(?:ساعت\s*)?(?P<h{i}>\d{{1,2}})"
        rf"(?:\s*:\s*(?P<m{i}>\d{{2}})|[٫.](?P<m{i}b>\d{{2}})|\s*/\s*(?P<m{i}c>\d{{2}}))?"
        rf"(?:\s*و\s*(?P<f{i}>نیم|ربع))?(?:\s*(?P<post{i}>{_MK}))?"
    )


_RANGE_RE = re.compile(
    rf"(?<![\d:./٫]){_time_body(1)}\s*{_CONN}\s*{_time_body(2)}(?![\d:٫])"
)
# "تا 13" with no start time (used for "پنجشنبه ها تا ساعت 13")
_END_ONLY_RE = re.compile(
    rf"{_NB}(?:تا|الی|لغایت)\s*(?:ساعت\s*)?(?P<h>\d{{1,2}})(?:\s*:\s*(?P<m>\d{{2}}))?(?:\s*(?P<post>{_MK}))?(?![\d:٫])"
)

# words after a range that show it is a quantity, not clock times
_QUANTITY_AFTER = re.compile(
    rf"^\s*(?:ساعت|ساعته|روز|نفر|سال|ساله|درصد|%|ماه|هفته|میلیون|تومان|ریال|هزار|عدد|دقیقه|کیلو|متر|بار|مورد|شناور){_NA}(?!\s*ای{_NA})"
)
_QUANTITY_BEFORE = re.compile(
    rf"(?:سن|سابقه|حقوق|پاداش|پورسانت|کمیسیون|متراژ|تعداد|درصد|تلفن|تماس)\s*:?\s*$"
)

_DAYRANGE_RE = re.compile(rf"<(?P<a>[A-Z]{{3}})>\s*{_CONN}\s*<(?P<b>[A-Z]{{3}})>")
_DAY_RE = re.compile(r"<(?P<d>[A-Z]{3})>")
_OFF_RE = re.compile(rf"{_NB}تعطیل(?:ی)?{_NA}")
_EXCEPT_RE = re.compile(rf"{_NB}(?:غیر\s*از|بغیر\s*از|به\s*جز|بجز|به\s*استثنای|مگر){_NA}")
_ALLWEEK_RE = re.compile(
    rf"{_NB}(?:(?:تمام|همه|کل)\s*(?:ی\s*)?(?:روزهای|روز\s*های|ایام)\s*هفته|(?:تمام|کل)\s*هفته|هفت\s*روز\s*(?:در\s*)?هفته)"
    r"|(?<![\d:./])7\s*روز\s*(?:در\s*)?هفته"
)
_NDAYS_RE = re.compile(
    rf"(?<![\d:./])(?P<n>[1-7])\s*روز(?:\s*کاری)?\s*(?:در\s*)?(?:هفته|هفته\s*ای){_NA}"
    rf"|{_NB}هفته\s*ای\s*(?P<n2>[1-7])\s*روز{_NA}"
    rf"|{_NB}(?P<w>یک|دو|سه|چهار|پنج|شش)\s*روز(?:\s*کاری)?\s*(?:در\s*)?(?:هفته|هفته\s*ای){_NA}"
    rf"|(?<![\d:./])(?P<n3>[1-7])\s*روز\s*کاری{_NA}"
    r"|(?<![\d:./])(?P<n4>[1-7])\s*(?i:days?)\b"
)
_HALF_RE = re.compile(rf"{_NB}(?:نیم\s*روز|نصف\s*روز|نیمه\s*روز|نیمه\s*وقت|پاره\s*وقت|تا\s*NOON){_NA}")
_THU_HOURS_RE = re.compile(r"<THU>\s*(\d+(?:\.\d+)?)\s*ساعت")
_DAYS_OFF_PER_WEEK_RE = re.compile(rf"(?<![\d:./])([1-3])\s*روز\s*(?:آف|اف|استراحت|تعطیل)\s*(?:در\s*هفته)?{_NA}")
# "پنجشنبه ها در صورت نیاز" / "پنجشنبه با احتساب اضافه کاری": a Thursday clause with an overtime or
# "if needed" word and NO clock hours is not a regular working day, so it is removed.
# The clause ends at a digit, bracket or separator, so the match never swallows the rest of the text.
# If clock hours follow the clause, it is kept (see _prepare) and those hours count.
_CLAUSE = r"[^\d()\-.،,؛/]"
_OPT_THU_OVERTIME_RE = re.compile(
    rf"\(?\s*{_NB}پنج\s*شنبه(?:\s*ها)?\s*:?{_CLAUSE}*?"
    rf"(?:اضافه\s*کار|(?:در\s*صورت|بنا\s*به|بنا\s*بر|بنابر|بر\s*حسب)\s*(?:نیاز|ضرورت|لزوم)){_CLAUSE}*\)?"
)
# "2 تا 3 روز در هفته": a number range right before "N روز" means the day count is not one number
_COUNT_RANGE_BEFORE = re.compile(
    rf"(?:(?<![\d:./])[1-7]|{_NB}(?:یک|دو|سه|چهار|پنج|شش))\s*(?:تا|الی|-|–)\s*$"
)

# explicit hour counts
_NUM = r"(\d{1,3}(?:\.\d+)?)"
# "8 ساعت در روز" after "در هفته" is a daily number, so a weekly number must not be followed by it
_NOT_DAILY_AFTER = rf"(?!\s*(?:کار(?:ی)?\s*)?(?:در\s*)?(?:روز|روزانه){_NA})"
_EXPLICIT = {
    "weekly": [
        re.compile(rf"{_NB}(?:هفته\s*ای|هفتگی|در\s*هفته)\s*{_NUM}\s*ساعت{_NOT_DAILY_AFTER}"),
        re.compile(rf"(?<![\d:./]){_NUM}\s*ساعت(?:\s*کار(?:ی)?)?\s*(?:در\s*)?(?:هفته|هفتگی){_NA}"),
    ],
    "monthly": [
        re.compile(rf"{_NB}(?:ماهانه|ماهیانه|ماهی|در\s*ماه)\s*{_NUM}\s*ساعت"),
        re.compile(rf"(?<![\d:./]){_NUM}\s*ساعت(?:\s*کار(?:ی)?)?\s*(?:در\s*)?(?:ماه|ماهانه|ماهیانه){_NA}"),
    ],
    "daily": [
        re.compile(rf"{_NB}(?:روزانه|روزی|هر\s*روز|در\s*روز)\s*(\d{{1,2}}:\d{{2}}|{_NUM})\s*ساعت"),
        re.compile(rf"(?<![\d:./])(\d{{1,2}}:\d{{2}}|{_NUM})\s*ساعت(?:\s*کار(?:ی)?)?\s*(?:در\s*)?(?:روز|روزانه){_NA}"),
        re.compile(rf"{_NB}(?:شیفت(?:\s*های|های)?|نوبت\s*کار(?:ی)?)\s*(\d{{1,2}}(?:\.\d+)?)\s*ساعت(?:ی|ه){_NA}"),
        re.compile(rf"(?<![\d:./])(\d{{1,2}}(?:\.\d+)?)\s*ساعت(?:ی|ه)\s*(?:شیفتی|شیفت|نوبت){_NA}"),
        re.compile(r"(?<![\d:./])(\d{1,2}:\d{2})\s*(?i:h|hrs?|hours?)\b"),
    ],
}

# break length that is written down
_BREAK_WORD = r"(?:استراحت|ناهار|نهار|پذیرایی|نماز)"
_DUR_NUM = r"(?P<n>\d+(?:\.\d+)?|نیم|یک|دو|سه|ربع)"
_BREAK_DUR_RES = [
    re.compile(rf"{_DUR_NUM}\s*(?P<u>ساعت|دقیقه)(?P<half>\s*و\s*نیم)?\s*(?:وقت\s*|زمان\s*)?{_BREAK_WORD}"),
    re.compile(rf"{_BREAK_WORD}(?:\s*به\s*مدت)?\s*:?\s*{_DUR_NUM}\s*(?P<u>ساعت|دقیقه)(?P<half>\s*و\s*نیم)?"),
]
_BREAK_NEAR_BEFORE = re.compile(rf"{_BREAK_WORD}\s*[:(\-]?\s*$")
_BREAK_NEAR_AFTER = re.compile(rf"^\s*[)\-:]?\s*{_BREAK_WORD}")

# shifts and rotation
_SHIFT_WORD = re.compile(rf"{_NB}(?:شیفت(?:ها|های)?|نوبت(?:ها|های)?){_NA}")
_NO_SHIFT = re.compile(
    rf"{_NB}(?:بدون|فاقد|بی)\s*(?:شیفت\s*بندی|شیفت\s*شب|شب\s*کاری|شب\s*کار|نوبت\s*کاری|شیفت|نوبت)"
    rf"|{_NB}(?:شیفت\s*بندی|شیفت|شب\s*کاری|نوبت\s*کاری)\s*ندارد"
)
_FIXED_SHIFT = re.compile(rf"{_NB}(?:شیفت|نوبت)\s*(?:های\s*)?ثابت|ثابت\s*(?:شیفت|نوبت)")
_TYPE_WORDS = {
    "M": re.compile(rf"{_NB}(?:صبح|روز|روزکار|صبحکار){_NA}"),
    "E": re.compile(rf"{_NB}(?:عصر|بعدازظهر|بعد\s*از\s*ظهر|عصرکار){_NA}"),
    "N": re.compile(rf"{_NB}(?:شب|شبانه|شبکار){_NA}"),
}
_NIGHT_WORK_RE = re.compile(rf"{_NB}(?:شب\s*کاری|شب\s*کار|شبکار|شیفت\s*شبانه|کار\s*شبانه){_NA}")
_ROTATION_RE = re.compile(
    rf"{_NB}(?:در\s*گردش|گردشی|چرخشی|چرخه\s*ای|شیفتی|شیفت\s*بندی|نوبت\s*کاری|نوبت\s*کار|نوبتی|به\s*صورت\s*شیفت"
    rf"|شیفت\s*های\s*(?:مختلف|متفاوت|متغیر)|شیفت\s*متغیر|شیفت\s*های|شیفتهای){_NA}"
)
_WORK_REST_RE = re.compile(r"(\d+)\s*روز\s*کار\s*(?:و|،)?\s*(\d+)\s*روز\s*(?:استراحت|مرخصی|تعطیل)")
_VAGUE_RE = re.compile(
    rf"{_NB}(?:توافق|توافقی|منعطف|انعطاف|آزاد|دلخواه|متغیر|طبق\s*قرارداد|قرارداد){_NA}|قابل\s*توافق"
)

_OR_RE = re.compile(rf"{_NB}یا{_NA}")
# text between two day mentions that still means "the same list of days": spaces, "،", ",", "و", ":", brackets
_JOIN_GAP_RE = re.compile(r"^(?:[\s،,:()]|و(?![\u0621-\u06D3]))*$")
# "every other week" qualifiers: the weekly total cannot be computed from the hours alone
_ALTERNATING_RE = re.compile(
    rf"{_NB}(?:یک\s*در\s*میان|یکی\s*در\s*میان|در\s*میان|درمیان|هفته\s*در\s*میان|یک\s*هفته\s*در\s*میان){_NA}"
)


# ---------------------------------------------------------------------------
# Small data classes
# ---------------------------------------------------------------------------
@dataclass
class _Range:
    start: float
    end: float          # absolute end (can be > 24 when crossing midnight)
    hours: float
    span: tuple
    or_prev: bool = False
    is_break: bool = False

    @property
    def night_overlap(self) -> float:
        return _night_overlap(self.start, self.hours)


@dataclass
class _Event:
    kind: str           # days, time, off, except, half, endonly
    start: int
    end: int
    payload: object = None


@dataclass
class _Group:
    days: set | None = None
    ranges: list = field(default_factory=list)
    off: bool = False
    half: bool = False
    endonly: float | None = None
    except_days: set = field(default_factory=set)
    time_first: bool = False
    closed: bool = False


# ---------------------------------------------------------------------------
# Time helpers
# ---------------------------------------------------------------------------
def _night_overlap(start: float, hours: float) -> float:
    """Hours of the interval [start, start + hours] that fall in 22:00-06:00."""
    end = start + hours
    total = 0.0
    for a, b in NIGHT_WINDOW:
        total += max(0.0, min(end, b) - max(start, a))
    return total


def _to_hour(h, m, frac, marker):
    """Clock reading -> hours since midnight (float), or None if it is not a valid time."""
    h = int(h)
    mm = int(m) if m is not None else 0
    if frac == "نیم":
        mm = 30
    elif frac == "ربع":
        mm = 15
    if h > 24 or mm > 59 or (h == 24 and mm > 0):
        return None
    value = h + mm / 60.0
    if marker is None:
        return value
    if marker == "AM":
        return value if h < 12 else None            # "12 صبح" and "17 صبح" are not clear
    if marker == "PM":
        if h < 12:
            return value + 12
        return value if h <= 24 else None
    if marker == "NOON":
        if 1 <= h <= 4:
            return value + 12
        return value
    if marker == "NIGHT":
        if h == 12:
            return 24.0 + mm / 60.0
        if 6 <= h <= 11:
            return value + 12
        return value                                 # 1-5 = after midnight, 13+ as written
    return value


def _range_length(s: float, e: float, end_has_marker: bool, start_marker: str | None = None, end_marker: str | None = None):
    """Length in hours of a range, or None if the range is not valid (rule 3)."""
    if e > s:
        d = e - s
    elif e < s and (s >= 17 or (start_marker in ("PM", "NIGHT") and end_marker == "AM")):
        d = e + 24 - s                               # crosses midnight
    elif e < s and s <= 12 and e <= 12 and not end_has_marker:
        d = e + 12 - s                               # 12-hour clock afternoon end
    else:
        return None
    if d <= 0 or d > 24:
        return None
    return d


# ---------------------------------------------------------------------------
# Step 1: cleaning
# ---------------------------------------------------------------------------
def _is_empty(text) -> bool:
    """True for None, NaN, pd.NA / pd.NaT and placeholder strings ('-', 'null', '[]' ...)."""
    if isinstance(text, str):
        return text.strip().lower() in PLACEHOLDERS
    try:
        return bool(text is None or text != text)   # NaN and NaT are not equal to themselves
    except TypeError:                               # bool(pd.NA) raises: pd.NA is missing too
        return True


def _prepare(text: str) -> tuple[str, str]:
    """Return (base, marked). base = days as tags; marked = base + clock words as tags."""
    text = normalize_persian_text(text[:MAX_TEXT_LEN]).replace("<", " ").replace(">", " ")
    text = _NO_SHIFT.sub(" ", text)
    text = _OPT_THU_OVERTIME_RE.sub(
        lambda m: m.group(0) if re.match(r"\s*\d", m.string[m.end():]) else " ", text
    )
    # split connector glued directly to a day name (e.g. "تاچهارشنبه")
    text = re.sub(
        rf"({_NB}(?:تا|الی|لغایت))((?:یک|دو|سه|چهار|چهتر|پنج|پنچ)\s*شنه|(?:یک|دو|سه|چهار|چهتر|پنج|پنچ)?\s*شنبه|پنج\s*نبه|جمعه|آدینه)",
        r"\1 \2",
        text,
    )
    # remove stray colons not separating two digits (e.g. "ساعت :8:00", "پنجشنبه:9:00", "تا :13:00")
    text = re.sub(r"(?<!\d):|:(?!\d)", " ", text)
    # normalize compact 4-digit clock time right after a range connector (e.g. "7:30 الی 1630")
    text = re.sub(r"((?:تا|الی|لغایت|to|-)\s*)([01]\d|2[0-4])(00|15|30|45)(?!\d)", r"\1\2:\3", text)
    for pattern, day in _DAY_SUBS:
        text = pattern.sub(f" <{_DAY_TAG[day]}> ", text)
    text = _DAY_PLURAL.sub(r"\1", text)
    text = re.sub(r"\s+", " ", text).strip()
    base = text
    marked = text
    for pattern, tag in _MARK_SUBS:
        marked = pattern.sub(tag, marked)
    marked = _WORD_AFTER_SAAT.sub(lambda m: f"ساعت {_WORD_NUM[m.group(1)]}", marked)
    marked = _WORD_BEFORE_MARK.sub(lambda m: f"{_WORD_NUM[m.group(1)]} ", marked)
    marked = re.sub(r"\s+", " ", marked).strip()
    return base, marked


# ---------------------------------------------------------------------------
# Step 2: find the pieces
# ---------------------------------------------------------------------------
def _find_time_ranges(marked: str, night_kw: bool = False):
    """Return (ranges, rejected_spans). Break ranges are flagged with is_break."""
    ranges, rejected = [], []
    for m in _RANGE_RE.finditer(marked):
        span = m.span()
        before, after = marked[: span[0]], marked[span[1]:]
        if _QUANTITY_AFTER.match(after) or _QUANTITY_BEFORE.search(before[-14:]):
            rejected.append(span)
            continue

        def one(i):
            m_ = m.group(f"m{i}") or m.group(f"m{i}b") or m.group(f"m{i}c")
            marker = m.group(f"post{i}") or m.group(f"pre{i}")
            return _to_hour(m.group(f"h{i}"), m_, m.group(f"f{i}"), marker), marker

        s, s_mark = one(1)
        e, e_mark = one(2)
        if s is None or e is None:
            rejected.append(span)
            continue
        # RTL-reversed daytime office range (e.g. "17:30 - 8:00" or "17-8/15")
        if (
            e < s
            and s_mark is None
            and e_mark is None
            and not night_kw
            and 17.0 <= s <= 20.0
            and 6.0 <= e <= 11.0
            and (e + 24.0 - s) >= 13.5
        ):
            s, e = e, s
        length = _range_length(s, e, e_mark is not None, start_marker=s_mark, end_marker=e_mark)
        if length is None:
            rejected.append(span)
            continue
        end_abs = s + length
        ranges.append(_Range(start=s, end=end_abs, hours=length, span=span))

    # a range is a BREAK only if a break word touches it and a bigger range contains it
    for r in ranges:
        b, a = marked[: r.span[0]][-12:], marked[r.span[1]:][:12]
        if _BREAK_NEAR_BEFORE.search(b) or _BREAK_NEAR_AFTER.search(a):
            for other in ranges:
                if other is not r and other.start <= r.start and other.end >= r.end and other.hours > r.hours:
                    r.is_break = True
                    break

    # "یا" between two neighbouring ranges -> alternatives
    work = [r for r in ranges if not r.is_break]
    for prev, cur in zip(work, work[1:]):
        gap = marked[prev.span[1]: cur.span[0]]
        if _OR_RE.search(gap) and len(gap) <= 12:
            cur.or_prev = True
    return ranges, rejected


def _expand_day_range(a: int, b: int) -> set:
    if a <= b:
        return set(range(a, b + 1))
    return set(range(a, 7)) | set(range(0, b + 1))   # wraps around the week end


def _find_events(marked: str, ranges, rejected):
    """All schedule events in text order (days, time ranges, off, except, half, end-only)."""
    events: list[_Event] = []
    taken: list[tuple[int, int]] = []

    def free(span):
        return all(span[1] <= a or span[0] >= b for a, b in taken)

    # --- days (work on `marked`, because it keeps the same day tags as `base`)
    for m in _DAYRANGE_RE.finditer(marked):
        d = _expand_day_range(_TAG_DAY[m.group("a")], _TAG_DAY[m.group("b")])
        events.append(_Event("days", m.start(), m.end(), d))
        taken.append(m.span())
    for m in _DAY_RE.finditer(marked):
        if free(m.span()):
            events.append(_Event("days", m.start(), m.end(), {_TAG_DAY[m.group("d")]}))
            taken.append(m.span())

    # --- all-week and N-days words are day information too
    n_days_stated = None
    for m in _ALLWEEK_RE.finditer(marked):
        if free(m.span()):
            events.append(_Event("days", m.start(), m.end(), set(ALL_DAYS)))
            taken.append(m.span())
    for m in _NDAYS_RE.finditer(marked):
        if not free(m.span()) or _COUNT_RANGE_BEFORE.search(marked[: m.start()]):
            continue
        if m.group("w"):
            n = {"یک": 1, "دو": 2, "سه": 3, "چهار": 4, "پنج": 5, "شش": 6}[m.group("w")]
        else:
            n = int(m.group("n") or m.group("n2") or m.group("n3") or m.group("n4"))
        n_days_stated = n if n_days_stated in (None, n) else -1   # -1 = two different numbers
        taken.append(m.span())

    # --- time ranges (breaks are not schedule events)
    for r in ranges:
        if not r.is_break:
            events.append(_Event("time", r.span[0], r.span[1], r))
            taken.append(r.span)
    for r in ranges:
        if r.is_break:
            taken.append(r.span)
    taken.extend(rejected)

    # --- off, except, half, end-only
    for m in _OFF_RE.finditer(marked):
        events.append(_Event("off", m.start(), m.end()))
    for m in _EXCEPT_RE.finditer(marked):
        events.append(_Event("except", m.start(), m.end()))
    for m in _HALF_RE.finditer(marked):
        if free(m.span()):
            events.append(_Event("half", m.start(), m.end()))
            taken.append(m.span())
    for m in _END_ONLY_RE.finditer(marked):
        if not free(m.span()):
            continue
        mm = _to_hour(m.group("h"), m.group("m"), None, m.group("post"))
        if mm is not None:
            events.append(_Event("endonly", m.start(), m.end(), mm))
            taken.append(m.span())

    events.sort(key=lambda e: (e.start, -(e.end - e.start)))
    return events, n_days_stated


_EXPLICIT_MAX = {"weekly": 168.0, "monthly": 744.0, "daily": 24.0}   # hours in a week / month / day


def _explicit_counts(marked: str) -> dict:
    """Hour counts written as numbers ('هفته ای 44 ساعت', '8 ساعت در روز'): {'weekly'|'monthly'|'daily': hours}."""
    found = {}
    for key, rxs in _EXPLICIT.items():
        for rx in rxs:
            m = rx.search(marked)
            if not m:
                continue
            raw = m.group(1)
            if ":" in raw:                                   # "8:45 ساعت" = 8.75 h
                hh, mm = (int(x) for x in raw.split(":", 1))
                val = round(hh + mm / 60.0, 4) if mm <= 59 else None
            else:
                val = float(raw)
            if val is not None and 0 < val <= _EXPLICIT_MAX[key]:
                found[key] = val
                break
    return found


def _find_breaks(marked: str, ranges) -> float:
    """Total length (hours) of breaks whose length is written down (rule 4)."""
    words = {"نیم": 0.5, "یک": 1.0, "دو": 2.0, "سه": 3.0, "ربع": 0.25}
    total = 0.0
    used = []
    for rx in _BREAK_DUR_RES:
        for m in rx.finditer(marked):
            if any(not (m.end() <= a or m.start() >= b) for a, b in used):
                continue
            n, unit = m.group("n"), m.group("u")
            if n in words:
                if unit == "دقیقه":
                    continue                      # "یک دقیقه" is not a break length
                val = words[n]
            else:
                val = float(n) if unit == "ساعت" else float(n) / 60.0
            if m.group("half"):
                val += 0.5
            if 5 / 60 <= val <= 3:                # between 5 minutes and 3 hours
                total += val
                used.append(m.span())
    for r in ranges:
        if r.is_break:
            total += r.hours
    return round(total, 4)


# ---------------------------------------------------------------------------
# Step 3: group days and hours
# ---------------------------------------------------------------------------
def _build_groups(events, marked: str = "") -> list[_Group]:
    groups: list[_Group] = []
    cur: _Group | None = None
    except_mode = False
    last_days_end = None   # end position of the last day mention, to test if a new one is in the same list

    def joined(ev) -> bool:
        if last_days_end is None or not marked:
            return True
        return bool(_JOIN_GAP_RE.match(marked[last_days_end: ev.start]))

    def flush():
        nonlocal cur
        if cur is not None and (cur.days is not None or cur.ranges or cur.off or cur.half
                                or cur.endonly is not None or cur.except_days):
            groups.append(cur)
        cur = None

    for ev in events:
        if ev.kind not in ("days", "except"):
            except_mode = False
        if ev.kind == "except":
            except_mode = True
            continue
        if ev.kind == "days":
            days = set(ev.payload)
            if except_mode:
                if cur is None:
                    cur = _Group()
                cur.except_days |= days
                continue
            if cur is None:
                cur = _Group(days=days)
            elif cur.off:
                if joined(ev):
                    cur.days = (cur.days or set()) | days
                else:
                    flush()
                    cur = _Group(days=days)
            elif cur.days is None:                      # ranges came first: "8 تا 17 شنبه تا چهارشنبه"
                cur.days = days
                cur.time_first = True
                cur.closed = True
            elif cur.ranges or cur.half or cur.endonly is not None:
                flush()
                cur = _Group(days=days)
            elif joined(ev):                            # a list of days
                cur.days |= days
            else:
                flush()
                cur = _Group(days=days)
            last_days_end = ev.end
        elif ev.kind == "time":
            if cur is None:
                cur = _Group(ranges=[ev.payload])
            elif cur.off or cur.closed:
                flush()
                cur = _Group(ranges=[ev.payload])
            else:
                cur.ranges.append(ev.payload)
        elif ev.kind == "off":
            if cur is not None and cur.days and not cur.ranges and not cur.off and not cur.half:
                cur.off = True
                flush()
            else:
                flush()
                cur = _Group(off=True)
        elif ev.kind == "half":
            if cur is not None and cur.days and not cur.ranges and not cur.off:
                cur.half = True
                flush()
            elif cur is not None and cur.time_first and cur.days and cur.ranges and not cur.off:
                days = cur.days
                cur.days, cur.time_first, cur.closed = None, False, False
                flush()
                groups.append(_Group(days=days, half=True))
        elif ev.kind == "endonly":
            if cur is not None and cur.days and not cur.ranges and not cur.off:
                cur.endonly = ev.payload
                flush()
            elif cur is not None and cur.time_first and cur.days and cur.ranges and not cur.off:
                days = cur.days
                cur.days, cur.time_first, cur.closed = None, False, False
                flush()
                groups.append(_Group(days=days, endonly=ev.payload))
    flush()

    # "9 تا 18 - پنج شنبه 9 تا 14": the last days belong to the LAST range, not the first
    if len(groups) >= 2:
        last, prev = groups[-1], groups[-2]
        if last.days is None and last.ranges and not last.off and prev.time_first and prev.days:
            last.days, prev.days = prev.days, None
            prev.time_first, last.time_first = False, False
    return groups


def _group_hours(g: _Group, breaks: float, shift_alt: bool, notes: list):
    """Hours of one normal day of a group, or None (conflict / unknown)."""
    rs = g.ranges
    if not rs:
        return None
    alt = any(r.or_prev for r in rs[1:]) or (shift_alt and len(rs) >= 2)
    if alt:
        lengths = [r.hours for r in rs]
        if max(lengths) - min(lengths) <= SHIFT_ALT_TOLERANCE_HOURS:
            h = sum(lengths) / len(lengths)
        else:
            notes.append("shifts_differ")
            return None
    else:
        ordered = sorted(rs, key=lambda r: r.start)
        for a, b in zip(ordered, ordered[1:]):
            if b.start < a.end - 1e-9:
                notes.append("overlapping_ranges")
                return None
        h = sum(r.hours for r in rs)
    if breaks and h >= BREAK_MIN_DAY_HOURS and h - breaks > 0:
        h -= breaks
    return round(h, 4)


def _resolve_days(g: _Group):
    if g.days is None and not g.except_days:
        return None
    base = set(g.days) if g.days is not None else set(ALL_DAYS)
    return base - g.except_days


# ---------------------------------------------------------------------------
# Step 4: flags from the words
# ---------------------------------------------------------------------------
def _shift_info(base: str):
    """Return (types, rotating_evidence, night_evidence, shift_mentioned)."""
    text = _NO_SHIFT.sub(" ", base)
    types = set()
    shift_hits = list(_SHIFT_WORD.finditer(text))
    for m in shift_hits:
        window = re.split(r"[.\n؛;]", text[m.end(): m.end() + 30])[0]
        for key, rx in _TYPE_WORDS.items():
            if rx.search(window):
                types.add(key)
    night_kw = bool(_NIGHT_WORK_RE.search(text))
    if night_kw:
        types.add("N")
    rotating = (bool(_ROTATION_RE.search(text)) and not _FIXED_SHIFT.search(text)) or bool(_WORK_REST_RE.search(text))
    if len(types) >= 2:
        rotating = True
    if shift_hits and not types and not _FIXED_SHIFT.search(text):
        rotating = True                                   # "شیفت" alone
    return types, rotating, ("N" in types), bool(shift_hits or night_kw)


# ---------------------------------------------------------------------------
# The parser
# ---------------------------------------------------------------------------
def _blank(status: str, reason: str = "", pattern: str = "") -> dict:
    return {
        "work_days_per_week": None, "daily_hours": None, "weekly_hours": None,
        "monthly_hours": None, "monthly_hours_alt": None,
        "has_night_shift": None, "has_thursday_off": None, "has_thursday_half_day": None,
        "has_rotating_shift": None, "hours_parse_status": status,
        "reason": reason, "pattern": pattern,
    }


def parse_working_hours(text) -> dict:
    """Parse one working-hours text. Never raises. See the module docstring for the rules.

    Returns a dict with the ``HOURS_COLUMNS`` plus ``reason`` (why something is missing)
    and ``pattern`` (which kinds of information the text contained), both for diagnostics.
    """
    try:
        if _is_empty(text):
            return _blank(STATUS_EMPTY, "no_text")
        if not isinstance(text, str):
            text = str(text)
        return _parse(text)
    except Exception as exc:  # the parser must never crash on strange text
        return _blank(STATUS_FAILED, f"internal_error:{type(exc).__name__}")


def _parse(text: str) -> dict:
    base, marked = _prepare(text)
    if not re.search(r"[\w]", base):
        return _blank(STATUS_EMPTY, "no_text")

    types, rotating_kw, night_kw, shift_mentioned = _shift_info(base)
    ranges, rejected = _find_time_ranges(marked, night_kw=night_kw)
    events, n_days_stated = _find_events(marked, ranges, rejected)
    breaks = _find_breaks(marked, ranges)
    work_ranges = [r for r in ranges if not r.is_break]
    notes: list[str] = []

    explicit = _explicit_counts(marked)
    groups = _build_groups(events, marked)
    # with any shift / rotation word, several ranges are different shifts, not a split day
    shift_alt = shift_mentioned or rotating_kw

    # ---- per-day hours --------------------------------------------------
    assigned: dict[int, tuple[float, frozenset]] = {}
    off_days: set[int] = set()
    days_no_hours: set[int] = set()
    half_days: set[int] = set()
    endonly: list[tuple[set, float]] = []
    orphans: list[float] = []
    orphan_conflict = False

    normal_groups, half_groups = [], []
    for g in groups:
        days = _resolve_days(g)
        if g.off:
            off_days |= (days or set())
            continue
        if days is None:
            if g.ranges:
                h = _group_hours(g, breaks, shift_alt, notes)
                if h is None:
                    orphan_conflict = True
                else:
                    orphans.append(h)
            continue
        if g.half:
            half_groups.append((days, g))
        else:
            normal_groups.append((days, g))

    for days, g in normal_groups:
        h = _group_hours(g, breaks, shift_alt, notes)
        if h is None:
            if g.endonly is not None:
                endonly.append((days, g.endonly))
            else:
                days_no_hours |= days
            continue
        fdays = frozenset(days)
        for d in days:
            if d in assigned and abs(assigned[d][0] - h) > 1e-9:
                if fdays < assigned[d][1]:               # a more specific group wins
                    assigned[d] = (h, fdays)
                else:
                    notes.append("day_conflict")
                    days_no_hours.add(d)
                    assigned.pop(d, None)
            elif d not in assigned:
                assigned[d] = (h, fdays)

    # ---- the normal (full) day ------------------------------------------
    regular = None
    if orphans and len(set(round(o, 2) for o in orphans)) == 1 and not orphan_conflict:
        regular = orphans[0]
    elif assigned and not orphans:
        counts = Counter(round(h, 4) for h, _ in assigned.values())
        top = max(counts.values())
        regular = max(h for h, c in counts.items() if c == top)
    elif assigned and orphans:
        notes.append("orphan_and_days")
    elif len(orphans) > 1:
        notes.append("several_unattached_ranges")
    if regular is None and "daily" in explicit and not work_ranges:
        regular = explicit["daily"]

    # end-only Thursday ("تا ساعت 13") needs the start of the normal day
    main_start = None
    if work_ranges:
        starts = Counter(round(r.start, 4) for r in work_ranges)
        main_start = max(starts.items(), key=lambda kv: kv[1])[0]
    for days, end in endonly:
        h = None
        if main_start is not None and end > main_start:
            h = round(end - main_start, 4)
        if h is None:
            days_no_hours |= days
        else:
            for d in days:
                assigned[d] = (h, frozenset(days))

    # half days need a normal day for weekly math, but still tell us Thursday is half-day
    explicit_half_days: set[int] = set()
    for days, g in half_groups:
        explicit_half_days |= days
        if regular is None:
            days_no_hours |= days
            continue
        for d in days:
            if d in assigned and not (frozenset(days) < assigned[d][1]):
                notes.append("day_conflict")
                days_no_hours.add(d)
                assigned.pop(d, None)
                continue
            assigned.pop(d, None)
            half_days.add(d)
    # "پنجشنبه ها 3 ساعت" with no other hours still signals Thursday half-day (<= 5h)
    m_thu_h = _THU_HOURS_RE.search(marked)
    if m_thu_h and THU not in assigned and THU not in half_days:
        th_val = float(m_thu_h.group(1))
        if 0 < th_val <= 5.0:
            explicit_half_days.add(THU)

    # a day that is off cannot also be worked
    for d in off_days:
        assigned.pop(d, None)
        half_days.discard(d)
        days_no_hours.discard(d)

    # ---- numbers ---------------------------------------------------------
    day_info = bool(assigned or half_days or days_no_hours)
    days_set = set(assigned) | half_days | days_no_hours
    all_days_known = day_info and not orphans and not orphan_conflict
    if n_days_stated == -1:
        notes.append("days_conflict")
    n_stated = n_days_stated if n_days_stated and n_days_stated > 0 else None
    if all_days_known and n_stated and len(days_set) != n_stated:
        notes.append("days_conflict")
        all_days_known = False

    # "همه ایام هفته ... ولی 1 روز آف در هفته" -> subtract unnamed off days from 7-day set
    m_off_cnt = _DAYS_OFF_PER_WEEK_RE.search(base) if (all_days_known and len(days_set) == 7 and not off_days) else None
    unnamed_off = int(m_off_cnt.group(1)) if m_off_cnt else 0
    work_days = (len(days_set) - unnamed_off) if all_days_known else (n_stated if not day_info else None)

    hours_by_day = {d: h for d, (h, _) in assigned.items()}
    if regular is not None:
        for d in half_days:
            hours_by_day[d] = round(regular * HALF_DAY_FACTOR, 4)

    weekly = None
    reason = ""
    if all_days_known and not days_no_hours and hours_by_day and "days_conflict" not in notes:
        weekly = round(sum(hours_by_day.values()), 4)
    elif not day_info and n_stated and regular is not None and "days_conflict" not in notes:
        weekly = round(n_stated * regular, 4)
    if weekly is None and all_days_known and not days_no_hours and not hours_by_day and "daily" in explicit \
            and "days_conflict" not in notes:
        weekly = round(len(days_set) * explicit["daily"], 4)

    monthly = None
    monthly_alt = None
    if "weekly" in explicit:
        if weekly is None:
            weekly = explicit["weekly"]
        elif abs(weekly - explicit["weekly"]) > 0.05 * weekly:
            notes.append("weekly_conflict")
            weekly = None
    if weekly is None and "monthly" in explicit and "weekly_conflict" not in notes:
        monthly = explicit["monthly"]
        weekly = round(monthly / WEEKS_PER_MONTH, 4)
        monthly_alt = monthly
    if weekly is not None and monthly is None:
        monthly = round(weekly * WEEKS_PER_MONTH, 4)

    daily = regular
    if daily is None and "daily" in explicit:
        daily = explicit["daily"]
    if monthly_alt is None and daily is not None:
        monthly_alt = round(ALT_WORKING_DAYS_PER_MONTH * daily, 4)

    # "every other Thursday" and similar: the weekly total is not known
    alternating = bool(_ALTERNATING_RE.search(base))
    if alternating:
        notes.append("alternating_days")
        weekly = monthly = None                         # monthly_alt (22 x daily) is still valid

    # ---- Thursday --------------------------------------------------------
    thu_off = thu_half = None
    thu_hours = hours_by_day.get(THU)
    if THU in off_days:
        thu_off, thu_half = 1, 0
    elif unnamed_off:
        thu_off = thu_half = None
    elif THU in hours_by_day or THU in days_no_hours:
        thu_off = 0
        if THU in half_days or THU in explicit_half_days:
            thu_half = 1
        elif thu_hours is not None and regular:
            thu_half = int(thu_hours <= THURSDAY_HALF_MAX_RATIO * regular + 1e-9 and thu_hours < regular)
        else:
            thu_half = None
    elif all_days_known:
        thu_off, thu_half = 1, 0
    if alternating and THU in (set(assigned) | half_days | days_no_hours):
        thu_off = thu_half = None                       # "every other Thursday" is not a clear day

    # ---- night / rotating ------------------------------------------------
    clock_known = bool(work_ranges)
    night = None
    if night_kw or any(r.night_overlap >= NIGHT_MIN_OVERLAP_HOURS for r in work_ranges):
        night = 1
    elif clock_known or shift_mentioned:
        night = 0
    rotating = None
    if rotating_kw:
        rotating = 1
    elif clock_known or shift_mentioned:
        rotating = 0

    # ---- status ----------------------------------------------------------
    pattern_parts = []
    if day_info or off_days or n_stated:
        pattern_parts.append("D")
    if work_ranges:
        pattern_parts.append("T")
    if explicit:
        pattern_parts.append("E")
    if shift_mentioned or rotating_kw:
        pattern_parts.append("S")
    if not pattern_parts and _VAGUE_RE.search(base):
        pattern_parts.append("V")
    pattern = "+".join(pattern_parts)

    has_info = bool(
        day_info or off_days or n_stated or daily is not None or explicit
        or night == 1 or rotating == 1 or shift_mentioned or work_ranges
    )
    if weekly is not None:
        status = STATUS_PARSED
    elif has_info:
        status = STATUS_PARTLY
    else:
        status = STATUS_FAILED

    if weekly is None:
        if notes:
            reason = notes[0]
        elif not has_info:
            reason = "vague_text" if _VAGUE_RE.search(base) else "no_hours_or_days_found"
        elif not day_info and not n_stated and work_ranges:
            reason = "hours_without_days"
        elif day_info and not work_ranges and not explicit:
            reason = "days_without_hours"
        elif days_no_hours:
            reason = "some_day_without_hours"
        elif orphans:
            reason = "hours_without_days"
        else:
            reason = "other_partial"

    return {
        "work_days_per_week": work_days,
        "daily_hours": round(daily, 4) if daily is not None else None,
        "weekly_hours": round(weekly, 4) if weekly is not None else None,
        "monthly_hours": round(monthly, 4) if monthly is not None else None,
        "monthly_hours_alt": round(monthly_alt, 4) if monthly_alt is not None else None,
        "has_night_shift": night,
        "has_thursday_off": thu_off,
        "has_thursday_half_day": thu_half,
        "has_rotating_shift": rotating,
        "hours_parse_status": status,
        "reason": reason,
        "pattern": pattern,
    }
