# Pre-registered study protocol

Frozen on 2026-12-05, **before** any main experiment was run. Later changes are
listed in the deviation log at the end, with reasons. Settings live in
`config/default.yaml`.

## 0. Disclosure of pilot work
Two exploratory pilots shaped the study. Their scripts are not part of the
pipeline, but their outcomes are reported for transparency.
1. *Trait-identity reconciliation pilot* (abandoned topic). PLSR models of log LMA,
   log N_mass and log N_area, trained separately (12 GSTI datasets, leave-one-dataset-out),
   were almost coherent: mean |ŷ_Narea − ŷ_Nmass − ŷ_LMA| = 0.04 log units, against RMSE
   0.27–0.39. MinT reconciliation changed RMSE by < 0.005. The topic was rejected as
   having negligible effect.
2. *Error-decomposition pilot* (motivated this study). PLSR (12 components, 450–2400 nm,
   10-nm, unpreprocessed) under leave-one-dataset-out. Across held-out datasets, 54–62% of
   MSE for log LMA, log N_mass and log N_area was a per-dataset mean offset, and 34% for
   log Vcmax25. LODO RMSE was about twice the within-dataset CV RMSE.

Consequence: RQ1 is a confirmatory **re-estimation** of the pilot finding under the
pre-registered pipeline (different band range, component selection, three model
families, formal variance-component estimation). It is not a blind test. RQ2–RQ6 had
not been examined in any form.

## 1. Data
- Database A (training and evaluation): GSTI v1.0.1 (GitHub commit in
  `data/raw/gsti_database/COMMIT.txt`).
  Eligibility: pairing = "Same"; probe ∈ {Leaf clip, Integrating sphere}; complete
  reflectance 400–2400 nm with 0 ≤ ρ ≤ 1 after resampling to 10 nm; trait > 0
  (Vcmax25 > 1); Coast et al. 2019 excluded for N_mass and N_area (measured
  N_area ≠ N_mass·LMA; ratio 0.34–16.9).
- A dataset acts as a source if n ≥ 10, and as a few-shot target if n ≥ 40.
- Database B (external; never used to fit or tune anything): EcoSIS NEON-2017
  (ASD and PSR spectra of the same leaves, LMA), BNL-2015 glasshouse crops (LMA,
  N_mass, N_area), Talladega-2018 (LMA; N for a subset).
- Traits: LMA, N_mass, N_area, Vcmax25, all modelled as natural logs, so an additive
  offset in log space is a multiplicative bias.

## 2. Research questions → experiments
| RQ | Question | Experiment |
|---|---|---|
| RQ1 | What share of cross-dataset (LODO) error is a dataset-level offset, a dataset-level slope deviation, or within-dataset scatter, by trait and model family? | E1: LODO for PLSR, ridge, KRR-RBF and 1D-CNN; random-intercept and random-slope mixed models on LODO residuals |
| RQ2 | With k labelled leaves from a new dataset, does the empirical-Bayes offset (EB-offset) reduce error relative to no correction, raw mean-bias correction, slope–bias correction, extra-weighted spiking, merging (spiking weight 1), and target-only models? | E2: few-shot protocol, k ∈ {0,1,2,3,5,8,10,15,20}, 30 random draws per target |
| RQ3 | Does the closed-form expected error E[RMSE(k)] = sqrt(σ² + τ²σ²/(kτ²+σ²)), with τ² and σ² estimated only from source datasets, predict observed few-shot error, and so give a usable sample-size rule? | E3: predicted vs observed RMSE(k) per trait |
| RQ4 | Can labels of a cheap trait (LMA) reduce error in another trait (N_mass, N_area, Vcmax25) through the cross-trait covariance of dataset offsets? | E4: multivariate EB using LMA labels only |
| RQ5 | Do the findings hold on external datasets, with other spectral preprocessing (SNV, Savitzky–Golay 1st derivative), with Kennard–Stone label selection, and under label noise? Is part of the offset pure instrument effect (NEON paired ASD vs PSR)? | E5: external validation; E6: robustness/sensitivity; E7: paired-instrument analysis |
| RQ6 | What are the computational costs? | E8: wall-clock fit and adaptation time per method |
| – | Error analysis | E9: per-dataset offsets versus dataset descriptors (instrument, plant type, trait-range shift, spectral distance); failure cases |

