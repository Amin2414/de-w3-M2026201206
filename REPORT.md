# Həftə 3 — Ulduz sxemi və analitik SQL

**Tələbə:** Amin İsmayılov · **ID:** M2026201206 · **Qrup:** M656a
**Domen:** fitnes klubu — *üzv / məşq / ziyarət* (`2026201206 % 4 = 2`)
**Filiallar:** Səbail, Xətai, Binəqədi
**Baza:** DuckDB 2.0 (`db/w3.duckdb`), DDL — `schema.sql`, sorğular — `queries/`

---

## 0. Nəticələr bir baxışda

| Cədvəl | Sətir sayı | Qeyd |
|---|---:|---|
| `dim_date` | 365 | 2026-01-01 — 2026-12-31, bir `INSERT … SELECT` ilə |
| `dim_branch` | 3 | Səbail, Xətai, Binəqədi |
| `dim_item` | 300 | məşqlər, 4 kateqoriya (A–D) |
| `dim_person` | **832** | 800 üzv × SCD 2 versiyaları (+32) |
| `fact_events` | **25 000** | 1 sətir = 1 ziyarət qeydi |

| Göstərici | Dəyər |
|---|---:|
| Ümumi gəlir (11 ay) | **1 363 266.40 AZN** |
| Giriş sayı (`SUM(quantity)`) | 62 542 |
| Orta çek | 54.53 AZN |
| Data aralığı | 2026-01-01 — 2026-11-28 |
| Ən gəlirli ay | 2026-11 (130 380.64 AZN) |
| Ən gəlirli filial | Səbail (461 365.87 AZN) |
| Ən gəlirli xana (filial × ay) | 2026-04 / Səbail — 43 879.14 AZN |
| SCD 2 dəyişikliyi | 32 tətbiq, 14 no-op atlandı |
| Ən çox dəyişən üzv | `person_id 442` — 3 versiya |

---

## 1. Domenin təhlili (tapşırıq 1)

**Biznes prosesi.** Fitnes klubunun 3 filialı var; 800 üzv standart və ya premium planla
qeydiyyatdadır. Üzv istənilən filialda istənilən məşqə (300 məşq, 4 kateqoriya) gəlir və
hər gəliş bir *ziyarət* qeydi yaradır: tarix, filial, məşq, neçə giriş (`quantity` 1–4) və
həmin andaki qiymət. Klub rəhbərliyi filial gəlirini, ay üzrə artımı və hansı məşqlərin işlədiyini
görmək istəyir. Yükləmə zamanı 46 sətirlik `changes` faylı gəlir — üzvlərin filialı/planı
dəyişib; bu dəyişikliklər tarixçə ilə saxlanmalıdır, çünki keçən ayın ziyarəti *o vaxtkı*
filiala aid idi.

**Dənəvərlik (grain):** `fact_events`-də **bir sətir = bir ziyarət qeydi** — bir üzvün bir
məşqə bir gündə bir filialda gəlişi (`quantity` həmin qeyddəki giriş sayı,
`amount = quantity × unit_price`). Bu, ən aşağı səviyyədir: həm üzv, həm məşq, həm tarix,
həm filial üzrə istənilən aqreqasiyanı sonradan qurmaq mümkündür.

---

## 2. Sxem (tapşırıq 2)

### 2.1. Ulduz sxemi

```
                 dim_date                 dim_person (SCD 2)
                     │                          │
   dim_item ──── fact_events (mərkəz) ──── dim_branch
```

- Ölçülər: `dim_date`, `dim_person`, `dim_item`, `dim_branch` (4 ölçü, `dim_date` daxil).
- Fakt: `fact_events` — 4 xarici açar + 3 ölçü (`quantity`, `unit_price`, `amount`).
- Kodla çəkilmiş sxem: **`docs/schema.png`** (mənbə: `docs/schema.mmd`, Mermaid ER).
  Əl ilə çəkilmiş versiya ayrıca şəkildir — bax §11.

### 2.2. DDL — məhdudiyyətlər keyfiyyəti mənbədə qoruyur

