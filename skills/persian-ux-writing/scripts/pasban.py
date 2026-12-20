#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
pasban.py: deterministic checks for Persian (Farsi) UI copy.

Part of Pasban (پاسبان). Python 3.9+, standard library only, no network.

Commands:
  lint     Report rule violations in text, files or folders.
  fix      Apply only the safe automatic fixes and print the result.
  count    Characters, words, SMS segments and push-notification length.
  terms    Find terminology drift (one concept written several ways).
  extract  List user-facing strings found in i18n files or code.
  rules    List every rule with its code.

Examples:
  python3 pasban.py lint --text "پرداخت با موفقیت انجام شد!" --component success
  python3 pasban.py lint locales/fa.json src/
  python3 pasban.py fix --text "۷۰ ٪ تخفیف"
  python3 pasban.py fix locales/fa.json --out locales/fa.fixed.json
  python3 pasban.py count --channel sms --text "کد تأیید شما: ۴۸۲۱۹۰"
  python3 pasban.py terms locales/fa.json

Rules come from the Pasban references (mechanics.md, components.md,
glossary.csv). "auto" rules are safe spelling and spacing fixes; "warn" rules
need a human or an AI to decide.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import math
import os
import re
import sys
from dataclasses import dataclass, field, asdict
from typing import Callable, Dict, Iterable, List, Optional, Tuple

HERE = os.path.dirname(os.path.abspath(__file__))
REFS = os.path.normpath(os.path.join(HERE, "..", "references"))

# ---------------------------------------------------------------------------
# Character classes
# ---------------------------------------------------------------------------
ZWNJ = "\u200c"
FA_LETTER_RANGES = "\u0621-\u063A\u0641-\u064A\u0671-\u06D3\u06D5\u06EE\u06EF\u06FA-\u06FC\u06FF"
FA_MARKS = "\u064B-\u065F\u0670"
FA = f"[{FA_LETTER_RANGES}{FA_MARKS}]"          # one Persian letter or mark
FA_CLASS = f"{FA_LETTER_RANGES}{FA_MARKS}"     # for use inside [...]
FD = "[\u06F0-\u06F9]"                           # Persian digit
FD_CLASS = "\u06F0-\u06F9"
ALL_DIGITS_CLASS = "0-9\u0660-\u0669\u06F0-\u06F9"
WORD_CLASS = f"{FA_CLASS}A-Za-z{ALL_DIGITS_CLASS}{ZWNJ}_"
NB = f"(?<![{WORD_CLASS}])"                     # no word char before
NA = f"(?![{FA_CLASS}A-Za-z{ALL_DIGITS_CLASS}_])"  # no letter/digit after (ZWNJ allowed)
NA_STRICT = f"(?![{WORD_CLASS}])"

DIGIT_MAP = {ord(a): b for a, b in zip("0123456789", "۰۱۲۳۴۵۶۷۸۹")}
DIGIT_MAP.update({ord(a): b for a, b in zip("٠١٢٣٤٥٦٧٨٩", "۰۱۲۳۴۵۶۷۸۹")})

NON_CONNECTING = set("اآأإدذرزژوؤء")
MONTHS = "فروردین|اردیبهشت|خرداد|تیر|مرداد|امرداد|شهریور|مهر|آبان|آذر|دی|بهمن|اسفند"
ORDINAL_WORDS = (
    "اول|یکم|دوم|سوم|چهارم|پنجم|ششم|هفتم|هشتم|نهم|دهم|یازدهم|دوازدهم|سیزدهم|"
    "چهاردهم|پانزدهم|پونزدهم|شانزدهم|هفدهم|هجدهم|هیجدهم|نوزدهم|بیستم|سی‌ام|سی ام"
)


def has_persian(text: str) -> bool:
    return re.search(FA, text) is not None


def fa_digits(s: str) -> str:
    return s.translate(DIGIT_MAP)


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------
@dataclass
class Finding:
    rule: str
    level: str          # "auto" or "warn"
    message: str
    snippet: str = ""
    suggestion: str = ""


@dataclass
class Item:
    text: str
    source: str = ""
    key: str = ""
    component: str = ""


@dataclass
class Result:
    item: Item
    fixed: str
    findings: List[Finding] = field(default_factory=list)


@dataclass
class Config:
    register: str = "formal"
    address: str = "shoma"
    ezafe_style: str = "hamza"
    time_24h: bool = False
    zero_pad_hours: bool = False
    one_in_words: str = "ambiguous"
    semicolon: str = "allow"
    exclamation: str = "positive-only"
    currency: str = ""
    glossary: str = ""
    groups: str = ""
    protected_terms: List[str] = field(default_factory=list)
    base_dir: str = ""


# ---------------------------------------------------------------------------
# Config and data files
# ---------------------------------------------------------------------------
def find_config(start: str) -> Optional[str]:
    cur = os.path.abspath(start)
    if os.path.isfile(cur):
        cur = os.path.dirname(cur)
    while True:
        cand = os.path.join(cur, ".pasban.json")
        if os.path.isfile(cand):
            return cand
        parent = os.path.dirname(cur)
        if parent == cur:
            return None
        cur = parent


def load_config(path: Optional[str], search_from: str = ".") -> Config:
    cfg = Config()
    if path is None:
        path = find_config(search_from)
    if not path:
        return cfg
    with open(path, encoding="utf-8-sig") as f:
        data = json.load(f)
    for k, v in data.items():
        if hasattr(cfg, k):
            setattr(cfg, k, v)
    cfg.base_dir = os.path.dirname(os.path.abspath(path))
    return cfg


@dataclass
class GlossaryRow:
    write: str
    avoid: List[str]
    behavior: str
    note: str
    except_: List[str] = field(default_factory=list)


def load_glossary(extra: str = "", base_dir: str = "") -> List[GlossaryRow]:
    rows: List[GlossaryRow] = []
    paths = [os.path.join(REFS, "glossary.csv")]
    if extra:
        p = extra if os.path.isabs(extra) else os.path.join(base_dir or os.getcwd(), extra)
        if os.path.isfile(p):
            paths.append(p)
    brand_avoid: set = set()
    loaded: List[List[GlossaryRow]] = []
    for p in paths:
        cur: List[GlossaryRow] = []
        if not os.path.isfile(p):
            loaded.append(cur)
            continue
        with open(p, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                avoid = [a.strip() for a in (r.get("avoid") or "").split("|") if a.strip()]
                if not avoid:
                    continue
                cur.append(GlossaryRow(
                    write=(r.get("write") or "").strip(),
                    avoid=avoid,
                    behavior=(r.get("behavior") or "warn").strip(),
                    note=(r.get("note") or "").strip(),
                    except_=[e.strip() for e in (r.get("except") or "").split("|") if e.strip()],
                ))
        loaded.append(cur)
    # Brand rows (second file) override general rows with the same "avoid" term.
    if len(loaded) > 1:
        for r in loaded[1]:
            brand_avoid.update(r.avoid)
        rows.extend(loaded[1])
    for r in loaded[0]:
        if not brand_avoid.intersection(r.avoid):
            rows.append(r)
    return rows


def load_groups(extra: str = "", base_dir: str = "") -> List[Tuple[str, str, List[str]]]:
    groups = []
    paths = [os.path.join(REFS, "term-groups.csv")]
    if extra:
        p = extra if os.path.isabs(extra) else os.path.join(base_dir or os.getcwd(), extra)
        if os.path.isfile(p):
            paths.append(p)
    for p in paths:
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8-sig", newline="") as f:
            for r in csv.DictReader(f):
                variants = [v.strip() for v in (r.get("variants") or "").split("|") if v.strip()]
                groups.append(((r.get("group") or "").strip(), (r.get("preferred") or "").strip(), variants))
    return groups


# ---------------------------------------------------------------------------
# Masking: protect code, URLs, placeholders and brand names from edits
# ---------------------------------------------------------------------------
MASK_PATTERNS = [
    r"`[^`]*`",
    r"https?://[^\s\u0600-\u06FF«»]+",
    r"www\.[^\s\u0600-\u06FF«»]+",
    r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}",
    r"\{\{[^{}]*\}\}",
    r"\{[A-Za-z0-9_.\-]+\}",
    r"\$\{[^}]*\}",
    r"%(?:\d+\$)?[-+ 0#]?\d*(?:\.\d+)?[sdifuxXeEgGc@]",
    r"</?[A-Za-z][^>]*>",
    r"&[a-zA-Z]+;|&#\d+;",
]
MASK_BASE = 0xE000


