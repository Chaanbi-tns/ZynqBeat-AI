"""Quantifie en int8 (échelles puissances de 2) et génère les fichiers C pour HLS."""
import numpy as np
from config import *
from metrics import report
import model_int
from train import conv, pool, predict, to_float

N_TB = 20          # battements embarqués dans le testbench


def frac_bits(max_abs):
    """Plus grand f tel que max_abs * 2**f <= 127."""
    return int(np.floor(np.log2(127.0 / max(float(max_abs), 1e-9))))


def to_act_features(X, f2):
    """Exprime les 4 rapports R-R dans le domaine des activations (2**f2) ; les 180 échantillons restent tels quels."""
    feat = X[:, BEAT_LEN:].astype(np.float64) / 2 ** IN_FRAC
    act = np.clip(np.round(feat * 2.0 ** f2), 0, 127).astype(np.int8)
    return np.concatenate([X[:, :BEAT_LEN], act], axis=1)


def c_array(ctype, name, a):
    a = np.asarray(a)
    def body(x):
        if x.ndim == 1:
            return "{" + ",".join(str(int(v)) for v in x) + "}"
        return "{" + ",\n ".join(body(s) for s in x) + "}"
    dims = "".join(f"[{n}]" for n in a.shape)
    return f"static const {ctype} {name}{dims} = {body(a)};\n"


def main():
    d = np.load(DATA / "dataset.npz")
    p = dict(np.load(BUILD / "model_float.npz"))

    # 1) calibration des activations sur un échantillon d'entraînement
    rng = np.random.default_rng(1)
    cal = to_float(d["Xtr"][rng.choice(len(d["Xtr"]), min(4000, len(d["Xtr"])), replace=False)])[:, :BEAT_LEN]
    z1 = np.maximum(conv(cal, p["w1"], p["b1"])[0], 0)
    z2 = np.maximum(conv(pool(z1)[0], p["w2"], p["b2"])[0], 0)
    m1, m2 = np.percentile(z1, 99.9), max(np.percentile(z2, 99.9), 1.0)   # >= 1 : les rapports R-R (< 1) doivent tenir

    # 2) échelles
    fw = [frac_bits(np.abs(p[k]).max()) for k in ("w1", "w2", "w3")]
    f1 = min(frac_bits(m1), IN_FRAC + fw[0])
    f2 = min(frac_bits(m2), f1 + fw[1])
    q = {}
    for i, fin in enumerate((IN_FRAC, f1, f2), start=1):
        q[f"w{i}"] = np.clip(np.round(p[f"w{i}"] * 2.0 ** fw[i - 1]), -128, 127).astype(np.int64)
        q[f"b{i}"] = np.round(p[f"b{i}"] * 2.0 ** (fin + fw[i - 1])).astype(np.int64)
        assert np.abs(q[f"b{i}"]).max() < 2 ** 30, "biais trop grand pour int32"
    q["s1"] = IN_FRAC + fw[0] - f1
    q["s2"] = f1 + fw[1] - f2
    q["f2"] = f2
    np.savez(BUILD / "model_int8.npz", **q)
    print(f"bits fractionnaires poids = {fw}, activations = {f1}, {f2}, décalages = {q['s1']}, {q['s2']}")

    # 3) comparaison flottant / entier sur le test
    Xte_q = to_act_features(d["Xte"], f2)
    scores = model_int.forward(q, Xte_q)
    assert np.abs(scores).max() < 2 ** 31
    yf = predict(p, to_float(d["Xte"]))
    report(d["yte"], yf, "Flottant")
    report(d["yte"], scores.argmax(1), "int8 (identique au FPGA)")
    print(f"\nAccord flottant / int8 : {100 * (yf == scores.argmax(1)).mean():.2f} %")

    # 4) fichiers C
    head = f"// Généré par python/quantize.py - source des données : {d['source']}\n#pragma once\n#include <stdint.h>\n\n"
    (ROOT / "hls" / "weights.h").write_text(
        head + f"#define SHIFT1 {q['s1']}\n#define SHIFT2 {q['s2']}\n#define FEAT_FRAC {f2}   // bits fractionnaires des rapports R-R (entrées 180..183)\n\n"
        + c_array("int8_t", "W1", q["w1"][:, 0, :]) + c_array("int32_t", "B1", q["b1"])
        + c_array("int8_t", "W2", q["w2"]) + c_array("int32_t", "B2", q["b2"])
        + c_array("int8_t", "W3", q["w3"]) + c_array("int32_t", "B3", q["b3"]), encoding="utf-8")

    # battements du testbench répartis entre les classes
    pick = np.concatenate([np.where(d["yte"] == c)[0][:N_TB // 5] for c in range(5)])
    rest = np.setdiff1d(np.arange(len(d["yte"])), pick)
    pick = np.concatenate([pick, rest[:N_TB - len(pick)]])
    (ROOT / "hls" / "tb_data.h").write_text(
        head + f"#define N_TB {N_TB}\n\n"
        + c_array("int8_t", "TB_BEATS", Xte_q[pick])
        + c_array("int32_t", "TB_SCORES", scores[pick]), encoding="utf-8")

    # 5) jeu de test à copier sur la carte
    np.savez_compressed(ROOT / "pynq" / "test_vectors.npz", X=Xte_q, y=d["yte"], f2=f2,
                        scores=scores.astype(np.int32), source=d["source"])
    print("Écrits : hls/weights.h, hls/tb_data.h, pynq/test_vectors.npz")


if __name__ == "__main__":
    main()
