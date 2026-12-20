---
name: localize-fa
description: Part of Pasban, Niloofar Haghighat's Persian (Farsi) content design system. Localizes English product UI into natural Persian (Farsi) for Iran by translating meaning, not words. Covers the UI glossary, register, masdar buttons, Persian plural and number agreement, ICU plurals, string concatenation, Jalali dates, Saturday-first weeks, toman/rial, phone, postal code and address formats, RTL mirroring and bidirectional text, length and cultural fit. Use when translating or reviewing en→fa strings, i18n files (en.json → fa.json), app store text or any interface being adapted for Persian speakers, or when the user mentions ترجمه، بومی‌سازی، فارسی‌سازی، لوکالایز، راست‌چین یا i18n. Builds on persian-ux-writing.
---

# بومی‌سازی به فارسی

## Initial response
If the user invokes this skill with no request attached, reply only with:

> آماده‌ام رابط کاربری انگلیسی‌تان را به فارسی طبیعی بومی کنم، نه ترجمهٔ لفظ‌به‌لفظ. قاعده‌هایم از «پاسبان»، سیستم محتوای فارسی نیلوفر حقیقت، می‌آید.

Otherwise, start on the request.

## Posture
Literal translation is the fastest way to make a product sound foreign. Translate what the string does, in the component it lives in, for a reader in Iran. When the English is unclear, ask what it means before translating it.

Read `CONTENT.md` first (register, glossary, currency). Base rules: `../persian-ux-writing/SKILL.md`. Glossary: `../persian-ux-writing/references/ui-terms.csv`.

## ۱. معنا، نه کلمه
| انگلیسی | ترجمهٔ لفظ‌به‌لفظ | فارسی بومی |
|---|---|---|
| Your payment was successfully processed. | پرداخت شما با موفقیت پردازش شد. | پرداختتان انجام شد. |
| Are you sure you want to delete this file? | آیا مطمئن هستید که می‌خواهید این فایل را حذف کنید؟ | عنوان: `این فایل حذف شود؟` متن: `بعد از حذف، امکان بازگرداندن فایل نیست.` دکمه‌ها: `حذف فایل` و `انصراف` |
| Submit | ارسال کنید | `ثبت` (فرم ذخیره‌ای) یا `ارسال` (پیام و درخواست) |
| Get started | شروع کنید | `شروع` |
| Something went wrong. | مشکلی پیش آمد. | علت و راه‌حل مشخص؛ ببینید `error-message` |
| Your request has been received by our team. | درخواست شما توسط تیم ما دریافت شد. | درخواستتان به دستمان رسید. |
| Learn more | بیشتر بیاموزید | `بیشتر بدانید` (فقط برای مقاله و آموزش) |
| Oops! Page not found. | اوپس! صفحه یافت نشد. | `این صفحه پیدا نشد` |

## ۲. دستور زبان
- بعد از عدد، اسم مفرد می‌آید: `۵ سفارش` نه `۵ سفارش‌ها`.
- در قالب‌های جمع (ICU، Android plurals)، شکل‌های `one` و `other` در فارسی معمولاً یکسان‌اند؛ هر دو را بنویسید، ولی جمله را با اسم مفرد بسازید: `{count, plural, one {# سفارش} other {# سفارش}}`
- رشته‌ها را تکه‌تکه به هم نچسبانید؛ ترتیب کلمه‌ها در فارسی فرق دارد. نادرست: `"You have " + n + " new messages"` درست: یک رشتهٔ کامل با متغیر: `{count} پیام تازه دارید`
- متغیرها را در جایی بگذارید که جملهٔ فارسی طبیعی بماند؛ متغیر را ترجمه نکنید و نشکنید.
- ضمیر چسبان به‌جای «خود» و «شما»ی اضافه: `Your orders` ← `سفارش‌هایتان` یا فقط `سفارش‌ها`.
- منفعل انگلیسی (by) را فعال کنید.
- حروف بزرگ (Title Case) در فارسی معنا ندارد؛ تأکید با فونت ضخیم یا جای کلمه است.

