import json
import sys
from unittest.mock import MagicMock, patch

import pytest

sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent.parent))
from arabic_pdf import (
    detect_scanned,
    fix_arabic,
    format_output,
    main,
    process_file,
    to_json,
    to_markdown,
    to_text,
)


# --- detect_scanned ---

def test_detect_scanned_returns_true_when_no_text():
    mock_page = MagicMock()
    mock_page.extract_text.return_value = ""
    mock_reader = MagicMock()
    mock_reader.pages = [mock_page, mock_page, mock_page]

    with patch("arabic_pdf.pypdf.PdfReader", return_value=mock_reader):
        assert detect_scanned("fake.pdf") is True


def test_detect_scanned_returns_false_when_text_present():
    mock_page = MagicMock()
    mock_page.extract_text.return_value = "مرحبا بالعالم هذا نص عربي طويل"
    mock_reader = MagicMock()
    mock_reader.pages = [mock_page, mock_page]

    with patch("arabic_pdf.pypdf.PdfReader", return_value=mock_reader):
        assert detect_scanned("fake.pdf") is False


def test_detect_scanned_samples_at_most_3_pages():
    mock_page = MagicMock()
    mock_page.extract_text.return_value = ""
    mock_reader = MagicMock()
    mock_reader.pages = [mock_page] * 10

    with patch("arabic_pdf.pypdf.PdfReader", return_value=mock_reader):
        detect_scanned("fake.pdf")
        assert mock_page.extract_text.call_count == 3


# --- fix_arabic ---

def test_fix_arabic_returns_string():
    result = fix_arabic("مرحبا")
    assert isinstance(result, str)


def test_fix_arabic_handles_empty_string():
    assert fix_arabic("") == ""


def test_fix_arabic_handles_latin_passthrough():
    result = fix_arabic("hello")
    assert "hello" in result


def test_fix_arabic_does_not_crash_on_mixed_text():
    result = fix_arabic("مرحبا hello 123")
    assert isinstance(result, str)


# --- extract ---

def _make_docling_mocks(mock_converter_instance):
    """Build a sys.modules patch dict that stubs out all docling submodules."""
    mock_doc_conv = MagicMock()
    mock_doc_conv.DocumentConverter = MagicMock(return_value=mock_converter_instance)
    mock_doc_conv.PdfFormatOption = MagicMock()

    mock_pipeline = MagicMock()
    mock_pipeline.PdfPipelineOptions = MagicMock
    mock_pipeline.EasyOcrOptions = MagicMock

    mock_base = MagicMock()
    mock_base.InputFormat = MagicMock()

    return {
        "docling": MagicMock(),
        "docling.document_converter": mock_doc_conv,
        "docling.datamodel": MagicMock(),
        "docling.datamodel.base_models": mock_base,
        "docling.datamodel.pipeline_options": mock_pipeline,
    }


def test_extract_calls_converter_with_path():
    mock_doc = MagicMock()
    mock_result = MagicMock()
    mock_result.document = mock_doc
    mock_converter_instance = MagicMock()
    mock_converter_instance.convert.return_value = mock_result

    with patch.dict("sys.modules", _make_docling_mocks(mock_converter_instance)):
        from arabic_pdf import extract
        result = extract("fake.pdf", do_ocr=False)
        mock_converter_instance.convert.assert_called_once_with("fake.pdf")
        assert result is mock_doc


def test_extract_enables_ocr_when_requested():
    mock_doc = MagicMock()
    mock_result = MagicMock()
    mock_result.document = mock_doc
    mock_converter_instance = MagicMock()
    mock_converter_instance.convert.return_value = mock_result

    with patch.dict("sys.modules", _make_docling_mocks(mock_converter_instance)):
        from arabic_pdf import extract
        extract("fake.pdf", do_ocr=True)
        assert mock_converter_instance.convert.call_count == 1


# --- to_text ---

def test_to_text_returns_string():
    mock_doc = MagicMock()
    mock_doc.export_to_text.return_value = "مرحبا بالعالم"
    result = to_text(mock_doc)
    assert isinstance(result, str)
    assert len(result) > 0


def test_to_text_applies_fix_arabic():
    mock_doc = MagicMock()
    mock_doc.export_to_text.return_value = "hello"

    with patch("arabic_pdf.fix_arabic", return_value="fixed") as mock_fix:
        result = to_text(mock_doc)
        mock_fix.assert_called_once_with("hello")
        assert result == "fixed"


# --- to_markdown ---

def test_to_markdown_returns_string():
    mock_doc = MagicMock()
    mock_doc.export_to_markdown.return_value = "## مرحبا\n\nنص"
    result = to_markdown(mock_doc)
    assert isinstance(result, str)


def test_to_markdown_applies_fix_arabic():
    mock_doc = MagicMock()
    mock_doc.export_to_markdown.return_value = "## مرحبا"

    with patch("arabic_pdf.fix_arabic", return_value="## fixed") as mock_fix:
        result = to_markdown(mock_doc)
        mock_fix.assert_called_once_with("## مرحبا")
        assert result == "## fixed"


# --- to_json ---

def test_to_json_returns_valid_json():
    mock_doc = MagicMock()
    mock_doc.name = "test.pdf"
    mock_doc.export_to_dict.return_value = {
        "body": {"children": []},
        "pages": {}
    }
    result = to_json(mock_doc)
    parsed = json.loads(result)
    assert "filename" in parsed
    assert "pages" in parsed
    assert "sections" in parsed
    assert "metadata" in parsed


def test_to_json_includes_filename():
    mock_doc = MagicMock()
    mock_doc.name = "my_document"
    mock_doc.export_to_dict.return_value = {"body": {"children": []}, "pages": {}}
    result = to_json(mock_doc)
    parsed = json.loads(result)
    assert parsed["filename"] == "my_document"