```sql
CREATE TABLE fact_events (
    event_id    INTEGER       PRIMARY KEY,
    date_key    INTEGER       NOT NULL,
    person_key  INTEGER       NOT NULL,
    item_key    INTEGER       NOT NULL,
    branch_key  INTEGER       NOT NULL,
    quantity    SMALLINT      NOT NULL,
    unit_price  DECIMAL(10,2) NOT NULL,
    amount      DECIMAL(12,2) NOT NULL,
    CONSTRAINT fk_fact_date   FOREIGN KEY (date_key)   REFERENCES dim_date(date_key),
    CONSTRAINT fk_fact_person FOREIGN KEY (person_key) REFERENCES dim_person(person_key),
    CONSTRAINT fk_fact_item   FOREIGN KEY (item_key)   REFERENCES dim_item(item_key),
    CONSTRAINT fk_fact_branch FOREIGN KEY (branch_key) REFERENCES dim_branch(branch_key),
    CONSTRAINT chk_quantity   CHECK (quantity BETWEEN 1 AND 4),
    CONSTRAINT chk_amount     CHECK (amount = quantity * unit_price)
);
```

| Məhdudiyyət | Nəyi qoruyur | Harada |
|---|---|---|
| `PRIMARY KEY` | hər sətri unikal təyin edir | bütün cədvəllər |
| `FOREIGN KEY` | ölçüsü olmayan fakt yaranmır | `fact_events` (4), `dim_person.branch_key` |
| `NOT NULL` | boş açar/ölçü yoxdur | bütün açar sütunları |
| `CHECK` | `quantity` 1–4, `amount = quantity × unit_price`, `plan IN (…)`, `valid_from <= valid_to`, `date_key = YYYYMMDD` | 9 məhdudiyyət |

`dim_date`-ın `chk_date_key` məhdudiyyəti ilk cəhddə `INT16` daşması verdi
(`2026 * 10000`); `year`/`month` **`CAST(… AS INTEGER)`** ilə çevrildikdən sonra işlədi — bax
`AI_USAGE.md`.

### 2.3. Niyə ulduz, qar dənəciyi deyil?

`dim_item`-də kateqoriya birbaşa saxlanılır (A–D) — ayrıca `dim_category` cədvəli açmırıq.
DuckDB kimi sütun əsaslı bazada yer ucuzdur, `JOIN` isə bahadır: 4 ölçü ilə sorğu 4 `JOIN`-dur,
qar dənəciyində 6–7 olardı.

---

## 3. Yükləmə (tapşırıq 3)

**Ardıcıllıq:** `01_load_dims.py` → `02_scd2.py` → `03_load_fact.py`.
Bütün `INSERT`-lər Python + SQLAlchemy ilə və **parametrli** gedir; hər skript bir tranzaksiyadadır
(xəta olsa yarımçıq vəziyyət qalmır — `engine.begin()`).

| Mərhələ | Nə edir | Müddət |
|---|---|---:|
| `01_load_dims.py` | DDL + `dim_date`, `dim_branch`, `dim_item`, `dim_person` (ilk versiya) | 1.15 san |
| `02_scd2.py` | 46 dəyişikliyi SCD 2 kimi tətbiq edir | 0.43 san |
| `03_load_fact.py` | staging → `fact_events` (set-based `INSERT … SELECT`) | 1.45 san |

> Müddətlər sonuncu ölçmədəndir (`reports/*.md`); maşından və keş vəziyyətindən asılı olaraq
> ±30% dəyişir. Ekran görüntülərindəki rəqəmlər həmin ölçmənin özüdür.

`dim_date` bir sorğu ilə dolur (təqvim cədvəlini Python dövrü ilə qurmuruq):

```sql
INSERT INTO dim_date (date_key, full_date, year, …)
SELECT CAST(strftime(d, '%Y%m%d') AS INTEGER), CAST(d AS DATE), …
FROM range(CAST(:start AS DATE), CAST(:end AS DATE) + INTERVAL 1 DAY, INTERVAL 1 DAY) AS t(d)
```

### 3.1. Yükləmə üsulu — ölçülmüş qərar

| Üsul | Ölçmə | 25 000 sətir üçün |
|---|---|---:|
| `INSERT … SELECT` (set-based) | 0.07 san | **0.07 san** |
| `executemany` (sətir-sətir) | 1.07 san / 2 000 sətir | ~13 san |

Fərq **~190x**-dir (ölçmələr arası 180–230x aralığında dəyişir). Dərslikdəki "böyük həcmdə `to_sql` yavaşdır, `COPY`/set-based sürətlidir"
qeydi öz datamda təsdiqləndi (`reports/insert_bench.md`). Fakt sətri SCD 2 versiyasına
tarix aralığı ilə bağlanır:

```sql
JOIN dim_person p ON p.person_id = s.person_id
                 AND s.event_date BETWEEN p.valid_from AND p.valid_to
```

---

## 4. SCD tip 2 (tapşırıq 4)

