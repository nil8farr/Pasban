#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Deterministic checks for Pasban eval outputs.

Save each output as outputs/<run>/<case-id>.txt with only the proposed strings,
one per line. Then:
    python3 check.py --outputs outputs/without
    python3 check.py --outputs outputs/with
Human rubric items (tone, truthfulness, usefulness) still need a person.
"""
import argparse
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "skills", "persian-ux-writing", "scripts"))
import pasban as P  # noqa: E402

CRITERIA = ("must_not_contain", "must_contain_any", "max_words", "max_sms_segments")


def load_cases(path):
    return [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]


def is_free_form(case):
    return not any(case.get(k) for k in CRITERIA)


def clean_lines(text):
    out = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:[-*•]|\d+[.)-]|[۰-۹]+[.)-])\s*", "", line).strip()
        line = line.strip("`")
        if line:
            out.append(line)
    return out


def check_case(case, text, cfg, glossary, masker):
    problems = []
    for bad in case.get("must_not_contain", []):
        if bad in text:
            problems.append(f"دارد: «{bad}»")
    anyof = case.get("must_contain_any")
    if anyof and not any(a in text for a in anyof):
        problems.append("هیچ‌کدام از این‌ها نیست: " + "، ".join(f"«{a}»" for a in anyof))
    lines = clean_lines(text)
    if case.get("max_words"):
        for ln in lines:
            if len(ln.split()) > case["max_words"]:
                problems.append(f"بیشتر از {case['max_words']} کلمه: «{ln}»")
    if case.get("max_sms_segments"):
        _, units, seg = P.sms_info(text.strip())
        if seg > case["max_sms_segments"]:
            problems.append(f"{seg} پیامک ({units} واحد)")
    auto = warn = 0
    rules = set()
    for ln in lines:
        r = P.lint_item(P.Item(ln, component=case.get("component", "")), cfg, glossary, masker)
        for f in r.findings:
            rules.add(f.rule)
            if f.level == "auto":
                auto += 1
            else:
                warn += 1
    if auto:
        problems.append(f"{auto} خطای مکانیکی ({'، '.join(sorted(rules))})")
    return problems, warn


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cases", default=os.path.join(HERE, "cases.jsonl"))
    ap.add_argument("--outputs", required=True, help="folder with <case-id>.txt files")
    args = ap.parse_args()
    cfg = P.Config()
    glossary = P.load_glossary()
    masker = P.Masker()
    cases = load_cases(args.cases)
    print("| سناریو | اسکیل | نتیجه | جزئیات |")
    print("|---|---|---|---|")
    passed = ran = 0
    for c in cases:
        path = os.path.join(args.outputs, c["id"] + ".txt")
        if not os.path.isfile(path):
            print(f"| {c['id']} | {c['skill']} | اجرا نشده | |")
            continue
        if is_free_form(c):
            print(f"| {c['id']} | {c['skill']} | فقط معیار انسانی | |")
            continue
        ran += 1
        text = open(path, encoding="utf-8").read()
        problems, warn = check_case(c, text, cfg, glossary, masker)
        note = "؛ ".join(problems) or ("بدون مشکل قطعی" + (f"؛ {warn} هشدار برای بررسی" if warn else ""))
        if not problems:
            passed += 1
        status = "قبول" if not problems else "رد"
        print(f"| {c['id']} | {c['skill']} | {status} | {note.replace('|', '/')} |")
    print(f"\nقبول در بررسی قطعی: {passed} از {ran} سناریوی اجراشده (کل سناریوها: {len(cases)}).")
    print("معیارهای انسانی هر سناریو در ستون rubric فایل cases.jsonl است.")


if __name__ == "__main__":
    main()
