# Journal verification log

## Legitimacy and integrity
- Frontiers Media is an established open-access publisher (founded 2007). Its journals are indexed in Web of Science/JCR, Scopus, PubMed/PMC and DOAJ (DOAJ ToC: https://doaj.org/toc/1664-462X).
- Frontiers in Plant Science has a long publication record (since 2010) and a large editorial board, with peer review by external editors and reviewers.
- Frontiers in Plant Science does not appear in the Clarivate delisting reports we know of (e.g. the 2023 removals, which hit other publishers).
- Known concern: like other high-volume OA journals, Frontiers has been criticised for volume-driven editorial processes. Our mitigation is to apply standards stricter than the venue's minimum.

## Metric sources
1. Impact factor and quartile: https://www.frontiersin.org/about/impact, table "JCR 2025" (released 2026), row "Frontiers in Plant Science: JIF 5.9, JIF quartile Q1, CiteScore quartile Q1". Fetched 2026-12-05.
2. Journal home page shows "Impact Factor 5.9, CiteScore 10.8": https://www.frontiersin.org/journals/plant-science
3. Category rank (33/273, Plant Sciences): third-party only (Manusights). **Unverified.**

## Acceptance-time measurement (our own)
- Script: `evidence/pm_times.py` (NCBI E-utilities esearch+efetch; parses `History/PubMedPubDate[@PubStatus='received'|'accepted']`).
- Query: `"Front Plant Sci"[ta] AND journal article[pt]`, entry dates 2025/06/01–2026/11/30, the most recent 300 records.
- Result: n=300 with both dates; median 57 d; IQR 39–77; 70% ≤72 d.
- ML subset (`evidence/pm_sub.py`): title/abstract contains "deep learning", "machine learning" or "neural network": n=300; median 56 d; IQR 40–78; 70% ≤72 d.
- Spectroscopy + ML subset: n=74; median 60 d; IQR 42–83; 66% ≤72 d.
- What this measure is not: it is not first-decision time and not acceptance-to-publication time, and it carries survivorship bias (accepted papers only).

## What could not be verified
- The exact 2026 APC amount in USD or CHF from Frontiers' own fee page.
- Acceptance rate (no reliable figure found; none reported).
- The JCR category rank, directly in Clarivate.
- Acceptance times for Elsevier journals (CEA, RSE). Their PubMed history is unavailable, Crossref holds no history assertions, and the insights page returned HTTP 403. They were therefore excluded under the ≤72-day constraint.
