"""Post-hoc sensitivity analyses added in response to the internal review rounds (REVIEW/). All are labelled
post hoc in the manuscript and in docs/preregistration.md (deviation log). Nothing here changes a pre-specified analysis.

  S-a  Holm correction across all 16 confirmatory tests (instead of within trait).
  S-b  Leave out the most extreme target per trait (largest |offset|): decomposition shares and confirmatory tests.
  S-c  Zero-mean prior (mu = 0) for EB, replayed exactly on the saved LODO / external residuals with the same random
       draws as the main experiment (the replay of the original EB-offset is checked against the stored results).
  S-d  RQ3 with each target's own within-dataset variance in the expected-error formula (oracle upper bound for the
       benefit of estimating sigma^2 from the target's own labelled leaves).
"""
import os

import numpy as np
import pandas as pd

from src.evaluation import fewshot as F
from src.models import recalibration as R
from src.statistics import analysis as A


def _holm(p):
    p = np.asarray(p, float); o = np.argsort(p); m = len(p); adj = np.empty(m); run = 0.0
    for i, j in enumerate(o):
        run = max(run, min(1.0, (m - i) * p[j])); adj[j] = run
    return adj


def holm_all(tab):
    c = pd.read_csv(os.path.join(tab, "table_rq2_confirmatory.csv"))
    c["p_holm_all16"] = _holm(c.p_wilcoxon.to_numpy())
    return c[["trait", "comparison", "k", "n_datasets", "p_wilcoxon", "p_holm", "p_holm_all16"]]


def _replay(resid, comp, cfg, key, ks=None):
    """Re-draw the labelled leaves exactly as in the main experiment and evaluate EB variants on the evaluation set."""
    fs = cfg["few_shot"]; ks = ks or fs["k_grid"]; rows = []
    for rep in range(fs["repeats"]):
        perm = F.rng_for(cfg["seed"], key, rep).permutation(len(resid))
        pool, ev = perm[:fs["label_pool"]], perm[fs["label_pool"]:]
        for k in ks:
            rl = resid[pool[:k]]
            c0 = dict(comp, mu=0.0)
            for name, b in (("none", 0.0), ("eb_offset_replay", R.eb_offset(rl, comp)), ("eb_offset_mu0", R.eb_offset(rl, c0)),
                            ("mean_bias_replay", R.mean_bias(rl) if k else np.nan)):
                if np.isnan(b):
                    continue
                e = resid[ev] - b
                rows.append({"repeat": rep, "k": k, "method": name, "rmse_log": float(np.sqrt(np.mean(e ** 2)))})
    return pd.DataFrame(rows)


def mu0_gsti(res, cfg, model="PLSR"):
    info = pd.read_csv(os.path.join(res, "lodo_info_main.csv"))
    rs = pd.read_csv(os.path.join(res, "lodo_residuals_main.csv.gz"))
    out = []
    for _, r in info[(info.model == model) & (info.prep == "none") & (info.n_target >= cfg["eligibility"]["min_target_n"])].iterrows():
        g = rs[(rs.trait == r.trait) & (rs.model == model) & (rs.target == r.target) & (rs.prep == "none")]
        comp = {"mu": r.comp_mu, "tau2": r.comp_tau2, "sigma2": r.comp_sigma2}
        d = _replay(g.resid.to_numpy(), comp, cfg, r.target)
        out.append(d.assign(trait=r.trait, model=model, target=r.target, set="GSTI"))
    return pd.concat(out)


def mu0_external(res, cfg, model="PLSR"):
    info = pd.read_csv(os.path.join(res, "lodo_info_external.csv"))
    P = pd.read_csv(os.path.join(res, "external_predictions.csv.gz"))
    out = []
    for _, r in info[(info.model == model) & (info.n_target >= cfg["eligibility"]["min_target_n"])].iterrows():
        g = P[(P.trait == r.trait) & (P.model == model) & (P.unit == r.target)]
        comp = {"mu": r.comp_mu, "tau2": r.comp_tau2, "sigma2": r.comp_sigma2}
        d = _replay((g.y - g.yhat).to_numpy(), comp, cfg, r.target)
        out.append(d.assign(trait=r.trait, model=model, target=r.target, set="external"))
    return pd.concat(out)


