# 5(f) — EXPLAIN ANALYZE: indeksdən əvvəl və sonra

Hər ölçmə 5 dəfə (10 mln sətirlik cədvəldə 3 dəfə) təkrarlanıb, **median** götürülüb.

| hal | sorğu | median_ms | plan |
|---|---|---|---|
| indekslərlə | 5(a) filial × ay | 7.20 | Sequential Scan |
| indekssiz | 5(a) filial × ay | 7.00 | Sequential Scan |
| indekssiz | person_key = 442 (25k) | 0.60 | Index Scan |
| idx_fact_person | person_key = 442 (25k) | 0.50 | Index Scan |
| indekssiz | 10M: 1 sətir (üzv + gün + məşq) | 6.50 | Sequential Scan |
| idx_huge_person | 10M: 1 sətir (üzv + gün + məşq) | 5.80 | Sequential Scan |
| indekssiz | 10M: 1 üzv (~8 800 sətir) | 6.10 | Sequential Scan |
| idx_huge_person | 10M: 1 üzv (~8 800 sətir) | 25.10 | Index Scan |

## Nəticə — indeks burada kömək etmədi (və bu normaldır)

DuckDB sütun əsaslı (columnar) bazadır: `SUM`/`COUNT` aqreqasiyası üçün bütün sütunu vektorlaşdırılmış şəkildə oxumaq ART indeksi ilə sətir-sətir müraciətdən sürətlidir. 10 mln sətirdə `person_key = 442` filtri indekslə **daha yavaş** oldu (6.1 ms → 25.1 ms), çünki filtr 8 800 sətri seçir — seçicilik aşağıdır.

- `EXPLAIN ANALYZE` planında hər iki halda eyni operator görünür; indeks yalnız tək-sətir nöqtəvi axtarışda (PK/`event_id`) üstünlük verir.
- Yazma tərəfi: hər `INSERT`/`UPDATE` indeksi də yeniləyir. Ona görə iri fakt cədvəlində yükləmə zamanı indeksləri sonra qurmaq (və ya ümumiyyətlə qurmamaq) daha düzgündür — 03_load_fact.py məhz buna görə `idx_fact_person`-suz yükləyir.
- PostgreSQL (B-tree) üçün eyni sorğuda `Seq Scan → Index Scan` keçidi gözlənilir; bu maşında PostgreSQL serveri yoxdur, ona görə müqayisə DuckDB daxilində aparılıb.

Tam planlar: `reports/explain_plans.txt`