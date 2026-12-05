"""Statistical analysis of all experiments. Writes results/statistics.json, results/metrics.json,
results/raw_results.csv and tables/*.csv. All numbers in the manuscript come from these files."""
from __future__ import annotations

import json
import os
import numpy as np
import pandas as pd
from scipy import stats

from ..models import recalibration as R

PRIMARY = [("none", 5), ("mean_bias", 1), ("mean_bias", 3), ("spiking", 10)]
TRAITS = ["LMA", "Nmass", "Narea", "Vcmax25"]


def _read(res, name):
    p = os.path.join(res, name)
    if not os.path.exists(p):
        return None
    try:
        d = pd.read_csv(p, low_memory=False)
    except pd.errors.EmptyDataError:
        return None
    return d if len(d) else None


# ----------------------------------------------------------------------------- generic helpers
def holm(p):
    p = np.asarray(p, float); m = len(p); order = np.argsort(p); adj = np.empty(m); run = 0.0
    for i, j in enumerate(order):
        run = max(run, (m - i) * p[j]); adj[j] = min(run, 1.0)
    return adj


def rank_biserial(d):
    d = np.asarray(d, float); d = d[d != 0]
    if len(d) == 0:
        return 0.0
    r = stats.rankdata(np.abs(d))
    return float((r[d > 0].sum() - r[d < 0].sum()) / r.sum())


def boot_ci_median(d, n=10000, seed=0):
    d = np.asarray(d, float); rng = np.random.default_rng(seed)
    b = np.median(rng.choice(d, (n, len(d)), replace=True), 1)
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def boot_ci_mean(d, n=10000, seed=0):
    d = np.asarray(d, float); rng = np.random.default_rng(seed)
    b = rng.choice(d, (n, len(d)), replace=True).mean(1)
    return float(np.percentile(b, 2.5)), float(np.percentile(b, 97.5))


def paired_test(a, b, seed=0):
    """a, b: per-dataset RMSE of method A and comparator B (aligned). d = A - B (negative favours A)."""
    d = np.asarray(a) - np.asarray(b)
    try:
        p = float(stats.wilcoxon(d, alternative="two-sided", zero_method="wilcox").pvalue)
    except ValueError:
        p = np.nan
    lo, hi = boot_ci_median(d, seed=seed)
    return {"n_datasets": int(len(d)), "median_diff": float(np.median(d)), "ci95_lo": lo, "ci95_hi": hi,
            "mean_diff": float(np.mean(d)), "rank_biserial": rank_biserial(d), "wins_A": int((d < 0).sum()),
            "p_wilcoxon": p}


