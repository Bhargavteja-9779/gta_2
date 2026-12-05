# Review round 8: Reproducibility and code auditor

**Reviewer profile:** research-software reviewer; reruns pipelines.
**Recommendation:** minor revision.

## Checks performed
1. Fresh-environment rebuild instructions (`HANDOFF.md`, `code/README.md`): pinned requirements, data download script
   pinned to a GSTI commit and EcoSIS DOIs, SHA-256 checksums of raw files (`code/data/raw_checksums.sha256`).
2. `python -m pytest tests -q`: see final audit for the run on the final code.
3. `python run_all.py --mode quick`: end-to-end smoke test; see final audit.
4. Determinism: non-CNN results are deterministic (seeded permutations per target via `rng_for(seed, target, repeat)`);
   the sensitivity replay reproduces the stored EB results to ~1e-16, which independently confirms that the random
   draws are reproducible.
5. Every number in the manuscript comes from `[[ ]]` expressions over `tables/` (manuscript/src/*.md, `helpers.py`); the
   build fails on undefined values (Jinja StrictUndefined).

## Comments
1. The raw data are not redistributed (licences not stated for all GSTI contributions). The download script must be the
   documented route, and data availability must say so. **Action:** Data availability statement names the GSTI commit
   and the EcoSIS DOIs (done).
2. Run logs should record package versions. **Action:** `run_all.py` writes versions, config and timings to
   `results/experiment_logs/run_<mode>_<time>.json` (done).
3. The CNN step saves only at the end; a crash loses hours. **Action:** documented in STATUS/HANDOFF; `--resume` skips
   finished steps (done). Per-target checkpointing was not added (not needed for reproducibility).
4. Quick-mode outputs are written to `results/quick/`, so they cannot overwrite full results (done).
