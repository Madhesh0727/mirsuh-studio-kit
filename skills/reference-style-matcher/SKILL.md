---
name: reference-style-matcher
description: Match the exact layout, color palette, typography, and visual structure of any user-provided reference/demo/template file (PPTX, PDF, DOCX, image) stored in /data/home/mirsuh/refs/.
---

# Reference & Template Style Matcher

Whenever the user mentions **`ref`**, **`referral`**, **`demo`**, **`sample`**, or **`template`**, inspect the saved reference file inside `/data/home/mirsuh/refs/` before generating any new output.

Always use `/data/home/mirsuh/.venv/bin/python` and save final output files to `/data/home/mirsuh/outbox/`.

## 1. Reference PPTX (`python-pptx`)
Extract before designing:
- Slide size (`prs.slide_width`, `prs.slide_height`)
- Background RGB color, dominant accent colors, font family & sizes from existing shapes
- Layout cadence (title slide -> overview -> content slides -> summary) and table/card structure
Then build the **new** deck matching that exact palette, font hierarchy, spacing, and slide rhythm — with fresh content (never copy old placeholder text!).

## 2. Reference PDF (`pypdf` / `reportlab`)
Extract structure:
- Page size, heading cadence, section order, table columns, tone, and approximate length via `PdfReader`.
- Reproduce the same clean section structure and visual hierarchy using ReportLab `SimpleDocTemplate` (with escaped XML and page numbers).

## 3. Reference DOCX (`python-docx`)
Extract:
- Heading styles, font names/sizes, paragraph spacing, bullet patterns, and table headers.
- Generate the new `.docx` preserving that exact executive template format.

## 4. Reference Image / Poster (`Pillow`)
Sample dominant colors (resize to 64x64 and find top colors with `getcolors()`), note aspect ratio (`1:1`, `4:5`, `9:16`, `16:9`), and build the new image/poster using the same visual mood, color scheme, and composition balance.

## 5. Always Validate
Run `/data/home/mirsuh/.venv/bin/python /data/home/mirsuh/mirsuh-brain/office_validator.py /data/home/mirsuh/outbox/<file>` before finishing `.pptx`, `.docx`, `.pdf`, or `.xlsx` files.
