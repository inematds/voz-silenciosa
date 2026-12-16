"""Gera sinais de músculo (EMG) SINTÉTICOS: 4 canais a 1000 amostras/s.

Cada frase tem uma "assinatura" fixa: 2 a 4 rajadas de atividade (como sílabas), cada uma com
um tempo, uma duração, uma força por canal e uma faixa de frequência. Cada repetição muda um
pouco (força, atraso, duração) e recebe ruído — como acontece com uma pessoa de verdade.

Nada aqui lê músculo de verdade. É uma simulação para entender o caminho do sinal.
"""
import numpy as np

from . import CANAIS, DURACAO, FRASES, TAXA

FAIXAS = [(30.0, 110.0), (80.0, 200.0), (150.0, 350.0)]   # Hz: baixa, média, alta


def _ruido_em_faixa(rng, n, lo, hi):
    """Ruído branco filtrado na faixa [lo, hi] Hz (pela FFT), com RMS ~1."""
    x = rng.standard_normal(n)
    f = np.fft.rfftfreq(n, 1.0 / TAXA)
    X = np.fft.rfft(x)
    X[(f < lo) | (f > hi)] = 0
    y = np.fft.irfft(X, n)
    return y / (np.sqrt(np.mean(y ** 2)) + 1e-12)


def assinatura(indice):
    """Assinatura fixa da frase `indice` (sempre a mesma: semente fixa)."""
    rng = np.random.default_rng(1000 + indice)
    nseg = int(rng.integers(2, 5))
    inicios = np.sort(rng.uniform(0.08, DURACAO - 0.35, nseg))
    segs = []
    for t0 in inicios:
        forca = rng.uniform(0.1, 1.0, CANAIS)
        forca[rng.integers(CANAIS)] = 1.0                 # um canal sempre lidera
        segs.append({
            "inicio": float(t0),
            "dur": float(rng.uniform(0.12, 0.30)),
            "forca": forca,
            "faixa": int(rng.integers(len(FAIXAS))),
        })
    return segs


ASSINATURAS = [assinatura(i) for i in range(len(FRASES))]


def gerar_exemplo(indice, ruido=0.2, rng=None):
    """Um exemplo da frase `indice`: matriz (CANAIS, amostras). `ruido` = força do ruído (0 = limpo)."""
    rng = rng or np.random.default_rng()
    n = int(DURACAO * TAXA)
    t = np.arange(n) / TAXA
    sinal = np.zeros((CANAIS, n))
    escala = rng.lognormal(0.0, 0.25)                     # dia mais forte ou mais fraco
    ganho = rng.lognormal(0.0, 0.15, CANAIS)              # eletrodo um pouco fora do lugar
    atraso = rng.uniform(-0.06, 0.06)                     # começou antes ou depois
    for s in ASSINATURAS[indice]:
        dur = s["dur"] * rng.uniform(0.85, 1.15)
        t0 = s["inicio"] + atraso + rng.uniform(-0.02, 0.02)
        env = np.clip((t - t0) / dur, 0, 1)
        env = np.where((t >= t0) & (t <= t0 + dur), np.sin(np.pi * env) ** 2, 0.0)
        lo, hi = FAIXAS[s["faixa"]]
        for c in range(CANAIS):
            sinal[c] += escala * ganho[c] * s["forca"][c] * env * _ruido_em_faixa(rng, n, lo, hi)
    sinal += 0.03 * rng.standard_normal((CANAIS, n))      # chiado de fundo do sensor
    if ruido > 0:
        fase = rng.uniform(0, 2 * np.pi, (CANAIS, 1))
        sinal += ruido * 0.3 * rng.standard_normal((CANAIS, n))                       # ruído largo
        sinal += ruido * 0.2 * np.sin(2 * np.pi * 60 * t + fase)                      # zumbido da rede (60 Hz)
        sinal += ruido * 0.25 * np.sin(2 * np.pi * rng.uniform(0.5, 3) * t + fase)     # mexida do eletrodo
    return sinal


def gerar_conjunto(repeticoes=40, ruido=0.2, semente=0):
    """Conjunto rotulado: X (exemplos, CANAIS, amostras) e y (índice da frase).

    `ruido` pode ser um número ou uma faixa (min, max): cada exemplo sorteia o seu."""
    rng = np.random.default_rng(semente)
    X, y = [], []
    for i in range(len(FRASES)):
        for _ in range(repeticoes):
            r = rng.uniform(*ruido) if isinstance(ruido, (tuple, list)) else ruido
            X.append(gerar_exemplo(i, r, rng))
            y.append(i)
    return np.array(X), np.array(y)
