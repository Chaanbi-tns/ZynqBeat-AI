import numpy as np
from config import CLASSES


def report(y, pred, title=""):
    cm = np.zeros((5, 5), dtype=int)
    np.add.at(cm, (y, pred), 1)
    print(f"\n=== {title} ===  exactitude = {100 * np.trace(cm) / cm.sum():.2f} %")
    print("Matrice de confusion (lignes = vrai, colonnes = prédit)")
    print("     " + "".join(f"{c:>8}" for c in CLASSES))
    for c, row in zip(CLASSES, cm):
        print(f"{c:>4} " + "".join(f"{v:>8}" for v in row))
    print("classe   nombre     Se     PPV     F1")
    for i, c in enumerate(CLASSES):
        tp = cm[i, i]
        se = tp / max(cm[i].sum(), 1)
        ppv = tp / max(cm[:, i].sum(), 1)
        f1 = 2 * se * ppv / max(se + ppv, 1e-12)
        print(f"{c:>6} {cm[i].sum():>8} {100 * se:6.1f}% {100 * ppv:6.1f}% {100 * f1:5.1f}%")
    return cm
