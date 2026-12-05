**Table 1.** Data used in this study after quality control. GSTI rows are the source/target pool for leave-one-dataset-out (LODO) evaluation; a dataset served as a few-shot target if it had ≥ 40 samples. External datasets (EcoSIS) were used only for evaluation. Trait units: LMA g m^−2^; N~mass~ mg g^−1^; N~area~ g m^−2^; V~cmax,25~ µmol m^−2^ s^−1^.

| Trait | Samples | Datasets | Targets | Species | Spectrometer models | Trait median (range) | Samples per dataset |
|:--|--:|--:|--:|--:|--:|:--|:--|
[% for r in tab_rows('table_data_summary') %]| [[ ext_label(r.trait) ]] | [[ '{:,}'.format(r.n_samples|int) ]] | [[ r.n_datasets|int ]] | [[ (r.n_targets|int) if r.n_targets == r.n_targets else '–' ]] | [[ r.n_species|int ]] | [[ r.n_spectrometers|int ]] | [[ g3(r['median']) ]] ([[ g3(r['min']) ]]–[[ g3(r['max']) ]]) | [[ nrange(r.dataset_n_min, r.dataset_n_max) ]] |
[% endfor %]

**Table 2.** Pre-specified confirmatory tests (PLSR). Δ is the median paired difference in target RMSE (log units; negative favours EB-offset) with a 95% bootstrap confidence interval. Wins: number of target datasets in which EB-offset had the lower mean RMSE over 30 random draws of the k labelled leaves. p: two-sided Wilcoxon signed-rank test, Holm-adjusted within trait over the four comparisons. r~rb~: rank-biserial correlation.

| Trait | Comparison | k | n | Δ (95% CI) | Wins | r~rb~ | p (Holm) |
|:--|:--|--:|--:|:--|--:|--:|--:|
[% for r in tab_rows('table_rq2_confirmatory') %]| [[ TL[r.trait] ]] | [[ CMP_LABEL[r.comparison] ]] | [[ r.k|int ]] | [[ r.n_datasets|int ]] | [[ '%.3f'|format(r.median_diff) ]] ([[ '%.3f'|format(r.ci95_lo) ]], [[ '%.3f'|format(r.ci95_hi) ]]) | [[ r.wins_A|int ]] | [[ '%.2f'|format(r.rank_biserial) ]] | [[ '%.3f'|format(r.p_holm) ]][[ '\\*' if r.p_holm < 0.05 else '' ]] |
[% endfor %]

**Table 3.** Variance components of the dataset offset (log scale) and the implied number of labelled leaves. Source-only: REML components re-estimated for each target from its source datasets alone, as used by the EB correction and the predicted errors; median over targets, with the range of σ̂²/τ̂² and of k~0.8~ in parentheses. Library: components estimated once from the pooled LODO residuals of all GSTI datasets of the trait, including the most extreme datasets. k~f~ = (σ̂²/τ̂²)·f/(1 − f) is the number of labelled leaves needed to remove a fraction f of the expected offset variance.[% if HAS_CNN %] CNN values pool the three seeds.[% endif %]

| Trait | Model | Targets | τ̂² | σ̂² | σ̂²/τ̂² | k~0.5~ | k~0.8~ | k~0.9~ | Library k~0.8~ |
|:--|:--|--:|--:|--:|:--|--:|:--|--:|--:|
[% for r, lib in sso_rows() %]| [[ TL[r.trait] ]] | [[ r.model ]] | [[ r.n_targets|int ]] | [[ '%.3f'|format(r.tau2_median) ]] | [[ '%.3f'|format(r.sigma2_median) ]] | [[ '%.2f'|format(r.ratio_median) ]] ([[ '%.2f'|format(r.ratio_min) ]]–[[ '%.2f'|format(r.ratio_max) ]]) | [[ '%.1f'|format(r.k_50pct) ]] | [[ '%.1f'|format(r.k_80pct) ]] ([[ '%.1f'|format(r.k_80pct_min) ]]–[[ '%.1f'|format(r.k_80pct_max) ]]) | [[ '%.1f'|format(r.k_90pct) ]] | [[ '%.1f'|format(lib) ]] |
[% endfor %]
