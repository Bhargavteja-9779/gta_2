---
title: "How many leaves does a transferred spectra–trait model need? Dataset offsets dominate cross-dataset error, and empirical-Bayes shrinkage corrects them from a few labels"
---

**Running title:** Few-label recalibration of leaf spectra models

**Authors:** [AUTHORS TO BE WRITTEN]

**Affiliations:** [AFFILIATIONS TO BE WRITTEN]

**Correspondence:** [CORRESPONDENCE TO BE WRITTEN]

**Keywords:** leaf spectroscopy, partial least squares regression, model transferability, calibration transfer, empirical Bayes, leaf mass per area, leaf nitrogen, Vcmax

**Word count:** 2574 (Introduction to Discussion, excluding equations, tables and figure captions)

# Abstract

[ABSTRACT TO BE WRITTEN]

# 1 Introduction

Leaf reflectance spectroscopy predicts leaf mass per area (LMA), nitrogen content, photosynthetic capacity and many other functional traits quickly and without destroying the leaf (Serbin et al., 2014; Silva-Perez et al., 2018; Yan et al., 2021; Burnett et al., 2021). Large spectra–trait databases now allow "global" models, trained on many species, sites and instruments, to be shared and reused (Serbin et al., 2019; Kothari et al., 2023; Lamour et al., 2026). A new user faces a practical question: if the model is applied to my plants, measured with my spectrometer, how wrong will it be, and how many leaves must I measure destructively to fix it?

Two strands of evidence show that this question matters. First, models lose accuracy when applied to datasets they were not trained on. Errors increase across sites, biomes and functional groups (Serbin et al., 2019; Kothari et al., 2023; Wang et al., 2025), and deep models show the same pattern (Cherif et al., 2023; Ji et al., 2025; Fei et al., 2026). Second, a few local samples usually help. "Spiking" a library with extra-weighted local samples (Guerrero et al., 2016; Wijewardane et al., 2023), merging or fine-tuning with local data (Ji et al., 2025; Fei et al., 2026), and adversarial domain adaptation (Zhang et al., 2025) all report gains. Chemometrics has long corrected transferred calibrations with slope and bias adjustments (Feudale et al., 2002; Workman, 2018).

What is missing is a description of the *structure* of the transfer error and a principled way to use very few labels. If most of the cross-dataset error were a dataset-wide shift of the predictions (an offset), a single number per new dataset would fix it. If instead the error came mostly from a changed spectra–trait relationship, retraining would be unavoidable. To our knowledge, no study has partitioned leave-one-dataset-out (LODO) error into a dataset offset, a dataset slope and within-dataset scatter across many independent datasets and model families. Without that partition, there is also no basis for deciding how many local reference leaves to collect. Existing studies usually fix this number, for example at 20 spiked samples (Wijewardane et al., 2023), or describe it only qualitatively (Fei et al., 2026). At very small sample sizes the obvious correction, subtracting the mean residual of the k labelled leaves, is itself noisy. Spiking and fine-tuning need a refit of the model and the original training data.

We treat the dataset offset as a random effect. Across the many datasets in a spectra–trait database, each dataset's offset is one draw from a distribution whose spread (τ²) and within-dataset scatter (σ²) can be estimated *before* any new dataset is seen. For a new dataset with k labelled leaves, the empirical-Bayes (EB) estimate of its offset shrinks the noisy mean residual toward the typical offset in proportion to how informative k leaves are. This is the classical James–Stein/BLUP idea (Efron and Morris, 1975; Morris, 1983; Robinson, 1991) applied to model transfer. The same variance components give a closed-form expected error for any k, and hence a sample-size rule.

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
- **A one-dimensional convolutional neural network (CNN)**: three convolutional layers (16, 32, 32 filters) and a two-layer dense head, trained for 150 epochs with AdamW (Loshchilov and Hutter, 2019). CNN results are averaged over three seeds for RQ1. Few-shot CNN experiments use one seed (computational budget; Supplementary Material S1).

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

Because τ² and σ² come from the source datasets only, both quantities are available *before* the new campaign. We compared the predicted RMSE(k) with the RMSE observed in the few-shot experiments.

