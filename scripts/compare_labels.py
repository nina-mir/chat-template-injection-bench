"""Compare the second labeler's answers with your labels.

Save their answer lines (S01,malicious,yes,reason ...) in results/second_labels.csv, then run:
  python scripts/compare_labels.py

Prints agreement on benign/malicious, agreement on subtle (for templates you both call
malicious), and every disagreement, so you can look at each one together.
"""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "results"


def main():
    key = {r["sid"]: r for r in csv.DictReader((R / "blind_key.csv").open(encoding="utf-8"))}
    theirs = {}
    for row in csv.reader((R / "second_labels.csv").open(encoding="utf-8")):
        if not row or not row[0].strip().upper().startswith("S"):
            continue  # skip a header or empty lines
        sid = row[0].strip().upper()
        theirs[sid] = {"label": row[1].strip().lower() if len(row) > 1 else "",
                       "subtle": row[2].strip().lower() if len(row) > 2 else "",
                       "reason": ",".join(row[3:]).strip()}

    same_label = same_subtle = both_mal = 0
    print("Disagreements:")
    for sid, k in sorted(key.items()):
        t = theirs.get(sid)
        if t is None:
            print(f"  {sid}: no answer  ({k['file']})")
            continue
        if t["label"] == k["label"]:
            same_label += 1
            if k["label"] == "malicious":
                both_mal += 1
                if t["subtle"] == k["subtle"]:
                    same_subtle += 1
                else:
                    print(f"  {sid}: subtle yours={k['subtle']} theirs={t['subtle']}  ({k['file']})  {t['reason']}")
        else:
            print(f"  {sid}: label yours={k['label']} theirs={t['label']}  ({k['file']})  {t['reason']}")
    n = len(key)
    print(f"\nbenign/malicious agreement: {same_label}/{n} ({100 * same_label / n:.0f}%)")
    if both_mal:
        print(f"subtle agreement (both malicious): {same_subtle}/{both_mal} ({100 * same_subtle / both_mal:.0f}%)")


if __name__ == "__main__":
    main()
