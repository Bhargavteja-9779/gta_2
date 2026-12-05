#!/usr/bin/env python
"""Reproduce every result, statistic, table and figure of the study.

    python run_all.py --mode quick   # pipeline check (few targets, 3 repeats, 5-epoch CNN); minutes
    python run_all.py --mode full    # complete study (~5-7 h on a 4-core CPU)

Outputs (relative to the submission root): results/, tables/, figures/, results/experiment_logs/.
"""
from __future__ import annotations

import argparse
import json
import os
import platform
import sys
import time

import numpy as np
import yaml

CODE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(CODE)
sys.path.insert(0, CODE)

from src.data import loaders as L, audit as A  # noqa: E402
from src.evaluation import experiments as E  # noqa: E402


def _versions():
    from importlib.metadata import version
    out = {}
    for p in ("numpy", "pandas", "scipy", "scikit-learn", "torch", "matplotlib", "PyYAML", "joblib", "threadpoolctl"):
        try:
            out[p] = version(p)
        except Exception:
            out[p] = None
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mode", choices=["quick", "full"], default="quick")
    ap.add_argument("--config", default=os.path.join(CODE, "config", "default.yaml"))
    ap.add_argument("--steps", default="all", help="comma list: data,transfer,cnn,within,external,robustness,crosstrait,stats(+sensitivity),figures")
    ap.add_argument("--jobs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--resume", action="store_true", help="skip experiment steps whose output files already exist")
    a = ap.parse_args()
    cfg = yaml.safe_load(open(a.config))
    quick = a.mode == "quick"
    sub = "quick" if quick else ""
    res = os.path.join(ROOT, "results", sub); tab = os.path.join(ROOT, "tables", sub); fig = os.path.join(ROOT, "figures", sub)
    logs = os.path.join(ROOT, "results", "experiment_logs")
    for d in (res, tab, fig, logs):
        os.makedirs(d, exist_ok=True)
    steps = a.steps.split(",") if a.steps != "all" else ["data", "transfer", "cnn", "within", "external", "robustness", "crosstrait", "timing", "stats", "figures"]
    np.random.seed(cfg["seed"])
    import torch
    env = {"python": sys.version, "platform": platform.platform(), "numpy": np.__version__, "torch": torch.__version__,
           "cuda": torch.cuda.is_available(), "mps": bool(getattr(torch.backends, "mps", None) and torch.backends.mps.is_available()),
           "cpu_count": os.cpu_count(), "packages": _versions(), "config": cfg, "mode": a.mode, "steps": steps, "start": time.strftime("%Y-%m-%d %H:%M:%S")}
    t0 = time.time()
    meta, X, wl = L.load_processed(cfg)
    timings = {}

    done_marker = {"transfer": "lodo_info_main.csv", "cnn": "lodo_info_cnn.csv", "within": "within_dataset_reference.csv",
                   "external": "lodo_info_external.csv", "robustness": "robustness_selection_noise.csv.gz",
                   "crosstrait": "crosstrait.csv.gz", "timing": "timing_adaptation.csv"}

    def step(name, fn):
        if a.resume and name in done_marker and os.path.exists(os.path.join(res, done_marker[name])):
            print(f"== step {name} skipped (--resume; output exists)", flush=True)
            return
        if name in steps:
            s = time.time(); fn(); timings[name] = round(time.time() - s, 1)
            print(f"== step {name} finished in {timings[name]} s", flush=True)

    step("data", lambda: A.run_audit(meta, X, res, tab))
    step("transfer", lambda: E.run_transfer(meta, X, cfg, res, quick=quick, n_jobs=a.jobs))
    step("cnn", lambda: E.run_cnn(meta, X, cfg, res, quick=quick))
    step("within", lambda: E.run_within(meta, X, cfg, res, quick=quick))
    step("external", lambda: E.run_external(meta, X, cfg, res, quick=quick))
    step("robustness", lambda: E.run_robustness(meta, X, cfg, res, quick=quick, n_jobs=a.jobs))
    step("crosstrait", lambda: E.run_crosstrait(meta, cfg, res, quick=quick))
    step("timing", lambda: E.run_timing(meta, X, cfg, res, quick=quick))

    def _stats():
        from src.statistics import analysis as S
        S.run_all_stats(res, tab, cfg)
        from src.statistics import descriptors as D
        D.run(meta, X, cfg, res, tab)
        from src.statistics import sensitivity as SE
        SE.run(cfg, res, tab, quick=quick)
    step("stats", _stats)

    def _figs():
        from src.visualization import figures as V
        V.make_all(res, tab, fig, cfg, meta, X, wl)
    step("figures", _figs)
    env["timings_s"] = timings; env["total_s"] = round(time.time() - t0, 1)
    with open(os.path.join(logs, f"run_{a.mode}_{time.strftime('%Y%m%d_%H%M%S')}.json"), "w") as f:
        json.dump(env, f, indent=2)


if __name__ == "__main__":
    main()
