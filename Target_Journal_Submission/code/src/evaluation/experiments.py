"""All experiments (E1-E9). Each writes machine-readable CSV/JSON files into results/."""
from __future__ import annotations

import json
import os
import time
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from ..data import loaders as L
from ..models import recalibration as R
from ..models.base import make_model, pls1_path
from ..preprocessing.spectra import apply as prep_apply
from . import fewshot as F

TRAITS = ["LMA", "Nmass", "Narea", "Vcmax25"]


def _subset(meta, X, trait, cfg, database="GSTI"):
    m = L.eligible(meta, trait, cfg, database)
    return meta[m], X[m]


def _targets(mt, cfg, min_n=None):
    vc = mt["dataset"].value_counts()
    return sorted(vc[vc >= (min_n if min_n is not None else 0)].index)


def _one(trait, model, target, mt, Xm, cfg, prep, fewshot, methods, repeats, seed):
    import threadpoolctl
    with threadpoolctl.threadpool_limits(1):
        cache = {}
        recs, info = F.run_target(trait, model, target, mt, Xm, cfg, prep=prep, fewshot=fewshot, methods=methods,
                                  repeats=repeats, seed=seed, cache=cache)
    c = cache[(trait, model, target, prep, seed)]
    res = pd.DataFrame({"row": c["rows"], "trait": trait, "model": model, "target": target, "prep": prep, "seed": seed,
                        "resid": c["resid"], "yhat": c["yhat"]})
    dsm = c["ds_means"].rename("mean_resid").reset_index().rename(columns={"index": "source"})
    dsm[["trait", "model", "target", "prep", "seed"]] = trait, model, target, prep, seed
    return recs, info, res, dsm


def run_transfer(meta, X, cfg, out, models=("PLSR", "Ridge", "KRR"), traits=TRAITS, prep="none", quick=False,
                 n_jobs=4, tag="main"):
    """E1+E2 (+E8 timings): LODO for every dataset (n>=min_source_n) and few-shot for targets (n>=min_target_n)."""
    recs, infos, resids, dsms = [], [], [], []
    for trait in traits:
        mt, Xm = _subset(meta, X, trait, cfg)
        targets = _targets(mt, cfg)
        if quick:
            targets = targets[:3]
        for model in models:
            if model == "CNN":
                continue
            jobs = [delayed(_one)(trait, model, t, mt, Xm, cfg, prep, True,
                                  None if model != "KRR" else ["none", "mean_bias", "eb_offset", "slope_bias", "eb_affine", "target_only"],
                                  3 if quick else None, 0) for t in targets]
            for r, i, res, d in Parallel(n_jobs=n_jobs)(jobs):
                recs += r; infos.append(i); resids.append(res); dsms.append(d)
            print(f"[{tag}] {trait} {model} done ({len(targets)} targets)", flush=True)
    _save(out, tag, recs, infos, resids, dsms)


def run_cnn(meta, X, cfg, out, traits=TRAITS, fewshot_traits=("LMA", "Nmass", "Narea"), quick=False, tag="cnn"):
    import torch
    torch.set_num_threads(os.cpu_count() or 1)
    recs, infos, resids, dsms = [], [], [], []
    seeds = cfg["models"]["cnn"]["seeds"][:1] if quick else cfg["models"]["cnn"]["seeds"]
    c2 = json.loads(json.dumps(cfg))
    if quick:
        c2["models"]["cnn"]["epochs"] = 5
    for trait in traits:
        mt, Xm = _subset(meta, X, trait, c2)
        targets = _targets(mt, c2)[:2] if quick else _targets(mt, c2)
        for seed in seeds:
            for t in targets:
                n_t = (mt["dataset"] == t).sum()
                do_fs = (trait in fewshot_traits) and seed == seeds[0] and n_t >= c2["eligibility"]["min_target_n"]
                cache = {}
                if do_fs:
                    r, i = F.run_target(trait, "CNN", t, mt, Xm, c2, fewshot=True,
                                        methods=["none", "mean_bias", "eb_offset", "slope_bias", "eb_affine", "finetune"],
                                        repeats=3 if quick else None, seed=seed, cache=cache)
                else:
                    r, i = _cnn_lodo_only(trait, t, mt, Xm, c2, seed, cache)
                recs += r; infos.append(i)
                c = cache[(trait, "CNN", t, "none", seed)]
                resids.append(pd.DataFrame({"row": c["rows"], "trait": trait, "model": "CNN", "target": t, "prep": "none",
                                            "seed": seed, "resid": c["resid"], "yhat": c["yhat"]}))
                if c["ds_means"] is not None:
                    d = c["ds_means"].rename("mean_resid").reset_index().rename(columns={"index": "source"})
                    d[["trait", "model", "target", "prep", "seed"]] = trait, "CNN", t, "none", seed
                    dsms.append(d)
            print(f"[cnn] {trait} seed {seed} done", flush=True)
    _save(out, tag, recs, infos, resids, dsms)


