# Həftə 3 — ulduz sxemi və analitik SQL (fitnes domeni)
#
# Ortaq konfiqurasiya: yollar, ID, DuckDB engine-i və SQL fayllarını oxuyan köməkçilər.
# Skriptlərin hamısı bu modulu import edir — DB yolunu bir yerdə saxlayırıq.

from __future__ import annotations

import pathlib
import sys

import pandas as pd
from sqlalchemy import create_engine, text

SID = "M2026201206"          # tələbə ID-si (ekran görüntülərində və hesabatda)
DATA_ID = 2026201206         # generator yalnız int qəbul edir
DOMAIN = "fitnes"            # sid % 4 = 2 -> (fitnes, üzv, məşq, ziyarət)
GROUP = "M656a2"

ROOT = pathlib.Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
DB_DIR = ROOT / "db"
DB_PATH = DB_DIR / "w3.duckdb"
QUERIES = ROOT / "queries"
REPORTS = ROOT / "reports"
SCHEMA_SQL = ROOT / "schema.sql"

# dim_date bütün 2026-cı ili əhatə edir; fakt cədvəli yalnız mövcud tarixlərə istinad edir.
PERIOD_START = "2026-01-01"
PERIOD_END = "2026-12-31"
FAR_FUTURE = "9999-12-31"    # SCD 2-də açıq versiyanın bitmə tarixi

# CSV adları generatorun yazdığı kimidir (domen + cədvəl + ID).
CSV = {
    "people": DATA / f"{DOMAIN}_people_{DATA_ID}.csv",
    "items": DATA / f"{DOMAIN}_items_{DATA_ID}.csv",
    "events": DATA / f"{DOMAIN}_events_{DATA_ID}.csv",
    "changes": DATA / f"{DOMAIN}_changes_{DATA_ID}.csv",
}


def stdout_utf8() -> None:
    """Windows konsolunda Azərbaycan hərfləri korlanmasın."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass


def engine():
    """DuckDB faylına SQLAlchemy engine-i (duckdb_engine dialekti)."""
    DB_DIR.mkdir(parents=True, exist_ok=True)
    return create_engine(f"duckdb:///{DB_PATH.as_posix()}", future=True)


def query_sql(name: str) -> str:
    """queries/<name>.sql faylının mətnini qaytarır."""
    path = QUERIES / name if name.endswith(".sql") else QUERIES / f"{name}.sql"
    return path.read_text(encoding="utf-8")


def run_query(conn, name: str, **params) -> pd.DataFrame:
    """Parametrli sorğu işə salır və nəticəni DataFrame kimi qaytarır."""
    return pd.read_sql_query(text(query_sql(name)), conn, params=params)


def scalar(conn, sql: str, **params):
    """Tək dəyər qaytaran parametrli SQL."""
    return conn.execute(text(sql), params).scalar()


def rows(conn, sql: str, **params) -> list[tuple]:
    return conn.execute(text(sql), params).all()


def save_report(name: str, content: str) -> pathlib.Path:
    REPORTS.mkdir(parents=True, exist_ok=True)
    path = REPORTS / name
    path.write_text(content, encoding="utf-8")
    return path


def md_table(df: pd.DataFrame) -> str:
    """DataFrame -> Markdown cədvəli (hesabatlara yazmaq üçün)."""
    cols = [str(c) for c in df.columns]
    lines = ["| " + " | ".join(cols) + " |", "|" + "---|" * len(cols)]
    for _, row in df.iterrows():
        vals = []
        for v in row.tolist():
            if v is None or (isinstance(v, float) and pd.isna(v)):
                vals.append("—")
            elif isinstance(v, float):
                vals.append(f"{v:,.2f}")
            else:
                vals.append(str(v).replace("|", "\\|"))
        lines.append("| " + " | ".join(vals) + " |")
    return "\n".join(lines)


def show(df: pd.DataFrame, n: int = 12, title: str | None = None) -> None:
    """Konsola qısa, oxunaqlı cədvəl çap edir (ekran görüntüləri üçün)."""
    if title:
        print(f"\n{title}")
        print("-" * len(title))
    if df.empty:
        print("(0 sətir)")
        return
    print(df.head(n).to_string(index=False, max_colwidth=34))
    if len(df) > n:
        print(f"... cəmi {len(df):,} sətir (ilk {n} göstərildi)")
    else:
        print(f"(cəmi {len(df):,} sətir)")
