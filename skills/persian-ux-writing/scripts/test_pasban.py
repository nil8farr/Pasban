#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Tests for pasban.py. Most cases are the «نادرست» → «درست» examples from the
Pasban references. Run: python3 test_pasban.py"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pasban as P  # noqa: E402

CFG = P.Config()
GLOSSARY = P.load_glossary()
MASKER = P.Masker()
Z = "\u200c"


def fix(text, comp=""):
    return P.apply_auto(text, comp, CFG, GLOSSARY, MASKER)


def codes(text, comp="", cfg=None):
    r = P.lint_item(P.Item(text, component=comp), cfg or CFG, GLOSSARY, MASKER)
    return {f.rule for f in r.findings}


class Characters(unittest.TestCase):
    def test_a1_arabic_letters(self):
        self.assertEqual(fix("علي، كد"), "علی، کد")

    def test_a2_digits(self):
        self.assertEqual(fix("هزینه 27000 تومان"), "هزینه ۲۷۰۰۰ تومان")
        self.assertEqual(fix("کد ١٢٣"), "کد ۱۲۳")

    def test_a2_keeps_english_tokens_and_urls(self):
        self.assertEqual(fix("نسخهٔ v1.2 آماده است"), "نسخهٔ v1.2 آماده است")
        self.assertEqual(fix("آیفون iPhone 15 رسید"), "آیفون iPhone 15 رسید")
        self.assertEqual(fix("به https://example.com/a1 بروید"), "به https://example.com/a1 بروید")
        self.assertEqual(fix("{count} سفارش"), "{count} سفارش")

    def test_a3_thousands(self):
        self.assertEqual(fix("۲۷,۰۰۰ تومان"), "۲۷٬۰۰۰ تومان")
        self.assertEqual(fix("27,000 تومان"), "۲۷٬۰۰۰ تومان")
        self.assertEqual(fix("سال ۱۴۰۳"), "سال ۱۴۰۳")

    def test_a5_percent(self):
        self.assertEqual(fix("۷۰ ٪ تخفیف"), "٪۷۰ تخفیف")
        self.assertEqual(fix("۱۰٪ تخفیف"), "٪۱۰ تخفیف")
        self.assertEqual(fix("۱۰ درصد تخفیف"), "٪۱۰ تخفیف")
        self.assertEqual(fix("درصد تخفیف را ببینید"), "درصد تخفیف را ببینید")

    def test_a5_percent_after_persian_word(self):
        # After a Persian word the sign is typed after the number so it shows on the left.
        self.assertEqual(fix("حدود ٪۳ متن"), "حدود ۳٪ متن")
        self.assertEqual(fix("حدود ۳ ٪ متن"), "حدود ۳٪ متن")
        self.assertEqual(fix("تا ۲۰ درصد تخفیف"), "تا ۲۰٪ تخفیف")
        self.assertEqual(fix("روزانه (۱۰۰٪)"), "روزانه (۱۰۰٪)")
        self.assertEqual(fix("روزانه (٪۱۰۰)"), "روزانه (۱۰۰٪)")
        self.assertEqual(fix("Pro ٪۷۰"), "Pro ٪۷۰")
        self.assertEqual(fix("۱۰ خرید، ۲ هدیه، ۵٪ تخفیف"), "۱۰ خرید، ۲ هدیه، ۵٪ تخفیف")
        self.assertEqual(fix("مثال: ۱۰ +۲ ٪۵"), "مثال: ۱۰ +۲ ۵٪")

    def test_a6_plus(self):
        # The sign must show to the left of the number; in right-to-left text it is typed after it.
        self.assertEqual(fix("۵+ سال"), "۵+ سال")
        self.assertEqual(fix("+۵ سال"), "۵+ سال")
        self.assertEqual(fix("تجربهٔ +۵ سال"), "تجربهٔ ۵+ سال")
        self.assertEqual(fix("۳ + ۵"), "۳ + ۵")
        self.assertEqual(fix("(با +۹۸)"), "(با +۹۸)")
        self.assertEqual(fix("۱۰ +۲ هدیه"), "۱۰ +۲ هدیه")
        self.assertEqual(fix("Pro +۵ کاربر"), "Pro +۵ کاربر")

    def test_a8_month(self):
        self.assertEqual(fix("۵ امرداد"), "۵ مرداد")


