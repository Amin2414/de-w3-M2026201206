# show_query.py — bir .sql sorğusunu parametrlərlə işə salır və nəticəni çap edir.
#
#   python scripts\show_query.py a_filial_aylik ay_from=202601 ay_to=202612
#   python scripts\show_query.py b_top3_aylik top_n=3
#   python scripts\show_query.py c_ayliq_artim filial=Səbail
#   python scripts\show_query.py scd2_versiyalar person_id=442
#
# SQL şərhlər (# --) çap olunmur və kod 104 sütuna sığdırılır ki, həm sorğunun
# özü, həm ilk sətirlər bir ekrana sığsın. Tam formatlı mətn queries/ faylındadır.
# Müdafiədə sorğunu yerində dəyişmək üçün rahat vasitədir.

from __future__ import annotations

import sys
import re
import textwrap
from pathlib import Path

import pandas as pd
from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import w3  # noqa: E402

DEFAULTS: dict[str, dict] = {
    "a_filial_aylik": {"ay_from": 202601, "ay_to": 202612},
    "b_top3_aylik": {"top_n": 3},
    "b2_top3_qualify": {"top_n": 3},
    "c_ayliq_artim": {"filial": ""},
    "d_istifade_olunmayan": {"kateqoriya": ""},
    "d2_son_gunler_istifadesiz": {"tarixden": "2026-11-19"},
    "e_scd1_vs_scd2": {"plan": ""},
    "scd2_versiyalar": {"person_id": 442},
}


def parse_args(argv: list[str]) -> tuple[str, dict]:
    if not argv:
        raise SystemExit("İstifadə: python scripts\\show_query.py <sorğu> [açar=dəyər ...]")
    name = argv[0]
    params = dict(DEFAULTS.get(name, {}))
    for arg in argv[1:]:
        if "=" not in arg:
            raise SystemExit(f"Parametr formatı: açar=dəyər (verilib: {arg!r})")
        key, value = arg.split("=", 1)
        params[key] = int(value) if value.lstrip("-").isdigit() else value
    return name, params


def main() -> None:
    w3.stdout_utf8()
    name, params = parse_args(sys.argv[1:])
    sql = w3.query_sql(name)

    eng = w3.engine()
    with eng.connect() as conn:
        df = pd.read_sql_query(text(sql), conn, params=params)
    eng.dispose()

    print("=" * 78)
    print(f"queries/{name}.sql · ID {w3.SID}")
    print(f"Parametrlər: {params or '—'} · nəticə: {len(df):,} sətir")
    print("-" * 78)

    code = " ".join(line.strip() for line in (re.sub(r"--.*$", "", ln) for ln in sql.splitlines())
                    if line.strip())
    print("\n".join(textwrap.wrap(code, width=116)))

    print("-" * 78)
    if df.empty:
        print("(boş nəticə — REPORT.md §5(d)-də izah olunub)")
    else:
        print(df.head(5).to_string(index=False, max_colwidth=26))
        if len(df) > 5:
            print(f"... ilk 5 sətir, cəmi {len(df):,}")


if __name__ == "__main__":
    main()
