-- ============================================================================
-- 5(a) Filial üzrə aylıq hadisə sayı və gəlir — CTE ilə
-- Parametrlər: :ay_from, :ay_to  (YYYYMM formatında, məs. 202601 / 202612)
--
-- CTE (monthly) əvvəl ay × filial səviyyəsində aqreqasiya edir, əsas SELECT
-- isə həmin nəticə üzərində pəncərə funksiyası ilə ayın payını hesablayır.
-- ============================================================================
WITH monthly AS (
    SELECT
        d.year,
        d.month,
        b.branch_name,
        COUNT(*) AS hadise_sayi,
        SUM(f.quantity) AS giris_sayi,
        SUM(f.amount) AS gelir
    FROM fact_events AS f
    INNER JOIN dim_date AS d ON f.date_key = d.date_key
    INNER JOIN dim_branch AS b ON f.branch_key = b.branch_key
    WHERE d.date_key // 100 BETWEEN :ay_from AND :ay_to   -- YYYYMM
    GROUP BY 1, 2, 3
)

SELECT
    year AS il,
    month AS ay,
    branch_name AS filial,
    hadise_sayi,
    giris_sayi,
    ROUND(gelir, 2) AS gelir_azn,
    ROUND(
        100.0 * gelir
        / SUM(gelir) OVER (PARTITION BY year, month), 1
    ) AS ay_payi_pct
FROM monthly
ORDER BY year ASC, month ASC, gelir DESC, filial ASC;
