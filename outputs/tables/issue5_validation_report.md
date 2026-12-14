# Issue 5 — Working Hours Parser Validation & Readiness Report

- **Generated:** 2026-12-09 22:26:38
- **Target Accuracy Threshold:** `90%` (Round 2 out-of-sample)
- **Minimum Round 2 Field Accuracy:** `82.00%`
- **Issue 5 Status:** NEEDS PARSER PATCHING BEFORE ISSUE 6

## 1. Label Merge Summary
- **round1**: existing=200, incoming=100, updated=100, skipped_already_done=0, appended=0
- **round2**: existing=100, incoming=100, updated=100, skipped_already_done=0, appended=0

## 2. Schema Check (11 Expected Parser Columns)
- Missing columns: `['hours_suspicious']`

## 3. Per-Column Validation Metrics

| round | field | type | n_eval | n_manual_nonnull | exact_match_all | match_on_manual_nonnull | n_false_pos_parse | n_missed_parse | mae | rmse | precision | recall | f1 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| round1 | work_days_per_week | numeric | 100 | 83 | 0.94 | 0.9277 | 0 | 2 | 0.1728 | 0.8462 |  |  |  |
| round1 | daily_hours | numeric | 100 | 69 | 0.92 | 0.8841 | 0 | 6 | 0.0827 | 0.6304 |  |  |  |
| round1 | weekly_hours | numeric | 100 | 61 | 0.88 | 0.8033 | 0 | 8 | 2.0191 | 8.0435 |  |  |  |
| round1 | has_night_shift | boolean | 100 | 3 | 0.98 |  | 1 | 1 |  |  | 0.6667 | 0.6667 | 0.6667 |
| round1 | has_thursday_off | boolean | 100 | 38 | 0.98 |  | 2 | 0 |  |  | 0.95 | 1.0 | 0.9744 |
| round1 | has_thursday_half_day | boolean | 100 | 23 | 0.95 |  | 0 | 5 |  |  | 1.0 | 0.7826 | 0.878 |
| round1 | has_rotating_shift | boolean | 100 | 4 | 0.99 |  | 0 | 1 |  |  | 1.0 | 0.75 | 0.8571 |
| round2 | work_days_per_week | numeric | 100 | 87 | 0.91 | 0.8966 | 0 | 3 | 0.131 | 0.6592 |  |  |  |
| round2 | daily_hours | numeric | 100 | 70 | 0.9 | 0.8714 | 1 | 5 | 0.1217 | 0.8165 |  |  |  |
| round2 | weekly_hours | numeric | 100 | 68 | 0.82 | 0.7647 | 2 | 12 | 1.4198 | 7.0245 |  |  |  |
| round2 | has_night_shift | boolean | 100 | 1 | 0.99 |  | 1 | 0 |  |  | 0.5 | 1.0 | 0.6667 |
| round2 | has_thursday_off | boolean | 100 | 46 | 0.97 |  | 1 | 2 |  |  | 0.9778 | 0.9565 | 0.967 |
| round2 | has_thursday_half_day | boolean | 100 | 25 | 0.94 |  | 0 | 6 |  |  | 1.0 | 0.76 | 0.8636 |
| round2 | has_rotating_shift | boolean | 100 | 5 | 1.0 |  | 0 | 0 |  |  | 1.0 | 1.0 | 1.0 |
| combined | work_days_per_week | numeric | 200 | 170 | 0.925 | 0.9118 | 0 | 5 | 0.1515 | 0.7568 |  |  |  |
| combined | daily_hours | numeric | 200 | 139 | 0.91 | 0.8777 | 1 | 11 | 0.1025 | 0.7308 |  |  |  |
| combined | weekly_hours | numeric | 200 | 129 | 0.85 | 0.7829 | 2 | 20 | 1.7112 | 7.5372 |  |  |  |
| combined | has_night_shift | boolean | 200 | 4 | 0.985 |  | 2 | 1 |  |  | 0.6 | 0.75 | 0.6667 |
| combined | has_thursday_off | boolean | 200 | 84 | 0.975 |  | 3 | 2 |  |  | 0.9647 | 0.9762 | 0.9704 |
| combined | has_thursday_half_day | boolean | 200 | 48 | 0.945 |  | 0 | 11 |  |  | 1.0 | 0.7708 | 0.8706 |
| combined | has_rotating_shift | boolean | 200 | 9 | 0.995 |  | 0 | 1 |  |  | 1.0 | 0.8889 | 0.9412 |

## 4. Mismatch Triage by Category

| round | category | count |
| --- | --- | --- |
| round1 | missed_parse | 11 |
| round1 | typo_persian_day | 8 |
| round1 | general_parser_mismatch | 6 |
| round1 | overnight_or_ampm_shift | 6 |
| round1 | reversed_time_range | 3 |
| round1 | ambiguous_or_unparseable | 1 |
| round1 | labor_law_convention | 1 |
| round2 | general_parser_mismatch | 14 |
| round2 | missed_parse | 14 |
| round2 | alternating_thursday | 6 |
| round2 | labor_law_convention | 4 |
| round2 | break_subtraction_convention | 3 |
| round2 | reversed_time_range | 3 |
| round2 | false_positive_parse | 2 |
| round2 | ambiguous_or_unparseable | 1 |

## 5. Extreme & Suspicious Rows Audit

