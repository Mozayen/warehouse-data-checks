-- A warehouse with zero shipments has no defined rate. It gets no weight.
-- Keep full precision until the end. Both percentages use 0 to 100 as the scale.
SELECT
    ROUND(AVG(100.0 * defects / NULLIF(shipments, 0)), 2) AS mean_site_pct,
    ROUND(100.0 * SUM(defects) / NULLIF(SUM(shipments), 0), 2) AS shipment_pct
FROM site_totals;
