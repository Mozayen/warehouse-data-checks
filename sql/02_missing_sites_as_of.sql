-- Return expected sites without a successful completion by the given cutoff.
SELECT e.site_id
FROM expected_files AS e
WHERE e.run_id = :run_id
  AND NOT EXISTS (
    SELECT 1 FROM file_log AS f
    WHERE f.run_id = e.run_id
      AND f.site_id = e.site_id
      AND f.status = 'complete'
    AND f.event_at <= :as_of
  )
ORDER BY e.site_id;
