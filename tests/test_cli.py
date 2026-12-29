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
                    "Jane Doe\njane@example.com | (555) 123-4567\n"
                    "linkedin.com/in/janedoe | github.com/janedoe | janedoe.dev",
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
    assert "Screening Verdict: PASS" in captured.out
    assert "Gate Reasons: none" in captured.out
    assert "Contacts:" in captured.out
    assert "Name: Jane Doe" in captured.out
    assert "Email: jane@example.com" in captured.out
    assert "Phone: (555) 123-4567" in captured.out
    assert "Normalized phone: +15551234567" in captured.out
    assert "LinkedIn: linkedin.com/in/janedoe" in captured.out
    assert "GitHub: github.com/janedoe" in captured.out
    assert "Portfolio: janedoe.dev" in captured.out
    assert "Contact status: detected" in captured.out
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
    assert "Screening Verdict: FAIL" in captured.out
    assert "Gate Reasons:" in captured.out
    assert "Issues (" in captured.out
    assert "ERROR (" in captured.out
    assert "WARNING (" in captured.out
    assert captured.out.index("ERROR (") < captured.out.index("WARNING (")
    assert "[missing_email]" in captured.out
    assert "[missing_phone]" in captured.out
    assert "[missing_section]" in captured.out
    assert "[encoding_artifacts]" in captured.out
    assert "[empty_page]" in captured.out
    assert "Contact status: missing" in captured.out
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


def test_cli_processes_folder_of_pdfs(tmp_path, capsys):
    folder = tmp_path / "batch"
    folder.mkdir()
    _write_pdf(
        folder / "a_first.pdf",
        [
            [
                (
                    "Jane Doe\njane@example.com | (555) 123-4567",
                    14,
                ),
                (
                    "Summary\nExperienced software engineer focused on reliable "
                    "systems and measurable results.",
                    12,
                ),
                (
                    "Experience\nSoftware Engineer, Acme Corp\nBuilt systems.",
                    12,
                ),
                ("Education\nBachelor of Science", 12),
                ("Skills\nPython, SQL", 12),
            ]
        ],
    )
    _write_pdf(
        folder / "b_second.pdf",
        [
            [
                ("Professional Summary\nTechnologist with experience.", 12),
            ]
        ],
    )
    (folder / "ignore.txt").write_text("not a pdf", encoding="utf-8")

    result = main([str(folder)])

    captured = capsys.readouterr()
    assert result == 0
    assert "File: a_first.pdf" in captured.out
    assert "File: b_second.pdf" in captured.out
    assert captured.out.count("=== ATS REPORT ===") == 2
    assert captured.out.count("Screening Verdict:") == 2
    assert "ignore.txt" not in captured.out


def test_cli_processes_folder_recursively(tmp_path, capsys):
    folder = tmp_path / "batch"
    nested = folder / "nested"
    nested.mkdir(parents=True)
    _write_pdf(
        nested / "nested_resume.pdf",
        [
            [
                (
                    "Jane Doe\njane@example.com | (555) 123-4567",
                    14,
                ),
                (
                    "Summary\nExperienced engineer focused on reliable systems.",
                    12,
                ),
                ("Experience\nEngineer", 12),
                ("Education\nBachelor of Science", 12),
                ("Skills\nPython, SQL", 12),
            ]
        ],
    )

    result = main(["--recursive", str(folder)])

    captured = capsys.readouterr()
    assert result == 0
    assert "File: nested_resume.pdf" in captured.out
    assert "Screening Verdict:" in captured.out
