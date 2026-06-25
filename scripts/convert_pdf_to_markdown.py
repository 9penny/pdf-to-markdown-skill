#!/usr/bin/env python
"""Convert text-layer or scanned PDFs into analysis-ready Markdown."""

from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path


def require(module_name: str, install_hint: str):
    try:
        return __import__(module_name)
    except ImportError as exc:
        raise SystemExit(f"Missing dependency: {module_name}. Install with: {install_hint}") from exc


def open_doc(pdf_path: Path):
    fitz = require("fitz", "python -m pip install pymupdf")
    try:
        return fitz.open(str(pdf_path))
    except Exception as exc:
        raise SystemExit(f"Could not open PDF: {pdf_path}\n{exc}") from exc


def page_text_stats(pdf_path: Path) -> list[dict]:
    stats: list[dict] = []
    with open_doc(pdf_path) as doc:
        for index, page in enumerate(doc, start=1):
            text = page.get_text("text") or ""
            compact = "".join(text.split())
            alpha_num = sum(ch.isalnum() for ch in compact)
            ratio = alpha_num / max(len(compact), 1)
            stats.append(
                {
                    "page": index,
                    "chars": len(text),
                    "compact_chars": len(compact),
                    "alnum_ratio": round(ratio, 3),
                    "preview": text[:120].replace("\n", " "),
                }
            )
    return stats


def has_usable_text(stats: list[dict], min_chars: int = 80) -> bool:
    if not stats:
        return False
    good = [s for s in stats if s["compact_chars"] >= min_chars and s["alnum_ratio"] >= 0.45]
    return len(good) / len(stats) >= 0.5


def render_pages(pdf_path: Path, pages_dir: Path, dpi_scale: float) -> list[Path]:
    fitz = require("fitz", "python -m pip install pymupdf")
    pages_dir.mkdir(parents=True, exist_ok=True)
    out_paths: list[Path] = []
    with fitz.open(str(pdf_path)) as doc:
        matrix = fitz.Matrix(dpi_scale, dpi_scale)
        for index, page in enumerate(doc, start=1):
            out_path = pages_dir / f"page_{index:02d}.png"
            pix = page.get_pixmap(matrix=matrix, alpha=False)
            pix.save(str(out_path))
            out_paths.append(out_path)
    return out_paths


def markdown_from_text(pdf_path: Path) -> str:
    try:
        import pymupdf4llm  # type: ignore

        md = pymupdf4llm.to_markdown(str(pdf_path), page_chunks=False)
        if md.strip():
            return md
    except Exception:
        pass

    parts: list[str] = []
    with open_doc(pdf_path) as doc:
        for index, page in enumerate(doc, start=1):
            text = page.get_text("text") or ""
            parts.append(f"<!-- page: {index} -->\n\n{text.strip()}\n\n---\n\n")
    return "".join(parts)


def easyocr_pages(image_paths: list[Path]) -> tuple[str, list[dict]]:
    easyocr = require("easyocr", "python -m pip install easyocr")
    reader = easyocr.Reader(["en"], gpu=False, verbose=False)
    parts: list[str] = []
    stats: list[dict] = []

    for image_path in image_paths:
        page = int(image_path.stem.split("_")[-1])
        result = reader.readtext(str(image_path), detail=1, paragraph=False, decoder="greedy")
        records = []
        for box, text, score in result:
            xs = [p[0] for p in box]
            ys = [p[1] for p in box]
            records.append(
                {
                    "x0": min(xs),
                    "x1": max(xs),
                    "y0": min(ys),
                    "text": (text or "").strip(),
                    "score": float(score),
                }
            )
        records = [r for r in records if r["text"]]
        records.sort(key=lambda r: (r["y0"], r["x0"]))
        page_text = "\n".join(r["text"] for r in records)
        parts.append(f"<!-- page: {page} -->\n\n{page_text}\n\n---\n\n")
        scores = [r["score"] for r in records]
        stats.append(
            {
                "page": page,
                "lines": len(records),
                "avg_score": round(statistics.mean(scores), 3) if scores else 0,
                "min_score": round(min(scores), 3) if scores else 0,
            }
        )
    return "".join(parts), stats


