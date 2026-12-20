---
name: break-copy
description: Part of Pasban, Niloofar Haghighat's Persian (Farsi) content design system. Stress-tests Persian (Farsi) copy and RTL layouts with realistic worst-case data such as long Persian names, ZWNJ and Arabic-letter input, Latin digits typed by users, huge amounts in rial, zero, one and many counts, mixed Persian and Latin text (brand names, tracking codes, IBAN, URLs), Jalali edge dates, dynamic text in push and toasts, translation-length changes, 320px screens and 200% zoom. Renders demo vs worst case side by side where possible and reports every break with its fix. Use when the user asks to stress-test, find edge cases or «بدترین حالت را تست کن», or before shipping any Persian screen with dynamic data.
disable-model-invocation: true
---

# تست بدترین حالت متن

## Initial response
If the user invokes this skill with no request attached, reply only with:

> آماده‌ام بدترین دادهٔ واقعی را به متن و رابط فارسی‌تان بدهم و هر جا شکست، نشانتان بدهم. قاعده‌هایم از «پاسبان»، سیستم محتوای فارسی نیلوفر حقیقت، می‌آید.

Otherwise, start on the request.

## Posture
Demo data is chosen, usually without anyone noticing, to make the design look good: «علی رضایی»، «۲۵ هزار تومان»، سه سفارش. Real Persian data is longer, messier and bidirectional. Your job is to undo that choice one field at a time, with values a real user could produce, and to catch the copy problems that only appear with real data (plurals, concatenation, truncated meaning, flipped punctuation).

## Hard rules
1. **Plausible, never random.** Every value is something a real user could produce, or the real limit from the schema. «ببببببب» proves nothing.
2. **Change the data, not the component.** Feed worst cases through the same fixture, mock or props the demo uses.
3. **One dataset, many failures.** Spread different failures across rows, as real data does.
4. **Report before fixing.** Some breaks are design decisions (truncate or wrap?). List them, propose fixes, then stop until asked.
5. **The toggle is dev-only.** Never ship it.

## Workflow
### Phase 1: Map the surface
List every value the screen renders: field, source, type, limit (from validation, database or API), optional or not. Include counts, dates, amounts, statuses, button labels from data, push and SMS templates with variables.

### Phase 2: Build the worst case
Pick values from `references/CATALOG.md` for each field. Also cover the states that aren't one dataset: empty, exactly one, huge (1,000+), loading, error, offline.

### Phase 3: Show it
- In a project with a dev server: a dev-only switch (for example `?data=worst`) with segments `دادهٔ نمونه / بدترین حالت / خالی / یک مورد / ۱٬۰۰۰ مورد`.
- Without a project: one self-contained HTML file with `dir="rtl"` and both datasets.
Check at the real container width, at 320px, at 200% zoom and with the product's Persian font.

### Phase 4: Find the breaks
| آنچه می‌بینید | علت | راه‌حل |
|---|---|---|
| `۱ سفارش‌ها`، `۰ سفارش` | جمع ثابت در کد | اسم مفرد بعد از عدد؛ برای صفر، صفحهٔ خالی یا جملهٔ جدا |
| `شما ۵ پیام جدید داری` با دو رجیستر متفاوت | چسباندن رشته از چند تکه | یک رشتهٔ کامل با متغیر |
| جملهٔ بریده‌شده‌ای که معنایش عوض شده (`پرداخت انجام…`) | بریده‌شدن متن در جای حساس | متن کوتاه‌تر، یا بریدن اسم متغیر نه فعل |
| `۲۵۰,۰۰۰` یا `250000` کنار متن فارسی | قالب‌بندی عدد در کد نیست | قالب‌بندی با ارقام فارسی و «٬» |
| پرانتز، ٪ یا + جابه‌جا دیده می‌شود | متن دوجهته بدون جداسازی | جداسازی بخش لاتین و عددی (`bdi`، `dir="ltr"`) |
| کد پیگیری `AB-1234` برعکس خوانده می‌شود | رشتهٔ لاتین وسط جملهٔ فارسی | بخش چپ‌به‌راست جدا |
| نیم‌فاصله به فاصلهٔ کامل یا چسبیدن تبدیل شده | قلم یا رندر از U+200C پشتیبانی نمی‌کند | قلم درست یا رفع رندر |
| «ي» و «ك» در اسم کاربر، جست‌وجو پیدایش نمی‌کند | ورودی کاربر یکسان‌سازی نشده | یکسان‌سازی حروف و رقم قبل از ذخیره و جست‌وجو |
| رقم انگلیسی که کاربر تایپ کرده رد می‌شود | اعتبارسنجی فقط رقم فارسی را می‌پذیرد | پذیرش هر دو نوع رقم |
| عنوان پوش با اسم بلند کالا بریده شده | متن پویا در عنوان | متغیر به بدنه برود |
| دکمه دو خط شده | برچسب طولانی یا ترجمه | برچسب کوتاه‌تر؛ عرض از روی محتوا |
| پیامک با متغیر طولانی، چهار بخش شده | متغیر پیامک سقف ندارد | سقف برای متغیر و شمارش با `pasban.py count` |
| تاریخ میلادی کنار متن فارسی | قالب‌بندی تاریخ شمسی نیست | قالب‌بندی شمسی |

### Phase 5: Report
For each break: the field, the worst-case value, what broke (screenshot if available), whether it's a copy fix or a layout/code fix, and the proposed fix. Lint any rewritten copy with `../persian-ux-writing/scripts/pasban.py`.

## Output format
| # | فیلد | مقدار بدترین حالت | چه شکست | نوع (متن / چیدمان / کد) | راه‌حل |
|---|---|---|---|---|---|

Then: «کدام را اصلاح کنم؟» Fix only what the user selects.

---

پاسبان ساختهٔ نیلوفر حقیقت است. نمونه‌ها، راهنما و تنظیم پاسبان برای برند شما: https://nil8farr.github.io/
