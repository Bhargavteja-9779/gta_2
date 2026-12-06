# Final audit and readiness decision

Date: 2026-12-06. Target journal: Frontiers in Plant Science (Original Research).

## 1. Consistency audit
| Check | Result |
|---|---|
| Every number in Abstract, Results, Discussion, Tables and cover letter is rendered from `tables/` by `[[ ]]` expressions (Jinja StrictUndefined; build fails on missing values) | ✔ |
| Claim–evidence audit (`REVIEW/claim_evidence_audit.md`): 25 claims checked against the final data at build time | ✔ 25/25 hold, 0 failed |
| Final non-CNN tables identical to the preview tables the text was drafted against (max abs. difference 0, timing tables excepted) | ✔ |
| Title, Abstract and Discussion reflect corrected findings (offsets large but not dominant; source-only components; external k ≤ 2 penalty; single external N target; Holm-all sensitivity) | ✔ |
| Figures regenerated from final results; visually inspected (Fig. 1 text overflow, Fig. 6 titles, Fig. S1 layout fixed) | ✔ |
| Table layout in PDF/DOCX (column widths sized to content) | ✔ |
| Deviations and post-hoc analyses disclosed in Methods 2.9, Discussion 4.7 and `code/docs/preregistration.md` | ✔ |

## 2. Citation audit
`REVIEW/citation_audit.md`: 0 in-text citations missing from the verified list. All references come from
Crossref/DataCite records (`manuscript/refs/`). Five verified but uncited references are omitted from the list.

## 3. Reproducibility audit
| Check | Result |
|---|---|
| `python -m pytest tests -q` | ✔ 14 passed |
| `python run_all.py --mode quick` (end to end) | ✔ after fixing the sensitivity step to skip analyses with empty inputs in quick mode (it had crashed on an empty confirmatory table); full-mode tables unchanged by the fix |
| Full run (`--mode full`), all steps | ✔ (transfer 1,042 s; CNN 9,164 s; robustness 338 s; timing/stats/figures < 1 min) |
| Determinism: sensitivity replay reproduces stored EB results | ✔ max abs. diff 2.2e-16 (GSTI, 900 cells), 1.1e-16 (external, 324 cells) |
| Environment and versions logged | ✔ `results/experiment_logs/run_full_*.json` |
| Raw data not redistributed; pinned download script, DOIs and SHA-256 checksums | ✔ |
| File manifest with checksums | ✔ `FILE_MANIFEST.md` |

## 4. Journal compliance (Frontiers in Plant Science)
- Abstract 324 words (≤ 350). Body ≈ 8,100 words (≤ 12,000). Keywords: 8. Title: 18 words.
- Harvard references with DOIs; tables editable, at the end; figures 300 dpi PNG and TIFF; line and page numbers in the DOCX.
- DOCX: 3 tables, 9 figures, 22 native equations. PDF: 29 pages. Supplementary: DOCX and PDF (49 pages).
- Statements: data availability, code availability, COI, funding, author contributions, Generative AI. **Author-
  dependent fields are placeholders.**

## 5. Remaining blockers before submission (human authors)
1. Author names, ORCIDs, affiliations, corresponding author and e-mail (`manuscript/src/authors.md`,
   `affiliations.md`, `correspondence.md`).
2. Author contributions (CRediT) and funding statement.
3. Generative AI statement: the tool, its version and its role, with the authors' confirmation of responsibility.
4. Cover letter: date, signature, confirmation of the declarations.
5. Read the whole manuscript and approve every claim; the authors are accountable for the content.
6. Optionally deposit the code (e.g., Zenodo DOI) and update the code availability statement.

## 6. Decision
**NOT READY to submit as is**, only because of the author-dependent items in Section 5. A journal cannot accept a
manuscript without authors, affiliations and statements, and these cannot be completed honestly by the agent.

**Scientifically READY.** The analyses are complete and reproducible, the claims are verified against the data, the
negative and post-hoc results are disclosed, and the package meets the journal's format requirements. Once the
items in Section 5 are completed, the manuscript can be submitted.

No acceptance is guaranteed. The journal's measured median submission-to-acceptance time (57 days; 70% of accepted
papers within 72 days) describes accepted papers only. The main review risks are listed in
`REVIEW/rejection_risk_report.md`.
