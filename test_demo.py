"""Behavior tests for the SQL examples. Each test starts with a clean fixture."""

import unittest

from demo import missing_sites, query, rates, receipt_issues, sample_db


class DataChecks(unittest.TestCase):
    def setUp(self):
        self.db = sample_db()
        self.addCleanup(self.db.close)

    def run_sql(self, name):
        return self.db.execute(query(name)).fetchall()

    def test_bad_join_passes_both_total_checks_but_loses_a_key(self):
        rows = self.run_sql("01_bad_join.sql")
        self.assertEqual((len(rows), sum(r[1] for r in rows)), (3, 100))
        issues = receipt_issues(self.db, rows)
        self.assertEqual(issues["missing"], ["C"])
        self.assertEqual(issues["duplicate"], ["A"])

    def test_fixed_join_preserves_unscanned_receipts(self):
        rows = self.run_sql("01_fix_join.sql")
        self.assertEqual(rows, [("A", 20, 2), ("B", 60, 1), ("C", 20, 0)])
        self.assertFalse(any(receipt_issues(self.db, rows).values()))
        self.assertEqual(sum(r[2] for r in rows), 3)

    def test_extra_scan_does_not_inflate_units(self):
        self.db.execute("INSERT INTO scan_events VALUES ('scan_4', 'A')")
        self.assertEqual(self.run_sql("01_fix_join.sql")[0], ("A", 20, 3))

    def test_no_scans_still_returns_every_receipt(self):
        self.db.execute("DELETE FROM scan_events")
        self.assertEqual(self.run_sql("01_fix_join.sql"),
                         [("A", 20, 0), ("B", 60, 0), ("C", 20, 0)])

    def test_compensating_unit_errors_are_detected(self):
        issues = receipt_issues(self.db, [("A", 19), ("B", 61), ("C", 20)])
        self.assertEqual(issues["wrong_units"], ["A", "B"])

    def test_different_run_and_failed_attempt_do_not_count(self):
        self.assertEqual(missing_sites(self.db, "morning"), ["C"])

    def test_retry_completes_the_batch(self):
        self.db.execute("INSERT INTO file_log VALUES "
                        "('morning', 'C', 'complete', '2026-05-06 08:12')")
        self.assertEqual(missing_sites(self.db, "morning"), [])

    def test_missing_expectations_do_not_pass_vacuously(self):
        with self.assertRaises(ValueError):
            missing_sites(self.db, "unknown")

    def test_historical_cutoff_excludes_late_retry(self):
        self.db.execute("INSERT INTO file_log VALUES "
                        "('morning', 'C', 'complete', '2026-05-06 08:12')")
        self.assertEqual(missing_sites(self.db, "morning"), [])
        self.assertEqual(missing_sites(self.db, "morning", "2026-05-06 08:00"), ["C"])

    def test_historical_cutoff_includes_event_at_deadline(self):
        self.db.execute("INSERT INTO file_log VALUES "
                        "('morning', 'C', 'complete', '2026-05-06 08:12')")
        for cutoff, expected in [("07:50", ["A", "B", "C"]), ("07:51", ["B", "C"]),
                                 ("07:55", ["B", "C"]), ("07:58", ["C"]),
                                 ("08:11", ["C"]), ("08:12", [])]:
            with self.subTest(cutoff=cutoff):
                self.assertEqual(missing_sites(self.db, "morning", "2026-05-06 " + cutoff), expected)

    def test_historical_cutoff_requires_expectations(self):
        with self.assertRaises(ValueError):
            missing_sites(self.db, "unknown", "2026-05-06 08:00")

    def test_historical_cutoff_rejects_noncanonical_time(self):
        with self.assertRaises(ValueError):
            missing_sites(self.db, "morning", "2026-05-06 8:00")

    def test_different_denominators(self):
        self.assertEqual(rates(self.db), (15.0, 11.0))

    def test_empty_site_does_not_count_as_zero_percent(self):
        self.db.execute("INSERT INTO site_totals VALUES ('C', 0, 0)")
        self.assertEqual(rates(self.db), (15.0, 11.0))

    def test_no_volume_means_undefined_rates(self):
        self.db.execute("UPDATE site_totals SET shipments = 0, defects = 0")
        self.assertEqual(rates(self.db), (None, None))


if __name__ == "__main__":
    unittest.main()
