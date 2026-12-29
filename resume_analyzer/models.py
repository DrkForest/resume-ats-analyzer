from dataclasses import dataclass, field


@dataclass
class TextBlock:
    page: int
    text: str
    x0: float
    y0: float
    x1: float
    y1: float
    reading_order: int = 0

    @property
    def width(self) -> float:
        return self.x1 - self.x0

    @property
    def height(self) -> float:
        return self.y1 - self.y0


@dataclass
class PageDiagnostics:
    is_empty: bool = False
    is_problematic: bool = False
    issues: list[str] = field(default_factory=list)
    block_count: int = 0
    text_char_count: int = 0
    image_count: int = 0


@dataclass
class ResumePage:
    number: int
    width: float
    height: float
    blocks: list[TextBlock] = field(default_factory=list)
    diagnostics: PageDiagnostics = field(default_factory=PageDiagnostics)


@dataclass
class ParsedResume:
    filename: str
    pages: list[ResumePage] = field(default_factory=list)

    @property
    def page_count(self) -> int:
        return len(self.pages)

    @property
    def blocks(self) -> list[TextBlock]:
        return [
            block
            for page in self.pages
            for block in page.blocks
        ]

    @property
    def text(self) -> str:
        return "\n".join(
            block.text
            for block in self.blocks
            if block.text.strip()
        )