def _check_replay(rep, stored):
    """Max absolute difference between replayed and stored per-target mean RMSE of EB-offset and none."""
    a = rep[rep.method.isin(["eb_offset_replay", "none"])].replace({"eb_offset_replay": "eb_offset"}) \
        .groupby(["trait", "target", "k", "method"]).rmse_log.mean()
    b = stored[stored.method.isin(["eb_offset", "none"]) & (stored.model == "PLSR")]
    if "prep" in b:
        b = b[b.prep == "none"]
    b = b.groupby(["trait", "target", "k", "method"]).rmse_log.mean()
    j = a.to_frame("a").join(b.to_frame("b"), how="inner")
    return float((j.a - j.b).abs().max()), len(j)


def mu0_summary(rep):
    pdd = rep.groupby(["set", "trait", "target", "k", "method"], as_index=False).rmse_log.mean()
    base = pdd[pdd.method == "none"].set_index(["set", "trait", "target", "k"]).rmse_log
    pdd = pdd.join(base.rename("none_rmse"), on=["set", "trait", "target", "k"])
    pdd["rel"] = pdd.rmse_log / pdd.none_rmse
    rel = pdd.groupby(["set", "trait", "k", "method"], as_index=False).rel.mean()
    rows = []
    for (st, trait, k), sub in pdd.groupby(["set", "trait", "k"]):
        a = sub[sub.method == "eb_offset_mu0"].set_index("target").rmse_log
        b = sub[sub.method == "eb_offset_replay"].set_index("target").rmse_log
        j = a.to_frame("a").join(b.to_frame("b"), how="inner")
        if len(j) >= 3 and k > 0:
            rows.append({"set": st, "trait": trait, "k": int(k), "comparison": "eb_mu0 vs eb_offset", **A.paired_test(j.a, j.b)})
    return rel, pd.DataFrame(rows)


def exclude_extreme(res, tab):
    info = pd.read_csv(os.path.join(res, "lodo_info_main.csv"))
    info = info[(info.model == "PLSR") & (info.prep == "none")]
    drop = info.loc[info.groupby("trait").target_offset.apply(lambda s: s.abs().idxmax())][["trait", "target", "target_offset"]]
    rs = pd.read_csv(os.path.join(res, "lodo_residuals_main.csv.gz"))
    rs = rs[(rs.model == "PLSR") & (rs.prep == "none")]
    keep = ~rs.set_index(["trait", "target"]).index.isin(list(map(tuple, drop[["trait", "target"]].to_numpy())))
    dec_all = A.decomposition(rs)[["trait", "offset_share", "slope_share", "offset_share_unweighted"]]
    dec_ex = A.decomposition(rs[keep])[["trait", "offset_share", "slope_share", "offset_share_unweighted"]]
    dec = dec_all.merge(dec_ex, on="trait", suffixes=("_all", "_excl"))
    fs = pd.read_csv(os.path.join(res, "fewshot_main.csv.gz"))
    fs = fs[(fs.model == "PLSR") & (fs.prep == "none")]
    fs = fs[~fs.set_index(["trait", "target"]).index.isin(list(map(tuple, drop[["trait", "target"]].to_numpy())))]
    conf = A.confirmatory(A.per_dataset(fs))
    return drop, dec, conf


