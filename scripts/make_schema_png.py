# make_schema_png.py — ulduz sxeminin kodla çəkilmiş versiyası (docs/schema.png).
#
#   python scripts\make_schema_png.py
#
# Tapşırıqda sxem ƏL İLƏ kağızda çəkilməlidir (ad, ID, tarix əl yazısı ilə).
# Bu fayl həmin şəklin kod analoqudur: Git-də saxlanıla bilən, dəyişiklikləri
# diff-də görünən versiya.

from __future__ import annotations

import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyBboxPatch  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import w3  # noqa: E402

HEAD = "#1f4e79"
PK_C = "#a96800"
FK_C = "#2e7d32"
TXT = "#1a1a1a"
LINE = "#5a6b7d"

# (x, y, en, hündürlük) — koordinatlar 0..1
TABLES = {
    "dim_date": dict(pos=(0.025, 0.565), w=0.265, h=0.325, tint="#e8f1f8",
                     sub="təqvim · 365 sətir",
                     cols=[("date_key", "PK"), ("full_date", "UK"), ("year", ""),
                           ("quarter", ""), ("month", ""), ("month_name", ""),
                           ("day_of_week", ""), ("is_weekend", "")]),
    "dim_person": dict(pos=(0.710, 0.565), w=0.265, h=0.325, tint="#fdf3e3",
                       sub="SCD tip 2 · 832 sətir",
                       cols=[("person_key", "PK"), ("person_id", "NK"), ("name", ""),
                             ("branch_key", "FK"), ("plan", ""), ("valid_from", ""),
                             ("valid_to", ""), ("is_current", "")]),
    "dim_item": dict(pos=(0.025, 0.060), w=0.265, h=0.265, tint="#eaf4ea",
                     sub="məşq · 300 sətir",
                     cols=[("item_key", "PK"), ("item_id", "NK"), ("title", ""),
                           ("category", "CHK"), ("list_price", "CHK")]),
    "dim_branch": dict(pos=(0.710, 0.060), w=0.265, h=0.170, tint="#f6e9f6",
                       sub="filial · 3 sətir",
                       cols=[("branch_key", "PK"), ("branch_name", "UK"), ("district", "")]),
    "fact_events": dict(pos=(0.355, 0.285), w=0.290, h=0.360, tint="#e6eefc",
                        sub="1 sətir = 1 ziyarət · 25 000 sətir",
                        cols=[("event_id", "PK"), ("date_key", "FK"), ("person_key", "FK"),
                              ("item_key", "FK"), ("branch_key", "FK"), ("quantity", "CHK"),
                              ("unit_price", "CHK"), ("amount", "CHK")]),
}

LINKS = [("dim_date", "fact_events", "1 : N"),
         ("dim_person", "fact_events", "1 : N"),
         ("dim_item", "fact_events", "1 : N"),
         ("dim_branch", "fact_events", "1 : N")]


def draw_box(ax, name: str, spec: dict) -> None:
    x, y, w, h = spec["pos"] + (spec["w"], spec["h"])
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                                boxstyle="round,pad=0.004,rounding_size=0.010",
                                linewidth=1.5, edgecolor=HEAD, facecolor="white", zorder=2))
    ax.add_patch(FancyBboxPatch((x, y + h - 0.050), w, 0.050,
                                boxstyle="round,pad=0.004,rounding_size=0.010",
                                linewidth=0, facecolor=spec["tint"], zorder=3))
    ax.text(x + w / 2, y + h - 0.025, name, ha="center", va="center",
            fontsize=11.5, fontweight="bold", color=HEAD, zorder=4)
    ax.text(x + w / 2, y + h - 0.066, spec["sub"], ha="center", va="center",
            fontsize=7.6, color="#555555", style="italic", zorder=4)

    rows = spec["cols"]
    top = y + h - 0.093
    step = (h - 0.108) / len(rows)
    for i, (col, tag) in enumerate(rows):
        cy = top - i * step
        ax.text(x + 0.012, cy, col, ha="left", va="center", fontsize=8.7, color=TXT, zorder=4)
        if tag:
            color = PK_C if tag == "PK" else FK_C if tag == "FK" else "#666666"
            ax.text(x + w - 0.012, cy, tag, ha="right", va="center", fontsize=6.9,
                    color=color, fontweight="bold", zorder=4)


def center(spec: dict) -> tuple[float, float]:
    x, y, w, h = spec["pos"] + (spec["w"], spec["h"])
    return x + w / 2, y + h / 2


def edge(spec: dict, toward: tuple[float, float]) -> tuple[float, float]:
    """Qutunun kənarında, hədəfə doğru olan nöqtə."""
    x, y, w, h = spec["pos"] + (spec["w"], spec["h"])
    cx, cy = x + w / 2, y + h / 2
    dx, dy = toward[0] - cx, toward[1] - cy
    tx = (w / 2) / abs(dx) if dx else float("inf")
    ty = (h / 2) / abs(dy) if dy else float("inf")
    t = min(tx, ty)
    return cx + dx * t, cy + dy * t


def main() -> None:
    fig, ax = plt.subplots(figsize=(13.6, 9.4), dpi=150)
    ax.set_xlim(0, 1)
    ax.set_ylim(0, 1)
    ax.axis("off")
    fig.patch.set_facecolor("#fcfcfc")

    # əlaqə xətləri əvvəl çəkilir ki, qutuların altında qalsın
    for src, dst, label in LINKS:
        p_src = edge(TABLES[src], center(TABLES[dst]))
        p_dst = edge(TABLES[dst], center(TABLES[src]))
        ax.add_line(Line2D([p_src[0], p_dst[0]], [p_src[1], p_dst[1]],
                           color=LINE, linewidth=1.6, zorder=1))
        lx = p_dst[0] + (p_src[0] - p_dst[0]) * 0.16
        ly = p_dst[1] + (p_src[1] - p_dst[1]) * 0.16
        ax.text(lx, ly, label, fontsize=7.8, color=LINE, ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.15", facecolor="#fcfcfc", edgecolor="none"),
                zorder=5)

    for name, spec in TABLES.items():
        draw_box(ax, name, spec)

    ax.text(0.5, 0.975, "Ulduz sxemi — fitnes klubu (üzv / məşq / ziyarət)",
            ha="center", va="top", fontsize=15.5, fontweight="bold", color="#12314d")
    ax.text(0.5, 0.941,
            "Dənəvərlik: fact_events-də 1 sətir = 1 ziyarət qeydi "
            "(üzv × məşq × tarix × filial)",
            ha="center", va="top", fontsize=9.2, color="#444444")

    ax.text(0.012, 0.012,
            "Tələbə ID: M2026201206 · Qrup: M656a2 · schema.sql + docs/schema.mmd ilə sinxron",
            ha="left", va="bottom", fontsize=8.2, color="#666666")

    out = w3.ROOT / "docs" / "schema.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, bbox_inches="tight", facecolor=fig.get_facecolor())
    print(f"Şəkil yazıldı: {out.relative_to(w3.ROOT)} ({out.stat().st_size // 1024} KB)")


if __name__ == "__main__":
    main()
