"""Loading and harmonising leaf spectra-trait data.

Database A: Global Spectra-Trait Initiative (GSTI, Lamour et al. 2026, ESSD; v1.0.1 GitHub snapshot).
Database B (external, never used for training or tuning): three EcoSIS packages
  - NEON 2017 eastern-US fresh-leaf LMA, the same leaves measured with an ASD and a PSR spectrometer
  - BNL 2015 glasshouse, eight crop species (SVC HR-1024i)
  - Talladega National Forest 2018 (NEON TALL)
All spectra are resampled to a common 10-nm grid (400-2400 nm). Traits are returned in original units.
"""
from __future__ import annotations

import os
import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
CODE = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.path.join(CODE, "data", "raw")
PROC = os.path.join(CODE, "data", "processed")

TRAIT_UNITS = {"LMA": "g m-2", "Nmass": "mg g-1", "Narea": "g m-2", "Vcmax25": "umol m-2 s-1"}


def grid(cfg) -> np.ndarray:
    g = cfg["grid"]
    return np.arange(g["start"], g["stop"] + 1, g["step"], dtype=float)


def _resample(wl_src: np.ndarray, R: np.ndarray, wl_dst: np.ndarray) -> np.ndarray:
    """Linear interpolation of each spectrum onto wl_dst; NaN where outside the measured range."""
    out = np.full((R.shape[0], len(wl_dst)), np.nan)
    for i in range(R.shape[0]):
        r = R[i]
        ok = np.isfinite(r)
        if ok.sum() < 10:
            continue
        w, v = wl_src[ok], r[ok]
        inside = (wl_dst >= w.min()) & (wl_dst <= w.max())
        out[i, inside] = np.interp(wl_dst[inside], w, v)
    return out


# ----------------------------------------------------------------------------- GSTI
def load_gsti_raw() -> pd.DataFrame:
    p = os.path.join(RAW, "gsti_database")
    d = pd.concat([pd.read_csv(os.path.join(p, f"Database_p{i}.csv"), low_memory=False, encoding="latin-1")
                   for i in (1, 2, 3)], ignore_index=True)
    d["Dataset_name"] = d["Dataset_name"].str.replace("MarÃ©chaux", "Marechaux", regex=False)
    return d


def harmonise_gsti(d: pd.DataFrame, wl: np.ndarray) -> tuple[pd.DataFrame, np.ndarray]:
    wcols = [c for c in d.columns if c.startswith("Wave_")]
    wl_src = np.array([float(c.split("_")[1]) for c in wcols])
    R = d[wcols].to_numpy(dtype=float) / 100.0  # GSTI stores reflectance in percent
    X = _resample(wl_src, R, wl)
    meta = d[["Dataset_name", "SampleID", "Site_name", "Species", "Plant_type", "Spectrometer", "Probe_type",
              "Probe_model", "Spectra_trait_pairing", "Biome_number", "Sun_Shade", "Phenological_stage",
              "Latitude", "Longitude", "LMA", "Nmass", "Narea", "Vcmax25"]].copy()
    meta = meta.rename(columns={"Dataset_name": "dataset", "SampleID": "sample_id", "Species": "species"})
    meta["database"] = "GSTI"
    meta["instrument"] = meta["Spectrometer"].fillna("unknown")
    return meta.reset_index(drop=True), X


