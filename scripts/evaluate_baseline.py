import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from resume_analyzer.parser import ResumeParser

DEFAULT_DIR = ROOT / "evaluation" / "resumes"


def main() -> None:
    parser = ResumeParser()
    args = sys.argv[1:]
    paths = [Path(arg) for arg in args] if args else sorted(DEFAULT_DIR.glob("*.pdf"))

    if not paths:
        raise SystemExit(f"No PDF files found in {DEFAULT_DIR}")

    for path in paths:
        resume = parser.parse(path)
        print(f"FILE: {resume.filename}")
        print(f"PAGES: {resume.page_count}  BLOCKS: {len(resume.blocks)}  CHARS: {len(resume.text)}")

        for page in resume.pages:
            diagnostics = page.diagnostics
            print(
                f"PAGE {page.number}: size={page.width:.1f}x{page.height:.1f} "
                f"blocks={diagnostics.block_count} chars={diagnostics.text_char_count} "
                f"images={diagnostics.image_count} empty={diagnostics.is_empty} "
                f"problematic={diagnostics.is_problematic} issues={diagnostics.issues}"
            )

            for block in page.blocks:
                preview = block.text.replace("\n", "\\n")[:80]
                print(
                    f"  [{block.reading_order}] "
                    f"bbox=({block.x0:.1f},{block.y0:.1f},{block.x1:.1f},{block.y1:.1f}) "
                    f"chars={len(block.text)} {preview!r}"
                )

        print()


if __name__ == "__main__":
    main()