### 4.1. Mexanizm

Hər dəyişiklik üçün: cari versiya **bağlanır** (`valid_to = changed_at − 1 gün`,
`is_current = FALSE`), yeni versiya **açılır** (`valid_from = changed_at`,
`valid_to = '9999-12-31'`, `is_current = TRUE`). Fakt sətri `person_key` ilə konkret
versiyaya işarə edir — yəni ziyarət *həmin tarixdəki* filiala yazılır.

### 4.2. Data yenə "təmiz" gəlmədi — iki tələ

1. **Sıra pozulub.** `changes` faylı tarix üzrə sıralı deyil: üzv 442 üçün əvvəl
   `2026-09-01 Səbail`, sonra `2026-08-01 Xətai` gəlir. Sətirlər `(person_id, changed_at)`
   ilə sıralanmasa, versiyaların `valid_from/valid_to` aralığı kəsişər.
2. **No-op dəyişikliklər.** 46 sətrin **14-ü** filialı və planı dəyişmir (məs. üzv 696 iki dəfə
   "Səbail/premium"). Onlar atlanır; əks halda eyni məzmunlu versiyalar yığılar.

Nəticə: **32** real dəyişiklik tətbiq olundu, **14** atlandı, `dim_person` 800 → **832** sətir,
cari versiyaların sayı dəqiq **800**.

### 4.3. Ən çox dəyişən üzv (`queries/scd2_versiyalar.sql`)

```
person_id  person_key  ad       filial     plan      valid_from  valid_to    is_current  versiya
      442         442  üzv_442  Binəqədi   standart  2026-01-01  2026-07-31  False            1
      442         813  üzv_442  Xətai      standart  2026-08-01  2026-08-31  False            2
      442         814  üzv_442  Səbail     standart  2026-09-01  9999-12-31  True             3
```

Bu üzvün 35 ziyarəti üç versiya arasında bölünür: **22** (Binəqədi, yanvar–iyul),
**4** (Xətai, avqust), **9** (Səbail, sentyabr–noyabr).

### 4.4. Bütövlük yoxlamaları (hamısı 0 olmalıdır)

| Yoxlama | Nəticə |
|---|---:|
| Bir üzvə iki cari versiya | 0 |
| Versiya boşluğu / kəsişmə (`valid_from ≠ prev valid_to + 1`) | 0 |
| Bağlanmış versiyada `is_current = TRUE` | 0 |
| Faktın tarixi versiya aralığından kənar | 0 |
| Cari versiya sayı (800 olmalı) | 800 |

---

## 5. Analitik sorğular (tapşırıq 5)

Bütün sorğular `queries/` qovluğunda ayrı fayllardadır və **parametrlidir**
(`:top_n`, `:filial`, `:tarixden`, `:plan` …). Nəticələr: `reports/queries.md`.

### 5(a) Filial üzrə aylıq hadisə sayı və gəlir (CTE) — `a_filial_aylik.sql`

```
 il   ay  filial    hadise  giris   gelir_azn  ay_payi_pct
2026   1  Səbail       767   1907    41261.35          33.5
2026   1  Binəqədi     777   1940    41219.93          33.5
2026   1  Xətai        723   1821    40692.93          33.0
...
(cəmi 33 sətir = 11 ay × 3 filial)
```

CTE ay × filial səviyyəsində aqreqasiya edir, əsas `SELECT` pəncərə funksiyası ilə hər ayın
payını verir. Filiallar arasında tarazlıq güclüdür (hər ay ~33%), çünki üzvlər filiallara
bərabər paylanıb. Ay üzrə cəm 119 843.81 (fevral) — 130 380.64 AZN (noyabr) arasında dəyişir.
Ən yüksək xana: **2026-04 / Səbail — 43 879.14 AZN**.

### 5(b) Hər ayın top-3 məşqi — `b_top3_aylik.sql` (DENSE_RANK)

```
 il   ay  yer  item_id  mesq       kateqoriya  giris  gelir_azn
2026   1    1      179  məşq_179   A              41     1480.10
2026   1    2      221  məşq_221   D              29     1151.30
2026   1    3      199  məşq_199   B              32     1141.44
...
(cəmi 33 sətir)
```

