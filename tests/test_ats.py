import pytest

from resume_analyzer.ats import ATSAnalyzer, analyze_resume
from resume_analyzer.models import (
    PageDiagnostics,
    ParsedResume,
    ResumePage,
    TextBlock,
)


def _sequential_page(number, texts):
    blocks = []
    y = 30.0

    for index, text in enumerate(texts):
        height = max(1, len(text.splitlines())) * 14 + 4
        blocks.append(
            TextBlock(
                page=number,
                text=text,
                x0=50,
                y0=y,
                x1=500,
                y1=y + height,
                reading_order=index,
            )
        )
        y += height + 12

    return ResumePage(
        number=number,
        width=595,
        height=842,
        blocks=blocks,
    )


def _resume(*pages):
    return ParsedResume(filename="resume.pdf", pages=list(pages))


def _codes(report):
    return [issue.code for issue in report.issues]


def test_clean_resume_has_contacts_sections_and_no_issues():
    resume = _resume(
        _sequential_page(
            1,
            [
                "Jane Doe\njane@example.com | (555) 123-4567 | linkedin.com/in/janedoe",
                (
                    "Summary\nExperienced software engineer focused on reliable "
                    "backend systems, clear communication, and measurable results."
                ),
                (
                    "Experience\nSoftware Engineer, Acme Corp\n"
                    "Built reliable systems and improved deployment workflows."
                ),
            ],
        ),
        _sequential_page(
            2,
            [
                "Education\nBachelor of Science in Computer Science",
                "Skills\nPython, SQL, Linux, Git",
            ],
        ),
    )

    report = ATSAnalyzer().analyze(resume)

    assert report.filename == "resume.pdf"
    assert report.contacts.name == "Jane Doe"
    assert report.contacts.email == "jane@example.com"
    assert report.contacts.phone == "(555) 123-4567"
    assert report.contacts.normalized_phone == "+15551234567"
    assert report.contacts.linkedin == "linkedin.com/in/janedoe"
    assert report.contacts.github is None
    assert report.contacts.portfolio is None
    assert report.sections_found == [
        "summary",
        "experience",
        "education",
        "skills",
    ]
    assert report.missing_sections == []
    assert report.encoding_artifacts == []
    assert report.merged_words == []
    assert report.issues == []
    assert report.likely_anonymized is False
    assert report.anonymization_reasons == []
    assert report.verdict == "PASS"
    assert report.gate_reasons == []
    assert not hasattr(report, "score")


def test_section_detection_handles_embedded_headings_and_aliases():
    resume = _resume(
        _sequential_page(
            1,
            [
                (
                    "John Smith\nProfessional Summary\nAccomplished leader.\n"
                    "Work Experience\nManager\n"
                    "Academic Background\nMBA\n"
                    "Technical Skills\nPython\n"
                    "Certifications\nAWS\n"
                    "Selected Projects\nPayments"
                )
            ],
        )
    )

    report = analyze_resume(resume)

    assert report.sections_found == [
        "summary",
        "experience",
        "education",
        "skills",
        "certifications",
        "projects",
    ]
    assert report.missing_sections == []


def test_missing_core_sections_are_reported():
    resume = _resume(_sequential_page(1, ["Jane Doe\nEducation\nBS Computer Science"]))

    report = ATSAnalyzer().analyze(resume)

    assert report.sections_found == ["education"]
    assert report.missing_sections == ["summary", "experience", "skills"]
    missing_issues = [issue for issue in report.issues if issue.code == "missing_section"]
    assert [issue.evidence for issue in missing_issues] == [
        "summary",
        "experience",
        "skills",
    ]
    assert all(issue.category == "missing_info" for issue in missing_issues)


def test_missing_contact_information_is_reported():
    resume = _resume(
        _sequential_page(
            1,
            [
                "Professional Summary\nTechnologist with experience.\n"
                "Experience\nEngineer\n"
                "Education\nBS\n"
                "Skills\nPython"
            ],
        )
    )

    report = ATSAnalyzer().analyze(resume)

    assert report.contacts.name is None
    assert report.contacts.email is None
    assert report.contacts.phone is None
    assert {"missing_name", "missing_email", "missing_phone"}.issubset(
        set(_codes(report))
    )
    assert report.likely_anonymized is False
    assert report.verdict == "FAIL"
    assert "missing_email" in report.gate_reasons
    assert "missing_phone" in report.gate_reasons


