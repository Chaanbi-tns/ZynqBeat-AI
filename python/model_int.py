"""Référence en entiers : reproduit bit à bit les calculs de l'IP matérielle."""
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as windows


def requant(acc, shift):
    if shift > 0:
        acc = (acc + (1 << (shift - 1))) >> shift
    return np.clip(acc, 0, 127)                       # ReLU + saturation


def conv(x, w, b, shift):
    v = windows(x, 5, axis=1)
    N, L = v.shape[:2]
    acc = v.reshape(N * L, -1) @ w.reshape(len(w), -1).T + b
    return requant(acc, shift).reshape(N, L, -1)


def pool(x):
    N, L, F = x.shape
    return x[:, :L // 2 * 2].reshape(N, L // 2, 2, F).max(2)


def forward(q, X, bs=1024):
    """X : int8 [N, 184] = 180 échantillons + 4 rapports R-R DÉJÀ exprimés dans le domaine des activations."""
    out = []
    for i in range(0, len(X), bs):
        xb = X[i:i + bs].astype(np.int64)
        x, feat = xb[:, :180, None], xb[:, 180:]
        a1 = pool(conv(x, q["w1"], q["b1"], int(q["s1"])))
        a2 = pool(conv(a1, q["w2"], q["b2"], int(q["s2"])))
        flat = np.concatenate([a2.reshape(len(x), -1), feat], axis=1)
        out.append(flat @ q["w3"].T + q["b3"])
    return np.concatenate(out)
