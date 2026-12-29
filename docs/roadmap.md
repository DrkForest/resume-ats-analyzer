# Agent Roadmap

## Completed in Current MVP
- **Step 1 (Parser) — Complete:** `resume_analyzer/parser.py` extracts text blocks with bounding boxes, page numbers, column-aware reading order, and empty/problematic page diagnostics; covered by `tests/test_parser.py`.
- **Step 2 (Evaluation) — Partially complete:** Baseline findings for `evaluation/resumes/` (10089434.pdf, 10247517.pdf, 10553553.pdf) are recorded in `docs/evaluation-baseline.md` with reproducible script `scripts/evaluate_baseline.py`.
- **Step 3 (ATS Analyzer) — Initial implementation complete:** `resume_analyzer/ats.py` implements contacts (international phones/E.164-style normalization, email, LinkedIn, GitHub, portfolio), Cyrillic/Latin-diacritic names, multilingual sections (English/Ukrainian/German/French/Spanish), anonymization detection, readability/encoding artifacts, suspicious merged words, layout risks, missing info, and PASS/NEEDS_REVIEW/FAIL verdict with gate reasons; covered by `tests/test_ats.py`.
- **Step 4 (CLI Report) — Initial implementation complete:** `resume_analyzer/main.py` prints structured ATS reports for single files, multiple paths, folders, `--recursive`, and `--dump-blocks`; covered by `tests/test_cli.py`.

## Remaining Step 2 Items
- Add curated/synthetic tricky PDF fixtures (Canva-style exports, two-column layouts, tables, icons, image-only pages, multilingual and anonymized resumes) with expected parser and ATS outputs.
- Extend baseline evaluation beyond parser extraction to record ATS verdicts, contact/anonymization results, and gate reasons on the evaluation set.
- Use the fixture corpus to calibrate heuristics and decide whether a 0–100 score is justified.

## Post-MVP / V2+
- **V2:** DOCX/TXT parsing, deeper layout analysis (tables, text boxes, icon-based contact info), broader language/section coverage, richer phone-region inference.
- **V3:** Job description matching and requirement coverage.
- **V4:** More advanced rule-based recommendations and reporting.
- **Optional later:** Strictly dependency-light local one-file upload helper/UI if needed; domain judgment, DB/auth, SaaS, or LLM features remain out of scope unless explicitly requested.
