# STATUS (live log; newest first)

## 2026-12-06 ~00:50: COMPLETE (pending author-only items)
- Full run finished, including CNN. Final stats, sensitivity analyses and figures regenerated; manuscript,
  supplement and cover letter rebuilt from the final tables.
- Claim–evidence audit 25/25; citations 0 missing; 14 tests pass; quick mode passes (sensitivity step made robust to
  empty inputs).
- Decision (`REVIEW/final_audit.md`): scientifically ready; NOT READY to submit until the authors fill in names,
  affiliations, contributions, funding, the GenAI statement and the cover-letter signature.
- To rebuild after editing author files: `cd manuscript && python build.py && python build_supplement.py && python make_cover_letter.py`.

## 2026-12-05 ~22:35: manuscript drafted end to end (preview numbers)
- All sections written in `manuscript/src/` (abstract, results, discussion, tables, figures, supplementary); every
  number is a `[[ ]]` accessor. `MS_PREVIEW=<scratch> python build.py` builds a 27-page DOCX and PDF; no missing citations.
- `manuscript/build_supplement.py` builds `supplementary/Supplementary_Material.docx/.pdf` (S1 analysis plan + Tables
  S1–S10 + Fig. S1).
- Corrections made while writing (verified against the tables):
  - EB-affine has the lowest *mean* error at k = 3–10 for all traits, but per-target wins are consistent only for N~mass~.
  - On external data, EB at k = 1–2 is slightly worse than none for LMA (×1.05, ×1.02).
  - Only BNL-2015 is an external nitrogen few-shot target (TALL has n = 39).
- Title changed to "How many leaves does a transferred leaf spectra–trait model need? Empirical-Bayes offset correction
  from a few labelled samples".
- Fig. 1 text overflow fixed; Fig. 6 panel titles show target counts.
- NEXT: when the CNN step finishes, run `python run_all.py --mode full --resume`, then
  `--steps timing,stats,figures`; then `python build.py` and `python build_supplement.py` without MS_PREVIEW. Then the
  review rounds (REVIEW/), cover letter, audits and manifest.

## 2026-12-05 ~22:00: full run in progress
**Done**
- Phases 0–9: journal selection, topic, literature matrix, analysis plan, data, audit.
- Implementation: 14 tests pass; quick mode passes end to end.
- Manuscript build pipeline; Introduction and Methods drafted in `manuscript/src/manuscript.md`.

**Full run** (`python run_all.py --mode full`, log `results/experiment_logs/full_run.log`)
- `transfer` step: DONE (outputs `results/*_main.*`).
- `cnn` step: RUNNING (~2.5–3 h on 4 CPUs). If the container dies, rerun with `--resume`. The CNN step only saves at
  the end, so it reruns from scratch.
- `within`, `external`, `robustness`, `crosstrait`, `stats`, `figures`: pending in the official run. They were also
  computed in a scratch preview to start writing early.

**Key preliminary findings (PLSR; verify against the final tables before writing):**
- **RQ1:** the offset share of pooled LODO MSE is 36–58% (unweighted per dataset 26–45%); the slope share is 6–19%.
  Offsets are a large but NOT dominant share. The working title "offsets dominate" was wrong and has been abandoned.
- **RQ2 confirmatory (Holm within trait).**
  - EB vs none, k=5: significant for LMA (p=0.027) and Vcmax25 (0.043); Nmass 0.078; Narea 0.30. Direction favours EB
    for all four traits.
  - EB vs mean-bias, k=1: significant for LMA and Vcmax25.
  - EB vs spiking, k=10: no significant difference; spiking better for Nmass at k ≥ 10.
- **RQ2 exploratory.** EB-offset beats slope–bias strongly at k=3. EB-affine beats EB-offset at k ≥ 5 for Nmass and
  Vcmax25. Mean relative RMSE at k=5: LMA 0.84, Nmass 0.81, Narea 0.79, Vcmax25 0.90.
- **RQ3.** At the population level the predicted RMS error is within about ±17% of observed. The per-target
  observed/predicted ratio ranges 0.4–1.9 and tracks each target's own within-dataset scatter. So the formula is a
  planning rule on average, not a per-dataset guarantee. The metric was fixed after results were seen; this is logged as
  a deviation.


**More preliminary findings** (preview of the within/external/robustness/crosstrait steps; final values come from the tables):
- **Within-dataset vs transfer.** Median ratio of LODO RMSE to within-dataset CV RMSE: LMA 2.4, Nmass 2.5, Narea 2.2, Vcmax25 1.6.
- **External (NEON/BNL/TALL).** The GSTI LMA model transfers well (RMSE 0.14–0.32; offsets −0.14 to +0.19).
  - EB vs none at k=5 is not significant, because offsets are small.
  - EB beats mean-bias on 16/16 external targets for k=1–3.
  - EB-offset beats EB-affine on 16/16 at k=1–3, the reverse of the GSTI pattern; the affine prior does not transfer.
  - The μ prior at k=0 slightly hurts on external data (median +0.024).
- **NEON paired instruments.** The instrument-only shift (ASD vs PSR on the same leaves) is −0.06 to +0.04 per domain
  (mean −0.004), versus domain offsets of −0.11 to +0.19. Offsets are mostly biological or sampling, not spectrometer.
- **RQ4 cross-trait: negative.** LMA labels do not reduce error for Nmass, Narea or Vcmax25 vs no correction. MV-EB is
  safer than naively copying the LMA offset (significant for Vcmax25), but own-trait labels are far better.
- **Kennard–Stone selection** is no better than random (slightly worse for Narea at k=5–10).
- **Label noise (SD 0.10)** leaves EB better than mean-bias and none (significant for LMA).
- **E9 descriptors.** Spectral (Mahalanobis PC-10) distance correlates with |offset|: Spearman pooled 0.40 (p=0.001),
  Nmass 0.69, Vcmax25 0.43. Trait-range shift is weaker (0.24). This gives a label-free warning that correction is needed.

**Next steps**
1. Wait for the full run (or `--resume`). Then:
   - run `python run_all.py --mode full --steps stats,figures`;
   - inspect all figures for layout;
   - review the external, NEON-instrument, robustness and cross-trait results and the error descriptors (E9).
2. Revise the title and framing to match the evidence. Suggested: "How many leaves does a transferred leaf
   spectra–trait model need? Empirical-Bayes recalibration from a handful of labelled samples".
3. Write `manuscript/src/results.md`, `discussion.md`, `abstract.md`, `tables.md` and `figures.md`. Pull every number
   with `[[ ]]` accessors from `helpers.py`.
4. Write `REVIEW/review_01..10.md` (distinct adversarial reviewers), apply fixes, then write `final_audit.md`, the
   claim–evidence audit and the rejection-risk report.
5. Produce `cover_letter.docx`, copy the final figures and tables, complete the supplementary material and file
   manifest, and give the READY / NOT READY decision.
