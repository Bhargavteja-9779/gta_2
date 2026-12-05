"""Few-shot recalibration of a transferred spectra-trait model.

Notation: base model f trained on source datasets; residual r = y - f(x) (natural-log trait scale).
Hierarchical model for a new dataset t:  r_tj = b_t + e_tj,  b_t ~ N(mu, tau2),  e_tj ~ N(0, sigma2).
tau2, sigma2, mu are estimated ONLY from nested leave-one-source-dataset-out residuals of the sources.
"""
from __future__ import annotations

import warnings
import numpy as np
import pandas as pd


# ----------------------------------------------------------------------------- variance components
def _reml_negll(theta, groups_stats):
    """Negative REML log-likelihood of the one-way random-effects model (closed form).
    theta = (log sigma2, log tau2); groups_stats = list of (n_i, S_i, Q_i) with S_i = sum y, Q_i = sum y^2."""
    s2, t2 = np.exp(theta[0]), np.exp(theta[1])
    n = np.array([g[0] for g in groups_stats], float)
    S = np.array([g[1] for g in groups_stats], float)
    Q = np.array([g[2] for g in groups_stats], float)
    d = s2 + n * t2
    mu = np.sum(S / d) / np.sum(n / d)
    ss = Q - 2 * mu * S + n * mu ** 2                      # sum_j (y_ij - mu)^2
    quad = (ss - t2 * (S - n * mu) ** 2 / d) / s2
    logdet = (n - 1) * np.log(s2) + np.log(d)
    return 0.5 * (np.sum(logdet) + np.sum(quad) + np.log(np.sum(n / d))), mu


def offset_components(resid: np.ndarray, groups: np.ndarray, method: str = "reml") -> dict:
    """Random-intercept variance components of nested residuals r_si = mu + b_s + e_si.
    REML via direct maximisation of the closed-form one-way REML likelihood (multi-start, incl. the ANOVA
    moment estimate). Returns mu (GLS mean offset), tau2 (between-dataset offset variance), sigma2."""
    from scipy.optimize import minimize
    ok = np.isfinite(resid)
    r, g = resid[ok], np.asarray(groups)[ok]
    ug = np.unique(g)
    stats = [(np.sum(g == u), r[g == u].sum(), (r[g == u] ** 2).sum()) for u in ug]
    # ANOVA (method of moments)
    n_i = np.array([st[0] for st in stats], float); m_i = np.array([st[1] / st[0] for st in stats])
    N, G = n_i.sum(), len(ug)
    sse = sum(((r[g == u] - r[g == u].mean()) ** 2).sum() for u in ug)
    s2_a = sse / (N - G)
    msb = (n_i * (m_i - r.mean()) ** 2).sum() / (G - 1)
    n0 = (N - (n_i ** 2).sum() / N) / (G - 1)
    t2_a = max((msb - s2_a) / n0, 0.0)
    if method == "anova":
        return {"mu": float(m_i.mean()), "tau2": float(t2_a), "sigma2": float(s2_a), "method": "anova",
                "n_groups": int(G)}
    f = lambda th: _reml_negll(th, stats)[0]
    starts = [(np.log(s2_a), np.log(max(t2_a, 1e-6))), (np.log(s2_a), np.log(1e-4)), (np.log(s2_a), np.log(np.var(m_i) + 1e-6))]
    best = None
    for st in starts:
        res = minimize(f, np.array(st), method="L-BFGS-B", bounds=[(-20, 5), (-20, 5)])
        if best is None or res.fun < best.fun:
            best = res
    s2, t2 = np.exp(best.x)
    mu = _reml_negll(best.x, stats)[1]
    if t2 < 1e-8:
        t2 = 0.0
    return {"mu": float(mu), "tau2": float(t2), "sigma2": float(s2), "method": "reml", "n_groups": int(G),
            "tau2_anova": float(t2_a), "sigma2_anova": float(s2_a)}


def expected_rmse(k: np.ndarray | int, tau2: float, sigma2: float, mu: float = 0.0, method: str = "eb") -> np.ndarray:
    """Model-implied RMSE on unlabelled target leaves after correction with k labels (RQ3)."""
    k = np.asarray(k, float)
    if method == "none":
        return np.sqrt(sigma2 + tau2 + mu ** 2) * np.ones_like(k)
    if method == "mean":
        with np.errstate(divide="ignore"):
            return np.where(k > 0, np.sqrt(sigma2 + sigma2 / np.maximum(k, 1)), np.sqrt(sigma2 + tau2 + mu ** 2))
    post = tau2 * sigma2 / (k * tau2 + sigma2)
    return np.sqrt(sigma2 + post)


