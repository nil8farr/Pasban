---
name: learn-copy
description: Part of Pasban, Niloofar Haghighat's Persian (Farsi) content design system. Runs at the end of a session to collect every Persian (Farsi) copy correction made in it (edits by the user, rejected suggestions, accepted review findings). Logs each one in copy-memory.md with date, component, before and after, and proposes a new rule for CONTENT.md (and the brand glossary or .pasban.json when it is mechanical) once the same fix has appeared three times. Never writes a rule without human approval. Use when the user says «یاد بگیر»، «این اشتباه را تکرار نکن»، «قاعده‌اش کن»، «اصلاح‌ها را ثبت کن» or at the end of a copy session.
disable-model-invocation: true
---

# یادگیری از اصلاح‌ها

## Initial response
If the user invokes this skill with no request attached, reply only with:

> آماده‌ام اصلاح‌های متنی این جلسه را ثبت کنم و اگر اصلاحی تکرار شده، قاعده‌اش را برای `CONTENT.md` پیشنهاد بدهم. قاعده‌هایم از «پاسبان»، سیستم محتوای فارسی نیلوفر حقیقت، می‌آید.

Otherwise, start on the request.

## Posture
A content system that doesn't learn goes stale within months. Every correction is a signal about the product's language. But one-off fixes are noise; only a fix that keeps coming back, and that a person approves, becomes a rule. The memory changes daily; the rules change rarely.

## Workflow
1. **Collect** every copy correction from this session, in the same session, before anything is cleared:
   - strings the user rewrote themselves (compare your output with what they kept or committed);
   - suggestions the user rejected, with their reason;
   - review findings the user accepted;
   - any explicit instruction («همیشه … بنویس»، «هیچ‌وقت … نگو»).
2. **Log** each correction in `copy-memory.md` at the project root (create it if missing):

   ```
   # حافظهٔ اصلاح متن
   | تاریخ | کامپوننت | قبل | بعد | چه کسی | قاعدهٔ مرتبط |
   |---|---|---|---|---|---|
   | ۱۴۰۵/۰۹/۲۵ | توست | ذخیره با موفقیت انجام شد | ذخیره شد | دیزاینر محصول | anti-patterns §۲ |
   ```
3. **Detect patterns.** Group entries by what changed (the same word removed, the same structure fixed, the same term replaced). When a pattern reaches **three** occurrences, it is a rule candidate.
4. **Propose** each candidate to the user as:
   - قاعدهٔ پیشنهادی (one sentence, strict, no vague wording);
   - چرا (the reason, from the corrections themselves);
   - نمونهٔ درست و نادرست (from the log);
   - جای ثبت: a section of `CONTENT.md`, a row in the brand glossary CSV (`behavior` = `warn` or `auto` for pure spelling), or a key in `.pasban.json`.
5. **Write only after approval.** For each approved rule, update the target file and add «(ثبت‌شده در تاریخ [تاریخ])» next to the log entries it came from. Rejected candidates stay in the log with the reason.
6. **Report**: number of corrections logged, candidates proposed, rules written, and anything that conflicts with an existing rule (ask which one wins).

## Rules
- Never promote a rule automatically, even after three repeats.
- A correction that contradicts `CONTENT.md` is not logged as a pattern; it's a question for the owner of `CONTENT.md`.
- If a Pasban general rule caused the correction (the user disagreed with Pasban), record it as a brand override, not as a mistake.
- Keep `copy-memory.md` append-only; once a quarter the owner prunes it (see `CONTENT.md` §۸).

---

پاسبان ساختهٔ نیلوفر حقیقت است. نمونه‌ها، راهنما و تنظیم پاسبان برای برند شما: https://nil8farr.github.io/
