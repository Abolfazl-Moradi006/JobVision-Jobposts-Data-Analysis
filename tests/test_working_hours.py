"""Unit tests for src/working_hours.py (Issue 5).

Run from the project root, no extra library needed:
    python -m unittest discover -s tests -t . -v

Every expected number below was worked out BY HAND from the written rules
(see the docstring of src/working_hours.py). `None` means "must be missing" -
these tests guard the "do not guess" rule as much as the correct values.
"""
import math
import random
import string
import unittest

from src.working_hours import (
    ALT_WORKING_DAYS_PER_MONTH,
    HOURS_COLUMNS,
    STATUS_VALUES,
    WEEKS_PER_MONTH,
    parse_working_hours,
)

NUMERIC = ["work_days_per_week", "daily_hours", "weekly_hours", "monthly_hours", "monthly_hours_alt"]


def full(days, daily, weekly, **extra):
    """Expected values of a normal 'parsed' row."""
    exp = {
        "work_days_per_week": days, "daily_hours": daily, "weekly_hours": weekly,
        "monthly_hours": round(weekly * WEEKS_PER_MONTH, 2),
        "monthly_hours_alt": ALT_WORKING_DAYS_PER_MONTH * daily,
        "hours_parse_status": "parsed",
    }
    exp.update(extra)
    return exp


