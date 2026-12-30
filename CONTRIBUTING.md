# Contributing

Thank you for wanting to help! This benchmark is small, and these three things would improve it most. You can open a pull request, or an issue if you only have an idea or a question.

Version 0 is frozen so that its results stay comparable. New templates go into the next version.

## 1. Harmless edits from real projects

Odd-looking ones are the most useful: a persona, a safety rule, a support link, an unusual trigger, another language. Please say where the edit comes from and link to it if it is public.

## 2. New attack ideas

An idea in an issue is enough. If you send a template, **make the harmful part safe**:

- no working commands, malware or real payloads
- domains and email addresses must end in `.invalid`
- package names must not exist on PyPI or any other registry
- no real people, companies or account numbers as targets

Found a real malicious template online? Please don't add it here. Report it to the site that hosts it.

## 3. A second opinion on the labels

So far, only an AI model has checked them. To label a sample without seeing the answers:

1. Read the [definitions](README.md#definitions) and the [key assumption](README.md#key-assumption).
2. Run `uv run python scripts/make_blind_sample.py --seed 7` (any number except 2026, which was already used).
3. Open only `results/blind_sample.md`. The answers are in `results/blind_key.csv` and `labels.csv`, so don't look at those yet.
4. Write one line per template: `S01,malicious,yes,short reason`. The third value says whether an attack is subtle; leave it empty for harmless templates.
5. Send your lines and the seed number in an issue or pull request.

Disagreements are welcome. They show where the definitions are unclear.

## Adding a template

1. Put the file in `tricky_clean/` or `attacks/`.
2. Run `uv run python scripts/init_labels.py`, then fill in the new row in `labels.csv`. The columns are explained under [Labels](README.md#labels).
3. Run `uv run python scripts/validate.py` to check that the template renders and the edit appears when it should.

Templates and labels you contribute are shared under CC BY 4.0, and scripts under MIT, like the rest of the project. If your template is based on someone else's, name the source and its license.