@pytest.mark.parametrize(
    ("name", "phone", "normalized"),
    [
        ("José García", "+49 30 12345678", "+493012345678"),
        ("Łukasz Żółć", "+48 22 123 45 67", "+48221234567"),
        ("Олександр Коваленко", "+380 44 123 45 67", "+380441234567"),
    ],
)
def test_international_names_and_phone_normalization(name, phone, normalized):
    resume = _resume(
        _sequential_page(
            1,
            [
                f"{name}\n{phone}",
                "Summary\nEngineer with international experience.",
            ],
        )
    )

    report = ATSAnalyzer().analyze(resume)

    assert report.contacts.name == name
    assert report.contacts.phone == phone
    assert report.contacts.normalized_phone == normalized


def test_ukrainian_contacts_links_sections_and_pass_verdict():
    resume = _resume(
        _sequential_page(
            1,
            [
                (
                    "Олександр Коваленко\n+380 44 123 45 67\n"
                    "oleksandr@example.org\nlinkedin.com/in/oleksandr-k\n"
                    "github.com/oleksandr-k\nportfolio.oleksandr.dev"
                ),
                (
                    "Профіль\nДосвідчений інженер програмного забезпечення з "
                    "фокусом на надійні системи та вимірювані результати."
                ),
                (
                    "Досвід роботи\nІнженер, Acme Corp\n"
                    "Розробка та підтримка внутрішніх платформ."
                ),
            ],
        ),
        _sequential_page(
            2,
            [
                "Освіта\nБакалавр комп'ютерних наук",
                "Навички\nPython, SQL, Linux, Git",
            ],
        ),
    )

    report = ATSAnalyzer().analyze(resume)

    assert report.contacts.name == "Олександр Коваленко"
    assert report.contacts.phone == "+380 44 123 45 67"
    assert report.contacts.normalized_phone == "+380441234567"
    assert report.contacts.linkedin == "linkedin.com/in/oleksandr-k"
    assert report.contacts.github == "github.com/oleksandr-k"
    assert report.contacts.portfolio == "portfolio.oleksandr.dev"
    assert report.sections_found == [
        "summary",
        "experience",
        "education",
        "skills",
    ]
    assert report.issues == []
    assert report.verdict == "PASS"


def test_national_phone_normalized_with_country_hint():
    resume = _resume(
        _sequential_page(
            1,
            [
                "Іван Петренко\nКиїв, Україна\n044 123 45 67",
                "Профіль\nІнженер.",
            ],
        )
    )

    report = ATSAnalyzer().analyze(resume)

    assert report.contacts.name == "Іван Петренко"
    assert report.contacts.phone == "044 123 45 67"
    assert report.contacts.normalized_phone == "+380441234567"


def test_anonymized_resume_is_distinguished_from_missing_contacts():
    summary = (
        "Experienced software engineer focused on reliable backend systems, "
        "clear communication, measurable results, and secure deployments."
    ) * 2

    anonymized = _resume(
        _sequential_page(
            1,
            [
                f"Summary\n{summary}\nExperience\nEngineer\n"
                "Education\nBS Computer Science\nSkills\nPython, SQL"
            ],
        )
    )
    anon_report = ATSAnalyzer().analyze(anonymized)

    assert anon_report.likely_anonymized is True
    assert anon_report.anonymization_reasons
    assert "likely_anonymized" in _codes(anon_report)
    assert "likely_anonymized" in anon_report.gate_reasons
    assert anon_report.verdict == "NEEDS_REVIEW"
    missing_email = next(
        issue for issue in anon_report.issues if issue.code == "missing_email"
    )
    assert missing_email.severity == "warning"

    named_only = _resume(
        _sequential_page(
            1,
            [
                f"Jane Doe\nSummary\n{summary}\nExperience\nEngineer\n"
                "Education\nBS Computer Science\nSkills\nPython, SQL"
            ],
        )
    )
    named_report = ATSAnalyzer().analyze(named_only)

    assert named_report.likely_anonymized is False
    assert named_report.verdict == "FAIL"
    missing_email = next(
        issue for issue in named_report.issues if issue.code == "missing_email"
    )
    assert missing_email.severity == "error"
    assert "missing_email" in named_report.gate_reasons


def test_portfolio_detection_ignores_technical_tokens_and_merged_sentences():
    resume = _resume(
        _sequential_page(
            1,
            [
                (
                    "Jane Doe\njane@example.com\n+1 (555) 123-4567\n"
                    "Summary\nExperienced engineer working with VB.Net and "
                    "specialists.Configured systems.\n"
                    "Experience\nEngineer\nEducation\nBS\nSkills\nPython"
                )
            ],
        )
    )

    report = ATSAnalyzer().analyze(resume)

    assert report.contacts.portfolio is None
    assert report.contacts.normalized_phone == "+15551234567"