# (label, text, expected values). Only the listed keys are checked.
CASES = [
    # ---- the pattern from the data dictionary ------------------------------------------
    ("sat_to_wed", "شنبه تا چهارشنبه 8 الی 17",
     full(5, 9, 45, has_thursday_off=1, has_thursday_half_day=0, has_night_shift=0, has_rotating_shift=0)),
    ("persian_digits", "شنبه تا چهارشنبه ۸ الی ۱۷", full(5, 9, 45, has_thursday_off=1)),
    ("arabic_digits_and_yeh", "شنبه الي چهارشنبه ٨ الي ١٧", full(5, 9, 45)),
    ("sat_to_thu_full", "شنبه تا پنجشنبه 8 تا 16",
     full(6, 8, 48, has_thursday_off=0, has_thursday_half_day=0)),
    ("spaced_day_names", "شنبه تا چهار شنبه 8:30 تا 17:30", full(5, 9, 45)),
    ("zwnj_and_clock_words", "شنبه الی پنج\u200cشنبه ۸ صبح تا ۵ بعدازظهر", full(6, 9, 54)),
    ("dash_range", "شنبه تا چهارشنبه 9-17", full(5, 8, 40)),
    ("with_words_saat_az", "روزهای شنبه تا چهارشنبه از ساعت 8 الی 16:30", full(5, 8.5, 42.5)),
    ("number_words", "ساعت هشت صبح تا پنج بعد از ظهر شنبه تا چهارشنبه", full(5, 9, 45)),
    ("half_hour_word", "شنبه تا چهارشنبه 8 و نیم تا 17 و نیم", full(5, 9, 45)),
    ("persian_comma_after_day", "شنبه تا چهارشنبه، 8 تا 17", full(5, 9, 45)),
    ("english_days", "Saturday to Wednesday 8 to 17", full(5, 9, 45)),
    ("english_ampm", "شنبه تا چهارشنبه 9 AM to 6 PM", full(5, 9, 45)),
    ("day_list", "شنبه، یکشنبه و دوشنبه 9 تا 17", full(3, 8, 24, has_thursday_off=1)),
    ("single_day", "شنبه 8 تا 17", full(1, 9, 9)),
    ("wrap_day_range", "چهارشنبه تا شنبه 8 تا 16",  # Wed, Thu, Fri, Sat
     full(4, 8, 32, has_thursday_off=0)),
    ("western_week_includes_friday", "دوشنبه تا جمعه 9 تا 18", full(5, 9, 45, has_thursday_off=0)),
    ("all_days_words", "تمام روزهای هفته 9 تا 17", full(7, 8, 56, has_thursday_off=0)),
    ("except_friday", "به جز جمعه 8 تا 16", full(6, 8, 48, has_thursday_off=0)),
    ("sentence_with_junk", "ساعت کاری: شنبه تا چهارشنبه 8 تا 17 می باشد. تماس 09121234567", full(5, 9, 45)),

    # ---- Thursday ---------------------------------------------------------------------
    ("thursday_own_hours", "شنبه تا چهارشنبه 8 الی 17 و پنجشنبه 8 الی 13",
     full(6, 9, 50, has_thursday_off=0, has_thursday_half_day=1)),
    ("thursday_own_hours_plural", "شنبه تا چهارشنبه 8 الی 17 پنجشنبه ها 8 الی 13",
     full(6, 9, 50, has_thursday_half_day=1)),
    ("thursday_off", "روزهای شنبه تا چهارشنبه ساعت 8 تا 17 پنجشنبه ها تعطیل",
     full(5, 9, 45, has_thursday_off=1, has_thursday_half_day=0)),
    ("thursday_and_friday_off", "شنبه تا چهارشنبه 8 تا 17 پنجشنبه ها و جمعه ها تعطیل",
     full(5, 9, 45, has_thursday_off=1)),
    ("thursday_half_word", "شنبه تا پنجشنبه 8 تا 17 پنجشنبه ها نیم روز",
     full(6, 9, 49.5, has_thursday_off=0, has_thursday_half_day=1)),          # 5 x 9 + 4.5
    ("thursday_until_noon", "شنبه تا پنجشنبه 8 تا 17 پنجشنبه ها تا ظهر", full(6, 9, 49.5, has_thursday_half_day=1)),
    ("thursday_until_hour", "شنبه تا پنجشنبه 8 تا 17 پنجشنبه ها تا ساعت 13",
     full(6, 9, 50, has_thursday_half_day=1)),                                  # 5 x 9 + 5
    ("thursday_short_but_not_half", "شنبه تا چهارشنبه 8 تا 17 پنجشنبه 8 تا 16",  # 8 of 9 = 89 %
     full(6, 9, 53, has_thursday_half_day=0)),
    ("thursday_and_friday_listed", "شنبه تا چهارشنبه 8 تا 17 پنجشنبه 8 تا 13 جمعه ها تعطیل",
     full(6, 9, 50, has_thursday_half_day=1)),
    ("time_first_two_groups", "8 الی 17 شنبه تا چهارشنبه، 8 الی 13 پنجشنبه",
     full(6, 9, 50, has_thursday_half_day=1)),
    ("friday_off_then_new_sentence", "تعطیل جمعه ها. شنبه تا چهارشنبه 8 تا 17", full(5, 9, 45, has_thursday_off=1)),
    ("thursday_off_alone", "پنجشنبه ها تعطیل",
     {"has_thursday_off": 1, "has_thursday_half_day": 0, "weekly_hours": None, "work_days_per_week": None,
      "hours_parse_status": "partly_parsed"}),
    ("friday_off_alone_thursday_unknown", "جمعه ها تعطیل",
     {"has_thursday_off": None, "weekly_hours": None, "hours_parse_status": "partly_parsed"}),
    ("unattached_regular_hours_plus_thursday", "ساعت کاری: 9 الی 18 - پنج شنبه ها 9 الی 14",
     {"daily_hours": 9, "weekly_hours": None, "work_days_per_week": None, "has_thursday_off": 0,
      "has_thursday_half_day": 1, "hours_parse_status": "partly_parsed"}),
    ("every_other_thursday", "شنبه تا چهارشنبه 8 تا 17 پنجشنبه ها 8 تا 13 یک در میان",
     {"weekly_hours": None, "monthly_hours": None, "has_thursday_off": None, "daily_hours": 9,
      "hours_parse_status": "partly_parsed"}),

    # ---- breaks ----------------------------------------------------------------------
    ("split_shift_is_summed", "شنبه تا چهارشنبه 8 تا 12 و 14 تا 18", full(5, 8, 40)),
    ("written_break_hours", "شنبه تا چهارشنبه 8 تا 17 با یک ساعت استراحت", full(5, 8, 40)),
    ("written_break_minutes", "شنبه تا چهارشنبه 8 تا 17 با 45 دقیقه ناهار", full(5, 8.25, 41.25)),
    ("half_hour_break", "شنبه تا چهارشنبه 8 تا 17 نیم ساعت استراحت", full(5, 8.5, 42.5)),
    ("break_range_inside", "شنبه تا چهارشنبه 8 تا 17 (12 تا 13 ناهار)", full(5, 8, 40)),
    ("free_lunch_is_not_a_break", "شنبه تا چهارشنبه 8 تا 17 ناهار رایگان", full(5, 9, 45)),
    ("lunch_included_is_not_a_break", "شنبه تا چهارشنبه 8 تا 17 با احتساب ناهار", full(5, 9, 45)),
    ("break_not_taken_from_short_thursday", "شنبه تا چهارشنبه 8 تا 17 پنجشنبه 8 تا 12 با یک ساعت استراحت",
     full(6, 8, 44, has_thursday_half_day=1)),                                  # 5 x 8 + 4

    # ---- 12-hour clock, midnight ------------------------------------------------------
    ("pm_end_without_marker", "شنبه تا چهارشنبه 8 تا 5", full(5, 9, 45)),
    ("pm_end_six", "شنبه تا چهارشنبه 9 تا 6", full(5, 9, 45)),
    ("seven_to_three_thirty", "شنبه تا چهارشنبه 7 صبح تا 3:30 بعد از ظهر", full(5, 8.5, 42.5)),
    ("night_cross_midnight", "22 تا 6",
     {"daily_hours": 8, "monthly_hours_alt": 176, "has_night_shift": 1, "weekly_hours": None,
      "hours_parse_status": "partly_parsed"}),
    ("night_with_words", "ساعت 10 شب تا 6 صبح",
     {"daily_hours": 8, "has_night_shift": 1, "weekly_hours": None}),
    ("night_shift_with_days", "شیفت شب 22 تا 6 شنبه تا چهارشنبه",
     full(5, 8, 40, has_night_shift=1, has_thursday_off=1)),
    ("evening_to_midnight_is_not_night", "شنبه تا چهارشنبه 16 تا 24",
     full(5, 8, 40, has_night_shift=0)),                                        # only 2 h after 22:00
    ("evening_to_two_am_is_night", "شنبه تا چهارشنبه 18 تا 2", full(5, 8, 40, has_night_shift=1)),
    ("day_job_not_night", "شنبه تا چهارشنبه 8 تا 17", {"has_night_shift": 0}),
    ("night_keyword_only", "شیفت شب", {"has_night_shift": 1, "has_rotating_shift": 0, "weekly_hours": None}),
    ("negated_night", "بدون شیفت شب 8 تا 17", {"has_night_shift": 0, "daily_hours": 9}),
    ("invalid_range_start_afternoon", "14 تا 6", {"daily_hours": None, "hours_parse_status": "failed"}),
    ("same_start_end", "شنبه تا چهارشنبه 8 تا 8", {"daily_hours": None, "weekly_hours": None}),
    ("hour_above_24", "شنبه تا چهارشنبه 8 تا 25", {"daily_hours": None, "weekly_hours": None}),

    # ---- shifts / rotating ----------------------------------------------------------
    ("two_named_shifts_no_hours", "شیفت صبح و عصر",
     {"has_rotating_shift": 1, "has_night_shift": 0, "weekly_hours": None, "hours_parse_status": "partly_parsed"}),
    ("two_shifts_with_hours", "شیفت صبح 8 تا 16 و شیفت عصر 16 تا 24 شنبه تا چهارشنبه",
     full(5, 8, 40, has_rotating_shift=1, has_night_shift=0)),                  # alternatives, NOT 16 h
    ("three_contiguous_shifts_not_summed", "ساعت کاری ۸ الی ۱۶ و ۱۶ الی ۲۴ و ۲۴ الی ۸ شیفت بندی",
     {"daily_hours": 8, "has_rotating_shift": 1, "has_night_shift": 1}),            # NOT 24 h
    ("three_named_shifts_with_hours", "شیفت صبح ۶ تا ۱۴ ، عصر ۱۴ تا ۲۲ ، شب ۲۲ تا ۶",
     {"daily_hours": 8, "has_rotating_shift": 1, "has_night_shift": 1}),
    ("three_shifts", "شیفت صبح، عصر و شب",
     {"has_rotating_shift": 1, "has_night_shift": 1}),
    ("single_shift_not_rotating", "شیفت صبح", {"has_rotating_shift": 0, "has_night_shift": 0}),
    ("fixed_shift_not_rotating", "شیفت ثابت صبح 8 تا 16", {"has_rotating_shift": 0, "daily_hours": 8}),
    ("shift_word_alone", "کار شیفتی", {"has_rotating_shift": 1}),
    ("rotation_phrase", "شیفت در گردش", {"has_rotating_shift": 1}),
    ("work_rest_cycle", "14 روز کار 14 روز استراحت", {"has_rotating_shift": 1, "weekly_hours": None}),
    ("alternatives_with_ya_same_length", "شنبه تا چهارشنبه 8 تا 17 یا 9 تا 18", full(5, 9, 45)),
    ("alternatives_with_ya_different_length", "شنبه تا چهارشنبه 8 تا 17 یا 9 تا 14",
     {"daily_hours": None, "weekly_hours": None, "hours_parse_status": "partly_parsed"}),
    ("thursday_nimrooz_attached", "شنبه تا پنجشنبه 8 الی 15 (پنجشنبه ها نیمروز)",
     full(6, 7, 38.5, has_thursday_half_day=1)),                                   # 5 x 7 + 3.5
    ("remote_days_ignored", "شنبه تا چهارشنبه 9 تا 17 و 2 روز دورکاری", full(5, 8, 40)),
    ("friday_and_thursday_off_no_plural", "شنبه تا چهارشنبه ۸:۳۰ الی ۱۷:۳۰ جمعه و پنجشنبه تعطیل",
     full(5, 9, 45, has_thursday_off=1)),
    ("friday_worked_half", "شنبه تا پنجشنبه 8-16، جمعه 8-12", full(7, 8, 52, has_thursday_off=0)),
    ("office_text_not_rotating", "شنبه تا چهارشنبه 8 تا 17", {"has_rotating_shift": 0}),

    # ---- hours without days / days without hours -------------------------------------------
    ("hours_only", "ساعت 9 الی 18",
     {"daily_hours": 9, "monthly_hours_alt": 198, "weekly_hours": None, "monthly_hours": None,
      "work_days_per_week": None, "has_thursday_off": None, "has_thursday_half_day": None,
      "hours_parse_status": "partly_parsed"}),
    ("days_only", "روزهای کاری شنبه تا چهارشنبه",
     {"work_days_per_week": 5, "daily_hours": None, "weekly_hours": None, "has_thursday_off": 1,
      "has_night_shift": None, "has_rotating_shift": None, "hours_parse_status": "partly_parsed"}),
    ("days_and_unmeasured_hours", "شنبه تا چهارشنبه 8 تا 12 ساعت کار",   # "8 to 12 HOURS", not clock times
     {"work_days_per_week": 5, "daily_hours": None, "weekly_hours": None, "hours_parse_status": "partly_parsed"}),
    ("everyday_word_is_ambiguous", "همه روزه 8 تا 17",
     {"daily_hours": 9, "work_days_per_week": None, "weekly_hours": None, "hours_parse_status": "partly_parsed"}),
    ("thursday_listed_without_hours", "شنبه تا چهارشنبه 8 تا 17 پنجشنبه ها",
     {"work_days_per_week": 6, "weekly_hours": None, "daily_hours": 9, "has_thursday_off": 0,
      "has_thursday_half_day": None, "hours_parse_status": "partly_parsed"}),
    ("overlapping_ranges_conflict", "شنبه تا چهارشنبه 8 تا 17 و 9 تا 18",
     {"daily_hours": None, "weekly_hours": None, "work_days_per_week": 5, "hours_parse_status": "partly_parsed"}),
    ("two_different_day_counts", "6 روز در هفته شنبه تا چهارشنبه 8 تا 17",
     {"weekly_hours": None, "hours_parse_status": "partly_parsed"}),

    # ---- explicit counts -------------------------------------------------------------
    ("n_days_and_daily_hours", "5 روز در هفته 8 ساعت در روز",
     full(5, 8, 40, has_thursday_off=None, has_thursday_half_day=None)),
    ("n_days_with_range", "6 روز در هفته 8 تا 16", full(6, 8, 48, has_thursday_off=None)),
    ("weekly_hours_stated", "هفته ای 44 ساعت",
     {"weekly_hours": 44, "monthly_hours": 190.52, "daily_hours": None, "monthly_hours_alt": None,
      "work_days_per_week": None, "hours_parse_status": "parsed"}),
    ("monthly_hours_stated", "ماهانه 200 ساعت",
     {"monthly_hours": 200, "monthly_hours_alt": 200, "weekly_hours": round(200 / 4.33, 2),
      "hours_parse_status": "parsed"}),
    ("daily_hours_stated_without_days", "روزانه 8 ساعت",
     {"daily_hours": 8, "monthly_hours_alt": 176, "weekly_hours": None, "hours_parse_status": "partly_parsed"}),
    ("weekly_and_computed_agree", "شنبه تا چهارشنبه 8 تا 17 هفته ای 45 ساعت", full(5, 9, 45)),
    ("weekly_and_computed_conflict", "شنبه تا چهارشنبه 8 تا 17 هفته ای 60 ساعت",
     {"weekly_hours": None, "hours_parse_status": "partly_parsed"}),

    # ---- must stay missing: no clear hours -> NO GUESS --------------------------------------
    ("negotiable", "قابل توافق", {"hours_parse_status": "failed", "weekly_hours": None, "daily_hours": None,
                                  "has_night_shift": None, "has_rotating_shift": None}),
    ("flexible", "ساعت کاری منعطف", {"hours_parse_status": "failed", "weekly_hours": None}),
    ("by_contract", "طبق قرارداد", {"hours_parse_status": "failed", "weekly_hours": None}),
    ("full_time_word", "تمام وقت", {"hours_parse_status": "failed", "weekly_hours": None}),
    ("bare_hours_count", "ساعت کاری 8 ساعت", {"hours_parse_status": "failed", "weekly_hours": None, "daily_hours": None}),
    ("age_range_is_not_time", "سن 20 تا 30 سال", {"hours_parse_status": "failed"}),
    ("salary_range_is_not_time", "حقوق 8 تا 12 میلیون", {"hours_parse_status": "failed"}),
    ("percent_range_is_not_time", "پورسانت 5 تا 10 درصد", {"hours_parse_status": "failed"}),
    ("phone_number_only", "09121234567", {"hours_parse_status": "failed"}),
    ("latin_gibberish", "abc xyz", {"hours_parse_status": "failed"}),
]


