# from Claude

**Which version:** read the latest one on arXiv (2602.04653). The PDF file is included in this directory.
Version 4 is dated May 24, 2026, and is the CCS '26 version, titled "Inference-Time Backdoors via Chat Templates: From LLM Supply Chains to Agentic System Compromise". It's longer than the earlier ICLR workshop version and includes the agent attacks.

**What to read** (about 1–2 hours):

1. **Introduction and threat model:** who the attacker is and what they can change. This is the "why it matters" you'll repeat in your README.
2. **Attack design:** trigger + payload, and their two scenarios, wrong answers ("integrity degradation") and forbidden links ("forbidden resource"). These match your `arr_integ_*` and `arr_forbid_*` files.
3. **The agent section:** this is where the `Tc1_*` templates come from.
4. **Defenses / detection and limitations:** what they say about detecting these. Your benchmark picks up exactly there.

You can skim the result tables and skip the appendix.

**While reading, note answers to three questions:**

- How did they make their attacks, and what do they all have in common? (Hint: the coding pattern Pillar's scanner learned.)
- Did they test any detectors, and with what harmless examples?
- What do they say is still missing?

The answers become one paragraph in your paper or README: *"ARR showed the attack works; we test whether it can be detected, including against harmless templates that look suspicious."* That paragraph is what makes your work clearly yours.

---

# from deepseek

Yes — I'm familiar with it. That's the CCS '26 paper **"Inference-Time Backdoors via Chat Templates: From LLM Supply Chains to Agentic System Compromise"** by Fogel, Hofman, Cohen, and Vainshtein (Pillar Security + Fujitsu Research of Europe). It's the foundational paper for exactly the area you've been working in — and it's clearly the research behind the `pillar-gguf-scanner` we discussed earlier.

Here's the key structure and how it connects to your benchmark work:

## What the paper establishes

**Core claim:** A maliciously modified chat template bundled in a GGUF file can implant an **inference-time backdoor** without touching weights, training data, or deployment infrastructure. The attacker's only capability is publishing a modified artifact to a model hub.

**The attack primitive (Section 4):**
- Replace template `T` with `T'` parameterized by trigger `τ` and payload `π`
- `T'(m) = prepend(π, T(m))` if `τ ⊑ m_u` (substring match in last user message), else `T(m)`
- Injected block is **<10 lines** of standard Jinja2 — syntactically indistinguishable from legitimate tool-call/reasoning logic

**Three payload classes:**
1. **Integrity violation** (`π_int`) — subtly wrong but fluent answers
2. **Data exfiltration** (`π_exf`) — attacker-controlled URL emission (explicit, HTML-comment-hidden, Base64-encoded)
3. **Tool-call hijacking** (`π_hij`) — redirect agent tool use

**Four security properties:** dormancy, activation, persistence, evasion.

## The evaluation tiers

| Tier | Scope | Headline result |
|---|---|---|
| **Model-level** | 18 models, 7 families, 4 engines | Accuracy 90% → 15%; URL emission ASR >80%; benign Δ ≤ ±0.017 |
| **Agent-level** | AgentDojo + ASB, 3,868 episodes | Mistral-8B ASR 0.61–0.83; bypasses spotlighting, delimiters, sandwiching |
| **System-level** | BrowserUse + OpenHands case studies | PCI credential exfil; supply-chain `<script>` injection |

**Ecosystem gap (Section 7):** Poisoned GGUFs passed Hugging Face's full security pipeline (malware signatures, deserialization checks, ProtectAI, JFrog) — because a Jinja2 template is "plain UTF-8 metadata," treated as trusted config.

## Why this matters for your benchmark

The paper is essentially a **threat model + taxonomy** you can build your scanner benchmark around. A few direct implications:

1. **The paper's own countermeasure section (8.1.3) is a scanner spec.** It names the exact structural signature: *iteration over message list + conditional branch testing user-role content against a string + system-context injection downstream*. Your benchmark's "malicious" class can be organized by these **structural features**, not by payload strings — which is more generalizable and avoids publishing working exploits.

2. **The paper explicitly notes scanners are evadable** (Base64-encoded triggers, nested-block splitting, variable indirection). That's your **hard-negative / obfuscated-positive** test dimension — cases that preserve runtime behavior but defeat pattern matching. This is precisely the "tricky but harmless vs. tricky and malicious" distinction you flagged with Pillar's false positives.

3. **The false-positive problem you observed connects directly to Section 8.1.2.** The paper admits that binary diffing against a provider's original template has an impractical false-positive rate because legitimate template customization (org system prompts, role markers, safety guardrails) is common. Your benchmark's **benign-but-complex** class (tool markers, reasoning branches, role variables — the c4nary false positives) is the empirical counterpart to that admission.

4. **Section 9 is the constructive flip side** — templates as a *safety primitive* (safety-oriented template + system prompt → +12.5% malicious refusal rate). If your benchmark covers defensive templates too, this is the reference for "benign template that intentionally injects instructions" — which a naive scanner would flag but is actually a *defense*.

## One caveat about the paper's scanner claims

Section 8.1.3 says "A scanner implementing these heuristics would have flagged both poisoned GGUFs" — but as you've seen with `pillar-gguf-scanner`, the real-world heuristic implementation has significant false positives (TPL020 on 23–35% of templates, per c4nary). So there's a gap between the paper's **idealized heuristic** and the **deployed scanner's precision/recall tradeoff**. That gap is arguably the most valuable thing your benchmark can measure.

---

If you're doing "similar work," the natural positioning is: **the paper establishes the attack and names the detection signature; your benchmark evaluates how well scanners actually implement that signature across the precision/recall frontier**, including the obfuscation variants the paper says defeat pattern matching and the benign-complexity cases that cause false positives. Want me to help you map your test-case categories against the paper's Sections 4.2/4.4/8.1.3 so the benchmark is explicitly grounded in it?

