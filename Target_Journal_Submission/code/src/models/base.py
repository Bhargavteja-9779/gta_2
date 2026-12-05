"""Base spectra-to-trait regressors with group-aware hyper-parameter selection.

Each model's `fit(X, y, groups)` does three things:
  1. selects its hyper-parameter by leave-one-source-dataset-out (LOGO) CV over the training datasets;
  2. stores the LOGO out-of-fold predictions at the selected hyper-parameter (`self.oof_`): these are the
     *nested* residuals used to estimate the variance components of the dataset offset, computed without
     ever seeing the target dataset;
  3. refits on all training data.
`refit(X, y)` refits with the selected hyper-parameter fixed (used by spiking / merging).
"""
from __future__ import annotations

import numpy as np


# ----------------------------------------------------------------------------- PLS1 (NIPALS) with coefficient path
def pls1_path(X: np.ndarray, y: np.ndarray, A: int):
    """NIPALS PLS1. Returns x_mean, y_mean, B (p x A): column a-1 holds the coefficients of the a-component model."""
    xm, ym = X.mean(0), y.mean()
    Xr, yr = X - xm, y - ym
    n, p = X.shape
    A = int(min(A, n - 1, p))
    W = np.zeros((p, A)); P = np.zeros((p, A)); q = np.zeros(A)
    for a in range(A):
        w = Xr.T @ yr
        nw = np.linalg.norm(w)
        if nw < 1e-12:
            A = a
            break
        w /= nw
        t = Xr @ w
        tt = t @ t
        if tt < 1e-12:
            A = a
            break
        pa = Xr.T @ t / tt
        qa = yr @ t / tt
        Xr = Xr - np.outer(t, pa)
        yr = yr - qa * t
        W[:, a], P[:, a], q[a] = w, pa, qa
    W, P, q = W[:, :A], P[:, :A], q[:A]
    B = np.zeros((p, A))
    for a in range(1, A + 1):
        R = W[:, :a] @ np.linalg.inv(P[:, :a].T @ W[:, :a])
        B[:, a - 1] = R @ q[:a]
    return xm, ym, B


class PLSR:
    name = "PLSR"

    def __init__(self, max_comp: int = 25):
        self.max_comp = max_comp

    def _cv_paths(self, X, y, groups):
        ug = np.unique(groups)
        oof = np.full((len(y), self.max_comp), np.nan)
        for g in ug:
            te = groups == g
            xm, ym, B = pls1_path(X[~te], y[~te], self.max_comp)
            P = ym + (X[te] - xm) @ B
            oof[np.ix_(te, np.arange(P.shape[1]))] = P
        return oof

    def fit(self, X, y, groups):
        oof = self._cv_paths(X, y, groups)
        rmse = np.sqrt(np.nanmean((oof - y[:, None]) ** 2, 0))
        self.ncomp_ = int(np.nanargmin(rmse) + 1)
        self.cv_rmse_ = rmse
        self.oof_ = oof[:, self.ncomp_ - 1]
        return self.refit(X, y)

    def refit(self, X, y):
        xm, ym, B = pls1_path(X, y, self.ncomp_)
        self.xm_, self.ym_, self.coef_ = xm, ym, B[:, min(self.ncomp_, B.shape[1]) - 1]
        return self

    def predict(self, X):
        return self.ym_ + (X - self.xm_) @ self.coef_


# ----------------------------------------------------------------------------- Ridge
class Ridge:
    name = "Ridge"

    def __init__(self, alphas=(1e-4, 1e-3, 1e-2, 1e-1, 1.0, 10.0)):
        self.alphas = np.asarray(alphas, float)  # relative to mean eigenvalue of X'X / n

    @staticmethod
    def _solve_path(X, y, alphas):
        xm, ym = X.mean(0), y.mean()
        Xc = X - xm
        U, s, Vt = np.linalg.svd(Xc, full_matrices=False)
        scale = np.mean(s ** 2)
        Uy = U.T @ (y - ym)
        coefs = [Vt.T @ (s / (s ** 2 + a * scale) * Uy) for a in alphas]
        return xm, ym, np.array(coefs).T

    def fit(self, X, y, groups):
        oof = np.full((len(y), len(self.alphas)), np.nan)
        for g in np.unique(groups):
            te = groups == g
            xm, ym, C = self._solve_path(X[~te], y[~te], self.alphas)
            oof[te] = ym + (X[te] - xm) @ C
        rmse = np.sqrt(np.mean((oof - y[:, None]) ** 2, 0))
        self.ia_ = int(np.argmin(rmse)); self.alpha_ = float(self.alphas[self.ia_])
        self.oof_ = oof[:, self.ia_]
        return self.refit(X, y)

    def refit(self, X, y):
        xm, ym, C = self._solve_path(X, y, [self.alpha_])
        self.xm_, self.ym_, self.coef_ = xm, ym, C[:, 0]
        return self

    def predict(self, X):
        return self.ym_ + (X - self.xm_) @ self.coef_


