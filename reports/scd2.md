# SCD tip 2 nəticəsi

- `changes`: 46 sətir, 44 üzv
- tətbiq olunan dəyişiklik: **32**
- atlanan no-op: **14**

## dim_person

| setir | cari_versiya | uzv_sayi |
|---|---|---|
| 832 | 800 | 800 |

## Bütövlük yoxlamaları

| yoxlama | nəticə |
|---|---|
| Bir üzvə iki cari versiya (olmalı: 0) | 0 |
| Versiya boşluğu / kəsişmə (olmalı: 0) | 0 |
| Bağlanmış versiyada is_current = TRUE (olmalı: 0) | 0 |
| Cari versiya sayı (olmalı: 800) | 800 |

## Ən çox dəyişiklik olan üzv: person_id 442

| person_id | person_key | name | branch_name | plan | valid_from | valid_to | is_current | versiya |
|---|---|---|---|---|---|---|---|---|
| 442 | 442 | üzv_442 | Binəqədi | standart | 2026-01-01 | 2026-07-31 | False | 1 |
| 442 | 813 | üzv_442 | Xətai | standart | 2026-08-01 | 2026-08-31 | False | 2 |
| 442 | 814 | üzv_442 | Səbail | standart | 2026-09-01 | 9999-12-31 | True | 3 |

## Dəyişiklik jurnalı

| üzv | tarix | nəticə |
|---|---|---|
| 37 | 2026-10-01 | atlandı (dəyər dəyişmir) |
| 39 | 2026-08-01 | atlandı (dəyər dəyişmir) |
| 44 | 2026-08-01 | Səbail/premium → Binəqədi/standart |
| 62 | 2026-11-01 | atlandı (dəyər dəyişmir) |
| 82 | 2026-06-01 | Xətai/premium → Binəqədi/standart |
| 89 | 2026-07-01 | Binəqədi/premium → Xətai/premium |
| 108 | 2026-06-01 | Xətai/premium → Binəqədi/standart |
| 152 | 2026-10-01 | Səbail/premium → Binəqədi/premium |
| 164 | 2026-11-01 | Xətai/premium → Səbail/premium |
| 187 | 2026-11-01 | Binəqədi/standart → Səbail/premium |
| 198 | 2026-08-01 | Binəqədi/premium → Xətai/standart |
| 235 | 2026-10-01 | Xətai/premium → Səbail/premium |
| 261 | 2026-09-01 | Xətai/standart → Xətai/premium |
| 271 | 2026-07-01 | Binəqədi/premium → Xətai/standart |
| 308 | 2026-11-01 | atlandı (dəyər dəyişmir) |
| 406 | 2026-10-01 | atlandı (dəyər dəyişmir) |
| 414 | 2026-10-01 | atlandı (dəyər dəyişmir) |
| 422 | 2026-07-01 | Səbail/standart → Xətai/premium |
| 442 | 2026-08-01 | Binəqədi/standart → Xətai/standart |
| 442 | 2026-09-01 | Xətai/standart → Səbail/standart |
| 455 | 2026-07-01 | Səbail/standart → Binəqədi/standart |
| 456 | 2026-07-01 | Binəqədi/premium → Səbail/standart |
| 474 | 2026-11-01 | atlandı (dəyər dəyişmir) |
| 497 | 2026-10-01 | Xətai/premium → Binəqədi/premium |
| 519 | 2026-08-01 | Səbail/standart → Binəqədi/standart |
| 554 | 2026-06-01 | Səbail/standart → Binəqədi/standart |
| 570 | 2026-06-01 | Binəqədi/premium → Səbail/standart |
| 598 | 2026-06-01 | atlandı (dəyər dəyişmir) |
| 627 | 2026-06-01 | Səbail/standart → Xətai/premium |
| 656 | 2026-08-01 | Səbail/premium → Binəqədi/premium |
| 669 | 2026-09-01 | Binəqədi/premium → Səbail/premium |
| 670 | 2026-07-01 | atlandı (dəyər dəyişmir) |
| 679 | 2026-07-01 | Xətai/standart → Binəqədi/premium |
| 695 | 2026-07-01 | Binəqədi/standart → Xətai/standart |
| 696 | 2026-07-01 | atlandı (dəyər dəyişmir) |
| 696 | 2026-08-01 | atlandı (dəyər dəyişmir) |
| 697 | 2026-10-01 | Binəqədi/standart → Səbail/standart |
| 702 | 2026-06-01 | Binəqədi/premium → Binəqədi/standart |
| 704 | 2026-08-01 | atlandı (dəyər dəyişmir) |
| 710 | 2026-07-01 | Xətai/premium → Səbail/standart |
| 719 | 2026-11-01 | atlandı (dəyər dəyişmir) |
| 731 | 2026-11-01 | Binəqədi/premium → Binəqədi/standart |
| 735 | 2026-07-01 | Binəqədi/standart → Xətai/standart |
| 753 | 2026-09-01 | atlandı (dəyər dəyişmir) |
| 765 | 2026-09-01 | Binəqədi/standart → Binəqədi/premium |
| 776 | 2026-10-01 | Binəqədi/standart → Səbail/premium |

Müddət: 0.42 san