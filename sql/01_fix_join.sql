-- Count scans first so the join preserves one row per source receipt.
WITH scans AS (
    SELECT receipt_id, COUNT(*) AS scan_count
    FROM scan_events
    GROUP BY receipt_id
)
SELECT r.receipt_id, r.units, COALESCE(s.scan_count, 0) AS scan_count
FROM receipts AS r
LEFT JOIN scans AS s ON s.receipt_id = r.receipt_id
ORDER BY r.receipt_id;