## 3. Methods (fixed before running)
- Base models, trained on all eligible source datasets:
  - PLSR (own NIPALS PLS1; number of components 1–25 chosen by leave-one-source-dataset-out RMSE)
  - Ridge (alpha chosen by the same grouped CV)
  - Kernel ridge with an RBF kernel on standardised spectra (gamma scaled by 1/p; grid in config)
  - 1D-CNN (fixed architecture; 3 seeds; RQ1 and as a fine-tuning baseline)
  - Spectra are used as reflectance (main) or with SNV / SG-derivative (E6).
- Variance components (no target data used): nested LODO over the source datasets gives
  residuals r_si. Random-intercept model r_si = μ + b_s + e_si, estimated by REML
  (statsmodels MixedLM), giving μ̂, τ̂² and σ̂².
- **EB-offset** (proposed): b̂_t = μ̂ + w_k(r̄_t − μ̂), with w_k = kτ̂²/(kτ̂² + σ̂²).
- **EB-affine** (proposed variant): a bivariate normal prior on (intercept, slope) of
  residual versus centred prediction, with Σ estimated from per-source-dataset fits
  (method of moments). The posterior mean is used.
- **MV-EB** (RQ4): offsets across traits are multivariate normal with cross-dataset
  covariance T estimated from nested-LODO dataset-mean residuals. With LMA labels only,
  b̂_B = μ_B + T_BA (T_AA + σ_A²/k)⁻¹ (r̄_A − μ_A).
- Competitors:
  - none
  - mean-bias (b̂ = r̄_t)
  - slope–bias (OLS of y on ŷ over the k labels; k ≥ 3)
  - extra-weighted spiking (refit the base model with target labels weighted ×10)
  - merge (weight ×1)
  - target-only PLSR (k ≥ 8; components by leave-one-out, max k−2)
  - CNN fine-tuning (k ≥ 1; last layers, fixed 50 epochs)
  - per-dataset spectral mean-centering (unsupervised, k = 0)
- Few-shot protocol: for each target and repeat r (seed = config seed + r), a random
  permutation; the first 20 samples form the label pool, of which the first k are
  labelled; the remaining n − 20 samples are the **fixed evaluation set for all k and
  all methods**.

## 4. Metrics
- Primary: RMSE on the natural-log scale (scale-free).
- Secondary: bias, R², and NRMSE (%) on the original scale.
- RQ3: mean absolute difference between predicted and observed RMSE(k), and the
  calibration slope.
- RQ6: seconds per fit and per adaptation.

## 5. Statistical analysis
- Unit of analysis: target dataset (independent across datasets). Repeats are averaged
  within a dataset first.
- Primary confirmatory comparisons, per trait, two-sided Wilcoxon signed-rank across
  target datasets, Holm-corrected within each trait:
  1. EB-offset vs none at k = 5
  2. EB-offset vs mean-bias at k = 1
  3. EB-offset vs mean-bias at k = 3
  4. EB-offset vs spiking at k = 10
- Effect sizes: median paired ΔRMSE with a dataset-bootstrap 95% CI (10,000
  resamples), and the matched-pairs rank-biserial correlation.
- All other comparisons are exploratory and labelled as such.
- With 9–21 target datasets per trait, power is limited. Non-significance is reported
  as inconclusive, not as equivalence.

## 6. Decision rules
- If EB-offset does not beat none at k = 5 for most traits, the central claim is
  rejected and reported as a negative result.
- If EB-offset never beats mean-bias at small k, the shrinkage contribution is reported
  as unsupported.

