"""Treina e mede: python3 -m voz_silenciosa.treinar

1. gera exemplos de TREINO (semente 0) e de TESTE (semente 1) — conjuntos separados;
2. tira as características e treina o classificador;
3. mede o acerto só no teste, monta a matriz de confusão;
4. mede a curva: o acerto quando o ruído sobe;
5. grava saida/modelo.npz e saida/relatorio.json.
"""
import argparse
import json
import time
from pathlib import Path

import numpy as np

from . import FRASES
from .caracteristicas import caracteristicas
from .modelo import Softmax, acerto, matriz_confusao
from .sinais import gerar_conjunto

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "saida"
NIVEIS = [0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0]


def treinar(ruido=0.2, repeticoes=40, teste_rep=20, ruido_treino=(0.0, 0.8)):
    # treino com ruído variado (0 a 0.8): o modelo aprende a frase, não um nível de ruído
    Xtr, ytr = gerar_conjunto(repeticoes, ruido_treino, semente=0)
    Xte, yte = gerar_conjunto(teste_rep, ruido, semente=1)
    m = Softmax(len(FRASES)).treinar(caracteristicas(Xtr), ytr)
    p = m.prever(caracteristicas(Xte))
    return m, {"ruido_treino": list(ruido_treino), "ruido_teste": ruido, "treino": len(ytr), "teste": len(yte),
               "acerto_teste": acerto(yte, p),
               "confusao": matriz_confusao(yte, p, len(FRASES)).tolist()}


def curva(m, niveis=NIVEIS, teste_rep=15):
    out = []
    for k, r in enumerate(niveis):
        X, y = gerar_conjunto(teste_rep, r, semente=100 + k)
        out.append({"ruido": r, "acerto": acerto(y, m.prever(caracteristicas(X)))})
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description="Treina o classificador de fala silenciosa (dados simulados).")
    ap.add_argument("--ruido", type=float, default=0.2, help="ruído do conjunto de teste (padrão 0.2; o treino usa ruído variado de 0 a 0.8)")
    ap.add_argument("--repeticoes", type=int, default=40, help="exemplos de treino por frase (padrão 40)")
    ap.add_argument("--saida", default=str(SAIDA), help="pasta de saída (padrão saida/)")
    a = ap.parse_args(argv)
    t = time.time()
    m, rel = treinar(a.ruido, a.repeticoes)
    rel["curva"] = curva(m)
    rel["frases"] = FRASES
    rel["segundos"] = round(time.time() - t, 1)
    out = Path(a.saida)
    out.mkdir(parents=True, exist_ok=True)
    m.salvar(out / "modelo.npz")
    (out / "relatorio.json").write_text(json.dumps(rel, ensure_ascii=False, indent=1))
    print("Dados simulados — não lê músculo de verdade; não é dispositivo médico.\n")
    print(f"Treino: {rel['treino']} exemplos · Teste (separado): {rel['teste']} exemplos · ruído {a.ruido}")
    print(f"Acerto no teste: {rel['acerto_teste']:.1%}\n")
    print("Acerto quando o ruído sobe:")
    for c in rel["curva"]:
        print(f"  ruído {c['ruido']:>4}: {c['acerto']:6.1%}  " + "█" * int(c["acerto"] * 30))
    print("\nMatriz de confusão (linha = frase dita, coluna = frase reconhecida):")
    cm = np.array(rel["confusao"])
    for i, f in enumerate(FRASES):
        print(f"  {f:>13} " + " ".join(f"{v:2d}" for v in cm[i]))
    print(f"\nGravado em {out}/ ({rel['segundos']} s)")
    return rel


if __name__ == "__main__":
    main()
