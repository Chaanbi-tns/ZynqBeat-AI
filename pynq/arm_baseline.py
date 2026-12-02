"""Même code C++ exécuté sur l'ARM, pour une comparaison honnête.

Compilation sur la carte (dossier contenant cnn_ecg.cpp, cnn_ecg.h, weights.h) :
  g++ -O3 -mcpu=cortex-a9 -mfpu=neon -ffast-math -shared -fPIC cnn_ecg.cpp -o libecg.so
(sur un PC : g++ -O3 -shared -fPIC cnn_ecg.cpp -o libecg.so)
"""
import ctypes
from pathlib import Path
import numpy as np


class ArmModel:
    def __init__(self, lib=None):
        lib = lib or Path(__file__).resolve().parent / "libecg.so"
        self.f = ctypes.CDLL(str(lib)).ecg_cnn
        self.f.argtypes = [np.ctypeslib.ndpointer(np.int8, flags="C"),
                           np.ctypeslib.ndpointer(np.int32, flags="C"), ctypes.c_int]
        self.f.restype = None

    def run(self, X):
        X = np.ascontiguousarray(X, np.int8)
        out = np.empty((len(X), 5), np.int32)
        self.f(X, out, len(X))
        return out
