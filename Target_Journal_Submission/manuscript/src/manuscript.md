---
title: "How many leaves does a transferred leaf spectra–trait model need? Empirical-Bayes offset correction from a few labelled samples"
---

**Running title:** Few-label recalibration of leaf spectra models

**Authors:** {{AUTHORS}}

**Affiliations:** {{AFFILIATIONS}}

**Correspondence:** {{CORRESPONDENCE}}

**Keywords:** leaf spectroscopy, partial least squares regression, model transferability, calibration transfer, empirical Bayes, leaf mass per area, leaf nitrogen, photosynthetic capacity

**Word count:** {{WORDCOUNT}}

# Abstract

{{ABSTRACT}}

# 1 Introduction

Leaf reflectance spectroscopy predicts leaf mass per area (LMA), nitrogen content, photosynthetic capacity and many other functional traits quickly and without destroying the leaf (Serbin et al., 2014; Silva-Perez et al., 2018; Yan et al., 2021; Burnett et al., 2021). Large spectra–trait databases now allow "global" models, trained on many species, sites and instruments, to be shared and reused (Serbin et al., 2019; Kothari et al., 2023; Lamour et al., 2026). A new user faces a practical question: if the model is applied to my plants, measured with my spectrometer, how wrong will it be, and how many leaves must I measure destructively to fix it?

Two strands of evidence show that this question matters. First, models lose accuracy when applied to datasets they were not trained on. Errors increase across sites, biomes and functional groups (Serbin et al., 2019; Kothari et al., 2023; Wang et al., 2025), and deep models show the same pattern (Cherif et al., 2023; Ji et al., 2025; Fei et al., 2026). Second, a few local samples usually help. "Spiking" a library with extra-weighted local samples (Guerrero et al., 2016; Wijewardane et al., 2023), merging or fine-tuning with local data (Ji et al., 2025; Fei et al., 2026), and adversarial domain adaptation (Zhang et al., 2025) all report gains. Chemometrics has long corrected transferred calibrations with slope and bias adjustments (Feudale et al., 2002; Workman, 2018).

What is missing is a description of the *structure* of the transfer error and a principled way to use very few labels. If most of the cross-dataset error were a dataset-wide shift of the predictions (an offset), a single number per new dataset would fix it. If instead the error came mostly from a changed spectra–trait relationship, retraining would be unavoidable. To our knowledge, no study has partitioned leave-one-dataset-out (LODO) error into a dataset offset, a dataset slope and within-dataset scatter across many independent datasets and model families. Without that partition, there is also no basis for deciding how many local reference leaves to collect. Existing studies usually fix this number, for example at 20 spiked samples (Wijewardane et al., 2023), or describe it only qualitatively (Fei et al., 2026). At very small sample sizes the obvious correction, subtracting the mean residual of the k labelled leaves, is itself noisy. Spiking and fine-tuning need a refit of the model and the original training data.

We treat the dataset offset as a random effect. Across the many datasets in a spectra–trait database, each dataset's offset is one draw from a distribution whose spread (τ²) and within-dataset scatter (σ²) can be estimated *before* any new dataset is seen. For a new dataset with k labelled leaves, the empirical-Bayes (EB) estimate of its offset shrinks the noisy mean residual toward the typical offset in proportion to how informative k leaves are. This is the classical James–Stein/BLUP idea (Efron and Morris, 1975; Morris, 1983; Robinson, 1991) applied to model transfer. The same variance components give a closed-form expected error for any k, and hence a sample-size rule. The statistical ingredients are classical. What is new is their use for transferring spectral models: estimating the components from nested source residuals before any target data are seen, testing the resulting correction and error predictions against leave-one-dataset-out transfer across many independent datasets and model families, and separating the instrument from the biology with a paired-instrument design.

Using {{N_GSTI_DATASETS}} datasets from the Global Spectra-Trait Initiative (GSTI) database (Lamour et al., 2026) and four external datasets, we ask six questions:
(RQ1) What share of LODO error is a dataset offset, a dataset slope, or within-dataset scatter, for LMA, mass- and area-based nitrogen (N~mass~, N~area~) and maximum carboxylation capacity at 25 °C (V~cmax,25~), across partial least squares regression (PLSR), ridge, kernel ridge and a convolutional network?
(RQ2) With k = 1–20 labelled leaves, does EB offset correction outperform no correction, raw mean-bias correction, slope–bias correction, extra-weighted spiking, merging and target-only models?
(RQ3) Do variance components estimated from the source datasets alone predict the error a user will observe, so that they give a usable sample-size rule?
(RQ4) Can cheap LMA labels correct the offsets of other traits?
(RQ5) Do the results hold on external data, under other preprocessing, with designed label selection and with noisy labels, and how much of the offset is due to the instrument alone?
(RQ6) What does each method cost computationally?
The analysis plan, including the confirmatory tests and decision rules, was written before the main experiments were run (Supplementary Material S1).

