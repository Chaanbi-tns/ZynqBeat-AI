"""Pilote PYNQ de l'IP ecg_cnn."""
import numpy as np
from pynq import Overlay, allocate

MAX_BEATS = 256


class EcgAccelerator:
    def __init__(self, bitfile="ecg.bit"):
        self.ol = Overlay(bitfile)
        name = next(n for n in self.ol.ip_dict if n.startswith("ecg_cnn"))
        self.ip = getattr(self.ol, name)
        regs = self.ol.ip_dict[name]["registers"]
        self._off = lambda r: (regs.get(r) or regs[r + "_1"])["address_offset"]
        self.inp = allocate((MAX_BEATS, 184), dtype=np.int8)
        self.out = allocate((MAX_BEATS, 5), dtype=np.int32)
        for reg, buf in (("beats", self.inp), ("scores", self.out)):
            addr = getattr(buf, "device_address", None) or buf.physical_address
            self.ip.write(self._off(reg), int(addr))

    def start_and_wait(self, n):
        self.ip.write(self._off("n_beats"), n)
        self.ip.write(0x00, 1)                         # ap_start
        for _ in range(2_000_000):
            if self.ip.read(0x00) & 0x6:               # ap_done ou ap_idle
                return
        raise TimeoutError("l'IP ne termine pas")

    def run(self, X):
        """X : int8 [N, 184] -> scores int32 [N, 5]."""
        res = np.empty((len(X), 5), np.int32)
        for i in range(0, len(X), MAX_BEATS):
            n = min(MAX_BEATS, len(X) - i)
            self.inp[:n] = X[i:i + n]
            self.inp.flush()                           # cache -> DDR
            self.out.flush()
            self.start_and_wait(n)
            self.out.invalidate()                      # DDR -> cache
            res[i:i + n] = self.out[:n]
        return res
