# Review round 2: Plant functional ecologist (data heterogeneity, influential datasets)

**Reviewer profile:** leaf-trait ecologist familiar with GSTI-like compilations.
**Recommendation:** major revision.

## Major comments
1. **Influential datasets.** The largest offsets come from one glasshouse dataset (radish and sunflower, very high N)
   and the Bornean SAFE dataset (very low V~cmax,25~). Are the RQ1 shares and the confirmatory conclusions driven by
   them? Show results without the most extreme target per trait.
2. **Nitrogen interpretation.** The Discussion attributes the larger nitrogen offsets to growing conditions. Is this
   general, or one dataset?
3. **Coast et al. (2019) exclusion.** Justify the exclusion with data, not only with a statement.
4. **Mass- vs area-based traits.** N~area~ = N~mass~ × LMA; are the N~area~ results partly an echo of LMA errors?

## Minor comments
- Give the plant type and species composition of the extreme datasets.
- Avoid "radish–sunflower dataset" (it also contains sorghum).

## Author response and actions
| # | Action | Where | Verified |
|---|---|---|---|
| 1 | Added post-hoc analysis S-b (exclude the target with the largest |offset| per trait). Offset shares for nitrogen fall from 58%/55% to 39%/29%; LMA and V~cmax,25~ change by ≤ 2.3 percentage points. Confirmatory directions unchanged; some nitrogen tests become significant, and V~cmax,25~ vs none is no longer (p = 0.080). Reported in Results 3.2/3.3 and Discussion 4.1. | results.md, discussion.md, Table S11b | `table_sens_extreme_*` |
| 2 | Discussion 4.1 now says the nitrogen shares "depended heavily on one glasshouse dataset… without it, offsets were about a third of the error for every trait". | discussion.md | S-b numbers |
| 3 | The exclusion is backed by the data audit (ratio N~area~/(N~mass~·LMA) 0.34–16.9 vs 1.00 elsewhere; `tables/data_audit_N_coherence.csv`). Methods 2.1 reports the numbers. | manuscript.md 2.1 | data_audit.json |
| 4 | Noted as a reason for analysing both bases (Introduction cites Osnas et al., 2013; Zhao et al., 2026). The cross-trait analysis (RQ4) addresses whether LMA errors carry over: LMA offsets did not predict N~area~ offsets (median r ≈ 0.16). | results.md 3.8 | ct_corr |
| minor | Text now reads "a glasshouse dataset of mainly radish and sunflower" (95 leaves: 47 *Raphanus sativus*, 45 *Helianthus annuus*, 3 *Sorghum bicolor*; median N~mass~ 63 mg g^−1^ vs ≤ 50.5 in other datasets), verified against `metadata.csv`. | results.md 3.7 | checked in session |
