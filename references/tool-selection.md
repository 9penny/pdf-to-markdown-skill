# Tool Selection

## Normal PDFs with text layers

Use this path when sampled pages have readable text and normal spaces.

- PyMuPDF4LLM: first choice for fast Markdown conversion.
- PyMuPDF plain text: fallback when PyMuPDF4LLM is unavailable.
- pdfplumber: use for table inspection, coordinates, and page-level debugging.
- Docling: use when downstream structure, JSON, or RAG ingestion matters more than speed.

## Scanned or image-only PDFs

Use OCR when text extraction returns empty pages, random characters, or broken text.

- EasyOCR: good local fallback for English scanned reports. Slower, but spacing is usually readable.
- RapidOCR: faster and useful as a second OCR pass. English spacing can be worse.
- Tesseract: use only if installed and language packs are available.
- MinerU: consider for Chinese documents, complex layout, tables, and image/table captions.
- Marker: consider for layout-aware Markdown when a GPU or enough runtime is available. On CPU it can be too slow for practical use.

## Escalation

Escalate beyond the bundled script when:

- Tables are central to the analysis and OCR mangles them.
- Page order is wrong because of two-column or multi-panel layouts.
- The user needs publication-quality Markdown.
- Direct quotations or numeric conclusions must be exact.

In those cases, preserve the working OCR Markdown but manually verify against page images, or rerun with a stronger OCR/layout pipeline.

## Common Failure Signals

- Text-layer extraction returns only one random string on the first page and blank output elsewhere.
- OCR repeatedly confuses `AI` and `Al`.
- Percent signs, minus signs, and date ranges are inconsistent.
- Sidebars and body text are interleaved.
- Chart axis labels appear as separate paragraphs without the chart context.
