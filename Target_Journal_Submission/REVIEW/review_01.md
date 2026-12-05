# Review round 1: Statistician (multiplicity, inference unit, effect sizes)

**Reviewer profile:** applied statistician; focus on inference with few groups and on multiple testing.
**Draft reviewed:** first complete draft (preview build), 2026-12-05.
**Recommendation:** major revision.

## Major comments
1. **Scope of the multiplicity correction.** Holm is applied within trait (4 tests). The paper then makes
   cross-trait statements ("EB helps at small k"). A family of 16 confirmatory tests is the natural family for those
   statements. Report the 16-test correction and state which conclusions survive it.
2. **Unit of inference.** Is the target dataset the unit throughout, or are repeated draws treated as independent?
3. **"Never worse on average" claim.** This is a statement about means over targets. Make clear it is descriptive and
   restricted to GSTI; externally EB is worse than no correction at k = 1–2 for LMA.
4. **Power.** With 9 targets the Wilcoxon test cannot reach p < 0.004, so Holm(4) significance is nearly impossible for
   the nitrogen traits. Say so explicitly.

## Minor comments
- Give the bootstrap details for the CI of the offset share (what is resampled?).
- Report rank-biserial correlations in Table 2. (Already present; keep.)

## Author response and actions
| # | Action | Where | Verified |
|---|---|---|---|
| 1 | Added post-hoc analysis S-a (`src/statistics/sensitivity.py::holm_all`). Under the 16-test correction only EB vs mean bias at k = 1 for V~cmax,25~ survives (p = 0.030). Reported in Results 3.3, Discussion 4.2 and limitation (vii); logged as a deviation. | results.md, discussion.md, Suppl. Table S11a | values rendered from `table_sens_holm_all.csv` |
| 2 | Clarified: per-target RMSE is first averaged over the 30 draws; tests use one value per target (Methods 2.9: "The unit of analysis was the target dataset"). | manuscript.md 2.9 | `analysis.per_dataset` aggregates before `paired_test` |
| 3 | Wording changed to "Within GSTI, EB offset correction never made the average worse"; external k = 1–2 deterioration now reported explicitly (×1.05, ×1.02). | results.md 3.3, 3.5 | table_external_relative |
| 4 | Methods 2.9 states that non-significant results are inconclusive; limitation (i) notes the limited power for the nitrogen traits. | manuscript.md, discussion.md | – |
| minor | Figure 3 caption: "95% bootstrap confidence intervals of the offset share, resampling target datasets" (2,000 resamples). | figures.md | `analysis.decomposition` |