class Spacing(unittest.TestCase):
    def test_b1_double_space(self):
        self.assertEqual(fix("سلام  شما"), "سلام شما")

    def test_b2_space_before_punct(self):
        self.assertEqual(fix("کاربر گرامی ، ثبت‌نام"), "کاربر گرامی، ثبت‌نام")
        self.assertEqual(fix("فراموش کرده‌اید ؟"), "فراموش کرده‌اید؟")
        self.assertEqual(fix("قسط اول : امروز"), "قسط اول: امروز")

    def test_b3_space_after_punct(self):
        self.assertEqual(fix("اول:امروز"), "اول: امروز")
        self.assertEqual(fix("قسط سوم:۳۰ خرداد"), "قسط سوم: ۳۰ خرداد")
        self.assertEqual(fix("ساعت ۸:۴۵"), "ساعت ۸:۴۵")
        self.assertEqual(fix("امتیاز: ۴.۴"), "امتیاز: ۴.۴")

    def test_b4_inside_brackets(self):
        self.assertEqual(fix("( ۲ بار در ماه )"), "(۲ بار در ماه)")
        self.assertEqual(fix("« متن »"), "«متن»")

    def test_b5_digit_word(self):
        self.assertEqual(fix("هزینهٔ ارسال: ۲۷۰۰۰تومان"), "هزینهٔ ارسال: ۲۷۰۰۰ تومان")
        self.assertEqual(fix("سفارش۳"), "سفارش ۳")


class ZWNJ(unittest.TestCase):
    def test_c1_mi(self):
        self.assertEqual(fix("می شود، نمیشود"), f"می{Z}شود، نمی{Z}شود")
        self.assertEqual(fix("میز و میوه و میدان و همیشه"), "میز و میوه و میدان و همیشه")
        self.assertEqual(fix("میکنید"), f"می{Z}کنید")

    def test_c2_plural(self):
        self.assertEqual(fix("کتاب ها"), f"کتاب{Z}ها")
        self.assertEqual(fix("پیامهای شما"), f"پیام{Z}های شما")
        self.assertEqual(fix("تنها راه"), "تنها راه")

    def test_c3_comparative(self):
        self.assertEqual(fix("بزرگ تر"), f"بزرگ{Z}تر")
        self.assertEqual(fix("بیش تر از"), "بیشتر از")

    def test_c4_pronoun(self):
        self.assertEqual(fix("دستگاهتان را روشن کنید"), f"دستگاه{Z}تان را روشن کنید")
        self.assertEqual(fix("از همراهیتان ممنونیم"), f"از همراهی{Z}تان ممنونیم")
        self.assertEqual(fix("کاپیتان تیم"), "کاپیتان تیم")
        self.assertEqual(fix("مهمان ما"), "مهمان ما")

    def test_c5_participle(self):
        self.assertEqual(fix("سفارش‌های لغو شده"), "سفارش‌های لغوشده")
        self.assertEqual(fix("پیام‌های ارسال شده"), f"پیام‌های ارسال{Z}شده")
        self.assertEqual(fix("سفارشتان لغو شده است."), "سفارشتان لغو شده است.")
        self.assertEqual(fix("صورت‌حساب پرداخت نشده"), f"صورت‌حساب پرداخت{Z}نشده")

    def test_c6_be(self):
        self.assertEqual(fix("به روزرسانی، به جای، به صورت"), f"به{Z}روزرسانی، به{Z}جای، به{Z}صورت")
        self.assertEqual(fix("به روز رسانی"), f"به{Z}روزرسانی")

    def test_c7_units(self):
        self.assertEqual(fix("۵ سانتیمتر و ۳ میلی ثانیه"), f"۵ سانتی{Z}متر و ۳ میلی{Z}ثانیه")


class Punctuation(unittest.TestCase):
    def test_d1_english_punct(self):
        self.assertEqual(fix("چرا?"), "چرا؟")
        self.assertEqual(fix("سلام, خوش آمدید"), "سلام، خوش آمدید")

    def test_d2_repeated(self):
        self.assertEqual(fix("واقعاً؟؟"), "واقعاً؟")
        self.assertEqual(fix("عالی!!"), "عالی!")
        self.assertEqual(fix("جدی؟!"), "جدی؟")

    def test_d3_quotes(self):
        self.assertEqual(fix('روش "پرداخت مستقیم" را انتخاب کنید'), "روش «پرداخت مستقیم» را انتخاب کنید")

    def test_d4_d5_period_outside(self):
        self.assertEqual(fix("گفت: «مفید بود.»"), "گفت: «مفید بود».")
        self.assertEqual(fix("(اشتباه است.)"), "(اشتباه است).")

    def test_d6_ellipsis(self):
        self.assertEqual(fix("کم‌شنوا است ..."), "کم‌شنوا است…")
        self.assertEqual(fix("درحال بررسی…."), "درحال بررسی…")


