# Working-Hours Parser (Issue 5)

Turns the free-text column `Jobpost_CompanyWorkTimesDescription` into numbers for `Income_Per_Hour` (Issue 6).

| What | Where |
|---|---|
| Parser (pure Python, rules at the top of the file) | `src/working_hours.py` |
| Pandas tools: apply, flags, pattern study, validation, reports | `src/hours_tools.py` |
| Notebook (runs everything, in the order of the issue) | `notebooks/02b_working_hours_parser.ipynb` |
| Unit tests | `tests/` → `python -m unittest discover -s tests -t . -v` |
| Rules / column / unsupported-pattern tables | `outputs/tables/hours_parser_rules.csv`, `hours_new_columns.csv`, `hours_unsupported_patterns.csv` |

## How to use it

```python
from src.working_hours import parse_working_hours
parse_working_hours("شنبه تا چهارشنبه 8 الی 17")["weekly_hours"]      # 45.0

from src import hours_tools as H
features = H.add_hours_features(features)                            # adds the 11 columns, rows unchanged
```

`parse_working_hours` never raises. It returns a dict with the columns below plus `reason` (why something is missing) and `pattern` (what kinds of information the text contained), used only for diagnostics.

## The golden rule: do not guess

If the text does not clearly say it, the value is **missing**. Every rule that fills a value is a written rule below. A wrong hour changes every hourly-income result later, a missing hour only removes one row.

## The rules

**Cleaning.** Persian/Arabic digits become English, half-space becomes space (the same normalization as Issue 2, repeated here because it is safe). `-`, `null`, `[]`, blank = empty text.

**Working days** (Saturday = 0 … Friday = 6)

| Text | Meaning |
|---|---|
| `شنبه تا چهارشنبه` (also `الی`, `لغایت`, `-`) | Sat, Sun, Mon, Tue, Wed (5 days). A range may wrap the week end. |
| `شنبه، یکشنبه و دوشنبه` | a list of days, added up |
| `پنجشنبه ها تعطیل` | Thursday is not worked |
| `به جز جمعه` | all days except Friday |
| `تمام روزهای هفته`, `7 روز هفته` | 7 days |
| `5 روز در هفته` | 5 days, but **which** days is unknown (Thursday unknown) |
| `همه روزه`, `هر روز` | **not used** (can mean 7 days or "all working days") |

**Clock range.** `8 الی 17`, `8 تا 17`, `8-17`, `8:30 تا 17:30`, `8 و نیم`, `۸ صبح تا ۵ بعدازظهر`, `ساعت هشت صبح تا پنج عصر`. Clock words: صبح = AM, ظهر = noon, عصر / بعدازظهر = PM, شب = night. Hours 0–24, minutes 0–59.

A range followed by a unit (`8 تا 12 ساعت`, `سن 20 تا 30 سال`, `5 تا 10 درصد`, `8 تا 12 میلیون`) is a quantity, not a clock range.

**End before start**

| Case | Rule | Example |
|---|---|---|
| start ≥ 17 | crosses midnight | `22 تا 6` = 8 h |
| start ≤ 12 and end ≤ 12, no clock word on the end | end is an afternoon time on a 12-hour clock | `8 تا 5` = 9 h |
| anything else | invalid, no guess | `14 تا 6`, `8 تا 8` |

**Daily hours.** One range = end − start. Several ranges for the same days are a **split shift** and are added (`8 تا 12 و 14 تا 18` = 8 h). Overlapping ranges = conflict → missing. If the text names shifts (`شیفت`) or joins ranges with `یا`, the ranges are **alternatives**: the shift length is used if all shifts are within 30 minutes of each other, otherwise missing (`شیفت صبح 8-16 و شیفت عصر 16-24` = 8 h, not 16 h).

