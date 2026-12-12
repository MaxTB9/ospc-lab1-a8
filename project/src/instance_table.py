# Written with Claude (Anthropic). Main prompt: "Help us finish Abdelaziz's
# dataset table script". Run and checked by Abdelaziz.
import csv
from pathlib import Path

from core import initial_timetable
from data import SLOTS, load_toronto

DATA = "data/toronto"

rows = []
for name, slots in SLOTS.items():
    inst = load_toronto(DATA, name)

    # enrolments: one line per student; a repeated exam on a line counts once
    stu = next(p for p in Path(DATA).rglob("*.stu") if p.stem.lower() in (name, name + "-2"))
    enrolments = sum(len(dict.fromkeys(line.split())) for line in stu.read_text().splitlines())

    try:
        initial_timetable(inst)
        clash_free = "yes"
    except ValueError:
        clash_free = "no"

    rows.append({
        "name": name,
        "slots": slots,
        "exams": inst.n_exams,
        "students": inst.n_students,
        "enrolments": enrolments,
        # nbr lists every conflicting pair twice (a-b and b-a)
        "conflict_density": round(len(inst.nbr) / inst.n_exams ** 2, 4),
        "clash_free_start": clash_free,
    })
    print(rows[-1])

with open("results/toronto-instances.csv", "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=list(rows[0]))
    writer.writeheader()
    writer.writerows(rows)
