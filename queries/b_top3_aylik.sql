-- ============================================================================
-- 5(b) Hər ayın top-3 məşqi — DENSE_RANK
-- Parametr: :top_n (adətən 3)
--
-- NİYƏ DENSE_RANK, RANK yox?
--   RANK() bərabər gəlirli iki məşqə eyni yer verir və növbəti yeri ATLAYIR
--   (1, 1, 3 …). Ayın sərhəddində belə bərabərlik olsa, "top-3" sorğusu 3-dən
--   AZ sətir qaytara bilər. DENSE_RANK() yerləri atlamır (1, 1, 2, 3 …), ona görə
--   həmişə ən azı 3 fərqli gəlir səviyyəsi qaytarır və heç bir məşq süni şəkildə
--   kənarda qalmır. Biznes sualı "ayın ən gəlirli 3 səviyyəsi"dirsə DENSE_RANK,
--   "dəqiq 3 sətir, bərabərlikdə təsadüfi seçim"dirsə ROW_NUMBER düzgündür —
--   biz birincisini seçdik, çünki bərabər nəticəli məşqləri ayırmaq üçün
--   heç bir biznes qaydası yoxdur.
-- ============================================================================
WITH item_month AS (
    SELECT
        d.year AS il,
        d.month AS ay,
        i.item_id,
        i.title,
        i.category,
        SUM(f.quantity) AS giris,
        SUM(f.amount) AS gelir
    FROM fact_events AS f
    INNER JOIN dim_date AS d ON f.date_key = d.date_key
    INNER JOIN dim_item AS i ON f.item_key = i.item_key
    GROUP BY 1, 2, 3, 4, 5
),

ranked AS (
    SELECT
        *,
        DENSE_RANK() OVER (PARTITION BY il, ay ORDER BY gelir DESC) AS yer
    FROM item_month
)

SELECT
    il,
    ay,
    yer,
    item_id,
    title AS mesq,
    category AS kateqoriya,
    giris,
    ROUND(gelir, 2) AS gelir_azn
FROM ranked
WHERE yer <= :top_n
ORDER BY il ASC, ay ASC, yer ASC, gelir_azn DESC, item_id ASC;
