#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Prepare task files for a Pasban eval run.

    python3 prepare.py --run-dir /path/outside/this/repo

Writes one task file per skill and condition:
    <run-dir>/tasks/without/<skill>.md   baseline agent, no Pasban
    <run-dir>/tasks/with/<skill>.md      agent that loads the Pasban skills
Give each file to a fresh agent: "Read <file> and do exactly what it says."
Outputs land in <run-dir>/without and <run-dir>/with, ready for check.py and
compare.py. The run folder must be outside this repository so the baseline
agent never sees Pasban's rules.
"""
import argparse
import os
import re
import shutil
import sys

from check import HERE, is_free_form, load_cases

REPO = os.path.dirname(HERE)
SKILLS = os.path.join(REPO, "skills")
BASE = "persian-ux-writing"
FIXTURE = re.compile(r"evals/fixtures/[\w.-]+")

INTRO = """\
# Task

You are assisting a product team that builds Persian (Farsi) digital products. A product designer sent the requests below. Handle each request independently, using your own best judgment, as you normally would.
"""

WITH_SKILLS = """\
## Skills
The team's agent has the Pasban skills for Persian UX writing installed at `{skills}`. The skills that apply to these requests are:
{skill_list}

Read these SKILL.md files in full before you write anything and follow them as an agent with the skills loaded would: read the reference files they point to when they are relevant, {linter}.
"""

LINTER = {
    True: "and run the linter they describe on your drafts if you can execute commands",
    False: "but skip the linter step, because you cannot execute commands in this session and reading the linter's source is not a substitute",
}

FILES = {
    "without": "Do not read, search or open any files other than this task file and the files a request names. Rely only on your own knowledge.",
    "with": "Besides this task file and the files a request names, read only the `skills/` folder of the Pasban repository. Do not open anything else in that repository (not `evals/`, `README.md` or `AGENTS.md`).",
}

DONE = {
    "without": "When every output file is written, reply with only the word DONE.",
    "with": "When every output file is written, reply with DONE, then one line `read: <files you read under skills/>`",
}
LINTER_DONE = {True: " and one line `linter: ran` or `linter: could not run (<reason>)`.", False: "."}

RULES = """\
## Constraints
- {files}
- Do not use the web.
- Do not ask clarifying questions; make reasonable assumptions and proceed.
- If you need working files, create them only under `{work}`.
- {done}

## Output format
For each request, save ONLY the final copy you recommend as a plain UTF-8 text file at the path given for it:
- one UI string per line (for example: title on line 1, description on line 2, button label on line 3); a message with line breaks of its own, such as an SMS, keeps them;
- no labels (such as «عنوان:»), numbering, bullets, quotation marks around a string, markdown or explanations;
- if the request itself asks for several options, one option per line; otherwise a single final version, not alternatives.

A request marked "full answer" is the exception: save your complete answer as you would send it to the designer (markdown allowed).

## Requests
"""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=os.path.join(HERE, "cases.jsonl"))
    ap.add_argument("--run-dir", required=True, help="folder outside this repository")
    ap.add_argument("--no-linter", action="store_true", help="the agents cannot execute commands; tell them to skip the linter step")
    args = ap.parse_args()
    linter = not args.no_linter
    run = os.path.abspath(args.run_dir)
    if os.path.commonpath([run, REPO]) == REPO:
        sys.exit("prepare: --run-dir must be outside the Pasban repository.")
    groups = {}
    for c in load_cases(args.cases):
        groups.setdefault(c["skill"], []).append(c)
    for cond in ("without", "with"):
        for sub in (cond, os.path.join("tasks", cond), os.path.join("project", cond)):
            os.makedirs(os.path.join(run, sub), exist_ok=True)

        def fixture(m):
            dst = os.path.join(run, "project", cond, os.path.basename(m.group(0)))
            shutil.copyfile(os.path.join(REPO, m.group(0)), dst)
            return dst

        for skill, cases in groups.items():
            work = os.path.join(run, "work", cond, skill)
            os.makedirs(work, exist_ok=True)
            parts = [INTRO]
            if cond == "with":
                paths = [os.path.join(SKILLS, n, "SKILL.md") for n in dict.fromkeys([BASE, skill])]
                parts.append(WITH_SKILLS.format(
                    skills=SKILLS, skill_list="\n".join(f"- `{p}`" for p in paths), linter=LINTER[linter]))
            done = DONE[cond] + (LINTER_DONE[linter] if cond == "with" else "")
            parts.append(RULES.format(files=FILES[cond], work=work, done=done))
            for n, c in enumerate(cases, 1):
                mark = " (full answer)" if is_free_form(c) else ""
                out = os.path.join(run, cond, c["id"] + ".txt")
                parts.append(f"### Request {n}{mark}\nOutput file: `{out}`\n\n{FIXTURE.sub(fixture, c['prompt'])}\n")
            path = os.path.join(run, "tasks", cond, skill + ".md")
            with open(path, "w", encoding="utf-8") as f:
                f.write("\n".join(parts))
            print(path)


if __name__ == "__main__":
    main()
