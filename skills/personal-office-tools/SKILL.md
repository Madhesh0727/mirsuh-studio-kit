---
name: personal-office-tools
description: Strict zero-error rule book for generating executive-grade PowerPoint (.pptx), Word (.docx), PDF (.pdf), and Excel (.xlsx) files on the VPS using /data/home/mirsuh/.venv/bin/python.
---

# Personal Office Tools — Zero-Error Rule Book

**Always** run Python office scripts with the dedicated venv:
```bash
/data/home/mirsuh/.venv/bin/python script.py
```
**Always** save final deliverables to `/data/home/mirsuh/outbox/`.
**Always** validate every generated file before finishing:
```bash
/data/home/mirsuh/.venv/bin/python /data/home/mirsuh/mirsuh-brain/office_validator.py /data/home/mirsuh/outbox/<file>
```

---

## Global Anti-Error Laws (Apply to EVERY File)
1. **Zero raw Markdown leaks**: NEVER write `**bold**`, `## heading`, or backticks `` ` `` literally into slide text, Word paragraphs, PDF cells, or Excel strings. Use real `.bold = True`, `add_heading()`, or ReportLab `<b>...</b>` tags.
2. **Escape XML/HTML for ReportLab**: Before passing any dynamic text to ReportLab `Paragraph()`, escape `&`, `<`, `>` using `xml.sax.saxutils.escape(text)`.
3. **Never overflow containers**: Always enable `text_frame.word_wrap = True` in `python-pptx`, keep margins >= `0.6 in`, and use `SimpleDocTemplate` (never raw `canvas.drawString` for long paragraphs).
4. **Clear filenames**: Use short lowercase snake_case filenames (e.g. `ai_future_2027.pptx`), never spaces or special characters.
5. **High contrast & cohesive theme**:
   - Primary dark: `#0E0C22` (`RGBColor(14, 12, 34)`)
   - Card surface: `#191538` (`RGBColor(25, 21, 56)`)
   - Violet accent: `#A855F7` (`RGBColor(168, 85, 247)`)
   - Gold highlight: `#FDE047` (`RGBColor(253, 224, 71)`)
   - Crisp light text: `#EBEEF8` (`RGBColor(235, 238, 248)`)
   - Muted caption: `#A5B4FC` (`RGBColor(165, 180, 252)`)
   - On light printable PDF/DOCX pages, use deep slate `#1E1B4B` headings, `#27272A` body text, and `#7C3AED` accents.
6. **Clean up temp scripts**: Delete scratch `.py` files after running (keep only the deliverable in `/data/home/mirsuh/outbox/`).

---

## 1. PowerPoint Rule Book (`.pptx` via `python-pptx`)
- **Canvas**: Widescreen 16:9 (`prs.slide_width = Inches(13.333)`, `prs.slide_height = Inches(7.5)`). Use `prs.slide_layouts[6]` (blank layout) so default placeholders never collide.
- **Required Deck Structure** (minimum 5 slides):
  1. **Title Slide**: Bold title (`44–50pt`, gold `#FDE047`), subtitle (`20–24pt`, lavender `#A5B4FC`), presenter/date line (`Mirsuh Studio • @worldenduser`).
  2. **Agenda / Overview Slide**: 3–5 numbered points in a subtle card.
  3. **Core Content Slides (3–6 slides)**: One clear idea per slide, **max 5 bullets**, **max 12–14 words per bullet**, alternating layouts (two-column card, stat callout, bullet list) for visual rhythm.
  4. **Summary / Next Steps Slide**: Key takeaway + 3 action items.
- **Safe Bounds**: Keep all textboxes within `left >= 0.7 in`, `right <= 12.6 in`, `top >= 0.6 in`, `bottom <= 6.8 in`. Add a thin top accent bar (`0.08 in` tall, violet `#A855F7`) and subtle slide number footer (`11pt`, bottom-right).
- **Text Rules**: Always set `tf.word_wrap = True`, `p.space_after = Pt(10)`, and verify no empty slides exist.

---

## 2. Word Document Rule Book (`.docx` via `python-docx`)
- **Margins**: `0.75 in` on all sides for crisp executive density.
- **Required Structure**:
  1. **Title Block**: `add_heading(title, level=0)` + concise subtitle/date line.
  2. **Executive Summary**: 2–4 line overview inside a clean shaded callout or opening paragraph.
  3. **Structured Sections**: Use `level=1` and `level=2` headings, short paragraphs (3–4 lines max), bullet lists (`style="List Bullet"`), and at least one formatted **summary/comparison table** with shaded header row (`#1E1B4B` fill, white bold text).
  4. **Action Plan / Conclusion**: Clear numbered next steps.
- **Typography**: Set Normal style font to `Calibri` (or `DejaVu Sans`), `11pt`, line spacing `1.2`, `space_after = Pt(6)`. Always set `keep_with_next = True` on headings so no heading is orphaned at the bottom of a page.

---

## 3. PDF Rule Book (`.pdf` via `reportlab`)
- **Page Setup**: `SimpleDocTemplate(path, pagesize=A4, leftMargin=0.7*inch, rightMargin=0.7*inch, topMargin=0.7*inch, bottomMargin=0.7*inch)`.
- **Safe Text**: Always escape dynamic text with `xml.sax.saxutils.escape()` before building `Paragraph`.
- **Styles**:
  - Title: `24pt` bold, `#1E1B4B`, `spaceAfter=10`
  - H1: `15pt` bold, `#6D28D9`, `spaceBefore=14`, `spaceAfter=6`, `keepWithNext=True`
  - Body: `10.5pt`, `#27272A`, `leading=15`, `spaceAfter=6`
  - Tables: explicit `colWidths` summing to `A4[0] - 1.4*inch`, `WORDWRAP` enabled via `Paragraph` cells, header row `#1E1B4B` with white bold text, alternating subtle `#F5F3FF` row striping, `0.5pt` `#DDD6FE` gridlines, generous `TOPPADDING`/`BOTTOMPADDING` (`6–8pt`).
- **Footer**: Add page number (`Page X`) on every page via `onFirstPage`/`onLaterPages` callback.

---

## 4. Excel Rule Book (`.xlsx` via `xlsxwriter`)
- Always freeze header row (`ws.freeze_panes(1, 0)`), enable autofilter (`ws.autofilter(...)`), and set explicit column widths (`+4` char padding) so `###` never appears.
- Style header row bold white on `#1E1B4B` fill; alternate row tint `#F5F3FF`; use real Excel formulas (`=SUM(...)`, `=AVERAGE(...)`, `=COUNTA(...)`) for totals/KPIs.
- Add a clean summary KPI block or embedded bar/column chart when numeric data is present.