def rq3_own_sigma(res):
    info = pd.read_csv(os.path.join(res, "lodo_info_main.csv"))
    pvo = pd.read_csv(os.path.join(res, "rq3_predicted_vs_observed.csv"))
    pvo = pvo[(pvo.model == "PLSR") & (pvo.prep == "none") & (pvo.method == "eb_offset")]
    info = info[(info.model == "PLSR") & (info.prep == "none")].set_index(["trait", "target"])
    rows = []
    for _, q in pvo.iterrows():
        r = info.loc[(q.trait, q.target)]
        t2, s2p, s2t = r.comp_tau2, r.comp_sigma2, r.target_within_var
        k = q.k; w = k * t2 / (k * t2 + s2p) if k > 0 else 0.0
        # EB weight uses the pooled sigma^2 (as in the experiment); the target's own scatter enters the error
        mse = s2t + (1 - w) ** 2 * t2 + (w ** 2 * s2t / k if k > 0 else 0.0)
        rows.append({**q.to_dict(), "predicted_own_sigma": float(np.sqrt(mse))})
    d = pd.DataFrame(rows)
    out = []
    for trait, g in d.groupby("trait"):
        r0 = g.observed / g.predicted; r1 = g.observed / g.predicted_own_sigma
        out.append({"trait": trait, "n_targets": g.target.nunique(),
                    "ratio_p10_pooled": float(r0.quantile(.1)), "ratio_p90_pooled": float(r0.quantile(.9)),
                    "ratio_p10_own": float(r1.quantile(.1)), "ratio_p90_own": float(r1.quantile(.9)),
                    "median_abs_log_ratio_pooled": float(np.median(np.abs(np.log(r0)))),
                    "median_abs_log_ratio_own": float(np.median(np.abs(np.log(r1))))})
    return pd.DataFrame(out)


def _safe(name, fn):
    """Run one sensitivity analysis; skip (with a message) if its inputs are empty, e.g. in quick mode."""
    try:
        fn()
    except (pd.errors.EmptyDataError, KeyError, ValueError, IndexError) as e:
        print(f"[sensitivity] {name} skipped: {type(e).__name__}: {e}", flush=True)


def run(cfg, res, tab, quick=False):
    if quick:  # quick mode uses 3 repeats per target
        cfg = {**cfg, "few_shot": {**cfg["few_shot"], "repeats": 3}}
    _safe("holm_all", lambda: holm_all(tab).to_csv(os.path.join(tab, "table_sens_holm_all.csv"), index=False))

    def _extreme():
        drop, dec, conf = exclude_extreme(res, tab)
        drop.to_csv(os.path.join(tab, "table_sens_excluded_targets.csv"), index=False)
        dec.to_csv(os.path.join(tab, "table_sens_extreme_decomposition.csv"), index=False)
        conf.to_csv(os.path.join(tab, "table_sens_extreme_confirmatory.csv"), index=False)
    _safe("exclude_extreme", _extreme)

    def _mu0():
        g = mu0_gsti(res, cfg); x = mu0_external(res, cfg)
        chk_g = _check_replay(g, pd.read_csv(os.path.join(res, "fewshot_main.csv.gz")))
        chk_x = _check_replay(x, pd.read_csv(os.path.join(res, "fewshot_external.csv.gz")))
        rel, tests = mu0_summary(pd.concat([g, x]))
        rel.to_csv(os.path.join(tab, "table_sens_mu0_relative.csv"), index=False)
        tests.to_csv(os.path.join(tab, "table_sens_mu0_tests.csv"), index=False)
        pd.DataFrame([{"set": "GSTI", "max_abs_diff": chk_g[0], "n_cells": chk_g[1]},
                      {"set": "external", "max_abs_diff": chk_x[0], "n_cells": chk_x[1]}]).to_csv(
            os.path.join(tab, "table_sens_replay_check.csv"), index=False)
        print(f"[sensitivity] replay check (max |diff| in mean RMSE): GSTI {chk_g[0]:.2e} over {chk_g[1]} cells; "
              f"external {chk_x[0]:.2e} over {chk_x[1]} cells", flush=True)
    _safe("mu0", _mu0)
    _safe("rq3_own_sigma", lambda: rq3_own_sigma(res).to_csv(os.path.join(tab, "table_sens_rq3_own_sigma.csv"), index=False))