**Lunch and breaks.** Only a break whose length is **written** is subtracted (`با یک ساعت استراحت`, `45 دقیقه ناهار`, or a range `12 تا 13 ناهار` inside the work range), and only from days of 6 hours or more (so a Thursday morning does not lose its lunch). `ناهار رایگان` and `با احتساب ناهار` change nothing.

**Weekly hours** = the sum of the hours of every working day. With equal days this is working days × daily hours. Missing if the days are unknown or any listed day has unknown hours. An explicit `هفته ای 44 ساعت` is used only when the structure gives nothing; if the two disagree by more than 5 % the value is missing.

**Monthly hours**

- main: `monthly_hours = weekly_hours × 4.33`
- alt: `monthly_hours_alt = 22 × daily_hours` (needs only the daily hours; this is why ads with hours but no days still get an alt value)
- a written monthly count fills both

**Thursday** (many offices work half a day)

- Thursday with its own written hours: those hours are used.
- `نیم روز` / `نصف روز` / `تا ظهر` without hours: **half of a normal day** (0.5 × daily).
- `تا ساعت 13` without a start: the start of the normal day is used (`8 تا 17` + `تا 13` = 5 h).
- A half day counts as **one** day in `work_days_per_week` but adds only its own hours to `weekly_hours`. So `work_days × daily` can be larger than `weekly_hours` when there is a half day. This is intentional.
- `has_thursday_half_day = 1` when Thursday is at most 75 % of a normal day.
- `یک در میان` / `در میان` (every other week) → weekly hours missing.

**Night shift.** `1` if the text says `شیفت شب`, `شب کاری`, `نوبت شب`, or a work range has **at least 3 hours** inside 22:00–06:00 (ranges that cross midnight included). `16 تا 24` is not night (2 h), `18 تا 2` is. `بدون شیفت شب` does not count.

**Rotating shift.** `1` if two or more different shifts are named, or the text uses `شیفتی`, `در گردش`, `چرخشی`, `نوبت کاری`, `شیفت بندی`, a work/rest cycle (`14 روز کار 14 روز استراحت`), or the word `شیفت` alone. `شیفت ثابت` and a single shift (`شیفت صبح`) are not rotating.

**Flags: 0 versus missing.** A flag is `0` only when clock hours or a shift name are known and show no sign of the feature. Otherwise it is missing (we cannot rule it out). `has_thursday_off` / `has_thursday_half_day` need the days to be known (or Thursday to be named).

**Status**

| Value | Meaning |
|---|---|
| `parsed` | weekly (and monthly) hours obtained |
| `partly_parsed` | something was read (days, daily hours, a flag) but no weekly hours |
| `failed` | there is text but nothing could be read |
| `empty_text` | no text |

## The new columns

| Column | Type | Meaning | Missing when |
|---|---|---|---|
| `work_days_per_week` | Int8 | Days with any work (1–7). A half-day Thursday counts as 1. | days not written (`N روز در هفته` gives N) |
| `daily_hours` | float | Hours of a normal day; written break subtracted, split shifts added | no readable clock range / daily count, or conflict |
| `weekly_hours` | float | Sum of hours of every working day | days or hours of any day unknown |
| `monthly_hours` | float | **Main:** weekly × 4.33 | weekly missing |
| `monthly_hours_alt` | float | **Alt:** 22 × daily (sensitivity check, Issue 6) | daily missing |
| `has_night_shift` | Int8 | 1 = night words or ≥ 3 h in 22:00–06:00 | no hours and no shift name |
| `has_thursday_off` | Int8 | 1 = Thursday not worked | days unknown |
| `has_thursday_half_day` | Int8 | 1 = Thursday ≤ 75 % of a normal day, or written half day | Thursday hours or days unknown |
| `has_rotating_shift` | Int8 | 1 = several shifts or rotation words | no hours and no shift name |
| `hours_parse_status` | string | parsed / partly_parsed / failed / empty_text | never |
| `hours_suspicious` | int8 | 1 = weekly < 5 or > 100, or daily > 16. **Flagged, not deleted** | never (0 for rows without hours) |

