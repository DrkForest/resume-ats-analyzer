import argparse
import sys
from pathlib import Path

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
        description="Analyze PDF resumes for ATS compatibility.",
    )
    parser.add_argument(
        "paths",
        nargs="+",
        help="Resume PDF file(s) or folder(s) containing PDF files",
    )
    parser.add_argument(
        "--dump-blocks",
        action="store_true",
        help="Also print parsed text blocks with bounding boxes.",
    )
    parser.add_argument(
        "-r",
        "--recursive",
        action="store_true",
        help="Search folders recursively for PDF files.",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    paths, errors = _collect_paths(args.paths, args.recursive)

    if errors:
        for error in errors:
            print(f"Error: {error}", file=sys.stderr)
        return 1

    exit_code = 0
    printed_reports = 0

    for path in paths:
        try:
            resume = ResumeParser().parse(path)
        except (FileNotFoundError, ValueError) as error:
            print(f"Error: {error}", file=sys.stderr)
            exit_code = 1
            continue

        report = analyze_resume(resume)

        if printed_reports:
            print()
        _print_report(resume, report)
        printed_reports += 1

        if args.dump_blocks:
            print()
            _print_raw_blocks(resume)

    return exit_code


def _collect_paths(
    inputs: list[str],
    recursive: bool,
) -> tuple[list[Path], list[str]]:
    paths: list[Path] = []
    errors: list[str] = []

    for raw_path in inputs:
        path = Path(raw_path)

        if not path.exists():
            errors.append(f"File not found: {path}")
            continue

        if path.is_dir():
            iterator = path.rglob("*") if recursive else path.iterdir()
            candidates = sorted(
                candidate
                for candidate in iterator
                if candidate.is_file() and candidate.suffix.lower() == ".pdf"
            )
            if not candidates:
                errors.append(f"No PDF files found in folder: {path}")
                continue
            paths.extend(candidates)
        else:
            paths.append(path)

    return paths, errors


def _print_report(resume: ParsedResume, report: ATSReport) -> None:
    print("=== ATS REPORT ===")
    print(f"File: {resume.filename}")
    print(f"Pages: {resume.page_count}")
    print(f"Blocks: {len(resume.blocks)}")
    print()
    print(f"Screening Verdict: {report.verdict}")
    _print_gate_reasons(report)
    print()

    print("Contacts:")
    print(f"  Name: {_display(report.contacts.name)}")
    print(f"  Email: {_display(report.contacts.email)}")
    print(f"  Phone: {_display(report.contacts.phone)}")
    print(f"  Normalized phone: {_display(report.contacts.normalized_phone)}")
    print(f"  LinkedIn: {_display(report.contacts.linkedin)}")
    print(f"  GitHub: {_display(report.contacts.github)}")
    print(f"  Portfolio: {_display(report.contacts.portfolio)}")
    print(f"  Contact status: {_contact_status(report)}")
    if report.likely_anonymized:
        print(
            "  Anonymization signals: "
            + "; ".join(report.anonymization_reasons)
        )
    print()

    print("Sections:")
    print(f"  Detected: {_format_sections(report.sections_found)}")
    print(f"  Missing core sections: {_format_sections(report.missing_sections)}")
    print()

    _print_issues(report.issues)


def _print_gate_reasons(report: ATSReport) -> None:
    if not report.gate_reasons:
        print("Gate Reasons: none")
        return

    issues_by_code: dict[str, ATSIssue] = {}
    for issue in report.issues:
        issues_by_code.setdefault(issue.code, issue)

    print("Gate Reasons:")
    for code in report.gate_reasons:
        issue = issues_by_code[code]
        print(f"  - {code}: {issue.message}")


def _contact_status(report: ATSReport) -> str:
    if report.likely_anonymized:
        return "likely anonymized"

    contacts = report.contacts
    if not any(
        (
            contacts.name,
            contacts.email,
            contacts.phone,
            contacts.linkedin,
            contacts.github,
            contacts.portfolio,
        )
    ):
        return "missing"

    if contacts.name and contacts.email and contacts.phone:
        return "detected"

    return "partial"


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