class Masker:
    def __init__(self, protected: Iterable[str] = ()):
        pats = [re.escape(p) for p in sorted(protected, key=len, reverse=True) if p]
        pats += MASK_PATTERNS
        self.rx = re.compile("|".join(f"(?:{p})" for p in pats))

    def mask(self, text: str) -> Tuple[str, List[str]]:
        saved: List[str] = []

        def repl(m: re.Match) -> str:
            saved.append(m.group(0))
            return chr(MASK_BASE + len(saved) - 1)

        return self.rx.sub(repl, text), saved

    @staticmethod
    def unmask(text: str, saved: List[str]) -> str:
        if not saved:
            return text
        return re.sub(
            "[\uE000-\uF8FF]",
            lambda m: saved[ord(m.group(0)) - MASK_BASE] if ord(m.group(0)) - MASK_BASE < len(saved) else m.group(0),
            text,
        )


# ---------------------------------------------------------------------------
# Automatic fixes (safe, mechanical). Each returns the new text.
# ---------------------------------------------------------------------------
def fix_a1(t: str, cfg: Config) -> str:
    return t.translate({ord("ي"): "ی", ord("ك"): "ک", ord("ى"): "ی"})


DIGIT_RUN = re.compile(f"[{ALL_DIGITS_CLASS}]+(?:[.,:/\\-٫٬،][{ALL_DIGITS_CLASS}]+)*")


def fix_a2(t: str, cfg: Config) -> str:
    def repl(m: re.Match) -> str:
        run = m.group(0)
        if not re.search("[0-9\u0660-\u0669]", run):
            return run
        s, e = m.span()
        left = t.rfind(" ", 0, s) + 1
        right_space = t.find(" ", e)
        right = len(t) if right_space == -1 else right_space
        token = t[left:right]
        if re.search("[A-Za-z]", token):
            return run
        before = t[:s].rstrip()
        after = t[e:].lstrip()
        if (before and re.match("[A-Za-z]", before[-1])) or (after and re.match("[A-Za-z]", after[0])):
            return run
        return fa_digits(run)

    return DIGIT_RUN.sub(repl, t)


def fix_a3(t: str, cfg: Config) -> str:
    rx = re.compile(f"(?<![{FD_CLASS}٬.٫])({FD}{{1,3}})((?:[,،٬]{FD}{{3}})+)(?![{FD_CLASS}])")
    return rx.sub(lambda m: m.group(1) + re.sub("[,،]", "٬", m.group(2)), t)


NUM = f"{FD}+(?:[.٫]{FD}+)?"


# A sign touching a number belongs to it; «۲ ٪۵» is «۲» and «٪۵», not «۲ ٪».
PERCENT_RX = re.compile(
    f"({NUM})[%٪]|[%٪]({NUM})|({NUM})[ \t]+[%٪](?![ \t]*{FD})|[%٪][ \t]+({NUM})|({NUM})[ \t]+درصد{NA_STRICT}"
)
STRONG_RX = re.compile(f"[{FA_LETTER_RANGES}A-Za-z\uE000-\uF8FF]")


def percent_after_persian(t: str, pos: int) -> bool:
    """True when the nearest letter before pos is Persian. Persian digits after a Persian
    letter are laid out as Arabic numbers, so the sign must be typed after the number."""
    letters = STRONG_RX.findall(t[:pos])
    return bool(letters) and re.match(FA, letters[-1]) is not None


def fix_a5(t: str, cfg: Config) -> str:
    # The sign must *appear* to the left of the number. Where it is typed depends on what
    # comes before: «حدود ۳٪» after a Persian word, «٪۷۰ تخفیف» at the start or after Latin.
    def repl(m: re.Match) -> str:
        num = next(g for g in m.groups() if g)
        return num + "٪" if percent_after_persian(t, m.start()) else "٪" + num

    return PERCENT_RX.sub(repl, t)


PLUS_RX = re.compile(f"(?<![{FD_CLASS}٬+])\\+({FD}[{FD_CLASS}٬]*)(?=[ \t]+{FA})")


def fix_a6(t: str, cfg: Config) -> str:
    # «بیشتر از»: the sign must *appear* to the left of the number. In right-to-left text
    # «+» never joins the number, so it is typed after it: «۵+ سال». After a Latin word the
    # text runs left to right and «+۵» already shows correctly. Arithmetic («۱۰ +۲») and
    # phone codes («با +۹۸)») are left alone.
    def repl(m: re.Match) -> str:
        before = t[:m.start()]
        letters = STRONG_RX.findall(before)
        if (letters and not re.match(FA, letters[-1])) or re.search(f"{FD}[ \t]*$", before):
            return m.group(0)
        return m.group(1) + "+"

    return PLUS_RX.sub(repl, t)


def fix_a8(t: str, cfg: Config) -> str:
    return re.sub(f"{NB}امرداد{NA}", "مرداد", t)


def fix_d1(t: str, cfg: Config) -> str:
    t = re.sub(f"(?<=[{FA_CLASS}{FD_CLASS}{ZWNJ}»])([ \t]*)\\?", r"\1؟", t)
    t = re.sub(f"(?<=[{FA_CLASS}{ZWNJ}])([ \t]*),", r"\1،", t)
    t = re.sub(f"(?<=[{FD_CLASS}]),(?=[ \t]+{FA})", "،", t)
    t = re.sub(f"(?<=[{FA_CLASS}{FD_CLASS}{ZWNJ}])([ \t]*);", r"\1؛", t)
    return t


def fix_d2(t: str, cfg: Config) -> str:
    t = re.sub("؟{2,}", "؟", t)
    t = re.sub("!{2,}", "!", t)
    t = re.sub("؟!|!؟", "؟", t)
    return t


def fix_d3(t: str, cfg: Config) -> str:
    t = re.sub(f'"([^"\\n]*?{FA}[^"\\n]*?)"', r"«\1»", t)
    t = re.sub(f"“([^”\\n]*?{FA}[^”\\n]*?)”", r"«\1»", t)
    return t


def fix_d6(t: str, cfg: Config) -> str:
    t = re.sub(r"\.{3,}", "…", t)
    t = re.sub(r"[ \t]+…(?=$|[.!؟?،؛:)»\]\n])", "…", t)
    t = re.sub(r"…\.+", "…", t)
    return t


def fix_b1(t: str, cfg: Config) -> str:
    return re.sub(r"(?<=\S)[ \t]{2,}(?=\S)", " ", t)


def fix_b2(t: str, cfg: Config) -> str:
    # Ellipsis spacing is handled by D6, so a mid-phrase placeholder («روی … بزنید») survives.
    return re.sub(r"(?<=[^\s(«])[ \t]+(?=[،؛:؟!.)»](?:\s|$|[،؛:؟!.…)»]))", "", t)


def fix_b3(t: str, cfg: Config) -> str:
    t = re.sub(f"([،؛؟!])(?=[{FA_CLASS}{FD_CLASS}«(])", r"\1 ", t)
    t = re.sub(f"(?<=[{FA_CLASS}{ZWNJ})»]):(?=[{FA_CLASS}{FD_CLASS}«(])", ": ", t)
    t = re.sub(f"(?<=[{FA_CLASS}{ZWNJ})»])\\.(?=[{FA_CLASS}«(])", ". ", t)
    return t


def fix_b4(t: str, cfg: Config) -> str:
    t = re.sub(r"\([ \t]+", "(", t)
    t = re.sub(r"[ \t]+\)", ")", t)
    t = re.sub(r"«[ \t]+", "«", t)
    t = re.sub(r"[ \t]+»", "»", t)
    return t


def fix_b5(t: str, cfg: Config) -> str:
    t = re.sub(f"({FD})(?={FA})(?!(?:ام|م)(?![{FA_CLASS}])|امین)", r"\1 ", t)
    t = re.sub(f"(?<=[{FA_CLASS}])({FD})", r" \1", t)
    return t


VERB_STEMS = (
    "شو|شد|شه(?![" + FA_CLASS + "])|کن|کرد|توان|تون|خواه|خوا|ده|داد|گیر|گرفت|رس|آی|آمد|آور|بین|دید|زن|زد|"
    "نویس|نوشت|فرست|ماند|مان|گذار|گذاشت|بر|برد|ساز|ساخت|یاب|یافت|کش|پذیر|نما|باش|خور|رو|رفت|"
    "گوی|گفت|پرداز|خوان|پرس|دار|داشت|شناس|بخش|افت|اندیش"
)


def fix_c1(t: str, cfg: Config) -> str:
    t = re.sub(f"{NB}(ن?می)[ \t]+(?={FA}{{2,}})", "\\1" + ZWNJ, t)
    t = re.sub(f"{NB}(ن?می)((?:{VERB_STEMS}))(?=[{FA_CLASS}]|(?<=شه))", "\\1" + ZWNJ + "\\2", t)
    return t