| round | RowNumber | text | work_days_per_week | daily_hours | weekly_hours | hours_parse_status |
| --- | --- | --- | --- | --- | --- | --- |
| round1 | 318 | شنبه تاچهارشنبه 8-17 | 1.0 | 9.0 | 9.0 | parsed |
| round1 | 20087 | اغماری 25 روز کاری و 5 روز مرخصی |  |  |  | failed |
| round1 | 37974 | شنبه تا چهارشنبه 17:30 - 8:00 | 5.0 | 14.5 | 72.5 | parsed |
| round1 | 41674 | شنبه تا چهترشنبه 8:00 الی 17:30 | 1.0 | 9.5 | 9.5 | parsed |
| round1 | 68555 | شنبه تا پنجشنبه 9 لغایت 18:30 | 6.0 | 9.5 | 57.0 | parsed |
| round1 | 217101 | شنبه تا پنج شنبه از ساعت 7 تا 19 | 6.0 | 12.0 | 72.0 | parsed |
| round1 | 218341 | شنبه تا چهارشنبه 08:00 الی 18:00 پنج شنبه ها 08:00الی 15:00 | 6.0 | 10.0 | 57.0 | parsed |
| round1 | 255783 | شنبه تا چهارشنه ساعت 7:00 الی 16:30 | 1.0 | 9.5 | 9.5 | parsed |
| round1 | 299207 | شنبه تا پنج شنبه از ساعت 7 صبح تا ساعت 18 و بالعکس - شیفتی یک هفته روزکاری یک هفته شب کاری | 6.0 | 11.0 | 66.0 | parsed |
| round1 | 307051 | شنبه تا پنج شنبه 8/30 تا 18 | 6.0 | 9.5 | 57.0 | parsed |
| round1 | 320290 | شنبه تا جمعه . شیفت صبح 08:00 الی 16:00 / شیفت عصر 16:00 الی 24:00 | 7.0 | 8.0 | 56.0 | parsed |
| round2 | 20869 | شنبه تا چهارشنبه-17-8/15 | 5.0 | 15.25 | 76.25 | parsed |
| round2 | 85536 | 8:30 الی 17:30 پنجشنبه ها تا ساعت 13:30 | 1.0 | 9.0 | 9.0 | parsed |
| round2 | 168003 | تمام هفته ساعت 8 تا 16 |  | 8.0 |  | partly_parsed |
| round2 | 179823 | شنبه تا چهارشنبه 10 تا 20 /پنج شنبه ها تا 16 | 6.0 | 10.0 | 56.0 | parsed |
| round2 | 255513 | شنبه تا چهارشنبه 7:30 تا 19:30 بصورت شیفت های چرخشی | 5.0 | 12.0 | 60.0 | parsed |
| round2 | 274942 | شنبه تا پنجشنبه:9:00 الی19:00 | 6.0 |  |  | partly_parsed |

## 6. Native `src.hours_tools.score_labels` Output
### round1
```
(                  column  rows  accuracy_%  wrong_value  false_fill  missed  hand_has_value  precision_%
0     work_days_per_week   100        94.0            4           0       2              83         95.1
1            daily_hours   100        93.0            1           0       6              69         98.4
2           weekly_hours   100        88.0            4           0       8              61         92.5
3        has_night_shift   100        64.0            1           0      35             100         98.5
4       has_thursday_off   100        78.0            2           0      20             100         97.5
5  has_thursday_half_day   100        63.0            2           0      35             100         96.9
6     has_rotating_shift   100        65.0            1           0      34             100         98.5,      RowNumber  ...                                        notes
0          318  ...                                          NaN
1        41674  ...                       typo چهترشنبه=چهارشنبه
2        62859  ...                every day (hours unspecified)
3       105396  ...                every day (hours unspecified)
4       148016  ...                        typo پنچ شنبه=پنجشنبه
..         ...  ...                                          ...
150     176910  ...  2 night shifts/wk; which 5 days unspecified
151     181374  ...                                          NaN
152     184210  ...                                          NaN
153     184925  ...                                          NaN
154     187851  ...       flexible timing; work days unspecified

[155 rows x 6 columns])
```
### round2
```
(                  column  rows  accuracy_%  wrong_value  false_fill  missed  hand_has_value  precision_%
0     work_days_per_week   100        91.0            6           0       3              87         92.9
1            daily_hours   100        92.0            2           1       5              70         96.9
2           weekly_hours   100        82.0            4           2      12              68         92.9
3        has_night_shift   100        68.0            1           0      31             100         98.6
4       has_thursday_off   100        80.0            2           0      18             100         97.6
5  has_thursday_half_day   100        69.0            2           0      29             100         97.2
6     has_rotating_shift   100        70.0            0           0      30             100        100.0,      RowNumber  ...                                           notes
0        45860  ...                                             NaN
1        85536  ...                                             NaN
2        99238  ...                 optional Thu overtime if needed
3       151194  ...   alternating Thu 4h: 42.5h / 46.5h (avg 44.5h)
4       153035  ...  alternating Thu 4.5h: 45h / 49.5h (avg 47.25h)
..         ...  ...                                             ...
143     314149  ...                                             NaN
144     322391  ...                                             NaN
145     325480  ...         Thu off -> 5 days/wk implied (8.8h/day)
146     335168  ...                                             NaN
147     354077  ...                                             NaN

[148 rows x 6 columns])
```