# ----------------------------------------------------------------------------- Kernel ridge (RBF, Nystrom)
class KRR:
    """RBF kernel ridge regression via the Nystrom approximation (m seeded landmarks drawn from the training
    data) on band-standardised spectra. gamma is relative to 1/p; alpha is relative to the mean squared singular
    value of the Nystrom feature matrix (as for Ridge)."""
    name = "KRR"

    def __init__(self, gammas=(0.1, 0.3, 1.0, 3.0), alphas=(1e-3, 1e-2, 1e-1), m: int = 800, seed: int = 0):
        self.gammas, self.alphas, self.m, self.seed = list(gammas), list(alphas), m, seed

    @staticmethod
    def _kernel(A, B, gamma):
        d = (A ** 2).sum(1)[:, None] + (B ** 2).sum(1)[None, :] - 2 * A @ B.T
        return np.exp(-gamma * np.maximum(d, 0.0))

    def _features(self, Z, landmarks, gamma):
        Kmm = self._kernel(landmarks, landmarks, gamma)
        w, V = np.linalg.eigh(Kmm)
        keep = w > 1e-8 * w.max()
        T = V[:, keep] / np.sqrt(w[keep])
        return self._kernel(Z, landmarks, gamma) @ T

    def _std(self, X):
        return (X - self.mu_) / self.sd_

    def fit(self, X, y, groups):
        self.mu_, self.sd_ = X.mean(0), X.std(0) + 1e-12
        Z = self._std(X); p = Z.shape[1]
        rng = np.random.default_rng(self.seed)
        self.lm_ = Z[rng.choice(len(Z), min(self.m, len(Z)), replace=False)]
        grid = [(g, a) for g in self.gammas for a in self.alphas]
        oof = np.full((len(y), len(grid)), np.nan)
        for gi, gam in enumerate(self.gammas):
            F = self._features(Z, self.lm_, gam / p)
            for g in np.unique(groups):
                te = groups == g
                xm, ym, C = Ridge._solve_path(F[~te], y[~te], self.alphas)
                oof[te, gi * len(self.alphas):(gi + 1) * len(self.alphas)] = ym + (F[te] - xm) @ C
        rmse = np.sqrt(np.mean((oof - y[:, None]) ** 2, 0))
        j = int(np.argmin(rmse))
        self.gamma_, self.alpha_ = grid[j]
        self.oof_ = oof[:, j]
        return self.refit(X, y)

    def refit(self, X, y):
        Z = self._std(X)
        F = self._features(Z, self.lm_, self.gamma_ / Z.shape[1])
        self.fxm_, self.ym_, C = Ridge._solve_path(F, y, [self.alpha_])
        self.c_ = C[:, 0]
        return self

    def predict(self, X):
        Z = self._std(X)
        F = self._features(Z, self.lm_, self.gamma_ / Z.shape[1])
        return self.ym_ + (F - self.fxm_) @ self.c_


def make_model(name: str, cfg: dict):
    m = cfg["models"]
    if name == "PLSR":
        return PLSR(m["plsr"]["max_comp"])
    if name == "Ridge":
        return Ridge(m["ridge"]["alphas"])
    if name == "KRR":
        return KRR(m["krr"]["gammas"], m["krr"]["alphas"])
    if name == "CNN":
        from .cnn import CNN
        return CNN(**{k: v for k, v in m["cnn"].items() if k != "seeds"})
    raise ValueError(name)
