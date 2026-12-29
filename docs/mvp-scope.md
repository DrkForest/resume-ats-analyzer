# MVP Scope

## Problem Statement
Resumes are frequently misread or rejected by Applicant Tracking Systems because of layout structure, encoding problems, missing core information, or unrecognized contact details. The MVP provides a lightweight, offline-first local analyzer that extracts resume content from PDFs, reports ATS compatibility risks, identifies likely anonymized resumes, and simulates a parse/screening verdict with concrete blockers and recommendations.

## In Scope
- **PDF parser** (`pymupdf`, using `import pymupdf`): text blocks, bounding boxes, page numbers, column-aware reading order, and per-page diagnostics (empty page, image-only page, out-of-bounds text).
- **Layout and reading-order analysis**: multi-column layout risk, dense text blocks, excessive page count, and page diagnostic mapping.
- **International contact and name detection**:
  - Latin names with diacritics and Cyrillic names.
  - Email, LinkedIn, GitHub, portfolio/website links.
  - International phone formats (`+380`, `+49`, `+48`, NANP `+1`, `00` international prefixes) with E.164-style normalization; national trunk numbers where a country hint is available.
- **Anonymization distinction**: classify missing contact information vs. resumes that appear intentionally anonymized/redacted, with signals and adjusted contact severity.
- **Section detection**: core sections (Summary/Profile, Experience, Education, Skills) including headings embedded inside larger blocks, with English/Ukrainian/German/French/Spanish aliases.
- **Structure and ATS checks**: encoding/mojibake artifacts, suspicious merged words, readability/low text content, missing core sections, contact problems, layout risks, and missing core info.
- **Screening simulation**: `PASS`, `NEEDS_REVIEW`, or `FAIL` verdict derived from issue severity, with concrete gate reasons and extraction fields.
- **CLI report**: single files, multiple paths, folders, `--recursive`, and `--dump-blocks`; severity-grouped issues, locations/evidence, recommendations, contacts, and sections.
- **Tests and baseline evaluation**: parser, ATS, CLI tests, and `docs/evaluation-baseline.md` with reproducible baseline script.

## Out of Scope
- FastAPI / Django / frontend / web upload service / auth / user accounts / database / SaaS infrastructure / payments.
- LLMs, AI recommendations, job description matching, and recruiter scoring.
- DOCX/TXT and other non-PDF formats (Post-MVP/V2).
- OCR for scanned image-only pages.
- Calibrated 0–100 scoring (only after broader evaluation/calibration).
- Full libphonenumber-level validation and exhaustive language coverage.
