# Qərar jurnalı — Həftə 3

Hər qərar üçün: **kontekst → qərar → rədd edilən alternativ → səbəb → nəticə**.
Rəqəmlər `M2026201206` ID-si ilə yaradılmış data üzrəndir.

---

## 1. Dənəvərlik (grain): bir sətir = bir ziyarət

**Kontekst.** Xam `events` faylı hər gəlişi ayrıca sətir kimi verir: `event_id, person_id,
item_id, branch, event_date, quantity`. Hesabatlar isə ay, filial, məşq və üzv kəsimlərini tələb edir.

**Qərar.** `fact_events`-də **bir sətir = bir ziyarət qeydi** — bir üzvün bir gündə bir məşqə
bir filialda gəlişi. Ölçülər: `quantity` (1–4 giriş), `unit_price`, `amount`.

**Rədd edilən alternativ.** Üzv × ay səviyyəsində aqreqasiya olunmuş fakt cədvəli
(`person_key, month_key, visits, revenue`).

**Səbəb.** Aqreqasiya dönməzdir: "hansı məşq ayın top-3-nə düşdü" (5b) və ya "hansı məşq heç
istifadə olunmadı" (5d) suallarını sonradan qurmaq mümkün olmaz. Ən aşağı səviyyə bütün
hesabatları əhatə edir, yuxarı səviyyələr isə `GROUP BY` ilə 1 saniyədən tez qurulur.

**Nəticə.** 25 000 sətir; istənilən kəsim (ay, filial, kateqoriya, üzv) mümkündür.

---

## 2. Surroqat açar: `person_key`, `item_key`

**Kontekst.** `person_id` və `item_id` generatorun verdiyi təbii açarlardır (1…800, 1…300).
SCD 2 versiyaları yarandıqda bir `person_id`-nin bir neçə sətri olur — `person_id` artıq
`dim_person`-un unikal açarı deyil.

**Qərar.** Hər ölçüyə süni tam ədəd açar: `person_key`, `item_key` (`DEFAULT nextval(...)`),
təbii açar isə ayrıca sütunda (`person_id`, `item_id`) saxlanılır. Fakt yalnız surroqat açarla
birləşir.

**Rədd edilən alternativ A.** Faktda təbii açar (`person_id`) + tarix aralığı ilə `BETWEEN`
birləşməsi.

**Rədd edilən alternativ B.** `(person_id, valid_from)` kompozit açarı faktda daşımaq.

**Səbəb.** A variantı hər sorğuda aralıq müqayisəsi tələb edir, indeks səmərəsini azaldır və
yanlış versiyaya düşmə riski yaradır. B variantı 4 cədvəldən 3-də kompozit açar deməkdir —
`JOIN` şərtləri şişir, fakt cədvəli 8 bayt əvəzinə 12+ bayt saxlayır. Surroqat açar bir
sütundur, dəyişməzdir (təbii açar dəyişsə də fakt toxunulmur) və `person_key = 442` kimi
nöqtəvi axtarışa imkan verir.

**Nəticə.** `dim_person` 800 təbii açar → 832 surroqat açar; faktda 4 ədəd 4 baytlıq `INTEGER`.

---

## 3. SCD tipi: tip 2 (tarixçəli), tip 1 deyil

**Kontekst.** `changes` faylı 46 sətirdə üzvlərin filialını/planını dəyişir. Sual: keçmiş
ziyarətlər hansı filiala aid olsun?

**Qərar.** `dim_person` **SCD tip 2**: hər dəyişiklik köhnə sətri bağlayır
(`valid_to = changed_at − 1 gün`, `is_current = FALSE`) və yenisini açır
(`valid_from = changed_at`, `valid_to = '9999-12-31'`, `is_current = TRUE`). Fakt
`person_key` ilə konkret versiyaya bağlanır.

**Rədd edilən alternativ.** SCD tip 1 — mövcud sətri `UPDATE` etmək (tarixçə yox).
Tip 3 — əvvəlki dəyəri ayrıca sütunda saxlamaq (`previous_branch`).

**Səbəb.** Biznes sualı məhz tarixçədir: "keçən ay Səbail filialının gəliri nə qədər idi?"
SCD 1-də üzv köçəndə bütün keçmiş gəliri yeni filiala keçir — filial müdiri öz keçmiş
nəticəsini itirir. Ölçmə (`queries/e_scd1_vs_scd2.sql`): SCD 1 Səbailin gəlirini
**+3 703.78 AZN** şişirdir, Xətaini **−3 246.71 AZN** azaldır. Tip 3 yalnız bir əvvəlki
dəyəri saxlayır; 442 nömrəli üzv 3 versiyaya malikdir, yəni tip 3 onu itirərdi.

**Nəticə.** 800 → 832 sətir, 32 real dəyişiklik, 14 no-op atlandı, cari versiya sayı 800.

---

## 4. Sürücü: DuckDB (PostgreSQL deyil)

**Kontekst.** Tapşırıq "PostgreSQL **və ya** DuckDB" deyir. Bu maşında PostgreSQL serveri
qurulmayıb; `psql` və `pg_ctl` yoxdur.

**Qərar.** DuckDB 2.0.1 + SQLAlchemy (`duckdb-engine` 0.17.0), fayl `db/w3.duckdb`.

**Rədd edilən alternativ.** PostgreSQL-i bu gecə qurmaq / Docker konteyneri qaldırmaq.