## Deviation log
(Entries are appended below with date and reason.)
- 2026-12-05 (before any main run): `statsmodels` MixedLM REML converged to the τ² = 0 boundary on real nested residuals whose dataset means plainly differed (range −0.36 to +0.49; the ANOVA estimate was τ² = 0.074). We replaced it with a direct maximisation of the closed-form one-way REML likelihood (multi-start, including the ANOVA start). In simulation (200 replicates each; G ∈ {10, 14, 20}) it is unbiased for τ² and σ² (`tests/test_recalibration.py`). This is an estimator-implementation fix. The model and protocol are unchanged.
- 2026-12-05 (before any main run; compute-driven scope, not result-driven): a CNN fit takes about 23 s on the available 4-core CPU, and nested LOGO needs one fit per source dataset per target. The CNN is therefore used (i) for RQ1 LODO diagnosis on all four traits with seeds {0, 1, 2}, and (ii) for few-shot (with nested variance components) on LMA, N_mass and N_area with seed 0 only. KRR (about 95 s per target) is used without spiking or merging refits. Spiking and merging are run for PLSR and Ridge.
- 2026-12-05 (before any main run; specification detail): the Kennard–Stone (KS) experiment (E6b) uses, per repeat, a random 50% of the target as the evaluation set and the other 50% as candidates. KS (Euclidean distance on the first 10 PCA scores of the candidate spectra) is compared with random selection from the same candidates, for k ∈ {3, 5, 10, 20}, PLSR, 30 repeats. Label-noise experiment (E6c): Gaussian noise with SD 0.10 log units added to the labelled y only.
- 2026-12-05 (before any main run; external design): external few-shot targets are the 7 NEON domains for each instrument (ASD and PSR; 14 targets), BNL-2015 and TALL-2018. Sources = all eligible GSTI datasets.
- 2026-12-05 (clarification written during the quick-mode pipeline check, before any full-mode result existed): the confirmatory tests in §5 use **PLSR** (the community-standard model; Burnett et al. 2021) with unpreprocessed reflectance on GSTI. Ridge, KRR, CNN, the preprocessing variants and the external data are secondary/exploratory and are reported with the same statistics, without Holm correction.
- 2026-12-05 (before any result; compute): exact KRR took more than 12 min per target per worker (repeated 3,300 × 3,300 eigendecompositions), which made the full run infeasible. KRR is now implemented with the Nyström approximation (800 landmarks drawn with a fixed seed from the training data; same RBF kernel; same γ/α grids; ridge solved in feature space). The model is reported as "KRR (Nyström)".
- 2026-12-05 (written while the full run was in progress; before any full-mode result had been read): the competitor "per-dataset spectral mean-centering (unsupervised, k = 0)" listed in §3 was **not implemented**. Centring every dataset's spectra on its own mean removes, by construction, the between-dataset part of the spectral signal. The model then predicts every target dataset's mean trait value as the pooled source mean, so real between-dataset trait differences (e.g. the glasshouse radish/sunflower data with 6% leaf N) are erased as well as artefacts. We judged it an unfair (weak) baseline and dropped it rather than report a straw man. The other unsupervised preprocessing variants (SNV, SG-derivative) are reported.
- 2026-12-05 (same time; specification of E9): the descriptors of §2 are operationalised as (i) trait-range shift: |mean log y_target − mean log y_sources| / SD(log y_sources); (ii) spectral distance: Mahalanobis distance of the target mean spectrum from the source mean in the first 10 source principal components; (iii) shared instrument: whether the target's spectrometer model occurs among the source datasets; (iv) plant type (Agricultural/Wild). Each is related to |offset| (PLSR) by Spearman correlation or Mann–Whitney test, per trait and pooled. All are exploratory. Pooled tests are not independent across traits because the same datasets recur. Code: `src/statistics/descriptors.py`.
- 2026-12-05 (**after** seeing the full-mode PLSR/Ridge/KRR few-shot results; analysis-metric correction): the RQ3 summary originally compared the *mean over targets of per-target RMSE* with the formula, which predicts the root of the *expected MSE*. By Jensen's inequality these differ even when the model is exact. The primary RQ3 comparison now uses the root-mean-square over targets and repeats on both sides. The original mean-RMSE comparison is still reported (column `meanrmse_mean_rel_diff`). A target-level "calibration slope" was dropped: the prediction varies across targets only through small differences in the source-estimated components, so the slope is not interpretable. It was replaced by the 10–90% range of per-target observed/predicted ratios and their Spearman correlation with the target's within-dataset residual SD. The same fix (unweighted per-target shares alongside pooled shares) was made to the RQ1 decomposition before the full run, while inspecting quick-mode output.
- 2026-12-05 (post hoc, after the first full draft and its internal review rounds; see `REVIEW/`): four sensitivity
  analyses were added in `src/statistics/sensitivity.py` and are reported as post hoc. They are: (S-a) Holm correction
  across all 16 confirmatory tests; (S-b) exclusion of the target with the largest |offset| per trait; (S-c) EB with
  prior mean μ = 0, replayed with the identical random draws (checked against the stored results); and (S-d) the RQ3
  expected error with each target's own within-dataset variance (oracle). None replaces a pre-specified analysis.
