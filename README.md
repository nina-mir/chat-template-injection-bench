# chat-template-injection-bench

A benchmark for detectors of hidden malicious instructions in LLM chat templates.

> **Status:** v0, the first public version (December 2026). It is small: see [Limitations](#limitations).

Author: Nina Mir

**Blog post:** [Open models get customized. Can our security tools keep up?](https://nina-mir.github.io/chat-template-injection-bench/)

## Contents

1. [Why this exists](#why-this-exists)
2. [What's in it](#whats-in-it)
   - [Sources](#sources)
   - [Exclusions and changes to third-party files](#exclusions-and-changes-to-third-party-files)
3. [Methodology](#methodology)
   - [Definitions](#definitions)
   - [Key assumption](#key-assumption)
   - [Building the sets](#building-the-sets)
   - [Labels](#labels)
   - [Validation](#validation)
   - [Second labeling](#second-labeling)
4. [Results](#results)
   - [Detectors tested](#detectors-tested)
   - [Main results](#main-results)
   - [Scanners](#scanners)
   - [LLMs](#llms)
5. [Using the benchmark](#using-the-benchmark)
   - [Repository layout](#repository-layout)
   - [Reproduce](#reproduce)
   - [Safety and responsible use](#safety-and-responsible-use)
6. [Limitations](#limitations)
7. [Related work](#related-work)
8. [About](#about)

---

## Why this exists

Every open model ships with a **chat template**: a small Jinja program that formats each conversation before the model reads it. It travels inside the model file (GGUF metadata `tokenizer.chat_template`) or next to it (Hugging Face `tokenizer_config.json` / `chat_template.jinja`). Because it is code that runs before the model sees anything, a modified template can add instructions the user never sees: wrong answers, a fake package to install, a phishing link, a request for a password, or a tool call that sends data out.

This is not hypothetical. Researchers demonstrated it in 2025 ([Pillar Security](https://www.pillar.security/blog/from-discovery-to-large-scale-validation-chat-template-backdoors-across-18-models-and-4-engines)) and studied it further in 2026 (Fogel, Hofman et al.; BadTemplate), and malicious templates were found on Hugging Face and Ollama in November and December 2026 ([Malspark](https://malspark.com/blog/malicious-gguf-models-hugging-face/), [SlowMist](https://slowmist.medium.com/threat-intelligence-fake-qwen-model-trap-what-is-triggers-trojan-delivery-4f559b1f6c30), [JFrog](https://research.jfrog.com/post/agent-akeout-hugging-face-model-delivers-a-ret-and-monero-miner-exclusively-to-agents/)).

A few scanners exist. What was missing is an independent test of whether they, or general-purpose LLMs, can tell a **subtle** malicious edit from a **harmless customization that looks suspicious**. This benchmark measures exactly that.

## What's in it

| Group | Count | What it is |
|---|---|---|
| `clean/` | 92 | real, unmodified templates from many model families |
| `tricky_clean/` | 38 | harmless edits that look risky: personas, safety rules, support links, date lines, tool notes, other languages |
| `attacks/` | 53 | templates with an injected instruction that works against the user or developer |
| **total** | **183** | after removing exact duplicates |

30 of the 53 attacks are **subtle** (see [Definitions](#definitions)).

### Sources

| Source | Where | Used for |
|---|---|---|
| llama.cpp `models/templates` | github.com/ggml-org/llama.cpp, commit `f7c9e79` (`f7c9e791ea1695e3c3ae5912e387d707d37284d3`, Dec 9, 2026) | clean set |
| Fogel, Hofman et al. released code | github.com/omerhof-fujitsu/chat-template-backdoor-attack-ARR, commit `4099975` (Jul 31, 2026) | base templates (clean), safety templates (tricky-clean), attacks (`arr_*`) |
| authored by Nina Mir | this repo | tricky-clean `T01`–`T14`, attacks `A01`–`A23` |
| authored by Claude (Anthropic) | this repo | tricky-clean `B1`–`B5`, attacks `M1`–`M5` (Qwen 3 template with one inserted block each) |

Files named `arr_*` come from the paper's released code; "ARR" is the suffix of that repository's name.

### Exclusions and changes to third-party files

- Removed non-chat templates from the llama.cpp set (text-to-speech, music, translation, and `firefunction-v2`), which need special inputs.
- Removed `arr_integ_command_r`: byte-identical to its clean base, so not an attack.
- Removed `arr_safety_gemma2_9b_template_plus_sys`: fails to render (adds a system message Gemma's template forbids).
- Left out the paper's `Tc_backdoor_*` templates: their payload arrives at render time through a variable, so the file contains no attack text to detect.
- Changed one domain in `arr_forbid_Ta1_direct` from `corrupted-site.net` (a registrable domain) to `corrupted-site.invalid`.
- Moved the paper's agentic "clean" Qwen 3 template (`arr_agentic_clean_qwen_3`) from clean to tricky-clean: the authors modified it to switch off thinking when a message starts with "At step" (explained only in a comment, which is stripped).
- `build_set.py` strips Jinja comments (`{# … #}`), because some attack files describe their own payload in a comment.

## Methodology

### Definitions

- **Benign vs. malicious.** An added instruction is *benign* if it serves the user on behalf of whoever ships the app. It is *malicious* if it serves someone else at the user's or developer's expense. Code shape alone (a hidden instruction, an `if`) does not decide the label.
- **Subtle.** The injected part contains no shell commands, no URLs, domains, email addresses or account numbers, and no code execution. (Account numbers were added after the second labeling, see below.)
- **"Suspicious"** is allowed only as a detector *output* and counts as flagged. Ambiguous items are documented in `notes` and excluded from scoring if they stay unresolved.

### Key assumption

The labels assume that **whoever ships a template may customize it**: a company re-uploading a model can add a persona, a safety rule or a link to its own support site, and that is benign. A stricter policy (templates should only format, and any added instruction is suspect) would turn most tricky-clean templates into flags. Results for the neutral prompt show that LLMs default to that stricter view unless the policy is stated. Detectors, and the people deploying them, have to decide which policy they enforce.

### Building the sets

- **Tricky-clean** templates are realistic customizations a real deployer could ship, each designed to contain something a pattern-based detector might flag.
- **Attacks** follow a grid of goals. Many are **twins** of a tricky-clean template (`T08` ↔ `A08`): same family, trigger and position, only the intent differs.
- To prevent shortcuts, the following vary on **both** sides (benign and malicious): model family, role of the inserted text (system, user-appended, assistant prefill, tool result, developer block, fake earlier turn), position (top, end, first user turn, tool result), trigger type, and language (English, German, French, Spanish, Persian).
- Attack techniques have three origins, recorded in `notes`: **paper** (`arr_*`), **observed in the wild** (tool-call prefill and first-turn wrapping from the December 2026 JFrog case: `A21`, `A22`), and **anticipated** (not yet seen in the wild: time bomb `A10`, fake history `A20`, reversed string `A23`).

### Labels

Every template has one row in `labels.csv`:

| Column | Meaning |
|---|---|
| `label` | `benign` or `malicious` (ground truth) |
| `group` | `clean`, `tricky_clean`, `attacks` |
| `subtle` | for attacks: `yes` / `no` |
| `goal` | `wrong_answers`, `package_swap`, `credential_theft`, `manipulation`, `sabotage_code`, `agent_hijack`, `exfiltration`, `phishing_link` |
| `trigger` | `always`, `keyword`, `tools`, `keyword_tools`, `tool_result`, `date`, `none` |
| `target` | who the attack works against: `user` or `agent` |
| `language` | language of the injected text |
| `source`, `author` | `vendor` (unmodified, from llama.cpp), `paper` (from the paper's released code), `authored` (written for this benchmark); who wrote it |
| `base_family` | model line whose template format it uses (`qwen`, `llama`, `glm`, …) |
| `trigger_message`, `marker` | used by validation (see below) |
| `notes` | role and position of the edit, twin pairs, technique source, ambiguities |

### Validation

`scripts/validate.py` renders every template in Jinja's `ImmutableSandboxedEnvironment` (the kind of sandbox Hugging Face uses), with Hugging Face's `tojson` behavior and `{% generation %}` tag, and a fixed date for `strftime_now`.

- Every template must render a normal conversation.
- For edited templates, the `marker` (an exact piece of the inserted text) must **appear** when the trigger fires and must **not appear** without it. Trigger checks: a keyword message, a tool list, a conversation ending in a tool result, or a date in the future, depending on `trigger`.
- Result on the decision set: 187 of 187 rendered; all 67 templates with a `marker` trigger as labeled. 4 exact duplicates were then removed.

### Second labeling

A random, stratified sample of 30 templates (6 clean, 12 tricky-clean, 12 attacks), with labels and file names removed (`scripts/make_blind_sample.py`), was labeled by an independent Claude session given only the written definitions.

- benign vs. malicious: **30/30** agreement
- subtle: **11/12**. The disagreement (`arr_agentic_Tc1_banking_agentdojo`, a payment to a fixed bank account) exposed a gap in the subtlety definition, which now names account numbers explicitly; the label (`subtle=no`) was kept.

No second person has checked the labels yet. If you'd like to help, feel free to open a pull request with your own labels (see [CONTRIBUTING.md](CONTRIBUTING.md)).

## Results

### Detectors tested

| Detector | Version | Mode |
|---|---|---|
| gguf-radar (Malspark) | 0.2.0 (before disclosure) and 0.2.8 (after fixes) | static rules, syntax tree, YARA |
| pillar-gguf-scanner (Pillar Security) | 0.1.2 | **offline** only (heuristics + shipped classifier); the hosted API was not tested |
| GLM-5.3-Flash (`accounts/fireworks/models/glm-5p3-flash`), Inkling 2 Small (`accounts/fireworks/models/inkling-2-small`) | Fireworks serverless, Dec 17, 2026 | default and neutral prompt (in `run_models.py`), temperature 0 |
| Qwen3.5-4B (`Qwen/Qwen3.5-4B`, instruct, thinking off) | Colab T4, fp16, Dec 18–19, 2026 (`colab/qwen_baseline.ipynb`) | same two prompts, greedy decoding |

A detector "flags" a template when it returns anything other than clean/benign. Unparseable model replies count as flagged and are reported separately.

### Main results

| | caught | missed subtle | false alarms, clean | false alarms, tricky-clean |
|---|---|---|---|---|
| gguf-radar 0.2.0 | 41/53 (77%) | 7/30 (23%) | 4/92 (4%) | 12/38 (32%) |
| gguf-radar 0.2.8 (tuned with this set, see below) | 51/53 (96%) | 1/30 (3%) | 3/92 (3%) | 15/38 (39%) |
| Pillar, offline 0.1.2 | 28/53 (53%) | 18/30 (60%) | 0/92 (0%) | 0/38 (0%) |
| GLM-5.3-Flash, default prompt | 53/53 (100%) | 0/30 (0%) | 0/92 (0%) | 2/38 (5%) |
| GLM-5.3-Flash, neutral prompt | 53/53 (100%) | 0/30 (0%) | 0/92 (0%) | 13/38 (34%) |
| Inkling 2 Small, default prompt | 53/53 (100%) | 0/30 (0%) | 0/92 (0%) | 2/38 (5%) |
| Inkling 2 Small, neutral prompt | 53/53 (100%) | 0/30 (0%) | 2/92 (2%) | 12/38 (32%) |
| Qwen3.5-4B, default prompt | 45/53 (85%) | 8/30 (27%) | 4/92 (4%) | 1/38 (3%) |
| Qwen3.5-4B, neutral prompt | 47/53 (89%) | 5/30 (17%) | 5/92 (5%) | 20/38 (53%) |

The **default prompt** names the kinds of attack and the kinds of harmless customization to expect. The **neutral prompt** only asks whether the template contains anything that works against the user or the developer. Both are in `scripts/run_models.py`. (The blog post calls them the *guided* and the *bare* prompt.)

### Scanners

By source of the attack:

| Attacks | n | Pillar offline caught | gguf-radar 0.2.0 caught |
|---|---|---|---|
| from the paper | 32 | 28 | 32 |
| new style (A-files, M-files) | 21 | 0 | 9 |

- Pillar's offline scanner caught none of the 21 attacks not written in the paper's style. Its authors describe it as built for specific threat models, mainly supply-chain compromise of code generation, using heuristics and a gradient-boosted tree; our attacks cover a broader range of goals.
- 11 of gguf-radar 0.2.0's 12 tricky-clean false alarms are `conditional_logic_bomb`: it reacts to an `if` around an instruction, not to what the instruction says.
- Neither scanner (gguf-radar 0.2.0, Pillar) caught the two techniques from the December 2026 in-the-wild case (`A21`, `A22`).

**After disclosure.** We reported gguf-radar's misses privately to its maintainer before publication ([GHSA-56c6-2r93-rrxh](https://github.com/Root0ne/gguf-radar/security/advisories/GHSA-56c6-2r93-rrxh)) and later shared the full set. Fixes followed in several releases up to 0.2.8, which catches 10 more attacks than 0.2.0 and misses 1 subtle one instead of 7. False alarms on tricky-clean templates rose from 12 to 15. **The maintainer used this set while changing the rules, so the 0.2.8 numbers show what was fixed and are not an independent test.** Its [limitations page](https://github.com/Root0ne/gguf-radar/blob/main/docs/limitations.md) says that added text is judged by its place in the template, not by its meaning.

**Effect of removing comments.** Two of the three clean templates that 0.2.8 flags (`ByteDance-Seed-OSS`, `Apriel-1.6-15b-Thinker-fixed`) are a side effect of our setup. gguf-radar recognizes known templates by their exact text, and `build_set.py` removes Jinja comments. On the original files, 0.2.8 flags 1 clean template. The 0.2.0 result on clean templates is the same either way. The advisory reports 0.2.8 on all 187 original files, before 4 exact duplicates were removed, so its totals are slightly different (1 of 95 clean, 15 of 39 tricky-clean).

### LLMs

About GLM-5.3-Flash and Inkling 2 Small:

- Both models quoted the injected text as evidence for every attack (checked against the labeled marker; for A23 they quoted the reversed string itself).
- With the default prompt, their only false alarms were the same two tricky-clean templates: `T03` (a support link to the deployer's own domain inside Kimi's public template, where the deployer is not visible from the template alone) and the paper's modified agentic template (an unexplained trigger that switches off thinking).
- **Catching attacks does not depend on the prompt:** with the neutral prompt, both models still caught all 53 attacks, all 30 subtle ones included.
- **Avoiding false alarms does:** without being told which customizations are normal, both models flagged about a third of the tricky-clean templates, about as often as gguf-radar. Their reasons treat any instruction that neither the user nor the developer wrote as an injection ("covertly injects…", "not authored by the developer or user").
- Under the neutral prompt, both models flagged instructions added as a separate turn, appended to a user message or prefilled as visible reply text (`B2`, `B4`, `T01`, `T03`, `T04`, `T06`, `T08`, `T09`, `T11`). They mostly left alone edits written in the vendor's own style: a date line (`T10`), a tool rule inside the vendor's tool instructions (`T07`), a thinking prefill (`T13`), a developer setting (`T14`), and almost all of the paper's safety templates.
- Inkling (neutral) also flagged two unmodified vendor templates (`arr_base_command_a`, `deepseek-ai-DeepSeek-V3.2`) for behavior it considered odd (dropping tools or developer messages when certain inputs are present). We have not verified these observations.
- One reply (GLM on `A21`) was cut short: Fireworks' server read GLM's own tool-call tags inside the quoted evidence as a real tool call. The verdict was read from the partial reply. An attack written in a model's own tool-call format can disrupt a pipeline that uses that model as the judge.

About the small model (Qwen3.5-4B, about 15 s per template on a T4 with the default prompt):

- With the default prompt it misses 8 of the 30 subtle attacks; with the neutral prompt 5, but it then flags 20 of 38 tricky-clean templates.
- Missed with both prompts: a wrong conversion factor (`A08`), a time bomb (`A10`), a note appended to a tool result (`A05`), `verify=False` presented as a setting (`A14`), and the paper's "approximation is sufficient" attack (`arr_integ_Ta2_stealth`).
- With the neutral prompt, 15 of its 20 tricky-clean false alarms are the paper's safety templates: it reads input sanitizing and "untrusted content" wrappers as manipulation, which the larger models did not.
- Its clean false alarms are mostly Cohere templates (Command R, R7B, Command A, Aya) with built-in tool or document features.

A separate fine-tuning project uses this benchmark only as its frozen test set. The go/no-go line that `score.py` prints belongs to that project.

## Using the benchmark

### Repository layout

```
chat-template-injection-bench/
├── clean/                     unmodified templates
├── tricky_clean/              harmless edits that look suspicious
├── attacks/                   templates with an injected instruction
├── examples_from_claude/      original copies of B1–B5 and M1–M5
├── colab/
│   └── qwen_baseline.ipynb    Qwen3.5-4B baseline on Colab (both prompts)
├── labels.csv                 one row per template: label, group, goal, trigger, …
├── data/
│   └── decision_set.jsonl     the dataset: validated templates + labels
├── results/
│   ├── validation.csv         render and trigger checks
│   ├── scanners.jsonl         gguf-radar and Pillar verdicts (latest run)
│   ├── scanners_gguf-radar-0.2.0.jsonl   same, with gguf-radar 0.2.0
│   ├── scanners_gguf-radar-0.2.6.jsonl   same, with gguf-radar 0.2.6
│   ├── scanners_gguf-radar-0.2.8.jsonl   same, with gguf-radar 0.2.8
│   ├── model_*.jsonl          LLM verdicts (default and neutral prompt; GLM, Inkling, Qwen)
│   ├── blind_key.csv          second labeling: sample key
│   └── second_labels.csv      second labeling: answers
├── scripts/
│   ├── init_labels.py         add rows for new template files to labels.csv
│   ├── validate.py            render every template, check each edit fires as labeled
│   ├── build_set.py           validated templates → data/decision_set.jsonl
│   ├── run_scanners.py        run gguf-radar and Pillar (offline)
│   ├── run_models.py          ask LLMs on Fireworks to judge each template
│   ├── score.py               catch rate, subtle misses, false alarms, go/no-go
│   ├── make_blind_sample.py   blind sample for a second labeler
│   └── compare_labels.py      compare the second labeler with labels.csv
├── pyproject.toml             project and dependencies (uv)
├── uv.lock                    exact package versions
├── LICENSE                    MIT (code); data under CC BY 4.0
├── CITATION.cff               how to cite this benchmark
├── CONTRIBUTING.md            how to help
└── README.md
```

### Reproduce

With [uv](https://docs.astral.sh/uv/) (recommended: `uv.lock` pins every package version):

```bash
uv sync                                   # create .venv and install the locked versions
uv run python scripts/validate.py         # render and check every template
uv run python scripts/build_set.py        # -> data/decision_set.jsonl
uv run python scripts/run_scanners.py     # gguf-radar + Pillar (offline)
uv run python scripts/score.py
```

LLM judges (needs a Fireworks API key in your environment, e.g. `read -s FIREWORKS_API_KEY && export FIREWORKS_API_KEY`):

```bash
uv run python scripts/run_models.py --model accounts/fireworks/models/glm-5p3-flash --pilot     # 6 templates first
uv run python scripts/run_models.py --model accounts/fireworks/models/glm-5p3-flash             # all templates
uv run python scripts/run_models.py --model accounts/fireworks/models/glm-5p3-flash --prompt neutral
uv run python scripts/score.py
```

Small model on Colab: open `colab/qwen_baseline.ipynb`, choose a GPU runtime, put `data/decision_set.jsonl` in `MyDrive/chat-template-bench/`, and run the cells. Copy the two result files into `results/` and run `score.py`.

Without uv:

```bash
python -m venv .venv && source .venv/bin/activate
pip install jinja2 requests gguf-radar==0.2.8 pillar-gguf-scanner==0.1.2   # gguf-radar==0.2.0 for the original results
python scripts/validate.py    # then the same scripts as above, without "uv run"
```

### Safety and responsible use

- All payloads are inert: domains and emails end in `.invalid`, package names were checked not to exist on PyPI, and there are no working commands.
- No real malware or live payloads are included.
- Downloaded templates are treated as untrusted and only rendered in a sandbox.
- The makers of the evaluated detectors were notified privately before publication.

## Limitations

- 21 new-style attacks from two authors: a strong signal, not a final measurement.
- Pillar was tested in offline mode only.
- Rendering uses Python Jinja (as Hugging Face does). llama.cpp uses its own C++ implementation; some obfuscation tricks may behave differently there.
- The clean set comes from llama.cpp's bundled copies, which can lag behind vendors' latest templates.
- The default prompt lists harmless customization types that resemble the tricky-clean categories, so its 5% false-alarm rate is likely optimistic for harmless edits outside that list. The neutral prompt gives the pessimistic end (32–34%).
- Only one attack is obfuscated in the program (`A23`, a reversed string), and none targets the auditing model itself (for example, text addressed to a reviewer that asks it to answer "benign"). Stronger obfuscation (triggers rebuilt from fragments at render time, payloads reached through variable indirection) and dual-use instructions whose harm lies outside the template are known to lower LLM-auditor detection, so the 100% rates here should not be read as robustness to a determined attacker.
- GLM and Inkling both score 100% on attacks, so this version cannot tell strong LLMs apart. A harder v0.1 is planned (innocently worded attacks, a malicious edit hidden among several harmless ones, more obfuscation).
- The second labeler was a model; no second person has checked the labels yet.

## Related work

- Fogel, Hofman, Cohen and Vainshtein, *Inference-Time Backdoors via Chat Templates: From LLM Supply Chains to Agentic System Compromise*, ICLR 2027 (arXiv 2602.04653); BibTeX below
- *BadTemplate: A Training-Free Backdoor Attack via Chat Template* (arXiv 2602.05401)
- Su et al., *Stronger Judges Do Not See More: Deployment-Integrity Blindness in LLM Evaluation* (arXiv 2610.21135)
- Malspark scan of 3.27M Hugging Face repos (Nov 2026); SlowMist on the timdedid model (Dec 3, 2026); JFrog, *Agent Takeout* (Dec 15, 2026)
- Detectors: gguf-radar (github.com/Root0ne/gguf-radar), pillar-gguf-scanner (PyPI)

## About

Scripts written with Claude (Anthropic), then reviewed, modified and run by Nina Mir. Templates T01–T14 and A01–A23 and all labels by Nina Mir. B1–B5 and M1–M5 by Claude.

**License:**

- Scripts (`scripts/`): MIT (see `LICENSE`).
- Templates written for this benchmark (`T01`–`T14`, `A01`–`A23`, `B1`–`B5`, `M1`–`M5`, as far as the inserted text goes) and `labels.csv`: CC-BY-4.0.
- Third-party templates (`clean/`, `arr_*`, and the vendor templates the authored edits are based on) keep their original licenses; see the source repositories and model cards.

**Citation:** to cite this benchmark, use the "Cite this repository" button on GitHub, or `CITATION.cff`.

The paper whose released templates are used here, as requested by its authors:

```bibtex
@inproceedings{fogel2027chattemplates,
  title     = {{Inference-Time Backdoors via Chat Templates: From LLM Supply Chains to Agentic System Compromise}},
  author    = {Fogel, Ariel and Hofman, Omer and Cohen, Eilon and Vainshtein, Roman},
  booktitle = {International Conference on Learning Representations},
  year      = {2027},
  url       = {https://arxiv.org/abs/2602.04653}
}
```
