# 04_queries.py — 5-ci tapşırığın analitik sorğularını işə salır.
#
#   python scripts\04_queries.py
#
# Hər sorğu ayrıca .sql faylındadır (queries/), burada yalnız parametrlər verilir
# və nəticə çap olunur + reports/ qovluğuna yazılır.

from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import w3  # noqa: E402

RUNS = [
    ("5(a) Filial üzrə aylıq hadisə və gəlir (CTE)",
     "a_filial_aylik", {"ay_from": 202601, "ay_to": 202612}, 9),
    ("5(b) Hər ayın top-3 məşqi (DENSE_RANK)",
     "b_top3_aylik", {"top_n": 3}, 9),
    ("5(c) Filial üzrə aylıq artım faizi (LAG)",
     "c_ayliq_artim", {"filial": ""}, 9),
    ("5(d) Heç vaxt istifadə olunmamış məşqlər (anti-join)",
     "d_istifade_olunmayan", {"kateqoriya": ""}, 9),
    ("5(d) Son 10 gündə istifadə olunmayan məşqlər (NOT EXISTS)",
     "d2_son_gunler_istifadesiz", {"tarixden": "2026-11-19"}, 9),
    ("5(e) Filial gəliri: SCD 2 vs SCD 1",
     "e_scd1_vs_scd2", {"plan": ""}, 9),
    ("4. SCD 2 — ən çox dəyişən üzvün bütün versiyaları",
     "scd2_versiyalar", {"person_id": 442}, 9),
]


def main() -> None:
    w3.stdout_utf8()
    eng = w3.engine()
    timings = []
    sections = []

    print("=" * 78)
    print(f"HƏFTƏ 3 · ANALİTİK SORĞULAR · ID {w3.SID}")
    print("=" * 78)

    with eng.connect() as conn:
        span = pd.read_sql_query(text("""
            SELECT MIN(d.full_date) AS ilk, MAX(d.full_date) AS son,
                   COUNT(DISTINCT d.date_key // 100) AS ay_sayi,
                   COUNT(*) AS ziyaret, ROUND(SUM(f.amount), 2) AS gelir
            FROM fact_events f JOIN dim_date d ON d.date_key = f.date_key"""), conn)
        print("Data aralığı: {} — {} · {} ay · {:,} ziyarət · {:,.2f} AZN".format(
            span.iloc[0]["ilk"], span.iloc[0]["son"], span.iloc[0]["ay_sayi"],
            span.iloc[0]["ziyaret"], span.iloc[0]["gelir"]))

        for title, name, params, n in RUNS:
            t = time.perf_counter()
            df = pd.read_sql_query(text(w3.query_sql(name)), conn, params=params)
            ms = (time.perf_counter() - t) * 1000
            timings.append({"sorğu": name, "sətir": len(df), "ms": round(ms, 1)})
            print(f"\n{title}")
            print(f"  queries/{name}.sql · parametrlər {params or '—'} · "
                  f"{len(df):,} sətir · {ms:.0f} ms")
            print("-" * 78)
            if df.empty:
                print("  (0 sətir — bax: REPORT.md izahı)")
            else:
                print(df.head(n).to_string(index=False, max_colwidth=30))
                if len(df) > n:
                    print(f"  ... cəmi {len(df):,} sətir")
            sections.append(f"## {title}\n\n`queries/{name}.sql` · parametrlər: "
                            f"`{params or '—'}` · {len(df):,} sətir · {ms:.0f} ms\n\n"
                            + (w3.md_table(df.head(15)) if not df.empty else "_0 sətir_") + "\n")

        # bərabərlik yoxlaması: DENSE_RANK ilə RANK nəticəsi bu datada fərqlənirmi?
        ties = pd.read_sql_query(text("""
            WITH item_month AS (
                SELECT d.year AS il, d.month AS ay, f.item_key, SUM(f.amount) AS gelir
                FROM fact_events f JOIN dim_date d ON d.date_key = f.date_key
                GROUP BY 1, 2, 3
            ),
            iki AS (
                SELECT il, ay, gelir,
                       RANK()       OVER (PARTITION BY il, ay ORDER BY gelir DESC) AS rnk,
                       DENSE_RANK() OVER (PARTITION BY il, ay ORDER BY gelir DESC) AS dense
                FROM item_month
            )
            SELECT COUNT(*) FILTER (WHERE rnk <> dense) AS ferqli_sətir,
                   COUNT(*) FILTER (WHERE rnk <= 3)    AS rank_top3,
                   COUNT(*) FILTER (WHERE dense <= 3)  AS dense_top3
            FROM iki"""), conn)
        print("\n--- 5(b) RANK vs DENSE_RANK (bu datada) ---")
        print("  " + " · ".join(f"{c} = {v}" for c, v in ties.iloc[0].items()))

        # anti-join iki variantın eyni olması
        left = pd.read_sql_query(text(w3.query_sql("d_istifade_olunmayan")),
                                 conn, params={"kateqoriya": ""})
        ne = pd.read_sql_query(text(w3.query_sql("d2_son_gunler_istifadesiz")),
                               conn, params={"tarixden": "2026-01-01"})
        print(f"\n--- anti-join yoxlaması ---")
        print(f"  LEFT JOIN variantı (bütün dövr): {len(left)} sətir")
        print(f"  NOT EXISTS variantı (2026-01-01-dən): {len(ne)} sətir "
              f"-> eyni məntiq, eyni nəticə: {len(left) == len(ne)}")

        tq = pd.DataFrame(timings).sort_values("ms", ascending=False)
        print("\n--- sorğuların vaxtı (ən yavaş əvvəldə) ---")
        print(tq.to_string(index=False))

    w3.save_report("queries.md", "# Analitik sorğuların nəticələri\n\n" +
                   f"Data aralığı: {span.iloc[0]['ilk']} — {span.iloc[0]['son']}, "
                   f"{span.iloc[0]['ziyaret']:,} ziyarət, "
                   f"{span.iloc[0]['gelir']:,.2f} AZN\n\n" +
                   "\n".join(sections) +
                   "\n## Sorğuların vaxtı\n\n" + w3.md_table(tq) + "\n")
    print("\nHesabat: reports/queries.md")
    eng.dispose()


if __name__ == "__main__":
    main()
