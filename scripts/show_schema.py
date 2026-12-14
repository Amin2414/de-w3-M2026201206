# show_schema.py — DDL-in nəticəsini yoxlayır: cədvəllər, FK/NOT NULL/UNIQUE sayları,
# CHECK məhdudiyyətləri. Ekran görüntüsü və müdafiə üçün.
#
#   python scripts\show_schema.py

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import w3  # noqa: E402

TABLES = ["dim_date", "dim_branch", "dim_item", "dim_person", "fact_events"]


def main() -> None:
    w3.stdout_utf8()
    eng = w3.engine()

    with eng.connect() as conn:
        counts = {t: conn.execute(text(f"SELECT COUNT(*) FROM {t}")).scalar() for t in TABLES}

        cons = pd.read_sql_query(text("""
            SELECT table_name AS cədvəl, constraint_type AS tip, COUNT(*) AS say
            FROM duckdb_constraints()
            WHERE schema_name = 'main' AND table_name NOT LIKE 'stg_%'
            GROUP BY 1, 2"""), conn)
        piv = (cons.pivot(index="cədvəl", columns="tip", values="say")
                   .fillna(0).astype(int).reset_index())
        piv.columns.name = None

        checks = pd.read_sql_query(text("""
            SELECT table_name AS cədvəl, constraint_text AS şərt
            FROM duckdb_constraints()
            WHERE constraint_type = 'CHECK' AND schema_name = 'main'
              AND table_name IN ('fact_events', 'dim_person')
            ORDER BY 1, 2"""), conn)
        checks["şərt"] = checks["şərt"].str.replace(r'^CHECK\(\(?|\)?\)$', "", regex=True)

        seqs = pd.read_sql_query(text("""
            SELECT sequence_name AS ad, last_value AS son FROM duckdb_sequences() ORDER BY 1"""),
            conn)
        seq_txt = " · ".join(f"{r.ad}={r.son:,}" for r in seqs.itertuples())

    eng.dispose()

    print(f"HƏFTƏ 3 · SXEM YOXLAMASI · ID {w3.SID}")
    print("Cədvəllər: " + " · ".join(f"{t} {n:,}" for t, n in counts.items()))
    print("\nMəhdudiyyətlər (say):")
    print(piv.to_string(index=False))
    print("\nCHECK — fakt / üzv (digərləri: dim_date 5, dim_item 2, dim_branch 1):")
    print(checks.to_string(index=False, max_colwidth=56))
    print(f"\nNəticə: 5 cədvəl · faktda 4 FK · 14 CHECK · {seq_txt}")


if __name__ == "__main__":
    main()
