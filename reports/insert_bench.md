# Yükləmə üsullarının müqayisəsi

| Üsul | Ölçmə | 25 000 sətir üçün |
|---|---|---|
| `INSERT ... SELECT` (set-based) | 0.11 san | **0.11 san** |
| `executemany` (sətir-sətir) | 1.01 san / 2 000 sətir | ~13 san |

Nisbət: **~116x**. Dərslikdəki "böyük həcmdə `to_sql` yavaşdır, COPY/set-based sürətlidir" qeydi öz datamda təsdiqləndi.
