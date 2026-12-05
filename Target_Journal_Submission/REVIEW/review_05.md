# Review round 5: Bayesian / mixed-model statistician (shrinkage assumptions)

**Reviewer profile:** hierarchical models and empirical Bayes.
**Recommendation:** major revision.

## Major comments
1. **Prior mean.** Shrinking toward μ̂ assumes the new dataset is exchangeable with the sources. The external data
   violate this: μ̂ > 0 while external offsets are mostly negative. Test shrinkage toward zero.
2. **Plug-in uncertainty.** REML from 12–25 groups is uncertain; EB ignores this. Discuss.
3. **Common σ².** σ² clearly varies between datasets (Figure 5 band). This undermines per-target predictions. Can the
   authors show that heterogeneity of σ² explains the per-target discrepancies, rather than asserting it?
4. **Which components?** Table 3 reports components from pooled LODO residuals of all datasets, but the experiment uses
   components re-estimated from each target's sources. These differ a lot for nitrogen. Report what was used.

## Author response and actions
| # | Action | Where |
|---|---|---|
| 1 | Added S-c: EB with μ = 0, replayed with the identical random draws (replay reproduces stored EB results to ~1e-16). Externally, μ = 0 removes the k ≤ 2 penalty (k = 1: ×1.00 vs ×1.05; k = 2: ×0.99 vs ×1.02); within GSTI the difference is ≤ 0.009. Discussion 4.2 now recommends μ = 0 when the data may differ systematically from the library; the recipe in 4.3 includes this. |
| 2 | Limitation (ii) extended: plug-in estimates from 12–25 datasets, uncertainty ignored; a fully Bayesian treatment would widen the predicted error at small k. |
| 3 | Added S-d: with each target's own within-dataset variance in the formula, the 10–90% range of observed/predicted narrows from 0.39–1.86 to 0.85–1.14. Results 3.4, Discussion 4.3. Labelled as an oracle. |
| 4 | **Error found and corrected.** Several statements (shrinkage weight "close to 1 for nitrogen", k~0.8~ ≈ 2 for N~area~) used the pooled components. A new pipeline table `table_rq3_sample_size_source.csv` gives the source-only components that EB actually used (median and range over targets); Results 3.2/3.4, Discussion 4.2/4.3, Abstract and Table 3 were rewritten from it (N~area~: σ̂²/τ̂² = 2.1, k~0.8~ ≈ 8, not 2.4). The false claim that EB and mean bias "nearly coincided" for nitrogen was replaced with the actual means (N~area~ k = 1: ×0.88 vs ×1.00). Table 3 shows both component sets. |
