# Agent Rules (OpenCode + DeepSeek)

1. Stay strictly within the current MVP step; do not add FastAPI, databases, auth, or LLMs.
2. Use `import pymupdf` (never `fitz`) and typed models from `resume_analyzer/models.py`.
3. Run `pytest` before finishing a step and provide a concise diff summary.
4. If a data contract or edge case is missing, propose a minimal update to `models.py` first instead of workarounds.