PLURALS = "ها|های|هایی|هایم|هایت|هایش|هایمان|هایتان|هایشان"
PLURAL_NOUNS = (
    "پیام|سفارش|محصول|تراکنش|کارت|حساب|فایل|عکس|تنظیم|اعلان|گزارش|درخواست|سؤال|سوال|پرسش|"
    "ماه|سال|ساعت|دقیقه|بخش|صفحه|دکمه|شماره|تخفیف|قیمت|هزینه|پرداخت|فروشگاه|کتاب|فیلم|سریال|"
    "آهنگ|مقاله|پست|کامنت|دیدگاه|جایزه|سکه|بلیت|هتل|مشتری|گزینه|مرحله|شرط|قانون|قسط|وام|چک|"
    "اشتراک|استان|محله|خیابان|مکان|آدرس|راننده|پیک|نکته|برنامه|اپلیکیشن|وب‌سایت|سایت|"
    "کلمه|جمله|عنوان|متن|نتیجه|دسته"
)


def fix_c2(t: str, cfg: Config) -> str:
    def spaced(m: re.Match) -> str:
        joiner = "" if m.group(1)[-1] in NON_CONNECTING else ZWNJ
        return m.group(1) + joiner + m.group(2)

    t = re.sub(f"({FA})[ \t]+({PLURALS}){NA_STRICT}", spaced, t)
    nouns = "|".join(n for n in PLURAL_NOUNS.split("|") if n and n[-1] not in NON_CONNECTING)
    t = re.sub(f"{NB}({nouns})({PLURALS}){NA_STRICT}", "\\1" + ZWNJ + "\\2", t)
    return t


def fix_c3(t: str, cfg: Config) -> str:
    # After a non-joining letter (ا، د، ر، و…) a ZWNJ changes nothing, so «بالاتر» stays as is.
    def repl(m: re.Match) -> str:
        word, suffix = m.group(1), m.group(2)
        if word in ("بیش", "کم", "به", "مه", "که") or word[-1] in NON_CONNECTING:
            return word + suffix
        return word + ZWNJ + suffix

    t = re.sub(f"{NB}({FA}+)[ \t]+(تر|ترین|تری){NA_STRICT}", repl, t)
    return re.sub(f"{NB}({COMPARATIVE_BASES})(تر|ترین|تری){NA_STRICT}", repl, t)


COMPARATIVE_BASES = (
    "سریع|بزرگ|کوچک|راحت|ساده|آسان|سخت|ارزان|گران|دقیق|مهم|جدید|قدیمی|طولانی|کوتاه|سنگین|سبک|"
    "امن|مطمئن|قوی|ضعیف|زیاد|تند|کند|روشن|تاریک|نزدیک|مناسب|پایین|بالا|سالم|کامل|خوب|عمیق|شفاف|"
    "ساده|آرام|سریع|دیر|زود|ارزش‌مند|محبوب|پرطرفدار|کم‌هزینه|ایمن|واضح"
)


C4_EXCLUDE = {"کاپیتان", "پیمان", "سیمان", "ایمان", "زایمان", "پریشان", "ایشان", "مهمان", "میهمان", "همان", "بهمان", "کهکشان", "درمان", "کیشان",
              "حکیمان", "مقیمان", "کریمان", "رحیمان", "عظیمان", "سلیمان", "نسیمان", "ندیمان", "تیمان"}


def fix_c4(t: str, cfg: Config) -> str:
    def repl(m: re.Match) -> str:
        word = m.group(0)
        if word in C4_EXCLUDE or len(word) < 5:
            return word
        return word[:-3] + ZWNJ + word[-3:]

    return re.sub(f"{NB}{FA}{{2,}}[هی]تان{NA_STRICT}", repl, t)


C5_NOUNS = (
    "ایجاد|لغو|ارسال|ثبت|پرداخت|حذف|انتخاب|ذخیره|تأیید|تایید|رد|انجام|دریافت|مشاهده|تحویل|"
    "فعال|غیرفعال|مسدود|بررسی|تکمیل|کامل|ویرایش|اضافه|رزرو|منقضی|متوقف|بلاک|خوانده|دیده|"
    "پذیرفته|تمدید|استفاده|بارگذاری|دانلود|آپلود|کپی|تسویه|واریز|برداشت|شارژ|ابطال|وارد"
)
AUXILIARIES = "است|اند|ایم|اید|ام|ای|بود|بودند|بودیم|بودید|باشد|باشند|باشید|بوده|نیست|و|اما|ولی|که|تا"


C5_VERB_HINTS = re.compile(f"{NB}(هنوز|قبلاً|قبلا|تازه|اخیراً|الان|اکنون|دستی|که){NA_STRICT}")


def fix_c5(t: str, cfg: Config) -> str:
    # «شده» before «،» or «؛», or after «که»، «هنوز»، «قبلاً» in the same clause, is a verb
    # with a dropped «است» («منبع انتخاب شده؛ …»), not an adjective, so it stays apart.
    rx = re.compile(
        f"{NB}({C5_NOUNS})[ \t]+(شده|نشده)(?=(?:[ \t]+(?!(?:{AUXILIARIES}){NA_STRICT}){FA})|$|[ \t]*[)»\\n])"
    )

    def repl(m: re.Match) -> str:
        clause_start = max(t.rfind(ch, 0, m.start()) for ch in ".،؛:!؟\n")
        if C5_VERB_HINTS.search(t, clause_start + 1, m.start()):
            return m.group(0)
        noun, suffix = m.group(1), m.group(2)
        if noun[-1] in NON_CONNECTING:
            return noun + suffix
        return noun + ZWNJ + suffix

    return rx.sub(repl, t)


def fix_c6(t: str, cfg: Config) -> str:
    t = re.sub(f"{NB}به[ \t]+روز[ \t]*رسانی{NA}", "به" + ZWNJ + "روزرسانی", t)
    t = re.sub(
        f"{NB}به[ \t]+(روزرسانی|روز|صورت|وسیله|زودی|تازگی|طور|عنوان){NA_STRICT}",
        "به" + ZWNJ + r"\1",
        t,
    )
    place = "دیگر|دیگری|خود|خودش|خودشان|خودتان|خودمان|واقعی|مشخصی|اصلی|امن|امنی|مناسب|مناسبی|قبلی"
    t = re.sub(f"{NB}به[ \t]+جای{NA_STRICT}(?![ \t]+(?:{place}){NA_STRICT})", "به" + ZWNJ + "جای", t)
    return t


def fix_c9(t: str, cfg: Config) -> str:
    # «درحال» is always one word; «در حالی که» and «در حالت» are other words and stay.
    t = re.sub(f"{NB}در[ \t]+حال(?=[ \t{ZWNJ}])", "درحال", t)
    t = re.sub(f"{NB}درحال[ \t]+حاضر{NA_STRICT}", "درحال" + ZWNJ + "حاضر", t)
    t = re.sub(f"{NB}درحال{ZWNJ}[ \t]+(?={FA})", "درحال" + ZWNJ, t)
    return t


def fix_c9_label(t: str, cfg: Config) -> str:
    # In labels and statuses «درحال» forms a compound: «درحال‌بررسی».
    return re.sub(f"{NB}درحال[ \t]+(?={FA})", "درحال" + ZWNJ, t)


def fix_c7(t: str, cfg: Config) -> str:
    t = re.sub(f"{NB}سانتی[ \t]*متر", "سانتی" + ZWNJ + "متر", t)
    t = re.sub(f"{NB}میلی[ \t]*(متر|ثانیه|گرم|لیتر)", "میلی" + ZWNJ + r"\1", t)
    t = re.sub(f"{NB}کیلو[ \t]+(متر|گرم)", r"کیلو\1", t)
    return t


def fix_d4(t: str, cfg: Config) -> str:
    return re.sub(r"\.»", "».", t)


def fix_d5(t: str, cfg: Config) -> str:
    return re.sub(r"\.\)(?=\s|$)", ").", t)


def fix_e1(t: str, cfg: Config) -> str:
    # Question CTAs keep «؟» (mechanics §6); other end punctuation goes.
    return re.sub(r"[ \t]*[.،!,]+[ \t]*$", "", t)


def fix_e5(t: str, cfg: Config) -> str:
    return re.sub(r"[ \t]*[.:…]+[ \t]*$", "", t)


def fix_e12(t: str, cfg: Config) -> str:
    body = t.rstrip()
    if body.endswith(".") and not re.search(r"[.!؟?]\s", body[:-1]):
        return body[:-1]
    return t


def fix_h3(t: str, cfg: Config) -> str:
    return re.sub(f"(?<![{FD_CLASS}:])({FD}):([۰-۵]{FD})(?![{FD_CLASS}])", r"۰\1:\2", t)


# ---------------------------------------------------------------------------
# Rule registry
# ---------------------------------------------------------------------------
@dataclass
class AutoRule:
    code: str
    message: str
    fn: Callable[[str, Config], str]
    components: Tuple[str, ...] = ()   # empty = all
    when: Callable[[Config], bool] = lambda cfg: True