# 2 Materials and methods

## 2.1 Data

**Training and evaluation data.** We used the GSTI database (Lamour et al., 2026; GitHub commit {{GSTI_COMMIT}}). It pairs leaf reflectance spectra with LMA, N~mass~, N~area~ and V~cmax,25~ from {{N_GSTI_DATASETS}} contributed studies. We kept samples whose spectra and traits were measured on the same leaf ("Same" pairing), with a leaf clip or integrating sphere, with complete reflectance from 400 to 2400 nm. Spectra were linearly resampled to 10-nm steps (201 bands). Spectra with any reflectance outside [0, 1] after resampling were removed. All traits were modelled on the natural-log scale, so an additive offset in log space is a multiplicative bias on the original scale. N~mass~ and N~area~ were excluded for one study (Coast et al., 2019, in GSTI) because its reported N~area~ was not consistent with N~mass~ × LMA (ratio 0.34–16.9; all other studies: 1.00). A dataset served as a source if it had at least 10 eligible samples, and as a few-shot target if it had at least 40. The resulting data are summarized in Table 1 and Figure 2.

**External data.** Four datasets from the Ecological Spectral Information System (EcoSIS) were used only for evaluation; no model was fitted or tuned on them. (i) NEON-2017 (Wang, 2019; Wang et al., 2020): fresh-leaf LMA for 3,160 leaves from seven NEON domains in the eastern United States, each leaf measured with **two** spectrometers (ASD and PSR). This gives a paired design in which the biology is identical and only the instrument differs. (ii) BNL-2015 (Ely et al., 2018): eight glasshouse crop species with LMA, N~mass~ and N~area~. (iii) TALL-2018 (Kamoske et al., 2020): LMA from a southeastern US forest, and nitrogen for a subset. Each NEON domain × instrument combination was treated as a separate external target (14 targets), giving {{N_EXT_TARGETS}} external targets in total.

**Leakage audit.** We searched for near-duplicate spectra (RMS difference < 0.001 reflectance) within and across datasets. All {{N_NEAR_DUP}} near-duplicate rows were within a dataset. None crossed a dataset boundary, so no target information can leak into the sources through duplicated records. For the NEON pairing, {{NEON_PAIRS}} leaves had both instrument records, with identical LMA.

## 2.2 Base models

All models were trained on the source datasets only. Hyperparameters were chosen by leave-one-*source*-dataset-out cross-validation (grouped CV), so the selection already targets transfer to unseen datasets.

- **PLSR**, the community standard for leaf traits (Wold et al., 2001; Burnett et al., 2021): NIPALS PLS1, 1–25 components.
- **Ridge regression**: penalty chosen from six values on a grid relative to the mean squared singular value of the centered spectra.
- **Kernel ridge regression (KRR)** with a radial basis function kernel on band-standardized spectra, implemented with the Nyström approximation (800 landmarks; Williams and Seeger, 2001). Kernel width and penalty were chosen from a 4 × 3 grid.
- **A one-dimensional convolutional neural network (CNN)**: three convolutional layers (16, 32, 32 filters) and a two-layer dense head, trained for 150 epochs with AdamW (Loshchilov and Hutter, 2019). CNN results are averaged over three seeds for RQ1. Few-shot CNN experiments use one seed and LMA, N~mass~ and N~area~ only (computational budget, fixed before the main experiments; Supplementary Material S1).

Reflectance was used without preprocessing in the main analysis. Standard normal variate (SNV; Barnes et al., 1989) and Savitzky–Golay first derivative (window 7, order 2; Savitzky and Golay, 1964) were used as robustness checks.

## 2.3 Error decomposition (RQ1)

For every trait, model and held-out target dataset t, we trained the model on all other datasets and predicted t. With LODO residuals r~tj~ = y~tj~ − ŷ~tj~ (log scale), the target's mean squared error splits exactly as

$$\mathrm{MSE}_t=\underbrace{\bar r_t^{\,2}}_{\text{offset}}+\underbrace{\mathrm{Var}_j(r_{tj})-\mathrm{Var}_j(r_{tj}-\hat a_t-\hat b_t\,\tilde y_{tj})}_{\text{slope}}+\underbrace{\mathrm{Var}_j(r_{tj}-\hat a_t-\hat b_t\,\tilde y_{tj})}_{\text{within}},$$

