-- ============================================================================
-- 5(d) Heç vaxt istifadə olunmamış məşqlər — anti-join
-- Parametr: :kateqoriya ('' = hamısı)
--
-- Anti-join = LEFT JOIN + "sağ tərəfdə NULL" şərti. Bu, "element var, amma
-- heç bir ziyarətdə rast gəlmir" sualına cavab verir.
-- DİQQƏT: şərt WHERE-də yox, JOIN-un nəticəsi üzərində yoxlanılır (f.item_key IS NULL) —
-- ON-a status şərti yazsaydıq LEFT JOIN səssizcə INNER JOIN-a çevrilərdi.
-- ============================================================================
SELECT
    i.item_id,
    i.title AS mesq,
    i.category AS kateqoriya,
    i.list_price AS qiymet
FROM dim_item AS i
LEFT JOIN fact_events AS f ON i.item_key = f.item_key
WHERE
    f.item_key IS NULL
    AND (:kateqoriya = '' OR i.category = :kateqoriya)
ORDER BY i.item_id;
