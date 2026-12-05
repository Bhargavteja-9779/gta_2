# Rejection-risk report

Target journal: **Frontiers in Plant Science** (Original Research; JCR Q1, JIF 5.9). Measured median
submission→acceptance time for accepted papers is 57 days (IQR 39–77; 70% within 72 days; see
`journal_selection/selected_journal.md`). These are times for papers that were **accepted**. They are not a forecast
for this manuscript, and acceptance is not guaranteed.

## Risks, likelihood and mitigation
| # | Risk | Likelihood | Impact | Mitigation already in the package | Residual risk |
|---|---|---|---|---|---|
| 1 | "The method is just James–Stein/BLUP" (novelty) | Medium | Desk or review rejection | Introduction states the ingredients are classical and lists what is new. Literature matrix and novelty map in the supplement. | Medium: depends on the reviewer |
| 2 | Weak confirmatory statistics (n = 9–21 targets; most tests not significant across traits) | High that a reviewer raises it | Major revision | Holm within trait as planned; post-hoc all-16 correction reported openly; effect sizes and CIs; "inconclusive, not equivalence" wording | Medium |
| 3 | Results depend on one or two extreme datasets | Medium | Major revision | Post-hoc exclusion analysis reported (S-b); nitrogen shares fall to about one third; text updated | Low–medium |
| 4 | Per-target error predictions are poor | Medium | Reviewer may doubt RQ3 | Framed as a population-level planning rule. Oracle own-σ² analysis shows the cause. Practical recipe uses the user's own residual variance. | Low–medium |
| 5 | Deep-learning reviewers find the CNN baseline weak and ask for domain adaptation | Medium | Major revision | CNN results and head fine-tuning reported; scope limited explicitly; limitation (vi) | Medium |
| 6 | RQ3 metric changed after results were seen | Low–medium | Credibility | Disclosed in Methods 2.9, Discussion 4.7, deviation log; both metrics reported (Table S5) | Low |
| 7 | Pilot work preceded the plan (RQ1 not blind) | Low | Credibility | Disclosed in the analysis plan and Methods 2.9 | Low |
| 8 | Data licensing / redistribution | Low | Production delay | Raw data not redistributed; pinned download script, DOIs and checksums | Low |
| 9 | Missing author information and statements | **Certain until completed** | Cannot submit | Placeholders flagged; authors must complete names, affiliations, contributions, funding, COI, GenAI statement | Blocks submission |
| 10 | Scope fit: an editor sees it as remote sensing or chemometrics, not plant science | Low–medium | Desk rejection or transfer | Framed around plant functional traits and phenotyping practice; comparable FPLS papers exist (journal_selection) | Low–medium |
| 11 | Article processing charge | Certain on acceptance | Cost | APC ~2,950–3,150 (currency/fee type not fully verified); waivers on request | – |
| 12 | Review takes longer than 72 days | ~30% of accepted ML papers took > 72 days | Exceeds user constraint | Fast-response plan: revision materials (code, sensitivity analyses) already prepared | Cannot be controlled by the authors |

## Overall assessment
The study's main contributions are sound and honestly reported. The most likely outcome is major or minor revision,
driven by risks 1, 2 and 5. Nothing in the evidence justifies a claim of guaranteed acceptance.
