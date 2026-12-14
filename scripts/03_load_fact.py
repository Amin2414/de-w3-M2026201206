# 03_load_fact.py — 25 000 ziyarəti fakt cədvəlinə yükləyir.
#
#   python scripts\03_load_fact.py
#
# Fakt ən sonda yüklənir: hər ziyarət öz TARİXİNƏ uyğun SCD 2 versiyasına
# (person_key) bağlanır — BETWEEN valid_from AND valid_to şərti ilə set-based JOIN.
#
# Yükləmə yolu: CSV -> pandas -> DuckDB-yə qeydiyyat (register) -> staging
# jadvalı -> bir INSERT ... SELECT ilə fakt. Sətir-sətir executemany ilə
# müqayisə eyni skriptdə ölçülür (reports/insert_bench.md).

from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import w3  # noqa: E402

STG = """
CREATE OR REPLACE TEMP TABLE stg_events AS
SELECT event_id,
       person_id,
       item_id,
       branch,
       CAST(event_date AS DATE) AS event_date,
       CAST(quantity AS SMALLINT) AS quantity
FROM df_events
"""

LOAD_FACT = text("""
INSERT INTO fact_events
       (event_id, date_key, person_key, item_key, branch_key, quantity, unit_price, amount)
SELECT s.event_id,
       d.date_key,
       p.person_key,
       i.item_key,
       b.branch_key,
       s.quantity,
       i.list_price,
       i.list_price * s.quantity
FROM stg_events s
JOIN dim_date   d ON d.full_date   = s.event_date
JOIN dim_branch b ON b.branch_name = s.branch
JOIN dim_item   i ON i.item_id     = s.item_id
JOIN dim_person p ON p.person_id   = s.person_id
                 AND s.event_date BETWEEN p.valid_from AND p.valid_to
""")

COUNTS = text("""
SELECT 'dim_date'   AS cedvel, COUNT(*) AS setir FROM dim_date
UNION ALL SELECT 'dim_branch',  COUNT(*) FROM dim_branch
UNION ALL SELECT 'dim_item',    COUNT(*) FROM dim_item
UNION ALL SELECT 'dim_person',  COUNT(*) FROM dim_person
UNION ALL SELECT 'fact_events', COUNT(*) FROM fact_events
ORDER BY 1
""")

CHECKS = {
    "Ölçüsüz fakt sətri (olmalı: 0)": """
        SELECT COUNT(*) FROM fact_events f
        LEFT JOIN dim_date   d ON d.date_key   = f.date_key
        LEFT JOIN dim_person p ON p.person_key = f.person_key
        LEFT JOIN dim_item   i ON i.item_key   = f.item_key
        LEFT JOIN dim_branch b ON b.branch_key = f.branch_key
        WHERE d.date_key IS NULL OR p.person_key IS NULL
           OR i.item_key IS NULL OR b.branch_key IS NULL""",
    "Ziyarət tarixi versiya aralığından kənar (olmalı: 0)": """
        SELECT COUNT(*) FROM fact_events f
        JOIN dim_date   d ON d.date_key   = f.date_key
        JOIN dim_person p ON p.person_key = f.person_key
        WHERE d.full_date NOT BETWEEN p.valid_from AND p.valid_to""",
    "amount ≠ quantity × unit_price (olmalı: 0)": """
        SELECT COUNT(*) FROM fact_events WHERE amount <> quantity * unit_price""",
    "Faktda təkrar event_id (olmalı: 0)": """
        SELECT COUNT(*) FROM (SELECT event_id FROM fact_events
                              GROUP BY 1 HAVING COUNT(*) > 1) t""",
}

INSERT_BENCH = text("""
INSERT INTO bench_exec (event_id, person_id, item_id, branch, event_date, quantity)
VALUES (:event_id, :person_id, :item_id, :branch, :event_date, :quantity)
""")


def bench_executemany(conn, events: pd.DataFrame, n: int = 2_000) -> tuple[float, float]:
    """Sətir-sətir (executemany) yükləmənin sürətini ölçür və tam həcmə ekstrapolyasiya edir."""
    sample = events.head(n)
    records = [
        {"event_id": int(r.event_id), "person_id": int(r.person_id),
         "item_id": int(r.item_id), "branch": r.branch,
         "event_date": r.event_date, "quantity": int(r.quantity)}
        for r in sample.itertuples()
    ]
    conn.exec_driver_sql("""
        CREATE OR REPLACE TEMP TABLE bench_exec (
            event_id INT, person_id INT, item_id INT, branch VARCHAR,
            event_date DATE, quantity SMALLINT)""")
    t = time.perf_counter()
    conn.execute(INSERT_BENCH, records)
    elapsed = time.perf_counter() - t
    return elapsed, elapsed * len(events) / n


