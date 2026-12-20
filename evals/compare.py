#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Side-by-side report of a Pasban eval run, for human review.

    python3 compare.py --without <run>/without --with <run>/with > results/<date>.md
"""
import argparse
import os

from check import HERE, P, check_case, is_free_form, load_cases

LABELS = {"without": "بدون پاسبان", "with": "با پاسبان"}


def fa(n):
    return P.fa_digits(str(n))


def read(folder, case):
    path = os.path.join(folder, case["id"] + ".txt")
    return open(path, encoding="utf-8").read().strip() if os.path.isfile(path) else None


def cell(text):
    return "<br>".join(l.strip().replace("|", "\\|") for l in text.splitlines() if l.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=os.path.join(HERE, "cases.jsonl"))
    ap.add_argument("--without", required=True, help="outputs of the baseline agent")
    ap.add_argument("--with", dest="with_", required=True, help="outputs of the agent with Pasban")
    ap.add_argument("--note", default="", help="one line about the run: date, Pasban version, agent")
    args = ap.parse_args()
    cfg, glossary, masker = P.Config(), P.load_glossary(), P.Masker()
    folders = {"without": args.without, "with": args.with_}
    passed, ran, warns = ({k: 0 for k in folders} for _ in range(3))
    body = []
    for n, c in enumerate(load_cases(args.cases), 1):
        texts = {k: read(folder, c) for k, folder in folders.items()}
        body.append(f"### {fa(n)}. {c['id']} · {c['skill']}\n")
        body.append(f"**درخواست:** {c['prompt']}\n")
        body.append(f"**معیار انسانی:** {c['rubric']}\n")
        if is_free_form(c):
            body.append("بررسی خودکار ندارد؛ فقط معیار انسانی.\n")
            for k, label in LABELS.items():
                quoted = "\n".join("> " + l for l in texts[k].splitlines()) if texts[k] else "اجرا نشده"
                body.append(f"**{label}**\n\n{quoted}\n")
            continue
        verdicts = {}
        for k in folders:
            if texts[k] is None:
                verdicts[k] = "اجرا نشده"
                continue
            problems, warn = check_case(c, texts[k], cfg, glossary, masker)
            ran[k] += 1
            warns[k] += warn
            passed[k] += not problems
            verdicts[k] = ("رد: " + "؛ ".join(problems)) if problems else "قبول"
            if warn:
                verdicts[k] += f"؛ {fa(warn)} هشدار لینتر"
        body.append(f"| | {LABELS['without']} | {LABELS['with']} |\n|---|---|---|")
        body.append("| متن | " + " | ".join(cell(texts[k] or "") for k in folders) + " |")
        body.append("| بررسی خودکار | " + " | ".join(fa(verdicts[k]).replace("|", "/") for k in folders) + " |\n")
    print("# مقایسهٔ خروجی ایجنت، بدون پاسبان و با پاسبان\n")
    if args.note:
        print(f"> {args.note}\n")
    print("## خلاصه\n")
    print(f"| | {LABELS['without']} | {LABELS['with']} |\n|---|---|---|")
    print("| قبول در بررسی خودکار | " + " | ".join(f"{fa(passed[k])} از {fa(ran[k])}" for k in folders) + " |")
    print("| هشدار لینتر | " + " | ".join(fa(warns[k]) for k in folders) + " |\n")
    print("بررسی خودکار یعنی: واژهٔ ممنوع ندارد، واژهٔ لازم را دارد، از سقف طول نگذشته و خطای مکانیکی ندارد. "
          "لحن، صداقت و مفید بودن را فقط معیار انسانی می‌سنجد.\n")
    print("## سناریوها\n")
    print("\n".join(body))


if __name__ == "__main__":
    main()
