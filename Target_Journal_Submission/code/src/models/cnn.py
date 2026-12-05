"""Small 1D convolutional network for spectra (PyTorch). Hardware detected automatically (CUDA, MPS, CPU)."""
from __future__ import annotations

import numpy as np
import torch
import torch.nn as nn


def device() -> torch.device:
    if torch.cuda.is_available():
        return torch.device("cuda")
    if getattr(torch.backends, "mps", None) is not None and torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


class _Net(nn.Module):
    def __init__(self, p: int):
        super().__init__()
        self.feat = nn.Sequential(
            nn.Conv1d(1, 16, 7, padding=3), nn.ReLU(), nn.MaxPool1d(2),
            nn.Conv1d(16, 32, 7, padding=3), nn.ReLU(), nn.MaxPool1d(2),
            nn.Conv1d(32, 32, 5, padding=2), nn.ReLU(), nn.AdaptiveAvgPool1d(8))
        self.head = nn.Sequential(nn.Flatten(), nn.Linear(32 * 8, 64), nn.ReLU(), nn.Dropout(0.1), nn.Linear(64, 1))

    def forward(self, x):
        return self.head(self.feat(x.unsqueeze(1))).squeeze(1)


class CNN:
    name = "CNN"

    def __init__(self, epochs: int = 150, lr: float = 1e-3, batch: int = 128, seed: int = 0, nested: bool = False):
        self.epochs, self.lr, self.batch, self.seed, self.nested = epochs, lr, batch, seed, nested
        self.dev = device()

    def _train(self, X, y, net=None, epochs=None, lr=None, params=None):
        torch.manual_seed(self.seed); np.random.seed(self.seed)
        Z = torch.tensor((X - self.mu_) / self.sd_, dtype=torch.float32, device=self.dev)
        t = torch.tensor((y - self.ym_) / self.ys_, dtype=torch.float32, device=self.dev)
        if net is None:
            net = _Net(X.shape[1]).to(self.dev)
        opt = torch.optim.AdamW(params if params is not None else net.parameters(), lr=lr or self.lr, weight_decay=1e-4)
        g = torch.Generator(device="cpu").manual_seed(self.seed)
        n = len(t)
        for _ in range(epochs or self.epochs):
            net.train()
            perm = torch.randperm(n, generator=g)
            for i in range(0, n, self.batch):
                b = perm[i:i + self.batch].to(self.dev)
                opt.zero_grad()
                loss = nn.functional.mse_loss(net(Z[b]), t[b])
                loss.backward(); opt.step()
        return net

    def _pred(self, net, X):
        net.eval()
        with torch.no_grad():
            Z = torch.tensor((X - self.mu_) / self.sd_, dtype=torch.float32, device=self.dev)
            return net(Z).cpu().numpy() * self.ys_ + self.ym_

    def fit(self, X, y, groups):
        self.mu_, self.sd_ = X.mean(0), X.std(0) + 1e-12
        self.ym_, self.ys_ = y.mean(), y.std() + 1e-12
        self.oof_ = None
        if self.nested:
            oof = np.full(len(y), np.nan)
            for g in np.unique(groups):
                te = groups == g
                oof[te] = self._pred(self._train(X[~te], y[~te]), X[te])
            self.oof_ = oof
        self.net_ = self._train(X, y)
        return self

    def refit(self, X, y):
        self.net_ = self._train(X, y)
        return self

    def predict(self, X):
        return self._pred(self.net_, X)

    def finetune_predict(self, Xl, yl, Xeval, epochs: int = 50, lr: float = 1e-3):
        """Fine-tune the last (head) layers on k labelled target samples; return predictions for Xeval."""
        import copy
        net = copy.deepcopy(self.net_)
        for p_ in net.feat.parameters():
            p_.requires_grad_(False)
        net = self._train(Xl, yl, net=net, epochs=epochs, lr=lr, params=net.head.parameters())
        return self._pred(net, Xeval)