**Niyə `DENSE_RANK`, `RANK` yox?** `RANK()` bərabər gəlirə eyni yer verib növbəti yeri atlayır
(1, 1, 3). Ayın sərhədində bərabərlik olsa, "top-3" 3-dən **az** sətir qaytarardı.
`DENSE_RANK()` yerləri atlamır (1, 1, 2, 3), ona görə həmişə 3 fərqli gəlir səviyyəsi çıxır və
heç bir məşq süni şəkildə kənarda qalmır. `ROW_NUMBER()` isə bərabərləri təsadüfi ayırardı —
bunun üçün biznes qaydası yoxdur.

*Bu datada* bərabərlik top-3 sərhədinə düşmür: `RANK` və `DENSE_RANK` hər ikisi 33 sətir verir
(1500 sətirdə yalnız yer nömrəsi fərqlənir) — yəni seçim prinsipialdır, nəticə isə eynidir.
İl ərzində ən gəlirli məşq: **məşq_285** (9 770.18 AZN, 266 giriş).

### 5(c) Filial üzrə aylıq artım faizi (LAG) — `c_ayliq_artim.sql`

```
 il   ay  filial    gelir_azn  evvelki_ay_azn  artim_pct
2026   1  Binəqədi   41219.93             NaN        NaN
2026   2  Binəqədi   39156.01        41219.93       -5.0
2026   3  Binəqədi   38859.06        39156.01       -0.8
...
```

İlk ay üçün `artim_pct` `NULL`-dur (əvvəlki ay yoxdur) — bu, səhv deyil, düzgün semantikadır;
`NULLIF` sıfıra bölməni bloklayır. Ən böyük artım **Səbail, 2026-11: +11.4%**, ən böyük azalma
**Səbail, 2026-10: −8.4%**.

### 5(d) Heç vaxt istifadə olunmamış məşqlər (anti-join) — `d_istifade_olunmayan.sql`

**Nəticə: 0 sətir.** Bu, sorğunun səhvi deyil: 25 000 ziyarət 300 məşqə bərabər paylanıb,
hər məşq il ərzində ən azı **56** dəfə istifadə olunub (hər ay 299–300 məşq işləyir).
Anti-join-un düzgün işlədiyini sübut etmək üçün eyni məntiq dar pəncərədə təkrarlanır:

`d2_son_gunler_istifadesiz.sql` (`NOT EXISTS`, `:tarixden = '2026-11-19'`) → **18 sətir**:
`39, 46, 63, 104, 126, 145, 153, 164, 166, 167, 181, 196, 200, 212, 227, 257, 279, 290`.
Hər iki variant (`LEFT JOIN … IS NULL` və `NOT EXISTS`) eyni nəticəni verir — yoxlanılıb.

### 5(e) SCD 2 vs SCD 1 — `e_scd1_vs_scd2.sql`

| Filial | SCD 2 ziyarət | SCD 1 ziyarət | SCD 2 gəlir | SCD 1 gəlir | Fərq (AZN) | Fərq % |
|---|---:|---:|---:|---:|---:|---:|
| Binəqədi | 8 277 | 8 242 | 457 553.84 | 457 096.77 | **+457.07** | +0.10 |
| Səbail | 8 171 | 8 264 | 444 425.68 | 448 129.46 | **−3 703.78** | −0.83 |
| Xətai | 8 552 | 8 494 | 461 286.88 | 458 040.17 | **+3 246.71** | +0.71 |
| **CƏMİ** | 25 000 | 25 000 | 1 363 266.40 | 1 363 266.40 | **0.00** | 0.00 |

Şərh: cəmi dəyişmir (eyni faktlar), dəyişən **bölgüdür**. SCD 1 bütün keçmiş ziyarətləri üzvün
*bugünkü* filialına köçürür; SCD 2 isə hər ziyarəti *o tarixdəki* filialda saxlayır.
Rəhbər üçün düzgün olan SCD 2-dir: keçən ilin filial müdiri öz gəlirini itirməməlidir.
SCD 1 yalnız "indi kim harada yaşayır" tipli suallar üçün uyğundur.

> Qeyd: burada filial **üzvün versiyasındakı** filialdır (`dim_person.branch_key`); §0-dakı
> filial gəliri isə **ziyarətin öz** filialıdır (`fact_events.branch_key`). İkisi fərqli
> sualdır — ona görə rəqəmlər fərqlidir (Səbail: 461 365.87 vs 444 425.68 AZN).

---

## 6. İndeks və EXPLAIN ANALYZE (tapşırıq 5f)

Ən yavaş analitik sorğu — 5(a) (≈9–18 ms; 33 sətir, 4 `JOIN`). Ölçmə: 5 təkrar, median.
Tam planlar: `reports/explain_plans.txt`.

