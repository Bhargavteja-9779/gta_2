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


def run(meta, X, cfg, res, tab):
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
