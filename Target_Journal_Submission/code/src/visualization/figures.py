"""Publication figures, generated only from result files. 300 dpi PNG + TIFF, widths 85 mm or 180 mm (Frontiers).
Colour: validated categorical palette (dataviz reference palette, light mode), fixed method->colour mapping, with
marker shapes as secondary encoding; uncorrected baseline in neutral grey."""
from __future__ import annotations

import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

MM = 1 / 25.4
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"
COL = {"eb_offset": "#257de0", "mean_bias": "#f47230", "spiking": "#00b894", "slope_bias": "#f2a600",
       "merge": "#ee7fac", "finetune": "#008a17", "eb_affine": "#6a4ce2", "target_only": "#ec4647", "none": "#8c8c8c",
       "mv_eb_from_LMA": "#257de0", "naive_LMA_offset": "#f47230", "eb_offset_own_labels": "#6a4ce2"}
MRK = {"eb_offset": "o", "mean_bias": "s", "spiking": "^", "slope_bias": "D", "merge": "v", "finetune": "P",
       "eb_affine": "X", "target_only": "*", "none": "", "mv_eb_from_LMA": "o", "naive_LMA_offset": "s", "eb_offset_own_labels": "X"}
LAB = {"eb_offset": "EB-offset (proposed)", "eb_affine": "EB-affine (proposed variant)", "mean_bias": "Mean-bias",
       "slope_bias": "Slope–bias", "spiking": "Extra-weighted spiking (×10)", "merge": "Merge (×1)",
       "target_only": "Target-only PLSR", "finetune": "CNN fine-tuning", "none": "No correction",
       "mv_eb_from_LMA": "Cross-trait EB (LMA labels)", "naive_LMA_offset": "LMA offset copied", "eb_offset_own_labels": "EB-offset (own-trait labels)"}
TLAB = {"LMA": "LMA", "Nmass": "N$_{mass}$", "Narea": "N$_{area}$", "Vcmax25": "V$_{cmax,25}$"}
TRAITS = ["LMA", "Nmass", "Narea", "Vcmax25"]


def _style():
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.edgecolor": TEXT2, "axes.labelcolor": TEXT,
                         "xtick.color": TEXT2, "ytick.color": TEXT2, "axes.spines.top": False, "axes.spines.right": False,
                         "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6, "lines.linewidth": 1.6,
                         "legend.frameon": False, "savefig.dpi": 300, "axes.titlesize": 8.5, "axes.titleweight": "bold"})


def _save(fig, figdir, name):
    fig.savefig(os.path.join(figdir, name + ".png"), bbox_inches="tight", dpi=300)
    fig.savefig(os.path.join(figdir, name + ".tiff"), bbox_inches="tight", dpi=300, pil_kwargs={"compression": "tiff_lzw"})
    plt.close(fig)


def _logrel(ax, lo=0.1, hi=3.0):
    """Log-scaled relative-RMSE axis fitted to the plotted data (no silent clipping of curves)."""
    ys = np.concatenate([l.get_ydata() for l in ax.get_lines() if len(l.get_ydata())] + [np.array([1.0])])
    ys = ys[np.isfinite(ys) & (ys > 0)]
    a, b = max(lo, ys.min() * 0.9), min(hi, ys.max() * 1.1)
    ax.set_yscale("log"); ax.set_ylim(a, b)
    t = [v for v in (0.1, 0.2, 0.3, 0.5, 0.7, 1.0, 1.5, 2.0, 3.0) if a <= v <= b]
    ax.set_yticks(t); ax.set_yticklabels([f"{v:g}" for v in t]); ax.minorticks_off()
    if ys.max() > hi:
        ax.text(0.99, 0.99, f"curves above {hi:g} truncated", transform=ax.transAxes, ha="right", va="top", fontsize=5.5, color="#5c5c5c")


def _panel(ax, i, x=-0.14, y=1.06):
    t = ax.get_title(loc="left")
    if t:  # prefix the panel letter to the left title so letters never collide with titles
        ax.set_title(f"({chr(65 + i)}) {t}", loc="left")
        return
    ax.text(x, y, f"({chr(65 + i)})", transform=ax.transAxes, fontweight="bold", fontsize=9, color=TEXT, ha="right")


