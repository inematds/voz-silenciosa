"""Filtro, janelas e características do sinal — tudo em numpy puro.

Caminho: sinal bruto → filtro passa-faixa (20–450 Hz) → corta em janelas → em cada janela e
canal mede 7 números: RMS, MAV, cruzamentos por zero, comprimento de onda e energia em 3 faixas.
"""
import numpy as np

from . import TAXA

JANELAS = 8
BANDAS = [(20, 80), (80, 180), (180, 450)]
NOMES = ["RMS", "MAV", "ZC", "WL", "E20-80", "E80-180", "E180-450"]


def passa_faixa(sinal, lo=20.0, hi=450.0):
    """Filtro passa-faixa simples: zera na FFT o que está fora de [lo, hi] Hz. Aceita (..., amostras)."""
    n = sinal.shape[-1]
    f = np.fft.rfftfreq(n, 1.0 / TAXA)
    X = np.fft.rfft(sinal, axis=-1)
    X[..., (f < lo) | (f > hi)] = 0
    return np.fft.irfft(X, n, axis=-1)


def janelas(sinal, k=JANELAS):
    """Divide o último eixo em k janelas iguais: (..., k, tamanho)."""
    n = sinal.shape[-1] // k * k
    return sinal[..., :n].reshape(*sinal.shape[:-1], k, -1)


def caracteristicas(sinal):
    """sinal (CANAIS, amostras) ou (exemplos, CANAIS, amostras) → vetor(es) de características."""
    s = passa_faixa(np.asarray(sinal, dtype=float))
    w = janelas(s)                                            # (..., CANAIS, JANELAS, tam)
    rms = np.sqrt(np.mean(w ** 2, axis=-1))
    mav = np.mean(np.abs(w), axis=-1)
    limiar = 0.05
    zc = np.mean((w[..., 1:] * w[..., :-1] < 0) & (np.abs(w[..., 1:] - w[..., :-1]) > limiar), axis=-1)
    wl = np.mean(np.abs(np.diff(w, axis=-1)), axis=-1)
    f = np.fft.rfftfreq(w.shape[-1], 1.0 / TAXA)
    P = np.abs(np.fft.rfft(w, axis=-1)) ** 2 / w.shape[-1]
    bandas = [np.log1p(P[..., (f >= lo) & (f < hi)].sum(-1)) for lo, hi in BANDAS]
    todas = np.stack([np.log1p(rms), np.log1p(mav), zc, np.log1p(wl), *bandas], axis=-1)
    return todas.reshape(*todas.shape[:-3], -1)