where $\tilde y_{tj}$ is the centered prediction, and $\hat a_t$ and $\hat b_t$ are the least-squares intercept and slope of the residuals on it (variances use divisor n; the slope term is computed for targets with n ≥ 5). We report two summaries. The *pooled* share sums each component over all held-out leaves, so large datasets weigh more; its 95% confidence interval comes from a bootstrap over target datasets (2,000 resamples). The *unweighted* share averages the per-target shares, so each dataset counts once. For reference, we also computed within-dataset error for each target dataset by 5-fold CV with PLSR, with the number of components chosen by an inner 5-fold CV.

## 2.4 Empirical-Bayes offset correction (RQ2)

**Hierarchical model.** Let r~sj~ be the residual of leaf j in dataset s for a model that has not seen dataset s. We model

$$r_{sj}=\mu+b_s+e_{sj},\qquad b_s\sim\mathcal N(0,\tau^2),\qquad e_{sj}\sim\mathcal N(0,\sigma^2).$$

Here μ is the average transfer offset, τ² the between-dataset variance of the offset and σ² the within-dataset residual variance.

**Estimating the components without the target.** For a target t, the base model's grouped CV over the *source* datasets produces, at the selected hyperparameter, out-of-fold residuals for every source dataset. In each case the dataset was predicted by a model trained on the other sources. These nested residuals are exactly the kind of residual the model will make on t. We estimated μ, τ² and σ² from them by restricted maximum likelihood (REML; Patterson and Thompson, 1971), maximizing the closed-form one-way REML likelihood. No data from t enter this step.

**EB offset.** With k labelled leaves from t and their mean residual $\bar r_t$, the posterior mean of the offset is

$$\hat b_t^{\mathrm{EB}}=\hat\mu+w_k(\bar r_t-\hat\mu),\qquad w_k=\frac{k\hat\tau^2}{k\hat\tau^2+\hat\sigma^2},$$

and corrected predictions are $\hat y+\hat b_t^{\mathrm{EB}}$. With k = 0 the correction is μ̂. As k grows, w~k~ → 1 and the estimate approaches the raw mean bias. The correction needs no refit, no access to the training data and no spectra beyond the k labelled leaves.

**EB-affine variant.** To test whether dataset-specific slopes are worth estimating, we also placed a bivariate normal prior on the intercept and slope of the residual against the centered prediction. The prior was estimated by the method of moments from per-source-dataset fits, and we used the posterior mean.

**Competitors.**

- No correction.
- Mean-bias correction, $\hat b=\bar r_t$.
- Slope–bias correction: ordinary least squares of y on ŷ over the k leaves; k ≥ 3 (Workman, 2018).
- Extra-weighted spiking: the base model refitted on the sources plus the k target leaves replicated 10 times, with hyperparameters fixed (Guerrero et al., 2016; Wijewardane et al., 2023).
- Merging: the same refit with weight 1.
- Target-only PLSR: fitted on the k leaves alone, components chosen by leave-one-out; k ≥ 8.
- For the CNN, fine-tuning of the dense head on the k leaves (50 epochs).

Spiking and merging were run for PLSR and ridge.

**Few-shot protocol.** For each target and each of 30 repeats, the target's samples were randomly permuted. The first 20 formed a label pool, of which the first k (k ∈ {0, 1, 2, 3, 5, 8, 10, 15, 20}) were labelled. The remaining samples formed a held-out evaluation set that was **identical for all k and all methods** within a repeat. The random stream depends only on the global seed, the target name and the repeat, so all methods see the same labelled leaves. The primary metric was RMSE on the log scale, averaged over repeats within each target.

## 2.5 Predicted error and sample-size rule (RQ3)

Under the hierarchical model, the expected mean squared error on unlabelled leaves after EB correction with k labels is

$$\mathbb E\big[\mathrm{RMSE}^2(k)\big]=\sigma^2+\frac{\tau^2\sigma^2}{k\tau^2+\sigma^2},$$

which falls from σ² + τ² at k = 0 to the irreducible σ². For raw mean-bias correction it is σ² + σ²/k, which is *larger* than the no-correction error whenever k < σ²/τ². The number of labels needed to remove a fraction f of the offset variance is

$$k_f=\frac{\sigma^2}{\tau^2}\,\frac{f}{1-f},\qquad\text{e.g. } k_{0.9}=9\,\sigma^2/\tau^2.$$

Because τ² and σ² come from the source datasets only, both quantities are available *before* the new campaign. We compared the predicted RMSE(k) with the RMSE observed in the few-shot experiments. Because the formula gives an expectation over the population of new datasets, the observed counterpart is the root of the mean squared RMSE over targets and repeats; we also report the 10th–90th percentiles of the per-target ratio of observed to predicted RMSE.

