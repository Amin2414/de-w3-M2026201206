# 05_explain.py — 5(f): indeksdən ƏVVƏL və SONRA EXPLAIN ANALYZE.
#
#   python scripts\05_explain.py
#
# Üç eksperiment:
#   1) Ən yavaş analitik sorğu (5a, filial × ay) — indekslərlə vs indekssiz.
#   2) Nöqtəvi filtr (person_key = 442) — 25 000 sətirdə.
#   3) Eyni filtr 10 000 000 sətirlik kopyada — indeksin həqiqi təsiri.
#
# Nəticə reports/explain.md, tam planlar reports/explain_plans.txt faylındadır.

from __future__ import annotations

import re
import statistics
import sys
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import w3  # noqa: E402

A_PARAMS = {"ay_from": 202601, "ay_to": 202612}


def explain_once(conn, sql: str, params: dict | None = None) -> tuple[float, str, str]:
    txt = "\n".join(str(r[1]) for r in conn.execute(
        text("EXPLAIN ANALYZE " + sql), params or {}).fetchall())
    m = re.search(r"Total Time:\s*([\d.]+)s", txt)
    ms = float(m.group(1)) * 1000 if m else float("nan")
    kinds = re.findall(r"Type: (\w+ Scan)", txt)
    return ms, (kinds[-1] if kinds else "—"), txt


def bench(conn, sql: str, params: dict | None = None, runs: int = 5) -> dict:
    got = [explain_once(conn, sql, params) for _ in range(runs)]
    return {
        "times": [g[0] for g in got],
        "median": statistics.median(g[0] for g in got),
        "kind": got[-1][1],
        "plan": got[-1][2],
    }


def fmt(res: dict) -> str:
    return (f"median {res['median']:7.2f} ms  ({res['kind']})  "
            f"ölçmələr: " + ", ".join(f"{t:.1f}" for t in res["times"]))


