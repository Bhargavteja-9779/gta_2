# Executed by build.py inside the template namespace (S, M, T, audit, ROOT_DIR, np, pd available).
# Every number printed in the manuscript is obtained through these accessors from results/ and tables/.
import os as _os

_c = _os.path.join(ROOT_DIR, "code", "data", "raw", "gsti_database", "COMMIT.txt")
GSTI_COMMIT = open(_c).read().split()[0][:12] if _os.path.exists(_c) else "83a7921f5a79"
TL = {"LMA": "LMA", "Nmass": "N~mass~", "Narea": "N~area~", "Vcmax25": "V~cmax,25~"}
TRAITS = ["LMA", "Nmass", "Narea", "Vcmax25"]


def _one(df, **kw):
    q = df
    for k, v in kw.items():
        q = q[q[k] == v]
    if len(q) == 0:
        raise KeyError(f"no row for {kw}")
    return q


def dec(trait, model, col, prep="none"):
    return float(_one(T["table_rq1_decomposition"], trait=trait, model=model, prep=prep)[col].mean())


def rel(trait, method, k, model="PLSR", prep="none"):
    return float(_one(T["table_rq2_relative"], trait=trait, method=method, k=k, model=model, prep=prep).mean_rel.iloc[0])


def gain(trait, method, k, model="PLSR", prep="none"):
    """Percent reduction of mean RMSE relative to no correction."""
    return 100 * (1 - rel(trait, method, k, model, prep))


def conf(trait, comparison, k):
    return _one(T["table_rq2_confirmatory"], trait=trait, comparison=comparison, k=k).iloc[0]


def expl(trait, comparison, k, model="PLSR", prep="none", table="table_rq2_exploratory"):
    return _one(T[table], trait=trait, comparison=comparison, k=k, model=model, prep=prep).iloc[0]


def cal(trait, method="eb_offset", model="PLSR"):
    return _one(T["table_rq3_calibration"], trait=trait, method=method, model=model, prep="none").iloc[0]


def ss(trait, model="PLSR"):
    return _one(T["table_rq3_sample_size"], trait=trait, model=model).iloc[0]


def dsum(trait):
    return _one(T["table_data_summary"], trait=trait).iloc[0]


def p_fmt(p):
    return "< 0.001" if p < 0.001 else f"= {p:.3f}"


def ci(row, scale=1.0, nd=3):
    return f"{row.median_diff * scale:.{nd}f} [95% CI {row.ci95_lo * scale:.{nd}f}, {row.ci95_hi * scale:.{nd}f}]"


SCALARS = {
    "GSTI_COMMIT": GSTI_COMMIT,
    "N_GSTI_DATASETS": str(int(T["table_lodo_info"].query("model == 'PLSR'").target.nunique()))
    if "table_lodo_info" in T else "NA",
    "N_NEAR_DUP": str(audit["near_duplicate_rows_rms_lt_0.001"]),
    "NEON_PAIRS": f"{audit['neon_shared_ids']:,}",
}


HAS_CNN = "CNN" in set(T["table_rq1_decomposition"].model)


def ext_rel(method, k, trait="LMA", model="PLSR"):
    return float(_one(T["table_external_relative"], trait=trait, method=method, k=k, model=model, prep="none").mean_rel.iloc[0])


def extt(trait, comparison, k, model="PLSR"):
    return _one(T["table_external_tests"], trait=trait, comparison=comparison, k=k, model=model, prep="none").iloc[0]


def ext_lodo(trait, model="PLSR"):
    return _one(T["table_external_lodo"], trait=trait, model=model)


def inst(domain, col, model="PLSR"):
    return float(_one(T["table_instrument_pairing"], domain=domain, model=model)[col].iloc[0])


def inst_all(col, model="PLSR"):
    q = T["table_instrument_pairing"]; q = q[(q.model == model) & (q.domain != "ALL")]
    return q[col]


def ctt(trait, comparison, k):
    return _one(T["table_rq4_crosstrait_tests"], trait=trait, comparison=comparison, k=k).iloc[0]


def robt(exp, trait, k, comparison, method="eb_offset"):
    return _one(T["table_robustness_tests"], exp=exp, trait=trait, k=k, comparison=comparison, method=method).iloc[0]


def desct(trait, descriptor):
    return _one(T["table_error_descriptor_tests"], trait=trait, descriptor=descriptor).iloc[0]


