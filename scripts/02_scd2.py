# 02_scd2.py — changes faylındakı dəyişiklikləri dim_person-a SCD tip 2 kimi tətbiq edir.
#
#   python scripts\02_scd2.py
#
# Qayda: hər dəyişiklik üçün cari versiya bağlanır (valid_to = changed_at − 1 gün,
# is_current = FALSE), yeni versiya açılır (valid_from = changed_at,
# valid_to = '9999-12-31', is_current = TRUE).
#
# Generatorun "tələləri" (data yenə də təmiz gəlmir):
#   * dəyişikliklər tarix sırası ilə deyil (məs. üzv 442: əvvəl 09-01, sonra 08-01);
#   * 46 sətrin 14-ü no-op-dur — filial və plan eyni qalır.
# Ona görə sətirlər (person_id, changed_at) ilə sıralanır və no-op atlanır;
# əks halda eyni məzmunlu versiyalar yığılar və valid_to/valid_from kəsişər.

from __future__ import annotations

import sys
import time
from pathlib import Path

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import w3  # noqa: E402

CURRENT = text("""
SELECT p.person_key, p.plan, b.branch_name
FROM dim_person p
JOIN dim_branch b ON b.branch_key = p.branch_key
WHERE p.person_id = :person_id AND p.is_current
""")

CLOSE = text("""
UPDATE dim_person
   SET valid_to = CAST(:changed_at AS DATE) - INTERVAL 1 DAY,
       is_current = FALSE
 WHERE person_key = :person_key
""")

OPEN = text("""
INSERT INTO dim_person (person_id, name, branch_key, plan, valid_from, valid_to, is_current)
SELECT :person_id, p.name, :branch_key, :plan,
       CAST(:changed_at AS DATE), CAST(:valid_to AS DATE), TRUE
FROM dim_person p
WHERE p.person_key = :old_key
""")

VERSIONS = text("""
SELECT v.person_id, v.person_key, v.name, b.branch_name, v.plan,
       v.valid_from, v.valid_to, v.is_current,
       ROW_NUMBER() OVER (PARTITION BY v.person_id ORDER BY v.valid_from) AS versiya
FROM dim_person v
JOIN dim_branch b ON b.branch_key = v.branch_key
WHERE v.person_id = :person_id
ORDER BY v.valid_from
""")

MOST_CHANGED = text("""
SELECT person_id, COUNT(*) AS versiya_sayi
FROM dim_person
GROUP BY 1
HAVING COUNT(*) > 1
ORDER BY versiya_sayi DESC, person_id
LIMIT 1
""")

CHECKS = {
    "Bir üzvə iki cari versiya (olmalı: 0)": """
        SELECT COUNT(*) FROM (
            SELECT person_id FROM dim_person WHERE is_current
            GROUP BY 1 HAVING COUNT(*) > 1
        ) t""",
    "Versiya boşluğu / kəsişmə (olmalı: 0)": """
        SELECT COUNT(*) FROM (
            SELECT valid_from,
                   LAG(valid_to) OVER (PARTITION BY person_id ORDER BY valid_from) AS prev_to
            FROM dim_person
        ) t
        WHERE prev_to IS NOT NULL AND valid_from <> CAST(prev_to AS DATE) + INTERVAL 1 DAY""",
    "Bağlanmış versiyada is_current = TRUE (olmalı: 0)": """
        SELECT COUNT(*) FROM dim_person WHERE is_current AND valid_to <> DATE '9999-12-31'""",
    "Cari versiya sayı (olmalı: 800)": """
        SELECT COUNT(*) FROM dim_person WHERE is_current""",
}


