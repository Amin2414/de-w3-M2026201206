# Faktın yüklənməsi

| cedvel | setir |
|---|---|
| dim_branch | 3 |
| dim_date | 365 |
| dim_item | 300 |
| dim_person | 832 |
| fact_events | 25000 |

## Bütövlük yoxlamaları

| yoxlama | nəticə |
|---|---|
| Ölçüsüz fakt sətri (olmalı: 0) | 0 |
| Ziyarət tarixi versiya aralığından kənar (olmalı: 0) | 0 |
| amount ≠ quantity × unit_price (olmalı: 0) | 0 |
| Faktda təkrar event_id (olmalı: 0) | 0 |

## Yekun

| ziyaret | giris_sayi | gelir_azn | orta_chek |
|---|---|---|---|
| 25,000.00 | 62,542.00 | 1,363,266.40 | 54.53 |

## Filial üzrə

| filial | ziyaret | gelir |
|---|---|---|
| Səbail | 8464 | 461,365.87 |
| Xətai | 8263 | 458,297.05 |
| Binəqədi | 8273 | 443,603.48 |

Müddət: 1.45 san