def _cnn_lodo_only(trait, target, mt, Xm, cfg, seed, cache):
    """CNN LODO prediction without nested variance components (RQ1 diagnosis only)."""
    y = np.log(mt[trait].to_numpy(float)); g = mt["dataset"].to_numpy(); src = g != target
    m = make_model("CNN", cfg); m.seed = seed; m.nested = False
    t0 = time.perf_counter(); m.fit(Xm[src], y[src], g[src]); fit_s = time.perf_counter() - t0
    yhat = m.predict(Xm[~src]); rt = y[~src] - yhat
    cache[(trait, "CNN", target, "none", seed)] = {"rows": mt.index[~src].to_numpy(), "resid": rt, "yhat": yhat,
                                                   "comp": None, "ds_means": None}
    info = {"trait": trait, "model": "CNN", "target": target, "prep": "none", "seed": seed, "n_source": int(src.sum()),
            "n_target": int((~src).sum()), "fit_seconds": fit_s, "target_offset": float(rt.mean()),
            "lodo_rmse_log": float(np.sqrt(np.mean(rt ** 2)))}
    return [], info


def _save(out, tag, recs, infos, resids, dsms):
    os.makedirs(out, exist_ok=True)
    pd.DataFrame(recs).to_csv(os.path.join(out, f"fewshot_{tag}.csv.gz"), index=False)
    pd.DataFrame(infos).to_csv(os.path.join(out, f"lodo_info_{tag}.csv"), index=False)
    if resids:
        pd.concat(resids).to_csv(os.path.join(out, f"lodo_residuals_{tag}.csv.gz"), index=False)
    if dsms:
        pd.concat(dsms).to_csv(os.path.join(out, f"source_offsets_{tag}.csv"), index=False)


# ----------------------------------------------------------------------------- within-dataset reference (RQ1)
def run_within(meta, X, cfg, out, traits=TRAITS, quick=False):
    """Within-dataset 5-fold CV with PLSR (n comps by inner 5-fold CV): the 'local model' reference error."""
    from sklearn.model_selection import KFold
    rows = []
    for trait in traits:
        mt, Xm = _subset(meta, X, trait, cfg)
        for t in (_targets(mt, cfg, cfg["eligibility"]["min_target_n"])[:2] if quick else _targets(mt, cfg, cfg["eligibility"]["min_target_n"])):
            idx = np.where(mt["dataset"].to_numpy() == t)[0]
            y = np.log(mt[trait].to_numpy(float))[idx]; Xt = Xm[idx]; pred = np.zeros_like(y)
            for tr, te in KFold(5, shuffle=True, random_state=cfg["seed"]).split(Xt):
                A = min(20, len(tr) - 2); press = np.zeros(A)
                for itr, ite in KFold(5, shuffle=True, random_state=cfg["seed"] + 1).split(tr):
                    xm, ym, B = pls1_path(Xt[tr][itr], y[tr][itr], A)
                    P = ym + (Xt[tr][ite] - xm) @ B
                    press[:P.shape[1]] += ((P - y[tr][ite][:, None]) ** 2).sum(0); press[P.shape[1]:] += np.inf
                a = int(np.argmin(press) + 1)
                xm, ym, B = pls1_path(Xt[tr], y[tr], a)
                pred[te] = ym + (Xt[te] - xm) @ B[:, min(a, B.shape[1]) - 1]
            rows.append({"trait": trait, "target": t, "n": len(y), "within_rmse_log": float(np.sqrt(np.mean((pred - y) ** 2)))})
    pd.DataFrame(rows).to_csv(os.path.join(out, "within_dataset_reference.csv"), index=False)