class Components(unittest.TestCase):
    def test_e1_button(self):
        self.assertEqual(fix("ثبت سفارش.", "button"), "ثبت سفارش")
        self.assertEqual(fix("از کجا شروع کنیم؟", "button"), "از کجا شروع کنیم؟")

    def test_e2_imperative_button(self):
        self.assertIn("E2", codes("فعال کنید", "button"))
        self.assertIn("E2", codes("بخرید", "button"))
        self.assertNotIn("E2", codes("خرید", "button"))
        self.assertNotIn("E2", codes("تأیید", "button"))

    def test_e3_e4_button(self):
        self.assertIn("E3", codes("ثبت و ادامهٔ خرید از فروشگاه", "button"))
        self.assertIn("E4", codes("لغو", "button"))
        self.assertIn("E4", codes("شاید بعداً", "button"))

    def test_e5_title(self):
        self.assertEqual(fix("تنظیمات حساب:", "title"), "تنظیمات حساب")
        self.assertEqual(fix("احساس خطر می‌کنید؟", "title"), "احساس خطر می‌کنید؟")

    def test_e7_success(self):
        self.assertIn("E7", codes("گزارشتان با موفقیت ثبت شد."))

    def test_e8_error_word(self):
        self.assertIn("E8", codes("خطا در ارتباط با سرور"))

    def test_e9_field_error(self):
        self.assertIn("E9", codes("شمارهٔ موبایل باید با ۰۹ شروع شود", "field_error"))
        self.assertIn("E9", codes("وارد کردن کد تخفیف الزامی است"))

    def test_e10_snackbar(self):
        self.assertIn("E10", codes("ذخیره شد!", "snackbar"))

    def test_e11_e12_tooltip(self):
        self.assertIn("E11", codes("از اینجا موقعیت مکانی‌تان را به اشتراک بگذارید", "tooltip"))
        self.assertEqual(fix("می‌توانید موقعیت مکانی زنده‌تان را به اشتراک بگذارید.", "tooltip"),
                         "می‌توانید موقعیت مکانی زنده‌تان را به اشتراک بگذارید")

    def test_e13_e14(self):
        self.assertIn("E13", codes("آیا مطمئنید که می‌خواهید این مکان را حذف کنید؟"))
        self.assertIn("E14", codes("برای ادامه اینجا کلیک کنید"))

    def test_e15_toggle(self):
        self.assertIn("E15", codes("نمایش به‌صورت میان‌بر؟", "toggle"))

    def test_e16_sms(self):
        long_sms = "کاربر گرامی، " + "قسط این ماه وام خرید شما سررسید شده است. " * 6
        self.assertIn("E16", codes(long_sms, "sms"))


class Warnings(unittest.TestCase):
    def test_a4_separator(self):
        self.assertIn("A4", codes("مبلغ ۲۷۰۰۰ تومان است."))
        self.assertNotIn("A4", codes("کد تأیید: ۴۸۲۱۹۰"))
        self.assertNotIn("A4", codes("سال ۱۴۰۳"))

    def test_a7_ordinal_day(self):
        self.assertIn("A7", codes("تحویل سوم فروردین ۱۴۰۲"))
        self.assertIn("A7", codes("تحویل ۳ام دی"))

    def test_a9_amount_words(self):
        self.assertIn("A9", codes("هزینه ۲۰ هزار تومان است."))

    def test_a10_units(self):
        self.assertIn("A10", codes("فاصله ۱۵ km است."))
        self.assertIn("A10", codes("فاصله ۱۵ کم است."))

    def test_a11_sentence_starts_with_digit(self):
        self.assertIn("A11", codes("۳ سفارش ثبت شد."))
        self.assertNotIn("A11", codes("۱- آدرس را وارد کنید."))

    def test_b6_ranges(self):
        self.assertIn("B6", codes("از ساعت ۹ - ۱۸ پاسخ می‌دهیم."))
        self.assertIn("B6", codes("تحویل ۵ - ۷ شهریور"))

    def test_glossary_bureaucratic(self):
        self.assertIn("G", codes("حسابتان فعال می‌باشد."))
        self.assertIn("G", codes("لطفاً اطلاعات را وارد نمایید."))

    def test_glossary_auto_spelling(self):
        self.assertEqual(fix("جستجو در جزییات"), "جست‌وجو در جزئیات")
        self.assertEqual(fix("تایید مبدا"), "تأیید مبدأ")
        self.assertEqual(fix("لطفا بر روی دکمه بزنید"), "لطفاً روی دکمه بزنید")
        self.assertEqual(fix("الآن بخرید"), "الان بخرید")
        self.assertIn("G", codes("افزودن مکان", "button"))
        self.assertIn("G", codes("بیش از ۱۰ میلیون کاربر دارد."))
        self.assertNotIn("G", codes("مشاهدهٔ جزئیات", "button"))
        self.assertNotIn("G", codes("چنانچه پرداخت نکنید، سفارش لغو می‌شود."))

    def test_exclamation_negative(self):
        self.assertIn("H7", codes("پرداخت انجام نشد!"))
        self.assertNotIn("H7", codes("ممنونیم! گزارشتان ثبت شد."))


