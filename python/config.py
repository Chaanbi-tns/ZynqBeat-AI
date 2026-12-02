"""Constantes partagées par tous les scripts."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
BUILD = ROOT / "build"

FS = 360                    # Hz (MIT-BIH)
PRE, POST = 90, 90          # échantillons avant / après le pic R
BEAT_LEN = PRE + POST       # 180
CLASSES = ["N", "S", "V", "F", "Q"]

# Découpage inter-patient (de Chazal et al., 2004). Les stimulés 102/104/107/217 sont exclus.
DS1 = [101, 106, 108, 109, 112, 114, 115, 116, 118, 119, 122, 124,
       201, 203, 205, 207, 208, 209, 215, 220, 223, 230]          # entraînement
DS2 = [100, 103, 105, 111, 113, 117, 121, 123, 200, 202, 210, 212,
       213, 214, 219, 221, 222, 228, 231, 232, 233, 234]          # test

AAMI = {**dict.fromkeys(["N", "L", "R", "e", "j"], 0),
        **dict.fromkeys(["A", "a", "J", "S"], 1),
        **dict.fromkeys(["V", "E"], 2),
        "F": 3,
        **dict.fromkeys(["/", "f", "Q"], 4)}

# Format d'entrée int8 : x_int = round(x * 2**IN_FRAC), avec x dans [-1, 1]
IN_FRAC = 7

# Caractéristiques R-R ajoutées après les 180 échantillons du battement
FEAT_LEN = 4                # pre/rec, post/rec, loc/rec, pre/loc  (valeur = round(ratio * 64), ratio dans [0, 2))
IN_LEN = BEAT_LEN + FEAT_LEN