## 2.6 Cross-trait offset transfer (RQ4)

LMA is cheap to measure (a hole punch and a balance) compared with nitrogen or gas exchange. If offsets are correlated across traits within a dataset, LMA labels could correct other traits. We estimated the cross-dataset covariance T of the nested dataset-mean residuals across traits. From k LMA labels we predicted the offset of trait B by best linear unbiased prediction (BLUP), $\hat b_B=\mu_B+T_{BA}(T_{AA}+\sigma_A^2/k)^{-1}(\bar r_A-\mu_A)$. We compared this with no correction, with naively copying the LMA offset, and with EB using k labels of the trait itself.

## 2.7 Robustness, external validation and instrument effects (RQ5)

We repeated the PLSR experiments with SNV and first-derivative spectra. We compared Kennard–Stone selection of the labelled leaves (Kennard and Stone, 1969) with random selection: per repeat, 50% of the target was held out and labels were drawn from the other 50%; Kennard–Stone used the first 10 principal component scores. We added Gaussian noise (SD 0.10 log units, about 10%) to the k labels only. We then applied all GSTI-trained models, unchanged, to the external targets. For NEON, where the same leaves were measured with two spectrometers, the difference between the ASD and PSR offsets within a domain isolates the instrument's contribution to the offset.

## 2.8 Error analysis and computation (RQ6)

For each held-out dataset, we related the magnitude of its offset to four descriptors: trait-range shift relative to the sources; Mahalanobis distance of its mean spectrum from the sources in the first 10 principal components; whether its spectrometer model occurs among the sources; and plant type (agricultural or wild). We used Spearman correlations or Mann–Whitney tests; this analysis is exploratory. Wall-clock fit times were recorded on a 4-core CPU.

## 2.9 Statistical analysis

The unit of analysis was the target dataset, because the leaves within a dataset are not independent. Pre-specified confirmatory tests used PLSR on unpreprocessed spectra. For each trait we compared EB offset with (1) no correction at k = 5, (2) mean bias at k = 1, (3) mean bias at k = 3 and (4) spiking at k = 10. Each comparison was a two-sided Wilcoxon signed-rank test (Wilcoxon, 1945) on per-target RMSE, with Holm correction across the four tests within a trait (Holm, 1979). We report the median paired difference with a bootstrap 95% CI (10,000 resamples over targets) and the matched-pairs rank-biserial correlation (Kerby, 2014). All other comparisons are exploratory. With 9–21 targets per trait, non-significant results are inconclusive, not evidence of equivalence.

## 2.10 Software and reproducibility

All analyses were run in Python 3.13 (NumPy, SciPy, scikit-learn, PyTorch, Matplotlib). PLSR, the variance-component estimators and all recalibration methods were implemented by us and unit-tested (e.g., agreement with scikit-learn PLSR to 10^−6^, and REML unbiasedness in simulation). A single script regenerates every number, table and figure in this article from the public data ([CODE_AVAILABILITY_SHORT TO BE WRITTEN]).

# 3 Results

[RESULTS TO BE WRITTEN]

# 4 Discussion

[DISCUSSION TO BE WRITTEN]

# Data availability statement

[DATA_AVAILABILITY TO BE WRITTEN]

# Author contributions

[AUTHOR_CONTRIBUTIONS TO BE WRITTEN]

# Funding

[FUNDING TO BE WRITTEN]

# Conflict of interest

[COI TO BE WRITTEN]

# Generative AI statement

[GENAI TO BE WRITTEN]

# Supplementary material

[SUPPLEMENTARY TO BE WRITTEN]

# References

Barnes, R. J., Dhanoa, M. S., and Lister, S. J. (1989). Standard Normal Variate Transformation and De-Trending of Near-Infrared Diffuse Reflectance Spectra. Appl. Spectrosc. 43, 772–777. doi: 10.1366/0003702894202201

Burnett, A. C., Anderson, J., Davidson, K. J., Ely, K. S., Lamour, J., Li, Q., et al. (2021). A best-practice guide to predicting plant traits from leaf-level hyperspectral data using partial least squares regression. J. Exp. Bot. 72, 6175–6189. doi: 10.1093/jxb/erab295

