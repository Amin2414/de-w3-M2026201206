# Müdafiəyə hazırlıq — sorğuları yerində dəyişmək

Müəllim istənilən sorğunu yerində dəyişə bilər. Aşağıda hər sorğu üçün **hansı sətri**
dəyişmək lazım olduğu və nəticənin necə dəyişəcəyi yazılıb. Hamısını `show_query.py` ilə
yoxlamaq olar (məs. `python scripts\show_query.py a_filial_aylik ay_from=202603 ay_to=202606`).

## 5(a) `a_filial_aylik.sql` — CTE + JOIN + `SUM`

| Müəllim nə istəyə bilər | Nəyi dəyişmək |
|---|---|
| "Yalnız 2-ci rüb" | `ay_from=202604 ay_to=202606` (filtr `d.year * 100 + d.month` üzərindədir) |
| "Filial əvəzinə ay üzrə cəm" | `GROUP BY`-dən `b.branch_name`-i çıxar, `SELECT`-dən də |
| "Gəlir əvəzinə ziyarət sayı" | `SUM(f.amount)` → `COUNT(*)` |
| "Faiz payını da göstər" | `SUM(gelir) OVER (PARTITION BY il, ay)` ilə böl |

Nəticə: 33 sətir (11 ay × 3 filial), cəm **1 363 266.40 AZN**.

## 5(b) `b_top3_aylik.sql` — `DENSE_RANK`

| Müəllim nə istəyə bilər | Nəyi dəyişmək |
|---|---|
| "Top-5" | `top_n=5` |
| "`RANK` ilə et" | `DENSE_RANK()` → `RANK()` |
| "`ROW_NUMBER` ilə et" | `ROW_NUMBER()` — bərabərlikdə birini itirir |
| "Kateqoriya üzrə top-3" | `PARTITION BY il, ay` → `PARTITION BY il, ay, category` |
| "Alt sorğusuz variant" | `queries/b2_top3_qualify.sql` (`QUALIFY`) |

**Fərq:** `RANK` bərabər qiymətlərdən sonra yerleri atlayır (1,1,3), `DENSE_RANK` atlamır
(1,1,2). Bu datada hər iki variant 33 sətir verir (bərabər cəm olmur), lakin məntiqcə
"top-3 məşq" üçün `DENSE_RANK` düzgündür.

## 5(c) `c_ayliq_artim.sql` — `LAG`

| Müəllim nə istəyə bilər | Nəyi dəyişmək |
|---|---|
| "Yalnız Səbail" | `filial=Səbail` |
| "Artımı faiz yox, AZN ilə" | `gelir - prev_gelir` (yeni sütun) |
| "Əvvəlki ay yox, əvvəlki rüb" | `LAG(gelir, 3)` |
| "Ən böyük artımı tap" | `ORDER BY artim_pct DESC LIMIT 5` |

İlk ay `NULL`-dur (əvvəlki ay yoxdur) — `LAG`-ın təbii nəticəsidir. Ekstremumlar:
Səbail 2026-11 **+11.4%**, Səbail 2026-10 **−8.4%**.

## 5(d) `d_istifade_olunmayan.sql` — anti-join

| Müəllim nə istəyə bilər | Nəyi dəyişmək |
|---|---|
| "Nəticə niyə boşdur?" | 300 məşqin **hamısı** işlənib (min. 56 dəfə) → anti-join düzgün işləyir, data belədir |
| "İşlədiyini göstər" | `d2_son_gunler_istifadesiz.sql` — son 10 gündə işlənməyən 18 məşq |
| "`NOT IN` ilə yaz" | `NOT IN (SELECT item_key FROM fact_events)` — `NULL` olsa səhv verər |
| "`EXCEPT` ilə yaz" | `SELECT item_key FROM dim_item EXCEPT SELECT item_key FROM fact_events` |
| "Kateqoriya üzrə" | `kateqoriya=A` |

## 5(e) `e_scd1_vs_scd2.sql` — SCD 2 vs SCD 1

| Müəllim nə istəyə bilər | Nəyi dəyişmək |
|---|---|
| "Yalnız premium üzvlər" | `plan=premium` |
| "Fərqi AZN ilə göstər" | `scd2_gelir - scd1_gelir` (artıq `ferq` sütunundadır) |
| "Niyə cəm 0-dır?" | Hər ziyarət bir filiala yazılır: bir filialda azalan, digərində çoxalan — cəm dəyişmir, **bölgü** dəyişir |

Fərqlər: Binəqədi **+457.07**, Səbail **−3 703.78**, Xətai **+3 246.71** AZN (cəm 0.00).

## SCD 2 — `scd2_versiyalar.sql`

`person_id=442` → 3 versiya: Binəqədi (01-01…07-31) → Xətai (08-01…08-31) → Səbail (09-01…).
Ziyarətlər tarixə görə bölünür: 22 / 4 / 9. Filtr `s.event_date BETWEEN p.valid_from AND p.valid_to`
— məhz bu şərt SCD 2-nin bütün mənasıdır; onsuz bütün ziyarətlər cari filiala yazılardı.

## 6. Injection

`06_injection.py`-də `f"... = '{filial}'"` sətri təhlükəlidir; `text(sql)` + `{"filial": ...}`
təhlükəsizdir. `' OR 1=1 --` şərh işarəsi ilə qalan şərti silir → 25 000 sətir.
Parametrli variantda eyni mətn sadəcə "belə filial yoxdur" → 0 sətir.

## Yadda saxlanmalı rəqəmlər

| Nə | Dəyər |
|---|---|
| Ziyarət / üzv / məşq / filial | 25 000 / 800 (+32 versiya) / 300 / 3 |
| Gəlir / giriş / orta çek | 1 363 266.40 AZN / 62 542 / 54.53 AZN |
| Data aralığı | 2026-01-01 — 2026-11-28 |
| Ən gəlirli filial (ziyarət üzrə) | Səbail 461 365.87 AZN |
| Ən çox dəyişən üzv | 442 — 3 versiya |
| 5(f) nəticəsi | indeks 10 mln sətirdə 4x **yavaşladır** (6.6 → 26.7 ms) |