# ----------------------------------------------------------------------------- external validation (E5) + instrument pairing (E7)
def run_external(meta, X, cfg, out, models=("PLSR", "Ridge"), quick=False):
    ext = meta["database"] == "EcoSIS"
    recs, infos, preds = [], [], []
    for trait in ("LMA", "Nmass", "Narea"):
        mg, Xg = _subset(meta, X, trait, cfg)
        e = ext & meta[trait].notna() & meta["qc_spectra"].astype(bool) & (pd.to_numeric(meta[trait], errors="coerce") > 0)
        me, Xe = meta[e].copy(), X[e]
        if len(me) == 0:
            continue
        # external target units: NEON split by domain; others whole dataset
        me["target_unit"] = np.where(me["dataset"].str.startswith("NEON"), me["dataset"] + "_" + me["Site_name"].astype(str), me["dataset"])
        for model in models:
            m, comp, acomp, ds_means, fit_s = F.fit_source(model, Xg, np.log(mg[trait].to_numpy(float)), mg["dataset"].to_numpy(), cfg)
            yhat_all = m.predict(Xe)
            preds.append(pd.DataFrame({"trait": trait, "model": model, "dataset": me["dataset"].values, "unit": me["target_unit"].values,
                                       "leaf_key": me.get("leaf_key", pd.Series(index=me.index, dtype=object)).values,
                                       "y": np.log(me[trait].to_numpy(float)), "yhat": yhat_all}))
            for unit in sorted(me["target_unit"].unique()):
                u = (me["target_unit"] == unit).to_numpy()
                yt, yh = np.log(me[trait].to_numpy(float))[u], yhat_all[u]; rt = yt - yh
                infos.append({"trait": trait, "model": model, "target": unit, "n_target": int(u.sum()), **{f"comp_{k}": v for k, v in comp.items()},
                              "target_offset": float(rt.mean()), "lodo_rmse_log": float(np.sqrt(np.mean(rt ** 2)))})
                if u.sum() < cfg["eligibility"]["min_target_n"]:
                    continue
                for rep in range(3 if quick else cfg["few_shot"]["repeats"]):
                    perm = F.rng_for(cfg["seed"], unit, rep).permutation(len(yt))
                    pool, ev = perm[:cfg["few_shot"]["label_pool"]], perm[cfg["few_shot"]["label_pool"]:]
                    for k in cfg["few_shot"]["k_grid"]:
                        Lb = pool[:k]; rl = rt[Lb]
                        outp = {"none": yh[ev]}
                        if k > 0:
                            outp["mean_bias"] = yh[ev] + R.mean_bias(rl)
                            outp["eb_offset"] = yh[ev] + R.eb_offset(rl, comp)
                            th = R.eb_affine(yh[Lb], rl, acomp); outp["eb_affine"] = R.apply_affine(yh[ev], th, acomp["centre"])
                            if k >= 3:
                                a, b = R.slope_bias(yh[Lb], yt[Lb]); outp["slope_bias"] = a + b * yh[ev]
                        else:
                            outp["eb_offset"] = yh[ev] + comp["mu"]
                        for meth, p in outp.items():
                            recs.append({"trait": trait, "model": model, "target": unit, "repeat": rep, "k": k, "method": meth,
                                         "n_eval": len(ev), **F._metrics(yt[ev], p)})
        print(f"[external] {trait} done", flush=True)
    pd.DataFrame(recs).to_csv(os.path.join(out, "fewshot_external.csv.gz"), index=False)
    pd.DataFrame(infos).to_csv(os.path.join(out, "lodo_info_external.csv"), index=False)
    P = pd.concat(preds); P.to_csv(os.path.join(out, "external_predictions.csv.gz"), index=False)
    # E7: paired instrument analysis on NEON (same leaves, ASD vs PSR)
    rows = []
    for model in models:
        q = P[(P.trait == "LMA") & (P.model == model) & P.dataset.str.startswith("NEON")].dropna(subset=["leaf_key"])
        a = q[q.dataset == "NEON2017_ASD"].set_index("leaf_key"); p = q[q.dataset == "NEON2017_PSR"].set_index("leaf_key")
        j = a.join(p, lsuffix="_asd", rsuffix="_psr", how="inner")
        j["domain"] = j["unit_asd"].str.split("_").str[-1]
        for dom, g in list(j.groupby("domain")) + [("ALL", j)]:
            ra, rp = g.y_asd - g.yhat_asd, g.y_psr - g.yhat_psr
            rows.append({"model": model, "domain": dom, "n_pairs": len(g), "offset_asd": ra.mean(), "offset_psr": rp.mean(),
                         "instrument_shift_mean": (g.yhat_psr - g.yhat_asd).mean(), "instrument_shift_sd": (g.yhat_psr - g.yhat_asd).std(),
                         "rmse_asd": np.sqrt((ra ** 2).mean()), "rmse_psr": np.sqrt((rp ** 2).mean())})
    pd.DataFrame(rows).to_csv(os.path.join(out, "instrument_pairing.csv"), index=False)