## 2.6 Cross-trait offset transfer (RQ4)

LMA is cheap to measure (a hole punch and a balance) compared with nitrogen or gas exchange. If offsets are correlated across traits within a dataset, LMA labels could correct other traits. We estimated the cross-dataset covariance T of the nested dataset-mean residuals across traits. From k LMA labels we predicted the offset of trait B by best linear unbiased prediction (BLUP), $\hat b_B=\mu_B+T_{BA}(T_{AA}+\sigma_A^2/k)^{-1}(\bar r_A-\mu_A)$. We compared this with no correction, with naively copying the LMA offset, and with EB using k labels of the trait itself.

## 2.7 Robustness, external validation and instrument effects (RQ5)

We repeated the PLSR experiments with SNV and first-derivative spectra. We compared Kennard–Stone selection of the labelled leaves (Kennard and Stone, 1969) with random selection: per repeat, 50% of the target was held out and labels were drawn from the other 50%; Kennard–Stone used the first 10 principal component scores. We added Gaussian noise (SD 0.10 log units, about 10%) to the k labels only. We then applied all GSTI-trained models, unchanged, to the external targets. For NEON, where the same leaves were measured with two spectrometers, the difference between the ASD and PSR offsets within a domain isolates the instrument's contribution to the offset.

## 2.8 Error analysis and computation (RQ6)

For each held-out dataset, we related the magnitude of its offset to four descriptors: trait-range shift relative to the sources; Mahalanobis distance of its mean spectrum from the sources in the first 10 principal components; whether its spectrometer model occurs among the sources; and plant type (agricultural or wild). We used Spearman correlations or Mann–Whitney tests; this analysis is exploratory. Wall-clock fit times were recorded on a 4-core CPU.

## 2.9 Statistical analysis

The unit of analysis was the target dataset, because the leaves within a dataset are not independent. Pre-specified confirmatory tests used PLSR on unpreprocessed spectra. For each trait we compared EB offset with (1) no correction at k = 5, (2) mean bias at k = 1, (3) mean bias at k = 3 and (4) spiking at k = 10. Each comparison was a two-sided Wilcoxon signed-rank test (Wilcoxon, 1945) on per-target RMSE, with Holm correction across the four tests within a trait (Holm, 1979). We report the median paired difference with a bootstrap 95% CI (10,000 resamples over targets) and the matched-pairs rank-biserial correlation (Kerby, 2014). All other comparisons are exploratory. With 9–21 targets per trait, non-significant results are inconclusive, not evidence of equivalence. The analysis plan, frozen before the main experiments, and a log of all later deviations with their reasons are given in Supplementary Material S1. Before the plan was written, an exploratory pilot of the error decomposition with PLSR had suggested that offsets are a large share of LODO error; RQ1 is therefore a re-estimation under the planned pipeline, not a blind test. RQ2–RQ6 had not been examined beforehand. Three deviations affect reported results: a planned unsupervised competitor (centring each dataset's spectra on its own mean) was not implemented because it also removes genuine between-dataset trait differences, the operational definitions of the error descriptors (Section 2.8) were fixed during analysis, and the RQ3 metric was changed after results were seen (Section 4.7). Four further analyses were added after an internal review of the first draft and are labelled post hoc wherever they are reported: (i) Holm correction across all 16 confirmatory tests; (ii) exclusion of the target with the largest absolute offset for each trait; (iii) EB with the prior mean fixed at zero, replayed with the same random draws as the main experiment (the replay reproduced the stored EB results to within 10^−12^); and (iv) the expected error computed with each target's own within-dataset variance instead of the pooled σ̂².

## 2.10 Software and reproducibility

All analyses were run in Python 3.13 (NumPy, SciPy, scikit-learn, PyTorch, Matplotlib). PLSR, the variance-component estimators and all recalibration methods were implemented by us and unit-tested (e.g., agreement with scikit-learn PLSR to 10^−6^, and REML unbiasedness in simulation). A single script regenerates every number, table and figure in this article from the public data ({{CODE_AVAILABILITY_SHORT}}).

# 3 Results

{{RESULTS}}

# 4 Discussion

{{DISCUSSION}}

# Data availability statement

{{DATA_AVAILABILITY}}

# Author contributions

{{AUTHOR_CONTRIBUTIONS}}

# Funding

{{FUNDING}}

# Conflict of interest

{{COI}}

# Generative AI statement

{{GENAI}}

# Supplementary material

{{SUPPLEMENTARY}}

# References

{{REFERENCES}}

# Tables

{{TABLES}}

# Figure captions

{{FIGURES}}
