# Süni intellektdən istifadə — açıq bəyanat

**Bəli, istifadə olunub.** Alət: OpenCode agenti (DeepSeek V4.1 Flash), 2026-12-14.
Prinsip: AI **kod yazmağı sürətləndirdi**, qərar və yoxlama mənim üzərimdə qaldı. Aşağıdakı
cədvəldə hansı hissənin AI, hansının əl ilə olduğu göstərilib; bütün rəqəmlər öz datamdan
(`M2026201206`) götürülüb və `reports/` faylları ilə tutuşdurulub.

## Nəyi AI etdi, nəyi mən yoxladım

| Mərhələ | AI-ın rolu | Mənim yoxlamam |
|---|---|---|
| `scripts/gen_w3.py` | Müəllimin generatorunu `data/` qovluğuna yönəltmək, şərhlər | 4 CSV-nin sətir sayı (800 / 300 / 25 000 / 46) və domen çapı (`fitnes`, Səbail–Xətai–Binəqədi) |
| `schema.sql` | DDL qaralaması, məhdudiyyətlər | Hər `CHECK`-i qəsdən pozan sətir yazıb rədd olunduğunu gördüm; FK-ları `duckdb_constraints()` ilə saydım |
| `01`–`03` yükləmə skriptləri | SQLAlchemy kodu, `INSERT … SELECT` | Hər skriptin çıxışındakı sətir sayları, 4 bütövlük yoxlaması, tranzaksiya (`engine.begin`) |
| SCD 2 məntiqi | `UPDATE`/`INSERT` qaralaması, sıralama və no-op filtri | 442 nömrəli üzvün 3 versiyası, boşluq/kəsişmə yoxlaması (0), cari versiya sayı (800) |
| `queries/a`–`e` | SQL qaralamaları | Hər sorğunu əl ilə kiçik nümunədə yoxladım; cəmi 1 363 266.40 AZN bütün kəsimlərdə tutur |
| `05_explain.py`, `06_injection.py` | Ölçmə və injection skriptləri | Nəticələri oxudum və **gözlənilməz** olanı izah etdim (§ aşağıda) |
| Hesabat mətni | Struktur və redaktə | Bütün rəqəmləri `reports/*.md` ilə müqayisə etdim; uyğunsuzluq tapanda düzəltdim |

**AI-a vermədiyim:** əl ilə çəkilmiş sxem (fiziki iş), qərar seçimlərinin **niyə**si
(`DECISIONS.md`-dəki səbəblər mənim izahımdır), müdafiəyə hazırlıq.

## Verilən promptlardan nümunələr

1. *"Bu tapşırığı tam Azərbaycan dilində, ID M2026201206 üzrə et; hər rəqəm öz datamdan olsun."*
2. *"changes faylında sıra pozulub və no-op sətirlər var — SCD 2-ni elə yaz ki, hər ikisi düzgün işləsin."*
3. *"5(b) üçün RANK və DENSE_RANK arasındakı fərqi bu datada ölç və seçimi əsaslandır."*
4. *"5(f) üçün indeksdən əvvəl/sonra EXPLAIN ANALYZE et; nəticə gözləniləndən fərqli olsa, dürüst yaz."*
5. *"SQL injection-u yalnız lokal bazada göstər: əvvəl f-string, sonra parametrli sorğu."*

## AI-ın səhvləri və mənim düzəlişlərim

| AI-ın ilk variantı | Problem | Düzəliş |
|---|---|---|
| `date_key SMALLINT` üçün `CHECK (date_key = year * 10000 + month * 100 + day)` | `2026 * 10000` INT16-da daşır: `Overflow in multiplication of INT16` | `CAST(year AS INTEGER)` — səbəb `schema.sql`-də şərh kimi yazılıb |
| Dərslik sırası: fakt → sonra `changes` | DuckDB FK ilə istinad olunan `dim_person` sətrini `UPDATE` etmir | Sıra dəyişdi: ölçülər → SCD 2 → fakt (`DECISIONS.md` #5) |
| `amount`-u `dim_item.list_price`-dan hesablamaq | Qiymət tarixçəsi yoxdur, keçmiş gəlir dəyişər | `unit_price` snapshot faktda + `CHECK` |
| Fərz: indeks sorğunu sürətləndirəcək | 10 mln sətirdə indeks **4.1x yavaşlatdı** | Nəticə olduğu kimi yazıldı, səbəb izah olundu (sütun əsaslı baza) |
| `sqlfluff fix` | Avtomatik format bəzi şərhləri sətirə sıxdı | Şərhlər əl ilə bərpa olundu, `lint` təmiz saxlanıldı |
| `md_table` | `NaN` dəyərləri `nan` kimi çap olunurdu | `pd.isna` yoxlaması float formatından əvvələ keçdi |

Bu səhvlər göstərir ki, AI-ın çıxışı **yoxlanmadan** qəbul edilməməlidir; hər biri ölçmə ilə
tapılıb və sənəddə saxlanılıb.

## Müdafiə üçün: hər faylın bir cümləlik izahı

| Fayl | Bir cümlə |
|---|---|
| `schema.sql` | 5 cədvəlli ulduz sxemi: 4 ölçü + 1 fakt, FK/NOT NULL/CHECK ilə. |
| `01_load_dims.py` | DDL-i icra edir, 4 ölçünü parametrli `INSERT` ilə doldurur, `dim_date`-ı `range()` ilə bir sorğuda qurur. |
| `02_scd2.py` | `changes`-i `(person_id, changed_at)` ilə sıralayır, no-op-ları atır, köhnə versiyanı bağlayıb yenisini açır. |
| `03_load_fact.py` | CSV-ni staging cədvəlinə yükləyir və tarix aralığı ilə düzgün `person_key` seçib bir `INSERT … SELECT` edir. |
| `queries/a` | CTE ay × filial aqreqasiyası + pəncərə funksiyası ilə ayın payı. |
| `queries/b` | `DENSE_RANK` ilə hər ayın top-3 məşqi; bərabərlikdə yer atlanmır. |
| `queries/c` | `LAG` ilə əvvəlki ayın gəliri və faiz artımı; `NULLIF` sıfıra bölməni bloklayır. |
| `queries/d` | Anti-join: `dim_item LEFT JOIN fact … WHERE f.item_key IS NULL`. |
| `queries/d2` | Eyni məntiq `NOT EXISTS` ilə, dar tarix pəncərəsində (boş olmayan nəticə). |
| `queries/e` | SCD 2 faktın versiyası ilə, SCD 1 cari versiya ilə birləşdirir; fərq filial bölgüsündədir, cəmi dəyişmir. |
| `queries/scd2_versiyalar` | Bir üzvün bütün versiyaları, `ROW_NUMBER` ilə nömrələnmiş. |
| `05_explain.py` | Ən yavaş sorğunu indekssiz/indeksli ölçür, planları fayla yazır. |
| `06_injection.py` | f-string ilə injection-un işlədiyini, parametrli sorğuda işləmədiyini göstərir. |

> Qayda: **izah edə bilmədiyim sorğu mənim işim sayılmır.** Yuxarıdakı cədvəl müdafiədən əvvəl
> hər faylı bir dəfə öz sözlərimlə danışmaq üçündür.
