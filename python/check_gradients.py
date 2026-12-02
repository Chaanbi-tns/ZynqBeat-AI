"""Vérifie la rétropropagation écrite à la main (comparaison aux différences finies)."""
import numpy as np
from train import init, loss_and_grad

rng = np.random.default_rng(3)
p = {k: v.astype(np.float64) for k, v in init(rng).items()}
x = rng.uniform(-1, 1, (6, 184, 1)); y = rng.integers(0, 5, 6); cw = np.ones(5)
_, g = loss_and_grad(p, x, y, cw)
worst = 0.0
for k in p:
    for _ in range(12):
        i = tuple(rng.integers(0, n) for n in p[k].shape)
        old, eps = p[k][i], 1e-6
        p[k][i] = old + eps; lp = loss_and_grad(p, x, y, cw)[0]
        p[k][i] = old - eps; lm = loss_and_grad(p, x, y, cw)[0]
        p[k][i] = old
        num = (lp - lm) / (2 * eps)
        worst = max(worst, abs(num - g[k][i]) / max(abs(num) + abs(g[k][i]), 1e-6))
print(f"écart relatif maximal : {worst:.2e}")
assert worst < 1e-3, "gradient incorrect"
print("OK")
