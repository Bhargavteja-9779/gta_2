import os
import sys

import numpy as np
import pytest
import yaml

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.data import loaders as L  # noqa: E402
from src.preprocessing.spectra import snv, sg_derivative  # noqa: E402
from src.evaluation.experiments import kennard_stone_order  # noqa: E402

CFG = yaml.safe_load(open(os.path.join(os.path.dirname(__file__), "..", "config", "default.yaml")))
HAVE_DATA = os.path.exists(os.path.join(L.PROC, "spectra_10nm.npz"))


@pytest.mark.skipif(not HAVE_DATA, reason="processed data not built")
def test_processed_data_ranges_and_eligibility():
    meta, X, wl = L.load_processed(CFG)
    assert X.shape[1] == len(wl) == 201
    ok = meta.qc_spectra.astype(bool).to_numpy()
    assert np.nanmax(X[ok]) <= 1.0 and np.nanmin(X[ok]) >= 0.0
    for t in ("Nmass", "Narea"):
        m = L.eligible(meta, t, CFG)
        assert "Coast_et_al_2019" not in set(meta[m].dataset)
    m = L.eligible(meta, "LMA", CFG)
    assert set(meta[m].database) == {"GSTI"}
    vc = meta[m].dataset.value_counts()
    assert vc.min() >= CFG["eligibility"]["min_source_n"]


@pytest.mark.skipif(not HAVE_DATA, reason="processed data not built")
def test_no_cross_dataset_duplicates():
    import pandas as pd
    from src.data.audit import near_duplicates
    meta, X, wl = L.load_processed(CFG)
    d = near_duplicates(meta, X, meta.qc_spectra.astype(bool).to_numpy())
    assert (d.dataset_a == d.dataset_b).all()


def test_preprocessing_shapes():
    X = np.random.default_rng(0).uniform(0, 0.6, (5, 201))
    assert np.allclose(snv(X).mean(1), 0, atol=1e-12)
    assert sg_derivative(X).shape == X.shape


def test_kennard_stone_unique():
    X = np.random.default_rng(0).normal(size=(40, 20))
    o = kennard_stone_order(X, 20)
    assert len(set(o)) == 20