# ----------------------------------------------------------------------------- Fig 1 workflow (schematic, no data)
def fig_workflow(figdir):
    fig, ax = plt.subplots(figsize=(180 * MM, 62 * MM)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 34)
    boxes = [(0, 19, 16, 13, "Source datasets\n(GSTI, s = 1…S)\nspectra + traits"),
             (19, 19, 23, 13, "Base model f\nPLSR, ridge, KRR or CNN\nfitted on all sources"),
             (19, 2, 23, 13, "Nested leave-one-\nsource-out residuals\nr$_{si}$ = y$_{si}$ − f$_{−s}$(x$_{si}$)"),
             (45, 2, 23, 13, "REML fit of\nr$_{si}$ = μ + b$_s$ + e$_{si}$\nτ² (between), σ² (within)"),
             (45, 19, 23, 13, "New dataset t\npredict ŷ = f(x)\nlabel k leaves → $\\bar{r}_t$"),
             (71, 19, 29, 13, "EB offset\n$\\hat{b}_t$ = μ + w$_k$($\\bar{r}_t$ − μ)\nw$_k$ = kτ²/(kτ² + σ²)\nŷ$^{*}$ = f(x) + $\\hat{b}_t$"),
             (71, 2, 29, 13, "Planning rule\nE[MSE(k)] = σ² + τ²σ²/(kτ² + σ²)\nk$_{0.9}$ = 9σ²/τ²")]
    for x, y, w, h, t in boxes:
        ax.add_patch(plt.Rectangle((x, y), w, h, fc="#f3f7fd", ec="#257de0", lw=1.0))
        ax.text(x + w / 2, y + h / 2, t, ha="center", va="center", fontsize=6.3, color=TEXT, linespacing=1.35)
    arr = dict(arrowstyle="-|>", color=TEXT2, lw=1)
    for a, b in [((16, 25.5), (19, 25.5)), ((30.5, 19), (30.5, 15)), ((42, 8.5), (45, 8.5)), ((42, 25.5), (45, 25.5)),
                 ((68, 25.5), (71, 25.5)), ((56.5, 15), (56.5, 19)), ((68, 8.5), (71, 8.5)), ((68, 13), (73, 19))]:
        ax.annotate("", b, a, arrowprops=arr)
    _save(fig, figdir, "Figure1_workflow")


# ----------------------------------------------------------------------------- Fig 2 data overview
def fig_data(figdir, meta):
    from ..data import loaders as L  # noqa
    import yaml
    cfg = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "..", "config", "default.yaml")))
    counts = {}
    for t in TRAITS:
        m = L.eligible(meta, t, cfg); counts[t] = meta[m].dataset.value_counts()
    C = pd.DataFrame(counts).fillna(0).astype(int)
    C = C.loc[C.sum(1).sort_values().index]
    fig, axs = plt.subplots(1, 2, figsize=(180 * MM, 95 * MM), gridspec_kw={"width_ratios": [1.15, 1]})
    ax = axs[0]
    g = meta[(meta.database == "GSTI") & meta.dataset.isin(C.index)].groupby("dataset")[["Latitude", "Longitude"]].median()
    e = meta[meta.database == "EcoSIS"]
    ax.scatter(g.Longitude, g.Latitude, s=28, c="#257de0", edgecolor="white", lw=0.8, label="GSTI datasets (training/LODO)", zorder=3)
    ext_ll = {"NEON2017 (7 domains, ASD & PSR)": (-80, 38), "BNL2015 glasshouse": (-72.9, 40.9), "TALL2018": (-87.4, 32.95)}
    for i, (k, (lo, la)) in enumerate(ext_ll.items()):
        ax.scatter(lo, la, s=40, marker="D", c="#f47230", edgecolor="white", lw=0.8, zorder=4, label="External (EcoSIS)" if i == 0 else None)
    ax.set_xlim(-180, 180); ax.set_ylim(-60, 80); ax.set_xlabel("Longitude (°)"); ax.set_ylabel("Latitude (°)")
    ax.set_title("Dataset locations (median per dataset)", loc="left"); ax.legend(loc="lower left", fontsize=6.5)
    _panel(ax, 0)
    ax = axs[1]
    y = np.arange(len(C)); h = 0.2
    for j, t in enumerate(TRAITS):
        ax.barh(y + (j - 1.5) * h, C[t], height=h * 0.9, color=["#257de0", "#f47230", "#00b894", "#6a4ce2"][j], label=TLAB[t])
    ax.set_yticks(y); ax.set_yticklabels([s.replace("_et_al_", " et al. ").replace("_", " ") for s in C.index], fontsize=6)
    ax.set_xscale("log"); ax.set_xlabel("Eligible samples (log scale)"); ax.legend(fontsize=6.5, loc="lower right")
    ax.set_title("Eligible samples per GSTI dataset and trait", loc="left"); ax.grid(axis="y", visible=False)
    _panel(ax, 1)
    fig.tight_layout(); _save(fig, figdir, "Figure2_data")
    C.to_csv(os.path.join(figdir, "Figure2_data_counts.csv"))


