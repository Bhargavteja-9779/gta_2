# Journal comparison (Phase 0)

Compiled 2026-12-05. Every timing figure below was **measured by us** from PubMed
history dates ("received" → "accepted") for journal articles that entered PubMed
between 2025-06-01 and 2026-11-30, using `evidence/pm_times.py`. The raw output is
in `evidence/pm_times.jsonl`.

Caveats on this measure:
- It describes **accepted** papers only (survivorship). Rejected papers are not
  counted, so it is *not* the time to a decision for an arbitrary submission.
- It is **submission-to-acceptance**, not first decision and not publication.
- "received" is the date the publisher deposited. For Frontiers it is the
  submission date.
- The sample is the most recent ≤300 PubMed records per journal.

The JIF and JIF-quartile values for Frontiers journals come from the official
Frontiers impact page (https://www.frontiersin.org/about/impact), which reports the
JCR release of 2026 (2025 JIFs). For non-Frontiers journals the JIF is given only
where we could check it. Otherwise it is "not verified". We had no direct access to
Clarivate JCR.

## Candidates evaluated (selection constraint: verified median acceptance ≤ 72 d, Q1 JCR, ML-method scope fit)

| # | Journal | Publisher | JIF (JCR 2025) / quartile | Median rec.→acc. (d) [IQR] | % accepted ≤72 d | Topic fit for an ML/spectroscopy-methods paper | Decision |
|---|---|---|---|---|---|---|---|
| 1 | **Frontiers in Plant Science** | Frontiers | 5.9 / Q1 | **57** [39–77]; ML subset **56** [40–78] | 70% (ML subset 70%) | High: publishes spectroscopy- and ML-based phenotyping, plus conformal/UQ methods papers (e.g. 10.3389/fpls.2026.2021142) | **SELECTED** |
| 2 | Frontiers in Artificial Intelligence | Frontiers | 6.7 / Q1 | 77 [55–105] | 48% | Medium (generic AI venue; plant-trait readership small) | Rejected: median > 72 d |
| 3 | Frontiers in Bioengineering & Biotechnology | Frontiers | 5.8 / Q1 | 63.5; ML subset 69.5 [49–111] | 55% | Low–medium (biomedical engineering focus) | Rejected: scope |
| 4 | Frontiers in Immunology | Frontiers | 7.0 / Q1 | 59 | 64% | None | Rejected: scope |
| 5 | Frontiers in Microbiology | Frontiers | 5.8 / Q1 | 58; ML subset 61 | 66% | None | Rejected: scope |
| 6 | Frontiers in Digital Health | Frontiers | 5.2 / Q1 | 72 [50–111] | 50% | None | Rejected: scope |
| 7 | Frontiers in Public Health | Frontiers | 4.1 / Q1 | 69 | 53% | None | Rejected: scope |
| 8 | Briefings in Bioinformatics | Oxford UP | not verified (Q1 per publisher) | 123 [90–175] | 12% | Low (genomics focus) | Rejected: time, scope |
| 9 | Bioinformatics | Oxford UP | not verified | 157.5 | 1% | Low | Rejected: time |
| 10 | Journal of Experimental Botany | Oxford UP | not verified | 125 [91–164] | 14% | High (published Burnett et al. 2021 PLSR guide) | Rejected: time |
| 11 | GigaScience | Oxford UP | not verified | 182 | 10% | Medium | Rejected: time |
| 12 | New Phytologist | Wiley | not verified | 111 [74–151] | 24% | High | Rejected: time |
| 13 | Plant Methods | BMC/Springer Nature | not verified | 98 [72–147] | 26% | High | Rejected: time |
| 14 | Plant Phenomics | Elsevier/AAAS | not verified | 145 | 6% | High | Rejected: time |
| 15 | Plant, Cell & Environment | Wiley | not verified | 137 | 7% | Medium | Rejected: time |
| 16 | Tree Physiology | Oxford UP | not verified | 154.5 | 9% | Medium | Rejected: time |
| 17 | Annals of Botany | Oxford UP | not verified | 144.5 | 8% | Low–medium | Rejected: time |
| 18 | The Plant Journal | Wiley | not verified | 160 | 8% | Low | Rejected: time |
| 19 | Computers in Biology and Medicine | Elsevier | not verified | 115 [73–185] | 24% | None | Rejected: time, scope |
| 20 | Scientific Reports | Springer Nature | not verified | 135 | 14% | Medium | Rejected: time |
| 21 | Nucleic Acids Research | Oxford UP | not verified | 60.5 [39–158] (the database/web-server issues pull this down) | 56% | None | Rejected: scope |
| 22 | Computers and Electronics in Agriculture | Elsevier | third-party sources disagree (10.3–12.0); not verified | **not verifiable** (not in PubMed; Elsevier history dates are not in Crossref; ScienceDirect insights page returned HTTP 403) | – | High | Rejected: acceptance time could not be verified as ≤72 d |
| 23 | Remote Sensing of Environment | Elsevier | not verified | not verifiable (same reasons) | – | High | Rejected: same reason; scope is more remote-sensing |
| 24 | IEEE JBHI / IEEE TMI / IEEE TNNLS | IEEE | – | IEEE PubMed records carry no received/accepted dates (n=0) | – | None | Rejected |
| 25 | MDPI journals | MDPI | – | – | – | – | Excluded by user instruction |

Outcome: Frontiers in Plant Science is the only candidate that combines Q1 JCR status, a
measured median submission-to-acceptance time of 72 days or less (57 days overall,
56 days for its ML papers), and strong fit with the planned topic. The Oxford, Wiley,
Springer Nature and Elsevier plant-science journals fit the topic as well or better,
but their measured medians are 98–160 days, above the user's 72-day limit.