All columns are appended after the existing 76 columns of `jobposts_features.parquet`; the row count does not change.

## Text patterns the parser does NOT handle

The parser returns missing for the affected value instead of guessing. Extend this list after reading the "missing weekly" examples in the notebook.

| Pattern | Why | Result |
|---|---|---|
| `همه روزه` / `هر روز` as a day list | ambiguous: 7 days or "all working days" | days unknown, weekly missing |
| A bare number of hours: `ساعت کاری 8 ساعت`, `44 ساعت` | could be daily, weekly or monthly | ignored |
| `قابل توافق`, `منعطف`, `طبق قرارداد`, `تمام وقت`, `پاره وقت` | no hours stated | `failed` |
| Flexible entry/exit: `ورود 8 تا 9، خروج 16 تا 17` | ranges that are not a work shift | may be misread, check examples |
| `پنجشنبه ها یک در میان` | weekly total depends on the alternation | weekly missing |
| Cycles: `14 روز کار 14 روز استراحت`, `24 ساعت کار 48 ساعت استراحت` | needs a cycle model | rotating = 1, hours missing |
| 24-hour duty: `کشیک`, `24 ساعته`, `شبانه روزی` | no clock range | missing |
| Shifts of different length, or a normal day mixed with shift text | alternatives of unequal length | daily / weekly missing |
| Day abbreviations `ش تا چ` | not recognized as days | days unknown |
| Dates / Jalali months / `روزهای زوج` | not a weekly pattern | ignored |
| Seasonal or holiday rules (`تابستان ها 7 تا 14`) | different hours in different periods | first clear range may be used |
| Decimal hours in a range: `8.5 تا 17` | one-digit decimals are not read as time | range ignored |
| `12 صبح` | 12 AM is unclear | range invalid |
| Words only: `طبق شیفت بندی`, `بر اساس برنامه کارفرما` | no hours | rotating may be 1, hours missing |
| Texts longer than 3000 characters | cut | only the start is read |

## Validation procedure (Task 4)

1. The notebook writes a **blind** sheet `outputs/tables/hours_validation_round1_labels.csv` (200 random rows, seed 42, **no parser output shown**).
2. A person reads each text and fills the `manual_*` columns **by hand**, from the text only. Blank = "the text does not say it". Put `1` in `manual_done` for each row read.
3. Re-run the notebook. `H.score_labels` reports, per column: `accuracy_%` (both missing counts as agree), `wrong_value`, `false_fill` (the parser filled a value the text does not state: **the guess rate**), `missed` (lost coverage), `precision_%`. Tolerance: days and flags exact, daily ±0.25 h, weekly ±0.5 h.
4. Read the mistakes, change the rules in `src/working_hours.py`, add a unit test for each fix, re-run the parser.
5. Round 2: a **new** random sample of 100 rows (different seed, round-1 rows excluded), same procedure.
6. Round 3: 100 more new rows, drawn after the rules were final and labelled from the text only, by Claude (an AI assistant) and not by a person. Rounds 1 and 2 were used to improve the rules, so their 100% is not an accuracy estimate. Round 3 gives 97% to 100% per column (98% for daily and weekly hours). After any rule change, draw a new sample.
7. Saved tables: `hours_validation_round1.csv`, `hours_validation_round2.csv`, `hours_validation_round3.csv`, `hours_validation_accuracy.csv`, `hours_validation_mistakes.csv`.

## For Issue 6

- Use `monthly_hours` as the main denominator and `monthly_hours_alt` for the sensitivity check.
- Only ads with `salary_disclosed = 1` **and** a `monthly_hours` value get an hourly income. That is a subset, and ads without clear hours are not random: say so in the report.
- Check or exclude `hours_suspicious = 1`.
- For part-time and project jobs the salary may mean "per project" or "per hour"; the parser never forces a full-time schedule on them.
