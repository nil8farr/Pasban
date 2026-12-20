#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Render a Persian audit report (Markdown) to a right-to-left PDF with headless Chrome.

Usage:
    python3 report_pdf.py copy-audit/REPORT.md                # writes copy-audit/REPORT.pdf
    python3 report_pdf.py REPORT.md --out report.pdf --html report.html

Supports the Markdown that REPORT-TEMPLATE.md uses: headings, paragraphs, blockquotes,
bullet and numbered lists (nested by two spaces), task lists, tables, **bold** and `code`.
Persian text is always set in Vazirmatn (install it from
https://github.com/rastikerdar/vazirmatn/releases). Needs Google Chrome, Chromium or
Microsoft Edge. No Python packages required.
"""
import argparse
import html
import os
import re
import shutil
import subprocess
import sys
import tempfile

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "msedge",
]
FONT_CANDIDATES = [
    os.path.expanduser("~/Library/Fonts/Vazirmatn[wght].ttf"),
    "/Library/Fonts/Vazirmatn[wght].ttf",
    os.path.expanduser("~/.local/share/fonts/Vazirmatn[wght].ttf"),
    "/usr/share/fonts/truetype/vazirmatn/Vazirmatn[wght].ttf",
    "C:/Windows/Fonts/Vazirmatn[wght].ttf",
]
VAZIRMATN_URL = "https://github.com/rastikerdar/vazirmatn/releases"

CSS = """
@page { size: A4; margin: 18mm 16mm; }
html { direction: rtl; }
body { font-family: "ReportFont", "Vazirmatn", Tahoma, sans-serif; font-size: 10.5pt; line-height: 1.85; color: #1C1D1F; margin: 0; }
a { color: #4338CA; text-decoration: none; }
h1 { font-size: 21pt; margin: 0 0 8pt; color: #1C1D1F; }
h2 { font-size: 14.5pt; margin: 20pt 0 6pt; padding-bottom: 3pt; border-bottom: 1px solid #E2E2DC; color: #1C1D1F; break-after: avoid; }
h3 { font-size: 12.5pt; margin: 16pt 0 4pt; color: #2B2D31; break-after: avoid; }
p { margin: 4pt 0 6pt; }
blockquote { margin: 0 0 12pt; padding: 8pt 12pt; background: #EFEFEA; border: 1px solid #E2E2DC; border-radius: 8px; color: #5F6267; font-size: 9.5pt; }
blockquote p { margin: 2pt 0; }
table { width: 100%; border-collapse: collapse; margin: 8pt 0 12pt; font-size: 9pt; }
th, td { border: 1px solid #E2E2DC; padding: 4pt 6pt; text-align: right; vertical-align: top; }
th { background: #EFEFEA; font-weight: 700; }
tr { break-inside: avoid; }
code { direction: ltr; unicode-bidi: isolate; white-space: nowrap; font-family: Menlo, Monaco, monospace; font-size: 7.8pt; background: #EFEFEA; padding: 0 3px; border-radius: 3px; color: #2B2D31; }
.sample { unicode-bidi: isolate; background: #F6F6F3; border: 1px solid #E2E2DC; border-radius: 3px; padding: 0 4px; }
bdi { unicode-bidi: isolate; }
bdi.ph { font-family: Menlo, Monaco, monospace; font-size: 8pt; color: #5F6267; }
ol { list-style-type: persian; padding-right: 20pt; padding-left: 0; }
ul { padding-right: 18pt; padding-left: 0; }
li { margin: 2pt 0; }
li.todo { list-style: "▢  "; }
strong { color: #1C1D1F; }
hr { border: 0; border-top: 1px solid #E2E2DC; margin: 14pt 0; }
"""

FA_RX = re.compile(r"[\u0600-\u06FF]")
ISO_RX = re.compile(r"(\$\{[^}]*\}|\{[A-Za-z][^}]*\}|(?<![&\w])[A-Za-z][A-Za-z0-9_.\-]*(?:[ :]+[A-Za-z0-9][A-Za-z0-9_.\-]*)*:?)")
LIST_RX = re.compile(r"^(\s*)(?:([-*])|(\d+)\.)\s+(.*)$")


def isolate(text):
    """Keep Latin words and ${placeholders} in reading order inside right-to-left text."""
    def rep(m):
        t = m.group(1)
        cls = ' class="ph"' if t[0] in "${" else ""
        return f'<bdi dir="ltr"{cls}>{t}</bdi>'
    return ISO_RX.sub(rep, text)


def inline(s):
    s = html.escape(s, quote=False)

    def code(m):
        c = m.group(1)
        # Persian sample copy stays right-to-left; paths and keys are left-to-right code.
        return f'<span class="sample">{c}</span>' if FA_RX.search(c) else f'<code dir="ltr">{c}</code>'

    s = re.sub(r"`([^`]+)`", code, s)
    s = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", s)
    out, in_code = [], False
    for part in re.split(r"(<[^>]+>)", s):
        if part.startswith("<"):
            in_code = part.startswith("<code") or (in_code and not part.startswith("</code"))
            out.append(part)
        else:
            out.append(part if in_code else isolate(part))
    return "".join(out)


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def render_list(lines):
    out, stack = [], []
    for ln in lines:
        m = LIST_RX.match(ln)
        if not m:
            out.append(" " + inline(ln.strip()))
            continue
        depth = len(m.group(1).replace("\t", "  ")) // 2
        tag = "ul" if m.group(2) else "ol"
        while len(stack) > depth + 1:
            out.append(f"</li></{stack.pop()}>")
        if len(stack) == depth + 1 and stack[-1] != tag:
            out.append(f"</li></{stack.pop()}>")
        if len(stack) < depth + 1:
            out.append(f"<{tag}>")
            stack.append(tag)
        else:
            out.append("</li>")
        text, cls = m.group(4), ""
        if text.startswith("[ ] ") or text.startswith("[x] "):
            text, cls = text[4:], ' class="todo"'
        out.append(f"<li{cls}>{inline(text)}")
    while stack:
        out.append(f"</li></{stack.pop()}>")
    return "".join(out)


def md_to_html(md):
    lines = md.splitlines()
    out, i = [], 0
    while i < len(lines):
        ln = lines[i]
        if not ln.strip():
            i += 1
        elif ln.startswith("#"):
            level = len(ln) - len(ln.lstrip("#"))
            out.append(f"<h{level}>{inline(ln[level:].strip())}</h{level}>")
            i += 1
        elif ln.strip() == "---":
            out.append("<hr>")
            i += 1
        elif ln.startswith(">"):
            block = []
            while i < len(lines) and lines[i].startswith(">"):
                block.append(lines[i][1:].strip())
                i += 1
            paras = [p for p in "\n".join(block).split("\n\n") if p.strip()]
            out.append("<blockquote>" + "".join(f"<p>{inline(' '.join(p.split()))}</p>" for p in paras) + "</blockquote>")
        elif ln.startswith("|") and i + 1 < len(lines) and re.match(r"^\|\s*:?-", lines[i + 1]):
            head = cells(ln)
            i += 2
            rows = []
            while i < len(lines) and lines[i].startswith("|"):
                rows.append(cells(lines[i]))
                i += 1
            t = "<table><thead><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr></thead><tbody>"
            t += "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in rows)
            out.append(t + "</tbody></table>")
        elif LIST_RX.match(ln):
            block = []
            while i < len(lines) and lines[i].strip() and (LIST_RX.match(lines[i]) or lines[i].startswith("  ")):
                block.append(lines[i])
                i += 1
            out.append(render_list(block))
        else:
            block = []
            while i < len(lines) and lines[i].strip() and not re.match(r"^(#|>|\||---$)", lines[i]) and not LIST_RX.match(lines[i]):
                block.append(lines[i].strip())
                i += 1
            out.append(f"<p>{inline(' '.join(block))}</p>")
    return "\n".join(out)


def find_chrome():
    for c in CHROME_CANDIDATES:
        path = c if os.path.isabs(c) else shutil.which(c)
        if path and os.path.exists(path):
            return path
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description="Markdown audit report to right-to-left PDF")
    ap.add_argument("markdown")
    ap.add_argument("--out", help="PDF path (default: next to the Markdown file)")
    ap.add_argument("--html", help="also keep the intermediate HTML at this path")
    args = ap.parse_args(argv)

    src = os.path.abspath(args.markdown)
    out = os.path.abspath(args.out or os.path.splitext(src)[0] + ".pdf")
    title = os.path.splitext(os.path.basename(src))[0]
    font = next((f for f in FONT_CANDIDATES if os.path.exists(f)), None)
    if not font:
        print(f"Vazirmatn is not installed; the PDF falls back to another font. Install it from {VAZIRMATN_URL}",
              file=sys.stderr)
    font_css = f'@font-face {{ font-family: "ReportFont"; src: url("file://{font}"); font-weight: 100 900; }}' if font else ""
    body = md_to_html(open(src, encoding="utf-8").read())
    doc = (f'<!doctype html><html lang="fa" dir="rtl"><head><meta charset="utf-8"><title>{html.escape(title)}</title>'
           f"<style>{font_css}{CSS}</style></head><body>{body}</body></html>")

    chrome = find_chrome()
    if not chrome:
        sys.exit("Chrome, Chromium or Edge not found. Open the HTML (--html) in a browser and print it to PDF.")
    with tempfile.TemporaryDirectory() as tmp:
        page = os.path.join(tmp, "report.html")
        pdf = os.path.join(tmp, "report.pdf")
        with open(page, "w", encoding="utf-8") as fh:
            fh.write(doc)
        if args.html:
            shutil.copyfile(page, args.html)
        subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-pdf-header-footer", "--print-to-pdf-no-header",
                        "--allow-file-access-from-files", f"--print-to-pdf={pdf}", "file://" + page],
                       check=True, capture_output=True, timeout=180)
        shutil.copyfile(pdf, out)
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