Cherif, E., Feilhauer, H., Berger, K., Dao, P. D., Ewald, M., Hank, T. B., et al. (2023). From spectra to plant functional traits: Transferable multi-trait models from heterogeneous and sparse data. Remote Sens. Environ. 292, 113580. doi: 10.1016/j.rse.2023.113580

Efron, B., and Morris, C. (1975). Data Analysis Using Stein's Estimator and its Generalizations. J. Am. Stat. Assoc. 70, 311–319. doi: 10.1080/01621459.1975.10479864

Ely, K. S., Serbin, S. P., Lieberman-Cribbin, W., and Rogers, A. (2018). Leaf spectra, structural and biochemical leaf traits of eight crop species [Data set]. Ecological Spectral Information System (EcoSIS). doi: 10.21232/C2GM2Z

Fei, S., Chen, M., Wang, Z., Liu, Y., Xiao, Y., and Ma, Y. (2026). From Physical Models to Transfer Learning: Flexible Strategies for Leaf Functional Trait Estimation across Global Optical Properties Datasets. J. Remote Sens. 6, 1050. doi: 10.34133/remotesensing.1050

Feudale, R. N., Woody, N. A., Tan, H., Myles, A. J., Brown, S. D., and Ferré, J. (2002). Transfer of multivariate calibration models: a review. Chemometr. Intell. Lab. Syst. 64, 181–192. doi: 10.1016/S0169-7439(02)00085-0

Guerrero, C., Wetterlind, J., Stenberg, B., Mouazen, A. M., Gabarrón-Galeote, M. A., Ruiz-Sinoga, J. D., et al. (2016). Do we really need large spectral libraries for local scale SOC assessment with NIR spectroscopy?. Soil Tillage Res. 155, 501–509. doi: 10.1016/j.still.2015.07.008

Holm, S. (1979). A simple sequentially rejective multiple test procedure. Scand. J. Stat. 6, 65-70.

Ji, F., Li, F., Dashti, H., Hao, D., Townsend, P. A., Zheng, T., et al. (2025). Leveraging transfer learning and leaf spectroscopy for leaf trait prediction with broad spatial, species, and temporal applicability. Remote Sens. Environ. 326, 114818. doi: 10.1016/j.rse.2025.114818

Kamoske, A. G., Dahlin, K. M., Serbin, S. P., and Stark, S. C. (2020). 2018 Talladega National Forest: leaf level reflectance spectra and foliar traits [Data set]. Ecological Spectral Information System (EcoSIS). doi: 10.21232/kRB5Gjgi

Kennard, R. W., and Stone, L. A. (1969). Computer Aided Design of Experiments. Technometrics 11, 137–148. doi: 10.1080/00401706.1969.10490666

Kerby, D. S. (2014). The simple difference formula: an approach to teaching nonparametric correlation. Compr. Psychol. 3, 11.IT.3.1. doi: 10.2466/11.IT.3.1

Kothari, S., Beauchamp‐Rioux, R., Blanchard, F., Crofts, A. L., Girard, A., Guilbeault‐Mayers, X., et al. (2023). Predicting leaf traits across functional groups using reflectance spectroscopy. New Phytol. 238, 549–566. doi: 10.1111/nph.18713

Lamour, J., Serbin, S. P., Rogers, A., Acebron, K. T., Ainsworth, E., Albert, L. P., et al. (2026). The Global Spectra-Trait Initiative: A database of paired leaf spectroscopy and functional traits associated with leaf photosynthetic capacity. Earth Syst. Sci. Data 18, 245–265. doi: 10.5194/essd-18-245-2026

Loshchilov, I., and Hutter, F. (2019). "Decoupled weight decay regularization," in International Conference on Learning Representations (ICLR 2019). doi: 10.48550/arXiv.1711.05101

Morris, C. N. (1983). Parametric Empirical Bayes Inference: Theory and Applications. J. Am. Stat. Assoc. 78, 47–55. doi: 10.1080/01621459.1983.10477920