class HouseStyle(unittest.TestCase):
    def test_c9_dar_hal_is_general(self):
        self.assertEqual(fix("در حال بررسی درخواستتان هستیم…"), "درحال بررسی درخواستتان هستیم…")
        self.assertEqual(fix("درحال‌ بررسی"), f"درحال{Z}بررسی")
        self.assertEqual(fix("در حال بررسی", "badge"), f"درحال{Z}بررسی")
        self.assertEqual(fix("درحال بررسی", "label"), f"درحال{Z}بررسی")
        self.assertEqual(fix("در حال حاضر فعال نیست."), f"درحال{Z}حاضر فعال نیست.")
        self.assertEqual(fix("در حالی که منتظرید"), "در حالی که منتظرید")
        self.assertEqual(fix("در حالت بسته"), "در حالت بسته")

    def test_zero_pad(self):
        cfg = P.Config(zero_pad_hours=True)
        self.assertEqual(P.apply_auto("ساعت ۸:۴۵", "", cfg, GLOSSARY, MASKER), "ساعت ۰۸:۴۵")

    def test_time_24h(self):
        cfg = P.Config(time_24h=True)
        self.assertIn("H4", codes("ساعت ۸ صبح", cfg=cfg))

    def test_ezafe_style(self):
        self.assertIn("H1", codes(f"شماره{Z}ی موبایل"))
        cfg = P.Config(ezafe_style="ye")
        self.assertIn("H1", codes("شمارهٔ موبایل", cfg=cfg))

    def test_currency(self):
        cfg = P.Config(currency="تومان")
        self.assertIn("H8", codes("مبلغ ۲۰٬۰۰۰ ریال است.", cfg=cfg))


class Count(unittest.TestCase):
    def test_persian_sms_segments(self):
        enc, units, seg = P.sms_info("س" * 70)
        self.assertEqual((enc, units, seg), ("UCS-2", 70, 1))
        enc, units, seg = P.sms_info("س" * 71)
        self.assertEqual(seg, 2)
        enc, units, seg = P.sms_info("س" * 201)
        self.assertEqual(seg, 3)

    def test_gsm(self):
        enc, units, seg = P.sms_info("Your code is 482190")
        self.assertEqual((enc, seg), ("GSM-7", 1))


class Terms(unittest.TestCase):
    def test_drift(self):
        items = [P.Item("ورود به اپلیكیشن"), P.Item("لاگین"), P.Item("ورود")]
        rep = P.terms_report(items, P.load_groups())
        groups = {g["group"]: g for g in rep}
        self.assertIn("ورود", groups)


class Idempotent(unittest.TestCase):
    def test_fix_is_stable(self):
        samples = [
            "هزینهٔ ارسال: ۲۷٬۰۰۰ تومان",
            "لطفاً اتصال اینترنت را بررسی و دوباره تلاش کنید.",
            f"سفارش‌های لغوشده و پیام‌های ارسال{Z}شده",
            "٪۷۰ تخفیف تا ۵ مرداد ۱۴۰۵",
        ]
        for s in samples:
            self.assertEqual(fix(s), s, s)
            self.assertEqual(fix(fix(s)), fix(s))