| Hal | Sorğu | Median | Plan |
|---|---|---:|---|
| indekslərlə (`idx_fact_date`, `idx_fact_branch`) | 5(a) | 8.30 ms | Sequential Scan |
| indekssiz | 5(a) | 7.20 ms | Sequential Scan |
| indekssiz | `person_key = 442` (25k) | 0.80 ms | Index Scan |
| `idx_fact_person` ilə | `person_key = 442` (25k) | 0.50 ms | Index Scan |
| indekssiz | 10 mln sətirdə 1 sətir (üzv+gün+məşq) | 7.50 ms | Sequential Scan |
| `idx_huge_person` ilə | 10 mln sətirdə 1 sətir (üzv+gün+məşq) | 6.00 ms | Sequential Scan |
| indekssiz | 10 mln sətirdə 1 üzv (~8 800 sətir) | 6.60 ms | Sequential Scan |
| `idx_huge_person` ilə | 10 mln sətirdə 1 üzv (~8 800 sətir) | 26.70 ms | Index Scan |

> Median dəyərlər; təkrar ölçmələrdə ±10–20% dəyişir (5(a) 7–12 ms, 8 800 sətirlik filtr
> indekslə 25–29 ms). Rəqəmlər `reports/explain.md` ilə eynidir.

**Şərhi (bu, gözlənilməz nəticədir və düzgün izahı var):** DuckDB sütun əsaslı bazadır və
`SUM`/`COUNT` üçün bütün sütunu vektorlaşdırılmış şəkildə oxuyur; ART indeksi isə sətir-sətir
müraciət tələb edir. Ona görə 5(a)-da plan ümumiyyətlə dəyişmir, 10 mln sətirdə isə indeks
sorğunu **4.0x yavaşladır** (6.6 → 26.7 ms) — filtr 8 800 sətri seçir, seçicilik aşağıdır.
İndeks yalnız tək-sətir nöqtəvi axtarışda (PK, `event_id`) üstünlük verir.

**Nəticə:** "hər sütuna indeks qoy" stereotipi yanlışdır; dərslikdəki "indeksin təsirini
`EXPLAIN ANALYZE` ilə ölçün" tövsiyəsi öz datamda təsdiqləndi. Yazma tərəfi də var: hər
`INSERT`/`UPDATE` indeksi yeniləyir — ona görə `03_load_fact.py` faktı `idx_fact_person`-suz
yükləyir, indeks yalnız sorğu mərhələsində (və lazım olsa) yaradılır.

