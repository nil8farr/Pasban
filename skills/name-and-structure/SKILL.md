---
name: name-and-structure
description: Part of Pasban, Niloofar Haghighat's Persian (Farsi) content design system. Names things in Persian (Farsi) products, covering features, menu and navigation items, tabs, sections, statuses and state labels, categories and settings. Builds a terminology list with one approved name per concept, banned alternatives and short definitions, and detects terminology drift across the codebase. Use when choosing or reviewing names, labels in navigation, order or transaction statuses, or when the user mentions اسم فیچر، نام‌گذاری، منو، تب، وضعیت سفارش، واژه‌نامه، ترمینولوژی یا «یک چیز با چند اسم». Builds on persian-ux-writing.
---

# نام‌گذاری و ساختار

## Initial response
If the user invokes this skill with no request attached, reply only with:

> آماده‌ام برای فیچرها، منوها، تب‌ها و وضعیت‌های محصولتان اسم پیدا کنم و فهرست واژه‌های تأییدشده بسازم. قاعده‌هایم از «پاسبان»، سیستم محتوای فارسی نیلوفر حقیقت، می‌آید.

Otherwise, start on the request.

## Posture
Names teach users how the product works. When one concept has three names, users can't build a clear picture of the product, and the team (support, design, product) loses a shared language. Naming is a system decision, not a copy tweak: one concept, one name, everywhere, and a written record of the decision.

Read `CONTENT.md` first; its glossary wins. Base rules: `../persian-ux-writing/references/components.md` (پیمایش و نمایش).

## ۱. پیش از ساختن اسم تازه
1. متن‌های موجود را بگردید؛ شاید این مفهوم همین حالا اسم دارد:
   ```bash
   python3 ../persian-ux-writing/scripts/pasban.py terms locales/ src/
   python3 ../persian-ux-writing/scripts/pasban.py extract locales/ src/
   ```
2. واژه‌نامهٔ `CONTENT.md` و `../persian-ux-writing/references/ui-terms.csv` را ببینید.
3. بپرسید: کاربر خودش این چیز را چه صدا می‌زند؟ (تیکت‌های پشتیبانی، نظرهای کاربران و جست‌وجوهای داخل اپ بهترین منبع‌اند).

## ۲. توصیفی یا برندی؟
| نوع اسم | کِی | نمونه |
|---|---|---|
| توصیفی (پیش‌فرض) | تقریباً همیشه؛ مخصوصاً در منو، تب و تنظیمات | `سفارش‌های زمان‌بندی‌شده`، `کیف پول` |
| برندی یا خلاقانه | فقط برای قابلیت بزرگی که مارکتینگ جداگانه معرفی‌اش می‌کند، و همیشه با توضیح توصیفی کنارش | `[اسم برندی]: خرید قسطی` |

- آزمون: کاربر تازه، فقط با دیدن اسم، می‌تواند حدس بزند داخلش چیست؟
- واژهٔ آشنای کاربر به معادل ناآشنا ترجیح دارد: `حساب کاربری` نه `نمایه`؛ اگر کاربر «آپلود» را بیشتر می‌شناسد تا «بارگذاری»، همان را انتخاب و ثبت کنید.
- برای جایی که فقط خود کاربر را نشان می‌دهد، ترکیب «[نام برند] من» هم ممکن است.

## ۳. منو، تب و ناوبری
- تب روشن، ترجیحاً یک‌کلمه‌ای و با الگوی یکسان: `درحال‌بررسی` و `بررسی‌شده`، نه `درحال‌بررسی` و `تمام شد`.
- آیتم‌های منو اسم‌اند، نه فعل: `تنظیمات`، `سفارش‌ها`، `پشتیبانی`.
- «سایر» و «بیشتر» را فقط وقتی به کار ببرید که واقعاً راه دیگری نیست.
- مسیر راهنما با پیکان: `خانه > سفارش‌ها > گزارش‌گیری`
- اسم صفحه با اسم دکمه یا آیتمی که به آن می‌رسد یکی باشد.
- در دستورالعمل‌ها، بخش را با همان اسمی که در رابط دیده می‌شود و داخل گیومه بیاورید: `در بخش «سفارش‌ها» ببینید`.

## ۴. وضعیت‌ها
- وضعیت عبارت است و حداکثر ۲ کلمه، بدون فعل کنشی؛ ساختار همهٔ وضعیت‌های یک فهرست یکسان است.
- برای وضعیت از صفت مفعولی مرکب یا «درحال‌» با نیم‌فاصله استفاده کنید: `درحال‌آماده‌سازی`، `ارسال‌شده`، `تحویل‌شده`، `لغوشده`.
- وضعیت‌های نزدیک به هم را دقیق جدا کنید: `غیرفعال` (برگشت‌پذیر) و `مسدود` (دائمی).
- هر وضعیت در صفحهٔ جزئیات دلیل و قدم بعدی دارد. درست: `در انتظار تأیید بانک؛ معمولاً تا ۲ ساعت طول می‌کشد.`
- برای هر وضعیت، اسم دسترس‌پذیر کامل هم بنویسید (ببینید `accessible-copy`).

| وضعیت | برچسب | توضیح در جزئیات |
|---|---|---|
| ثبت شد، هنوز پرداخت نشده | پرداخت‌نشده | `برای نهایی شدن سفارش، تا ۳۰ دقیقهٔ دیگر پرداخت کنید.` |
| آماده‌سازی شروع شد | درحال‌آماده‌سازی | `فروشگاه سفارشتان را آماده می‌کند.` |
| ارسال شد | ارسال‌شده | `کد رهگیری مرسوله: [کد]` |
| لغو شد | لغوشده | `مبلغ تا ۷۲ ساعت به کیف پولتان برمی‌گردد.` |

(عددها نمونه‌اند).

## ۵. فهرست واژه‌های تأییدشده
خروجی هر تصمیم نام‌گذاری یک ردیف در واژه‌نامهٔ `CONTENT.md` است:

| مفهوم | اسم تأییدشده | اسم‌های ممنوع | تعریف کوتاه | کجا دیده می‌شود |
|---|---|---|---|---|
| حساب کاربر | حساب کاربری | اکانت، پروفایل، نمایه | جایی که اطلاعات شخصی، تنظیمات و امنیت حساب مدیریت می‌شود | منوی اصلی، صفحهٔ تنظیمات، پیامک‌های امنیتی |

- اگر برند لینتر را به کار می‌برد، اسم‌های ممنوع را با رفتار `warn` به CSV واژه‌نامهٔ برند اضافه کنید تا خودکار پیدا شوند.

## Workflow
1. Clarify what is being named: what it does, who sees it, where it appears, what it sits next to.
2. Search existing names (`terms`, `extract`) and the glossary.
3. Propose 3 to 5 options. For each give one line on clarity, consistency with neighbors and length.
4. Recommend one. Write the glossary row with banned alternatives.
5. List every place the new name must replace an old one.

## Output format
| گزینه | چرا خوب است | ریسک |
|---|---|---|

Then the glossary row, and the list of places to update.

---

پاسبان ساختهٔ نیلوفر حقیقت است. نمونه‌ها، راهنما و تنظیم پاسبان برای برند شما: https://nil8farr.github.io/
