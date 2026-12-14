-- ============================================================================
-- 5(b) variantı — DuckDB-nin QUALIFY imkanı ilə
-- Parametr: :top_n
--
-- Eyni nəticə, lakin pəncərə funksiyasının nəticəsi ALT SORĞU olmadan filtrələnir:
-- QUALIFY həmin filtr məntiqini HAVING-in pəncərə funksiyaları üçün analoqu kimi işlədir.
-- Oxunaqlılıq artır, plan eyni qalır. (Maraqlı məsləhətlər bölməsi üçün sınaq.)
-- ============================================================================
WITH item_month AS (
    SELECT
        d.year AS il,
        d.month AS ay,
        i.item_id,
        i.title,
        SUM(f.quantity) AS giris,
        SUM(f.amount) AS gelir
    FROM fact_events AS f
    INNER JOIN dim_date AS d ON f.date_key = d.date_key
    INNER JOIN dim_item AS i ON f.item_key = i.item_key
    GROUP BY 1, 2, 3, 4
)

SELECT
    il,
    ay,
    item_id,
    title AS mesq,
    giris,
    ROUND(gelir, 2) AS gelir_azn,
    DENSE_RANK() OVER (PARTITION BY il, ay ORDER BY gelir DESC) AS yer
FROM item_month
QUALIFY yer <= :top_n
ORDER BY il ASC, ay ASC, yer ASC, gelir_azn DESC, item_id ASC;
