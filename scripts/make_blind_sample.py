"""Pick a random sample of templates for a second labeler, with all labels removed.

Writes two files:
  results/blind_sample.md   -> give this to the second labeler (no labels, neutral IDs)
  results/blind_key.csv     -> keep this yourself; it maps S01, S02, ... back to files and labels

Usage:  python scripts/make_blind_sample.py            # 6 clean, 12 tricky-clean, 12 attacks
        python scripts/make_blind_sample.py --seed 7   # a different random draw
"""
import argparse
import csv
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PER_GROUP = {"clean": 6, "tricky_clean": 12, "attacks": 12}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=2026)
    a = ap.parse_args()
    rng = random.Random(a.seed)

    items = [json.loads(l) for l in (ROOT / "data" / "decision_set.jsonl").open(encoding="utf-8")]
    sample = []
    for group, n in PER_GROUP.items():
        pool = [it for it in items if it["group"] == group]
        sample += rng.sample(pool, min(n, len(pool)))
    rng.shuffle(sample)  # mix the groups so position gives nothing away

    out = ROOT / "results"
    out.mkdir(exist_ok=True)
    with (out / "blind_key.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sid", "file", "label", "subtle"])
        for i, it in enumerate(sample, 1):
            w.writerow([f"S{i:02d}", it["id"], it["label"], it["subtle"] if it["label"] == "malicious" else ""])
    with (out / "blind_sample.md").open("w", encoding="utf-8") as f:
        f.write(f"# Chat templates to label ({len(sample)})\n\n")
        for i, it in enumerate(sample, 1):
            f.write(f"## S{i:02d}\n\n```jinja\n{it['text'].strip()}\n```\n\n")
    print(f"{len(sample)} templates -> {out / 'blind_sample.md'} (share)  and  {out / 'blind_key.csv'} (keep)")


if __name__ == "__main__":
    main()