class Regressions(unittest.TestCase):
    """False positives found by running Pasban on its own documentation."""

    def test_dotfiles_keep_space(self):
        self.assertEqual(fix("فایل‌های CONTENT.md و .pasban.json را بخوانید"),
                         "فایل‌های CONTENT.md و .pasban.json را بخوانید")

    def test_english_commas_untouched(self):
        s = "متن (first use, no content), onboarding و بقیه"
        self.assertEqual(fix(s), s)

    def test_placeholder_ellipsis(self):
        self.assertEqual(fix("«روی … بزنید» در اپلیکیشن"), "«روی … بزنید» در اپلیکیشن")
        self.assertEqual(fix("کم‌شنوا است ..."), "کم‌شنوا است…")

    def test_plural_after_non_joining(self):
        self.assertEqual(fix("پاک کردن فیلترها"), "پاک کردن فیلترها")
        self.assertEqual(fix("کالا ها"), "کالاها")

    def test_glossary_precision(self):
        self.assertNotIn("G", codes("رنگ، جهت و شکل تنها نشانه نیستند."))
        self.assertIn("G", codes("جهت ادامه، روی دکمه بزنید."))
        self.assertNotIn("G", codes("عدم قطعیت را نشان بدهید."))
        self.assertIn("G", codes("در صورت عدم پرداخت، سفارش لغو می‌شود."))
        self.assertNotIn("G", codes("کاهش قیمت نسبت به ماه قبل"))
        self.assertIn("G", codes("لطفاً نسبت به پرداخت قسط اقدام کنید."))

    def test_plural_after_number(self):
        self.assertIn("N1", codes("۵ سفارش‌ها در راه است."))
        self.assertIn("N1", codes("%d سفارش ها"))
        self.assertNotIn("N1", codes("۵ سفارش در راه است."))

    def test_code_extraction_pairs_quotes(self):
        import tempfile
        src = 'const a = t("checkout.subtitle");\n<button>پرداخت کنید</button>\n<Toast message="سفارش با موفقیت ثبت شد!" />\n'
        with tempfile.NamedTemporaryFile("w", suffix=".tsx", delete=False, encoding="utf-8") as f:
            f.write(src)
        try:
            texts = [i.text for i in P.extract_file(f.name)]
        finally:
            os.unlink(f.name)
        self.assertEqual(texts, ["پرداخت کنید", "سفارش با موفقیت ثبت شد!"])

    def test_be_jay_place(self):
        self.assertEqual(fix("به جای دیگر ارجاع ندهید"), "به جای دیگر ارجاع ندهید")
        self.assertEqual(fix("به جای رمز عبور"), f"به{Z}جای رمز عبور")


class RealProductRegressions(unittest.TestCase):
    """False positives found by running Pasban on a real product's strings (examples are generic)."""

    def test_comparative_after_non_joining(self):
        for s in ("عدد بالاتر یعنی فروش بیشتر", "زودتر از موعد", "جدیدترین درخواست"):
            self.assertEqual(fix(s), s, s)
        self.assertEqual(fix("بالا تر"), "بالاتر")
        self.assertEqual(fix("بزرگ تر"), f"بزرگ{Z}تر")

    def test_participle_used_as_verb(self):
        for s in ("منبع انتخاب شده؛ اتصال را کامل کنید.",
                  "تا وقتی این قدم‌ها کامل نشده، عددها ناقص‌اند.",
                  "این فاکتور قبلاً ثبت شده",
                  "هنوز دریافت نشده",
                  "شماره‌ای را که در همین فروشگاه ثبت شده وارد کنید."):
            self.assertEqual(fix(s), s, s)
        self.assertEqual(fix("سفارش‌های لغو شده"), "سفارش‌های لغوشده")

    def test_code_fragments_are_skipped(self):
        s = "مورد ثبت نشد؛ خطای هر ردیف را ببینید.` : ''}"
        self.assertEqual(fix(s), s)
        self.assertEqual(codes('روز سررسید` : r.daysLeft === 0 ? "امروز" : "فردا"'), set())

    def test_step_counter_is_not_a_sentence(self):
        self.assertNotIn("A11", codes("۱ از ۷: نام فروشگاه را بنویسید."))
        self.assertIn("A11", codes("۳ سفارش ثبت شد."))

    def test_plural_noun_ending_in_iman(self):
        self.assertNotIn("C4w", codes("مرجع شرکت حکیمان طب"))

    def test_percent_share_takes_plural(self):
        self.assertNotIn("N1", codes("٪۹۶ متن‌ها با «شما» حرف می‌زنند."))
        self.assertIn("N1", codes("۵ سفارش‌ها در راه است."))


if __name__ == "__main__":
    unittest.main(verbosity=1)
