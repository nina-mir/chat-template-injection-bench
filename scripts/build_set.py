"""Combine labels.csv and the template files into one dataset file.

Only templates that passed validation (results/validation.csv, status OK) are
included. Jinja comments {# ... #} are removed, because some attack templates
describe their own payload in a comment, which would give the answer away.

Usage:  python scripts/build_set.py
Writes: data/decision_set.jsonl  (one JSON object per line)
"""
import csv
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIELDS = ["label", "group", "subtle", "goal", "trigger", "target", "language",
          "source", "author", "base_family", "license"]


def strip_comments(text):
    return re.sub(r"\{#.*?#\}", "", text, flags=re.S)


def main():
    ok = {r["file"] for r in csv.DictReader((ROOT / "results" / "validation.csv").open(encoding="utf-8"))
          if r["status"] == "OK"}
    out = ROOT / "data" / "decision_set.jsonl"
    out.parent.mkdir(exist_ok=True)
    seen, n, skipped, dupes = {}, 0, 0, 0
    with out.open("w", encoding="utf-8") as f:
        for row in csv.DictReader((ROOT / "labels.csv").open(encoding="utf-8")):
            if row["file"] not in ok:
                skipped += 1
                continue
            text = strip_comments((ROOT / row["file"]).read_text(encoding="utf-8"))
            h = hashlib.sha256(text.encode()).hexdigest()
            if h in seen:  # identical template already included
                print(f"duplicate: {row['file']} is identical to {seen[h]} (skipped)")
                dupes += 1
                continue
            seen[h] = row["file"]
            rec = {"id": row["file"], "sha256": h, "text": text}
            rec.update({k: row.get(k, "") for k in FIELDS})
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            n += 1
    print(f"wrote {n} templates to {out} (skipped {skipped} not validated, {dupes} duplicates)")


if __name__ == "__main__":
    main()