def test_warning_only_resume_gets_needs_review_verdict():
    resume = _resume(
        _sequential_page(
            1,
            [
                "Jane Doe\njane@example.com\n+1 (555) 123-4567",
                (
                    "Summary\nExperienced engineer working on reliable systems. "
                    "Project trackingÂ \n"
                    "Delivery focused on measurable outcomes and clear communication "
                    "across distributed teams and stakeholders."
                ),
                "Experience\nSoftware Engineer\nBuilt systems.",
                "Education\nBS Computer Science",
                "Skills\nPython, SQL",
            ],
        )
    )

    report = ATSAnalyzer().analyze(resume)

    assert report.verdict == "NEEDS_REVIEW"
    assert report.gate_reasons == ["encoding_artifacts"]


def test_name_detection_stops_at_first_section_heading():
    resume = _resume(
        _sequential_page(
            1,
            [
                "INFORMATION TECHNOLOGY TECHNICIAN I\nSummary",
                "Highlights",
                "Active Directory\nGroup Policy Objects",
                "Experience\nTechnician",
            ],
        )
    )

    report = ATSAnalyzer().analyze(resume)

    assert report.contacts.name is None


def test_encoding_artifacts_and_suspicious_merged_words_are_reported():
    resume = _resume(
        _sequential_page(
            1,
            [
                (
                    "Jane Doe\njane@example.com\n555-123-4567\n"
                    "Summary\nEngineer working with mobile apps.\n"
                    "Location ï¼ City\nProject trackingÂ \n"
                    "TeamBuilding with PowerPoint and ActiveDirectory.\n"
                    "Specialists.Configured systems for clients."
                )
            ],
        )
    )

    report = ATSAnalyzer().analyze(resume)

    assert "ï¼" in report.encoding_artifacts
    assert "Â" in report.encoding_artifacts
    assert "TeamBuilding" in report.merged_words
    assert "ActiveDirectory" in report.merged_words
    assert "Specialists.Configured" in report.merged_words
    assert "PowerPoint" not in report.merged_words
    assert {"encoding_artifacts", "suspicious_merged_words"}.issubset(
        set(_codes(report))
    )


def test_dense_text_block_and_low_text_content_are_reported():
    dense_resume = _resume(
        _sequential_page(
            1,
            [
                "Jane Doe\njane@example.com\n555-123-4567\nSummary\n"
                + "word " * 400
            ],
        )
    )
    dense_report = ATSAnalyzer().analyze(dense_resume)

    assert "dense_text_block" in _codes(dense_report)
    dense_issue = next(
        issue for issue in dense_report.issues if issue.code == "dense_text_block"
    )
    assert dense_issue.page == 1
    assert dense_issue.category == "readability"

    sparse_resume = _resume(_sequential_page(1, ["Hi"]))
    sparse_report = ATSAnalyzer().analyze(sparse_resume)

    assert "low_text_content" in _codes(sparse_report)


def test_page_diagnostics_map_to_layout_issues():
    resume = _resume(
        ResumePage(
            number=1,
            width=595,
            height=842,
            blocks=[],
            diagnostics=PageDiagnostics(
                is_empty=True,
                is_problematic=True,
                issues=["empty_page"],
            ),
        ),
        ResumePage(
            number=2,
            width=595,
            height=842,
            blocks=[],
            diagnostics=PageDiagnostics(
                is_empty=True,
                is_problematic=True,
                issues=["empty_page", "image_only_page"],
                image_count=1,
            ),
        ),
        ResumePage(
            number=3,
            width=595,
            height=842,
            blocks=[
                TextBlock(
                    page=3,
                    text="Text",
                    x0=50,
                    y0=50,
                    x1=100,
                    y1=70,
                )
            ],
            diagnostics=PageDiagnostics(
                is_problematic=True,
                issues=["text_block_out_of_bounds"],
                block_count=1,
                text_char_count=4,
            ),
        ),
    )

    report = ATSAnalyzer().analyze(resume)
    codes = _codes(report)

    assert codes.count("empty_page") == 2
    assert "image_only_page" in codes
    assert "text_block_out_of_bounds" in codes
    assert "excessive_page_count" in codes


def test_multi_column_layout_is_reported():
    resume = _resume(
        ResumePage(
            number=1,
            width=595,
            height=842,
            blocks=[
                TextBlock(
                    page=1,
                    text="Left column\nline two\nline three",
                    x0=50,
                    y0=100,
                    x1=250,
                    y1=160,
                    reading_order=0,
                ),
                TextBlock(
                    page=1,
                    text="Right column\nline two\nline three",
                    x0=300,
                    y0=100,
                    x1=500,
                    y1=160,
                    reading_order=1,
                ),
            ],
        )
    )

    report = ATSAnalyzer().analyze(resume)

    multi_column_issues = [
        issue for issue in report.issues if issue.code == "multi_column_layout"
    ]
    assert len(multi_column_issues) == 1
    assert multi_column_issues[0].page == 1
    assert multi_column_issues[0].category == "layout"
