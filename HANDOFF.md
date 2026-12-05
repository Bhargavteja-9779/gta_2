# HANDOFF: how to continue this project in a new session

**To resume:** open a new Claude Code session on this repository (branch `claude/upbeat-volta-zegfzm`) and say
"continue". The agent should read this file first, then `Target_Journal_Submission/STATUS.md` (the live progress log).

## The task (from the user's original prompt, abridged)
Autonomous research agent: produce one genuinely novel, experimentally validated, reproducible research project and
a complete submission package for a suitable Q1 JCR journal. The agent selects the journal, topic, data and model itself
and does not ask the user questions. Hard user constraints:
- final acceptance time ≤ 72 days;
- a good, high-impact-factor journal, not MDPI (Oxford-type journals or Frontiers are acceptable);
- never fabricate results, citations or significance; no hidden negative results; no weakened baselines; no seed picking;
- 10 adversarial review rounds with fixes, claim–evidence and citation audits, a final READY / NOT READY decision.

Required final layout: `/Target_Journal_Submission/` containing
- `journal_selection/`
- `manuscript/` (Final_Manuscript.docx and .pdf, cover_letter.docx)
- `code/`
- `results/`
- `figures/`
- `tables/`
- `supplementary/`
- `REVIEW/` (review_01..10.md, final_audit.md)

## Decisions already made (do not re-litigate)
- **Journal:** Frontiers in Plant Science. JIF 5.9, Q1. Measured median submission→acceptance is 57 days (PubMed
  history dates; see `journal_selection/`). Harvard references; Original Research article type.
- **Topic:** the transferability of leaf spectra→trait models across datasets, studied in two parts:
  - decompose leave-one-dataset-out (LODO) error into dataset offset, dataset slope and within-dataset scatter;
  - correct the offset from k = 1–20 labelled leaves with empirical-Bayes (EB) shrinkage. Variance components come
    from nested source residuals, so the expected-error formula yields a sample-size rule.
- **Data:** GSTI database (pinned commit) plus EcoSIS external sets (NEON-2017 paired ASD/PSR, BNL-2015, TALL-2018).
  Raw data are not in git; run `code/scripts/download_data.sh`.
- **Plan and deviations:** `code/docs/preregistration.md`. Every change of plan is logged there with a date and reason.
- **Prior work:** the authors' own Talanta 2026 group-conformal paper must be cited and differentiated (already in the
  Introduction plan and literature matrix).

## How to rebuild the environment in a fresh container
```bash
cd Target_Journal_Submission/code
pip install -r requirements.txt            # torch CPU is fine
bash scripts/download_data.sh              # ~300 MB
python -m pytest tests -q                  # 14 tests
python run_all.py --mode full --resume     # skips experiment steps whose outputs are already in results/
cd ../manuscript && python build.py        # DOCX (pandoc) + PDF (HTML/MathML printed by Playwright Chromium)
python build_supplement.py                 # supplementary/Supplementary_Material.docx/.pdf
python make_cover_letter.py                # manuscript/cover_letter.docx
python ../code/scripts/make_manifest.py    # FILE_MANIFEST.md
```
`build.py` needs `pandoc`, and `node` with `playwright` (NODE_PATH=/opt/node22/lib/node_modules in the original
container). It fails loudly if a citation is missing.

## Where things are
| What | Where |
|---|---|
| Live progress log and next steps | `Target_Journal_Submission/STATUS.md` |
| Journal choice and evidence | `Target_Journal_Submission/journal_selection/` |
| Literature matrix / novelty map | `Target_Journal_Submission/supplementary/literature_matrix_and_novelty_map.md` |
| Code, config, tests, analysis plan | `Target_Journal_Submission/code/` |
| Raw experiment outputs | `Target_Journal_Submission/results/` (quick-mode outputs in `results/quick/`) |
| Tables / figures | `Target_Journal_Submission/tables/`, `Target_Journal_Submission/figures/` |
| Manuscript sources (Markdown + Jinja `[[ ]]` expressions) | `Target_Journal_Submission/manuscript/src/` |
| Verified references (Crossref/DataCite) | `Target_Journal_Submission/manuscript/refs/` |
| Review rounds, claim–evidence audit (auto-generated), citation audit, risk report | `Target_Journal_Submission/REVIEW/` |
| Post-hoc sensitivity analyses (run inside the `stats` step) | `code/src/statistics/sensitivity.py` |
