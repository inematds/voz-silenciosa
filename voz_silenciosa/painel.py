"""Painel local: python3 -m voz_silenciosa.painel  →  http://127.0.0.1:8731

Só biblioteca padrão (http.server) + numpy. Nada sai da sua máquina; a voz é a do navegador.
"""
import argparse
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import numpy as np

from . import CANAIS, FRASES, TAXA
from .caracteristicas import caracteristicas
from .modelo import Softmax
from .sinais import gerar_exemplo
from .treinar import SAIDA, curva, treinar

ESTATICO = Path(__file__).resolve().parent / "static"
PONTOS = 400   # pontos por canal enviados para o desenho


class Estado:
    def __init__(self, pasta=SAIDA):
        self.trava = threading.Lock()
        self.rng = np.random.default_rng()
        arq, rel = Path(pasta) / "modelo.npz", Path(pasta) / "relatorio.json"
        if arq.exists() and rel.exists():
            self.modelo = Softmax.carregar(arq)
            self.relatorio = json.loads(rel.read_text())
        else:
            print("Sem modelo salvo: treinando agora (leva poucos segundos)…")
            self.modelo, self.relatorio = treinar()
            self.relatorio["curva"] = curva(self.modelo)
            self.relatorio["frases"] = FRASES
        self.certos = 0
        self.total = 0

    def dizer(self, ruido, indice=None):
        with self.trava:
            i = int(self.rng.integers(len(FRASES))) if indice is None else indice
            sinal = gerar_exemplo(i, ruido, self.rng)
        p = self.modelo.probabilidades(caracteristicas(sinal))[0]
        ordem = np.argsort(p)[::-1]
        ok = int(ordem[0]) == i
        with self.trava:
            self.total += 1
            self.certos += ok
        passo = max(1, sinal.shape[1] // PONTOS)
        return {
            "dita": FRASES[i],
            "reconhecida": FRASES[int(ordem[0])],
            "confianca": round(float(p[ordem[0]]), 3),
            "acertou": ok,
            "top3": [{"frase": FRASES[int(k)], "p": round(float(p[k]), 3)} for k in ordem[:3]],
            "sinal": np.round(sinal[:, ::passo], 3).tolist(),
            "taxa": TAXA, "canais": CANAIS, "ruido": ruido,
            "sessao": {"certos": self.certos, "total": self.total},
        }


def fazer_handler(estado):
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _envia(self, corpo, tipo="application/json; charset=utf-8", codigo=200):
            dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo, ensure_ascii=False).encode()
            self.send_response(codigo)
            self.send_header("Content-Type", tipo)
            self.send_header("Content-Length", str(len(dados)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(dados)

        def do_GET(self):
            u = urlparse(self.path)
            q = parse_qs(u.query)
            if u.path in ("/", "/index.html"):
                return self._envia((ESTATICO / "index.html").read_bytes(), "text/html; charset=utf-8")
            if u.path == "/api/estado":
                r = estado.relatorio
                return self._envia({"frases": FRASES, "acerto_teste": r["acerto_teste"], "teste": r["teste"],
                                    "treino": r["treino"], "curva": r["curva"], "confusao": r["confusao"],
                                    "sessao": {"certos": estado.certos, "total": estado.total}})
            if u.path == "/api/dizer":
                try:
                    ruido = min(max(float(q.get("ruido", ["0.2"])[0]), 0.0), 5.0)
                    idx = q.get("frase", [None])[0]
                    idx = None if idx in (None, "") else int(idx)
                    if idx is not None and not 0 <= idx < len(FRASES):
                        raise ValueError
                except ValueError:
                    return self._envia({"erro": "parâmetro inválido"}, codigo=400)
                return self._envia(estado.dizer(ruido, idx))
            if u.path == "/api/zerar":
                estado.certos = estado.total = 0
                return self._envia({"ok": True})
            self._envia({"erro": "não encontrado"}, codigo=404)
    return H


def servidor(porta=8731, host="127.0.0.1", estado=None):
    return ThreadingHTTPServer((host, porta), fazer_handler(estado or Estado()))


def main(argv=None):
    ap = argparse.ArgumentParser(description="Painel local da fala silenciosa (dados simulados).")
    ap.add_argument("--porta", type=int, default=8731)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args(argv)
    s = servidor(a.porta, a.host)
    print("Dados simulados — não lê músculo de verdade; não é dispositivo médico.")
    print(f"Painel em http://{a.host}:{a.porta}  (Ctrl+C para parar)")
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