# ----------------------------------------------------------------------------- External (EcoSIS)
def load_external(wl: np.ndarray) -> tuple[pd.DataFrame, np.ndarray]:
    metas, Xs = [], []
    # NEON 2017: ASD and PSR measurements of the same leaves
    P = os.path.join(RAW, "ecosis", "fresh-leaf-spectra-to-estimate-lma-over-neon-domains-in-eastern-united-states")
    for inst in ("asd", "psr"):
        s = pd.read_csv(os.path.join(P, f"neon2017_{inst}_spectra.csv"))
        l = pd.read_csv(os.path.join(P, f"neon2017_{inst}_lma.csv"))
        m = pd.read_csv(os.path.join(P, f"neon2017_{inst}_metadata.csv"))
        df = s[["Sample_ID"]].merge(l, on="Sample_ID", how="left").merge(m, on="Sample_ID", how="left")
        wcols = [c for c in s.columns if c != "Sample_ID"]
        X = _resample(np.array(wcols, dtype=float), s[wcols].to_numpy(float), wl)
        meta = pd.DataFrame({"dataset": f"NEON2017_{inst.upper()}", "sample_id": df["Sample_ID"].astype(str),
                             "species": df["USDA Symbol"], "Site_name": df["Domain"], "LMA": df["LMA"],
                             "Nmass": np.nan, "Narea": np.nan, "Vcmax25": np.nan,
                             "instrument": "ASD FieldSpec" if inst == "asd" else "SE PSR+ 3500",
                             "Probe_type": "Leaf clip", "Plant_type": df["Functional_type"]})
        # The two instruments measured the same leaves; IDs differ (L#### vs P####) and their numbering drifts.
        # Pairing key = domain + species + LMA (0.01 g m-2); keys that are not unique within a file are dropped.
        key = df["Domain"].astype(str) + "_" + df["USDA Symbol"].astype(str) + "_" + df["LMA"].round(2).astype(str)
        meta["leaf_key"] = np.where(key.duplicated(keep=False), None, "NEON2017_" + key)
        metas.append(meta); Xs.append(X)
    # BNL 2015 glasshouse, eight crop species
    P = os.path.join(RAW, "ecosis", "leaf-spectra--structural-and-biochemical-leaf-traits-of-eight-crop-species")
    s = pd.read_csv(os.path.join(P, "bnl_2015glasshouse_svc_averaged_interpolated_spectra.csv"))
    t = pd.read_csv(os.path.join(P, "bnl_2015glasshouse_leaf_traits.csv"))
    m = pd.read_csv(os.path.join(P, "bnl_2015glasshouse_metadata.csv"))
    df = s[["sample_id"]].merge(t, on="sample_id", how="left").merge(m, on="sample_id", how="left")
    wcols = [c for c in s.columns if c != "sample_id"]
    X = _resample(np.array(wcols, dtype=float), s[wcols].to_numpy(float) / 100.0, wl)  # percent
    meta = pd.DataFrame({"dataset": "BNL2015_glasshouse", "sample_id": df["sample_id"].astype(str),
                         "species": df["species"], "Site_name": "BNL glasshouse", "LMA": df["LMA_g_m2"],
                         "Nmass": df["N_pc_dry"] * 10.0,  # % -> mg g-1
                         "Narea": df["N_g_m2"], "Vcmax25": np.nan, "instrument": "SVC HR-1024i",
                         "Probe_type": "Leaf clip", "Plant_type": "Agricultural"})
    metas.append(meta); Xs.append(X)
    # Talladega 2018
    P = os.path.join(RAW, "ecosis", "2018-talladega-national-forest--leaf-level-reflectance-spectra-and-foliar-traits")
    s = pd.read_csv(os.path.join(P, "tall_2018_ecosis_spectra.csv"))
    m = pd.read_csv(os.path.join(P, "tall_2018_ecosis_spectra_metadata_v2.csv"))
    df = s[["Sample_ID"]].merge(m, on="Sample_ID", how="left")
    wcols = [c for c in s.columns if c != "Sample_ID"]
    X = _resample(np.array(wcols, dtype=float), s[wcols].to_numpy(float) / 100.0, wl)  # percent
    nm = pd.to_numeric(df["N"], errors="coerce") * 10.0  # % -> mg g-1
    meta = pd.DataFrame({"dataset": "TALL2018", "sample_id": df["Sample_ID"].astype(str),
                         "species": (df["Genus"].astype(str).str.strip() + " " + df["Species"].astype(str)),
                         "Site_name": "TALL", "LMA": pd.to_numeric(df["LMA"], errors="coerce"),
                         "Nmass": nm, "Narea": nm * pd.to_numeric(df["LMA"], errors="coerce") / 1000.0,
                         "Vcmax25": np.nan, "instrument": "unknown (see EcoSIS)", "Probe_type": "Leaf clip",
                         "Plant_type": df["Plant Growth Form"]})
    metas.append(meta); Xs.append(X)
    meta = pd.concat(metas, ignore_index=True)
    meta["database"] = "EcoSIS"
    return meta, np.vstack(Xs)


# ----------------------------------------------------------------------------- QC and eligibility
def qc_mask(X: np.ndarray) -> np.ndarray:
    """Pre-registered spectral QC: complete on grid, physically plausible reflectance."""
    ok = np.isfinite(X).all(1)
    Xs = np.where(np.isfinite(X), X, 0.0)
    ok &= (Xs.min(1) >= 0.0) & (Xs.max(1) <= 1.0)
    return ok


def build_processed(cfg, force: bool = False) -> str:
    """Create data/processed/spectra.npz (+ csv metadata). Returns path."""
    os.makedirs(PROC, exist_ok=True)
    out = os.path.join(PROC, "spectra_10nm.npz")
    if os.path.exists(out) and not force:
        return out
    wl = grid(cfg)
    g_meta, g_X = harmonise_gsti(load_gsti_raw(), wl)
    e_meta, e_X = load_external(wl)
    meta = pd.concat([g_meta, e_meta], ignore_index=True)
    X = np.vstack([g_X, e_X]).astype(np.float32)
    meta["qc_spectra"] = qc_mask(X)
    meta.to_csv(os.path.join(PROC, "metadata.csv"), index=False)
    np.savez_compressed(out, X=X, wl=wl)
    return out


def load_processed(cfg) -> tuple[pd.DataFrame, np.ndarray, np.ndarray]:
    p = build_processed(cfg)
    z = np.load(p)
    meta = pd.read_csv(os.path.join(PROC, "metadata.csv"), low_memory=False)
    return meta, z["X"].astype(float), z["wl"]


def eligible(meta: pd.DataFrame, trait: str, cfg, database: str = "GSTI") -> np.ndarray:
    """Boolean mask of rows eligible for modelling `trait` (pre-registered rules)."""
    el = cfg["eligibility"]
    m = (meta["database"] == database) & meta["qc_spectra"].astype(bool)
    y = pd.to_numeric(meta[trait], errors="coerce")
    m &= y.notna() & (y > el.get("min_value", {}).get(trait, 0.0))
    if database == "GSTI":
        m &= meta["Spectra_trait_pairing"].isin(el["pairing"]) & meta["Probe_type"].isin(el["probes"])
        for ds, traits in el["exclude_datasets_for_traits"].items():
            if trait in traits:
                m &= meta["dataset"] != ds
        counts = meta.loc[m, "dataset"].value_counts()
        m &= meta["dataset"].map(counts).fillna(0) >= el["min_source_n"]
    return m.to_numpy()
