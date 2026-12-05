# Review round 10: Senior sceptic (novelty, overclaiming, framing)

**Reviewer profile:** senior researcher in plant spectroscopy; reads for overclaiming.
**Recommendation:** major revision before submission.

## Major comments
1. **Novelty.** James–Stein shrinkage and BLUP are decades old, and bias correction is standard in calibration
   transfer. What exactly is new?
2. **The original headline was wrong.** An earlier title claimed offsets "dominate". The data show 36–58% (and less
   without one dataset). The framing must follow the evidence.
3. **EB-affine.** Within GSTI EB-affine has lower mean error than the proposed EB-offset at most k. Why recommend
   EB-offset?
4. **Self-citation.** The authors' previous group-conformal paper (Talanta, 2026) must be cited and distinguished
   without inflating either paper.
5. **Overstated planning rule.** "Predicts the error a user will observe" is too strong given per-target ratios of 0.4–1.9.

## Author response and actions
| # | Action | Where |
|---|---|---|
| 1 | The Introduction now says: "The statistical ingredients are classical. What is new is their use for transferring spectral models: …". It lists source-only estimation, LODO tests across datasets and model families, and the paired-instrument separation. The literature matrix (`supplementary/literature_matrix_and_novelty_map.md`) documents the gap. |
| 2 | Title changed to "How many leaves does a transferred leaf spectra–trait model need? Empirical-Bayes offset correction from a few labelled samples". Results 3.2 now opens with "Dataset offsets were a large, but not the dominant, component". The S-b sensitivity is reported. |
| 3 | Results 3.3 now report the EB-affine advantage and its limits: best mean at k = 3–10, consistent per target only for N~mass~ (and V~cmax,25~ at k ≥ 15). It was worse than EB-offset on 16 of 16 external LMA targets at k = 1. Discussion 4.2 explains the recommendation of EB-offset by default and EB-affine when the target resembles the sources and k ≥ 5–10. |
| 4 | Discussion 4.6 cites Bhargav Teja and S (2026) as complementary interval-calibration work (different object: coverage of intervals vs the systematic part of point error); no claims about it beyond its scope. |
| 5 | Results 3.4 and Discussion 4.3 call the rule "a planning tool for the *expected* dataset, not a guarantee for a particular one". Per-target scatter and its explanation (S-d) are reported. The Abstract says "individual datasets varied widely around this expectation". |
