"""À lancer sur la carte :  sudo -E python3 run_on_board.py   (ou depuis un notebook Jupyter)."""
import time
import numpy as np
from ecg_driver import EcgAccelerator
from arm_baseline import ArmModel

d = np.load("test_vectors.npz")
X, y, ref = d["X"], d["y"], d["scores"]
print("Données :", d["source"], "-", len(X), "battements")

fpga, arm = EcgAccelerator("ecg.bit"), ArmModel()

# 1) exactitude : FPGA == référence Python, bit à bit
out = fpga.run(X)
bad = int((out != ref).any(axis=1).sum())
print(f"Battements différents de la référence : {bad}", "(OK)" if bad == 0 else "(ECHEC)")
pred = out.argmax(1)
print(f"Exactitude : {100 * (pred == y).mean():.2f} %")
for i, c in enumerate("NSVFQ"):
    tp = ((pred == i) & (y == i)).sum()
    se, ppv = tp / max((y == i).sum(), 1), tp / max((pred == i).sum(), 1)
    f1 = 2 * se * ppv / max(se + ppv, 1e-12)
    print(f"  {c}: Se={100*se:5.1f}%  PPV={100*ppv:5.1f}%  F1={100*f1:5.1f}%")


def median_time(fn, reps=50):
    t = []
    for _ in range(reps):
        t0 = time.perf_counter(); fn(); t.append(time.perf_counter() - t0)
    return float(np.median(t))


# 2) latence selon la taille du lot
print("\n lot | FPGA IP+attente | FPGA bout en bout |    ARM    | accélération (bout en bout)")
for n in (1, 16, 64, 256):
    if n > len(X):
        break
    B = X[:n]
    fpga.inp[:n] = B; fpga.inp.flush()
    t_ip = median_time(lambda: fpga.start_and_wait(n))
    t_e2e = median_time(lambda: fpga.run(B))
    t_arm = median_time(lambda: arm.run(B))
    print(f"{n:4d} | {1e6*t_ip/n:9.1f} us/bat | {1e6*t_e2e/n:11.1f} us/bat | "
          f"{1e6*t_arm/n:6.1f} us | x{t_arm/t_e2e:.2f}")
print("\nNote : 'IP+attente' inclut le temps Python de lancement et de scrutation.")
