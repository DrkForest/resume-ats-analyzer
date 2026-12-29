from pathlib import Path

import pymupdf

from .models import PageDiagnostics, ParsedResume, ResumePage, TextBlock

_GAP_TOLERANCE = 0.5
_EDGE_TOLERANCE = 1.0


class ResumeParser:
    def parse(self, path: str | Path) -> ParsedResume:
        path = Path(path)

        if not path.exists():
            raise FileNotFoundError(f"File not found: {path}")

        if path.suffix.lower() != ".pdf":
            raise ValueError("Only PDF files are supported")

        document = pymupdf.open(path)

        try:
            pages = [
                self._parse_page(page, page_number)
                for page_number, page in enumerate(document, start=1)
            ]
        finally:
            document.close()

        return ParsedResume(
            filename=path.name,
            pages=pages,
        )

    def _parse_page(
        self,
        page: pymupdf.Page,
        page_number: int,
    ) -> ResumePage:
        blocks = []

        for block in page.get_text("blocks"):
            x0, y0, x1, y1, text, *_rest = block
            block_type = block[6] if len(block) > 6 else 0

            if block_type != 0:
                continue

            text = text.strip()

            if not text:
                continue

            blocks.append(
                TextBlock(
                    page=page_number,
                    text=text,
                    x0=x0,
                    y0=y0,
                    x1=x1,
                    y1=y1,
                )
            )

        ordered_blocks = _order_blocks(blocks)

        for reading_order, block in enumerate(ordered_blocks):
            block.reading_order = reading_order

        image_count = len(page.get_images(full=True))
        diagnostics = _diagnose_page(
            blocks=ordered_blocks,
            image_count=image_count,
            page_width=page.rect.width,
            page_height=page.rect.height,
        )

        return ResumePage(
            number=page_number,
            width=page.rect.width,
            height=page.rect.height,
            blocks=ordered_blocks,
            diagnostics=diagnostics,
        )


def _order_blocks(blocks: list[TextBlock]) -> list[TextBlock]:
    if len(blocks) <= 1:
        return list(blocks)

    vertical_split = _find_split(
        blocks,
        start=lambda block: block.x0,
        end=lambda block: block.x1,
    )
    if vertical_split is not None:
        left, right = vertical_split
        return _order_blocks(left) + _order_blocks(right)

    horizontal_split = _find_split(
        blocks,
        start=lambda block: block.y0,
        end=lambda block: block.y1,
    )
    if horizontal_split is not None:
        top, bottom = horizontal_split
        return _order_blocks(top) + _order_blocks(bottom)

    return _row_major(blocks)


def _find_split(
    blocks: list[TextBlock],
    start,
    end,
) -> tuple[list[TextBlock], list[TextBlock]] | None:
    ordered = sorted(
        blocks,
        key=lambda block: (start(block), end(block), block.y0, block.x0, block.text),
    )

    best_gap = _GAP_TOLERANCE
    best_split = None
    running_end = end(ordered[0])

    for index in range(1, len(ordered)):
        block = ordered[index]
        gap = start(block) - running_end

        if gap > best_gap:
            best_gap = gap
            best_split = index

        running_end = max(running_end, end(block))

    if best_split is None:
        return None

    return ordered[:best_split], ordered[best_split:]


def _row_major(blocks: list[TextBlock]) -> list[TextBlock]:
    ordered = sorted(
        blocks,
        key=lambda block: (block.y0, block.x0, block.y1, block.x1, block.text),
    )

    rows: list[list[TextBlock]] = []
    current_row: list[TextBlock] = []
    row_bottom = None

    for block in ordered:
        if current_row and block.y0 >= row_bottom - _GAP_TOLERANCE:
            rows.append(current_row)
            current_row = []
            row_bottom = None

        current_row.append(block)
        row_bottom = block.y1 if row_bottom is None else max(row_bottom, block.y1)

    if current_row:
        rows.append(current_row)

    result = []

    for row in rows:
        result.extend(
            sorted(
                row,
                key=lambda block: (block.x0, block.y0, block.x1, block.y1, block.text),
            )
        )

    return result


def _diagnose_page(
    blocks: list[TextBlock],
    image_count: int,
    page_width: float,
    page_height: float,
) -> PageDiagnostics:
    issues: list[str] = []
    char_count = sum(len(block.text) for block in blocks)
    is_empty = not blocks

    if is_empty:
        issues.append("empty_page")
        if image_count > 0:
            issues.append("image_only_page")

    if any(
        block.x0 < -_EDGE_TOLERANCE
        or block.y0 < -_EDGE_TOLERANCE
        or block.x1 > page_width + _EDGE_TOLERANCE
        or block.y1 > page_height + _EDGE_TOLERANCE
        for block in blocks
    ):
        issues.append("text_block_out_of_bounds")

    return PageDiagnostics(
        is_empty=is_empty,
        is_problematic=bool(issues),
        issues=issues,
        block_count=len(blocks),
        text_char_count=char_count,
        image_count=image_count,
    )
