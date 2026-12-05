# Literature matrix, gap analysis and novelty map

Every entry was checked by DOI against Crossref (`manuscript/refs/references_verified.json`).
Content summaries come from the abstracts or full texts we accessed. Where only the
abstract was available, this is marked (abs.).

## A. Literature matrix (closest work)

| Paper | Venue | Problem | Data (size) | Method | Transfer / generalisation evaluated? | Few-shot target labels? | Error decomposition? | Limitation relevant here |
|---|---|---|---|---|---|---|---|---|
| Burnett et al. 2021 | J. Exp. Bot. | Best-practice PLSR for leaf traits | Tutorial dataset | PLSR, permutation/jackknife uncertainty | Discusses applying models to new data | No | No | Guidance only. No quantification of cross-dataset error |
| Serbin et al. 2019 | New Phytol. | Multibiome LMA prediction | Many datasets, Arctic–tropics | Pooled PLSR | Yes (multi-biome validation) | No | No | Pooled model. Dataset-level bias not decomposed |
| Kothari et al. 2023 | New Phytol. | 22 traits across functional groups | ~2000 samples, 103 spp. (abs.) | PLSR | External validation datasets: LMA/LDMC hold up, carbon fractions decline | No | No | Accuracy loss reported, not partitioned |
| Wang et al. 2025 | Plant Phenomics | Transferability of PLSR across 8 Chinese forest sites | 1967 samples, 349 spp. (abs.) | PLSR | Site-to-site transfer | No | No (attributes loss to evolutionary history and environment) | No correction procedure |
| Wijewardane et al. 2023 | J. Exp. Bot. | Spectral library for maize/sorghum; transfer to soybean/camelina | 2460 + 445 | PLSR, DNN, extra-weighted spiking (n=20) | Yes | Yes, 20 spiked samples | No | Spiking needs a refit. Behaviour at k < 20 not characterised. No planning rule |
| Ji et al. 2025 | Remote Sens. Environ. | Transfer learning, RTM-pretrained + fine-tuned | Multiple datasets | Hybrid RTM + DL, fine-tuning | Yes (spatial/species/temporal) | Yes (fine-tuning quantity studied, abs.) | No | Deep models. Reported R² gains 0.04–0.32 |
| Fei et al. 2026 | J. Remote Sens. | Physical vs data-driven vs transfer strategies | 26 datasets | PROSPECT, TabNet, ResNet, GLM; fine-tune, merge | Yes | Yes (small target samples) | No | Conclusion "limited manual measurements are essential", but no theory for *how many* |
| Zhang et al. 2025 | Front. Plant Sci. | Cross-ecosystem trait estimation | 5 datasets (≈1.5k) | PROSPECT-pretrained ResNet + adversarial DA | LODO | Unspecified "small amount" | No | Internal inconsistencies noted. Number of target labels unclear |
| Cherif et al. 2023 | Remote Sens. Environ. | Multi-trait CNN from heterogeneous canopy data | 29 datasets | Multi-trait CNN | Yes | No | No | Canopy level. No adaptation |
| Cherif et al. 2026 | Biogeosciences | Uncertainty of DL trait retrieval | ~7000 samples (50 datasets) | Distance-based UQ vs ensembles/MC-dropout | OOD scenes | No | No | UQ, not correction |
| Duma et al. 2026 | Chemom. Intell. Lab. Syst. | Conformal-inspired intervals for PLS/PCR | Lab NIR + airborne HS | Input-dependent intervals | Test set | No | No | Intervals, not bias correction |
| Bhargav Teja & Divya Meena 2026/27 | Talanta | Group-conformal intervals for new seasons/instruments/regions (**authors' own prior work**) | 146,873 spectra (mango, soil, corn, tablets) | Out-of-group conformal calibration | Yes | Notes that a few labelled samples are needed for instrument transfer | Reports under-coverage, not variance components of point error | Different object (prediction *intervals*, food/soil NIR). The present work addresses point-prediction offsets in leaf-trait models and their label-efficient correction |
| Lamour et al. 2026 | Earth Syst. Sci. Data | GSTI database | 7500+ obs, 36 studies | Pooled PLSR | Generalised models | No | No | Data resource (used here) |
| Petibon et al. 2021 | Remote Sens. Environ. | Measurement uncertainty of leaf optics | Beech | Error propagation | – | – | Instrument noise vs biological variation | Single species. Does not address model transfer |
| Workman 2018; Feudale et al. 2002 | Appl. Spectrosc.; Chemom. Intell. Lab. Syst. | Calibration transfer reviews | – | Slope/bias, PDS, DS | Instrument transfer | Transfer standards | No | Instrument-to-instrument with standards. Not multi-site biological datasets |
| Guerrero et al. 2016 | Soil Tillage Res. | Spiking for local SOC with NIR | Soil | Spiking with local samples | Yes | Yes | No | Soil domain |
| Dunn et al. 2023 | J. Am. Stat. Assoc. | Prediction sets for two-layer hierarchical models | Theory | Hierarchical conformal | New groups | – | – | Theory for intervals |
| Efron & Morris 1975; Morris 1983; Robinson 1991 | JASA; Stat. Sci. | Empirical Bayes / BLUP shrinkage | – | James–Stein, EB, BLUP | – | – | – | Classical theory that we transfer |

## B. Gap analysis
- **What exists.** Many studies show that leaf spectra–trait models lose accuracy on
  new sites or datasets (Serbin 2019; Kothari 2023; Wang 2025). Correction strategies
  exist: spiking (Wijewardane 2023; Guerrero 2016), fine-tuning or merging (Fei 2026;
  Ji 2025), adversarial DA (Zhang 2025), and chemometric slope/bias correction
  (Workman 2018). Uncertainty quantification under shift is active (Cherif 2026;
  Duma 2026; Bhargav Teja 2026).
- **What is missing.**
  1. No study **partitions** cross-dataset error into a dataset-level offset, a
     dataset-level slope, and within-dataset scatter across many independent datasets
     and model families. So it is unknown whether the transfer problem is mostly a
     low-dimensional (offset) problem or a high-dimensional (representation) one.
  2. No **principled small-k estimator**. With 1–5 labels the raw mean bias is noisy.
     Spiking and fine-tuning need refits, and their small-k behaviour is uncharacterised.
  3. No **planning rule** saying how many leaves must be measured destructively at a
     new site, derived from quantities estimable before the campaign.
  4. No test of **cross-trait** offset transfer (cheap LMA labels informing N or Vcmax).
  5. No **paired-instrument** test of how much of the offset is spectrometer-induced
     when biology is held fixed.
- **Why it matters.** Pooled "global" models such as the GSTI models are now
  distributed for reuse. Users need to know what error to expect and how many local
  samples buy what accuracy.
- **How it is verified.** E1 (decomposition), E2 (few-shot comparison against strong
  baselines), E3 (predicted vs observed error curves), E4 (cross-trait), E5–E7
  (external datasets, preprocessing, selection, label noise, paired instruments).

## C. Novelty map
| Existing work | Contribution | Our distinct element |
|---|---|---|
| Wijewardane 2023 / Guerrero 2016 (spiking) | Add weighted local samples and refit | Closed-form, refit-free EB offset. Explicit comparison across k = 1–20 |
| Fei 2026 / Ji 2025 (fine-tune, merge) | Local data improve transfer | Shows the dominant error component is an offset, and quantifies how much of the gain a 1-parameter correction captures |
| Workman 2018 (slope/bias) | Classical instrument recalibration | Hierarchical prior learned from many datasets, giving shrinkage at small k (slope/bias is unstable at k < 5) |
| Efron & Morris; Robinson (EB/BLUP) | Shrinkage theory | First application, to our knowledge, to recalibration of transferred spectra-trait models, with a risk formula used as a sampling-design rule |
| Bhargav Teja 2026 (own prior work: group-conformal intervals) | Interval coverage under group shift | Point-prediction error structure. Leaf traits. Label-efficient correction. Cross-trait transfer. Paired-instrument attribution |
| Cherif 2026; Duma 2026 (UQ) | Flagging uncertain predictions | Correcting the systematic part of the error |

Claims we do **not** make: that offsets were unknown (bias in transferred models is
widely recognised); that EB shrinkage is new as a statistical idea; or that our method
beats retraining with large local samples.
