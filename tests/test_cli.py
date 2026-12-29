import pymupdf

from resume_analyzer.main import main


def _write_pdf(path, pages):
    document = pymupdf.open()
    for texts in pages:
        page = document.new_page(width=595, height=842)
        y = 50
        for text, fontsize in texts:
            page.insert_text((50, y), text, fontsize=fontsize)
            y += 90
    document.save(path)
    document.close()
    return path


def _clean_resume_pdf(tmp_path):
    return _write_pdf(
        tmp_path / "clean.pdf",
        [
            [
                (
                    "Jane Doe\njane@example.com | (555) 123-4567 | "
                    "linkedin.com/in/janedoe",
                    14,
                ),
                (
                    "Summary\nExperienced software engineer focused on reliable "
                    "systems and measurable results.",
                    12,
                ),
                (
                    "Experience\nSoftware Engineer, Acme Corp\n"
                    "Built reliable systems and improved deployment workflows.",
                    12,
                ),
                ("Education\nBachelor of Science in Computer Science", 12),
                ("Skills\nPython, SQL, Linux, Git", 12),
            ]
        ],
    )


def _issue_resume_pdf(tmp_path):
    return _write_pdf(
        tmp_path / "issues.pdf",
        [
            [
                (
                    "Professional Summary\nTechnologist with experience.",
                    12,
                ),
                ("Location ï¼ City\nProject trackingÂ ", 12),
            ],
            [],
        ],
    )


def test_cli_prints_ats_report_for_clean_resume(tmp_path, capsys):
    path = _clean_resume_pdf(tmp_path)

    result = main([str(path)])

    captured = capsys.readouterr()
    assert result == 0
    assert "=== ATS REPORT ===" in captured.out
    assert "Contacts:" in captured.out
    assert "Name: Jane Doe" in captured.out
    assert "Email: jane@example.com" in captured.out
    assert "Phone: (555) 123-4567" in captured.out
    assert "LinkedIn: linkedin.com/in/janedoe" in captured.out
    assert "Sections:" in captured.out
    assert "Detected: Summary, Experience, Education, Skills" in captured.out
    assert "Missing core sections: none" in captured.out
    assert "Issues (0):" in captured.out
    assert "No ATS issues detected." in captured.out
    assert "=== PAGE 1 ===" not in captured.out


def test_cli_groups_issues_by_severity_with_locations_and_recommendations(
    tmp_path, capsys
):
    path = _issue_resume_pdf(tmp_path)

    result = main([str(path)])

    captured = capsys.readouterr()
    assert result == 0
    assert "Issues (" in captured.out
    assert "ERROR (" in captured.out
    assert "WARNING (" in captured.out
    assert captured.out.index("ERROR (") < captured.out.index("WARNING (")
    assert "[missing_email]" in captured.out
    assert "[missing_phone]" in captured.out
    assert "[missing_section]" in captured.out
    assert "[encoding_artifacts]" in captured.out
    assert "[empty_page]" in captured.out
    assert "Location: Page 2" in captured.out
    assert "Location: Document-wide" in captured.out
    assert "Recommendation:" in captured.out


def test_cli_dump_blocks_preserves_raw_block_output(tmp_path, capsys):
    path = _clean_resume_pdf(tmp_path)

    result = main(["--dump-blocks", str(path)])

    captured = capsys.readouterr()
    assert result == 0
    assert "=== ATS REPORT ===" in captured.out
    assert "=== PAGE 1 ===" in captured.out
    assert "bbox=(" in captured.out
    assert "Jane Doe" in captured.out


def test_cli_reports_missing_file_error(tmp_path, capsys):
    missing = tmp_path / "missing.pdf"

    result = main([str(missing)])

    captured = capsys.readouterr()
    assert result == 1
    assert "Error: File not found" in captured.err
    assert captured.out == ""
