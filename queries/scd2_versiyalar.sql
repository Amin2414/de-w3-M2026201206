-- ============================================================================
-- 4. SCD 2 — bir üzvün BÜTÜN versiyaları
-- Parametr: :person_id
--
-- Hər versiya: valid_from / valid_to aralığı, o dövrdəki filial və plan.
-- is_current = TRUE olan sətir üzvün indiki vəziyyətidir.
-- versiya sütunu ROW_NUMBER ilə verilir — "neçənci versiya" sualına cavab.
-- ============================================================================
SELECT
    v.person_id,
    v.person_key,
    v.name AS ad,
    b.branch_name AS filial,
    v.plan,
    v.valid_from,
    v.valid_to,
    v.is_current,
    ROW_NUMBER() OVER (PARTITION BY v.person_id ORDER BY v.valid_from) AS versiya,
    (
        SELECT COUNT(*) FROM dim_person AS x
        WHERE x.person_id = v.person_id
    ) AS cem_versiya
FROM dim_person AS v
INNER JOIN dim_branch AS b ON v.branch_key = b.branch_key
WHERE v.person_id = :person_id
ORDER BY v.valid_from;
