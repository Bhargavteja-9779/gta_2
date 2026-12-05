# Review round 3: Chemometrician (calibration transfer practice, fairness of baselines)

**Reviewer profile:** NIR chemometrics; calibration transfer and spiking.
**Recommendation:** minor revision.

## Major comments
1. **Spiking weight.** A weight of 10 is one choice. Is spiking under-tuned relative to EB? A tuned spiking weight could
   change the RQ2(c) conclusion.
2. **Slope–bias at k = 3.** OLS slope–bias with three points is known to be unstable; it is not a straw man only if
   presented as the classical procedure, which it is. Make clear that it is included as practice, not as a strong
   competitor.
3. **Component selection.** How are PLS components chosen (and do they leak target information)?
4. **Log scale.** Results are on the log scale; practitioners think in percent error. Explain.

## Minor comments
- Cite the calibration transfer reviews for slope/bias (Feudale et al., 2002; Workman, 2018). (Present.)

## Author response and actions
| # | Action | Where |
|---|---|---|
| 1 | The weight was fixed in the analysis plan (`config/default.yaml`, following Wijewardane et al., 2023) before any result was seen. Tuning it on target labels would need extra labelled leaves, which is the scarce resource being studied. A sentence in limitation (vi) now says that the spiking weight was fixed in advance, not tuned. Merge (weight 1) is reported as the other extreme. |
| 2 | Results describe slope–bias as "the classical slope–bias correction" and show it improves from k ≥ 8. No change to the claim. |
| 3 | Methods 2.2: components chosen by leave-one-source-dataset-out CV on the sources only; target data are never used (code: `src/models/base.py`, grouped inner CV). Leakage audit in Methods 2.1. |
| 4 | Methods 2.1 states that an additive log offset is a multiplicative bias. nRMSE (%) on the original scale is stored for every run (`raw_results.csv`, column `nrmse_pct`) for users who need it. |