# ----------------------------------------------------------------------------- robustness (E6)
def run_robustness(meta, X, cfg, out, quick=False, n_jobs=4):
    # E6a: preprocessing
    for prep in ("snv", "sg1"):
        run_transfer(meta, X, cfg, out, models=("PLSR",), prep=prep, quick=quick, n_jobs=n_jobs, tag=f"prep_{prep}")
    # E6b: Kennard-Stone vs random selection; E6c: label noise
    rows = []
    rc = cfg
    for trait in TRAITS:
        mt, Xm = _subset(meta, X, trait, cfg)
        targets = _targets(mt, cfg, cfg["eligibility"]["min_target_n"])
        if quick:
            targets = targets[:2]
        for t in targets:
            y = np.log(mt[trait].to_numpy(float)); g = mt["dataset"].to_numpy(); src = g != t
            m, comp, acomp, _, _ = F.fit_source("PLSR", Xm[src], y[src], g[src], cfg)
            Xt, yt = Xm[~src], y[~src]; yh = m.predict(Xt); rt = yt - yh
            for rep in range(3 if quick else cfg["few_shot"]["repeats"]):
                rng = F.rng_for(cfg["seed"] + 7, t, rep)
                perm = rng.permutation(len(yt)); half = len(yt) // 2
                cand, ev = perm[:half], perm[half:]
                ks_order = kennard_stone_order(Xt[cand], 20)
                for k in (3, 5, 10, 20):
                    for sel, Lb in (("random", cand[:k]), ("kennard_stone", cand[ks_order[:k]])):
                        rl = rt[Lb]
                        for meth, b in (("mean_bias", R.mean_bias(rl)), ("eb_offset", R.eb_offset(rl, comp))):
                            rows.append({"exp": "selection", "trait": trait, "target": t, "repeat": rep, "k": k, "selection": sel,
                                         "method": meth, **F._metrics(yt[ev], yh[ev] + b)})
                    # label noise (random selection)
                    noise = rng.normal(0, 0.10, k)
                    rl = rt[cand[:k]] + noise
                    for meth, b in (("mean_bias", R.mean_bias(rl)), ("eb_offset", R.eb_offset(rl, comp))):
                        rows.append({"exp": "label_noise", "trait": trait, "target": t, "repeat": rep, "k": k, "selection": "random",
                                     "method": meth, **F._metrics(yt[ev], yh[ev] + b)})
                    rows.append({"exp": "label_noise", "trait": trait, "target": t, "repeat": rep, "k": k, "selection": "random",
                                 "method": "none", **F._metrics(yt[ev], yh[ev])})
        print(f"[robustness] {trait} done", flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(out, "robustness_selection_noise.csv.gz"), index=False)


def kennard_stone_order(Xc: np.ndarray, kmax: int, n_pc: int = 10) -> np.ndarray:
    Z = Xc - Xc.mean(0)
    U, s, Vt = np.linalg.svd(Z, full_matrices=False)
    S = U[:, :n_pc] * s[:n_pc]
    D = np.sqrt(((S[:, None, :] - S[None, :, :]) ** 2).sum(-1))
    i, j = np.unravel_index(np.argmax(D), D.shape)
    sel = [i, j]
    while len(sel) < min(kmax, len(S)):
        dmin = D[:, sel].min(1); dmin[sel] = -1
        sel.append(int(np.argmax(dmin)))
    return np.array(sel)


