#!/usr/bin/env python3
"""arabic_pdf.py — Arabic-optimized PDF extractor using Docling."""
import argparse
import json
import sys
from pathlib import Path

import arabic_reshaper
import pypdf
from bidi.algorithm import get_display


def detect_scanned(path: str) -> bool:
    """Return True if the PDF has fewer than 10 embedded chars/page on average."""
    reader = pypdf.PdfReader(path)
    sample = reader.pages[:3]
    if not sample:
        return True
    total = sum(len((p.extract_text() or "").strip()) for p in sample)
    return (total / len(sample)) < 10


def fix_arabic(text: str) -> str:
    """Reshape Arabic ligatures and apply RTL bidi ordering."""
    if not text:
        return text
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)


def extract(path: str, do_ocr: bool = False, pages: int | None = None):
    """Convert a PDF to a DoclingDocument, with optional Arabic OCR and page limit."""
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption

    pipeline_options = PdfPipelineOptions()
    pipeline_options.do_ocr = do_ocr
    if do_ocr:
        pipeline_options.ocr_options = TesseractCliOcrOptions(
            lang=["ara", "eng"],
            force_full_page_ocr=True,
            psm=3,  # auto without OSD — avoids "Too few characters" failures
        )
        pipeline_options.images_scale = 2.0  # higher DPI for better OCR quality

    converter = DocumentConverter(
        format_options={
            InputFormat.PDF: PdfFormatOption(pipeline_options=pipeline_options)
        }
    )

    kwargs = {}
    if pages is not None:
        kwargs["page_range"] = (1, pages)

    result = converter.convert(path, **kwargs)
    return result.document


def to_text(doc) -> str:
    """Export document as plain text with Arabic reshaping applied."""
    raw = doc.export_to_text()
    return fix_arabic(raw)


def to_markdown(doc) -> str:
    """Export document as markdown with Arabic reshaping applied."""
    raw = doc.export_to_markdown()
    return fix_arabic(raw)


def to_json(doc) -> str:
    """Export document as structured JSON with pages, sections, and metadata."""
    raw = doc.export_to_dict()

    sections = []
    for child in raw.get("body", {}).get("children", []):
        text = child.get("text", "")
        if text:
            sections.append({
                "type": child.get("label", "text"),
                "text": fix_arabic(text),
            })

    pages = [
        {"page_num": int(k), "text": ""}
        for k in sorted(raw.get("pages", {}).keys(), key=int)
    ]

    payload = {
        "filename": getattr(doc, "name", ""),
        "pages": pages,
        "sections": sections,
        "metadata": {
            "title": getattr(doc, "name", ""),
            "language": "ar",
        },
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def format_output(doc, fmt: str) -> str:
    """Route document to the correct formatter."""
    if fmt == "markdown":
        return to_markdown(doc)
    if fmt == "text":
        return to_text(doc)
    if fmt == "json":
        return to_json(doc)
    raise ValueError(f"Unknown format: {fmt!r}. Choose: markdown, text, json")


def process_file(path: str, fmt: str, no_ocr: bool, force_ocr: bool = False, pages: int | None = None) -> str | None:
    """Extract and format a single PDF. Returns None and prints a warning on failure."""
    try:
        if force_ocr:
            do_ocr = True
        else:
            scanned = detect_scanned(path)
            do_ocr = scanned and not no_ocr
        doc = extract(path, do_ocr=do_ocr, pages=pages)
        return format_output(doc, fmt)
    except Exception as exc:
        print(f"WARNING: skipping {path!r} — {exc}", file=sys.stderr)
        return None


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Extract text from Arabic PDFs using Docling."
    )
    parser.add_argument("files", nargs="+", help="PDF file(s) to process")
    parser.add_argument(
        "--format",
        choices=["markdown", "text", "json"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument(
        "--output",
        metavar="FILE",
        help="Write output to file (default: stdout)",
    )
    parser.add_argument(
        "--no-ocr",
        action="store_true",
        help="Skip OCR even for scanned PDFs",
    )
    parser.add_argument(
        "--force-ocr",
        action="store_true",
        help="Force OCR on all pages, even if text is embedded (fixes broken Arabic fonts)",
    )
    parser.add_argument(
        "--pages",
        type=int,
        metavar="N",
        help="Only process first N pages",
    )
    args = parser.parse_args(argv)

    missing = [f for f in args.files if not Path(f).exists()]
    if missing:
        for f in missing:
            print(f"ERROR: file not found: {f!r}", file=sys.stderr)
        sys.exit(1)

    results = []
    for path in args.files:
        output = process_file(path, fmt=args.format, no_ocr=args.no_ocr, force_ocr=args.force_ocr, pages=args.pages)
        if output is not None:
            results.append(output)

    combined = "\n\n".join(results)

    if args.output:
        Path(args.output).write_text(combined, encoding="utf-8")
    else:
        print(combined)


if __name__ == "__main__":
    main()
