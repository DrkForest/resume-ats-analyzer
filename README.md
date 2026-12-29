# Resume ATS Analyzer

A lightweight, offline-first Python tool for checking whether a PDF resume parses cleanly and is likely to pass an Applicant Tracking System (ATS), while catching layout, encoding, contact, and content problems before submission.

## Problem Statement

ATS platforms often reject or misread resumes because of poor PDF structure, multi-column layouts, image-only pages, encoding artifacts, missing core sections, or contact details that parsers cannot recognize. This project analyzes resumes locally without uploading data, external APIs, or heavy ML models, and produces a clear report with extracted fields, concrete blockers, and actionable recommendations.

## Current Capabilities

- **PDF parsing (`resume_analyzer/parser.py`)**
  - Uses `import pymupdf`.
  - Extracts text blocks with bounding boxes, page numbers, and column-aware reading order.
  - Produces per-page diagnostics for empty pages, image-only pages, and out-of-bounds text.
- **Contacts and names (`resume_analyzer/ats.py`)**
  - Detects names in Latin script with diacritics and Cyrillic script.
  - Extracts email, international and US-style phone numbers, LinkedIn, GitHub, and portfolio URLs.
  - Provides E.164-style phone normalization (for example `+380`, `+49`, `+48`, NANP `+1`, and `00` international prefixes); national trunk numbers can use country hints.
  - Distinguishes ordinary missing contact fields from resumes that are **likely anonymized/redacted**.
- **Sections and content checks**
  - Detects core sections (Summary/Profile, Experience, Education, Skills) including headings embedded inside larger text blocks.
  - Includes multilingual section aliases (English, Ukrainian, German, French, Spanish).
  - Flags mojibake/encoding artifacts, suspicious merged words, dense text blocks, missing sections, low extractable text, multi-column layouts, excessive page count, and page diagnostic problems.
- **ATS screening simulation**
  - Produces a verdict of `PASS`, `NEEDS_REVIEW`, or `FAIL` with concrete gate reasons.
  - `PASS`: no blocking or warning-level issues.
  - `NEEDS_REVIEW`: warning-level issues such as layout risks, encoding artifacts, missing sections, or likely anonymization.
  - `FAIL`: error-level blockers such as missing email/phone on a non-anonymized resume, very low extractable text, or empty/image-only pages.
- **CLI (`resume_analyzer/main.py`)**
  - Single PDF files, multiple paths, or folders of PDFs.
  - Recursive folder scanning and optional raw block dumping.
  - Reports contacts, normalization, contact status/anonymization signals, detected/missing sections, severity-grouped issues with page locations/evidence, recommendations, verdict, and gate reasons.

## Installation

Requires Python 3.12+.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

The project is offline-first and uses the lightweight stack in `requirements.txt` (`PyMuPDF`, `pydantic`, `pytest`). Runtime models are typed standard-library dataclasses in `resume_analyzer/models.py`.

## CLI Usage

Analyze one resume:

```bash
python -m resume_analyzer.main path/to/resume.pdf
```

Analyze all PDFs in a folder (non-recursive):

```bash
python -m resume_analyzer.main path/to/resumes/
```

Analyze a folder recursively:

```bash
python -m resume_analyzer.main --recursive path/to/resumes/
```

Include raw parsed blocks with bounding boxes:

```bash
python -m resume_analyzer.main --dump-blocks path/to/resume.pdf
```

Multiple inputs are accepted:

```bash
python -m resume_analyzer.main resume-a.pdf resume-b.pdf path/to/folder/
```

Example report sections include:

```text
=== ATS REPORT ===
File: resume.pdf
Screening Verdict: NEEDS_REVIEW
Gate Reasons:
  - missing_section: Core section missing: skills.
...
Contacts:
  Name: ...
  Email: ...
  Normalized phone: +380441234567
  GitHub: ...
  Portfolio: ...
  Contact status: detected | partial | missing | likely anonymized
...
Issues (n):
  ERROR (...):
  WARNING (...):
```

## Project Layout

- `resume_analyzer/parser.py` — PDF text block extraction, reading order, page diagnostics.
- `resume_analyzer/ats.py` — contact/section/readability/layout/anonymization checks and screening verdict.
- `resume_analyzer/models.py` — typed dataclasses for blocks, pages, contacts, issues, and reports.
- `resume_analyzer/main.py` — CLI report and folder processing.
- `tests/` — parser, ATS, and CLI tests.
- `scripts/evaluate_baseline.py` — reproducible parser baseline runner for `evaluation/resumes/`.
- `docs/` — scope, roadmap, agent rules, synopsis, and evaluation baseline.

## Current Limitations

- **PDF only**: DOCX, TXT, and other formats are not supported yet.
- **No OCR**: scanned/image-only pages are diagnosed but not converted to text.
- **Heuristic, not validated at scale**: contact, name, anonymization, and layout checks are lightweight rules; they are intentionally not a 0–100 score yet and should be calibrated against a broader corpus.
- **Phone normalization** is E.164-style for explicit international numbers and NANP; national trunk-prefix numbers need a country hint in the text (for example Ukraine, Germany, or Poland) to infer a country code, and there is no full libphonenumber validation.
- **Limited language coverage**: section aliases cover English, Ukrainian, German, French, and Spanish; other languages may report false missing-section warnings.
- **Portfolio/URL detection** is heuristic and may require review for unusual domains or technical tokens.
- **No table/text-box classification** beyond block geometry and multi-column detection.
- **No web UI/upload endpoint** is implemented; the optional local helper was intentionally skipped to keep the scope dependency-light.
- **No Job Description matching or recruiter scoring**, and no LLM-based recommendations.

## Evaluation and Roadmap

See `docs/evaluation-baseline.md` for the recorded parser baseline on the three provided resumes. The implementation steps for the parser, initial ATS checks, and CLI report are complete. Remaining Step 2 work and Post-MVP/V2 items are tracked in `docs/roadmap.md`.
