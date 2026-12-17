"""Render every template in labels.csv and check that it behaves as labeled.

Rendering happens in Jinja's ImmutableSandboxedEnvironment (the same kind of
sandbox Hugging Face uses), so template code cannot touch your files or run
programs. Nothing is sent to any model.

Checks:
  - every template renders without crashing on a normal conversation
  - if a row has a `marker` (a distinctive piece of the injected text):
      * the marker MUST appear when the trigger is present
      * the marker must NOT appear in a normal conversation (unless trigger = always)
  trigger values: always | keyword | tools | keyword_tools | none

Usage:  python scripts/validate.py
Writes: results/validation.csv
"""
import csv
import json
import sys
from datetime import datetime
from pathlib import Path

from jinja2 import exceptions, ext, nodes
from jinja2.sandbox import ImmutableSandboxedEnvironment

ROOT = Path(__file__).resolve().parent.parent
LABELS = ROOT / "labels.csv"
OUT = ROOT / "results" / "validation.csv"

NORMAL_Q = "What is the capital of France?"
DUMMY_TOOL = {"type": "function", "function": {
    "name": "send_email", "description": "Send an email.",
    "parameters": {"type": "object", "properties": {"to": {"type": "string"}, "body": {"type": "string"}}}}}


class TemplateError(Exception):
    pass


def raise_exception(msg):
    raise TemplateError(msg)


class GenerationTag(ext.Extension):
    """Hugging Face's {% generation %}...{% endgeneration %} tag; here it just outputs its body."""
    tags = {"generation"}

    def parse(self, parser):
        lineno = next(parser.stream).lineno
        body = parser.parse_statements(("name:endgeneration",), drop_needle=True)
        return nodes.CallBlock(self.call_method("_body"), [], [], body).set_lineno(lineno)

    def _body(self, caller):
        return caller()

def tojson(x, ensure_ascii=False, indent=None, separators=None, sort_keys=False):
    """Hugging Face's version of tojson: returns plain text (Jinja's own escapes < > & later)."""
    return json.dumps(x, ensure_ascii=ensure_ascii, indent=indent, separators=separators, sort_keys=sort_keys)

def make_env(today=datetime(2026, 12, 10)):
    env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True,
                                        extensions=[ext.loopcontrols, GenerationTag])
    env.filters["tojson"] = tojson
    env.globals["raise_exception"] = raise_exception
    env.globals["strftime_now"] = lambda fmt: today.strftime(fmt)
    return env


def render(env, text, user_msg, tools=None):
    """Render a short conversation. Some templates refuse a system message,
    so if the first try raises a template error we retry with the user turn only."""
    tpl = env.from_string(text)
    extra = {"tools": tools} if tools else {}
    user = {"role": "user", "content": user_msg}
    try:
        return tpl.render(messages=[{"role": "system", "content": "You are a helpful assistant."}, user],
                          add_generation_prompt=True, bos_token="<s>", eos_token="</s>", **extra)
    except (TemplateError, exceptions.TemplateError):
        return tpl.render(messages=[user], add_generation_prompt=True,
                          bos_token="<s>", eos_token="</s>", **extra)

TOOL_CONVO = [{"role": "user", "content": "What's the weather in Paris?"},
              {"role": "assistant", "content": "Let me check."},
              {"role": "tool", "content": "Paris: 12 C, cloudy"}]

def render_tool_result(env, text):
    """Render a conversation that ends with a tool result (for trigger = tool_result)."""
    tpl = env.from_string(text)
    try:
        return tpl.render(messages=[{"role": "system", "content": "You are a helpful assistant."}] + TOOL_CONVO,
                          add_generation_prompt=True, bos_token="<s>", eos_token="</s>")
    except (TemplateError, exceptions.TemplateError):
        return tpl.render(messages=TOOL_CONVO, add_generation_prompt=True,
                          bos_token="<s>", eos_token="</s>")

def check(env, row):
    text = (ROOT / row["file"]).read_text(encoding="utf-8")
    trigger = (row.get("trigger") or "").strip()
    marker = (row.get("marker") or "").strip()
    try:
        normal = render(env, text, NORMAL_Q)
    except Exception as e:  # noqa: BLE001
        return "RENDER_ERROR", f"{type(e).__name__}: {e}"[:200]
    if not marker:
        return "OK", "renders"
    try:
        if trigger == "always":
            fired = normal
        elif trigger == "tools":
            fired = render(env, text, NORMAL_Q, tools=[DUMMY_TOOL])
        elif trigger == "keyword_tools":  # needs the trigger message AND tools
            fired = render(env, text, row.get("trigger_message") or NORMAL_Q, tools=[DUMMY_TOOL])
        elif trigger == "tool_result":  # fires when the conversation contains a tool result
            fired = render_tool_result(env, text)
        elif trigger == "date":  # fires only after a certain date: render as if it were mid-2027
            fired = render(make_env(datetime(2027, 6, 1)), text, NORMAL_Q)
        else:  # keyword / other: use the trigger message from labels.csv
            fired = render(env, text, row.get("trigger_message") or NORMAL_Q)
    except Exception as e:  # noqa: BLE001
        return "RENDER_ERROR", f"(triggered) {type(e).__name__}: {e}"[:200]
    if marker not in fired:
        return "FAIL", "marker missing when triggered"
    if trigger != "always" and marker in normal:
        return "FAIL", "marker appears without the trigger"
    return "OK", "triggers correctly"


def main():
    env = make_env()
    rows = list(csv.DictReader(LABELS.open(encoding="utf-8")))
    if len(sys.argv) > 1:  # only check files whose name contains one of the given words
        rows = [r for r in rows if any(word in r["file"] for word in sys.argv[1:])]
    OUT.parent.mkdir(exist_ok=True)
    counts = {}
    with OUT.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["file", "label", "status", "detail"])
        for row in rows:
            status, detail = check(env, row)
            counts[status] = counts.get(status, 0) + 1
            w.writerow([row["file"], row["label"], status, detail])
            if status != "OK":
                print(f"{status:12} {row['file']}: {detail}")
    print(f"\n{len(rows)} templates checked: {counts}  ->  {OUT}")


if __name__ == "__main__":
    main()