def wvl(trait, col, stat="median"):
    q = T["table_rq1_within_vs_lodo"]; q = q[q.trait == trait][col]
    return float(getattr(q, stat)())


def timing(model, method, col="adapt_seconds_median"):
    return float(_one(T["table_timing_adaptation"], model=model, method=method)[col].iloc[0])


def fitsec(model, col="50%"):
    return float(_one(T["table_compute_fit_seconds"], model=model)[col].iloc[0])


def n_sig(table_rows, alpha=0.05, col="p_holm"):
    return int(sum(r[col] < alpha for r in table_rows))


def f0(x):
    return f"{x:.0f}"


def ct_corr(trait):
    q = T["table_rq4_crosstrait_per_dataset"]
    return float(q[q.trait == trait].groupby("target").corr_TAB.first().median())


_FN = {"min": min, "max": max}


def dec_rng(col, models=("PLSR",), fn="min"):
    return _FN[fn](dec(t, m, col) for t in TRAITS for m in models)


def rel_rng(method, k, fn="min", model="PLSR"):
    return _FN[fn](rel(t, method, k, model) for t in TRAITS)


SCALARS["N_EXT_TARGETS"] = str(len(ext_lodo("LMA"))) if "table_external_lodo" in T else "NA"


def _cnn_ft_sentence():
    if not HAS_CNN:
        return ""
    r = lambda t, m, k: rel(t, m, k, "CNN")
    ft3 = ["LMA", "Nmass", "Narea"]
    worse5 = sum(r(t, "finetune", 5) > r(t, "eb_offset", 5) for t in ft3)
    better20 = sum(r(t, "finetune", 20) < r(t, "eb_offset", 20) for t in ft3)
    return (f"For the CNN (few-shot runs for LMA, N~mass~ and N~area~), fine-tuning the dense head on the k labelled leaves "
            f"was less accurate than EB-offset at k = 5 for {worse5} of 3 traits (LMA: mean relative RMSE "
            f"{r('LMA', 'finetune', 5):.2f} vs {r('LMA', 'eb_offset', 5):.2f}; with one leaf it increased the LMA error, "
            f"×{r('LMA', 'finetune', 1):.2f}), but more accurate at k = 20 for {better20} of 3 traits "
            f"(LMA {r('LMA', 'finetune', 20):.2f} vs {r('LMA', 'eb_offset', 20):.2f}; N~mass~ {r('Nmass', 'finetune', 20):.2f} vs "
            f"{r('Nmass', 'eb_offset', 20):.2f}; N~area~ {r('Narea', 'finetune', 20):.2f} vs {r('Narea', 'eb_offset', 20):.2f}).")


CNN_FT_SENTENCE = _cnn_ft_sentence()


def best_method(trait, k, methods=("eb_offset", "eb_affine", "spiking", "target_only", "mean_bias"), model="PLSR"):
    q = T["table_rq2_relative"]
    q = q[(q.trait == trait) & (q.k == k) & (q.model == model) & (q.prep == "none") & q.method.isin(methods)]
    return q.sort_values("mean_rel").method.iloc[0]


def ratio_rng(fn="min"):
    return _FN[fn](wvl(t, "ratio_lodo_within") for t in TRAITS)


def gain_rng(method, k, fn="min", model="PLSR"):
    return _FN[fn](gain(t, method, k, model) for t in TRAITS)


def cal_rng(method="eb_offset", model="PLSR"):
    """Largest absolute relative difference (RMS observed vs predicted) across traits."""
    return max(abs(cal(t, method, model).rms_mean_rel_diff) for t in TRAITS)


CMP_LABEL = {"eb_offset vs none": "EB-offset vs no correction", "eb_offset vs mean_bias": "EB-offset vs mean bias",
             "eb_offset vs spiking": "EB-offset vs spiking (×10)"}


def tab_rows(name, **kw):
    q = T[name]
    for k, v in kw.items():
        q = q[q[k].isin(v) if isinstance(v, (list, tuple)) else q[k] == v]
    return [r for _, r in q.iterrows()]


