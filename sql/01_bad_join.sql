-- Deliberately flawed. One row now represents a matching scan rather than a receipt.
SELECT r.receipt_id, r.units
FROM receipts AS r
JOIN scan_events AS s ON s.receipt_id = r.receipt_id
ORDER BY r.receipt_id, s.scan_id;
