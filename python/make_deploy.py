"""Rassemble dans build/carte/ tous les fichiers à copier sur la Zybo."""
import shutil
from config import ROOT, BUILD

out = BUILD / "carte"
out.mkdir(parents=True, exist_ok=True)
needed = ["pynq/ecg_driver.py", "pynq/arm_baseline.py", "pynq/run_on_board.py",
          "pynq/ecg_demo.ipynb", "pynq/test_vectors.npz",
          "hls/cnn_ecg.cpp", "hls/cnn_ecg.h", "hls/weights.h"]
for f in needed:
    shutil.copy(ROOT / f, out)
missing = []
for f in ("pynq/ecg.bit", "pynq/ecg.hwh"):
    if (ROOT / f).exists():
        shutil.copy(ROOT / f, out)
    else:
        missing.append(f)
print("Dossier prêt :", out)
if missing:
    print("Pas encore générés (étape Vivado) :", ", ".join(missing))