# ----------------------------------------------------------------------------- RQ1 decomposition
def decomposition(resid: pd.DataFrame, meta_rows=None) -> pd.DataFrame:
    """Share of LODO MSE due to (i) dataset offset, (ii) dataset-specific slope on prediction, (iii) remainder."""
    out = []
    for (trait, model, prep, seed), g in resid.groupby(["trait", "model", "prep", "seed"]):
        tot = (g.resid ** 2).sum()
        off = 0.0; slope = 0.0; per = []
        for t, h in g.groupby("target"):
            b = h.resid.mean(); off += len(h) * b ** 2
            e = h.resid - b; sl_t = 0.0
            if len(h) >= 5:
                z = h.yhat - h.yhat.mean()
                beta = (z * e).sum() / max((z ** 2).sum(), 1e-12)
                sl_t = ((beta * z) ** 2).sum(); slope += sl_t
            mse_t = (h.resid ** 2).sum()
            per.append((t, len(h), b, len(h) * b ** 2 / mse_t, sl_t / mse_t))
        P = pd.DataFrame(per, columns=["target", "n", "offset", "off_share_t", "slope_share_t"])
        comp = R.offset_components(g.resid.to_numpy(), g.target.to_numpy())
        # dataset-bootstrap CI for the offset share
        rng = np.random.default_rng(0); tg = g.groupby("target")
        stats_t = pd.DataFrame({"sse": tg.resid.apply(lambda s: (s ** 2).sum()), "off": tg.resid.apply(lambda s: len(s) * s.mean() ** 2)})
        bs = []
        for _ in range(2000):
            idx = rng.integers(0, len(stats_t), len(stats_t)); s = stats_t.iloc[idx]
            bs.append(s.off.sum() / s.sse.sum())
        out.append({"trait": trait, "model": model, "prep": prep, "seed": seed, "n_datasets": g.target.nunique(), "n": len(g),
                    "lodo_rmse_log": float(np.sqrt(tot / len(g))), "offset_share": off / tot, "offset_share_ci_lo": float(np.percentile(bs, 2.5)),
                    "offset_share_ci_hi": float(np.percentile(bs, 97.5)), "slope_share": slope / tot, "within_share": 1 - off / tot - slope / tot,
                    "rmse_after_offset_removal": float(np.sqrt((tot - off) / len(g))), "tau2_reml": comp["tau2"], "sigma2_reml": comp["sigma2"],
                    "mu_reml": comp["mu"], "icc": comp["tau2"] / (comp["tau2"] + comp["sigma2"]),
                    "median_abs_offset": float(P.offset.abs().median()),
                    "offset_share_unweighted": float(P.off_share_t.mean()), "offset_share_median_target": float(P.off_share_t.median()),
                    "slope_share_unweighted": float(P.slope_share_t.mean()), "max_abs_offset": float(P.offset.abs().max())})
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------- RQ2 few-shot
def per_dataset(fs: pd.DataFrame) -> pd.DataFrame:
    keys = [c for c in ["trait", "model", "prep", "seed", "target", "k", "method"] if c in fs.columns]
    return fs.groupby(keys, as_index=False).agg(rmse_log=("rmse_log", "mean"), mse_log=("rmse_log", lambda x: float(np.mean(np.asarray(x) ** 2))), bias_log=("bias_log", "mean"),
                                                 nrmse_pct=("nrmse_pct", "mean"), n_eval=("n_eval", "first"))