# ----------------------------------------------------------------------------- Fig 3 RQ1
def fig_rq1(figdir, tab, res):
    dec = pd.read_csv(os.path.join(tab, "table_rq1_decomposition.csv"))
    d = dec[dec.prep == "none"].groupby(["trait", "model"])[["offset_share", "slope_share", "within_share", "offset_share_ci_lo", "offset_share_ci_hi"]].mean().reset_index()
    models = [m for m in ["PLSR", "Ridge", "KRR", "CNN"] if m in d.model.unique()]
    fig, axs = plt.subplots(1, 2, figsize=(180 * MM, 72 * MM), gridspec_kw={"width_ratios": [1.2, 1]})
    ax = axs[0]; x = 0; ticks = []; lbl = []
    for t in TRAITS:
        for m in models:
            r = d[(d.trait == t) & (d.model == m)]
            if not len(r):
                continue
            r = r.iloc[0]; b = 0
            for part, c in (("offset_share", "#257de0"), ("slope_share", "#6a4ce2"), ("within_share", "#c8c8c8")):
                ax.bar(x, r[part], bottom=b, color=c, width=0.8, edgecolor="white", lw=1); b += r[part]
            ax.errorbar(x, r.offset_share, yerr=[[r.offset_share - r.offset_share_ci_lo], [r.offset_share_ci_hi - r.offset_share]], color=TEXT, lw=0.8, capsize=1.5)
            ticks.append(x); lbl.append(m); x += 1
        x += 0.8
    ax.set_xticks(ticks); ax.set_xticklabels(lbl, rotation=90, fontsize=6.5); ax.set_ylabel("Share of LODO MSE")
    pos = 0
    for t in TRAITS:
        n = len(d[d.trait == t])
        if n:
            ax.text(pos + (n - 1) / 2, 1.03, TLAB[t], ha="center", fontsize=7.5, color=TEXT, transform=ax.get_xaxis_transform())
            pos += n + 0.8
    from matplotlib.patches import Patch
    ax.legend([Patch(color="#257de0"), Patch(color="#6a4ce2"), Patch(color="#c8c8c8")], ["Dataset offset (95% CI)", "Dataset slope", "Within-dataset"],
              ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.22), fontsize=6.5)
    ax.set_ylim(0, 1); ax.grid(axis="x", visible=False); _panel(ax, 0, x=-0.09, y=1.1)
    ax = axs[1]
    w = pd.read_csv(os.path.join(tab, "table_rq1_within_vs_lodo.csv")) if os.path.exists(os.path.join(tab, "table_rq1_within_vs_lodo.csv")) else None
    if w is not None:
        for i, t in enumerate(TRAITS):
            s = w[w.trait == t]
            for j, (col, c, mk) in enumerate((("within_rmse_log", "#00b894", "s"), ("lodo_rmse_after_offset", "#257de0", "o"), ("lodo_rmse_log", "#8c8c8c", "D"))):
                xs = i + (j - 1) * 0.22 + np.random.default_rng(j).uniform(-0.05, 0.05, len(s))
                ax.scatter(xs, s[col], s=12, color=c, marker=mk, edgecolor="white", lw=0.4, zorder=3,
                           label=["Within-dataset CV", "LODO, offset removed", "LODO (transfer)"][j] if i == 0 else None)
                ax.plot([i + (j - 1) * 0.22 - 0.09, i + (j - 1) * 0.22 + 0.09], [s[col].median()] * 2, color=TEXT, lw=1.4)
        ax.set_xticks(range(4)); ax.set_xticklabels([TLAB[t] for t in TRAITS]); ax.set_ylabel("RMSE (natural-log units)")
        ax.set_yscale("log"); ax.legend(fontsize=6, loc="upper center", bbox_to_anchor=(0.5, -0.15), ncol=2); ax.grid(axis="x", visible=False); _panel(ax, 1, x=-0.13, y=1.1)
    fig.tight_layout(); _save(fig, figdir, "Figure3_rq1_decomposition")