def k_required(tau2: float, sigma2: float, frac: float = 0.9) -> float:
    """Labels needed so that the EB posterior offset variance falls to (1-frac)*tau2, i.e. `frac` of the
    removable offset variance is removed:  k = (sigma2/tau2) * frac/(1-frac)."""
    if tau2 <= 0:
        return 0.0
    return sigma2 / tau2 * frac / (1 - frac)


# ----------------------------------------------------------------------------- estimators
def eb_offset(r_lab: np.ndarray, comp: dict) -> float:
    k = len(r_lab)
    if k == 0:
        return comp["mu"]
    w = k * comp["tau2"] / (k * comp["tau2"] + comp["sigma2"])
    return comp["mu"] + w * (float(np.mean(r_lab)) - comp["mu"])


def mean_bias(r_lab: np.ndarray) -> float:
    return float(np.mean(r_lab)) if len(r_lab) else 0.0


def slope_bias(yhat_lab: np.ndarray, y_lab: np.ndarray):
    """Classical slope/bias correction: y = a + b*yhat fitted by OLS on the labelled samples."""
    A = np.c_[np.ones_like(yhat_lab), yhat_lab]
    coef, *_ = np.linalg.lstsq(A, y_lab, rcond=None)
    return coef  # a, b


def affine_components(resid: np.ndarray, yhat: np.ndarray, groups: np.ndarray, centre: float) -> dict:
    """Prior for (intercept, slope) of residual on centred prediction, by method of moments across source
    datasets: Sigma = Cov(theta_s) - mean(V_s), projected to PSD."""
    thetas, Vs, s2 = [], [], []
    for g in np.unique(groups):
        m = (groups == g) & np.isfinite(resid)
        if m.sum() < 5:
            continue
        Z = np.c_[np.ones(m.sum()), yhat[m] - centre]
        ZtZ = Z.T @ Z
        th = np.linalg.solve(ZtZ, Z.T @ resid[m])
        e = resid[m] - Z @ th
        s = e @ e / max(m.sum() - 2, 1)
        thetas.append(th); Vs.append(s * np.linalg.inv(ZtZ)); s2.append(s)
    T = np.array(thetas)
    mu = T.mean(0)
    S = np.cov(T.T) - np.mean(Vs, 0)
    w, V = np.linalg.eigh((S + S.T) / 2)
    S = V @ np.diag(np.maximum(w, 1e-8)) @ V.T
    return {"mu": mu, "Sigma": S, "sigma2": float(np.mean(s2)), "centre": centre}


def eb_affine(yhat_lab: np.ndarray, r_lab: np.ndarray, comp: dict):
    """Posterior mean of (intercept, slope) given k labelled residuals."""
    mu, S, s2 = comp["mu"], comp["Sigma"], comp["sigma2"]
    if len(r_lab) == 0:
        return mu
    Z = np.c_[np.ones(len(r_lab)), yhat_lab - comp["centre"]]
    Si = np.linalg.inv(S)
    P = Si + Z.T @ Z / s2
    return np.linalg.solve(P, Si @ mu + Z.T @ r_lab / s2)


def apply_affine(yhat: np.ndarray, theta: np.ndarray, centre: float) -> np.ndarray:
    return yhat + theta[0] + theta[1] * (yhat - centre)


# ----------------------------------------------------------------------------- multivariate (cross-trait) EB
def mv_offset_components(dataset_means: pd.DataFrame, sigma2: dict) -> dict:
    """dataset_means: rows = source datasets, columns = traits, values = mean nested residual (NaN allowed).
    Covariance via pairwise-complete moment estimator, with the within-dataset sampling variance removed from
    the diagonal (approximately sigma2/n_s; ignored here because n_s >> 1 makes it small; documented)."""
    mu = dataset_means.mean()
    C = dataset_means.cov(min_periods=4)
    return {"mu": mu, "T": C, "sigma2": sigma2}


def mv_eb_offset(r_lab_A: np.ndarray, A: str, B: str, comp: dict) -> float:
    """BLUP of the offset of trait B from k labels of trait A only."""
    k = len(r_lab_A)
    muA, muB = comp["mu"][A], comp["mu"][B]
    if k == 0 or not np.isfinite(comp["T"].loc[A, B]):
        return float(muB)
    tAA, tBA = comp["T"].loc[A, A], comp["T"].loc[B, A]
    return float(muB + tBA / (tAA + comp["sigma2"][A] / k) * (np.mean(r_lab_A) - muA))