def confirmatory(pd_: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for trait in TRAITS:
        sub = pd_[(pd_.trait == trait) & (pd_.model == "PLSR") & (pd_.prep == "none")]
        res = []
        for comp, k in PRIMARY:
            a = sub[(sub.k == k) & (sub.method == "eb_offset")].set_index("target").rmse_log
            b = sub[(sub.k == k) & (sub.method == comp)].set_index("target").rmse_log
            j = a.to_frame("a").join(b.to_frame("b"), how="inner").dropna()
            if len(j) < 3:
                continue
            res.append({"trait": trait, "comparison": f"eb_offset vs {comp}", "k": k, **paired_test(j.a, j.b)})
        if res:
            adj = holm([r["p_wilcoxon"] for r in res])
            for r, pa in zip(res, adj):
                r["p_holm"] = float(pa)
            rows += res
    return pd.DataFrame(rows)


def exploratory(pd_: pd.DataFrame, ref="eb_offset") -> pd.DataFrame:
    rows = []
    for (trait, model, prep), sub in pd_.groupby(["trait", "model", "prep"]):
        for k in sorted(sub.k.unique()):
            a = sub[(sub.k == k) & (sub.method == ref)].set_index("target").rmse_log
            for comp in sorted(sub.method.unique()):
                if comp == ref:
                    continue
                b = sub[(sub.k == k) & (sub.method == comp)].set_index("target").rmse_log
                j = a.to_frame("a").join(b.to_frame("b"), how="inner").dropna()
                if len(j) < 3:
                    continue
                rows.append({"trait": trait, "model": model, "prep": prep, "k": int(k), "comparison": f"{ref} vs {comp}", **paired_test(j.a, j.b)})
    return pd.DataFrame(rows)


def relative_table(pd_: pd.DataFrame) -> pd.DataFrame:
    """Mean over targets of RMSE(method,k)/RMSE(none) and the mean RMSE itself."""
    base = pd_[pd_.method == "none"].groupby([c for c in ["trait", "model", "prep", "seed", "target"] if c in pd_.columns]).rmse_log.first().rename("none")
    keys = [c for c in ["trait", "model", "prep", "seed", "target"] if c in pd_.columns]
    j = pd_.join(base, on=keys)
    j["rel"] = j.rmse_log / j["none"]
    return j.groupby([c for c in ["trait", "model", "prep", "k", "method"] if c in j.columns], as_index=False).agg(
        mean_rmse=("rmse_log", "mean"), mean_rel=("rel", "mean"), n_targets=("target", "nunique"))


# ----------------------------------------------------------------------------- RQ3 predicted vs observed
def predicted_vs_observed(pd_: pd.DataFrame, info: pd.DataFrame) -> pd.DataFrame:
    rows = []
    sub = pd_[(pd_.method.isin(["eb_offset", "mean_bias", "none"]))]
    for _, r in info.dropna(subset=["comp_tau2"]).iterrows():
        s = sub[(sub.trait == r.trait) & (sub.model == r.model) & (sub.target == r.target) & (sub.prep == r.prep)]
        for _, q in s.iterrows():
            meth = {"eb_offset": "eb", "mean_bias": "mean", "none": "none"}[q.method]
            if meth == "mean" and q.k == 0:
                continue
            pred = float(R.expected_rmse(q.k, r.comp_tau2, r.comp_sigma2, r.comp_mu, meth))
            rows.append({"trait": r.trait, "model": r.model, "prep": r.prep, "target": r.target, "k": q.k, "method": q.method,
                         "observed": q.rmse_log, "observed_mse": q.mse_log, "predicted": pred,
                         "target_within_sd": float(np.sqrt(r.target_within_var)), "pooled_sigma": float(np.sqrt(r.comp_sigma2))})
    return pd.DataFrame(rows)


def calib_summary(pvo: pd.DataFrame) -> pd.DataFrame:
    """RQ3. The formula predicts the expected MSE over the population of new datasets, so the observed counterpart is
    the root of the mean MSE over targets and repeats ('rms' curve). Also reported: mean of per-target RMSE (what a
    typical user sees; lower than the rms by Jensen's inequality), the share of the per-target discrepancy explained
    by heterogeneity of within-dataset scatter (target_within_sd vs pooled sigma), and the 10-90% range of the
    per-target observed/predicted ratio."""
    out = []
    for (trait, model, prep, method), g in pvo.groupby(["trait", "model", "prep", "method"]):
        agg = g.groupby("k").agg(obs_rms=("observed_mse", lambda x: float(np.sqrt(np.mean(x)))),
                                 pred_rms=("predicted", lambda x: float(np.sqrt(np.mean(np.asarray(x) ** 2)))),
                                 obs_mean=("observed", "mean"), pred_mean=("predicted", "mean"))
        ratio = g.observed / g.predicted
        rho = stats.spearmanr(g.groupby("target").target_within_sd.first(), (g.observed / g.predicted).groupby(g.target).mean()).correlation \
            if g.target.nunique() > 3 else np.nan
        out.append({"trait": trait, "model": model, "prep": prep, "method": method, "n_targets": g.target.nunique(),
                    "rms_mean_abs_diff": float((agg.obs_rms - agg.pred_rms).abs().mean()),
                    "rms_mean_rel_diff": float(((agg.obs_rms - agg.pred_rms) / agg.pred_rms).mean()),
                    "meanrmse_mean_rel_diff": float(((agg.obs_mean - agg.pred_mean) / agg.pred_mean).mean()),
                    "target_ratio_p10": float(np.percentile(ratio, 10)), "target_ratio_p90": float(np.percentile(ratio, 90)),
                    "spearman_ratio_vs_within_sd": float(rho)})
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------- error analysis (E9)
def error_analysis(info: pd.DataFrame, meta: pd.DataFrame | None) -> pd.DataFrame:
    return info


def run_all_stats(res: str, tab: str, cfg: dict) -> None:
    S: dict = {}
    # ---------------- RQ1
    resid = pd.concat([d for d in [_read(res, "lodo_residuals_main.csv.gz"), _read(res, "lodo_residuals_cnn.csv.gz")] if d is not None])
    dec = decomposition(resid)
    dec.to_csv(os.path.join(tab, "table_rq1_decomposition.csv"), index=False)
    within = _read(res, "within_dataset_reference.csv")
    info = pd.concat([d for d in [_read(res, "lodo_info_main.csv"), _read(res, "lodo_info_cnn.csv")] if d is not None])
    info.to_csv(os.path.join(tab, "table_lodo_info.csv"), index=False)
    if within is not None:
        lodo = resid[(resid.model == "PLSR") & (resid.prep == "none")].groupby(["trait", "target"]).resid.apply(lambda s: float(np.sqrt((s ** 2).mean()))).rename("lodo_rmse_log")
        offs = resid[(resid.model == "PLSR") & (resid.prep == "none")].groupby(["trait", "target"]).resid.apply(lambda s: float(np.sqrt(((s - s.mean()) ** 2).mean()))).rename("lodo_rmse_after_offset")
        w = within.join(lodo, on=["trait", "target"]).join(offs, on=["trait", "target"])
        w["ratio_lodo_within"] = w.lodo_rmse_log / w.within_rmse_log
        w.to_csv(os.path.join(tab, "table_rq1_within_vs_lodo.csv"), index=False)
        S["rq1_within_vs_lodo"] = w.groupby("trait")[["within_rmse_log", "lodo_rmse_log", "lodo_rmse_after_offset", "ratio_lodo_within"]].median().to_dict("index")
    S["rq1_decomposition"] = dec.groupby(["trait", "model"])[["offset_share", "slope_share", "within_share", "lodo_rmse_log", "icc", "tau2_reml", "sigma2_reml"]].mean().reset_index().to_dict("records")
    # ---------------- RQ2
    fs = pd.concat([d for d in [_read(res, "fewshot_main.csv.gz"), _read(res, "fewshot_cnn.csv.gz"),
                                _read(res, "fewshot_prep_snv.csv.gz"), _read(res, "fewshot_prep_sg1.csv.gz")] if d is not None and len(d)])
    pdd = per_dataset(fs)
    pdd.to_csv(os.path.join(res, "raw_results.csv"), index=False)
    conf = confirmatory(pdd); conf.to_csv(os.path.join(tab, "table_rq2_confirmatory.csv"), index=False)
    expl = exploratory(pdd); expl.to_csv(os.path.join(tab, "table_rq2_exploratory.csv"), index=False)
    rel = relative_table(pdd); rel.to_csv(os.path.join(tab, "table_rq2_relative.csv"), index=False)
    S["rq2_confirmatory"] = conf.to_dict("records")
    # ---------------- RQ3
    info_fs = info[info.model != "CNN"].copy()
    for extra in ("lodo_info_prep_snv.csv", "lodo_info_prep_sg1.csv"):
        d = _read(res, extra)
        if d is not None:
            info_fs = pd.concat([info_fs, d])
    cnn_info = _read(res, "lodo_info_cnn.csv")
    if cnn_info is not None and "comp_tau2" in cnn_info:
        info_fs = pd.concat([info_fs, cnn_info.dropna(subset=["comp_tau2"])])
    pvo = predicted_vs_observed(pdd, info_fs); pvo.to_csv(os.path.join(res, "rq3_predicted_vs_observed.csv"), index=False)
    cal = calib_summary(pvo); cal.to_csv(os.path.join(tab, "table_rq3_calibration.csv"), index=False)
    S["rq3_calibration"] = cal.to_dict("records")
    # sample-size rule from full-GSTI components (LODO over ALL eligible datasets, PLSR)
    kreq = []
    for _, r in dec[(dec.prep == "none")].iterrows():
        kreq.append({"trait": r.trait, "model": r.model, "seed": r.seed, "tau2": r.tau2_reml, "sigma2": r.sigma2_reml,
                     "k_50pct": R.k_required(r.tau2_reml, r.sigma2_reml, 0.5), "k_80pct": R.k_required(r.tau2_reml, r.sigma2_reml, 0.8),
                     "k_90pct": R.k_required(r.tau2_reml, r.sigma2_reml, 0.9)})
    kq = pd.DataFrame(kreq); kq.to_csv(os.path.join(tab, "table_rq3_sample_size.csv"), index=False)
    # components actually used by the EB correction: re-estimated from each target's sources only (median, range over targets)
    src_c = info_fs[(info_fs.prep == "none") & (info_fs.n_target >= cfg["eligibility"]["min_target_n"])].dropna(subset=["comp_tau2"]).copy()
    src_c["ratio"] = src_c.comp_sigma2 / src_c.comp_tau2
    for f, nm in ((0.5, "k_50pct"), (0.8, "k_80pct"), (0.9, "k_90pct")):
        src_c[nm] = src_c.ratio * f / (1 - f)
    agg = src_c.groupby(["trait", "model"]).agg(n_targets=("target", "nunique"), tau2_median=("comp_tau2", "median"), tau2_min=("comp_tau2", "min"),
                                                tau2_max=("comp_tau2", "max"), sigma2_median=("comp_sigma2", "median"),
                                                ratio_median=("ratio", "median"), ratio_min=("ratio", "min"), ratio_max=("ratio", "max"),
                                                k_50pct=("k_50pct", "median"), k_80pct=("k_80pct", "median"), k_90pct=("k_90pct", "median"),
                                                k_80pct_min=("k_80pct", "min"), k_80pct_max=("k_80pct", "max")).reset_index()
    agg.to_csv(os.path.join(tab, "table_rq3_sample_size_source.csv"), index=False)
    S["rq3_sample_size_source"] = agg.to_dict("records")
    S["rq3_sample_size"] = kq.to_dict("records")
    # ---------------- RQ4
    ct = _read(res, "crosstrait.csv.gz")
    if ct is not None and len(ct):
        ctd = ct.groupby(["trait", "target", "k", "method"], as_index=False).agg(rmse_log=("rmse_log", "mean"), corr_TAB=("corr_TAB", "first"))
        ctd.to_csv(os.path.join(tab, "table_rq4_crosstrait_per_dataset.csv"), index=False)
        rows = []
        for trait, sub in ctd.groupby("trait"):
            for k in (1, 3, 5, 10, 20):
                a = sub[(sub.k == k) & (sub.method == "mv_eb_from_LMA")].set_index("target").rmse_log
                for comp in ("none", "naive_LMA_offset", "eb_offset_own_labels"):
                    b = sub[(sub.k == k) & (sub.method == comp)].set_index("target").rmse_log
                    j = a.to_frame("a").join(b.to_frame("b"), how="inner")
                    if len(j) >= 3:
                        rows.append({"trait": trait, "k": k, "comparison": f"mv_eb_from_LMA vs {comp}", **paired_test(j.a, j.b)})
        c4 = pd.DataFrame(rows); c4.to_csv(os.path.join(tab, "table_rq4_crosstrait_tests.csv"), index=False)
        S["rq4"] = c4.to_dict("records")
        S["rq4_corr_TAB"] = ctd.groupby(["trait", "target"]).corr_TAB.first().groupby("trait").describe()[["count", "mean", "min", "max"]].to_dict("index")
    # ---------------- RQ5 external, instruments, robustness
    ext = _read(res, "fewshot_external.csv.gz")
    if ext is not None and len(ext):
        ext["prep"] = "none"
        epd = per_dataset(ext); epd.to_csv(os.path.join(tab, "table_external_per_target.csv"), index=False)
        erel = relative_table(epd); erel.to_csv(os.path.join(tab, "table_external_relative.csv"), index=False)
        ex = exploratory(epd); ex.to_csv(os.path.join(tab, "table_external_tests.csv"), index=False)
        S["external_tests_k5"] = ex[ex.k == 5].to_dict("records")
        einfo = _read(res, "lodo_info_external.csv"); einfo.to_csv(os.path.join(tab, "table_external_lodo.csv"), index=False)
        eresid = _read(res, "external_predictions.csv.gz")
        eresid["resid"] = eresid.y - eresid.yhat
        rows = []
        for (trait, model), g in eresid.groupby(["trait", "model"]):
            tot = (g.resid ** 2).sum(); off = g.groupby("unit").resid.apply(lambda s: len(s) * s.mean() ** 2).sum()
            rows.append({"trait": trait, "model": model, "n_units": g.unit.nunique(), "n": len(g), "rmse_log": float(np.sqrt(tot / len(g))),
                         "offset_share": float(off / tot)})
        S["external_decomposition"] = rows
        pd.DataFrame(rows).to_csv(os.path.join(tab, "table_external_decomposition.csv"), index=False)
    inst = _read(res, "instrument_pairing.csv")
    if inst is not None:
        inst.to_csv(os.path.join(tab, "table_instrument_pairing.csv"), index=False)
        S["instrument_pairing"] = inst.to_dict("records")
    rob = _read(res, "robustness_selection_noise.csv.gz")
    if rob is not None and len(rob):
        rpd = rob.groupby(["exp", "trait", "target", "k", "selection", "method"], as_index=False).rmse_log.mean()
        rpd.to_csv(os.path.join(tab, "table_robustness_per_dataset.csv"), index=False)
        rows = []
        for (trait, k, meth), g in rpd[rpd.exp == "selection"].groupby(["trait", "k", "method"]):
            a = g[g.selection == "kennard_stone"].set_index("target").rmse_log; b = g[g.selection == "random"].set_index("target").rmse_log
            j = a.to_frame("a").join(b.to_frame("b"), how="inner")
            if len(j) >= 3:
                rows.append({"exp": "selection", "trait": trait, "k": k, "method": meth, "comparison": "KS vs random", **paired_test(j.a, j.b)})
        for (trait, k), g in rpd[rpd.exp == "label_noise"].groupby(["trait", "k"]):
            a = g[g.method == "eb_offset"].set_index("target").rmse_log
            for comp in ("mean_bias", "none"):
                b = g[g.method == comp].set_index("target").rmse_log
                j = a.to_frame("a").join(b.to_frame("b"), how="inner")
                if len(j) >= 3:
                    rows.append({"exp": "label_noise", "trait": trait, "k": k, "method": "eb_offset", "comparison": f"eb_offset vs {comp}", **paired_test(j.a, j.b)})
        rt = pd.DataFrame(rows); rt.to_csv(os.path.join(tab, "table_robustness_tests.csv"), index=False)
        S["robustness"] = rt.to_dict("records")
    # ---------------- E8 computational
    tad = _read(res, "timing_adaptation.csv")
    if tad is not None:
        tad.to_csv(os.path.join(tab, "table_timing_adaptation.csv"), index=False)
        S["timing_adaptation"] = tad.to_dict("records")
    tim = info.groupby("model").fit_seconds.describe()[["count", "mean", "50%", "max"]]
    tim.to_csv(os.path.join(tab, "table_compute_fit_seconds.csv"))
    S["compute_fit_seconds"] = tim.to_dict("index")
    # ---------------- headline metrics
    M = {}
    for trait in TRAITS:
        r = rel[(rel.trait == trait) & (rel.model == "PLSR") & (rel.prep == "none")]
        M[trait] = {f"{m}_k{k}": float(r[(r.method == m) & (r.k == k)].mean_rel.iloc[0]) for m in ("eb_offset", "mean_bias", "spiking", "slope_bias", "eb_affine", "merge", "target_only")
                    for k in (1, 3, 5, 10, 20) if len(r[(r.method == m) & (r.k == k)])}
        M[trait]["none_mean_rmse"] = float(r[(r.method == "none") & (r.k == 0)].mean_rmse.iloc[0]) if len(r[(r.method == "none") & (r.k == 0)]) else None
    with open(os.path.join(res, "metrics.json"), "w") as f:
        json.dump(M, f, indent=2, default=float)
    with open(os.path.join(res, "statistics.json"), "w") as f:
        json.dump(S, f, indent=2, default=lambda o: o.item() if hasattr(o, "item") else str(o))