# ----------------------------------------------------------------------------- Fig 4 RQ2 curves
def _curves(ax, rel, trait, model, methods, prep="none", title=None, ylabel=True):
    r = rel[(rel.trait == trait) & (rel.model == model) & (rel.prep == prep)]
    for m in methods:
        s = r[r.method == m].sort_values("k")
        if not len(s):
            continue
        if m == "none":
            ax.axhline(1.0, color=COL["none"], lw=1.2, ls="--", label=LAB[m])
            continue
        ax.plot(s.k, s.mean_rel, color=COL[m], marker=MRK[m], ms=3.5, lw=1.5, label=LAB[m], zorder=4 if m == "eb_offset" else 3)
    ax.set_xscale("symlog", linthresh=1); ax.set_xticks([0, 1, 2, 3, 5, 10, 20]); ax.set_xticklabels(["0", "1", "2", "3", "5", "10", "20"])
    ax.set_xlabel("Labelled leaves from the new dataset (k)")
    if ylabel:
        ax.set_ylabel("RMSE relative to no correction")
    ax.set_title(title or f"{TLAB[trait]} ({model}; n={int(r.n_targets.max()) if len(r) else 0} targets)", loc="left")


def fig_rq2(figdir, tab):
    rel = pd.read_csv(os.path.join(tab, "table_rq2_relative.csv"))
    methods = ["none", "eb_offset", "eb_affine", "mean_bias", "slope_bias", "spiking", "merge", "target_only"]
    fig, axs = plt.subplots(2, 2, figsize=(180 * MM, 130 * MM), sharex=True)
    for i, (ax, t) in enumerate(zip(axs.flat, TRAITS)):
        _curves(ax, rel, t, "PLSR", methods, ylabel=i % 2 == 0)
        _logrel(ax); _panel(ax, i)
        if i < 2:
            ax.set_xlabel("")
    h, l = axs[0, 0].get_legend_handles_labels()
    fig.legend(h, l, ncol=4, loc="lower center", bbox_to_anchor=(0.5, -0.04), fontsize=6.5)
    fig.tight_layout(rect=(0, 0.06, 1, 1)); _save(fig, figdir, "Figure4_rq2_fewshot_PLSR")
    # supplementary: other models
    models = [m for m in ["Ridge", "KRR", "CNN"] if m in rel.model.unique()]
    if models:
        fig, axs = plt.subplots(len(models), 4, figsize=(180 * MM, 50 * MM * len(models)), squeeze=False, sharex=True)
        for i, m in enumerate(models):
            for j, t in enumerate(TRAITS):
                ax = axs[i, j]
                r = rel[(rel.trait == t) & (rel.model == m) & (rel.prep == "none")]
                if not len(r):
                    ax.axis("off")
                    ax.text(0.5, 0.5, f"{TLAB[t]} ({m}):\nfew-shot not run\n(pre-specified scope)", ha="center", va="center",
                            transform=ax.transAxes, fontsize=7, color=TEXT2)
                    continue
                _curves(ax, rel, t, m, methods + ["finetune"], ylabel=False,
                        title=f"{TLAB[t]}, {m} ({int(r.n_targets.max())})")
                ax.set_xlabel("k" if i == len(models) - 1 else "")
                if j == 0:
                    ax.set_ylabel("Relative RMSE")
                _logrel(ax)
        h, l = [], []
        for ax in axs.flat:
            for hh, ll in zip(*ax.get_legend_handles_labels()):
                if ll not in l:
                    h.append(hh); l.append(ll)
        fig.legend(h, l, ncol=5, loc="lower center", bbox_to_anchor=(0.5, -0.03), fontsize=6)
        fig.tight_layout(rect=(0, 0.05, 1, 1)); _save(fig, figdir, "FigureS1_fewshot_other_models")


