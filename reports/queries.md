# Analitik sorğuların nəticələri

Data aralığı: 2026-01-01 — 2026-11-28, 25,000 ziyarət, 1,363,266.40 AZN

## 5(a) Filial üzrə aylıq hadisə və gəlir (CTE)

`queries/a_filial_aylik.sql` · parametrlər: `{'ay_from': 202601, 'ay_to': 202612}` · 33 sətir · 12 ms

| il | ay | filial | hadise_sayi | giris_sayi | gelir_azn | ay_payi_pct |
|---|---|---|---|---|---|---|
| 2026 | 1 | Səbail | 767 | 1907 | 41,261.35 | 33.50 |
| 2026 | 1 | Binəqədi | 777 | 1940 | 41,219.93 | 33.50 |
| 2026 | 1 | Xətai | 723 | 1821 | 40,692.93 | 33.00 |
| 2026 | 2 | Səbail | 706 | 1828 | 40,697.28 | 34.00 |
| 2026 | 2 | Xətai | 725 | 1794 | 39,990.52 | 33.40 |
| 2026 | 2 | Binəqədi | 737 | 1838 | 39,156.01 | 32.70 |
| 2026 | 3 | Səbail | 786 | 1988 | 42,929.11 | 34.60 |
| 2026 | 3 | Xətai | 750 | 1907 | 42,235.26 | 34.10 |
| 2026 | 3 | Binəqədi | 740 | 1848 | 38,859.06 | 31.30 |
| 2026 | 4 | Səbail | 799 | 2021 | 43,879.14 | 35.20 |
| 2026 | 4 | Xətai | 746 | 1916 | 42,328.85 | 33.90 |
| 2026 | 4 | Binəqədi | 729 | 1799 | 38,509.66 | 30.90 |
| 2026 | 5 | Səbail | 794 | 2024 | 43,262.38 | 35.30 |
| 2026 | 5 | Xətai | 758 | 1909 | 41,141.87 | 33.60 |
| 2026 | 5 | Binəqədi | 712 | 1755 | 38,007.44 | 31.00 |

## 5(b) Hər ayın top-3 məşqi (DENSE_RANK)

`queries/b_top3_aylik.sql` · parametrlər: `{'top_n': 3}` · 33 sətir · 13 ms

| il | ay | yer | item_id | mesq | kateqoriya | giris | gelir_azn |
|---|---|---|---|---|---|---|---|
| 2026 | 1 | 1 | 179 | məşq_179 | A | 41 | 1,480.10 |
| 2026 | 1 | 2 | 221 | məşq_221 | D | 29 | 1,151.30 |
| 2026 | 1 | 3 | 199 | məşq_199 | B | 32 | 1,141.44 |
| 2026 | 2 | 1 | 35 | məşq_35 | C | 42 | 1,489.74 |
| 2026 | 2 | 2 | 2 | məşq_2 | C | 38 | 1,474.02 |
| 2026 | 2 | 3 | 77 | məşq_77 | B | 34 | 1,330.76 |
| 2026 | 3 | 1 | 173 | məşq_173 | D | 31 | 1,173.66 |
| 2026 | 3 | 2 | 235 | məşq_235 | A | 33 | 1,167.21 |
| 2026 | 3 | 3 | 2 | məşq_2 | C | 30 | 1,163.70 |
| 2026 | 4 | 1 | 263 | məşq_263 | B | 40 | 1,408.00 |
| 2026 | 4 | 2 | 180 | məşq_180 | D | 35 | 1,226.40 |
| 2026 | 4 | 3 | 231 | məşq_231 | C | 39 | 1,224.21 |
| 2026 | 5 | 1 | 45 | məşq_45 | D | 35 | 1,350.30 |
| 2026 | 5 | 2 | 74 | məşq_74 | A | 29 | 1,112.44 |
| 2026 | 5 | 3 | 231 | məşq_231 | C | 35 | 1,098.65 |

## 5(c) Filial üzrə aylıq artım faizi (LAG)

`queries/c_ayliq_artim.sql` · parametrlər: `{'filial': ''}` · 33 sətir · 10 ms