# ----------------------------------------------------------------------------- cross-trait EB (E4)
def run_crosstrait(meta, cfg, out, tag="main", model="PLSR", quick=False):
    res = pd.read_csv(os.path.join(out, f"lodo_residuals_{tag}.csv.gz"))
    dsm = pd.read_csv(os.path.join(out, f"source_offsets_{tag}.csv"))
    info = pd.read_csv(os.path.join(out, f"lodo_info_{tag}.csv"))
    res = res[(res.model == model) & (res.prep == "none")]; dsm = dsm[(dsm.model == model) & (dsm.prep == "none")]
    rows = []
    for B in ("Nmass", "Narea", "Vcmax25"):
        for t in sorted(set(res[res.trait == "LMA"].target) & set(res[res.trait == B].target)):
            a = res[(res.trait == "LMA") & (res.target == t)].set_index("row")["resid"]
            b = res[(res.trait == B) & (res.target == t)].set_index("row")["resid"]
            both = a.index.intersection(b.index)
            if len(both) < cfg["eligibility"]["min_target_n"]:
                continue
            ra, rb = a.loc[both].to_numpy(), b.loc[both].to_numpy()
            D = dsm[dsm.target == t].pivot_table(index="source", columns="trait", values="mean_resid")
            if "LMA" not in D or B not in D:
                continue
            s2 = {tr: float(info[(info.trait == tr) & (info.target == t) & (info.model == model) & (info.prep == "none")]["comp_sigma2"].iloc[0])
                  for tr in ("LMA", B)}
            comp = R.mv_offset_components(D[["LMA", B]], s2)
            compB = {k.replace("comp_", ""): v for k, v in info[(info.trait == B) & (info.target == t) & (info.model == model) & (info.prep == "none")].iloc[0].items() if k.startswith("comp_")}
            for rep in range(3 if quick else cfg["few_shot"]["repeats"]):
                perm = F.rng_for(cfg["seed"] + 11, t + B, rep).permutation(len(both))
                pool, ev = perm[:20], perm[20:]
                for k in cfg["few_shot"]["k_grid"]:
                    Lb = pool[:k]
                    preds = {"none": 0.0, "mv_eb_from_LMA": R.mv_eb_offset(ra[Lb], "LMA", B, comp) if k > 0 else float(comp["mu"][B]),
                             "naive_LMA_offset": R.mean_bias(ra[Lb]) if k > 0 else 0.0}
                    if k > 0:
                        preds["eb_offset_own_labels"] = R.eb_offset(rb[Lb], compB)
                    for meth, off in preds.items():
                        e = rb[ev] - off
                        rows.append({"trait": B, "target": t, "repeat": rep, "k": k, "method": meth,
                                     "rmse_log": float(np.sqrt(np.mean(e ** 2))), "corr_TAB": float(comp["T"].loc["LMA", B] / np.sqrt(comp["T"].loc["LMA", "LMA"] * comp["T"].loc[B, B]))})
    pd.DataFrame(rows).to_csv(os.path.join(out, "crosstrait.csv.gz"), index=False)


# ----------------------------------------------------------------------------- E8 adaptation timing
def run_timing(meta, X, cfg, out, trait="LMA", k=10, reps=20, quick=False):
    """Wall-clock cost of adapting a fitted model to a new dataset with k labels, per method (median of reps).
    One representative target (the largest eligible target dataset for `trait`)."""
    import time as _t
    mt, Xm = _subset(meta, X, trait, cfg)
    t = mt.dataset.value_counts().index[0]
    y = np.log(mt[trait].to_numpy(float)); g = mt["dataset"].to_numpy(); src = g != t
    rows = []
    for model in ("PLSR", "Ridge", "CNN"):
        c2 = json.loads(json.dumps(cfg))
        if quick or model == "CNN":
            c2["models"]["cnn"]["epochs"] = 5 if quick else c2["models"]["cnn"]["epochs"]
        m = make_model(model, c2)
        if model == "CNN":
            m.nested = False
            t0 = _t.perf_counter(); m.fit(Xm[src], y[src], g[src]); fit_s = _t.perf_counter() - t0
            comp = {"mu": 0.0, "tau2": 0.05, "sigma2": 0.08}
        else:
            t0 = _t.perf_counter(); m, comp, acomp, _, fit_s = F.fit_source(model, Xm[src], y[src], g[src], c2)
        Xt, yt = Xm[~src], y[~src]; L = np.arange(k); yh = m.predict(Xt); rl = yt[L] - yh[L]
        meths = {"eb_offset": lambda: R.eb_offset(rl, comp), "mean_bias": lambda: R.mean_bias(rl),
                 "slope_bias": lambda: R.slope_bias(yh[L], yt[L])}
        if model in ("PLSR", "Ridge"):
            def _spike(w=c2["recalibration"]["spiking_weight"]):
                mm = make_model(model, c2)
                for a in ("ncomp_", "alpha_", "ia_"):
                    if hasattr(m, a):
                        setattr(mm, a, getattr(m, a))
                return mm.refit(np.vstack([Xm[src]] + [Xt[L]] * w), np.concatenate([y[src]] + [yt[L]] * w))
            meths["spiking_refit"] = _spike
        if model == "CNN":
            meths["finetune_head"] = lambda: m.finetune_predict(Xt[L], yt[L], Xt[:1])
        for name, fn in meths.items():
            n = 3 if name in ("spiking_refit", "finetune_head") else reps
            ts = []
            for _ in range(n):
                t0 = _t.perf_counter(); fn(); ts.append(_t.perf_counter() - t0)
            rows.append({"model": model, "method": name, "k": k, "target": t, "n_source": int(src.sum()),
                         "base_fit_seconds": fit_s, "adapt_seconds_median": float(np.median(ts))})
        print(f"[timing] {model} done", flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(out, "timing_adaptation.csv"), index=False)