# ----------------------------------------------------------------------------- Fig 5 RQ3 predicted vs observed
def fig_rq3(figdir, res, tab):
    pvo = pd.read_csv(os.path.join(res, "rq3_predicted_vs_observed.csv"))
    p = pvo[(pvo.model == "PLSR") & (pvo.prep == "none")]
    fig, axs = plt.subplots(1, 4, figsize=(180 * MM, 52 * MM), sharey=False)
    for i, (ax, t) in enumerate(zip(axs, TRAITS)):
        s = p[p.trait == t]
        for m in ("none", "mean_bias", "eb_offset"):
            q = s[s.method == m]
            if not len(q):
                continue
            g = q.groupby("k").agg(obs=("observed_mse", lambda x: np.sqrt(np.mean(x))),
                                   pred=("predicted", lambda x: np.sqrt(np.mean(np.asarray(x) ** 2))),
                                   lo=("observed", lambda x: np.percentile(x, 10)), hi=("observed", lambda x: np.percentile(x, 90))).reset_index()
            if m == "eb_offset":
                ax.fill_between(g.k, g.lo, g.hi, color=COL[m], alpha=0.13, lw=0, label="EB-offset: 10–90% of targets")
            ax.plot(g.k, g.obs, color=COL[m], marker=MRK[m] or "o", ms=3, lw=1.5, label=f"{LAB[m]}: observed")
            ax.plot(g.k, g.pred, color=COL[m], ls=":", lw=1.5, label=f"{LAB[m]}: predicted")
        ax.set_xscale("symlog", linthresh=1); ax.set_xticks([0, 1, 5, 20]); ax.set_xticklabels(["0", "1", "5", "20"])
        ax.set_title(TLAB[t], loc="left"); ax.set_xlabel("k");
        if i == 0:
            ax.set_ylabel("RMS error over targets (log units)")
        _panel(ax, i)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, ncol=3, loc="lower center", bbox_to_anchor=(0.5, -0.12), fontsize=6.3)
    fig.tight_layout(rect=(0, 0.08, 1, 1)); _save(fig, figdir, "Figure5_rq3_predicted_vs_observed")


# ----------------------------------------------------------------------------- Fig 6 external + instrument
def fig_external(figdir, tab, res):
    rel = pd.read_csv(os.path.join(tab, "table_external_relative.csv"))
    inst = pd.read_csv(os.path.join(tab, "table_instrument_pairing.csv"))
    fig, axs = plt.subplots(1, 3, figsize=(180 * MM, 60 * MM))
    methods = ["none", "eb_offset", "eb_affine", "mean_bias", "slope_bias"]
    for i, t in enumerate(["LMA", "Narea"]):
        if len(rel[rel.trait == t]):
            _curves(axs[i], rel, t, "PLSR", methods, title=f"External {TLAB[t]} ({int(rel[rel.trait == t].n_targets.max())} target{'s' if rel[rel.trait == t].n_targets.max() > 1 else ''})", ylabel=i == 0)
            _logrel(axs[i])
        _panel(axs[i], i)
    h, l = axs[0].get_legend_handles_labels()
    fig.legend(h, l, ncol=5, loc="lower center", bbox_to_anchor=(0.36, -0.02), fontsize=6)
    ax = axs[2]
    q = inst[(inst.model == "PLSR") & (inst.domain != "ALL")].sort_values("domain")
    x = np.arange(len(q))
    ax.scatter(x - 0.12, q.offset_asd, color="#257de0", marker="o", s=16, label="Offset, ASD spectra", zorder=3)
    ax.scatter(x + 0.12, q.offset_psr, color="#f47230", marker="s", s=16, label="Offset, PSR spectra", zorder=3)
    for xi, a, b in zip(x, q.offset_asd, q.offset_psr):
        ax.plot([xi - 0.12, xi + 0.12], [a, b], color=TEXT2, lw=0.8)
    ax.axhline(0, color=TEXT2, lw=0.8); ax.set_xticks(x); ax.set_xticklabels(q.domain, fontsize=6.5)
    ax.set_ylabel("Mean residual (log units)"); ax.set_title("NEON: same leaves, two spectrometers", loc="left")
    ax.legend(fontsize=6, loc="center left", bbox_to_anchor=(0.0, 0.62)); _panel(ax, 2)
    fig.tight_layout(rect=(0, 0.07, 1, 1)); _save(fig, figdir, "Figure6_external_instrument")


