-- ============================================================================
-- 5(d) əlavə — müəyyən tarixdən sonra istifadə olunmayan məşqlər
-- Parametr: :tarixden (məs. '2026-11-19')
--
-- NİYƏ LAZIMDIR: bütün dövr üzrə anti-join (d_istifade_olunmayan.sql) 0 sətir
-- qaytarır — 300 məşqin hamısı ən azı 56 dəfə istifadə olunub. Sorğunun
-- düzgün işlədiyini sübut etmək üçün pəncərəni daraldırıq: son 10 gündə
-- istifadə olunmayan məşqlər var. Burada eyni məntiq NOT EXISTS ilə yazılıb —
-- iki anti-join variantı eyni nəticə verməlidir (hesabatda yoxlanılır).
-- ============================================================================
SELECT
    i.item_id,
    i.title AS mesq,
    i.category AS kateqoriya,
    i.list_price AS qiymet
FROM dim_item AS i
WHERE
    NOT EXISTS (
        SELECT 1
        FROM fact_events AS f
        INNER JOIN dim_date AS d ON f.date_key = d.date_key
        WHERE
            f.item_key = i.item_key
            AND d.full_date >= CAST(:tarixden AS DATE)
    )
ORDER BY i.item_id;