AUTO_RULES: List[AutoRule] = [
    AutoRule("A1", "«ی» و «ک» عربی به فارسی", fix_a1),
    AutoRule("A2", "ارقام انگلیسی یا عربی به فارسی", fix_a2),
    AutoRule("A3", "جداکنندهٔ هزارگان «٬»", fix_a3),
    AutoRule("A5", "علامت درصد سمت چپ و چسبیده به عدد", fix_a5),
    AutoRule("A6", "علامت + سمت چپ و چسبیده به عدد", fix_a6),
    AutoRule("A8", "املای استاندارد ماه: «مرداد»", fix_a8),
    AutoRule("D1", "نشانهٔ انگلیسی در متن فارسی", fix_d1),
    AutoRule("D2", "نشانهٔ تکراری یا ترکیبی", fix_d2),
    AutoRule("D3", "گیومهٔ انگلیسی به «»", fix_d3),
    AutoRule("D6", "سه‌نقطه: یک نویسه، بدون فاصلهٔ قبل و نقطهٔ بعد", fix_d6),
    AutoRule("B1", "فاصلهٔ تکراری", fix_b1),
    AutoRule("B2", "فاصلهٔ قبل از نشانه", fix_b2),
    AutoRule("B3", "نبودِ فاصله بعد از نشانه", fix_b3),
    AutoRule("B4", "فاصلهٔ داخل پرانتز یا گیومه", fix_b4),
    AutoRule("B5", "عدد چسبیده به کلمه", fix_b5),
    AutoRule("C1", "نیم‌فاصلهٔ «می» و «نمی»", fix_c1),
    AutoRule("C2", "نیم‌فاصلهٔ «ها» و «های»", fix_c2),
    AutoRule("C3", "نیم‌فاصلهٔ «تر» و «ترین»", fix_c3),
    AutoRule("C4", "نیم‌فاصلهٔ ضمیر بعد از «ی» و «ه»", fix_c4),
    AutoRule("C5", "صفت مفعولی مرکب (لغوشده، ارسال‌شده)", fix_c5),
    AutoRule("C6", "نیم‌فاصلهٔ ترکیب‌های «به»", fix_c6),
    AutoRule("C7", "نیم‌فاصلهٔ واحدهای دوجزئی", fix_c7),
    AutoRule("C9", "«درحال» سرهم؛ نیم‌فاصله بعدش فقط در عبارت و وضعیت", fix_c9),
    AutoRule("C9", "«درحال‌» با نیم‌فاصله در برچسب و وضعیت", fix_c9_label, ("title", "badge", "button", "label", "toggle")),
    AutoRule("D4", "نقطهٔ پایان بیرون گیومه", fix_d4),
    AutoRule("D5", "نقطهٔ پایان بیرون پرانتز", fix_d5),
    AutoRule("E1", "دکمه بدون نقطه، ویرگول یا تعجب در انتها", fix_e1, ("button",)),
    AutoRule("E5", "عنوان بدون نقطه، دونقطه یا سه‌نقطه در انتها", fix_e5, ("title",)),
    AutoRule("E12", "تولتیپ تک‌جمله بدون نقطه", fix_e12, ("tooltip",)),
    AutoRule("H3", "صفر اول ساعت‌های تک‌رقمی (تصمیم برند)", fix_h3, (), lambda cfg: bool(cfg.zero_pad_hours)),
]

WARN_RULES_DOC = {
    "A4": "عدد بیشتر از سه رقم بدون جداکنندهٔ «٬»",
    "A7": "روز ماه با عدد ترتیبی",
    "A9": "مبلغ با «هزار» یا «میلیون»",
    "A10": "واحد اندازه‌گیری مخفف",
    "A11": "جمله با عدد شروع شده",
    "B6": "خط فاصله برای بازهٔ زمانی یا مکانی در متن",
    "C4w": "احتمال نیاز به نیم‌فاصله قبل از «ـمان» یا «ـشان»",
    "D7": "سه‌نقطهٔ تنها، بدون متن",
    "N1": "اسم جمع بعد از عدد؛ در فارسی بعد از عدد اسم مفرد می‌آید",
    "E2": "فعل امری در دکمه؛ دکمه مصدری است",
    "E3": "دکمهٔ بیشتر از ۴ کلمه",
    "E4": "«لغو» تنها، «شاید بعداً» یا «فعلاً نه» در دکمه",
    "E6": "عنوان بیشتر از ۴ کلمه (بدون حروف اضافه)",
    "E7": "«موفقیت»، «با موفقیت» یا «موفقیت‌آمیز»",
    "E8": "کلمهٔ «خطا» به‌جای «مشکل»",
    "E9": "«باید» یا «الزامی است» در خطای فیلد",
    "E10": "علامت ؟ یا ! در اسنک‌بار",
    "E11": "؟ یا ! یا «از اینجا» در تولتیپ",
    "E13": "«آیا مطمئنید»",
    "E14": "متن لینک مبهم",
    "E15": "نشانه، فعل امری یا ؟ در برچسب فیلد یا تاگل",
    "E16": "پیامک بیشتر از ۲۰۰ کاراکتر",
    "E17": "حاشیه‌نویسی نقشه بیشتر از ۵ کلمه یا با نشانه",
    "G": "واژه‌نامه: واژهٔ پیشنهادی دیگری دارد",
    "H1": "کسرهٔ اضافه با سبک انتخاب‌شدهٔ برند نمی‌خواند",
    "H4": "قید زمان کنار ساعت در برند ۲۴ ساعته",
    "H5": "عدد «۱» تنها؛ برند می‌خواهد با حروف باشد",
    "H6": "نقطه‌ویرگول در متن محصول (تصمیم برند)",
    "H7": "علامت تعجب در موقعیت منفی یا غیرموفقیت",
    "H8": "واحد پول با تصمیم برند نمی‌خواند",
}


def _expand(t: str, s: int, e: int, words: int = 2) -> Tuple[int, int]:
    """Widen [s, e) to whole words, plus up to `words` words on each side."""
    a = s
    for _ in range(words + 1):
        j = t.rfind(" ", 0, max(0, a - 1))
        a = 0 if j == -1 else j + 1
        if a == 0:
            break
    b = e
    for _ in range(words + 1):
        j = t.find(" ", min(len(t), b + 1))
        b = len(t) if j == -1 else j
        if b == len(t):
            break
    return a, b


def _snip(t: str, s: int, e: int, pad: int = 2) -> str:
    a, b = _expand(t, s, e, pad)
    return ("…" if a > 0 else "") + t[a:b].strip() + ("…" if b < len(t) else "")


def _words(t: str) -> List[str]:
    return [w for w in re.split(r"\s+", t.strip()) if w]


PREPOSITIONS = {"از", "به", "با", "در", "برای", "تا", "و", "یا", "را", "که", "بر", "بی", "چون"}
IMPERATIVE_WORDS = {
    "کنید", "نمایید", "شوید", "دهید", "بدهید", "بزنید", "زنید", "بکنید", "بگیرید", "بفرستید", "ببینید",
    "بروید", "بخرید", "بیایید", "بگذارید", "بنویسید", "بخوانید", "بپردازید", "بپذیرید", "بسازید",
    "بخواهید", "بمانید", "کن", "بزن", "بخر", "ببین",
}
IMPERATIVE_EXCEPTIONS = {"بازدید", "بعید", "بید", "برید"}
NEGATIVE_MARKERS = r"(نشد|نمی‌شود|نمی‌توانید|نیست|نداشت|ناموفق|مشکل|متأسف|خطا|لغو شد|منقضی|رد شد)"


def _is_imperative(word: str) -> bool:
    w = word.strip(".،!؟?")
    if w in IMPERATIVE_WORDS:
        return True
    if w in IMPERATIVE_EXCEPTIONS:
        return False
    return bool(re.fullmatch(f"ب{FA}{{2,}}ید", w)) or bool(re.fullmatch(f"ن{FA}{{2,}}ید", w) and w.startswith("نک"))