# ----------------------------------------------------------------------------- Fig 7 robustness
def fig_robust(figdir, tab):
    rel = pd.read_csv(os.path.join(tab, "table_rq2_relative.csv"))
    rob = pd.read_csv(os.path.join(tab, "table_robustness_per_dataset.csv"))
    fig, axs = plt.subplots(1, 3, figsize=(180 * MM, 75 * MM))
    ax = axs[0]
    for j, (prep, ls) in enumerate((("none", "-"), ("snv", "--"), ("sg1", ":"))):
        for m in ("eb_offset", "mean_bias"):
            s = rel[(rel.model == "PLSR") & (rel.prep == prep) & (rel.method == m)].groupby("k").mean_rel.mean()
            if len(s):
                ax.plot(s.index, s.values, color=COL[m], ls=ls, marker=MRK[m], ms=2.5, label=f"{LAB[m]}, {prep}")
    ax.axhline(1, color=COL["none"], ls="--", lw=1); ax.set_xscale("symlog", linthresh=1); ax.set_xticks([0, 1, 5, 20]); ax.set_xticklabels(["0", "1", "5", "20"])
    ax.set_title("Preprocessing", loc="left"); ax.set_xlabel("k"); ax.set_ylabel("Relative RMSE"); ax.legend(fontsize=5.5, loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=1)
    _panel(ax, 0)
    ax = axs[1]
    s = rob[rob.exp == "selection"].groupby(["k", "selection", "method"]).rmse_log.mean().reset_index()
    for (sel, m), g in s.groupby(["selection", "method"]):
        ax.plot(g.k, g.rmse_log, color=COL[m], ls="-" if sel == "random" else "--", marker=MRK[m], ms=3, label=f"{LAB[m]}, {sel.replace('_', '–')}")
    ax.set_title("Label selection", loc="left"); ax.set_xlabel("k"); ax.set_ylabel("Mean RMSE (log units)"); ax.legend(fontsize=5.5, loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=1)
    _panel(ax, 1)
    ax = axs[2]
    s = rob[rob.exp == "label_noise"].groupby(["k", "method"]).rmse_log.mean().reset_index()
    for m, g in s.groupby("method"):
        ax.plot(g.k, g.rmse_log, color=COL[m], marker=MRK[m] or "o", ms=3, ls="--" if m == "none" else "-", label=LAB[m])
    ax.set_title("Label noise (SD 0.10)", loc="left"); ax.set_xlabel("k"); ax.legend(fontsize=5.5, loc="upper center", bbox_to_anchor=(0.5, -0.3), ncol=1)
    _panel(ax, 2)
    fig.tight_layout(); _save(fig, figdir, "Figure7_robustness")


