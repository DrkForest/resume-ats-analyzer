import argparse
import sys

from .ats import analyze_resume
from .models import ATSIssue, ATSReport, ParsedResume
from .parser import ResumeParser

_SEVERITY_ORDER = {
    "error": 0,
    "warning": 1,
    "info": 2,
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m resume_analyzer.main",
        description="Analyze a PDF resume for ATS compatibility.",
    )
    parser.add_argument("path", help="Path to the resume PDF")
    parser.add_argument(
        "--dump-blocks",
        action="store_true",
        help="Also print parsed text blocks with bounding boxes.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    try:
        resume = ResumeParser().parse(args.path)
    except (FileNotFoundError, ValueError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1

    report = analyze_resume(resume)
    _print_report(resume, report)

    if args.dump_blocks:
        print()
        _print_raw_blocks(resume)

    return 0


def _print_report(resume: ParsedResume, report: ATSReport) -> None:
    print("=== ATS REPORT ===")
    print(f"File: {resume.filename}")
    print(f"Pages: {resume.page_count}")
    print(f"Blocks: {len(resume.blocks)}")
    print()

    print("Contacts:")
    print(f"  Name: {_display(report.contacts.name)}")
    print(f"  Email: {_display(report.contacts.email)}")
    print(f"  Phone: {_display(report.contacts.phone)}")
    print(f"  LinkedIn: {_display(report.contacts.linkedin)}")
    print()

    print("Sections:")
    print(f"  Detected: {_format_sections(report.sections_found)}")
    print(f"  Missing core sections: {_format_sections(report.missing_sections)}")
    print()

    _print_issues(report.issues)


def _print_issues(issues: list[ATSIssue]) -> None:
    ordered = sorted(
        issues,
        key=lambda issue: _SEVERITY_ORDER.get(issue.severity.lower(), 3),
    )

    print(f"Issues ({len(ordered)}):")

    if not ordered:
        print("  No ATS issues detected.")
        return

    grouped: dict[str, list[ATSIssue]] = {}
    for issue in ordered:
        grouped.setdefault(issue.severity.lower(), []).append(issue)

    for severity, group in grouped.items():
        print(f"  {severity.upper()} ({len(group)}):")
        for issue in group:
            print(f"    - [{issue.code}] {issue.message}")
            print(f"      Location: {_issue_location(issue)}")
            if issue.evidence:
                print(f"      Evidence: {issue.evidence}")
            if issue.recommendation:
                print(f"      Recommendation: {issue.recommendation}")


def _issue_location(issue: ATSIssue) -> str:
    if issue.page is not None:
        return f"Page {issue.page}"
    return "Document-wide"


def _format_sections(sections: list[str]) -> str:
    if not sections:
        return "none"
    return ", ".join(section.title() for section in sections)


def _display(value: str | None) -> str:
    return value if value else "Not detected"


def _print_raw_blocks(resume: ParsedResume) -> None:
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
    raise SystemExit(main())
