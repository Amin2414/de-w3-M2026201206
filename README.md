# Həftə 3 — Ulduz sxemi və analitik SQL (fitnes klubu)

**Amin İsmayılov** · ID **M2026201206** · qrup **M656a2** · AzTU, Python ilə Data Mühəndisliyi

Repo: <https://github.com/Amin2414/de-w3-M2026201206>

Fərdi data: `2026201206 % 4 = 2` → domen **fitnes** (üzv / məşq / ziyarət),
filiallar **Səbail, Xətai, Binəqədi**.

## Nə var?

| Yol | Nədir |
|---|---|
| [`schema.sql`](schema.sql) | 5 cədvəlli ulduz sxemi: `dim_date`, `dim_branch`, `dim_item`, `dim_person` (SCD 2), `fact_events` |
| [`queries/`](queries) | 5(a)–5(e) analitik sorğular + SCD 2 versiya sorğusu — hər biri ayrı `.sql`, hamısı parametrli |
| [`scripts/`](scripts) | generator, yükləmə (`01`–`03`), sorğular (`04`), EXPLAIN (`05`), injection (`06`), sxem şəkli |
| [`reports/`](reports) | bütün ölçmələrin xam nəticələri (sətir sayları, EXPLAIN planları, injection cədvəli) |
| [`REPORT.md`](REPORT.md) | əsas hesabat: domen, sxem, yükləmə, SCD 2, sorğular, indeks, injection |
| [`DECISIONS.md`](DECISIONS.md) | 8 qərar: dənəvərlik, surroqat açar, SCD tipi, DuckDB, ETL sırası, qiymət, indeks, `dim_date` |
| [`AI_USAGE.md`](AI_USAGE.md) | AI-dan harada istifadə olundu, hansı səhvlər tapıldı |
| [`docs/schema.png`](docs/schema.png) | sxemin kodla çəkilmiş versiyası (`docs/schema.mmd` — Mermaid mənbəyi) |
| [`docs/mudafie.md`](docs/mudafie.md) | müdafiəyə hazırlıq: hər sorğuda hansı sətri dəyişmək lazımdır |
| [`screenshots/`](screenshots) | terminal sübutları: hər birində `whoami`, tarix, ID |

## Nəticələr bir baxışda

| Cədvəl | Sətir |
|---|---:|
| `dim_date` | 365 (2026-01-01 — 2026-12-31) |
| `dim_branch` | 3 |
| `dim_item` | 300 |
| `dim_person` | 832 (800 üzv, 32 SCD 2 dəyişikliyi) |
| `fact_events` | 25 000 |

Gəlir **1 363 266.40 AZN**, 62 542 giriş, orta çek **54.53 AZN**,
data aralığı **2026-01-01 — 2026-11-28**.

## Necə bərpa etmək olar (Windows, ~10 saniyə)

```powershell
python -m pip install -r requirements.txt

# 1) data yoxdursa — generator (deterministik, eyni ID → eyni data)
python scripts\gen_w3.py 2026201206

# 2) ölçülər → SCD 2 → fakt
python scripts\01_load_dims.py
python scripts\02_scd2.py
python scripts\03_load_fact.py

# 3) analitik sorğular + hesabat
python scripts\04_queries.py

# 4) EXPLAIN ANALYZE (indeksdən əvvəl/sonra)
python scripts\05_explain.py

# 5) SQL injection nümayişi (yalnız lokal bazada)
python scripts\06_injection.py
```

Baza `db/w3.duckdb` faylında saxlanılır və **repoya yüklənmir** — 6 saniyədə bərpa olunur.
`data/` da repoda deyil (xam data tələbəyə məxsusdur, generator eynisini yaradır).

## Bir sorğunu ayrıca işə salmaq

```powershell
python scripts\show_query.py a_filial_aylik ay_from=202601 ay_to=202612
python scripts\show_query.py b_top3_aylik top_n=3
python scripts\show_query.py c_ayliq_artim filial=Səbail
python scripts\show_query.py e_scd1_vs_scd2 plan=premium
python scripts\show_query.py scd2_versiyalar person_id=442
```

Skript SQL faylının mətnini və nəticəni çap edir — müdafiədə sorğunu yerində dəyişmək üçün
əlverişlidir.

## Ekran görüntüləri

`screenshots/` qovluğundakı bütün şəkillər `scripts/capture_shots.ps1` ilə real terminal
pəncərəsindən çəkilib; hər birinin başlığında `whoami`, tarix və **ID M2026201206** var.
Yenidən çəkmək üçün:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\capture_shots.ps1
```

## Əl ilə çəkilmiş sxem

Tapşırığın tələbi ilə ulduz sxemi kağızda əl ilə çəkilib: mərkəzdə `fact_events`, ətrafında
4 ölçü, PK/FK işarələri, qarğa ayağı ilə kardinallıq, dənəvərlik cümləsi və rəqəmlər.
Küncündə ad, ID və tarix **əl yazısı** ilə göstərilib.
Foto: [`screenshots/00_sxem_el_ile.jpg`](screenshots/00_sxem_el_ile.jpg).
Kod analoqu `docs/schema.png`-dir.