def ss_rows():
    q = T["table_rq3_sample_size"].groupby(["trait", "model"], as_index=False)[["tau2", "sigma2", "k_50pct", "k_80pct", "k_90pct"]].mean()
    order = {m: i for i, m in enumerate(["PLSR", "Ridge", "KRR", "CNN"])}
    q = q.assign(_t=q.trait.map({t: i for i, t in enumerate(TRAITS)}), _m=q.model.map(order)).sort_values(["_t", "_m"])
    return [r for _, r in q.iterrows()]


def g3(x):
    return f"{x:.3g}" if abs(x) < 100 else f"{x:,.0f}"


def nrange(a, b):
    a, b = int(a), int(b)
    return f"{a:,}" if a == b else f"{a:,}–{b:,}"


def ext_label(s):
    import re as _re
    m = _re.match(r"(\w+) \(external: (\w+)\)", s)
    return f"{TL[m.group(1)]} (external: {m.group(2).replace('_', ' ')})" if m else TL.get(s, s)


HAS_SENS = "table_sens_holm_all" in T


def sens(name, **kw):
    return _one(T["table_sens_" + name], **kw).iloc[0]


def sens_holm_sig(alpha=0.05):
    q = T["table_sens_holm_all"]
    return q[q.p_holm_all16 < alpha]


def mu0_rel(set_, trait, k, method="eb_offset_mu0"):
    return float(_one(T["table_sens_mu0_relative"], set=set_, trait=trait, k=k, method=method).rel.iloc[0])


def own_sigma(trait, col):
    return float(_one(T["table_sens_rq3_own_sigma"], trait=trait)[col].iloc[0])


def own_sigma_rng(col, fn="min"):
    return _FN[fn](own_sigma(t, col) for t in TRAITS)


def mu0_maxdiff():
    q = T["table_sens_mu0_relative"]; q = q[(q.set == "GSTI") & (q.k > 0)]
    p = q.pivot_table(index=["trait", "k"], columns="method", values="rel")
    return float((p.eb_offset_mu0 - p.eb_offset_replay).abs().max())


def extreme_shift_pp(traits=("LMA", "Vcmax25")):
    q = T["table_sens_extreme_decomposition"]; q = q[q.trait.isin(traits)]
    return float(100 * (q.offset_share_all - q.offset_share_excl).abs().max())


def sso(trait, col, model="PLSR"):
    """Variance components re-estimated from each target's sources only (the ones the EB correction used): median etc."""
    return float(_one(T["table_rq3_sample_size_source"], trait=trait, model=model)[col].iloc[0])


def sso_rows():
    q = T["table_rq3_sample_size_source"]
    order = {m: i for i, m in enumerate(["PLSR", "Ridge", "KRR", "CNN"])}
    q = q.assign(_t=q.trait.map({t: i for i, t in enumerate(TRAITS)}), _m=q.model.map(order)).sort_values(["_t", "_m"])
    lib = T["table_rq3_sample_size"].groupby(["trait", "model"]).k_80pct.mean()
    return [(r, float(lib.get((r.trait, r.model), float("nan")))) for _, r in q.iterrows()]


FAILED = []


def ok(cond):
    if not bool(cond):
        FAILED.append(len(FAILED) + 1)
        return "✘"
    return "✔"


def eb_max_rel():
    q = T["table_rq2_relative"]; q = q[(q.model == "PLSR") & (q.prep == "none") & (q.method == "eb_offset")]
    return float(q.mean_rel.max())


def conf_all_neg(comparison, k):
    return all(conf(t, comparison, k).median_diff < 0 for t in TRAITS)


def conf_min_p(comparison, k):
    return min(conf(t, comparison, k).p_holm for t in TRAITS)


def affine_best_3_10():
    allm = ("eb_offset", "eb_affine", "mean_bias", "slope_bias", "spiking", "merge", "target_only")
    return all(best_method(t, k, allm) == "eb_affine" for t in TRAITS for k in (3, 5, 8, 10))


def ks_summary():
    q = T["table_robustness_tests"]; q = q[(q.exp == "selection") & (q.k == 5) & (q.method == "eb_offset")]
    return "; ".join(f"{TL[r.trait]} {int(r.wins_A)}/{int(r.n_datasets)}" for _, r in q.iterrows())


def ks_no_better():
    q = T["table_robustness_tests"]; q = q[(q.exp == "selection") & (q.comparison == "KS vs random")]
    return bool(((q.median_diff >= 0) | (q.p_wilcoxon > 0.05)).all())
