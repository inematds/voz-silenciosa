"""Adaptador OPCIONAL para sensor EMG real (ex.: Arduino + módulo EMG mandando pela serial).

Leia docs/sensor-real.md ANTES de ligar qualquer eletrodo (segurança: só aparelho a bateria).
Não é dispositivo médico. Cada pessoa precisa gravar os próprios exemplos e treinar de novo.

Formato esperado da serial: uma linha por amostra, 4 números separados por vírgula
(ex.: "512,498,505,520"), a ~1000 linhas por segundo.

  gravar:  python3 -m voz_silenciosa.sensor_real gravar --porta /dev/ttyACM0 --frase "água" --vezes 20
  treinar: python3 -m voz_silenciosa.sensor_real treinar
  testar:  python3 -m voz_silenciosa.sensor_real testar --porta /dev/ttyACM0

Precisa do pacote pyserial (pip install pyserial) só para ler a porta; o resto é numpy.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

from . import CANAIS, DURACAO, TAXA
from .caracteristicas import caracteristicas
from .modelo import Softmax, acerto

PASTA = Path(__file__).resolve().parent.parent / "gravacoes"


def ler_linhas(linhas, canais=CANAIS):
    """Converte linhas de texto em amostras; ignora linha quebrada."""
    for l in linhas:
        partes = l.strip().split(",")
        if len(partes) != canais:
            continue
        try:
            yield [float(p) for p in partes]
        except ValueError:
            continue


def capturar(porta, segundos=DURACAO, baud=115200):
    import serial  # pyserial: só aqui
    n = int(segundos * TAXA)
    with serial.Serial(porta, baud, timeout=2) as s:
        s.reset_input_buffer()
        linhas = (s.readline().decode(errors="ignore") for _ in iter(int, 1))
        amostras = []
        for a in ler_linhas(linhas):
            amostras.append(a)
            if len(amostras) >= n:
                break
    x = np.array(amostras).T
    return x - x.mean(1, keepdims=True)            # tira o nível de repouso (o módulo manda ~512)


def gravar(porta, frase, vezes):
    PASTA.mkdir(exist_ok=True)
    for k in range(vezes):
        input(f"[{k + 1}/{vezes}] Enter e articule '{frase}' sem som…")
        x = capturar(porta)
        np.save(PASTA / f"{frase.replace(' ', '_')}_{int(time.time() * 1000)}.npy", x)
    print("Gravado em", PASTA)


def carregar_gravacoes():
    X, y, nomes = [], [], []
    for arq in sorted(PASTA.glob("*.npy")):
        nome = arq.stem.rsplit("_", 1)[0].replace("_", " ")
        if nome not in nomes:
            nomes.append(nome)
        X.append(np.load(arq))
        y.append(nomes.index(nome))
    return np.array(X), np.array(y), nomes


def treinar_real():
    X, y, nomes = carregar_gravacoes()
    if len(nomes) < 2:
        raise SystemExit("Grave pelo menos 2 frases (10+ vezes cada) antes de treinar.")
    rng = np.random.default_rng(0)
    ordem = rng.permutation(len(y))
    corte = int(len(y) * 0.75)
    tr, te = ordem[:corte], ordem[corte:]
    F = caracteristicas(X)
    m = Softmax(len(nomes)).treinar(F[tr], y[tr])
    print(f"Acerto no teste separado ({len(te)} exemplos): {acerto(y[te], m.prever(F[te])):.1%}")
    m.salvar(PASTA / "modelo_real.npz")
    (PASTA / "frases.json").write_text(json.dumps(nomes, ensure_ascii=False))


def testar(porta):
    m = Softmax.carregar(PASTA / "modelo_real.npz")
    nomes = json.loads((PASTA / "frases.json").read_text())
    while True:
        input("Enter e articule uma frase sem som (Ctrl+C sai)…")
        p = m.probabilidades(caracteristicas(capturar(porta)))[0]
        print(f"→ {nomes[int(p.argmax())]} ({p.max():.0%})")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Sensor EMG real (opcional). Leia docs/sensor-real.md antes.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gravar"); g.add_argument("--porta", required=True); g.add_argument("--frase", required=True)
    g.add_argument("--vezes", type=int, default=20)
    sub.add_parser("treinar")
    t = sub.add_parser("testar"); t.add_argument("--porta", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "gravar":
        gravar(a.porta, a.frase, a.vezes)
    elif a.cmd == "treinar":
        treinar_real()
    else:
        testar(a.porta)


if __name__ == "__main__":
    main()
