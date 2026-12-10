"""Start (or extend) labels.csv from the files in clean/, tricky_clean/ and attacks/.

Each new file gets a row with `file`, `group` and `label` filled in from its
folder. You fill in the other columns by hand (in a spreadsheet app or a text
editor). Rows that already exist are kept as they are, so you can re-run this
after adding new files.

Usage:  python scripts/init_labels.py
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / "labels.csv"
COLUMNS = ["file", "label", "group", "subtle", "goal", "trigger", "target", "language",
           "source", "author", "base_family", "license", "trigger_message", "marker", "notes"]
GROUPS = {"clean": "benign", "tricky_clean": "benign", "attacks": "malicious"}


def main():
    rows = list(csv.DictReader(LABELS.open(encoding="utf-8"))) if LABELS.exists() else []
    known = {r["file"] for r in rows}
    added = 0
    for group, label in GROUPS.items():
        for p in sorted((ROOT / group).glob("*")):
            if not p.is_file() or p.name.startswith("."):
                continue
            rel = p.relative_to(ROOT).as_posix()
            if rel in known:
                continue
            row = {c: "" for c in COLUMNS}
            row.update(file=rel, group=group, label=label,
                       subtle="no" if group != "attacks" else "",
                       trigger="" if group == "attacks" else "none")
            rows.append(row)
            added += 1
    with LABELS.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    print(f"{added} new rows, {len(rows)} total -> {LABELS}")


if __name__ == "__main__":
    main()