def warn_checks(t: str, comp: str, cfg: Config, glossary: List[GlossaryRow]) -> List[Finding]:
    out: List[Finding] = []

    def add(code: str, s: int, e: int, msg: str = "", sug: str = "") -> None:
        out.append(Finding(code, "warn", msg or WARN_RULES_DOC.get(code, code), _snip(t, s, e), sug))

    # A4: long numbers without separator
    for m in re.finditer(f"(?<![{FD_CLASS}٬.٫/:])({FD}+)(?![{FD_CLASS}٬.٫/:])", t):
        n = m.group(1)
        before = t[max(0, m.start() - 20):m.start()]
        after = t[m.end():m.end() + 8]
        if n.startswith("۰") or len(n) >= 10:
            continue
        if re.search(r"(کد|شماره|پلاک|شبا|کارت|پستی|ملی|پیگیری|رهگیری|سریال|نسخه|رمز|#)[^\u06F0-\u06F9]{0,12}$", before):
            continue
        if len(n) >= 5 or (len(n) == 4 and re.match(r"\s*(تومان|ریال|قران|دلار|یورو|درهم)", after)):
            add("A4", m.start(), m.end(), sug=_group_digits(n))
    # A7: ordinal day of month
    for m in re.finditer(f"(?:{NB}(?:{ORDINAL_WORDS})|{FD}+[ \t]*(?:ام|م)){NA_STRICT}[ \t]+(?:{MONTHS}){NA_STRICT}", t):
        add("A7", m.start(), m.end(), sug="روز را با عدد اصلی بنویسید؛ مثلاً «۳ فروردین»")
    # A9: amount with هزار/میلیون
    for m in re.finditer(f"{FD}[{FD_CLASS}٬.]*[ \t]*(هزار|میلیون|میلیارد)[ \t]*(تومان|ریال)", t):
        add("A9", m.start(), m.end(), sug="مبلغ کامل با عدد؛ مثلاً «۲۰٬۰۰۰ تومان»")
    # A10: abbreviated units
    for m in re.finditer(f"{FD}[ \t]*(km|kg|cm|mm|ml|gr|g|m|min|sec|hr|h|GB|MB|KB|TB|کم){NA_STRICT}", t):
        add("A10", m.start(), m.end(), sug="واحد را کامل بنویسید؛ مثلاً «کیلومتر»، «گیگابایت»")
    # A11: sentence starting with a digit (lists excepted)
    if re.search(r"[.!؟?]\s*$", t.strip()) or re.search(r"[.!؟?]\s", t):
        for m in re.finditer(f"(?:^|[.!؟?][ \t]+)({FD}+)(?![{FD_CLASS}]*[ \t]*[-.)][ \t])", t):
            if re.match(f"[ \t]+از[ \t]+{FD}", t[m.end(1):]):
                continue  # step counter: «۱ از ۷»
            add("A11", m.start(1), m.end(1), sug="عدد کوچک را با حروف بنویسید یا جمله را بازچینی کنید")
    # B6: hyphen ranges
    for m in re.finditer(f"(?:ساعت|از)[ \t]+{FD}{{1,2}}(?::{FD}{{2}})?[ \t]*-[ \t]*{FD}{{1,2}}", t):
        add("B6", m.start(), m.end(), sug="بازه را با «تا» بنویسید")
    for m in re.finditer(f"{FD}{{1,2}}[ \t]*-[ \t]*{FD}{{1,2}}[ \t]+(?:{MONTHS})", t):
        add("B6", m.start(), m.end(), sug="بازه را با «تا» بنویسید؛ مثلاً «۵ تا ۷ شهریور»")
    for m in re.finditer(f"{NB}({FA}{{3,}})[ \t]+-[ \t]+({FA}{{3,}}){NA_STRICT}", t):
        add("B6", m.start(), m.end(), "اگر بازهٔ مکانی است، «تا» یا «به» بنویسید", "تهران به شیراز")
    # C4 warning: -مان / -شان after ی/ه
    for m in re.finditer(f"{NB}({FA}{{2,}}[هی])(مان|شان){NA_STRICT}", t):
        if m.group(0) not in C4_EXCLUDE and len(m.group(0)) >= 5:
            add("C4w", m.start(), m.end(), sug=m.group(1) + ZWNJ + m.group(2))
    # N1: plural noun right after a number or a numeric placeholder («٪۹۶ متن‌ها» is a share, not a count)
    for m in re.finditer(f"(?:(?<![٪{FD_CLASS}٬]){FD}[{FD_CLASS}٬]*|[\uE000-\uF8FF])[ \t]+({FA}+){ZWNJ}?(ها|های){NA_STRICT}", t):
        add("N1", m.start(), m.end(), sug=m.group(1))
    # D7: lone ellipsis
    if t.strip() == "…" or t.strip().startswith("…"):
        add("D7", 0, min(len(t), 3), sug="سه‌نقطه بعد از متن می‌آید")

    # Component checks
    words = _words(t)
    if comp == "button":
        for w in words:
            if _is_imperative(w):
                add("E2", t.find(w), t.find(w) + len(w), sug="مصدری بنویسید؛ مثلاً «ثبت سفارش»، «پرداخت»")
                break
        if len(words) > 4:
            add("E3", 0, len(t), sug="۱ تا ۲ کلمه؛ دکمهٔ اصلی کمی بلندتر")
        if t.strip() == "لغو" or re.search(r"شاید بعدا|فعلا نه|فعلاً نه", t):
            add("E4", 0, len(t), sug="معکوس اقدام اصلی یا «لغو [مفعول]»؛ مثلاً «لغو سفارش»، «انصراف»")
    if comp == "title":
        content = [w for w in words if w not in PREPOSITIONS]
        if len(content) > 4:
            add("E6", 0, len(t), sug="عبارت ۳ تا ۴ کلمه‌ای")
        if re.search(f"{NB}موفقیت{NA}", t):
            add("E7", 0, len(t), sug="پیام را کامل بگویید؛ مثلاً «سفارشتان ثبت شد»")
    if comp in ("error", "field_error", "helper", "label"):
        for m in re.finditer(f"{NB}باید{NA_STRICT}", t):
            add("E9", m.start(), m.end(), sug="«لازم است»")
    if comp == "snackbar" and re.search(r"[؟?!]", t):
        add("E10", 0, len(t), sug="جملهٔ خبری کوتاه با نقطه")
    if comp == "tooltip":
        if re.search(r"[؟?!]", t) or "از اینجا" in t:
            add("E11", 0, len(t), sug="«می‌توانید …» بدون سؤال و تعجب")
    if comp in ("label", "toggle"):
        if comp == "toggle" and re.search(r"[؟?]\s*$", t):
            add("E15", 0, len(t), sug="عبارت بدون علامت سؤال")
        if re.search(r"[.،!:]\s*$", t):
            add("E15", 0, len(t), sug="برچسب بدون نشانه در انتها")
        for w in words:
            if _is_imperative(w):
                add("E15", t.find(w), t.find(w) + len(w), sug="برچسب عبارت است، نه دستور")
                break
    if comp == "sms":
        n = len(t)
        if n > 200:
            enc, units, seg = sms_info(t)
            add("E16", 0, len(t), f"پیامک {fa_digits(str(n))} کاراکتر و {fa_digits(str(seg))} پیامک است (حداکثر ۲۰۰ کاراکتر و ۳ پیامک)", "کوتاه‌تر بنویسید")
    if comp == "map":
        if len(words) > 5 or re.search(r"[.،!:]", t):
            add("E17", 0, len(t), sug="حداکثر ۵ کلمه، بدون نشانه")

    # House style
    if cfg.ezafe_style == "hamza":
        for m in re.finditer(f"{FA}ه{ZWNJ}ی(?=[ \t]+{FA})", t):
            add("H1", m.start(), m.end(), "کسرهٔ اضافه را با «هٔ» بنویسید (سبک برند)", m.group(0)[:-2] + "ٔ")
    elif cfg.ezafe_style == "ye":
        for m in re.finditer("هٔ", t):
            add("H1", m.start(), m.end(), "کسرهٔ اضافه را با «ه‌ی» بنویسید (سبک برند)", "ه" + ZWNJ + "ی")
    if cfg.time_24h:
        for m in re.finditer(f"{FD}{{1,2}}(?::{FD}{{2}})?[ \t]*(صبح|ظهر|بعدازظهر|بعد از ظهر|عصر|شب|بامداد){NA_STRICT}", t):
            add("H4", m.start(), m.end(), sug="ساعت ۲۴ ساعته بدون قید؛ مثلاً «۱۷:۰۰»")
    if cfg.one_in_words == "always":
        for m in re.finditer(f"(?<![{FD_CLASS}٬.])۱(?![{FD_CLASS}٬.])[ \t]+{FA}", t):
            add("H5", m.start(), m.end(), sug="یک")
    if cfg.semicolon == "warn" and "؛" in t:
        i = t.find("؛")
        add("H6", i, i + 1, sug="جمله را با نقطه یا ویرگول جدا کنید")
    if "!" in t:
        i = t.find("!")
        if cfg.exclamation == "success-only":
            if comp != "success":
                add("H7", i, i + 1, "علامت تعجب فقط در پیام موفقیت (سبک برند)", "نقطه")
        elif comp in ("error", "snackbar", "tooltip", "warning", "field_error") or re.search(NEGATIVE_MARKERS, t):
            add("H7", i, i + 1, "علامت تعجب هرگز در موقعیت منفی", "نقطه")
    if cfg.currency in ("تومان", "ریال"):
        other = "ریال" if cfg.currency == "تومان" else "تومان"
        for m in re.finditer(f"{FD}[{FD_CLASS}٬.]*[ \t]*{other}{NA_STRICT}", t):
            add("H8", m.start(), m.end(), f"واحد پول برند «{cfg.currency}» است", cfg.currency)

    # Glossary (warn rows)
    for row in glossary:
        if row.behavior != "warn":
            continue
        for av in row.avoid:
            m = None
            for cand in re.finditer(NB + re.escape(av) + NA, t):
                if not any(e in t[max(0, cand.start() - len(e)):cand.end() + len(e)] for e in row.except_):
                    m = cand
                    break
            if m:
                code = "G"
                if av in ("خطا", "خطایی", "ارور"):
                    code = "E8"
                elif "موفقیت" in av:
                    code = "E7"
                elif av.startswith("آیا مطمئن") or av.startswith("آیا اطمینان"):
                    code = "E13"
                elif av in ("اینجا کلیک کنید", "اینجا بزنید", "این لینک", "اطلاعات بیشتر"):
                    code = "E14"
                elif av in ("الزامی است", "اجباری است"):
                    code = "E9"
                msg = f"به‌جای «{av}»: {row.write}" + (f" ({row.note})" if row.note else "")
                add(code, m.start(), m.end(), msg, row.write)
                break
    return out


