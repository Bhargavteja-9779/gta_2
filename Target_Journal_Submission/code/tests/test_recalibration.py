import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from src.models import recalibration as R  # noqa: E402
from src.models.base import pls1_path, PLSR, Ridge, KRR  # noqa: E402


def test_reml_recovers_components():
    rng = np.random.default_rng(1)
    est = []
    for _ in range(100):
        G = 14; n = rng.integers(15, 300, G); b = rng.normal(0.05, 0.27, G)
        g = np.repeat(np.arange(G), n); r = b[g] + rng.normal(0, 0.29, len(g))
        c = R.offset_components(r, g); est.append((c["tau2"], c["sigma2"]))
    e = np.mean(est, 0)
    assert abs(e[0] - 0.27 ** 2) < 0.012
    assert abs(e[1] - 0.29 ** 2) < 0.002


def test_reml_boundary_zero_tau():
    rng = np.random.default_rng(2)
    g = np.repeat(np.arange(10), 50); r = rng.normal(0, 0.3, len(g))
    assert R.offset_components(r, g)["tau2"] < 0.003


def test_eb_limits():
    comp = {"mu": 0.1, "tau2": 0.0, "sigma2": 0.09}
    assert R.eb_offset(np.array([1.0, 2.0]), comp) == pytest.approx(0.1)          # tau2=0 -> prior mean
    comp = {"mu": 0.1, "tau2": 1e9, "sigma2": 0.09}
    assert R.eb_offset(np.array([1.0, 2.0]), comp) == pytest.approx(1.5, rel=1e-6)  # tau2 huge -> sample mean
    assert R.eb_offset(np.array([]), comp) == pytest.approx(0.1)                   # k=0 -> prior mean


def test_expected_rmse_and_k_required():
    k = np.arange(0, 50)
    e = R.expected_rmse(k, 0.05, 0.1)
    assert np.all(np.diff(e) <= 1e-12)
    assert e[0] == pytest.approx(np.sqrt(0.15))
    kr = R.k_required(0.05, 0.1, 0.9)
    post = 0.05 * 0.1 / (kr * 0.05 + 0.1)
    assert post == pytest.approx(0.1 * 0.05)


def test_eb_beats_mean_in_simulation_small_k():
    """Under the hierarchical model, EB has lower risk than the raw mean for k=1 when tau2 < sigma2."""
    rng = np.random.default_rng(3)
    comp = {"mu": 0.0, "tau2": 0.03, "sigma2": 0.09}
    eb, mn = [], []
    for _ in range(20000):
        b = rng.normal(0, np.sqrt(comp["tau2"])); r = b + rng.normal(0, 0.3, 1)
        eb.append((R.eb_offset(r, comp) - b) ** 2); mn.append((r.mean() - b) ** 2)
    assert np.mean(eb) < np.mean(mn)
    assert np.mean(eb) == pytest.approx(comp["tau2"] * comp["sigma2"] / (comp["tau2"] + comp["sigma2"]), rel=0.05)


def test_pls1_matches_sklearn():
    from sklearn.cross_decomposition import PLSRegression
    rng = np.random.default_rng(0)
    X = rng.normal(size=(80, 30)); y = X[:, :3].sum(1) + rng.normal(0, 0.1, 80)
    xm, ym, B = pls1_path(X, y, 5)
    sk = PLSRegression(5, scale=False).fit(X, y)
    assert np.allclose(ym + (X - xm) @ B[:, 4], sk.predict(X).ravel(), atol=1e-6)


@pytest.mark.parametrize("cls", [PLSR, Ridge, KRR])
def test_models_fit_predict_and_nested_oof(cls):
    rng = np.random.default_rng(0)
    X = rng.uniform(0, 0.6, size=(120, 40)); g = np.repeat(np.arange(4), 30)
    y = 2 * X[:, 5] - X[:, 20] + 0.1 * g + rng.normal(0, 0.05, 120)
    m = cls().fit(X, y, g)
    assert m.oof_.shape == y.shape and np.isfinite(m.oof_).all()
    assert np.isfinite(m.predict(X)).all()


def test_affine_prior_posterior_shrinks():
    rng = np.random.default_rng(4)
    G = 12; gs, res, yh = [], [], []
    for s in range(G):
        a, c = rng.normal(0, 0.2), rng.normal(0, 0.1); z = rng.normal(0, 0.5, 60)
        res += list(a + c * z + rng.normal(0, 0.2, 60)); yh += list(z); gs += [s] * 60
    comp = R.affine_components(np.array(res), np.array(yh), np.array(gs), 0.0)
    th0 = R.eb_affine(np.array([]), np.array([]), comp)
    assert np.allclose(th0, comp["mu"])
    th = R.eb_affine(np.array([0.1]), np.array([5.0]), comp)
    assert 0 < th[0] < 5.0