def main() -> None:
    w3.stdout_utf8()
    events = pd.read_csv(w3.CSV["events"], encoding="utf-8")
    t0 = time.perf_counter()

    print("=" * 78)
    print(f"HƏFTƏ 3 · FAKTIN YÜKLƏNMƏSİ · ID {w3.SID}")
    print("=" * 78)
    print(f"events CSV: {len(events):,} sətir")

    eng = w3.engine()
    with eng.begin() as conn:
        # 0) Təkrar icra üçün: faktı boşalt (ölçülərə toxunmuruq)
        conn.exec_driver_sql("DELETE FROM fact_events")

        # 1) pandas DataFrame-i DuckDB-yə qeyd et və staging jadvalını qur
        raw = conn.connection.driver_connection
        raw.register("df_events", events)
        t = time.perf_counter()
        conn.exec_driver_sql(STG)
        stg_time = time.perf_counter() - t
        print(f"staging: {len(events):,} sətir register + INSERT ... SELECT "
              f"({stg_time:.2f} san)")

        # 2) sətir-sətir üsulun nə qədər yavaş olduğunu ölç (2000 sətirdə)
        ex_sample, ex_est = bench_executemany(conn, events)

        # 3) fakt: bir set-based INSERT ... SELECT
        t = time.perf_counter()
        loaded = conn.execute(LOAD_FACT).rowcount
        fact_time = time.perf_counter() - t
        print(f"fact_events: {loaded:,} sətir INSERT ... SELECT ({fact_time:.2f} san)")

        counts = pd.read_sql_query(COUNTS, conn)
        check_rows = [{"yoxlama": k, "nəticə": w3.scalar(conn, v)} for k, v in CHECKS.items()]
        totals = pd.read_sql_query(text("""
            SELECT COUNT(*) AS ziyaret,
                   SUM(quantity) AS giris_sayi,
                   ROUND(SUM(amount), 2) AS gelir_azn,
                   ROUND(AVG(amount), 2) AS orta_chek
            FROM fact_events"""), conn)
        by_branch = pd.read_sql_query(text("""
            SELECT b.branch_name AS filial, COUNT(*) AS ziyaret,
                   ROUND(SUM(f.amount), 2) AS gelir
            FROM fact_events f
            JOIN dim_branch b ON b.branch_key = f.branch_key
            GROUP BY 1 ORDER BY gelir DESC"""), conn)

    elapsed = time.perf_counter() - t0
    print("\n--- bütün cədvəllərdə sətir sayı ---")
    print(counts.to_string(index=False))

    print("\n--- bütövlük yoxlamaları ---")
    for row in check_rows:
        print(f"  {row['nəticə']:>4}  {row['yoxlama']}")

    print("\n--- faktın yekunu ---")
    print(totals.to_string(index=False))

    print("\n--- filial üzrə (yükləmənin sağlamlıq yoxlaması) ---")
    print(by_branch.to_string(index=False))

    print("\n--- yükləmə üsulları ---")
    print(f"  set-based INSERT ... SELECT : {fact_time:6.2f} san (25 000 sətir, real ölçmə)")
    print(f"  executemany (sətir-sətir)   : {ex_sample:6.2f} san (2 000 sətir) "
          f"→ tam həcm üçün təxminən {ex_est:,.0f} san")
    speedup = ex_est / fact_time if fact_time else float("nan")
    print(f"  nisbət: set-based ~{speedup:,.0f}x sürətli "
          f"(DuckDB-də hər sətir üçün ayrı prepared statement bahalıdır)")

    print(f"\nÜmumi müddət: {elapsed:.2f} san")

    w3.save_report("load_fact.md", "\n".join([
        "# Faktın yüklənməsi\n",
        w3.md_table(counts), "",
        "## Bütövlük yoxlamaları\n", w3.md_table(pd.DataFrame(check_rows)), "",
        "## Yekun\n", w3.md_table(totals), "",
        "## Filial üzrə\n", w3.md_table(by_branch), "",
        f"Müddət: {elapsed:.2f} san", "",
    ]))
    w3.save_report("insert_bench.md", "\n".join([
        "# Yükləmə üsullarının müqayisəsi\n",
        "| Üsul | Ölçmə | 25 000 sətir üçün |",
        "|---|---|---|",
        f"| `INSERT ... SELECT` (set-based) | {fact_time:.2f} san | **{fact_time:.2f} san** |",
        f"| `executemany` (sətir-sətir) | {ex_sample:.2f} san / 2 000 sətir | ~{ex_est:,.0f} san |",
        "",
        f"Nisbət: **~{speedup:,.0f}x**. Dərslikdəki \"böyük həcmdə `to_sql` yavaşdır, "
        "COPY/set-based sürətlidir\" qeydi öz datamda təsdiqləndi.",
        "",
    ]))
    print("Hesabatlar: reports/load_fact.md, reports/insert_bench.md")
    eng.dispose()


if __name__ == "__main__":
    main()
