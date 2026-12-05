"""Leakage / duplicate audit (Phase 8). Writes results/data_audit.json and tables/data_audit_*.csv."""
from __future__ import annotations

import json
import os
import numpy as np
import pandas as pd
from sklearn.neighbors import NearestNeighbors


def near_duplicates(meta: pd.DataFrame, X: np.ndarray, rows: np.ndarray, thr: float = 1e-3) -> pd.DataFrame:
    """Pairs of spectra (different rows) with RMS reflectance difference < thr (default 0.001)."""
    idx = np.where(rows)[0]
    Z = X[idx]
    nn = NearestNeighbors(n_neighbors=2).fit(Z)
    dist, nb = nn.kneighbors(Z)
    rms = dist[:, 1] / np.sqrt(Z.shape[1])
    hit = rms < thr
    out = pd.DataFrame({"row_a": idx[hit], "row_b": idx[nb[hit, 1]], "rms_diff": rms[hit]})
    out["dataset_a"] = meta.loc[out.row_a, "dataset"].values
    out["dataset_b"] = meta.loc[out.row_b, "dataset"].values
    out["id_a"] = meta.loc[out.row_a, "sample_id"].values
    out["id_b"] = meta.loc[out.row_b, "sample_id"].values
    return out


def run_audit(meta: pd.DataFrame, X: np.ndarray, results_dir: str, tables_dir: str) -> dict:
    ok = meta["qc_spectra"].astype(bool).to_numpy()
    rep: dict = {}
    dup = near_duplicates(meta, X, ok)
    dup["pair"] = dup.apply(lambda r: " | ".join(sorted([r.dataset_a, r.dataset_b])), axis=1)
    dup.to_csv(os.path.join(tables_dir, "data_audit_near_duplicates.csv"), index=False)
    rep["near_duplicate_rows_rms_lt_0.001"] = int(len(dup))
    rep["near_duplicate_pairs_by_dataset"] = dup.groupby("pair").size().to_dict()
    # NEON ASD vs PSR: same leaves?
    a = meta[meta.dataset == "NEON2017_ASD"][["leaf_key", "LMA"]]
    p = meta[meta.dataset == "NEON2017_PSR"][["leaf_key", "LMA"]]
    j = a.dropna(subset=["leaf_key"]).merge(p.dropna(subset=["leaf_key"]), on="leaf_key", suffixes=("_asd", "_psr"))
    rep["neon_shared_ids"] = int(len(j))
    rep["neon_lma_identical_frac"] = float(np.mean(np.isclose(j.LMA_asd, j.LMA_psr, equal_nan=True)))
    # duplicated sample ids within dataset
    rep["duplicated_sample_ids_within_dataset"] = int(meta.duplicated(["dataset", "sample_id"]).sum())
    # Measured-trait coherence Narea vs Nmass*LMA per GSTI dataset
    g = meta[(meta.database == "GSTI")].dropna(subset=["LMA", "Nmass", "Narea"])
    r = g.Narea / (g.Nmass * g.LMA / 1000.0)
    coh = r.groupby(g.dataset).agg(["count", "min", "median", "max"])
    coh.to_csv(os.path.join(tables_dir, "data_audit_N_coherence.csv"))
    rep["N_coherence_datasets_with_ratio_outside_0.98_1.02"] = coh[(coh["min"] < 0.98) | (coh["max"] > 1.02)].index.tolist()
    with open(os.path.join(results_dir, "data_audit.json"), "w") as f:
        json.dump(rep, f, indent=2)
    return rep
