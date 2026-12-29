# MVP Scope

## In Scope
- PDF Parser (`pymupdf`, using `import pymupdf`) with text blocks, bounding boxes, page numbers, reading order, and page diagnostics.
- Layout and reading order analysis.
- Section detection and contact detection.
- Structure and ATS analysis (readability, suspicious merged words, layout risks, missing core info).
- CLI report (issues, severity, recommendations; 0–100 score only after calibration on test resumes).

## Out of Scope
- FastAPI / Django, frontend, auth, user accounts, database, SaaS infra, payments.
- LLMs / AI recommendations, job description matching, recruiter scoring.