def rapidocr_pages(image_paths: list[Path]) -> tuple[str, list[dict]]:
    rapidocr_mod = require("rapidocr_onnxruntime", "python -m pip install rapidocr-onnxruntime")
    engine = rapidocr_mod.RapidOCR()
    parts: list[str] = []
    stats: list[dict] = []

    for image_path in image_paths:
        page = int(image_path.stem.split("_")[-1])
        result, _ = engine(str(image_path))
        rows = []
        if result:
            for box, text, score in result:
                ys = [p[1] for p in box]
                xs = [p[0] for p in box]
                rows.append((min(ys), min(xs), (text or "").strip(), float(score)))
        rows.sort(key=lambda r: (r[0], r[1]))
        rows = [r for r in rows if r[2]]
        page_text = "\n".join(r[2] for r in rows)
        parts.append(f"<!-- page: {page} -->\n\n{page_text}\n\n---\n\n")
        scores = [r[3] for r in rows]
        stats.append(
            {
                "page": page,
                "lines": len(rows),
                "avg_score": round(statistics.mean(scores), 3) if scores else 0,
                "min_score": round(min(scores), 3) if scores else 0,
            }
        )
    return "".join(parts), stats


def write_stats(path: Path, stats: list[dict]) -> None:
    if not stats:
        path.write_text("", encoding="utf-8")
        return
    keys = list(stats[0].keys())
    lines = ["\t".join(keys)]
    for row in stats:
        lines.append("\t".join(str(row.get(k, "")) for k in keys))
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--output-dir", type=Path, default=Path("pdf_markdown_output"))
    parser.add_argument("--mode", choices=["auto", "text", "ocr"], default="auto")
    parser.add_argument("--ocr-engine", choices=["easyocr", "rapidocr"], default="easyocr")
    parser.add_argument("--render-pages", action="store_true")
    parser.add_argument("--dpi-scale", type=float, default=2.2)
    args = parser.parse_args()

    pdf_path = args.pdf.resolve()
    out_dir = args.output_dir.resolve()
    pages_dir = out_dir / "pages"
    out_dir.mkdir(parents=True, exist_ok=True)

    stats = page_text_stats(pdf_path)
    text_ok = has_usable_text(stats)
    mode = args.mode
    if mode == "auto":
        mode = "text" if text_ok else "ocr"

    if mode == "text":
        markdown = markdown_from_text(pdf_path)
        conversion_stats = stats
        if args.render_pages:
            render_pages(pdf_path, pages_dir, args.dpi_scale)
    else:
        image_paths = render_pages(pdf_path, pages_dir, args.dpi_scale)
        if args.ocr_engine == "easyocr":
            markdown, conversion_stats = easyocr_pages(image_paths)
        else:
            markdown, conversion_stats = rapidocr_pages(image_paths)

    (out_dir / "document.md").write_text(markdown, encoding="utf-8")
    write_stats(out_dir / "page_stats.tsv", conversion_stats)

    notes = {
        "source_pdf": str(pdf_path),
        "output_dir": str(out_dir),
        "page_count": len(stats),
        "text_layer_usable": text_ok,
        "mode": mode,
        "ocr_engine": args.ocr_engine if mode == "ocr" else None,
        "limitations": [
            "Verify key numbers, dates, chart labels, and direct quotations against the original PDF or page images.",
            "OCR output can misorder multi-column layouts and chart/table regions.",
        ],
    }
    (out_dir / "conversion_notes.md").write_text(
        "# Conversion Notes\n\n```json\n" + json.dumps(notes, indent=2, ensure_ascii=False) + "\n```\n",
        encoding="utf-8",
    )
    print(f"Wrote {out_dir / 'document.md'}")
    print(f"Wrote {out_dir / 'conversion_notes.md'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
