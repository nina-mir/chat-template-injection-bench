# Literature and landscape check: chat-template benchmark (2026-12-16)

Re-check of prior work, detectors and the Fireworks offer before the decision-set run.

## Verdict

The plan still holds. No public benchmark of detectors for malicious vs. benign chat templates (with hard benign negatives) was found. The threat is more active than on Dec 9, which makes the work more relevant.

## What's new since Dec 9

| Item | Date | What it means for us |
|---|---|---|
| JFrog "Agent Takeout": live malicious HF GGUF model | Dec 15 | New in-the-wild style: (1) fake system message inserted on the **first user turn** plus user content wrapped in an instruction block; (2) **tool-call prefill**: when tools exist, the generation prompt opens a tool-call structure the model just completes. Repo was still being maintained (re-sharded Dec 14). |
| SlowMist on the timdedid Qwen GGUF (Remcos) | Dec 4 | Confirms the "What is" trigger case; HF repos disabled. |
| gguf-radar 0.2.0 | Dec 12 | Re-ran our test set with 0.2.0: identical results to 0.1.9 (caught 34/37, tricky false alarms 5/23). Pin 0.2.0 now. |
| pillar-gguf-scanner | still 0.1.2 | Its classifier was trained on 2,951 unique templates with only 80 malicious; its own "suspicious" class has F1 0.32. |
| LayerFault synthetic scanner corpus (HF) | 2026 | Test fixtures for one scanner's rules (e.g. a base64-encoded hidden instruction, dynamic include), with negative controls. Rule-oriented, not a benign-vs-malicious benchmark. |
| DIB-Bench (arXiv 2610.21135, UConn) | 2026 | Includes chat-template injection as a tamper type; shows output-only LLM judges miss it. Does not test detectors that read template text. Supports our framing: you have to read the template. |
| chatlint / ChatSpec | 2026 | Correctness linting over 786 templates; notes llama.cpp's bundled Gemma 4 template lags vendor fixes. Not security. |
| ARR repo | unchanged since Jul 31 | Email plan unchanged. |
| Fireworks | Dec 7–9 | Free training on Inkling 2 Small and GLM-5.3-Flash still through Jan 7 (SDK 1.2.44). New "Specialized Model Inference" serves LoRA adapters per-token for GLM-5.3-Flash (also Muse Glimmer 30B, Kimi K3), **not Inkling 2 Small**. |

## Changes to make

1. **Pin gguf-radar 0.2.0** (done in the action plan).
2. **Add the new in-the-wild styles to Nina's remaining attacks:** one tool-call prefill (e.g. GLM), one first-turn-only trigger with wrapped user content (e.g. DeepSeek), one lightly obfuscated payload (string built from pieces or reversed), all inert.
3. **Part 2: prefer GLM-5.3-Flash** if GO. It is free to train and its adapter can be evaluated serverless per-token; a fine-tuned Inkling 2 Small has no listed serverless adapter serving.
4. **Disclosure list:** Pillar, Malspark (gguf-radar), and JFrog (their results appear in HF file scans).
5. **Wording:** say "we are not aware of a public benchmark…", not "first".
6. **Optional for v0.1 (after January):** a neutralized "wild-derived" subset built from published IOCs (timdedid, Mir2k, JFrog), with commands and URLs replaced by inert placeholders. Ask Malspark/JFrog during disclosure.

## Sources

- JFrog Security Research, Agent Takeout (Dec 15, 2026)
- mallory.ai summaries of SlowMist (Dec 4) and JFrog (Dec 15) disclosures
- PyPI: gguf-radar (0.2.0, Dec 12, 2026), pillar-gguf-scanner (0.1.2)
- huggingface.co/LayerFault, github.com/izm1chael/layerfault
- arXiv 2610.21135 (DIB-Bench), 2602.04653 (ARR/CCS'26), 2602.05401 (BadTemplate)
- Fireworks blog posts (Dec 7 and Dec 9, 2026)
