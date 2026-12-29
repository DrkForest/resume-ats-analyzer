import sys

from .parser import ResumeParser


def main() -> None:
    if len(sys.argv) != 2:
        print("Usage: python -m resume_analyzer.main <resume.pdf>")
        sys.exit(1)

    path = sys.argv[1]

    parser = ResumeParser()
    resume = parser.parse(path)

    print(f"File: {resume.filename}")
    print(f"Pages: {resume.page_count}")
    print(f"Blocks: {len(resume.blocks)}")
    print()

    for page in resume.pages:
        print(f"=== PAGE {page.number} ===")

        for index, block in enumerate(page.blocks, start=1):
            print(
                f"\n[{index}] "
                f"bbox=({block.x0:.1f}, {block.y0:.1f}, "
                f"{block.x1:.1f}, {block.y1:.1f})"
            )
            print(block.text)


if __name__ == "__main__":
    main()