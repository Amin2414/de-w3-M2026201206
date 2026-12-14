-- ============================================================================
-- 5(e) Filial üzrə gəlir: SCD 2 (tarixi filial) vs SCD 1 (cari filial)
-- Parametr: :plan ('' = hamısı, 'standart' / 'premium')
--
-- SCD 2: hər ziyarət faktında person_key var və o açar KONKRET VERSİYAYA
--        (yəni ziyarət tarixindəki filiala) işarə edir. Gəlir "o vaxtkı filiala"
--        yazılır — keçmiş düzgün qalır.
-- SCD 1: eyni fakt sətrini cari versiya ilə birləşdiririk (person_id üzrə
--        is_current = TRUE). Beləliklə bütün keçmiş ziyarətlər üzvün BUGÜNKÜ
--        filialına köçür — tarixçə itir.
--
-- Fərq = SCD2 − SCD1. Cəmi sıfırdır (eyni faktlar), filiallar arasında isə
-- üzvlərin köçməsi qədər fərq yaranır.
-- ============================================================================
WITH scd2 AS (
    SELECT
        b.branch_name AS filial,
        COUNT(*) AS ziyaret,
        SUM(f.amount) AS gelir
    FROM fact_events AS f
    INNER JOIN dim_person AS p ON f.person_key = p.person_key
    INNER JOIN dim_branch AS b ON p.branch_key = b.branch_key
    WHERE (:plan = '' OR p.plan = :plan)
    GROUP BY 1
),

scd1 AS (
    SELECT
        b.branch_name AS filial,
        COUNT(*) AS ziyaret,
        SUM(f.amount) AS gelir
    FROM fact_events AS f
    INNER JOIN dim_person AS v ON f.person_key = v.person_key  -- faktın versiyası (person_id üçün)
    INNER JOIN dim_person AS cur
        ON
            cur.person_id = v.person_id     -- üzvün bütün versiyaları
            AND cur.is_current                 -- yalnız cari
    INNER JOIN dim_branch AS b ON cur.branch_key = b.branch_key
    WHERE (:plan = '' OR cur.plan = :plan)
    GROUP BY 1
),

müqayise AS (
    SELECT
        COALESCE(s2.filial, s1.filial) AS filial,
        COALESCE(s2.ziyaret, 0) AS scd2_ziyaret,
        COALESCE(s1.ziyaret, 0) AS scd1_ziyaret,
        ROUND(COALESCE(s2.gelir, 0), 2) AS scd2_gelir,
        ROUND(COALESCE(s1.gelir, 0), 2) AS scd1_gelir,
        ROUND(COALESCE(s2.gelir, 0) - COALESCE(s1.gelir, 0), 2) AS ferq_azn
    FROM scd2 AS s2
    FULL OUTER JOIN scd1 AS s1 ON s2.filial = s1.filial
)

SELECT
    COALESCE(filial, 'CƏMİ') AS filial,
    SUM(scd2_ziyaret) AS scd2_ziyaret,
    SUM(scd1_ziyaret) AS scd1_ziyaret,
    SUM(scd2_gelir) AS scd2_gelir,
    SUM(scd1_gelir) AS scd1_gelir,
    SUM(ferq_azn) AS ferq_azn,
    ROUND(100.0 * SUM(ferq_azn) / NULLIF(SUM(scd1_gelir), 0), 2) AS ferq_pct
FROM müqayise
GROUP BY GROUPING SETS ((filial), ())
ORDER BY (filial IS NULL), filial;