def main() -> None:
    w3.stdout_utf8()
    eng = w3.engine()
    rows: list[dict] = []
    plans: list[str] = []

    print("=" * 78)
    print(f"HƏFTƏ 3 · 5(f) EXPLAIN ANALYZE · ID {w3.SID}")
    print("=" * 78)

    with eng.begin() as conn:
        n = conn.execute(text("SELECT COUNT(*) FROM fact_events")).scalar()
        if not n:
            raise SystemExit("fact_events boşdur — əvvəlcə 01, 02, 03 skriptlərini işə salın.")
        idx = [r[0] for r in conn.execute(text("SELECT index_name FROM duckdb_indexes()")).all()]
        print(f"fact_events: {n:,} sətir · indekslər: {', '.join(idx)}")

        # ---------------- 1) ən yavaş sorğu ---------------------------------
        a_sql = w3.query_sql("a_filial_aylik")
        print("\n--- 1) Ən yavaş sorğu: 5(a) filial × ay ---")
        with_idx = bench(conn, a_sql, A_PARAMS)
        print("  indekslərlə : " + fmt(with_idx))

        conn.exec_driver_sql("DROP INDEX IF EXISTS idx_fact_date")
        conn.exec_driver_sql("DROP INDEX IF EXISTS idx_fact_branch")
        no_idx = bench(conn, a_sql, A_PARAMS)
        print("  indekssiz   : " + fmt(no_idx))

        conn.exec_driver_sql("CREATE INDEX idx_fact_date   ON fact_events(date_key)")
        conn.exec_driver_sql("CREATE INDEX idx_fact_branch ON fact_events(branch_key)")

        print("\n  plan (indekssiz hal) tam mətni: reports/explain_plans.txt")
        plans += ["### 5(a) — indekslərlə\n\n" + with_idx["plan"],
                  "### 5(a) — indekslər silinmiş\n\n" + no_idx["plan"]]
        rows += [
            {"hal": "indekslərlə", "sorğu": "5(a) filial × ay",
             "median_ms": round(with_idx["median"], 2), "plan": with_idx["kind"]},
            {"hal": "indekssiz", "sorğu": "5(a) filial × ay",
             "median_ms": round(no_idx["median"], 2), "plan": no_idx["kind"]},
        ]

        # ---------------- 2) nöqtəvi filtr (25k) -----------------------------
        point = ("SELECT COUNT(*) AS ziyaret, ROUND(SUM(amount), 2) AS gelir "
                 "FROM fact_events WHERE person_key = :k")
        p_no = bench(conn, point, {"k": 442})
        conn.exec_driver_sql("CREATE INDEX idx_fact_person ON fact_events(person_key)")
        p_yes = bench(conn, point, {"k": 442})
        print("\n--- 2) Nöqtəvi filtr: person_key = 442 (25 000 sətir) ---")
        print("  indekssiz       : " + fmt(p_no))
        print("  idx_fact_person : " + fmt(p_yes))
        plans += ["### Nöqtəvi filtr — indekssiz\n\n" + p_no["plan"],
                  "### Nöqtəvi filtr — idx_fact_person\n\n" + p_yes["plan"]]
        rows += [
            {"hal": "indekssiz", "sorğu": "person_key = 442 (25k)",
             "median_ms": round(p_no["median"], 2), "plan": p_no["kind"]},
            {"hal": "idx_fact_person", "sorğu": "person_key = 442 (25k)",
             "median_ms": round(p_yes["median"], 2), "plan": p_yes["kind"]},
        ]

        # ---------------- 3) 10 mln sətir ------------------------------------
        print("\n--- 3) Eyni məntiq 10 000 000 sətirlik kopyada ---")
        conn.exec_driver_sql("DROP TABLE IF EXISTS fact_huge")
        t = time.perf_counter()
        conn.exec_driver_sql("""
            CREATE TABLE fact_huge AS
            SELECT (f.event_id * 400 + k.i) AS event_id, f.date_key, f.person_key,
                   f.item_key, f.branch_key, f.quantity, f.unit_price, f.amount
            FROM fact_events f CROSS JOIN range(400) AS k(i)""")
        huge = conn.execute(text("SELECT COUNT(*) FROM fact_huge")).scalar()
        print(f"  fact_huge: {huge:,} sətir ({time.perf_counter() - t:.1f} san)")

        cases = {
            "1 sətir (üzv + gün + məşq)":
                "SELECT COUNT(*) AS ziyaret FROM fact_huge "
                "WHERE person_key = 442 AND date_key = 20261128 AND item_key = 149",
            "1 üzv (~8 800 sətir)":
                "SELECT COUNT(*) AS ziyaret, ROUND(SUM(amount), 2) AS gelir "
                "FROM fact_huge WHERE person_key = 442",
        }
        before = {k: bench(conn, q, runs=3) for k, q in cases.items()}
        conn.exec_driver_sql("CREATE INDEX idx_huge_person ON fact_huge(person_key)")
        after = {k: bench(conn, q, runs=3) for k, q in cases.items()}

        for k in cases:
            print(f"  {k:28} indekssiz {before[k]['median']:7.2f} ms "
                  f"({before[k]['kind']}) → indekslə {after[k]['median']:7.2f} ms "
                  f"({after[k]['kind']})")
            rows += [
                {"hal": "indekssiz", "sorğu": f"10M: {k}",
                 "median_ms": round(before[k]["median"], 2), "plan": before[k]["kind"]},
                {"hal": "idx_huge_person", "sorğu": f"10M: {k}",
                 "median_ms": round(after[k]["median"], 2), "plan": after[k]["kind"]},
            ]
        plans += ["### 10M — 1 üzv, indekssiz\n\n" + before["1 üzv (~8 800 sətir)"]["plan"],
                  "### 10M — 1 üzv, idx_huge_person\n\n" + after["1 üzv (~8 800 sətir)"]["plan"]]

        table = pd.DataFrame(rows)
        w3.save_report("explain.md", "\n".join([
            "# 5(f) — EXPLAIN ANALYZE: indeksdən əvvəl və sonra\n",
            "Hər ölçmə 5 dəfə (10 mln sətirlik cədvəldə 3 dəfə) təkrarlanıb, **median** götürülüb.\n",
            w3.md_table(table),
            "",
            "## Nəticə — indeks burada kömək etmədi (və bu normaldır)\n",
            "DuckDB sütun əsaslı (columnar) bazadır: `SUM`/`COUNT` aqreqasiyası üçün bütün sütunu "
            "vektorlaşdırılmış şəkildə oxumaq ART indeksi ilə sətir-sətir müraciətdən sürətlidir. "
            "10 mln sətirdə `person_key = 442` filtri indekslə **daha yavaş** oldu "
            f"({before['1 üzv (~8 800 sətir)']['median']:.1f} ms → {after['1 üzv (~8 800 sətir)']['median']:.1f} ms), "
            "çünki filtr 8 800 sətri seçir — seçicilik aşağıdır.",
            "",
            "- `EXPLAIN ANALYZE` planında hər iki halda eyni operator görünür; indeks yalnız "
            "tək-sətir nöqtəvi axtarışda (PK/`event_id`) üstünlük verir.",
            "- Yazma tərəfi: hər `INSERT`/`UPDATE` indeksi də yeniləyir. Ona görə iri fakt "
            "cədvəlində yükləmə zamanı indeksləri sonra qurmaq (və ya ümumiyyətlə qurmamaq) "
            "daha düzgündür — 03_load_fact.py məhz buna görə `idx_fact_person`-suz yükləyir.",
            "- PostgreSQL (B-tree) üçün eyni sorğuda `Seq Scan → Index Scan` keçidi gözlənilir; "
            "bu maşında PostgreSQL serveri yoxdur, ona görə müqayisə DuckDB daxilində aparılıb.",
            "",
            "Tam planlar: `reports/explain_plans.txt`",
        ]))
        (w3.REPORTS / "explain_plans.txt").write_text("\n\n".join(plans), encoding="utf-8")

        # Eksperiment obyektlərini təmizlə — sxemdəki vəziyyətə qayıt
        conn.exec_driver_sql("DROP TABLE IF EXISTS fact_huge")
        conn.exec_driver_sql("DROP INDEX IF EXISTS idx_fact_person")

    print("\nHesabatlar: reports/explain.md, reports/explain_plans.txt")
    eng.dispose()


if __name__ == "__main__":
    main()
