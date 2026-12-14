# SQL injection nəticəsi

| Variant | Giriş | Ziyarət | Gəlir |
|---|---|---|---|
| təhlükəli (f-string) | `Səbail` | 8464 | 461365.87 |
| təhlükəli (f-string) | `Səbail' OR '1'='1` | 25000 | 1363266.40 |
| təhlükəli (f-string) | `' OR 1=1 --` | 25000 | 1363266.40 |
| təhlükəli (f-string) | `X' UNION SELECT COUNT(*), 0 FROM dim_person --` | 832 | 0.00 |
| təhlükəsiz (parametr) | `Səbail` | 8464 | 461365.87 |
| təhlükəsiz (parametr) | `Səbail' OR '1'='1` | 0 | None |
| təhlükəsiz (parametr) | `' OR 1=1 --` | 0 | None |
| təhlükəsiz (parametr) | `X' UNION SELECT COUNT(*), 0 FROM dim_person --` | 0 | None |

`Səbail' OR '1'='1` təhlükəli variantda bütün 25 000 ziyarəti qaytarır
(filtr tamamilə ləğv olunur), parametrli variantda isə 0 sətir —
çünki belə adlı filial yoxdur. UNION payload-u başqa cədvəlin
(`dim_person`) sayını oxuyur — injection yalnız filtri deyil, datanı da sızdırır.
