# Evaluation Baseline (Step 2)

Baseline run of `ResumeParser` on the three provided evaluation resumes.

Reproduce with:

```bash
.venv/bin/python scripts/evaluate_baseline.py
```

Or against specific files:

```bash
.venv/bin/python scripts/evaluate_baseline.py evaluation/resumes/10089434.pdf
```

## Summary

| File | Pages | Blocks | Text chars | Images | Page diagnostics |
| --- | ---: | ---: | ---: | ---: | --- |
| `10089434.pdf` | 2 | 16 | 8,273 | 0 | All pages clean |
| `10247517.pdf` | 2 | 8 | 7,053 | 0 | All pages clean |
| `10553553.pdf` | 2 | 19 | 4,983 | 0 | All pages clean |

All pages are US Letter (`595.0 x 842.0` pt). Every page has extractable text, zero images, no empty pages, no out-of-bounds blocks, and no `is_problematic` flags.

## Per-file findings

### `10089434.pdf`

- **Extraction quality:** Complete, readable text for both pages (page 1: 7 blocks / 4,801 chars; page 2: 9 blocks / 3,457 chars). Bullet text and skills lists extract cleanly.
- **Reading order:** Correct top-to-bottom order. The two-column `Highlights` section is split into left and right blocks and ordered left-column then right-column, after the `Highlights` heading. The long experience block at the end of page 1 continues naturally into page 2.
- **Block segmentation:** Section headings are merged into neighboring blocks: title + `Summary` (page 1 block 0), `Experience` + first role header (page 1 block 5), and `Education` + degree line (page 2 block 3). Text is not lost, but Step 3 heading/section detection should handle heading text embedded in larger blocks.
- **Encoding/content artifacts:** Location separators contain mojibake `ï¼​` (fullwidth colon plus zero-width character), and en dashes appear as `â€“` in a few places. One source-level typo (`manchine`) is present.
- **Page diagnostics:** No issues (`is_empty=False`, `is_problematic=False`, `issues=[]` on both pages).

### `10247517.pdf`

- **Extraction quality:** All text is extractable, but blocks are large and combine headings with body text (page 1: 6 blocks / 5,503 chars; page 2: 2 blocks / 1,543 chars).
- **Reading order:** Top-to-bottom order is preserved: summary, first role, second role, trailing role headers, then page 2 education/skills. No multi-column inversion observed.
- **Block segmentation:** Page 1 block 0 merges the title, `Professional Summary`, summary paragraph, `Experience`, and the first job header. Page 1 block 4 collapses multiple role lines plus the `Accomplishments` heading into one block at the page bottom, leaving the heading orphaned from any following accomplishments text. This is a segmentation/ordering ambiguity to account for in ATS checks.
- **Content anomalies:** The date `02/1753` is implausible (likely a source/export anomaly). Several sentences are concatenated without whitespace (`Specialists.Configured`, `Georgia.Supported`, `servers.Advanced`, `Administrator.Slashed`), and `TeamBuilding/Training` is merged. The software list is duplicated/overlapped across the page break: page 1 block 5 repeats the beginning of page 2 block 0.
- **Encoding artifacts:** Location separators contain `ï¼​`; page 2 has `Â CompTIA`.
- **Page diagnostics:** No issues on either page.

### `10553553.pdf`

- **Extraction quality:** Complete, readable text (page 1: 14 blocks / 3,614 chars; page 2: 5 blocks / 1,351 chars). Role headers and bullet blocks are separated cleanly.
- **Reading order:** Correct top-to-bottom order. The two-column `Highlights` section (page 1 blocks 1 and 2, with slightly offset top coordinates) is ordered left-column then right-column after the heading embedded at the end of page 1 block 0. Alternating role headers and descriptions remain in source order across both pages.
- **Block segmentation:** Page 1 block 0 merges title, `Summary`, summary paragraph, and `Highlights` heading. Page 1 block 3 merges `Experience` with the first role header. Page 2 block 4 merges `Education`, degree lines, `Skills`, and the skills list.
- **Content anomalies:** Page 1 ends with a `Network Administrator` role dated `10/2008 to 05/2011` and page 2 starts with a similarly named role dated `10/2008 to 12/2009`; this appears to be source duplication/overlap rather than a parser ordering error.
- **Encoding artifacts:** `Project trackingÂ ` contains a mojibake/non-breaking-space artifact; location separators contain `ï¼​`.
- **Page diagnostics:** No issues on either page.

## Cross-cutting observations

- **No reading-order inversions** were detected in the three baseline resumes. Column-aware ordering worked for both `Highlights` sections.
- **Main parser weakness is block granularity:** PyMuPDF clusters adjacent headings and paragraphs, and occasionally many role headers into one block. Text is preserved, but downstream section/contact detection must tolerate headings embedded in block text and split on line boundaries where appropriate.
- **Mojibake and merged words** originate from the PDFs/font mappings rather than the block-ordering logic, but are relevant inputs for later ATS checks (suspicious merged words, contact/location parsing).
- **Page diagnostics are clean** across all six pages, confirming these files are normal text-based controls. Tricky-layout fixtures (Canva-style exported layouts, tables, icons, image-only pages) are still needed to exercise warning paths beyond the synthetic parser tests.
