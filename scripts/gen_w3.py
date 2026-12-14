# gen_w3.py — fərdi datanın generatoru (müəllimin verdiyi skriptin eynisi).
#
#   python scripts\gen_w3.py 2026201206
#
# 4 CSV faylı data/ qovluğuna yazılır:
#   <domen>_people_<ID>.csv   — üzvlər (person_id, name, branch, plan)
#   <domen>_items_<ID>.csv    — məşqlər (item_id, title, category, price)
#   <domen>_events_<ID>.csv   — ziyarətlər (event_id, person_id, item_id, branch, event_date, quantity)
#   <domen>_changes_<ID>.csv  — SCD 2 dəyişiklikləri (person_id, new_branch, new_plan, changed_at)
#
# Toxum ID-dir: `random.Random(sid)` sayəsində eyni ID həmişə eyni datanı verir —
# müəllim skripti eyni ID ilə işə salıb rəqəmləri yoxlayır.
#
# Dəyişiklik (repoda sənədləşdirilib): fayllar cari qovluğa deyil, `data/`-ya yazılır.

import csv
import pathlib
import random
import sys

sid = int(sys.argv[1])
rnd = random.Random(sid)

domains = [("kitabxana", "oxucu", "kitab", "götürmə"),
           ("kinoteatr", "tamaşaçı", "film", "bilet"),
           ("fitnes", "üzv", "məşq", "ziyarət"),
           ("onlayn_kurs", "tələbə", "kurs", "qeydiyyat")]
dom, person, item, event = domains[sid % 4]

branches = rnd.sample(["Nərimanov", "Yasamal", "Xətai", "Binəqədi", "Nəsimi", "Səbail"], 3)

out = pathlib.Path(__file__).resolve().parents[1] / "data"
out.mkdir(parents=True, exist_ok=True)


def write(name, header, rows):
    with open(out / f"{dom}_{name}_{sid}.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)


people = [(i, f"{person}_{i}", rnd.choice(branches), rnd.choice(["standart", "premium"]))
          for i in range(1, 801)]
items = [(i, f"{item}_{i}", rnd.choice(["A", "B", "C", "D"]), round(rnd.uniform(2, 40), 2))
         for i in range(1, 301)]
events = [(e, rnd.randint(1, 800), rnd.randint(1, 300), rnd.choice(branches),
           f"2026-{rnd.randint(1, 11):02d}-{rnd.randint(1, 28):02d}", rnd.randint(1, 4))
          for e in range(1, 25_001)]
changes = [(rnd.randint(1, 800), rnd.choice(branches), rnd.choice(["standart", "premium"]),
            f"2026-{rnd.randint(6, 11):02d}-01") for _ in range(40 + sid % 30)]

write("people", ["person_id", "name", "branch", "plan"], people)
write("items", ["item_id", "title", "category", "price"], items)
write("events", ["event_id", "person_id", "item_id", "branch", "event_date", "quantity"], events)
write("changes", ["person_id", "new_branch", "new_plan", "changed_at"], changes)

print(f"Domen: {dom} ({person}, {item}, {event}); filiallar: {branches}")
print(f"Fayllar: {out}")
