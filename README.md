# Warehouse data checks

How can three receipts add up to 100 units before **and** after a join, even when a receipt has disappeared?

This project uses SQL and Python to answer that question and two more about warehouse reporting. Each example uses a small, fictional dataset so you can check every result by hand. The examples run independently in an in-memory SQLite database. No cloud account, credentials, package installation or company data are needed.

## Run the demo

Use Python 3.9 or later with SQLite support. If you downloaded a ZIP, extract it first. Open a terminal in the folder containing `demo.py` and run these commands on Windows.

```powershell
py demo.py
py -m unittest -v
```

If your Python command is `python` or `python3`, use that in place of `py`. All 15 tests should pass. Every run starts with a fresh copy of the [sample data](sql/sample_data.sql).

## 1. Can matching totals hide a broken join?

The source has one row per receipt. A and C each contain 20 units. B contains 60. The scanner recorded A twice, B once and C zero times.

| Query | Receipt IDs | Rows | Units |
| --- | --- | ---: | ---: |
| Source | A, B, C | 3 | 100 |
| [Join to raw scans](sql/01_bad_join.sql) | A, A, B | 3 | 100 |
| [Count scans first](sql/01_fix_join.sql) | A, B, C | 3 | 100 |

The first join counts A twice and drops C. The two errors cancel each other out in the total. A left join to the raw scans would keep C but still double A, giving 120 units.

The corrected query groups the scans by receipt ID, then left joins those counts to the full receipt list. A, B and C have 2, 1 and 0 scans respectively. In [demo.py](demo.py), `receipt_issues` checks for missing IDs, unexpected IDs, duplicate rows and incorrect units for individual receipts.

**Try a change.** In a copy of the project, add the following line at the end of `sql/sample_data.sql` and run the demo again.

```sql
INSERT INTO scan_events VALUES ('scan_4', 'C');
```

The raw join now produces four rows and 120 units. The corrected join still has three rows and 100 units. Remove the added line before running the original tests.

## 2. Is every warehouse ready?

At 8 a.m., the last successful file is only two minutes old. A and B completed the morning run. C completed a prior run and failed this morning. [The completeness query](sql/02_missing_sites.sql) uses `NOT EXISTS` to return every expected site without a completion for the requested run. The Python caller supplies the run ID and raises an error if no sites were configured.

**Expected result.** Hold the morning report for site C. The retry test records C’s successful load and checks that the missing list clears. This example assumes one completed file per site is sufficient. A site with multiple required files would need a check at the file level.

### Replay a missed deadline

After C retries successfully at 08:12, the current completeness check passes. But was the morning report actually ready at 08:00? The [historical query](sql/02_missing_sites_as_of.sql) adds an inclusive cutoff:

```sql
AND f.event_at <= :as_of
```

The demo inserts the retry and checks three historical timestamps.

| Cutoff (UTC) | Complete | Decision |
| --- | ---: | --- |
| 07:55 | 1 of 3 | HOLD: B, C |
| 08:00 | 2 of 3 | HOLD: C |
| 08:12 | 3 of 3 | READY |

The Python function accepts `missing_sites(db, "morning", "2026-05-06 08:00")`. Without a cutoff it checks the current state, as before.

Run the focused regression test:

```powershell
py -m unittest -v test_demo.DataChecks.test_historical_cutoff_excludes_late_retry
```

This fictional example assumes fixed run expectations, an append-only log, and UTC timestamps stored as fixed-width `YYYY-MM-DD HH:MM` text. A production audit would also need to retain historical changes to expectations and distinguish when an event occurred from when the system learned about it if events can arrive late.

## 3. Which defect rate belongs on the dashboard?

Site A has 2 defective shipments out of 10. Site B has 9 out of 90. Each shipment counts at most once.

| Question | Calculation | Answer |
| --- | --- | ---: |
| What is the average site rate? | (20% + 10%) / 2 | 15% |
| What share of all shipments had a defect? | (2 + 9) / (10 + 90) | 11% |

[The rate query](sql/03_defect_rates.sql) returns both answers. A site with zero shipments has an undefined rate and is excluded from the site mean. When all sites have zero volume, both results are SQL NULL.

## Run a single test

This test demonstrates how the two totals can pass despite a missing ID.

```powershell
py -m unittest -v test_demo.DataChecks.test_bad_join_passes_both_total_checks_but_loses_a_key
```

The [test suite](test_demo.py) also covers an extra scan, no scans, offsetting quantity errors, a failed load, a retry, missing configuration and zero shipment volume.
