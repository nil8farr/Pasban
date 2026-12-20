---
name: ask-pasban
description: Part of Pasban, Niloofar Haghighat's Persian (Farsi) content design system. Router over the Pasban skills for Persian (Farsi) product copy. Describe the situation and it recommends one skill, or one short sequence, from defining the voice to writing, testing, reviewing and learning. Use when unsure which Pasban skill fits, or when the user says «کدام اسکیل؟»، «از کجا شروع کنم؟» or «پاسبان چه کار می‌کند؟».
disable-model-invocation: true
---

# پاسبان: کدام اسکیل؟

Before describing or recommending a skill, read that skill's SKILL.md; the summaries here are for orientation only. Then recommend **one** skill (or one short sequence) for the user's situation, say why in one sentence, and name the skill they'll want next. Don't list the whole map back at them. Answer in the user's language (usually Persian).

## جریان اصلی: از تعریف صدا تا انتشار
1. **تعریف سیستم:** محصول هنوز `CONTENT.md` ندارد یا تیم هر کس به سبک خودش می‌نویسد؟ اول **`/voice-interview`**: صدا، رجیستر، تصمیم‌های برندی و واژه‌نامه را با چند سؤال درمی‌آورد و ثبت می‌کند.
   - اسم فیچر، منو، تب یا وضعیت لازم است؟ **`/name-and-structure`**.
2. **نوشتن:** پایهٔ همه **`persian-ux-writing`** است. برای موقعیت‌های خاص، اسکیل دقیق‌تر:
   - پیام خطا در هر سطحی: **`error-message`**
   - فرم، ورود و ثبت‌نام، کد تأیید، پرداخت، حذف، تنظیمات، رضایت: **`forms-and-flows`**
   - صفحهٔ خالی، آنبوردینگ، پروداکت‌تور، درخواست دسترسی: **`empty-states-and-onboarding`**
   - پوش، پیامک، کد یکبارمصرف، اعلان: **`notifications-and-sms`**
   - قیمت، تخفیف، کارمزد، کیف پول، قسط، تومان و ریال: **`pricing-and-money`**
   - فیچر یا دستیار هوش مصنوعی: **`ai-ux-copy`**
   - متن جایگزین، صفحه‌خوان، زبان فراگیر: **`accessible-copy`**
   - ترجمه و بومی‌سازی از انگلیسی: **`localize-fa`**
3. **تست و بازبینی، قبل از انتشار:**
   - **`/break-copy`**: بدترین دادهٔ واقعی (اسم بلند، مبلغ بزرگ، متن دوجهته، عرض ۳۲۰ پیکسل).
   - **`/review-copy`**: بازبینی سخت‌گیرانه با جدول یافته‌ها و تصمیم «تأیید» یا «رد».
4. **یادگیری:** آخر جلسه **`/learn-copy`**: اصلاح‌ها را ثبت می‌کند و اصلاح‌های تکراری را به قاعده تبدیل می‌کند (با تأیید شما).

## نگهداری محصولی که از قبل وجود دارد
- **`/audit-strings`**: آدیت همهٔ متن‌های فارسی کد و فایل‌های ترجمه؛ گزارش اولویت‌بندی‌شده و برنامهٔ اصلاح، بدون دست زدن به کد.

## مرجع‌ها
- **`persian-ux-writing`**: قاعده‌های پایه، مرجع‌ها و لینتر `../persian-ux-writing/scripts/pasban.py`.
- **`ux-vocabulary`**: وقتی مشکل «اسم این چیز چیست؟» است.

## موقعیت‌های رایج
| شما می‌گویید | اسکیل |
|---|---|
| «می‌خوام برای محصولم راهنمای نوشتن بسازم» | `/voice-interview` |
| «متن این دکمه و عنوان را بنویس» | `persian-ux-writing` |
| «پیام خطای پرداخت ناموفق» | `error-message` |
| «فرم ثبت‌نام با کد تأیید» | `forms-and-flows` |
| «این صفحه هنوز چیزی ندارد» | `empty-states-and-onboarding` |
| «متن پیامک یادآوری قسط» | `notifications-and-sms` |
| «کنار قیمت خط‌خورده چه بنویسم؟» | `pricing-and-money` |
| «متن چت‌بات هوش مصنوعی» | `ai-ux-copy` |
| «alt این تصویرها» | `accessible-copy` |
| «اسم این فیچر را چه بگذاریم؟» | `name-and-structure` |
| «این فایل en.json را فارسی کن» | `localize-fa` |
| «به این چی می‌گن؟» | `ux-vocabulary` |
| «با اسم بلند و مبلغ بزرگ چه می‌شود؟» | `/break-copy` |
| «این متن‌ها را چک کن» | `/review-copy` |
| «متن‌های کل اپ را بررسی کن» | `/audit-strings` |
| «این اشتباه را دیگر تکرار نکن» | `/learn-copy` |

---

پاسبان ساختهٔ نیلوفر حقیقت است. نمونه‌ها، راهنما و تنظیم پاسبان برای برند شما: https://nil8farr.github.io/
