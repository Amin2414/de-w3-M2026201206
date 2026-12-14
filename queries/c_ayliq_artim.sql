-- ============================================================================
-- 5(c) Filial üzrə aylıq artım faizi — LAG
-- Parametr: :filial  ('' = bütün filiallar)
--
-- LAG(gelir) OVER (PARTITION BY filial ORDER BY il, ay) hər ayın qarşısına
-- əvvəlki ayın gəlirini qoyur; faiz NULLIF ilə sıfıra bölmədən qorunur.
-- İlk ay üçün əvvəlki ay yoxdur -> artım NULL (hesabatda "—" kimi göstərilir).
-- ============================================================================
WITH monthly AS (
    SELECT
        d.year AS il,
        d.month AS ay,
        b.branch_name AS filial,
        SUM(f.amount) AS gelir
    FROM fact_events AS f
    INNER JOIN dim_date AS d ON f.date_key = d.date_key
    INNER JOIN dim_branch AS b ON f.branch_key = b.branch_key
    GROUP BY 1, 2, 3
),

growth AS (
    SELECT
        il,
        ay,
        filial,
        gelir,
        LAG(gelir) OVER (PARTITION BY filial ORDER BY il, ay) AS evvelki_ay,
        ROUND(
            100.0 * (gelir - LAG(gelir) OVER (PARTITION BY filial ORDER BY il, ay))
            / NULLIF(LAG(gelir) OVER (PARTITION BY filial ORDER BY il, ay), 0), 1
        ) AS artim_pct
    FROM monthly
)

SELECT
    il,
    ay,
    filial,
    artim_pct,
    ROUND(gelir, 2) AS gelir_azn,
    ROUND(evvelki_ay, 2) AS evvelki_ay_azn
FROM growth
WHERE (:filial = '' OR filial = :filial)
ORDER BY filial, il, ay;