Patterson, H. D., and Thompson, R. (1971). Recovery of inter-block information when block sizes are unequal. Biometrika 58, 545–554. doi: 10.1093/biomet/58.3.545

Robinson, G. K. (1991). That BLUP is a Good Thing: The Estimation of Random Effects. Stat. Sci. 6, 15–32. doi: 10.1214/ss/1177011926

Savitzky, A., and Golay, M. J. E. (1964). Smoothing and Differentiation of Data by Simplified Least Squares Procedures.. Anal. Chem. 36, 1627–1639. doi: 10.1021/ac60214a047

Serbin, S. P., Singh, A., McNeil, B. E., Kingdon, C. C., and Townsend, P. A. (2014). Spectroscopic determination of leaf morphological and biochemical traits for northern temperate and boreal tree species. Ecol. Appl. 24, 1651–1669. doi: 10.1890/13-2110.1

Serbin, S. P., Wu, J., Ely, K. S., Kruger, E. L., Townsend, P. A., Meng, R., et al. (2019). From the Arctic to the tropics: multibiome prediction of leaf mass per area using leaf reflectance. New Phytol. 224, 1557–1568. doi: 10.1111/nph.16123

Silva-Perez, V., Molero, G., Serbin, S. P., Condon, A. G., Reynolds, M. P., Furbank, R. T., et al. (2018). Hyperspectral reflectance as a tool to measure biochemical and physiological traits in wheat. J. Exp. Bot. 69, 483–496. doi: 10.1093/jxb/erx421

Wang, Z. (2019). Fresh leaf spectra to estimate LMA over NEON domains in eastern United States [Data set]. Ecological Spectral Information System (EcoSIS). doi: 10.21232/9831-rq60

Wang, Z., Chlus, A., Geygan, R., Ye, Z., Zheng, T., Singh, A., et al. (2020). Foliar functional traits from imaging spectroscopy across biomes in eastern North America. New Phytol. 228, 494-511. doi: 10.1111/nph.16711

Wang, J., Liu, X., Qi, X., Wu, X., Long, Y., Feng, Y., et al. (2025). Boosting leaf trait estimation from reflectance spectra by elucidating the transferability of PLSR models. Plant Phenomics 7, 100054. doi: 10.1016/j.plaphe.2025.100054

Wijewardane, N. K., Zhang, H., Yang, J., Schnable, J. C., Schachtman, D. P., and Ge, Y. (2023). A leaf-level spectral library to support high-throughput plant phenotyping: predictive accuracy and model transfer. J. Exp. Bot. 74, 4050–4062. doi: 10.1093/jxb/erad129

Wilcoxon, F. (1945). Individual Comparisons by Ranking Methods. Biometrics Bull. 1, 80. doi: 10.2307/3001968

Williams, C. K. I., and Seeger, M. (2001). "Using the Nyström method to speed up kernel machines," in Advances in Neural Information Processing Systems 13, eds. T. Leen, T. Dietterich, and V. Tresp (Cambridge, MA: MIT Press), 682-688.

Wold, S., Sjöström, M., and Eriksson, L. (2001). PLS-regression: a basic tool of chemometrics. Chemometr. Intell. Lab. Syst. 58, 109–130. doi: 10.1016/S0169-7439(01)00155-1

Workman, J. J. (2018). A Review of Calibration Transfer Practices and Instrument Differences in Spectroscopy. Appl. Spectrosc. 72, 340–365. doi: 10.1177/0003702817736064

Yan, Z., Guo, Z., Serbin, S. P., Song, G., Zhao, Y., Chen, Y., et al. (2021). Spectroscopy outperforms leaf trait relationships for predicting photosynthetic capacity across different forest types. New Phytol. 232, 134–147. doi: 10.1111/nph.17579

Zhang, H., Su, H., Shen, T., Sun, G., and Wang, Q. (2025). Integrating PROSPECT-D physics and adversarial domain adaptation resnet for robust cross-ecosystem plant traits estimation. Front. Plant Sci. 16, 1612430. doi: 10.3389/fpls.2025.1612430

# Tables

[TABLES TO BE WRITTEN]

# Figure captions

[FIGURES TO BE WRITTEN]
