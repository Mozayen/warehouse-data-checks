-- Return sites that owe a file for this run and have no successful completion.
SELECT e.site_id
FROM expected_files AS e
WHERE e.run_id = :run_id
  AND NOT EXISTS (
    SELECT 1 FROM file_log AS f
    WHERE f.run_id = e.run_id
      AND f.site_id = e.site_id
      AND f.status = 'complete'
  )
ORDER BY e.site_id;