PostgreSQL-də eyni sorğuda `Seq Scan → Index Scan` keçidi gözlənilir; bu maşında PostgreSQL
serveri yoxdur, ona görə müqayisə DuckDB daxilində aparıldı (bax `DECISIONS.md` #5).

---

## 7. SQL injection (tapşırıq 6)

Yalnız lokal bazada (`db/w3.duckdb`). `scripts/06_injection.py`:

| Variant | Giriş | Nəticə |
|---|---|---|
| təhlükəli (f-string) | `Səbail` | 8 464 ziyarət, 461 365.87 AZN |
| təhlükəli (f-string) | `Səbail' OR '1'='1` | **25 000 ziyarət** — filtr ləğv olundu |
| təhlükəli (f-string) | `' OR 1=1 --` | 25 000 ziyarət |
| təhlükəli (f-string) | `X' UNION SELECT COUNT(*), 0 FROM dim_person --` | **832** — başqa cədvəl oxundu |
| təhlükəsiz (parametr) | eyni 4 giriş | 8 464 · 0 · 0 · 0 |

Parametrli sorğuda dəyər SQL mətnindən **ayrı** ötürülür və heç vaxt kod kimi təhlil olunmur;
`Səbail' OR '1'='1` sadəcə "belə adlı filial yoxdur" deməkdir. Əlavə qaydalar:
cədvəl/sütun adları parametrləşdirilə bilməz → **allowlist** (`safe_identifier`),
pipeline istifadəçisinə minimal hüquq (yalnız lazım olan `SELECT`/`INSERT`).

---

## 8. Maraqlı məsləhətlər — sınanmış 4 alət

| Alət | Nə etdim | Nə öyrəndim |
|---|---|---|
| **Mermaid `erDiagram`** | `docs/schema.mmd` — sxemin Git-də versiyalanan təsviri | Sxem kod olanda dəyişiklik `diff`-də görünür; şəkil əl ilə yenilənmir |
| **`range()` ilə `dim_date`** | 365 sətri bir `INSERT … SELECT` ilə | Təqvim cədvəlini Python dövrü ilə qurmaq lazım deyil — 1 sorğu kifayətdir |
| **`QUALIFY`** | `queries/b2_top3_qualify.sql` — 5(b)-nin alt sorğusuz variantı | Pəncərə funksiyasının nəticəsini `HAVING` kimi filtrələyir; nəticə 5(b) ilə eynidir (33 sətir) |
| **`sqlfluff`** | `python -m sqlfluff lint queries` → təmiz | Komandada vahid SQL üslubu; 205 format xətasını avtomatik düzəltdi |

`sqlfluff` üçün `.sqlfluff` konfiqurasiyası repodadır (dialect `duckdb`, `:param` dəstəyi).
İki qayda söndürülüb: `RF02` (bind parametrlərini sütun kimi görür) və `AM06` (`GROUP BY 1`
ilə sütun adı qarışığı) — səbəbləri konfiqurasiyada yazılıb.

---

## 9. Bütövlük yoxlamaları — yekun

| Yoxlama | Gözlənilən | Nəticə |
|---|---|---|
| `fact_events` sətir sayı = CSV sətir sayı | 25 000 | 25 000 |
| Ölçüsüz fakt sətri | 0 | 0 |
| Fakt tarixi versiyadan kənar | 0 | 0 |
| `amount ≠ quantity × unit_price` | 0 | 0 |
| Təkrar `event_id` | 0 | 0 |
| Bir üzvə iki cari versiya | 0 | 0 |
| Versiya boşluğu/kəsişməsi | 0 | 0 |
| `dim_person` cari versiyaları | 800 | 800 |
| Ümumi gəlir (pandas ilə müstəqil hesab) | 1 363 266.40 | 1 363 266.40 |

---

## 10. Şifahi müdafiə hazırlığı

Müəllim sorğunu yerində dəyişməyi istəyəcək. Hazır cavablar:

| Dəyişiklik | Nə etmək | Gözlənilən nəticə |
|---|---|---|
| Top-5 (top-3 yerinə) | `:top_n = 5` parametrini dəyişmək | 55 sətir (11 ay × 5) |
| `RANK` əvəzinə `DENSE_RANK` | 5(b)-də funksiyanı dəyişmək | Bu datada eyni 33 sətir; bərabərlik olsa, RANK daha az sətir verər |
| Artımı mütləq fərqlə | `artim_pct` → `gelir − evvelki_ay` | 33 sətir, faiz yerinə AZN |
| Yalnız bir filial | 5(a)-ya `WHERE b.branch_name = :filial` | 11 sətir |
| SCD 2 əvəzinə SCD 1 | `p.person_key` yerinə `cur.is_current` şərti | Filial bölgüsü dəyişər, cəmi 1 363 266.40 qalar |
| 5(d)-ni daraltmaq | `:tarixden` parametrini dəyişmək | Pəncərə daraldıqca istifadəsiz məşq sayı artar |
| Dənəvərliyi dəyişmək (üzv × ay) | `GROUP BY person, month` + `SUM(quantity)` | 8 800-ə yaxın sətir; "bir sətir = bir üzvün bir ayı" |

**Veriləcək əsas cavab:** dənəvərlik seçimi bütün sxemi müəyyən edir; SCD 2 tarixçəni saxlayır,
SCD 1 onu itirir; indeks həmişə kömək etmir — ölçmək lazımdır.

---

## 11. Məhdudiyyətlər və təhvil

- **Əl ilə çəkilmiş sxem** ayrıca fiziki işdir: kağızda çəkilir, küncündə ad, ID və tarix
  **əl yazısı** ilə olur, şəkli `screenshots/00_sxem_el_ile.jpg` kimi repoya əlavə olunur.
  Kod analoqu `docs/schema.png`-dir (§2.1).
- **PostgreSQL** bu maşında yoxdur; DB kimi DuckDB seçildi (tapşırıq icazə verir). DDL
  standart SQL-dir, PostgreSQL-ə keçid üçün yalnız `nextval` → `SERIAL`/`IDENTITY` dəyişməlidir.
- `data/` və `db/` repoya yüklənmir (xam data tələbəyə məxsusdur və həcmlidir); baza
  `01 → 02 → 03` skriptləri ilə 6 saniyədə bərpa olunur.
- Bütün rəqəmlər **M2026201206** ID-si ilə yaradılmış data üzrəndir; müəllim generatoru eyni
  ID ilə işə salanda eyni datanı alacaq (`random.Random(sid)` sabit toxumdur).