def _group_digits(n: str) -> str:
    rev = n[::-1]
    parts = [rev[i:i + 3] for i in range(0, len(rev), 3)]
    return "٬".join(parts)[::-1]


# ---------------------------------------------------------------------------
# Engine
# ---------------------------------------------------------------------------
def changed_snippet(before: str, after: str) -> Tuple[str, str]:
    sm = difflib.SequenceMatcher(a=before, b=after, autojunk=False)
    ops = [op for op in sm.get_opcodes() if op[0] != "equal"]
    if not ops:
        return "", ""
    a0, a1 = ops[0][1], ops[-1][2]
    b0, b1 = ops[0][3], ops[-1][4]
    a0, a1 = _expand(before, a0, a1, 1)
    b0, b1 = _expand(after, b0, b1, 1)
    return before[a0:a1].strip(), after[b0:b1].strip()


CODE_HINT = re.compile(r"(=>|===|!==|\?\?|&&|\|\||\bselect\b[\s\S]*\bfrom\b|\binsert\s+into\b|\bcoalesce\(|::(?:text|int|float8)\b)", re.I)


def looks_like_code(text: str) -> bool:
    """Strings pulled from source sometimes carry code around the copy (an unpaired backtick,
    a ternary, SQL). Editing them could break the code, so they are skipped."""
    return text.count("`") % 2 == 1 or bool(CODE_HINT.search(text))


def apply_auto(text: str, comp: str, cfg: Config, glossary: List[GlossaryRow], masker: Masker,
               record: Optional[List[Finding]] = None) -> str:
    if not has_persian(text) or looks_like_code(text):
        return text
    masked, saved = masker.mask(text)
    cur = masked
    for rule in AUTO_RULES:
        if rule.components and comp not in rule.components:
            continue
        if not rule.when(cfg):
            continue
        new = rule.fn(cur, cfg)
        if new != cur:
            if record is not None:
                b, a = changed_snippet(Masker.unmask(cur, saved), Masker.unmask(new, saved))
                record.append(Finding(rule.code, "auto", rule.message, b, a))
            cur = new
    for row in glossary:
        if row.behavior != "auto":
            continue
        for av in row.avoid:
            rx = re.compile(NB + re.escape(av) + NA)
            if rx.search(cur):
                new = rx.sub(row.write, cur)
                if record is not None:
                    b, a = changed_snippet(Masker.unmask(cur, saved), Masker.unmask(new, saved))
                    record.append(Finding("G", "auto", f"املا: «{row.write}» به‌جای «{av}»", b, a))
                cur = new
    return Masker.unmask(cur, saved)


def lint_item(item: Item, cfg: Config, glossary: List[GlossaryRow], masker: Masker) -> Result:
    comp = item.component
    findings: List[Finding] = []
    fixed = apply_auto(item.text, comp, cfg, glossary, masker, findings)
    if has_persian(fixed) and not looks_like_code(fixed):
        masked, saved = masker.mask(fixed)
        for f in warn_checks(masked, comp, cfg, glossary):
            f.snippet = Masker.unmask(f.snippet, saved)
            f.suggestion = Masker.unmask(f.suggestion, saved)
            findings.append(f)
    return Result(item=item, fixed=fixed, findings=findings)


# ---------------------------------------------------------------------------
# Extraction from files
# ---------------------------------------------------------------------------
COMPONENT_HINTS = [
    ("button", r"(^|[._\-])(btn|button|cta|action|submit)([._\-]|$)"),
    ("field_error", r"(validation|invalid|field[._\-]?error|input[._\-]?error)"),
    ("error", r"(^|[._\-])(error|err|failure|failed)([._\-]|$)"),
    ("snackbar", r"(snack|toast)"),
    ("tooltip", r"(tooltip|tip)([._\-]|$)"),
    ("placeholder", r"placeholder"),
    ("toggle", r"(toggle|switch)"),
    ("label", r"(^|[._\-])(label|lbl|tabs?)([._\-]|$)"),
    ("sms", r"(^|[._\-])sms([._\-]|$)"),
    ("push", r"(push|notification|notif)"),
    ("success", r"success"),
    ("empty", r"(^|[._\-])empty"),
    ("badge", r"(^|[._\-])(badge|chip|tag|status)([._\-]|$)"),
    ("warning", r"(^|[._\-])(warning|warn)([._\-]|$)"),
    ("title", r"(^|[._\-])(title|heading|header|headline)([._\-]|$)"),
    ("link", r"(^|[._\-])(link|url)([._\-]|$)"),
    ("map", r"(^|[._\-])map[._\-]?(label|annotation)"),
]


def guess_component(key: str) -> str:
    k = key.lower()
    for comp, rx in COMPONENT_HINTS:
        if re.search(rx, k):
            return comp
    return ""


def _walk_json(obj, prefix: str = "") -> Iterable[Tuple[str, str]]:
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from _walk_json(v, f"{prefix}.{k}" if prefix else str(k))
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from _walk_json(v, f"{prefix}[{i}]")
    elif isinstance(obj, str):
        yield prefix, obj


def _unescape_android(s: str) -> str:
    s = re.sub(r"\\'", "'", s)
    s = re.sub(r'\\"', '"', s)
    s = s.replace("\\n", "\n").replace("\\t", "\t")
    for a, b in (("&lt;", "<"), ("&gt;", ">"), ("&quot;", '"'), ("&apos;", "'"), ("&amp;", "&")):
        s = s.replace(a, b)
    return s.strip()


CODE_EXT = {".js", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".html", ".kt", ".swift", ".dart", ".java", ".py"}
TEXT_EXT = {".md", ".txt", ".mdx"}


def extract_file(path: str) -> List[Item]:
    ext = os.path.splitext(path)[1].lower()
    try:
        with open(path, encoding="utf-8-sig") as f:
            data = f.read()
    except (UnicodeDecodeError, OSError):
        return []
    items: List[Item] = []
    if ext == ".json":
        try:
            obj = json.loads(data)
        except json.JSONDecodeError:
            return []
        for k, v in _walk_json(obj):
            items.append(Item(v, path, k, guess_component(k)))
    elif ext == ".xml":
        for m in re.finditer(r'<string\s+name="([^"]+)"[^>]*>(.*?)</string>', data, re.S):
            items.append(Item(_unescape_android(m.group(2)), path, m.group(1), guess_component(m.group(1))))
        for m in re.finditer(r'<plurals\s+name="([^"]+)"[^>]*>(.*?)</plurals>', data, re.S):
            for it in re.finditer(r'<item\s+quantity="([^"]+)"[^>]*>(.*?)</item>', m.group(2), re.S):
                k = f"{m.group(1)}[{it.group(1)}]"
                items.append(Item(_unescape_android(it.group(2)), path, k, guess_component(m.group(1))))
    elif ext == ".strings":
        for m in re.finditer(r'"((?:[^"\\]|\\.)*)"\s*=\s*"((?:[^"\\]|\\.)*)"\s*;', data):
            v = m.group(2).replace('\\"', '"').replace("\\n", "\n")
            items.append(Item(v, path, m.group(1), guess_component(m.group(1))))
    elif ext == ".po":
        for m in re.finditer(r'msgid\s+"((?:[^"\\]|\\.)*)"\s*\nmsgstr\s+"((?:[^"\\]|\\.)*)"', data):
            if m.group(2):
                items.append(Item(m.group(2), path, m.group(1)[:40], guess_component(m.group(1))))
    elif ext in (".yml", ".yaml"):
        stack: List[Tuple[int, str]] = []
        for i, line in enumerate(data.splitlines(), 1):
            mm = re.match(r"^(\s*)([^:#\s][^:]*):\s*(.*)$", line)
            if not mm:
                continue
            indent, key, val = len(mm.group(1)), mm.group(2).strip(), mm.group(3).strip()
            while stack and stack[-1][0] >= indent:
                stack.pop()
            path_key = ".".join([s[1] for s in stack] + [key])
            if val and not val.startswith("#"):
                val = val.strip("'\"")
                items.append(Item(val, path, path_key, guess_component(path_key)))
            else:
                stack.append((indent, key))
    elif ext == ".csv":
        for i, row in enumerate(csv.reader(data.splitlines()), 1):
            for j, cell in enumerate(row):
                if has_persian(cell):
                    items.append(Item(cell, path, f"r{i}c{j + 1}", ""))
    elif ext in CODE_EXT:
        # Pass 1: every string literal, in order, so a closing quote is never reused as an opener.
        lit = re.compile(r"""(["'`])((?:\\.|(?!\1)[^\\])*)\1""", re.S)
        blanked = list(data)
        for m in lit.finditer(data):
            for i in range(m.start(), m.end()):
                if blanked[i] != "\n":
                    blanked[i] = " "
            text = m.group(2).strip()
            if has_persian(text):
                line = data.count("\n", 0, m.start()) + 1
                items.append(Item(text, path, f"L{line}", ""))
        # Pass 2: JSX/HTML text between tags, with string literals blanked out.
        rest = "".join(blanked)
        for m in re.finditer(r">([^<>{}]*[\u0600-\u06FF][^<>{}]*)<", rest):
            text = re.sub(r"\s+", " ", m.group(1)).strip()
            if text:
                line = data.count("\n", 0, m.start()) + 1
                items.append(Item(text, path, f"L{line}", ""))
        items.sort(key=lambda it: int(it.key[1:]))
    else:
        in_code = False
        for i, line in enumerate(data.splitlines(), 1):
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code or not line.strip():
                continue
            if has_persian(line):
                text = re.sub(r"^\s*(?:#{1,6}\s+|[-*+]\s+|\d+\.\s+)", "", line) if ext in TEXT_EXT else line
                items.append(Item(text, path, f"L{i}", ""))
    return items


SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", "vendor", "Pods", ".venv", "__pycache__"}
SCAN_EXT = {".json", ".xml", ".strings", ".po", ".yml", ".yaml", ".csv"} | CODE_EXT | TEXT_EXT


def collect(paths: List[str]) -> List[Item]:
    items: List[Item] = []
    for p in paths:
        if os.path.isdir(p):
            for root, dirs, files in os.walk(p):
                dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
                for fn in sorted(files):
                    if os.path.splitext(fn)[1].lower() in SCAN_EXT:
                        items.extend(extract_file(os.path.join(root, fn)))
        elif os.path.isfile(p):
            items.extend(extract_file(p))
        else:
            print(f"pasban: پیدا نشد: {p}", file=sys.stderr)
    return [it for it in items if has_persian(it.text)]


# ---------------------------------------------------------------------------
# count
# ---------------------------------------------------------------------------
GSM7 = set("@£$¥èéùìòÇ\nØø\rÅåΔ_ΦΓΛΩΠΨΣΘΞÆæßÉ !\"#¤%&'()*+,-./0123456789:;<=>?¡ABCDEFGHIJKLMNOPQRSTUVWXYZÄÖÑÜ§¿abcdefghijklmnopqrstuvwxyzäöñüà")
GSM7_EXT = set("^{}\\[~]|€\f")


def sms_info(text: str) -> Tuple[str, int, int]:
    if all(c in GSM7 or c in GSM7_EXT for c in text):
        units = sum(2 if c in GSM7_EXT else 1 for c in text)
        single, multi, enc = 160, 153, "GSM-7"
    else:
        units = len(text.encode("utf-16-le")) // 2
        single, multi, enc = 70, 67, "UCS-2"
    segments = 0 if units == 0 else (1 if units <= single else math.ceil(units / multi))
    return enc, units, segments


PUSH_LIMITS = {"push-title": 40, "push-body": 100}


def count_report(text: str, channel: str) -> Dict[str, object]:
    enc, units, seg = sms_info(text)
    words = len(_words(text))
    rep: Dict[str, object] = {
        "characters": len(text),
        "words": words,
        "sms_encoding": enc,
        "sms_units": units,
        "sms_segments": seg,
        "warnings": [],
    }
    w: List[str] = rep["warnings"]  # type: ignore[assignment]
    if channel == "sms":
        if len(text) > 200:
            w.append(f"بیشتر از ۲۰۰ کاراکتر ({fa_digits(str(len(text)))})")
        if seg > 3:
            w.append(f"بیشتر از ۳ پیامک ({fa_digits(str(seg))})")
        if enc == "UCS-2" and units > 70:
            w.append("متن فارسی (UCS-2): هر پیامک تکی ۷۰ و هر بخش پیامک چندتایی ۶۷ واحد جا دارد")
    elif channel in PUSH_LIMITS:
        lim = PUSH_LIMITS[channel]
        if len(text) > lim:
            w.append(f"احتمال بریده‌شدن در حالت بسته (حدود {fa_digits(str(lim))} کاراکتر امن است؛ روی دستگاه واقعی تست کنید)")
    elif channel == "button" and words > 4:
        w.append("دکمه بیشتر از ۴ کلمه است")
    elif channel == "title":
        content = [x for x in _words(text) if x not in PREPOSITIONS]
        if len(content) > 4:
            w.append("عنوان بیشتر از ۴ کلمه است")
    return rep


# ---------------------------------------------------------------------------
# terms
# ---------------------------------------------------------------------------
def terms_report(items: List[Item], groups) -> List[Dict[str, object]]:
    masker = Masker()
    report = []
    for gname, preferred, variants in groups:
        counts: Dict[str, int] = {}
        where: Dict[str, List[str]] = {}
        for it in items:
            text, _ = masker.mask(it.text)
            for v in sorted(variants, key=len, reverse=True):
                rx = re.compile(NB + re.escape(v) + NA)
                hits = rx.findall(text)
                if hits:
                    counts[v] = counts.get(v, 0) + len(hits)
                    where.setdefault(v, []).append(f"{os.path.basename(it.source)}:{it.key}" if it.source else it.key)
                    text = rx.sub(" " * len(v), text)
        used = {k: v for k, v in counts.items() if v}
        if len(used) >= 2 or (used and preferred not in used):
            report.append({
                "group": gname,
                "preferred": preferred,
                "variants": used,
                "examples": {k: v[:3] for k, v in where.items()},
            })
    return report


# ---------------------------------------------------------------------------
# Output
# ---------------------------------------------------------------------------
def md_escape(s: str) -> str:
    return s.replace("|", "\\|").replace("\n", " ⏎ ")


def render_lint(results: List[Result], fmt: str) -> str:
    flagged = [r for r in results if r.findings]
    if fmt == "json":
        return json.dumps([
            {"source": r.item.source, "key": r.item.key, "component": r.item.component,
             "text": r.item.text, "fixed": r.fixed, "findings": [asdict(f) for f in r.findings]}
            for r in flagged
        ], ensure_ascii=False, indent=2)
    total_auto = sum(1 for r in flagged for f in r.findings if f.level == "auto")
    total_warn = sum(1 for r in flagged for f in r.findings if f.level == "warn")
    by_rule: Dict[str, int] = {}
    for r in flagged:
        for f in r.findings:
            by_rule[f.rule] = by_rule.get(f.rule, 0) + 1
    lines: List[str] = []
    if fmt == "text":
        for r in flagged:
            loc = ":".join(x for x in (r.item.source, r.item.key) if x)
            lines.append(f"{loc} [{r.item.component or '-'}] {r.item.text}")
            for f in r.findings:
                tag = "خودکار" if f.level == "auto" else "هشدار"
                lines.append(f"  {tag} {f.rule}: {f.message} | {f.snippet} → {f.suggestion}")
            if r.fixed != r.item.text:
                lines.append(f"  متن با اصلاح خودکار: {r.fixed}")
        lines.append(f"\nمتن‌های بررسی‌شده: {len(results)} | دارای مورد: {len(flagged)} | خودکار: {total_auto} | هشدار: {total_warn}")
        return "\n".join(lines)
    lines.append(f"**نتیجهٔ لینت پاسبان:** {fa_digits(str(len(results)))} متن بررسی شد؛ {fa_digits(str(len(flagged)))} متن مورد دارد ({fa_digits(str(total_auto))} اصلاح خودکار، {fa_digits(str(total_warn))} هشدار).")
    if by_rule:
        lines.append("")
        lines.append("پرتکرارترین قاعده‌ها: " + "، ".join(f"{k} ({fa_digits(str(v))})" for k, v in sorted(by_rule.items(), key=lambda x: -x[1])[:10]))
    if not flagged:
        return "\n".join(lines)
    lines.append("")
    lines.append("| محل | کامپوننت | متن | قاعده | سطح | توضیح | پیشنهاد |")
    lines.append("|---|---|---|---|---|---|---|")
    for r in flagged:
        loc = ":".join(x for x in (os.path.basename(r.item.source) if r.item.source else "", r.item.key) if x) or "-"
        for f in r.findings:
            tag = "خودکار" if f.level == "auto" else "هشدار"
            lines.append("| {} | {} | {} | {} | {} | {} | {} |".format(
                md_escape(loc), r.item.component or "-", md_escape(f.snippet or r.item.text),
                f.rule, tag, md_escape(f.message), md_escape(f.suggestion or "")))
    fixed = [r for r in flagged if r.fixed != r.item.text]
    if fixed:
        lines.append("")
        lines.append("**متن بعد از اصلاح‌های خودکار** (هشدارها هنوز تصمیم می‌خواهند):")
        lines.append("")
        lines.append("| محل | قبل | بعد |")
        lines.append("|---|---|---|")
        for r in fixed:
            loc = ":".join(x for x in (os.path.basename(r.item.source) if r.item.source else "", r.item.key) if x) or "-"
            lines.append(f"| {md_escape(loc)} | {md_escape(r.item.text)} | {md_escape(r.fixed)} |")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
