"""Unit tests for src/hours_tools.py (Issue 5). Run: python -m unittest discover -s tests -t ."""
import unittest

import numpy as np
import pandas as pd

from src import hours_tools as H
from src.working_hours import HOURS_COLUMNS


def small_table():
    texts = ["شنبه تا چهارشنبه 8 الی 17", None, "قابل توافق", "ساعت 9 الی 18", "شنبه تا چهارشنبه 22 تا 6",
             "-", "شنبه تا جمعه 0 تا 24", "هفته ای 3 ساعت", "هفته ای 120 ساعت", "شنبه تا چهارشنبه 8 تا 17"]
    return pd.DataFrame({
        "RowNumber": range(1, len(texts) + 1),
        H.TEXT_COL: texts,
        "other_col": range(len(texts)),
    })


class TestFeatures(unittest.TestCase):
    def test_row_count_and_old_columns_unchanged(self):
        df = small_table()
        out = H.add_hours_features(df)
        self.assertEqual(len(out), len(df))
        pd.testing.assert_frame_equal(out[list(df.columns)], df)
        for c in H.NEW_COLUMNS:
            self.assertIn(c, out.columns)

    def test_running_twice_gives_same_result(self):
        once = H.add_hours_features(small_table())
        twice = H.add_hours_features(once)
        pd.testing.assert_frame_equal(once, twice)

    def test_missing_texts_get_empty_status_and_missing_values(self):
        out = H.add_hours_features(small_table())
        for i in (1, 5):
            self.assertEqual(out.loc[i, "hours_parse_status"], "empty_text")
            self.assertTrue(pd.isna(out.loc[i, "weekly_hours"]))
            self.assertTrue(pd.isna(out.loc[i, "has_night_shift"]))
        self.assertEqual(out.loc[2, "hours_parse_status"], "failed")

    def test_suspicious_flag(self):
        out = H.add_hours_features(small_table())
        self.assertEqual(out.loc[0, "hours_suspicious"], 0)           # 45 h
        self.assertEqual(out.loc[1, "hours_suspicious"], 0)           # no text -> not flagged, not missing
        self.assertEqual(out.loc[6, "hours_suspicious"], 1)           # daily 24 h > 16
        self.assertEqual(out.loc[7, "hours_suspicious"], 1)           # weekly 3 h < 5
        self.assertEqual(out.loc[8, "hours_suspicious"], 1)           # weekly 120 h > 100
        self.assertEqual(int(out["hours_suspicious"].isna().sum()), 0)
        self.assertEqual(len(out), 10)                                # nothing deleted

    def test_dtypes(self):
        out = H.add_hours_features(small_table())
        self.assertEqual(str(out["work_days_per_week"].dtype), "Int8")
        self.assertEqual(str(out["has_night_shift"].dtype), "Int8")
        self.assertEqual(str(out["weekly_hours"].dtype), "float64")
        self.assertEqual(str(out["hours_suspicious"].dtype), "int8")

    def test_diagnostics_are_optional(self):
        self.assertNotIn("hours_reason", H.add_hours_features(small_table()).columns)
        self.assertIn("hours_reason", H.add_hours_features(small_table(), keep_diagnostics=True).columns)


class TestStudyTools(unittest.TestCase):
    def test_skeleton(self):
        self.assertEqual(H.text_skeleton("شنبه تا چهارشنبه ۸ الی ۱۷"), "D تا D N الی N")
        self.assertEqual(H.text_skeleton("پنج\u200cشنبه ها 8:30 تا 13"), "D ها N تا N")
        self.assertEqual(H.text_skeleton(None), "")

    def test_is_empty_text(self):
        s = pd.Series(["a", None, "", " - ", "null", "[]", np.nan])
        self.assertEqual(H.is_empty_text(s).tolist(), [False, True, True, True, True, True, True])

    def test_pattern_types_cover_everything(self):
        parsed = H.parse_series(small_table()[H.TEXT_COL])
        t = H.pattern_type_table(parsed)
        self.assertEqual(int(t["ads"].sum()), 10)
        self.assertTrue(set(t["type"]) <= set(H.PATTERN_TYPES))


