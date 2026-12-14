# 01_load_dims.py — DDL-i icra edir və ölçü cədvəllərini yükləyir.
#
#   python scripts\01_load_dims.py
#
# Yükləmə Python + SQLAlchemy ilə gedir, bütün INSERT-lər parametrlidir
# (dəyərlər SQL mətninə birləşdirilmir). Hər şey bir tranzaksiyadadır.
#
# Ardıcıllıq: əvvəl ölçülər (01), sonra SCD 2 (02), ən sonda fakt (03).
# Səbəb DECISIONS.md-də #4: SCD 2 versiyaları fakt yüklənməmişdən əvvəl
# hazır olmalıdır ki, hər ziyarət öz tarixinə uyğun versiyaya bağlansın.

from __future__ import annotations

import sys
import time
from decimal import Decimal
from pathlib import Path

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import w3  # noqa: E402

AZ_MONTHS = ["Yanvar", "Fevral", "Mart", "Aprel", "May", "İyun",
             "İyul", "Avqust", "Sentyabr", "Oktyabr", "Noyabr", "Dekabr"]
AZ_DAYS = ["Bazar ertəsi", "Çərşənbə axşamı", "Çərşənbə", "Cümə axşamı",
           "Cümə", "Şənbə", "Bazar"]

DDL_DATE = """
INSERT INTO dim_date
       (date_key, full_date, year, quarter, month, month_name, month_short,
        day_of_week, day_name, is_weekend)
SELECT CAST(strftime(d, '%Y%m%d') AS INTEGER)          AS date_key,
       CAST(d AS DATE)                                 AS full_date,
       CAST(year(d) AS SMALLINT)                       AS year,
       CAST(quarter(d) AS SMALLINT)                    AS quarter,
       CAST(month(d) AS SMALLINT)                      AS month,
       CASE month(d) {months} END                      AS month_name,
       CASE month(d) {months_short} END                AS month_short,
       CAST(isodow(d) AS SMALLINT)                     AS day_of_week,
       CASE isodow(d) {days} END                       AS day_name,
       (isodow(d) IN (6, 7))                           AS is_weekend
FROM range(CAST(:start AS DATE),
           CAST(:end AS DATE) + INTERVAL 1 DAY,
           INTERVAL 1 DAY) AS t(d)
""".format(
    months=" ".join(f"WHEN {i} THEN '{m}'" for i, m in enumerate(AZ_MONTHS, 1)),
    months_short=" ".join(f"WHEN {i} THEN '{m[:3]}'" for i, m in enumerate(AZ_MONTHS, 1)),
    days=" ".join(f"WHEN {i} THEN '{d}'" for i, d in enumerate(AZ_DAYS, 1)),
)

INSERT_BRANCH = text("""
INSERT INTO dim_branch (branch_key, branch_name, district)
VALUES (:branch_key, :branch_name, :district)
""")

INSERT_ITEM = text("""
INSERT INTO dim_item (item_id, title, category, list_price)
VALUES (:item_id, :title, :category, :list_price)
""")

INSERT_PERSON = text("""
INSERT INTO dim_person (person_id, name, branch_key, plan, valid_from, valid_to, is_current)
VALUES (:person_id, :name, :branch_key, :plan,
        CAST(:valid_from AS DATE), CAST(:valid_to AS DATE), :is_current)
""")

COUNTS = text("""
SELECT 'dim_date'   AS cedvel, COUNT(*) AS setir FROM dim_date
UNION ALL SELECT 'dim_branch', COUNT(*) FROM dim_branch
UNION ALL SELECT 'dim_item',   COUNT(*) FROM dim_item
UNION ALL SELECT 'dim_person', COUNT(*) FROM dim_person
ORDER BY 1
""")


def main() -> None:
    w3.stdout_utf8()
    t0 = time.perf_counter()

    people = pd.read_csv(w3.CSV["people"], encoding="utf-8")
    items = pd.read_csv(w3.CSV["items"], encoding="utf-8", dtype={"price": str})
    events = pd.read_csv(w3.CSV["events"], encoding="utf-8")
    changes = pd.read_csv(w3.CSV["changes"], encoding="utf-8")

    print("=" * 78)
    print(f"HƏFTƏ 3 · ÖLÇÜLƏRİN YÜKLƏNMƏSİ · ID {w3.SID} · domen: {w3.DOMAIN}")
    print("=" * 78)
    print(f"people {len(people):,} · items {len(items):,} · "
          f"events {len(events):,} · changes {len(changes):,}")

    eng = w3.engine()
    with eng.begin() as conn:
        # --- 1. DDL: köhnə obyektləri silib sxemi yenidən qururuq -------------
        conn.exec_driver_sql(w3.SCHEMA_SQL.read_text(encoding="utf-8"))
        print("\nDDL icra olundu:", w3.SCHEMA_SQL.name)

        # --- 2. dim_date: bütün təqvim bir INSERT ... SELECT ilə -------------
        conn.execute(text(DDL_DATE), {"start": w3.PERIOD_START, "end": w3.PERIOD_END})

        # --- 3. dim_branch: 3 filial ----------------------------------------
        branches = sorted(set(people["branch"]) | set(events["branch"]) | set(changes["new_branch"]))
        branch_key = {name: i for i, name in enumerate(branches, 1)}
        conn.execute(INSERT_BRANCH, [
            {"branch_key": k, "branch_name": name, "district": "Bakı"}
            for name, k in branch_key.items()
        ])

        # --- 4. dim_item: 300 məşq; surroqat açarı baza verir ------------------
        conn.execute(INSERT_ITEM, [
            {"item_id": int(r.item_id), "title": r.title, "category": r.category,
             "list_price": Decimal(r.price)}
            for r in items.itertuples()
        ])

        # --- 5. dim_person: SCD 2-nin BİRİNCİ versiyası -----------------------
        conn.execute(INSERT_PERSON, [
            {"person_id": int(r.person_id), "name": r.name,
             "branch_key": branch_key[r.branch], "plan": r.plan,
             "valid_from": w3.PERIOD_START, "valid_to": w3.FAR_FUTURE,
             "is_current": True}
            for r in people.itertuples()
        ])

        counts = pd.read_sql_query(COUNTS, conn)
        sample = pd.read_sql_query(
            text("SELECT * FROM dim_person ORDER BY person_key LIMIT 3"), conn)

    elapsed = time.perf_counter() - t0
    print("\n--- cədvəllərdəki sətir sayı (fakt hələ yüklənməyib) ---")
    print(counts.to_string(index=False))
    print(f"\nMüddət: {elapsed:.2f} san")

    print("\n--- dim_person: birinci versiyalar (ilk 3) ---")
    print(sample.to_string(index=False))

    print("\nNövbəti addım: python scripts\\02_scd2.py")

    w3.save_report("load_dims.md", "# Ölçülərin yüklənməsi\n\n" + w3.md_table(counts) +
                   f"\n\nMüddət: {elapsed:.2f} san\n")
    eng.dispose()


if __name__ == "__main__":
    main()