def test_to_json_is_arabic_safe():
    mock_doc = MagicMock()
    mock_doc.name = "arabic"
    mock_doc.export_to_dict.return_value = {"body": {"children": []}, "pages": {}}
    result = to_json(mock_doc)
    assert json.loads(result)  # valid json


# --- format_output ---

def test_format_output_routes_markdown():
    mock_doc = MagicMock()
    with patch("arabic_pdf.to_markdown", return_value="md") as mock_md:
        result = format_output(mock_doc, "markdown")
        mock_md.assert_called_once_with(mock_doc)
        assert result == "md"


def test_format_output_routes_text():
    mock_doc = MagicMock()
    with patch("arabic_pdf.to_text", return_value="txt") as mock_txt:
        result = format_output(mock_doc, "text")
        mock_txt.assert_called_once_with(mock_doc)
        assert result == "txt"


def test_format_output_routes_json():
    mock_doc = MagicMock()
    with patch("arabic_pdf.to_json", return_value='{"a":1}') as mock_json:
        result = format_output(mock_doc, "json")
        mock_json.assert_called_once_with(mock_doc)
        assert result == '{"a":1}'


def test_format_output_raises_on_unknown_format():
    mock_doc = MagicMock()
    with pytest.raises(ValueError, match="Unknown format"):
        format_output(mock_doc, "xml")


# --- process_file ---

def test_process_file_returns_formatted_string():
    mock_doc = MagicMock()
    with patch("arabic_pdf.detect_scanned", return_value=False), \
         patch("arabic_pdf.extract", return_value=mock_doc), \
         patch("arabic_pdf.format_output", return_value="output text"):
        result = process_file("fake.pdf", fmt="text", no_ocr=False)
        assert result == "output text"


def test_process_file_uses_ocr_when_scanned():
    mock_doc = MagicMock()
    with patch("arabic_pdf.detect_scanned", return_value=True), \
         patch("arabic_pdf.extract", return_value=mock_doc) as mock_extract, \
         patch("arabic_pdf.format_output", return_value=""):
        process_file("scanned.pdf", fmt="markdown", no_ocr=False)
        mock_extract.assert_called_once_with("scanned.pdf", do_ocr=True, pages=None)


def test_process_file_skips_ocr_when_no_ocr_flag_set():
    mock_doc = MagicMock()
    with patch("arabic_pdf.detect_scanned", return_value=True), \
         patch("arabic_pdf.extract", return_value=mock_doc) as mock_extract, \
         patch("arabic_pdf.format_output", return_value=""):
        process_file("scanned.pdf", fmt="markdown", no_ocr=True)
        mock_extract.assert_called_once_with("scanned.pdf", do_ocr=False, pages=None)


def test_process_file_force_ocr_bypasses_detection():
    mock_doc = MagicMock()
    with patch("arabic_pdf.detect_scanned") as mock_detect, \
         patch("arabic_pdf.extract", return_value=mock_doc) as mock_extract, \
         patch("arabic_pdf.format_output", return_value=""):
        process_file("native.pdf", fmt="text", no_ocr=False, force_ocr=True)
        mock_detect.assert_not_called()
        mock_extract.assert_called_once_with("native.pdf", do_ocr=True, pages=None)


def test_process_file_returns_none_on_corrupt_pdf():
    with patch("arabic_pdf.detect_scanned", side_effect=Exception("corrupt")):
        result = process_file("bad.pdf", fmt="text", no_ocr=False)
        assert result is None


def test_process_file_returns_none_on_extraction_failure():
    with patch("arabic_pdf.detect_scanned", return_value=False), \
         patch("arabic_pdf.extract", side_effect=Exception("docling error")):
        result = process_file("bad.pdf", fmt="text", no_ocr=False)
        assert result is None


# --- main ---

def test_main_prints_to_stdout(tmp_path, capsys):
    pdf = tmp_path / "test.pdf"
    pdf.write_bytes(b"fake")
    with patch("arabic_pdf.process_file", return_value="extracted text"):
        main([str(pdf), "--format", "text"])
    captured = capsys.readouterr()
    assert "extracted text" in captured.out


def test_main_writes_to_output_file(tmp_path):
    pdf = tmp_path / "test.pdf"
    pdf.write_bytes(b"fake")
    out_file = tmp_path / "result.txt"
    with patch("arabic_pdf.process_file", return_value="extracted text"):
        main([str(pdf), "--format", "text", "--output", str(out_file)])
    assert out_file.read_text() == "extracted text"


def test_main_processes_multiple_files(tmp_path, capsys):
    pdf1 = tmp_path / "a.pdf"
    pdf2 = tmp_path / "b.pdf"
    pdf1.write_bytes(b"fake")
    pdf2.write_bytes(b"fake")
    with patch("arabic_pdf.process_file", return_value="ok") as mock_pf:
        main([str(pdf1), str(pdf2), "--format", "text"])
    assert mock_pf.call_count == 2


def test_main_exits_1_on_missing_file():
    with pytest.raises(SystemExit) as exc_info:
        main(["/nonexistent/file.pdf"])
    assert exc_info.value.code == 1


def test_main_passes_no_ocr_flag(tmp_path):
    pdf = tmp_path / "test.pdf"
    pdf.write_bytes(b"fake")
    with patch("arabic_pdf.process_file", return_value="ok") as mock_pf:
        main([str(pdf), "--no-ocr"])
    mock_pf.assert_called_once_with(str(pdf), fmt="markdown", no_ocr=True, force_ocr=False, pages=None)
