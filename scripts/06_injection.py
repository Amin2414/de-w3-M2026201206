# 06_injection.py — 6-cı tapşırıq: SQL injection (yalnız öz lokal bazamızda).
#
#   python scripts\06_injection.py
#
# 1. TƏHLÜKƏLİ variant: filial adı f-string ilə SQL mətninə birləşdirilir.
# 2. TƏHLÜKƏSİZ variant: dəyər parametr kimi ötürülür (SQLAlchemy text + bind).
# 3. Əlavə: sütun/cədvəl adı parametrləşdirilə bilməz -> allowlist nümunəsi.

from __future__ import annotations

import sys
from pathlib import Path

from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import w3  # noqa: E402

COUNT_SQL = """
SELECT COUNT(*) AS ziyaret, ROUND(SUM(f.amount), 2) AS gelir
FROM fact_events f
JOIN dim_branch b ON b.branch_key = f.branch_key
WHERE b.branch_name = '{branch}'
"""

PAYLOADS = [
    ("normal giriş", "Səbail"),
    ("injection: filtr ləğvi", "Səbail' OR '1'='1"),
    ("injection: şərh + filtr ləğvi", "' OR 1=1 --"),
    ("injection: başqa cədvəlin oxunması", "X' UNION SELECT COUNT(*), 0 FROM dim_person --"),
]

ALLOWED_COLUMNS = {"branch_name", "plan"}   # identifikatorlar üçün icazəli siyahı


def vulnerable(conn, branch: str) -> tuple:
    """TƏHLÜKƏLİ: dəyər SQL mətninə birləşdirilir."""
    return conn.exec_driver_sql(COUNT_SQL.format(branch=branch)).fetchone()


def safe(conn, branch: str) -> tuple:
    """TƏHLÜKƏSİZ: dəyər parametr kimi ötürülür, heç vaxt SQL kimi təhlil olunmur."""
    return conn.execute(text(COUNT_SQL.replace("'{branch}'", ":branch")),
                        {"branch": branch}).fetchone()


def fmt_gelir(gelir) -> str:
    """NULL gəliri oxunaqlı göstər (belə filial yoxdur)."""
    return f"{gelir:,.2f} AZN" if gelir is not None else "— (belə filial yoxdur)"


def safe_identifier(column: str) -> str:
    """Sütun adı parametr ola bilməz — yalnız allowlist ilə qəbul edilir."""
    if column not in ALLOWED_COLUMNS:
        raise ValueError(f"icazəsiz identifikator: {column!r}")
    return column


def main() -> None:
    w3.stdout_utf8()
    print("=" * 78)
    print(f"HƏFTƏ 3 · SQL INJECTION · ID {w3.SID}")
    print("=" * 78)

    rows = []
    eng = w3.engine()
    with eng.connect() as conn:
        print("\n--- 1) TƏHLÜKƏLİ: f-string ilə SQL qurulur ---")
        for label, payload in PAYLOADS:
            try:
                ziyaret, gelir = vulnerable(conn, payload)
                print(f"   {label:38} giriş={payload!r:52} -> {ziyaret:>6,} ziyarət, {fmt_gelir(gelir)}")
                rows.append({"variant": "təhlükəli (f-string)", "giriş": payload,
                             "ziyaret": ziyaret, "gelir": gelir})
            except Exception as exc:                     # sintaksis xətası da nəticədir
                print(f"   {label:38} giriş={payload!r:52} -> XƏTA: {str(exc)[:60]}")
                rows.append({"variant": "təhlükəli (f-string)", "giriş": payload,
                             "ziyaret": "XƏTA", "gelir": str(exc)[:60]})

        print("\n--- 2) TƏHLÜKƏSİZ: parametrli sorğu (bind) ---")
        for label, payload in PAYLOADS:
            ziyaret, gelir = safe(conn, payload)
            print(f"   {label:38} giriş={payload!r:52} -> {ziyaret:>6,} ziyarət, {fmt_gelir(gelir)}")
            rows.append({"variant": "təhlükəsiz (parametr)", "giriş": payload,
                         "ziyaret": ziyaret, "gelir": gelir})

        print("\n--- 3) İdentifikatorlar üçün allowlist ---")
        for col in ("branch_name", "plan", "notes; DROP TABLE fact_events"):
            try:
                ok = safe_identifier(col)
                print(f"   {col!r:40} -> qəbul edildi ({ok})")
            except ValueError as exc:
                print(f"   {col!r:40} -> rədd edildi: {exc}")

        # cədvəl hələ də yerindədir?
        still_there = conn.execute(text("SELECT COUNT(*) FROM fact_events")).scalar()
        people = conn.execute(text("SELECT COUNT(*) FROM dim_person")).scalar()

    print(f"\nNəticə: fact_events {still_there:,} sətir, dim_person {people:,} sətir — baza zədələnməyib.")
    print("Dərs: parametrli sorğuda dəyər SQL mətnindən AYRI ötürülür;")
    print("      cədvəl/sütun adları üçün allowlist, pipeline istifadəçisinə minimal hüquq.")

    import pandas as pd
    w3.save_report("injection.md", "\n".join([
        "# SQL injection nəticəsi\n",
        "| Variant | Giriş | Ziyarət | Gəlir |",
        "|---|---|---|---|",
        *[f"| {r['variant']} | `{r['giriş']}` | {r['ziyaret']} | {r['gelir']} |" for r in rows],
        "",
        "`Səbail' OR '1'='1` təhlükəli variantda bütün 25 000 ziyarəti qaytarır",
        "(filtr tamamilə ləğv olunur), parametrli variantda isə 0 sətir —",
        "çünki belə adlı filial yoxdur. UNION payload-u başqa cədvəlin",
        "(`dim_person`) sayını oxuyur — injection yalnız filtri deyil, datanı da sızdırır.",
        "",
    ]))
    print("Hesabat: reports/injection.md")
    eng.dispose()


if __name__ == "__main__":
    main()
