"""Spectral preprocessing (applied per spectrum, so it cannot leak information across samples)."""
from __future__ import annotations

import numpy as np
from scipy.signal import savgol_filter


def snv(X: np.ndarray) -> np.ndarray:
    """Standard normal variate: centre and scale each spectrum."""
    mu = X.mean(1, keepdims=True)
    sd = X.std(1, keepdims=True)
    return (X - mu) / np.where(sd > 0, sd, 1.0)


def sg_derivative(X: np.ndarray, window: int = 7, poly: int = 2) -> np.ndarray:
    """Savitzky-Golay first derivative along the wavelength axis (10-nm grid -> 70-nm window)."""
    return savgol_filter(X, window_length=window, polyorder=poly, deriv=1, axis=1)


def apply(X: np.ndarray, method: str = "none") -> np.ndarray:
    if method in (None, "none", "reflectance"):
        return X
    if method == "snv":
        return snv(X)
    if method == "sg1":
        return sg_derivative(X)
    raise ValueError(f"unknown preprocessing {method}")
