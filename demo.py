"""Three warehouse data checks. Run with Python 3 and the standard library."""

import sqlite3
from datetime import datetime
from collections import Counter
from contextlib import closing
from pathlib import Path

SQL = Path(__file__).resolve().parent / "sql"


def query(name):
    return (SQL / name).read_text(encoding="utf-8")


def sample_db():
    """Return an isolated in-memory connection owned by the caller."""
    db = sqlite3.connect(":memory:")
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(query("sample_data.sql"))
    return db


def receipt_issues(db, rows):
    """Compare the joined rows to source IDs and units before accepting a report."""
    source = dict(db.execute("SELECT receipt_id, units FROM receipts"))
    counts = Counter(row[0] for row in rows)
    return {
        "missing": sorted(source.keys() - counts.keys()),
        "unexpected": sorted(counts.keys() - source.keys()),
        "duplicate": sorted(key for key, count in counts.items() if count > 1),
        "wrong_units": sorted({
            row[0] for row in rows if row[0] in source and source[row[0]] != row[1]
        }),
    }


def missing_sites(db, run_id, as_of=None):
    """Check current or historical completeness using fixed-width UTC timestamps."""

    expected = db.execute(
        "SELECT COUNT(*) FROM expected_files WHERE run_id = ?", (run_id,)
    ).fetchone()[0]
    if not expected:
        raise ValueError(f"No sites were configured for run {run_id!r}")
    params = {"run_id": run_id}
    name = "02_missing_sites.sql"
    if as_of is not None:
        if datetime.strptime(as_of, "%Y-%m-%d %H:%M").strftime("%Y-%m-%d %H:%M") != as_of:
            raise ValueError("Use YYYY-MM-DD HH:MM in UTC")
        params["as_of"] = as_of
        name = "02_missing_sites_as_of.sql"
    rows = db.execute(query(name), params)
    return [row[0] for row in rows]


def rates(db):
    return db.execute(query("03_defect_rates.sql")).fetchone()


def main():
    with closing(sample_db()) as db:
        print("1. Can I trust the join?")
        for name, path in [("Raw", "01_bad_join.sql"), ("Fixed", "01_fix_join.sql")]:
            rows = db.execute(query(path)).fetchall()
            units = sum(row[1] for row in rows)
            print(f"   {name}: {len(rows)} rows, {units} units, IDs {[row[0] for row in rows]}")
            issues = receipt_issues(db, rows)
            for kind, ids in issues.items():
                if ids:
                    print(f"   {kind}: {', '.join(ids)}")
            if not any(issues.values()):
                print("   All receipt IDs and unit counts matched.")

        print("\n2. Which site has no completed file?")
        missing = missing_sites(db, "morning")
        print("   Hold publication. Waiting on " + ", ".join(missing) if missing
              else "   All expected sites completed.")

        print("\n   Replay the deadline after site C retries:")
        db.execute("INSERT INTO file_log VALUES ('morning', 'C', 'complete', '2026-05-06 08:12')")
        for cutoff in ("07:55", "08:00", "08:12"):
            outstanding = missing_sites(db, "morning", f"2026-05-06 {cutoff}")
            decision = "HOLD: " + ", ".join(outstanding) if outstanding else "READY"
            print(f"   {cutoff} UTC: {decision}")

        print("\n3. Which defect rate answers the question?")
        by_site, by_shipment = rates(db)
        print(f"   Mean warehouse rate: {by_site:g}%")
        print(f"   Share of shipments with a defect: {by_shipment:g}%")


if __name__ == "__main__":
    main()
