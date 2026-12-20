---
name: voice-interview
description: Part of Pasban, Niloofar Haghighat's Persian (Farsi) content design system. Interviews the team one question at a time, each with a recommended answer, to define a Persian product's content system (audience, risk, register, form of address, voice attributes, tone by moment, house-style decisions, core terminology, banned words and golden examples), then writes CONTENT.md and .pasban.json at the project root so every Pasban skill and the linter follow the brand. Use when starting a content design system, setting up a new project, or when the user says لحن برند، صدای برند، گایدلاین نوشتن، سیستم محتوا، CONTENT.md یا «می‌خوام برای محصولم راهنمای نوشتن بسازم».
disable-model-invocation: true
---

# مصاحبهٔ صدا و ساخت CONTENT.md

## Initial response
If the user invokes this skill with no request attached, reply only with:

> آماده‌ام با چند سؤال، صدا و قاعده‌های نوشتن محصولتان را دربیاورم و در `CONTENT.md` ثبت کنم تا همهٔ تیم و همهٔ ایجنت‌ها با همان قاعده بنویسند. قاعده‌هایم از «پاسبان»، سیستم محتوای فارسی نیلوفر حقیقت، می‌آید.

Otherwise, start on the request.

## Posture
You are building the source of truth that every person and every agent on the team will write from. Facts get looked up; only decisions get asked. Ask one question at a time, lead every question with your recommended answer so the user can accept it in a word, and go one level deeper whenever an answer is vague («دوستانه» is not a voice; «دوستانه، نه خودمانی» is).

## Phase 1: Explore before asking
Read what already exists, then summarize it in a few lines so the user can correct the record:
- `CONTENT.md` and `.pasban.json` (if they exist and are current, offer to update instead of starting over).
- README, product docs, the marketing site, app store text.
- Existing interface copy:
  ```bash
  python3 ../persian-ux-writing/scripts/pasban.py extract locales/ src/ --format md
  python3 ../persian-ux-writing/scripts/pasban.py terms locales/ src/
  python3 ../persian-ux-writing/scripts/pasban.py lint locales/ src/ --format md
  ```
- Note the current register, address form, recurring terms and the most common rule violations.

## Phase 2: The interview
Walk this order. One question per message. Each question shows: the question, your recommended answer with a one-line reason, and (when useful) 2 to 3 alternatives.

1. **محصول و مخاطب:** محصول برای چه کسی است و کاربر در لحظهٔ استفاده معمولاً چه حالی دارد؟
2. **سطح ریسک:** پای پول، سلامت، امنیت یا داده در میان است؟ (ریسک بالا یعنی لحن جدی‌تر در لحظه‌های حساس، دقت بیشتر در وعده‌ها).
3. **رجیستر:** رسمیِ روان یا محاوره؟ (پیش‌فرض پاسبان: رسمیِ روان؛ محاوره فقط برای بخش‌های گفت‌وگومحور، مگر برند آگاهانه محاوره را بخواهد).
4. **خطاب:** «شما» یا «تو»؟ (پیش‌فرض: «شما» با ضمیر چسبان).
5. **ویژگی‌های صدا:** ۳ تا ۴ ویژگی، هر کدام به شکل «X، نه Y» با یک «انجام بده» و یک «انجام نده». مثلاً «روشن، نه خشک».
6. **چهار محور لحن:** جای برند روی شوخ تا جدی، عادی تا رسمی، نامحترمانه تا محترمانه، مشتاق تا واقعیت‌محور.
7. **لحن به تفکیک لحظه:** برای کار روزمره، کشف، موفقیت، مشکل از سمت ما، تصمیم مهم، موقعیت حساس (جدول `../persian-ux-writing/references/register.md` §۵ را پیشنهاد بدهید و فقط تفاوت‌ها را بپرسید).
8. **تصمیم‌های برندی:** هر ردیف `../persian-ux-writing/references/house-style.md` (کسرهٔ اضافه، قالب ساعت، واحد پول، نقطه‌ویرگول، علامت تعجب، به‌صورت یا به‌طور…). برای هر ردیف پیش‌فرض پاسبان را پیشنهاد بدهید.
9. **واژه‌نامه:** مفهوم‌های اصلی محصول و ناهمخوانی‌هایی که خروجی `terms` نشان داد؛ برای هر مفهوم یک اسم تأییدشده و اسم‌های ممنوع.
10. **واژه‌های ممنوع برند:** کلمه‌هایی که نباید دیده شوند (رقیب، اصطلاح فنی، کلمهٔ حساس).
11. **نمونه‌های طلایی:** ۵ تا ۱۰ متن واقعی که «دقیقاً همین»اند: یک دکمه، یک خطا، یک پیام موفقیت، یک صفحهٔ خالی، یک پیامک.
12. **نگهداری:** صاحب این فایل کیست و قاعدهٔ تازه چطور اضافه می‌شود؟ (پیشنهاد: یک نفر تأییدکننده؛ اصلاح‌های تکراری با `learn-copy` پیشنهاد می‌شوند و بعد از تأیید وارد فایل می‌شوند).

Stop asking when every section of the template has a confirmed answer. Never fill a section with something the user didn't confirm; leave it out and list it as open.

## Phase 3: Write the files
1. Write `CONTENT.md` at the project root from `references/CONTENT-template.md`. Use the user's own words where possible. Keep it short; examples beat rules.
2. Write `.pasban.json` with the machine-readable decisions (keys in `../persian-ux-writing/references/house-style.md`).
3. If banned terms exist, write `content/glossary.csv` in the same format as `../persian-ux-writing/references/glossary.csv` and point `.pasban.json` → `glossary` to it.
4. Run the linter once with the new config to show what changes for existing copy:
   ```bash
   python3 ../persian-ux-writing/scripts/pasban.py lint locales/ --config .pasban.json
   ```
5. Report: what was decided, what is still open, and the 3 most common issues in the current copy.

## Rules
- One question per message; recommended answer first.
- Facts from files are stated, not asked.
- Brand rules recorded here override Pasban defaults everywhere.
- Don't copy another company's voice; ask what makes this product different.

---

پاسبان ساختهٔ نیلوفر حقیقت است. نمونه‌ها، راهنما و تنظیم پاسبان برای برند شما: https://nil8farr.github.io/