# ---- Issue 5 validation regression cases (added by update_issue5.py) ----
CASES += [
    ("attached_ta_day", "شنبه تاچهارشنبه 8-17", full(5, 9, 45, has_thursday_off=1)),
    ("typo_chaharshanbe", "شنبه تا چهترشنبه 8:00 الی 17:30", full(5, 9.5, 47.5, has_thursday_off=1)),
    ("typo_chaharshaneh", "شنبه تا چهارشنه ساعت 7:00 الی 16:30", full(5, 9.5, 47.5, has_thursday_off=1)),
    ("typo_panjshanbe", "شنبه تا چهارشنبه 8:30 تا 16:30 پنچ شنبه 8:30 تا 12:30",
     full(6, 8, 44, has_thursday_off=0, has_thursday_half_day=1)),
    ("typo_panjnbe", "شنبه تا چهارشنبه ساعت8:15الی 17 پنجنبه ساعت 8:15 الی14:00",
     full(6, 8.75, 49.5, has_thursday_off=0, has_thursday_half_day=1)),
    ("colon_before_hour", "شنبه تا پنجشنبه:9:00 الی19:00", full(6, 10, 60, has_thursday_off=0, has_thursday_half_day=0)),
    ("colon_before_both", "شنبه تا چهارشنبه :8:00 تا 16:00 و پنجشنبه 9:00 تا :13:00",
     full(6, 8, 44, has_thursday_off=0, has_thursday_half_day=1)),
    ("rtl_reversed_office_1", "شنبه تا چهارشنبه 17:30 - 8:00", full(5, 9.5, 47.5, has_night_shift=0, has_thursday_off=1)),
    ("rtl_reversed_office_2", "شنبه تا چهارشنبه-17-8/15", full(5, 8.75, 43.75, has_night_shift=0, has_thursday_off=1)),
    ("english_pm_to_am_night", "Saturday-Wednesday (4:30 PM - 1:30 AM)",
     full(5, 9, 45, has_night_shift=1, has_thursday_off=1)),
    ("english_till", "Saturday till Wednesday",
     {"work_days_per_week": 5, "has_thursday_off": 1, "hours_parse_status": "partly_parsed"}),
    ("english_abbrev", "Sat. to Wed. 08:00 to 17:00", full(5, 9, 45, has_thursday_off=1)),
    ("english_thursdays_plural", "Saturday- Wednesday 7:45 to 16:30 - Thursdays 7:45 to 13:30",
     full(6, 8.75, 49.5, has_thursday_off=0, has_thursday_half_day=1)),
    ("endonly_ela", "شنبه تا چهارشنبه 8 الی 16:30 و پنجشنبه الی 13:30",
     full(6, 8.5, 48, has_thursday_off=0, has_thursday_half_day=1)),
    ("unattached_plus_thu_endonly", "8:30 الی 17:30 پنجشنبه ها تا ساعت 13:30",
     {"daily_hours": 9, "work_days_per_week": None, "weekly_hours": None, "has_thursday_off": 0,
      "has_thursday_half_day": 1, "hours_parse_status": "partly_parsed"}),
    ("thu_nimeh_vaght_no_hours", "روزهای کاری از شنبه الی چهارشنبه و پنجشنبه ها نیمه وقت می باشد",
     {"work_days_per_week": 6, "has_thursday_off": 0, "has_thursday_half_day": 1, "weekly_hours": None}),
    ("thu_pareh_vaght", "شنبه تا پنجشنبه8تا 16 - پنجشنبه پاره وقت",
     full(6, 8, 44, has_thursday_off=0, has_thursday_half_day=1)),
    ("thu_optional_overtime", "شنبه تا چهارشنبه 8تا 17:15 (پنج شنبه در صورت نیاز اضافه کار محسوب میشود)",
     full(5, 9.25, 46.25, has_thursday_off=1, has_thursday_half_day=0)),
    ("flex_arrival_window", "شنبه تا چهارشنبه 7:30 تا 16 - پنج شنبه 7:30 تا 11:30 (7:30 تا8 شناور)",
     full(6, 8.5, 46.5, has_thursday_off=0, has_thursday_half_day=1)),
    ("compact_4digit_end", "شنبه تا چهارشنبه 7:30 الی 1630", full(5, 9, 45, has_thursday_off=1)),
    ("tamam_hafte", "تمام هفته ساعت 8 تا 16", full(7, 8, 56, has_thursday_off=0)),
    ("hmm_daily_explicit", "5 روز هفته - 8:30 ساعت روزانه", full(5, 8.5, 42.5)),
    ("shift_plural_8h", "5 روز در هفته در قالب شیفتهای 8 ساعتی/ دو شب در هفته شبکاری",
     full(5, 8, 40, has_night_shift=1, has_rotating_shift=1)),
    ("english_5days_hmm", "5 days/ 8:45 h", full(5, 8.75, 43.75)),
    ("all_week_minus_1_off", "همه ایام هفته و جمعه ولی 1 روز آف در هفته",
     {"work_days_per_week": 6, "has_thursday_off": None, "hours_parse_status": "partly_parsed"}),
]

