# Yükləmə üsullarının müqayisəsi

| Üsul | Ölçmə | 25 000 sətir üçün |
|---|---|---|
| `INSERT ... SELECT` (set-based) | 0.07 san | **0.07 san** |
| `executemany` (sətir-sətir) | 1.07 san / 2 000 sətir | ~13 san |

Nisbət: **~192x**. Dərslikdəki "böyük həcmdə `to_sql` yavaşdır, COPY/set-based sürətlidir" qeydi öz datamda təsdiqləndi.
