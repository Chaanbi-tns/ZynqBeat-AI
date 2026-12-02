"""Entraîne le petit CNN 1D en NumPy pur (aucun TensorFlow / PyTorch nécessaire).

Conv(8, k=5) ReLU Pool2 -> Conv(16, k=5) ReLU Pool2 -> Dense(5)
"""
import argparse
import numpy as np
from numpy.lib.stride_tricks import sliding_window_view as windows
from config import *
from metrics import report


N_FLAT = 42 * 16            # sortie aplatie des convolutions ; les FEAT_LEN rapports R-R sont ajoutés après


def init(rng):
    he = lambda shape, fan: (rng.standard_normal(shape) * np.sqrt(2 / fan)).astype(np.float32)
    z = lambda n: np.zeros(n, np.float32)
    return {"w1": he((8, 1, 5), 5), "b1": z(8),            # [filtre, canal, k]
            "w2": he((16, 8, 5), 40), "b2": z(16),
            "w3": he((5, N_FLAT + FEAT_LEN), N_FLAT + FEAT_LEN), "b3": z(5)}   # entrée [position*16 + canal] puis R-R


def conv(x, w, b):
    """x : [N, L, C]  ->  [N, L-4, F]"""
    v = windows(x, 5, axis=1)                              # [N, L-4, C, 5]
    N, L = v.shape[:2]
    v = v.reshape(N * L, -1)                               # ordre canal puis k
    return (v @ w.reshape(len(w), -1).T + b).reshape(N, L, -1), v


def pool(x):
    N, L, F = x.shape
    p = x[:, :L // 2 * 2].reshape(N, L // 2, 2, F)
    second = p[:, :, 1] > p[:, :, 0]
    return np.where(second, p[:, :, 1], p[:, :, 0]), second


def unpool(g, second, L):
    N, H, F = g.shape
    out = np.zeros((N, L, F), g.dtype)
    out[:, 0:2 * H:2] = g * ~second
    out[:, 1:2 * H:2] = g * second
    return out


def forward(p, x):
    """x : [N, 184, 1] = 180 échantillons puis 4 rapports R-R."""
    sig, feat = x[:, :BEAT_LEN], x[:, BEAT_LEN:, 0]
    z1, v1 = conv(sig, p["w1"], p["b1"]); a1 = np.maximum(z1, 0); q1, s1 = pool(a1)
    z2, v2 = conv(q1, p["w2"], p["b2"]); a2 = np.maximum(z2, 0); q2, s2 = pool(a2)
    flat = np.concatenate([q2.reshape(len(x), -1), feat], axis=1)
    logits = flat @ p["w3"].T + p["b3"]
    return logits, (z1, v1, s1, q1, z2, v2, s2, q2, flat)


def loss_and_grad(p, x, y, cw):
    logits, (z1, v1, s1, q1, z2, v2, s2, q2, flat) = forward(p, x)
    e = np.exp(logits - logits.max(1, keepdims=True))
    prob = e / e.sum(1, keepdims=True)
    wt = cw[y]
    loss = float(-(wt * np.log(prob[np.arange(len(y)), y] + 1e-12)).sum() / wt.sum())
    d = prob.copy(); d[np.arange(len(y)), y] -= 1
    d *= (wt / wt.sum())[:, None]
    g = {"w3": d.T @ flat, "b3": d.sum(0)}
    dq2 = (d @ p["w3"][:, :N_FLAT]).reshape(q2.shape)
    dz2 = unpool(dq2, s2, z2.shape[1]) * (z2 > 0)
    flat2 = dz2.reshape(-1, 16)
    g["w2"] = (flat2.T @ v2).reshape(p["w2"].shape)
    g["b2"] = flat2.sum(0)
    # rétropropagation vers l'entrée de la convolution 2
    dv = (flat2 @ p["w2"].reshape(16, -1)).reshape(len(x), z2.shape[1], 8, 5)
    dq1 = np.zeros(q1.shape, np.float32)
    for k in range(5):
        dq1[:, k:k + z2.shape[1]] += dv[..., k]
    dz1 = unpool(dq1, s1, z1.shape[1]) * (z1 > 0)
    flat1 = dz1.reshape(-1, 8)
    g["w1"] = (flat1.T @ v1).reshape(p["w1"].shape)
    g["b1"] = flat1.sum(0)
    return loss, g


def predict(p, X, bs=1024):
    return np.concatenate([forward(p, X[i:i + bs])[0].argmax(1) for i in range(0, len(X), bs)])


def to_float(X):
    return (X.astype(np.float32) / 2 ** IN_FRAC)[:, :, None]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=15)
    ap.add_argument("--batch", type=int, default=128)
    ap.add_argument("--lr", type=float, default=2e-3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--weight-power", type=float, default=0.5,
                    help="0 = aucune compensation des classes rares, 1 = compensation totale")
    a = ap.parse_args()
    rng = np.random.default_rng(a.seed)
    d = np.load(DATA / "dataset.npz")
    X, y = to_float(d["Xtr"]), d["ytr"]
    count = np.bincount(y, minlength=5)
    cw = (len(y) / np.maximum(count, 1)) ** a.weight_power
    cw[count == 0] = 0
    cw = np.minimum(cw / cw[count.argmax()], 20).astype(np.float32)

    p = init(rng)
    m = {k: np.zeros_like(v) for k, v in p.items()}
    v = {k: np.zeros_like(u) for k, u in p.items()}
    t = 0
    for ep in range(a.epochs):
        order = rng.permutation(len(y))
        lr = a.lr * (1.0 if ep < 0.6 * a.epochs else 0.3)
        total = 0.0
        for i in range(0, len(y), a.batch):
            idx = order[i:i + a.batch]
            loss, g = loss_and_grad(p, X[idx], y[idx], cw)
            total += loss * len(idx)
            t += 1
            for k in p:                                   # Adam
                m[k] = 0.9 * m[k] + 0.1 * g[k]
                v[k] = 0.999 * v[k] + 0.001 * g[k] ** 2
                p[k] -= lr * (m[k] / (1 - 0.9 ** t)) / (np.sqrt(v[k] / (1 - 0.999 ** t)) + 1e-8)
        print(f"époque {ep + 1:2d}/{a.epochs}  perte = {total / len(y):.4f}", flush=True)

    BUILD.mkdir(exist_ok=True)
    np.savez(BUILD / "model_float.npz", **p)
    report(d["yte"], predict(p, to_float(d["Xte"])), f"Modèle flottant, test ({d['source']})")