COMPONENTS = ["", "button", "title", "subtitle", "error", "field_error", "snackbar", "tooltip", "label",
              "placeholder", "toggle", "sms", "push", "success", "warning", "dialog", "link", "map", "body", "helper",
              "empty", "badge"]


def _items_from_args(args) -> List[Item]:
    items: List[Item] = []
    if args.text is not None:
        items.append(Item(args.text, "", "", args.component or ""))
    if getattr(args, "paths", None):
        found = collect(args.paths)
        if args.component:
            for it in found:
                it.component = args.component
        items.extend(found)
    if not items and not sys.stdin.isatty():
        data = sys.stdin.read()
        for i, line in enumerate(data.splitlines(), 1):
            if has_persian(line):
                items.append(Item(line, "stdin", f"L{i}", args.component or ""))
    return items


def cmd_lint(args) -> int:
    cfg = load_config(args.config, args.paths[0] if args.paths else ".")
    glossary = load_glossary(cfg.glossary, cfg.base_dir)
    masker = Masker(cfg.protected_terms)
    items = _items_from_args(args)
    if not items:
        print("pasban: متنی برای بررسی پیدا نشد.", file=sys.stderr)
        return 2
    results = [lint_item(it, cfg, glossary, masker) for it in items]
    print(render_lint(results, args.format))
    if args.strict and any(r.findings for r in results):
        return 1
    return 0


def cmd_fix(args) -> int:
    cfg = load_config(args.config, args.paths[0] if args.paths else ".")
    glossary = load_glossary(cfg.glossary, cfg.base_dir)
    masker = Masker(cfg.protected_terms)
    if args.text is not None:
        print(apply_auto(args.text, args.component or "", cfg, glossary, masker))
        return 0
    if not args.paths:
        print("pasban: --text یا مسیر فایل لازم است.", file=sys.stderr)
        return 2
    path = args.paths[0]
    ext = os.path.splitext(path)[1].lower()
    with open(path, encoding="utf-8-sig") as f:
        data = f.read()
    if ext == ".json":
        obj = json.loads(data)
        indent_m = re.search(r"\n([ \t]+)\S", data)
        indent = len(indent_m.group(1)) if indent_m else 2

        def walk(o, key=""):
            if isinstance(o, dict):
                return {k: walk(v, f"{key}.{k}" if key else str(k)) for k, v in o.items()}
            if isinstance(o, list):
                return [walk(v, f"{key}[{i}]") for i, v in enumerate(o)]
            if isinstance(o, str):
                comp = args.component or guess_component(key)
                return apply_auto(o, comp, cfg, glossary, masker)
            return o

        out = json.dumps(walk(obj), ensure_ascii=False, indent=indent) + "\n"
    elif ext in TEXT_EXT or ext == "":
        out_lines = []
        in_code = False
        for line in data.splitlines(keepends=True):
            if line.strip().startswith("```"):
                in_code = not in_code
                out_lines.append(line)
                continue
            out_lines.append(line if in_code else apply_auto(line, args.component or "", cfg, glossary, masker))
        out = "".join(out_lines)
    else:
        print("pasban: اصلاح خودکار فقط برای JSON، Markdown و متن ساده است؛ برای این فایل از lint استفاده کنید.", file=sys.stderr)
        return 2
    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(out)
        print(f"pasban: نسخهٔ اصلاح‌شده در {args.out} ذخیره شد.")
    else:
        sys.stdout.write(out)
    return 0


def cmd_count(args) -> int:
    text = args.text if args.text is not None else sys.stdin.read().rstrip("\n")
    rep = count_report(text, args.channel or "")
    if args.format == "json":
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print(f"کاراکتر: {fa_digits(str(rep['characters']))} | کلمه: {fa_digits(str(rep['words']))} | "
              f"پیامک: {rep['sms_encoding']}، {fa_digits(str(rep['sms_units']))} واحد، {fa_digits(str(rep['sms_segments']))} پیامک")
        for w in rep["warnings"]:  # type: ignore[union-attr]
            print(f"- هشدار: {w}")
    return 0


def cmd_terms(args) -> int:
    cfg = load_config(args.config, args.paths[0] if args.paths else ".")
    groups = load_groups(args.groups or cfg.groups, cfg.base_dir)
    items = collect(args.paths)
    rep = terms_report(items, groups)
    if args.format == "json":
        print(json.dumps(rep, ensure_ascii=False, indent=2))
        return 0
    if not rep:
        print("ناهمخوانی واژگانی در گروه‌های تعریف‌شده پیدا نشد.")
        return 0
    print("| مفهوم | پیشنهاد پیش‌فرض | شکل‌های به‌کاررفته (تعداد) | نمونهٔ محل |")
    print("|---|---|---|---|")
    for g in rep:
        used = "، ".join(f"{k} ({fa_digits(str(v))})" for k, v in sorted(g["variants"].items(), key=lambda x: -x[1]))
        ex = "؛ ".join(f"{k}: {', '.join(v)}" for k, v in g["examples"].items())
        print(f"| {g['group']} | {g['preferred']} | {md_escape(used)} | {md_escape(ex)} |")
    return 0


def cmd_extract(args) -> int:
    items = collect(args.paths)
    if args.format == "json":
        print(json.dumps([asdict(i) for i in items], ensure_ascii=False, indent=2))
    elif args.format == "csv":
        w = csv.writer(sys.stdout)
        w.writerow(["source", "key", "component", "text"])
        for i in items:
            w.writerow([i.source, i.key, i.component, i.text])
    else:
        print("| فایل | کلید | کامپوننت (حدسی) | متن |")
        print("|---|---|---|---|")
        for i in items:
            print(f"| {md_escape(os.path.basename(i.source))} | {md_escape(i.key)} | {i.component or '-'} | {md_escape(i.text)} |")
    print(f"\n{fa_digits(str(len(items)))} متن فارسی پیدا شد.", file=sys.stderr)
    return 0


def cmd_rules(args) -> int:
    print("| کد | نوع | قاعده |")
    print("|---|---|---|")
    for r in AUTO_RULES:
        scope = f" (فقط {', '.join(r.components)})" if r.components else ""
        print(f"| {r.code} | خودکار | {r.message}{scope} |")
    for code, msg in WARN_RULES_DOC.items():
        print(f"| {code} | هشدار | {msg} |")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    p = argparse.ArgumentParser(prog="pasban", description="Deterministic checks for Persian UI copy (Pasban).")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp, paths=True):
        if paths:
            sp.add_argument("paths", nargs="*", help="files or folders")
        sp.add_argument("--text", help="a single string to check")
        sp.add_argument("--component", choices=COMPONENTS, default="", help="component type")
        sp.add_argument("--config", help="path to .pasban.json (default: search upward)")

    sp = sub.add_parser("lint", help="report issues")
    common(sp)
    sp.add_argument("--format", choices=["md", "json", "text"], default="md")
    sp.add_argument("--strict", action="store_true", help="exit 1 if anything is found")
    sp.set_defaults(fn=cmd_lint)

    sp = sub.add_parser("fix", help="apply safe automatic fixes")
    common(sp)
    sp.add_argument("--out", help="write result to this file instead of stdout")
    sp.set_defaults(fn=cmd_fix)

    sp = sub.add_parser("count", help="length, SMS segments, push limits")
    sp.add_argument("--text")
    sp.add_argument("--channel", choices=["", "sms", "push-title", "push-body", "button", "title"], default="")
    sp.add_argument("--format", choices=["text", "json"], default="text")
    sp.set_defaults(fn=cmd_count)

    sp = sub.add_parser("terms", help="terminology drift")
    sp.add_argument("paths", nargs="+")
    sp.add_argument("--groups", help="extra term-groups CSV (brand)")
    sp.add_argument("--config")
    sp.add_argument("--format", choices=["md", "json"], default="md")
    sp.set_defaults(fn=cmd_terms)

    sp = sub.add_parser("extract", help="list user-facing Persian strings")
    sp.add_argument("paths", nargs="+")
    sp.add_argument("--format", choices=["md", "json", "csv"], default="md")
    sp.set_defaults(fn=cmd_extract)

    sp = sub.add_parser("rules", help="list rules")
    sp.set_defaults(fn=cmd_rules)

    args = p.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
