"""E9 error analysis (exploratory): which dataset descriptors go with large transfer offsets?

For each (trait, held-out target) under PLSR LODO we compute:
  range_shift_z   |mean log y_target - mean log y_sources| / SD(log y_sources). Uses target labels: diagnostic only.
  spectral_dist   Mahalanobis distance of the target's mean spectrum from the sources' mean, in the space of the first
                  10 principal components of the source spectra (scaled by component SD).
  shared_instrument  whether the target's spectrometer model occurs in at least one source dataset.
  plant_type      Agricultural vs Wild (GSTI field).
These are related to |offset| (Spearman for continuous; Mann-Whitney for binary). All tests are exploratory.
"""
from __future__ import annotations

import json
import os

import numpy as np
import pandas as pd
from scipy import stats

from ..data import loaders as L


def _norm_instrument(s):
    """GSTI artefact: Croft_2021 carries a per-sample string 'Spectral Evolution PSR+ 35xx'; map to the model name."""
    s = s.astype(str)
    return s.where(~s.str.startswith("Spectral Evolution PSR+"), "SE PSR+ 3500")


def target_descriptors(meta, X, cfg, info):
    meta = meta.copy(); meta["Spectrometer"] = _norm_instrument(meta["Spectrometer"])
    rows = []
    p = info[(info.model == "PLSR") & (info.prep == "none")]
    for trait in p.trait.unique():
        m = L.eligible(meta, trait, cfg)
        mt, Xm = meta[m], X[m]
        y = np.log(mt[trait].to_numpy(float)); g = mt.dataset.to_numpy()
        for t in p[p.trait == trait].target:
            src = g != t
            if src.all():
                continue
            Xs = Xm[src]; mu = Xs.mean(0)
            U, s, Vt = np.linalg.svd(Xs - mu, full_matrices=False)
            sd = s[:10] / np.sqrt(len(Xs) - 1)
            z = (Xm[~src].mean(0) - mu) @ Vt[:10].T / sd
            inst_t = set(mt.loc[~src, "Spectrometer"].astype(str))
            r = p[(p.trait == trait) & (p.target == t)].iloc[0]
            rows.append({"trait": trait, "target": t, "n_target": int((~src).sum()),
                         "offset": float(r.target_offset), "abs_offset": abs(float(r.target_offset)),
                         "lodo_rmse_log": float(r.lodo_rmse_log),
                         "range_shift_z": float(abs(y[~src].mean() - y[src].mean()) / y[src].std()),
                         "spectral_dist": float(np.sqrt((z ** 2).sum())),
                         "shared_instrument": bool(inst_t & set(mt.loc[src, "Spectrometer"].astype(str))),
                         "plant_type": str(mt.loc[~src, "Plant_type"].mode().iloc[0])})
    return pd.DataFrame(rows)


def descriptor_tests(d):
    out = []
    for trait, s in list(d.groupby("trait")) + [("all", d)]:
        for col in ("range_shift_z", "spectral_dist"):
            if len(s) >= 5:
                rho, pv = stats.spearmanr(s[col], s.abs_offset)
                out.append({"trait": trait, "descriptor": col, "test": "spearman", "n": len(s), "stat": rho, "p": pv})
        for col, a, b in (("shared_instrument", True, False), ("plant_type", "Agricultural", "Wild")):
            x, w = s[s[col] == a].abs_offset, s[s[col] == b].abs_offset
            if len(x) >= 2 and len(w) >= 2:
                u, pv = stats.mannwhitneyu(x, w, alternative="two-sided")
                out.append({"trait": trait, "descriptor": col, "test": f"mannwhitney ({a} vs {b}); stat = median diff",
                            "n": len(s), "stat": float(x.median() - w.median()), "p": pv})
    return pd.DataFrame(out)


def data_summary(meta, cfg):
    m2 = meta.copy(); m2["Spectrometer"] = _norm_instrument(m2["Spectrometer"].fillna(m2["instrument"]))
    rows = []
    for trait in ("LMA", "Nmass", "Narea", "Vcmax25"):
        s = m2[L.eligible(m2, trait, cfg)]; vc = s.dataset.value_counts()
        rows.append({"trait": trait, "n_samples": len(s), "n_datasets": len(vc),
                     "n_targets": int((vc >= cfg["eligibility"]["min_target_n"]).sum()),
                     "n_species": s.species.nunique(), "n_spectrometers": s.Spectrometer.nunique(),
                     "min": float(s[trait].min()), "median": float(s[trait].median()), "max": float(s[trait].max()),
                     "dataset_n_min": int(vc.min()), "dataset_n_max": int(vc.max())})
    ext = m2[m2.database == "EcoSIS"]
    for d, g in ext.groupby("dataset"):
        for trait in ("LMA", "Nmass", "Narea"):
            n = int(g[trait].notna().sum())
            if n:
                rows.append({"trait": f"{trait} (external: {d})", "n_samples": n, "n_datasets": 1, "n_targets": None,
                             "n_species": g.loc[g[trait].notna(), "species"].nunique(), "n_spectrometers": g.Spectrometer.nunique(),
                             "min": float(g[trait].min()), "median": float(g[trait].median()), "max": float(g[trait].max()),
                             "dataset_n_min": n, "dataset_n_max": n})
    return pd.DataFrame(rows)


def run(meta, X, cfg, res, tab):
    data_summary(meta, cfg).to_csv(os.path.join(tab, "table_data_summary.csv"), index=False)
    p = os.path.join(tab, "table_lodo_info.csv")
    if not os.path.exists(p):
        return
    d = target_descriptors(meta, X, cfg, pd.read_csv(p))
    d.to_csv(os.path.join(tab, "table_error_descriptors.csv"), index=False)
    t = descriptor_tests(d); t.to_csv(os.path.join(tab, "table_error_descriptor_tests.csv"), index=False)
    sp = os.path.join(res, "statistics.json")
    S = json.load(open(sp)) if os.path.exists(sp) else {}
    S["error_descriptors_exploratory"] = t.to_dict("records")
    json.dump(S, open(sp, "w"), indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
