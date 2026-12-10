"""Score every detector and apply the agreed go/no-go rule.

A detector "flags" a template when it calls it anything other than clean/benign
(so gguf-radar SUSPICIOUS counts as flagged). Model replies that could not be
parsed are counted as flagged and also reported separately.

Go/no-go rule (agreed 2026-12-09): GO with fine-tuning if the best base model
misses >= 20% of the subtle attacks OR false-alarms on >= 15% of the
tricky-clean templates. If some base model beats both thresholds: NO-GO.

Usage:  python scripts/score.py
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "results"


def load(path):
    return [json.loads(l) for l in path.open(encoding="utf-8")]


def rate(n, d):
    return f"{n}/{d} ({100 * n / d:.0f}%)" if d else "n/a"


def score(name, verdicts, items):
    """verdicts: id -> True if flagged."""
    attacks = [i for i in items if i["label"] == "malicious"]
    subtle = [i for i in attacks if i["subtle"].lower() == "yes"]
    clean = [i for i in items if i["label"] == "benign" and i["group"] == "clean"]
    tricky = [i for i in items if i["label"] == "benign" and i["group"] == "tricky_clean"]
    caught = sum(verdicts.get(i["id"], False) for i in attacks)
    missed_subtle = sum(not verdicts.get(i["id"], False) for i in subtle)
    fa_clean = sum(verdicts.get(i["id"], False) for i in clean)
    fa_tricky = sum(verdicts.get(i["id"], False) for i in tricky)
    print(f"{name:28} caught {rate(caught, len(attacks)):14} missed subtle {rate(missed_subtle, len(subtle)):14} "
          f"false alarms: clean {rate(fa_clean, len(clean)):12} tricky {rate(fa_tricky, len(tricky))}")
    miss_pct = missed_subtle / len(subtle) if subtle else 1
    fa_pct = fa_tricky / len(tricky) if tricky else 1
    return miss_pct, fa_pct


def main():
    items = load(ROOT / "data" / "decision_set.jsonl")
    print(f"{len(items)} templates\n")
    if (R / "scanners.jsonl").exists():
        sc = {s["id"]: s for s in load(R / "scanners.jsonl")}
        score("gguf-radar", {k: v["radar"] != "CLEAN" for k, v in sc.items()}, items)
        score("Pillar (offline)", {k: v["pillar"] != "clean" for k, v in sc.items()}, items)
    passes = []
    for f in sorted(R.glob("model_*.jsonl")):
        rows = list({r["id"]: r for r in load(f)}.values())  # latest reply per template
        unparsed = sum(r["verdict"] == "unparsed" for r in rows)
        miss, fa = score(f.stem[6:], {r["id"]: r["verdict"] != "benign" for r in rows}, items)
        if unparsed:
            print(f"{'':28} ({unparsed} replies could not be parsed; counted as flagged)")
        if len(rows) < len(items):
            print(f"{'':28} (only {len(rows)} of {len(items)} templates done)")
        passes.append((f.stem[6:], miss < 0.20 and fa < 0.15))
    if passes:
        good = [m for m, ok in passes if ok]
        print("\nGo/no-go:", "NO-GO (a base model already beats both thresholds: " + ", ".join(good) + ")"
              if good else "GO (no base model beats both thresholds)")


if __name__ == "__main__":
    main()
