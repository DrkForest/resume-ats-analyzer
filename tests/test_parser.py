from pathlib import Path

import pymupdf
import pytest

from resume_analyzer.parser import ResumeParser


def _new_document(*pages):
    document = pymupdf.open()
    for page_setup in pages:
        page = document.new_page(
            width=page_setup.get("width", 595),
            height=page_setup.get("height", 842),
        )
        for x, y, text, *rest in page_setup.get("texts", []):
            fontsize = rest[0] if rest else 12
            page.insert_text((x, y), text, fontsize=fontsize)
    return document


def _save(document, tmp_path, name="resume.pdf"):
    path = tmp_path / name
    document.save(path)
    document.close()
    return path


def test_parse_extracts_page_blocks_with_bboxes_and_diagnostics(tmp_path):
    document = _new_document(
        {
            "width": 612,
            "height": 792,
            "texts": [(72, 80, "Jane Doe", 18)],
        }
    )
    path = _save(document, tmp_path)

    resume = ResumeParser().parse(path)

    assert resume.filename == "resume.pdf"
    assert resume.page_count == 1

    page = resume.pages[0]
    assert page.number == 1
    assert page.width == 612
    assert page.height == 792
    assert len(page.blocks) == 1

    block = page.blocks[0]
    assert block.page == 1
    assert block.text == "Jane Doe"
    assert block.reading_order == 0
    assert block.x0 < block.x1
    assert block.y0 < block.y1
    assert 0 <= block.x0 < 612
    assert 0 <= block.y0 < 792
    assert block.width == pytest.approx(block.x1 - block.x0)
    assert block.height == pytest.approx(block.y1 - block.y0)

    assert page.diagnostics.is_empty is False
    assert page.diagnostics.is_problematic is False
    assert page.diagnostics.issues == []
    assert page.diagnostics.block_count == 1
    assert page.diagnostics.text_char_count == len("Jane Doe")

    assert resume.text == "Jane Doe"


def test_parse_orders_blocks_in_column_reading_order(tmp_path):
    document = _new_document(
        {
            "texts": [
                (50, 60, "HEADER", 16),
                (50, 140, "LEFT TOP"),
                (50, 260, "LEFT BOTTOM"),
                (350, 140, "RIGHT TOP"),
                (350, 260, "RIGHT BOTTOM"),
            ]
        }
    )
    path = _save(document, tmp_path)

    resume = ResumeParser().parse(path)
    page = resume.pages[0]

    assert [block.text for block in page.blocks] == [
        "HEADER",
        "LEFT TOP",
        "LEFT BOTTOM",
        "RIGHT TOP",
        "RIGHT BOTTOM",
    ]
    assert [block.reading_order for block in page.blocks] == [0, 1, 2, 3, 4]


def test_parse_orders_single_column_top_to_bottom(tmp_path):
    document = _new_document(
        {
            "texts": [
                (72, 80, "FIRST"),
                (72, 200, "SECOND"),
                (72, 320, "THIRD"),
            ]
        }
    )
    path = _save(document, tmp_path)

    page = ResumeParser().parse(path).pages[0]

    assert [block.text for block in page.blocks] == ["FIRST", "SECOND", "THIRD"]
    assert [block.reading_order for block in page.blocks] == [0, 1, 2]


def test_parse_numbers_pages_and_flags_empty_pages(tmp_path):
    document = _new_document(
        {},
        {"texts": [(72, 80, "PAGE TWO CONTENT")]},
    )
    path = _save(document, tmp_path)

    resume = ResumeParser().parse(path)

    assert resume.page_count == 2
    assert [page.number for page in resume.pages] == [1, 2]

    empty_page = resume.pages[0]
    assert empty_page.blocks == []
    assert empty_page.diagnostics.is_empty is True
    assert empty_page.diagnostics.is_problematic is True
    assert "empty_page" in empty_page.diagnostics.issues
    assert empty_page.diagnostics.block_count == 0
    assert empty_page.diagnostics.text_char_count == 0

    text_page = resume.pages[1]
    assert text_page.diagnostics.is_empty is False
    assert text_page.diagnostics.is_problematic is False
    assert [block.page for block in text_page.blocks] == [2]


def test_parse_flags_image_only_page(tmp_path):
    document = pymupdf.open()
    page = document.new_page()
    pixmap = pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0, 0, 2, 2), 0)
    pixmap.set_rect(pixmap.irect, (255, 0, 0))
    page.insert_image(pymupdf.Rect(50, 50, 200, 200), stream=pixmap.tobytes("png"))
    path = _save(document, tmp_path)

    parsed_page = ResumeParser().parse(path).pages[0]

    assert parsed_page.diagnostics.is_empty is True
    assert parsed_page.diagnostics.is_problematic is True
    assert parsed_page.diagnostics.image_count == 1
    assert "empty_page" in parsed_page.diagnostics.issues
    assert "image_only_page" in parsed_page.diagnostics.issues


def test_parse_rejects_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        ResumeParser().parse(tmp_path / "missing.pdf")


def test_parse_rejects_non_pdf_file(tmp_path):
    path = Path(tmp_path / "resume.txt")
    path.write_text("not a pdf", encoding="utf-8")

    with pytest.raises(ValueError, match="Only PDF files are supported"):
        ResumeParser().parse(path)