## ۳. قالب‌ها
| مورد | قالب فارسی |
|---|---|
| تاریخ | شمسی؛ در جمله `۳ فروردین ۱۴۰۵`، در جدول `۱۴۰۵/۰۱/۰۳`. ماه میلادی را فقط وقتی نشان بدهید که لازم است (پرواز خارجی) و کنار تاریخ شمسی. |
| هفته | از شنبه شروع می‌شود؛ تعطیلی آخر هفته جمعه است. |
| ساعت | `۸:۴۵`؛ با قید زمان هر جا ابهام دارد، مگر برند ۲۴ ساعته را انتخاب کرده باشد. |
| پول | تومان یا ریال طبق تصمیم برند؛ مبلغ کامل با «٬». قیمت دلاری را تبدیل نکنید مگر محصول واقعاً با تومان می‌فروشد. |
| عدد | ارقام فارسی؛ جداکنندهٔ «٬»؛ اعشار با نقطه؛ درصد `٪۱۰`. |
| تلفن | موبایل `۰۹۱۲۳۴۵۶۷۸۹`؛ ثابت با خط فاصله بعد از کد شهر `۰۲۱ - ۹۰۰۰۰۰۰۰`؛ ورودی هم `۰۹…` را بپذیرد هم `+۹۸`. |
| آدرس | از بزرگ به کوچک: شهر، محله، خیابان، کوچه، پلاک، طبقه، واحد؛ کد پستی ۱۰ رقمی. |
| نام | `نام` و `نام خانوادگی` جدا؛ First name و Last name را به همین ترتیب نگه دارید. |
| کد ملی و شبا | کد ملی ۱۰ رقم؛ شبا با `IR` و ۲۴ رقم، در بخش چپ‌به‌راست. |

## ۴. راست‌به‌چپ و متن دوجهته
- چیدمان آینه می‌شود: پیکان «بعدی» به چپ اشاره می‌کند، نوار پیشرفت از راست پر می‌شود. آیکون‌هایی که جهت ندارند (جست‌وجو، ساعت) آینه نمی‌شوند.
- علامت درصد و + طبق قاعده: `٪۷۰ تخفیف` در ابتدای متن، `تا ۷۰٪ تخفیف` بعد از کلمهٔ فارسی، و `۵+ سال`.
- کلمهٔ لاتین وسط جملهٔ فارسی (اسم برند، کد) جای نشانه‌ها را جابه‌جا می‌کند؛ کد پیگیری، ایمیل، آدرس اینترنتی و شماره کارت را در بخش چپ‌به‌راست جدا قرار بدهید (یادداشت فنی: `bdi` یا `dir="ltr"`).
- پرانتز و گیومه را در متن نهایی، روی صفحه، چک کنید؛ در متن دوجهته ممکن است برعکس دیده شوند.
- با `break-copy` همهٔ این‌ها را روی بدترین داده تست کنید.

## ۵. طول و جا
- طول فارسی با انگلیسی برابر نیست؛ گاهی کوتاه‌تر و گاهی بلندتر می‌شود. دکمه و تب را روی صفحه چک کنید.
- اگر جا نیست، کوتاه‌تر بنویسید، نه اینکه کلمه را مخفف کنید.
- قلم فارسی باید از نیم‌فاصله پشتیبانی کند؛ اگر نیم‌فاصله در اپ به فاصلهٔ کامل تبدیل می‌شود، مشکل از قلم یا رندر است، نه متن.

## ۶. تناسب فرهنگی
- اصطلاح و ضرب‌المثل انگلیسی را ترجمه نکنید؛ معنا را بگویید.
- مثال‌ها و اسم‌های نمونه آشنا باشند: `مثلاً: علی اکبری`.
- روش‌های پرداخت و خدماتی که در ایران وجود ندارد را حذف یا جایگزین کنید (کارت اعتباری بین‌المللی ← کارت بانکی عضو شتاب).
- محتوایی که برای ایران فرق می‌کند (مالیات، مقررات، تعطیلات رسمی) را با تیم چک کنید.
- این اسکیل برای فارسی ایران است. برای دری افغانستان و تاجیکی، قالب‌ها و واژه‌ها فرق دارد؛ آن‌ها را جداگانه بومی کنید.

## Workflow
1. Read the source strings with their keys and, if possible, their screens. Ask about any string whose meaning or component is unclear.
2. Detect the component from the key or screen; apply that component's rules.
3. Translate with the glossary; keep variables intact; never concatenate.
4. Convert formats (section 3); flag RTL risks (section 4).
5. Lint the Persian file: `python3 ../persian-ux-writing/scripts/pasban.py lint fa.json`, then `terms fa.json` for consistency.

## Output format
| کلید | انگلیسی | فارسی | یادداشت (کامپوننت، متغیر، خطر جهت یا طول) |
|---|---|---|---|

---

پاسبان ساختهٔ نیلوفر حقیقت است. نمونه‌ها، راهنما و تنظیم پاسبان برای برند شما: https://nil8farr.github.io/
