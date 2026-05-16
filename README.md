# arabic-pdf-extractor

A single-file Python script for extracting text from Arabic PDFs using [Docling](https://github.com/docling-project/docling).

- Auto-detects scanned vs native PDFs (applies OCR when needed)
- Fixes Arabic ligatures and RTL rendering via `arabic-reshaper` + `python-bidi`
- Outputs markdown, plain text, or structured JSON

## Install

```bash
pip install -r requirements.txt
```

**Arabic OCR requires Tesseract:**
```bash
# Arch Linux
sudo pacman -S tesseract tesseract-data-ara

# Ubuntu/Debian
sudo apt install tesseract-ocr tesseract-ocr-ara
```

## Usage

```bash
# Extract as markdown (default)
python arabic_pdf.py document.pdf

# Extract as plain text
python arabic_pdf.py document.pdf --format text

# Extract as structured JSON
python arabic_pdf.py document.pdf --format json

# Save to file
python arabic_pdf.py document.pdf --format text --output result.txt

# Batch process multiple files
python arabic_pdf.py docs/*.pdf --format markdown

# Skip OCR (faster, native PDFs only)
python arabic_pdf.py document.pdf --no-ocr
```

## Sample Output

**Markdown:**
```
## مقدمة

هذا النص مستخرج من ملف PDF عربي...
```

**JSON:**
```json
{
  "filename": "document",
  "pages": [{"page_num": 1, "text": ""}],
  "sections": [
    {"type": "section_header", "text": "مقدمة"},
    {"type": "text", "text": "هذا النص..."}
  ],
  "metadata": {"title": "document", "language": "ar"}
}
```

## Notes

- OCR accuracy depends on scan quality — 300 DPI or higher works best.
- Mixed Arabic/English documents are supported.
- Password-protected or corrupt PDFs are skipped with a warning (batch continues).

## License

MIT
