# Pasban: notes for agents working on this repo

Pasban (پاسبان) is a set of Agent Skills for Persian (Farsi) UX writing. Each skill is a folder in `skills/` with a `SKILL.md`. `skills/persian-ux-writing/` is the hub: shared references and the linter live there, and other skills link to it with `../persian-ux-writing/...`.

## Project state & collaboration
- The maintainer keeps private project notes (status, decisions, roadmap) in `../STATUS.md`, outside this repo. Read it first if it exists; never copy it into the repo.
- Niloofar Haghighat is a senior UX writing and content systems specialist. Do not explain UX writing basics; keep technical explanations in plain, concise Persian without unnecessary jargon.
- Do not overclaim eval results. The 2026-12-17 run is directional only (see `evals/results/2026-12-17.md`).
- After major milestones or resolved decisions, update `../STATUS.md` (if present) and commit repo changes cleanly.

## Commands
- Linter tests: `python3 skills/persian-ux-writing/scripts/test_pasban.py`
- Lint a string: `python3 skills/persian-ux-writing/scripts/pasban.py lint --text "…" --component button`
- List rules: `python3 skills/persian-ux-writing/scripts/pasban.py rules`
- Eval task files: `python3 evals/prepare.py --run-dir <folder outside this repo>` (add `--no-linter` when the agents cannot execute commands)
- Eval checks: `python3 evals/check.py --outputs <run>/with`
- Eval report: `python3 evals/compare.py --without <run>/without --with <run>/with > evals/results/<date>.md`
- Fresh eval cases (not yet run): add `--cases evals/cases-fresh.jsonl` to the three eval commands
- Audit report to PDF: `python3 skills/audit-strings/scripts/report_pdf.py <report.md>`

## Evals
- Give each task file to a fresh agent. Agents write their own output files; never retype an output, because ZWNJ and digits must stay byte-exact.
- The baseline agent must not see this file. Subagents spawned from a session that has loaded it inherit these conventions, and background subagents cannot run the linter unless `python3` is pre-approved. When either happens, record it in the results file.
- New eval cases must not reuse example strings from the skills, or the run with Pasban passes by copying.

## Conventions
- Knowledge (rules, examples, glossary) is written in Persian; operational instructions for the agent in English.
- Every example string sits between backticks or in a table cell, so punctuation outside it is not part of the example.
- No emoji in files. No em dash in Persian text.
- Persian prose follows Pasban's own rules: «هٔ» for ezafe after silent «ه», ZWNJ, Persian digits, «٬» for thousands, «» quotes.
- `SKILL.md` stays under 500 lines; descriptions are third person and say what the skill does and when to use it.
- No content specific to a former employer or a client (brand voice, service names, internal components, audit findings).
- Client files and audit reports live outside this repo. Never copy client strings into the repo; when a real string motivates a linter fix, write a generic regression example instead.
- Business material (prices, case studies, drafts) is private and lives outside this repo. Keep prices out of this repo.
- When a linter rule changes, add a regression test from a real example, and run the linter on the repo's own Markdown to catch false positives.
