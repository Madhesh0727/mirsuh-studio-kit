#!/usr/bin/env python3
"""
Fast automated quality & error validator for generated .pptx, .docx, .pdf, and .xlsx files.
Exit code 0 = PASS, Exit code 1 = FAIL (prints exact issues so agy can fix them immediately).
"""
import sys
from pathlib import Path

def check_no_raw_md(text: str, where: str, issues: list[str]) -> None:
    if "**" in text:
        issues.append(f"Raw markdown '**' leaked in {where}")
    if "\n## " in text or text.startswith("## "):
        issues.append(f"Raw markdown '##' leaked in {where}")

def validate_pptx(path: Path) -> list[str]:
    from pptx import Presentation
    issues = []
    prs = Presentation(str(path))
    if len(prs.slides) < 2:
        issues.append(f"Too few slides ({len(prs.slides)}); expected at least 2")
    for idx, slide in enumerate(prs.slides, 1):
        texts = [sh.text_frame.text.strip() for sh in slide.shapes if sh.has_text_frame and sh.text_frame.text.strip()]
        if not texts:
            issues.append(f"Slide {idx} is completely empty")
        for t in texts:
            check_no_raw_md(t, f"slide {idx}", issues)
    return issues

def validate_docx(path: Path) -> list[str]:
    from docx import Document
    issues = []
    doc = Document(str(path))
    all_text = "\n".join(p.text.strip() for p in doc.paragraphs if p.text.strip())
    if len(all_text) < 40:
        issues.append("DOCX has too little text content (< 40 chars)")
    check_no_raw_md(all_text, "DOCX paragraphs", issues)
    for ti, tbl in enumerate(doc.tables, 1):
        for row in tbl.rows:
            for cell in row.cells:
                check_no_raw_md(cell.text, f"DOCX table {ti}", issues)
    return issues

def validate_pdf(path: Path) -> list[str]:
    from pypdf import PdfReader
    issues = []
    reader = PdfReader(str(path))
    if len(reader.pages) < 1:
        issues.append("PDF has 0 pages")
    total_chars = 0
    for pi, page in enumerate(reader.pages, 1):
        txt = (page.extract_text() or "").strip()
        total_chars += len(txt)
        check_no_raw_md(txt, f"PDF page {pi}", issues)
    if total_chars < 30:
        issues.append("PDF text extraction is nearly empty (< 30 chars)")
    return issues

def validate_xlsx(path: Path) -> list[str]:
    from openpyxl import load_workbook
    issues = []
    wb = load_workbook(str(path), data_only=True)
    if not wb.sheetnames:
        issues.append("XLSX has 0 sheets")
        return issues
    bad_tokens = ("#REF!", "#DIV/0!", "#VALUE!", "#NAME?", "#N/A", "#NUM!")
    non_empty = 0
    for sname in wb.sheetnames:
        ws = wb[sname]
        for row in ws.iter_rows(values_only=True):
            for val in row:
                if val is None:
                    continue
                s = str(val).strip()
                if not s:
                    continue
                non_empty += 1
                for tok in bad_tokens:
                    if tok in s:
                        issues.append(f"Formula error '{tok}' in sheet '{sname}'")
                        break
                check_no_raw_md(s, f"XLSX sheet '{sname}'", issues)
    if non_empty == 0:
        issues.append("XLSX workbook is completely empty")
    return issues

def main() -> None:
    if len(sys.argv) < 2:
        print("Usage: office_validator.py <path-to-file>")
        sys.exit(1)
    p = Path(sys.argv[1])
    if not p.exists() or p.stat().st_size == 0:
        print(f"FAIL: File missing or empty: {p}")
        sys.exit(1)
    ext = p.suffix.lower()
    try:
        if ext == ".pptx":
            issues = validate_pptx(p)
        elif ext == ".docx":
            issues = validate_docx(p)
        elif ext == ".pdf":
            issues = validate_pdf(p)
        elif ext == ".xlsx":
            issues = validate_xlsx(p)
        else:
            print(f"PASS (size check only: {p.stat().st_size} bytes): {p.name}")
            sys.exit(0)
    except Exception as e:
        print(f"FAIL: Corrupt or unreadable {ext} ({e})")
        sys.exit(1)

    if issues:
        print(f"FAIL ({len(issues)} issue(s)) in {p.name}:")
        for iss in issues:
            print(f"  - {iss}")
        sys.exit(1)
    print(f"PASS: {p.name} ({p.stat().st_size} bytes) — zero errors!")

if __name__ == "__main__":
    main()