# ----------------------------------------------------------------------------- Fig 8 error analysis
def fig_error(figdir, tab, res):
    raw = pd.read_csv(os.path.join(res, "raw_results.csv"))
    info = pd.read_csv(os.path.join(tab, "table_lodo_info.csv"))
    p = raw[(raw.model == "PLSR") & (raw.prep == "none") & (raw.k == 5)]
    a = p[p.method == "eb_offset"].set_index(["trait", "target"]).rmse_log
    b = p[p.method == "none"].set_index(["trait", "target"]).rmse_log
    d = (a - b).rename("delta").reset_index()
    inf = info[(info.model == "PLSR") & (info.prep == "none")].set_index(["trait", "target"])
    d = d.join(inf[["target_offset", "target_within_var", "comp_tau2", "comp_sigma2"]], on=["trait", "target"])
    d.to_csv(os.path.join(tab, "table_error_analysis_k5.csv"), index=False)
    fig, axs = plt.subplots(1, 2, figsize=(180 * MM, 68 * MM))
    ax = axs[0]
    mk = {"LMA": "o", "Nmass": "s", "Narea": "^", "Vcmax25": "D"}; cc = {"LMA": "#257de0", "Nmass": "#f47230", "Narea": "#00b894", "Vcmax25": "#6a4ce2"}
    for t in TRAITS:
        s = d[d.trait == t]
        ax.scatter(s.target_offset.abs(), s.delta, marker=mk[t], color=cc[t], s=18, edgecolor="white", lw=0.5, label=TLAB[t], zorder=3)
    ax.axhline(0, color=TEXT2, lw=0.8); ax.set_xlabel("|True dataset offset| (log units)"); ax.set_ylabel("ΔRMSE, EB-offset − none (k = 5)")
    ax.set_title("Gain grows with offset size", loc="left"); ax.legend(fontsize=6.5); _panel(ax, 0)
    ax = axs[1]
    dp = os.path.join(tab, "table_error_descriptors.csv")
    if os.path.exists(dp):
        de = pd.read_csv(dp)
        for t in TRAITS:
            s_ = de[de.trait == t]
            ax.scatter(s_.spectral_dist, s_.abs_offset, marker=mk[t], color=cc[t], s=18, edgecolor="white", lw=0.5, zorder=3)
        from scipy.stats import spearmanr
        rho, pv = spearmanr(de.spectral_dist, de.abs_offset)
        ax.text(0.03, 0.95, f"Spearman ρ = {rho:.2f} (all traits, n = {len(de)}; exploratory)", transform=ax.transAxes, va="top", fontsize=6.5, color=TEXT)
        ax.set_xlabel("Spectral distance of target from sources (Mahalanobis, 10 PCs)"); ax.set_ylabel("|Dataset offset| (log units)")
        ax.set_title("Offsets are larger for spectrally novel datasets", loc="left"); _panel(ax, 1)
    fig.tight_layout(); _save(fig, figdir, "Figure8_error_analysis")


def fig_crosstrait(figdir, tab):
    p = os.path.join(tab, "table_rq4_crosstrait_per_dataset.csv")
    if not os.path.exists(p):
        return
    ct = pd.read_csv(p)
    fig, axs = plt.subplots(1, 3, figsize=(180 * MM, 55 * MM))
    for i, t in enumerate(["Nmass", "Narea", "Vcmax25"]):
        s = ct[ct.trait == t]
        base = s[s.method == "none"].groupby("target").rmse_log.mean()
        for m in ("mv_eb_from_LMA", "naive_LMA_offset", "eb_offset_own_labels"):
            g = s[s.method == m].copy(); g["rel"] = g.rmse_log / g.target.map(base)
            g = g.groupby("k").rel.mean()
            axs[i].plot(g.index, g.values, color=COL[m], marker=MRK[m], ms=3, label=LAB[m])
        axs[i].axhline(1, color=COL["none"], ls="--", lw=1, label=LAB["none"])
        axs[i].set_xscale("symlog", linthresh=1); axs[i].set_xticks([0, 1, 5, 20]); axs[i].set_xticklabels(["0", "1", "5", "20"])
        axs[i].set_title(f"{TLAB[t]} from LMA labels", loc="left")
        if not len(s):
            axs[i].text(0.5, 0.6, "no eligible target datasets", transform=axs[i].transAxes, ha="center", fontsize=6.5, color=TEXT2)
        axs[i].set_xlabel("k (LMA labels)"); _panel(axs[i], i)
    axs[0].set_ylabel("RMSE relative to no correction"); axs[0].legend(fontsize=5.8, loc="best")
    fig.tight_layout(); _save(fig, figdir, "Figure9_crosstrait")


def make_all(res, tab, figdir, cfg, meta, X, wl):
    _style()
    fig_workflow(figdir)
    fig_data(figdir, meta)
    for f in (lambda: fig_rq1(figdir, tab, res), lambda: fig_rq2(figdir, tab), lambda: fig_rq3(figdir, res, tab),
              lambda: fig_external(figdir, tab, res), lambda: fig_robust(figdir, tab), lambda: fig_error(figdir, tab, res),
              lambda: fig_crosstrait(figdir, tab)):
        try:
            f()
        except FileNotFoundError as e:
            print("figure skipped (missing input):", e)