class TestValidation(unittest.TestCase):
    def setUp(self):
        self.df = H.add_hours_features(small_table())

    def test_sample_is_fixed_and_second_sample_is_new(self):
        a1 = H.make_labeling_sheet(self.df, 5, seed=42)
        a2 = H.make_labeling_sheet(self.df, 5, seed=42)
        pd.testing.assert_frame_equal(a1, a2)
        b = H.make_labeling_sheet(self.df, 3, seed=7, exclude_ids=a1["RowNumber"])
        self.assertFalse(set(a1["RowNumber"]) & set(b["RowNumber"]))
        for c in HOURS_COLUMNS[:-1]:
            self.assertNotIn(c, a1.columns, "the sheet must not show parser output")

    def test_scoring_counts_each_error_type(self):
        sheet = H.make_labeling_sheet(self.df, 10, seed=1)
        lab = sheet.merge(self.df[["RowNumber"] + list(H.MANUAL_TARGETS.values())], on="RowNumber")
        for m, p in H.MANUAL_TARGETS.items():
            lab[m] = lab[p].astype("float64")
        lab["manual_done"] = 1
        acc, mis = H.score_labels(lab, self.df)
        self.assertTrue((acc["accuracy_%"] == 100).all())
        self.assertEqual(len(mis), 0)

        # one value differs (wrong), one is "not stated" by hand but filled by parser (false fill),
        # one is filled by hand but missing in the parser (missed)
        has = lab.index[lab["weekly_hours"].notna()]
        no = lab.index[lab["weekly_hours"].isna()]
        lab.loc[has[0], "manual_weekly_hours"] += 10
        lab.loc[has[1], "manual_weekly_hours"] = np.nan
        lab.loc[no[0], "manual_weekly_hours"] = 40
        acc, mis = H.score_labels(lab, self.df)
        r = acc.set_index("column").loc["weekly_hours"]
        self.assertEqual((r["wrong_value"], r["false_fill"], r["missed"]), (1, 1, 1))
        self.assertEqual(len(mis), 3)

    def test_tolerance(self):
        sheet = H.make_labeling_sheet(self.df, 10, seed=1)
        lab = sheet.merge(self.df[["RowNumber"] + list(H.MANUAL_TARGETS.values())], on="RowNumber")
        for m, p in H.MANUAL_TARGETS.items():
            lab[m] = lab[p].astype("float64")
        lab["manual_done"] = 1
        i = lab.index[lab["weekly_hours"].notna()][0]
        lab.loc[i, "manual_weekly_hours"] += 0.4          # within 0.5 h
        self.assertEqual(H.score_labels(lab, self.df)[0].set_index("column").loc["weekly_hours", "accuracy_%"], 100.0)
        lab.loc[i, "manual_weekly_hours"] += 0.4          # now 0.8 h away
        self.assertLess(H.score_labels(lab, self.df)[0].set_index("column").loc["weekly_hours", "accuracy_%"], 100.0)

    def test_unlabelled_rows_are_not_scored(self):
        sheet = H.make_labeling_sheet(self.df, 6, seed=3)
        sheet.loc[:2, "manual_done"] = 1
        acc, _ = H.score_labels(sheet, self.df)
        self.assertEqual(int(acc["rows"].iloc[0]), 3)


class TestReports(unittest.TestCase):
    def test_success_report(self):
        df = H.add_hours_features(small_table())
        df["Jobpost_WorkTypeEn"] = ["Full Time"] * 5 + ["Part Time"] * 5
        rep = H.parse_success_report(df)
        self.assertEqual(rep.loc[0, "group"], "ALL ADS")
        self.assertEqual(rep.loc[0, "ads"], 10)
        total = rep.loc[0, ["parsed_%", "partly_parsed_%", "failed_%", "empty_text_%"]].astype(float).sum()
        self.assertAlmostEqual(total, 100.0, places=1)
        self.assertEqual(len(rep), 3)

    def test_documentation_tables_are_complete(self):
        cols = set(H.new_columns_table()["column"])
        self.assertTrue(set(H.NEW_COLUMNS) <= cols)
        for t in (H.parser_rules_table(), H.unsupported_patterns_table(), H.new_columns_table()):
            self.assertFalse(t.isna().any().any())


if __name__ == "__main__":
    unittest.main()
