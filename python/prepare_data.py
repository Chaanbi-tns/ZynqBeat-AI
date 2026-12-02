"""Découpe les battements et crée data/dataset.npz.

  python python/prepare_data.py --download        # télécharge MIT-BIH (Internet requis)
  python python/prepare_data.py --mitdb CHEMIN    # dossier contenant 100.dat, 100.hea, 100.atr...
  python python/prepare_data.py --synthetic       # FAUSSES données, uniquement pour tester la chaîne
"""
import argparse
import numpy as np
from config import *


def normalize(beat):
    """Retire la moyenne puis ramène le maximum à 1, puis quantifie en int8."""
    b = beat - beat.mean()
    b = b / (np.abs(b).max() + 1e-9)
    return np.clip(np.round(b * 2 ** IN_FRAC), -128, 127).astype(np.int8)


def rr_features(pos):
    """Quatre rapports d'intervalles R-R par battement, quantifiés (valeur = round(ratio * 64))."""
    pos = np.asarray(pos, dtype=float)
    n = len(pos)
    rr = np.diff(pos)
    if n < 2:
        return np.full((n, FEAT_LEN), 64, np.int8)
    rec = rr.mean()                                    # RR moyen de l'enregistrement
    pre = np.concatenate([[rr[0]], rr])                # RR avant le battement
    post = np.concatenate([rr, [rr[-1]]])              # RR après le battement
    c = np.concatenate([[0.0], np.cumsum(pre)])
    lo = np.maximum(np.arange(n) - 9, 0)
    loc = (c[np.arange(n) + 1] - c[lo]) / (np.arange(n) + 1 - lo)   # moyenne locale (10 derniers RR)
    f = np.stack([pre / rec, post / rec, loc / rec, pre / loc], axis=1)
    return np.clip(np.round(f * 64), 0, 127).astype(np.int8)


def load_records(folder, records, return_rec=False):
    import wfdb
    X, y, R = [], [], []
    for rec in records:
        path = str(folder / str(rec))
        r = wfdb.rdrecord(path)
        ann = wfdb.rdann(path, "atr")
        ch = r.sig_name.index("MLII")          # toujours la même dérivation
        sig = r.p_signal[:, ch]
        keep = [(pos, AAMI[sym]) for pos, sym in zip(ann.sample, ann.symbol) if sym in AAMI]
        pos_all = np.array([k[0] for k in keep])
        feats = rr_features(pos_all)
        for i, (pos, cls) in enumerate(keep):
            if pos >= PRE and pos + POST <= len(sig):
                X.append(np.concatenate([normalize(sig[pos - PRE:pos + POST]), feats[i]]))
                y.append(cls); R.append(rec)
        print(f"  enregistrement {rec} : {len(y)} battements cumulés")
    out = (np.stack(X), np.array(y, dtype=np.int64))
    return out + (np.array(R),) if return_rec else out


def synthetic(n, rng):
    """Formes artificielles (gaussiennes). Aucune valeur médicale."""
    t = np.arange(BEAT_LEN) - PRE
    g = lambda c, w, a: a * np.exp(-0.5 * ((t - c) / w) ** 2)
    y = rng.choice(5, n, p=[0.6, 0.1, 0.2, 0.05, 0.05])
    mean_pre = [1.0, 0.65, 0.6, 0.85, 1.0]             # rapport R-R avant, par classe (artificiel)
    mean_post = [1.0, 1.25, 1.35, 1.1, 1.0]
    X = []
    for k in y:
        j = rng.normal(0, 2)
        base = [g(j, 4, 1) + g(55 + j, 12, .25) + g(-40, 7, .12),       # N
                g(j, 4, 1) + g(55 + j, 12, .25) + g(-22, 5, .22),       # S
                g(j, 13, 1) - g(30 + j, 14, .6),                        # V
                g(j, 8, 1) - g(35 + j, 15, .25) + g(-40, 7, .08),       # F
                g(j - 12, 1.5, .8) + g(j + 6, 10, 1)][k]                # Q
        pre = rng.normal(mean_pre[k], .06); post = rng.normal(mean_post[k], .06); loc = rng.normal(1, .03)
        f = np.clip(np.round(np.array([pre, post, loc, pre / loc]) * 64), 0, 127).astype(np.int8)
        X.append(np.concatenate([normalize(base * rng.uniform(.8, 1.2) + rng.normal(0, .04, BEAT_LEN)), f]))
    return np.stack(X), y.astype(np.int64)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--download", action="store_true")
    g.add_argument("--mitdb")
    g.add_argument("--synthetic", action="store_true")
    a = ap.parse_args()
    DATA.mkdir(exist_ok=True)

    if a.synthetic:
        rng = np.random.default_rng(0)
        Xtr, ytr = synthetic(8000, rng)
        Xte, yte = synthetic(2000, rng)
        rtr, rte = rng.integers(0, 10, len(ytr)), rng.integers(0, 10, len(yte))
        source = "synthetic"
        print("ATTENTION : données synthétiques, les scores ne signifient rien.")
    else:
        folder = Path(a.mitdb) if a.mitdb else DATA / "mitdb"
        if a.download:
            import wfdb
            wfdb.dl_database("mitdb", str(folder))
        Xtr, ytr, rtr = load_records(folder, DS1, True)
        Xte, yte, rte = load_records(folder, DS2, True)
        source = "mitdb"

    np.savez_compressed(DATA / "dataset.npz", Xtr=Xtr, ytr=ytr, Xte=Xte, yte=yte, rtr=rtr, rte=rte, source=source)
    for name, y in (("train", ytr), ("test", yte)):
        print(name, dict(zip(CLASSES, np.bincount(y, minlength=5).tolist())))
