# پاسبان

**اسکیل‌های یوایکس رایتینگ فارسی برای ایجنت‌های هوش مصنوعی**

ساختهٔ [نیلوفر حقیقت](https://nil8farr.github.io/)؛ ۷ سال یوایکس رایتینگ، سازندهٔ سیستم محتوا و دستیار نوشتن هوش مصنوعی اسنپ.

> Persian (Farsi) UX writing skills for AI agents (Claude Code, Cursor, Codex, ChatGPT), with an offline Persian copy linter.

بیشتر تیم‌های محصول مشکل نوشتن ندارند، مشکل سیستم دارند. وقتی هر کس با هوش مصنوعیِ خودش متن می‌نویسد، نتیجه «خطایی رخ داده است»، «آیا مطمئنید…؟» و یک مفهوم با سه اسم در سه صفحه است.

پاسبان قاعده‌های یک سیستم محتوای فارسی را، با دلیل و مثال درست و نادرست، به ایجنت‌ها می‌دهد. یک غلط‌یاب آفلاین هم اشتباه‌های نگارشی را بدون هوش مصنوعی پیدا و اصلاح می‌کند. برای دیزاینر، برنامه‌نویس، یوایکس رایتر و مدیر محصول.

## نصب

```bash
npx skills@latest add nil8farr/pasban
```

در Claude Code، به‌صورت پلاگین:

```
/plugin marketplace add nil8farr/pasban
/plugin install pasban@pasban
```

در پلاگین، دستورها پیشوند دارند؛ مثلاً `/pasban:review-copy`.

در Claude.ai یا ChatGPT: پوشهٔ هر اسکیل را فشرده کنید و در بخش Skills بارگذاری کنید. `persian-ux-writing` پایهٔ بقیهٔ اسکیل‌هاست و همیشه لازم است.

## شروع در سه قدم

1. **سیستم را تعریف کنید:** `/voice-interview` با چند سؤال، `CONTENT.md` و `.pasban.json` برند شما را می‌سازد. بدون آن، پاسبان با پیش‌فرض‌های خودش کار می‌کند.
2. **بنویسید:** از ایجنت متن بخواهید و بگویید کجای محصول است و چه کسی می‌خواندش؛ اسکیل مناسب خودش به کار می‌افتد.
3. **بازبینی کنید:** `/review-copy` برای یک صفحه، و `/audit-strings` برای کل محصول با مسیر کد یا فایل‌های ترجمه.

## اسکیل‌ها

<div dir="rtl">

| گروه | اسکیل‌ها |
|---|---|
| پایه | `persian-ux-writing`: نوشتن، بازنویسی و بازبینی هر متن رابط |
| موقعیت‌ها (خودکار) | `error-message`، `forms-and-flows`، `empty-states-and-onboarding`، `notifications-and-sms`، `pricing-and-money`، `ai-ux-copy`، `accessible-copy`، `name-and-structure`، `localize-fa`، `ux-vocabulary` |
| دستورها | `/voice-interview` تعریف صدا، `/review-copy` بازبینی با حکم، `/break-copy` تست بدترین حالت، `/audit-strings` آدیت کل محصول، `/learn-copy` تبدیل اصلاح‌ها به قاعده، `/ask-pasban` انتخاب اسکیل |

</div>

## غلط‌یاب

غلط‌یاب پاسبان (`pasban.py`) با پایتون ۳.۹ به بالا، بدون وابستگی و بدون اینترنت کار می‌کند:

```bash
cd skills/persian-ux-writing/scripts
python3 pasban.py lint locales/fa.json src/
python3 pasban.py fix locales/fa.json --out locales/fa.fixed.json
python3 pasban.py count --channel sms --text "کد تأیید: ۴۸۲۱۹۰"
python3 pasban.py rules
```

- **اصلاح خودکار:** «ی» و «ک» عربی، ارقام فارسی، نیم‌فاصله، جای ٪ و +، گیومه، سه‌نقطه و فاصله‌گذاری نشانه‌ها.
- **هشدار:** «خطا»، «با موفقیت»، «آیا مطمئنید»، دکمهٔ امری، پیامک بلند، ترجمه‌زدگی و ناهمخوانی با واژه‌نامهٔ برند.
- **فایل‌ها:** `json`، `xml` اندروید، `strings` آی‌اواس، `po`، `yaml`، `csv` و کد.

سنجش کیفیت با و بدون پاسبان در پوشهٔ `evals/` است.

## همکاری

اگر می‌خواهید پاسبان روی برند و واژه‌نامهٔ تیم شما تنظیم شود یا متن محصولتان آدیت شود، از [سایت نیلوفر](https://nil8farr.github.io/) یا [لینکدین](https://www.linkedin.com/in/niloofar-eslami-haghighat/) پیام بدهید.

## لایسنس

کد: [MIT](LICENSE) · محتوا: [CC BY 4.0](LICENSE-CONTENT.md)؛ استفاده و تغییر آزاد است، به شرط ذکر نام و لینک پاسبان.