EMPTY_INPUTS = [None, float("nan"), "", "   ", "-", "--", "null", "None", "nan", "[]", "{}", "\u200c"]


class TestParserCases(unittest.TestCase):
    def test_cases(self):
        for label, text, expected in CASES:
            with self.subTest(case=label, text=text):
                got = parse_working_hours(text)
                for key, want in expected.items():
                    have = got[key]
                    if want is None:
                        self.assertIsNone(have, f"{key} must be missing, got {have}")
                    elif isinstance(want, str):
                        self.assertEqual(have, want, key)
                    else:
                        self.assertIsNotNone(have, f"{key} must be {want}, got None")
                        self.assertAlmostEqual(have, want, places=2, msg=key)

    def test_empty_inputs(self):
        for value in EMPTY_INPUTS:
            with self.subTest(value=repr(value)):
                got = parse_working_hours(value)
                self.assertEqual(got["hours_parse_status"], "empty_text")
                for col in HOURS_COLUMNS[:-1]:
                    self.assertIsNone(got[col], col)


class TestInvariants(unittest.TestCase):
    """Rules that must hold for every text, whatever it says."""

    def all_outputs(self):
        texts = [t for _, t, _ in CASES] + [str(v) for v in EMPTY_INPUTS if v is not None]
        return [(t, parse_working_hours(t)) for t in texts]

    def test_all_columns_present_and_status_valid(self):
        for text, got in self.all_outputs():
            for col in HOURS_COLUMNS:
                self.assertIn(col, got)
            self.assertIn(got["hours_parse_status"], STATUS_VALUES, text)

    def test_parsed_means_weekly_and_monthly(self):
        for text, got in self.all_outputs():
            with self.subTest(text=text):
                has_weekly = got["weekly_hours"] is not None
                self.assertEqual(got["hours_parse_status"] == "parsed", has_weekly)
                self.assertEqual(got["monthly_hours"] is not None, has_weekly)

    def test_monthly_follows_the_main_rule(self):
        for text, got in self.all_outputs():
            if got["weekly_hours"] is not None and got["monthly_hours_alt"] != got["monthly_hours"]:
                self.assertAlmostEqual(got["monthly_hours"], got["weekly_hours"] * WEEKS_PER_MONTH, places=2, msg=text)

    def test_alt_follows_the_alt_rule(self):
        for text, got in self.all_outputs():
            if got["daily_hours"] is not None:
                self.assertAlmostEqual(got["monthly_hours_alt"], ALT_WORKING_DAYS_PER_MONTH * got["daily_hours"],
                                       places=2, msg=text)

    def test_flags_are_zero_one_or_missing(self):
        for text, got in self.all_outputs():
            for col in ["has_night_shift", "has_thursday_off", "has_thursday_half_day", "has_rotating_shift"]:
                self.assertIn(got[col], (0, 1, None), f"{col} for {text}")

    def test_thursday_off_and_half_day_never_both(self):
        for text, got in self.all_outputs():
            self.assertFalse(got["has_thursday_off"] == 1 and got["has_thursday_half_day"] == 1, text)

    def test_weekly_not_more_than_days_times_24(self):
        for text, got in self.all_outputs():
            if got["weekly_hours"] is not None and got["work_days_per_week"] is not None:
                self.assertLessEqual(got["weekly_hours"], got["work_days_per_week"] * 24 + 1e-9, text)

    def test_failed_rows_have_no_numbers(self):
        for text, got in self.all_outputs():
            if got["hours_parse_status"] in ("failed", "empty_text"):
                for col in NUMERIC:
                    self.assertIsNone(got[col], f"{col} for {text}")


