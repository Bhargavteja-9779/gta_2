"""Leave-one-dataset-out transfer + few-shot recalibration experiments (E1, E2, E3, E5, E6, E8)."""
from __future__ import annotations

import time
import zlib
import numpy as np
import pandas as pd

from ..models.base import make_model, pls1_path
from ..models import recalibration as R
from ..preprocessing.spectra import apply as prep_apply


def rng_for(seed: int, target: str, repeat: int) -> np.random.Generator:
    return np.random.default_rng([seed, zlib.crc32(target.encode()), repeat])


def target_only_pls(Xl, yl, Xe, max_comp=10):
    """PLSR fitted on the k labelled target samples only; components by leave-one-out (<= k-2)."""
    k = len(yl)
    A = int(max(1, min(max_comp, k - 2)))
    press = np.zeros(A)
    for i in range(k):
        m = np.arange(k) != i
        xm, ym, B = pls1_path(Xl[m], yl[m], A)
        p = ym + (Xl[i] - xm) @ B
        press[:B.shape[1]] += (p - yl[i]) ** 2
        press[B.shape[1]:] += np.inf
    a = int(np.argmin(press) + 1)
    xm, ym, B = pls1_path(Xl, yl, a)
    return ym + (Xe - xm) @ B[:, min(a, B.shape[1]) - 1]


def _metrics(y, p):
    e = p - y
    yo, po = np.exp(y), np.exp(p)
    return {"rmse_log": float(np.sqrt(np.mean(e ** 2))), "bias_log": float(np.mean(e)),
            "nrmse_pct": float(100 * np.sqrt(np.mean((po - yo) ** 2)) / np.mean(yo))}


def fit_source(model_name, Xs, ys, gs, cfg, seed=0):
    t0 = time.perf_counter()
    m = make_model(model_name, cfg)
    if model_name == "CNN":
        m.seed = seed
        m.nested = True
    m.fit(Xs, ys, gs)
    fit_s = time.perf_counter() - t0
    resid = ys - m.oof_
    comp = R.offset_components(resid, gs)
    centre = float(np.mean(m.oof_))
    acomp = R.affine_components(resid, m.oof_, gs, centre)
    ds_means = pd.Series(resid).groupby(gs).mean()
    return m, comp, acomp, ds_means, fit_s


def run_target(trait, model_name, target, meta, X, cfg, prep="none", fewshot=True, methods=None,
               repeats=None, seed=0, cache=None):
    """Returns (records list, info dict). `meta` rows must be the eligible rows for `trait` (GSTI)."""
    y_all = np.log(meta[trait].to_numpy(float))
    g_all = meta["dataset"].to_numpy()
    Xp = prep_apply(X, prep)
    src = g_all != target
    tgt = ~src
    m, comp, acomp, ds_means, fit_s = fit_source(model_name, Xp[src], y_all[src], g_all[src], cfg, seed)
    Xt, yt = Xp[tgt], y_all[tgt]
    t0 = time.perf_counter(); yhat = m.predict(Xt); pred_s = (time.perf_counter() - t0) / max(len(yt), 1)
    rt = yt - yhat
    info = {"trait": trait, "model": model_name, "target": target, "prep": prep, "seed": seed,
            "n_source": int(src.sum()), "n_target": int(tgt.sum()), "n_source_datasets": int(len(np.unique(g_all[src]))),
            "fit_seconds": fit_s, "predict_seconds_per_sample": pred_s, **{f"comp_{k}": v for k, v in comp.items()},
            "target_offset": float(rt.mean()), "target_within_var": float(rt.var(ddof=1)) if len(rt) > 1 else np.nan,
            "lodo_rmse_log": float(np.sqrt(np.mean(rt ** 2)))}
    info["hyper"] = getattr(m, "ncomp_", getattr(m, "alpha_", getattr(m, "gamma_", None)))
    if cache is not None:
        cache[(trait, model_name, target, prep, seed)] = {"rows": meta.index[tgt].to_numpy(), "resid": rt, "yhat": yhat,
                                                         "comp": comp, "ds_means": ds_means}
    recs = []
    fs = cfg["few_shot"]
    if not fewshot or tgt.sum() < cfg["eligibility"]["min_target_n"]:
        return recs, info
    methods = methods or ["none", "mean_bias", "eb_offset", "slope_bias", "eb_affine", "spiking", "merge", "target_only"]
    rc = cfg["recalibration"]
    can_refit = model_name in ("PLSR", "Ridge")
    n_rep = repeats or fs["repeats"]
    for rep in range(n_rep):
        perm = rng_for(cfg["seed"], target, rep).permutation(len(yt))
        pool, ev = perm[:fs["label_pool"]], perm[fs["label_pool"]:]
        for k in fs["k_grid"]:
            L = pool[:k]
            rl, yl, hl = rt[L], yt[L], yhat[L]
            out = {}
            if "none" in methods:
                out["none"] = yhat[ev]
            if k == 0:
                if "eb_offset" in methods:  # prior mean offset only
                    out["eb_offset"] = yhat[ev] + comp["mu"]
            else:
                if "mean_bias" in methods:
                    out["mean_bias"] = yhat[ev] + R.mean_bias(rl)
                if "eb_offset" in methods:
                    out["eb_offset"] = yhat[ev] + R.eb_offset(rl, comp)
                if "eb_affine" in methods:
                    th = R.eb_affine(hl, rl, acomp)
                    out["eb_affine"] = R.apply_affine(yhat[ev], th, acomp["centre"])
                if "slope_bias" in methods and k >= rc["slope_bias_min_k"]:
                    a, b = R.slope_bias(hl, yl)
                    out["slope_bias"] = a + b * yhat[ev]
                if can_refit and ("spiking" in methods or "merge" in methods):
                    for name, w in (("spiking", rc["spiking_weight"]), ("merge", 1)):
                        if name not in methods:
                            continue
                        Xa = np.vstack([Xp[src]] + [Xt[L]] * w)
                        ya = np.concatenate([y_all[src]] + [yl] * w)
                        mm = make_model(model_name, cfg)
                        for attr in ("ncomp_", "alpha_", "ia_"):
                            if hasattr(m, attr):
                                setattr(mm, attr, getattr(m, attr))
                        out[name] = mm.refit(Xa, ya).predict(Xt[ev])
                if "target_only" in methods and k >= rc["target_only_min_k"]:
                    out["target_only"] = target_only_pls(Xt[L], yl, Xt[ev])
                if "finetune" in methods and model_name == "CNN":
                    out["finetune"] = m.finetune_predict(Xt[L], yl, Xt[ev])
            for meth, p in out.items():
                recs.append({"trait": trait, "model": model_name, "target": target, "prep": prep, "seed": seed,
                             "repeat": rep, "k": k, "method": meth, "n_eval": len(ev), **_metrics(yt[ev], p)})
    return recs, info