**Səbəb.** Vaxt büdcəsi 2 saatdır; DuckDB quraşdırma tələb etmir, DDL standart SQL-dir,
`EXPLAIN ANALYZE`, `CHECK`, `FOREIGN KEY`, `GROUPING SETS`, `QUALIFY` dəstəklənir. Fərqlər
sənədləşdirilib: `GENERATED … AS IDENTITY` yoxdur (ardıcıllıq işlədilib), FK ilə istinad
olunan sətri `UPDATE` etmək mümkün deyil (ETL sırası dəyişdirildi — bax #5).

**Nəticə.** Baza 6 saniyədə tam bərpa olunur; PostgreSQL-ə keçid üçün yalnız
`nextval` → `SERIAL`/`IDENTITY` dəyişməlidir.

---

## 5. ETL sırası: ölçülər → SCD 2 → fakt

**Kontekst.** Dərslikdəki təbii sıra: ölçülər → fakt → sonra `changes`-i tətbiq et. DuckDB
fakt yükləndikdən sonra `dim_person` sətrini `UPDATE` etməyə icazə vermir:
`Violates foreign key constraint … still referenced`.

**Qərar.** `01_load_dims.py` → `02_scd2.py` → `03_load_fact.py`: SCD 2 dəyişiklikləri fakt
yüklənməmişdən **əvvəl** tətbiq olunur.

**Rədd edilən alternativ.** Faktı əvvəl yükləmək, sonra `changes`-i tətbiq etmək (dərslik sırası).

**Səbəb.** İki variant: (a) FK-ı müvəqqəti söndürmək — bütövlük yoxlamasını itiririk;
(b) sıranı dəyişmək. Sıra dəyişikliyi domen baxımından da düzgündür: fakt yüklənərkən
`person_key` artıq tarixə görə seçilməlidir
(`event_date BETWEEN valid_from AND valid_to`). Yəni SCD 2 versiyaları faktın yüklənməsi üçün
**giriş şərtidir**, nəticəsi deyil.

**Nəticə.** Heç bir FK söndürülmür; bütün 25 000 fakt sətri düzgün versiyaya düşür
(kənar tarix yoxlaması: 0).

---

## 6. Qiymət: faktda snapshot (`unit_price`)

**Kontekst.** Generator yalnız cari `price` verir (`items` faylı), qiymət tarixçəsi yoxdur.
Ziyarət zamanı qiymət dəyişibsə, faktı sonradan `dim_item.list_price` ilə hesablamaq səhv olar.

**Qərar.** `unit_price` və `amount = quantity × unit_price` fakt cədvəlində saxlanılır;
`CHECK (amount = quantity * unit_price)` məhdudiyyəti ilə qorunur.

**Rədd edilən alternativ.** `amount`-u hesablanmış sütun kimi `dim_item.list_price`-dan götürmək
(`GENERATED ALWAYS AS (quantity * list_price)`).

**Səbəb.** Dəyişən ölçü (semi-additive) faktın özündə saxlanmalıdır; ölçü cədvəlinə istinad
edən hesablanmış sütun tarixi qiyməti itirir və ölçü cədvəli yenilənəndə keçmiş gəliri
dəyişdirir.

**Nəticə.** Gəlir 1 363 266.40 AZN; `dim_item.list_price` ilə müqayisə yalnız kataloq
qiymətidir, gəlir üçün istifadə olunmur.

---

## 7. İndekslər: hər xarici açara indeks qoymamaq

**Kontekst.** Klassik tövsiyə: bütün FK-lara indeks. DuckDB sütun əsaslı bazadır.

**Qərar.** DDL-də yalnız `fact_events(date_key)`, `(item_key)`, `(branch_key)` və
`dim_person(person_id)` indeksləri var. `idx_fact_person` **qəsdən yoxdur**; 5(f)-də yaradılıb
ölçülür və sonra silinir.

**Rədd edilən alternativ.** Bütün 4 FK + bütün ölçü sütunlarına indeks (10+ indeks).

**Səbəb.** Ölçmə (`reports/explain.md`): 10 mln sətirdə `person_key = 442` filtri indekslə
**4.1 dəfə yavaşdır** (6.6 → 27.2 ms) — filtr 8 800 sətri seçir, seçicilik aşağıdır, ART
sətir-sətir müraciəti vektorlaşdırılmış skandan uduzur. 25 000 sətirdə isə fərq ölçmə
küyü səviyyəsindədir (0.9 → 0.5 ms). Yazma tərəfi də var: hər `INSERT` indeksi yeniləyir.

**Nəticə.** Yükləmə sürətlidir; indeks qərarı ölçmə ilə verilir, inamla deyil.

---

## 8. `dim_date`: bütün 2026 ili, yalnız data aralığı deyil

**Kontekst.** Data 2026-01-01 — 2026-11-28 aralığını əhatə edir (11 ay).

**Qərar.** `dim_date` 2026-01-01 — 2026-12-31 (365 sətir), bir `INSERT … SELECT` ilə
`range()`-dən.

**Rədd edilən alternativ.** Yalnız faktda rast gəlinən tarixlər (332 sətir) və ya yalnız
ay-əvvəli tarixlər.

**Səbəb.** Təqvim ölçüsü tam olmalıdır: (a) SCD 2 `valid_to = '9999-12-31'` kimi sərhəd
tarixləri təqvimdə olmalıdır; (b) gələn ay üçün hesabat boş qalmasın — "dekabrda gəlir 0"
sətri qrafikdə boşluq yox, sıfır kimi görünməlidir; (c) ilin sonuna qədər tam təqvim
hesabatda `WHERE year = 2026` filtrini sadələşdirir. Data aralığı tam əhatə olunur —
tələb yerinə yetirilir, üstəgəl gələcək aylar üçün sıfır sətirləri verilir.

**Nəticə.** 365 sətir; 5(a) sorğusu 33 sətir (11 ay × 3 filial) qaytarır, çünki fakt yoxdur.
