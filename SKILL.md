---
name: pdf-to-markdown
description: Convert PDFs into analysis-ready Markdown with page markers, page images, and conversion quality notes. Use when Codex needs to process normal text-layer PDFs, scanned/image-only PDFs, OCR-heavy PDFs, research reports, investor decks exported as PDFs, or documents that need reliable Markdown before summarization, extraction, citation, or report writing.
---

# PDF To Markdown

## Workflow

1. Inspect the PDF before choosing a converter.
   - Check page count.
   - Sample text from several pages.
   - Treat the PDF as image-only when most pages have no extractable text or the extracted text is garbage.

2. Use the light text path for PDFs with a usable text layer.
   - Prefer PyMuPDF4LLM for Markdown.
   - Use pdfplumber only when table or coordinate-level extraction is useful.
   - Keep page markers such as `<!-- page: 3 -->` so later analysis can cite pages.

3. Use the OCR path for scanned/image-only PDFs.
   - Render pages to PNG first.
   - Prefer EasyOCR for English scanned research reports because spacing is usually better.
   - Use RapidOCR as a faster fallback or when EasyOCR is unavailable.
   - Preserve rendered page images for later manual verification.

4. Write quality notes.
   - Record whether the PDF had a text layer.
   - Record converter/OCR engine used.
   - Record known limitations, especially table regions, two-column ordering, low-confidence OCR, and key numeric fields.

5. Verify before analysis.
   - Use the Markdown for reading and structuring.
   - Recheck all key numbers, percentages, dates, chart labels, and direct quotations against page images or the original PDF.

## Script

Use `scripts/convert_pdf_to_markdown.py` for the standard workflow.

Example:

```powershell
python scripts/convert_pdf_to_markdown.py "D:\path\report.pdf" --output-dir analysis\report-md
```

Force OCR:

```powershell
python scripts/convert_pdf_to_markdown.py "D:\path\scan.pdf" --output-dir analysis\scan-md --mode ocr --ocr-engine easyocr
```

Force text extraction:

```powershell
python scripts/convert_pdf_to_markdown.py "D:\path\text.pdf" --output-dir analysis\text-md --mode text
```

The script writes:

- `document.md`: Markdown with page markers.
- `conversion_notes.md`: conversion route and limitations.
- `page_stats.tsv`: per-page text/OCR statistics.
- `pages/page_XX.png`: rendered pages when OCR or `--render-pages` is used.

## Tool Selection

Read `references/tool-selection.md` when choosing between PyMuPDF4LLM, pdfplumber, EasyOCR, RapidOCR, Marker, MinerU, or Docling.

Default practical order:

1. Try text-layer detection.
2. If text is usable, run PyMuPDF4LLM.
3. If text is missing or garbage, run OCR.
4. If local OCR is insufficient and accuracy matters, escalate to a stronger layout/OCR system such as MinerU, Marker, Docling, or a vision model workflow.

## Quality Rules

- Do not claim OCR text is exact unless key passages were checked against the original page image.
- Keep original PDF paths and page image paths in notes.
- Do not delete intermediate page images when the document will be analyzed later.
- For research reports and financial documents, recheck every market number before using it in final conclusions.
