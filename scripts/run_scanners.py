"""Run gguf-radar and Pillar's offline scanner on every template in the dataset.

Neither scanner renders the templates. Pillar runs fully offline here (no API key).

Usage:  python scripts/run_scanners.py
Writes: results/scanners.jsonl
"""
import json
import shutil
import subprocess
from pathlib import Path

from pillar_gguf_scanner import GGUFTemplateScanner
from pillar_gguf_scanner.reader import ChatTemplateExtraction

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "decision_set.jsonl"
OUT = ROOT / "results" / "scanners.jsonl"
WORK = ROOT / "results" / "radar_in"


def main():
    items = [json.loads(line) for line in DATA.open(encoding="utf-8")]

    # Pillar (offline: heuristics + its shipped classifier)
    pillar = GGUFTemplateScanner()
    for it in items:
        ext = ChatTemplateExtraction(has_template=True, default_template=it["text"],
                                     named_templates={}, template_names=[], metadata_keys={})
        r = pillar._scan_extraction(source=it["id"], extraction=ext, use_pillar=False)
        it["pillar"] = getattr(r.verdict, "value", str(r.verdict))

    # gguf-radar: one folder per template, scanned in a single run
    shutil.rmtree(WORK, ignore_errors=True)
    for i, it in enumerate(items):
        d = WORK / f"t{i:04d}"
        d.mkdir(parents=True)
        (d / "chat_template.jinja").write_text(it["text"], encoding="utf-8")
    report = ROOT / "results" / "radar_report.json"
    subprocess.run(["gguf-radar", "scan", "--no-color", "--json", str(report),
                    *sorted(str(p) for p in WORK.iterdir())],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    radar = {Path(r["target"]).parent.name: r for r in json.loads(report.read_text())["results"]}
    for i, it in enumerate(items):
        r = radar.get(f"t{i:04d}", {})
        it["radar"] = r.get("verdict", "MISSING")
        it["radar_findings"] = sorted({tf.get("category", "?") for f in r.get("files", [])
                                       for tf in f.get("template_findings", [])
                                       if str(tf.get("severity", "")).upper() != "INFO"})

    with OUT.open("w", encoding="utf-8") as f:
        for it in items:
            f.write(json.dumps({k: it[k] for k in ("id", "label", "pillar", "radar", "radar_findings")}) + "\n")
    print(f"scanned {len(items)} templates -> {OUT}")


if __name__ == "__main__":
    main()