class TestNeverCrashes(unittest.TestCase):
    def test_odd_types(self):
        for value in [0, 8, 3.5, True, [], ["شنبه"], {"a": 1}, b"bytes", object(), ("8", "17")]:
            with self.subTest(value=repr(value)):
                got = parse_working_hours(value)
                self.assertIn(got["hours_parse_status"], STATUS_VALUES)

    def test_special_strings(self):
        weird = [
            "<SAT> تا <WED> 8 تا 17", "<<<>>>", "AM AM AM", "PM 8 تا PM 5", "NOON NIGHT", "تا تا تا", "- - -",
            "8 تا", "تا 8", "الی", ":::", "8:99 تا 17:00", "99:99 تا 99:99", "24:30 تا 25:00", "0 تا 0",
            "۰۰:۰۰ الی ۲۴:۰۰", "٨٨٨٨٨٨٨٨ تا ١٧", "8" * 5000, "شنبه " * 2000, "8 تا 17 " * 1000,
            "\u200f\u200e\ufeff", "\x00\x01\x02", "😀 8 تا 17 😀", "شنبه تا شنبه 8 تا 17", "جمعه تا شنبه",
            "تعطیل تعطیل تعطیل", "به جز به جز", "یک ساعت استراحت", "نیم ساعت", "ساعت ساعت ساعت 8",
        ]
        for text in weird:
            with self.subTest(text=text[:40]):
                got = parse_working_hours(text)
                self.assertIn(got["hours_parse_status"], STATUS_VALUES)
                self.assertFalse(str(got["reason"]).startswith("internal_error"), got["reason"])

    def test_random_fuzz_has_no_internal_errors(self):
        rng = random.Random(42)
        alphabet = (
            list("شنبهیکدوسچارپجمعتالیصظعرذم") + list("۰۱۲۳۴۵۶۷۸۹0123456789") + list(" :.-/،,()و")
            + ["شنبه", "یکشنبه", "دوشنبه", "سه شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "تا", "الی", "ساعت", "صبح",
               "عصر", "شب", "ظهر", "تعطیل", "شیفت", "استراحت", "ناهار", "روز", "هفته", "نیم", "<SAT>", "AM", "PM"]
        )
        for _ in range(4000):
            text = " ".join(rng.choice(alphabet) for _ in range(rng.randint(1, 25)))
            got = parse_working_hours(text)
            self.assertFalse(str(got["reason"]).startswith("internal_error"), f"{text!r} -> {got['reason']}")
            if got["daily_hours"] is not None:
                self.assertTrue(0 < got["daily_hours"] <= 24, f"{text!r} -> {got['daily_hours']}")
            if got["weekly_hours"] is not None:
                self.assertTrue(0 < got["weekly_hours"] <= 168, f"{text!r} -> {got['weekly_hours']}")
                self.assertFalse(math.isnan(got["weekly_hours"]))
        for _ in range(500):
            text = "".join(rng.choice(string.printable + "شنبهتالی۰۱۲۳") for _ in range(rng.randint(1, 200)))
            self.assertFalse(str(parse_working_hours(text)["reason"]).startswith("internal_error"), repr(text))


if __name__ == "__main__":
    unittest.main()