def main() -> None:
    w3.stdout_utf8()
    started = time.perf_counter()
    changes = pd.read_csv(w3.CSV["changes"], encoding="utf-8")
    changes = changes.sort_values(["person_id", "changed_at"], kind="stable")

    eng = w3.engine()
    with eng.connect() as conn:
        total, cur = conn.execute(text(
            "SELECT COUNT(*), (SELECT COUNT(*) FROM dim_person WHERE is_current) "
            "FROM dim_person")).one()
    if total != cur:
        raise SystemExit(
            f"SCD 2 artıq tətbiq olunub ({total} sətir, {cur} cari versiya).\n"
            "Yenidən qurmaq üçün əvvəlcə: python scripts\\01_load_dims.py")

    print("=" * 78)
    print(f"HƏFTƏ 3 · SCD TİP 2 · ID {w3.SID}")
    print("=" * 78)
    print(f"changes faylı: {len(changes)} sətir · "
          f"{changes['person_id'].nunique()} fərqli üzv")

    applied = skipped = 0
    log: list[dict] = []

    eng = w3.engine()
    with eng.begin() as conn:
        for r in changes.itertuples():
            cur = conn.execute(CURRENT, {"person_id": int(r.person_id)}).mappings().one()
            if cur["branch_name"] == r.new_branch and cur["plan"] == r.new_plan:
                skipped += 1
                log.append({"üzv": int(r.person_id), "tarix": r.changed_at,
                            "nəticə": "atlandı (dəyər dəyişmir)"})
                continue

            branch_key = w3.scalar(conn,
                                   "SELECT branch_key FROM dim_branch WHERE branch_name = :n",
                                   n=r.new_branch)
            conn.execute(CLOSE, {"person_key": cur["person_key"], "changed_at": r.changed_at})
            conn.execute(OPEN, {"person_id": int(r.person_id), "branch_key": branch_key,
                                "plan": r.new_plan, "changed_at": r.changed_at,
                                "valid_to": w3.FAR_FUTURE, "old_key": cur["person_key"]})
            applied += 1
            log.append({"üzv": int(r.person_id), "tarix": r.changed_at,
                        "nəticə": f"{cur['branch_name']}/{cur['plan']} → "
                                  f"{r.new_branch}/{r.new_plan}"})

        counts = pd.read_sql_query(text("""
            SELECT COUNT(*)                                   AS setir,
                   COUNT(*) FILTER (WHERE is_current)         AS cari_versiya,
                   COUNT(DISTINCT person_id)                  AS uzv_sayi
            FROM dim_person"""), conn)

        check_rows = [{"yoxlama": k, "nəticə": w3.scalar(conn, v)} for k, v in CHECKS.items()]

        most = conn.execute(MOST_CHANGED).mappings().first()
        versions = pd.read_sql_query(VERSIONS, conn,
                                     params={"person_id": int(most["person_id"])})

    print(f"\nTətbiq olunan dəyişiklik: {applied} · atlanan no-op: {skipped}")
    print("\n--- dim_person ---")
    print(counts.to_string(index=False))

    print("\n--- bütövlük yoxlamaları ---")
    for row in check_rows:
        print(f"  {row['nəticə']:>4}  {row['yoxlama']}")

    print(f"\n--- ən çox dəyişiklik olan üzv: person_id {int(most['person_id'])} "
          f"({int(most['versiya_sayi'])} versiya) ---")
    print(versions.drop(columns=["person_id"]).to_string(index=False))

    body = [
        "# SCD tip 2 nəticəsi\n",
        f"- `changes`: {len(changes)} sətir, {changes['person_id'].nunique()} üzv",
        f"- tətbiq olunan dəyişiklik: **{applied}**",
        f"- atlanan no-op: **{skipped}**",
        "",
        "## dim_person\n",
        w3.md_table(counts),
        "",
        "## Bütövlük yoxlamaları\n",
        w3.md_table(pd.DataFrame(check_rows)),
        "",
        f"## Ən çox dəyişiklik olan üzv: person_id {int(most['person_id'])}\n",
        w3.md_table(versions),
        "",
        "## Dəyişiklik jurnalı\n",
        w3.md_table(pd.DataFrame(log)),
        "",
        f"Müddət: {time.perf_counter() - started:.2f} san",
    ]
    w3.save_report("scd2.md", "\n".join(body))
    print(f"\nMüddət: {time.perf_counter() - started:.2f} san")
    print("Hesabat: reports/scd2.md")
    eng.dispose()


if __name__ == "__main__":
    main()