| il | ay | filial | artim_pct | gelir_azn | evvelki_ay_azn |
|---|---|---|---|---|---|
| 2026 | 1 | Binəqədi | — | 41,219.93 | — |
| 2026 | 2 | Binəqədi | -5.00 | 39,156.01 | 41,219.93 |
| 2026 | 3 | Binəqədi | -0.80 | 38,859.06 | 39,156.01 |
| 2026 | 4 | Binəqədi | -0.90 | 38,509.66 | 38,859.06 |
| 2026 | 5 | Binəqədi | -1.30 | 38,007.44 | 38,509.66 |
| 2026 | 6 | Binəqədi | 2.40 | 38,911.15 | 38,007.44 |
| 2026 | 7 | Binəqədi | 2.20 | 39,769.93 | 38,911.15 |
| 2026 | 8 | Binəqədi | 5.90 | 42,100.66 | 39,769.93 |
| 2026 | 9 | Binəqədi | -2.10 | 41,212.75 | 42,100.66 |
| 2026 | 10 | Binəqədi | 1.90 | 41,984.42 | 41,212.75 |
| 2026 | 11 | Binəqədi | 4.50 | 43,872.47 | 41,984.42 |
| 2026 | 1 | Səbail | — | 41,261.35 | — |
| 2026 | 2 | Səbail | -1.40 | 40,697.28 | 41,261.35 |
| 2026 | 3 | Səbail | 5.50 | 42,929.11 | 40,697.28 |
| 2026 | 4 | Səbail | 2.20 | 43,879.14 | 42,929.11 |

## 5(d) Heç vaxt istifadə olunmamış məşqlər (anti-join)

`queries/d_istifade_olunmayan.sql` · parametrlər: `{'kateqoriya': ''}` · 0 sətir · 5 ms

_0 sətir_

## 5(d) Son 10 gündə istifadə olunmayan məşqlər (NOT EXISTS)

`queries/d2_son_gunler_istifadesiz.sql` · parametrlər: `{'tarixden': '2026-11-19'}` · 18 sətir · 4 ms

| item_id | mesq | kateqoriya | qiymet |
|---|---|---|---|
| 39 | məşq_39 | D | 7.78 |
| 46 | məşq_46 | D | 7.48 |
| 63 | məşq_63 | C | 27.05 |
| 104 | məşq_104 | D | 25.32 |
| 126 | məşq_126 | B | 38.18 |
| 145 | məşq_145 | A | 39.17 |
| 153 | məşq_153 | D | 14.30 |
| 164 | məşq_164 | D | 4.70 |
| 166 | məşq_166 | A | 13.64 |
| 167 | məşq_167 | B | 32.34 |
| 181 | məşq_181 | C | 16.61 |
| 196 | məşq_196 | A | 3.44 |
| 200 | məşq_200 | A | 30.58 |
| 212 | məşq_212 | A | 17.72 |
| 227 | məşq_227 | A | 33.44 |

## 5(e) Filial gəliri: SCD 2 vs SCD 1

`queries/e_scd1_vs_scd2.sql` · parametrlər: `{'plan': ''}` · 4 sətir · 14 ms

| filial | scd2_ziyaret | scd1_ziyaret | scd2_gelir | scd1_gelir | ferq_azn | ferq_pct |
|---|---|---|---|---|---|---|
| Binəqədi | 8277 | 8242 | 457,553.84 | 457,096.77 | 457.07 | 0.10 |
| Səbail | 8171 | 8264 | 444,425.68 | 448,129.46 | -3,703.78 | -0.83 |
| Xətai | 8552 | 8494 | 461,286.88 | 458,040.17 | 3,246.71 | 0.71 |
| CƏMİ | 25000 | 25000 | 1,363,266.40 | 1,363,266.40 | 0.00 | 0.00 |

## 4. SCD 2 — ən çox dəyişən üzvün bütün versiyaları

`queries/scd2_versiyalar.sql` · parametrlər: `{'person_id': 442}` · 3 sətir · 7 ms

| person_id | person_key | ad | filial | plan | valid_from | valid_to | is_current | versiya | cem_versiya |
|---|---|---|---|---|---|---|---|---|---|
| 442 | 442 | üzv_442 | Binəqədi | standart | 2026-01-01 | 2026-07-31 | False | 1 | 3 |
| 442 | 813 | üzv_442 | Xətai | standart | 2026-08-01 | 2026-08-31 | False | 2 | 3 |
| 442 | 814 | üzv_442 | Səbail | standart | 2026-09-01 | 9999-12-31 | True | 3 | 3 |

## Sorğuların vaxtı

| sorğu | sətir | ms |
|---|---|---|
| e_scd1_vs_scd2 | 4 | 13.60 |
| b_top3_aylik | 33 | 13.30 |
| a_filial_aylik | 33 | 11.80 |
| c_ayliq_artim | 33 | 9.90 |
| scd2_versiyalar | 3 | 7.10 |
| d_istifade_olunmayan | 0 | 5.00 |
| d2_son_gunler_istifadesiz | 18 | 4.20 |
