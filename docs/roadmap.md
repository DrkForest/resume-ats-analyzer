# Agent Roadmap

- **Step 1 (Parser):** Finish `resume_analyzer/parser.py` (blocks, bounding boxes, page numbers, reading order, empty/problematic page diagnostics) and add baseline tests in `tests/`.
- **Step 2 (Evaluation):** Record findings on `evaluation/resumes/` and add curated/synthetic tricky PDFs (Canva, two-column, tables, icons) with expected parse results.
- **Step 3 (ATS Analyzer):** Implement checks in `resume_analyzer/ats.py` (contacts, sections, merged words, layout risks, missing info).
- **Step 4 (CLI Report):** Update `resume_analyzer/main.py` to output a structured report with severity levels and recommendations.
- **Post-MVP:** V2 (DOCX/TXT, layout), V3 (JD matching), V4 (recommendations), SaaS/LLM.
