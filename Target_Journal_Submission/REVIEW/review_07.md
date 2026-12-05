# Review round 7: Spectroscopy and instrumentation reviewer

**Reviewer profile:** field spectrometer calibration and cross-instrument comparisons.
**Recommendation:** minor revision.

## Major comments
1. **Instrument conclusion may overreach.** Two spectrometers (ASD, PSR) measuring the same NEON leaves is a strong
   design, but it speaks only to these instruments, both with contact measurements, after resampling to 10 nm.
2. **Shared-instrument test.** The GSTI comparison "target instrument also among sources" is confounded: most datasets
   use a few common instruments, and instrument is confounded with lab.
3. **Spectral preprocessing.** SNV and derivatives reduce additive and multiplicative instrument effects. Were the
   instrument effects judged on raw spectra?

## Author response and actions
| # | Action | Where |
|---|---|---|
| 1 | Discussion 4.4 already limits the conclusion to contact measurements with a leaf clip or integrating sphere and states that larger instrument effects cannot be ruled out for other instruments, non-contact or imaging. The Abstract says "instrument differences contributed little" (for these two instruments; the paired design is named). |
| 2 | Added to Discussion 4.4: "This comparison is weak, however: most targets shared an instrument model with at least one source, and instrument model is confounded with the research group and study design." (58 of 68 trait × target pairs shared an instrument model.) |
| 3 | The NEON pairing uses raw (resampled) spectra with the PLSR model. Robustness to SNV and first derivative is reported for the few-shot ordering (Results 3.6). No change needed. |
