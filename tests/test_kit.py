import json
import threading
import urllib.request

import numpy as np
import pytest

from voz_silenciosa import CANAIS, FRASES, TAXA
from voz_silenciosa.caracteristicas import caracteristicas, passa_faixa
from voz_silenciosa.painel import Estado, servidor
from voz_silenciosa.sensor_real import ler_linhas
from voz_silenciosa.sinais import gerar_conjunto, gerar_exemplo
from voz_silenciosa.treinar import curva, treinar


@pytest.fixture(scope="module")
def treinado():
    return treinar(ruido=0.2, repeticoes=30, teste_rep=15)


def test_sinal_formato():
    s = gerar_exemplo(0, 0.2, np.random.default_rng(0))
    assert s.shape == (CANAIS, int(1.2 * TAXA))
    assert np.isfinite(s).all()


def test_frases_quantidade():
    assert 8 <= len(FRASES) <= 20


def test_filtro_tira_frequencia_baixa():
    t = np.arange(1200) / TAXA
    lento = np.sin(2 * np.pi * 5 * t)   # 5 Hz: mexida lenta do eletrodo
    assert np.abs(passa_faixa(lento)).max() < 0.05


def test_caracteristicas_formato():
    X, _ = gerar_conjunto(2, 0.2, semente=3)
    F = caracteristicas(X)
    assert F.shape == (len(X), CANAIS * 8 * 7)


def test_treino_e_teste_sao_separados():
    a, _ = gerar_conjunto(2, 0.2, semente=0)
    b, _ = gerar_conjunto(2, 0.2, semente=1)
    assert not np.allclose(a, b)


def test_acerto_com_ruido_baixo(treinado):
    _, rel = treinado
    assert rel["acerto_teste"] >= 0.85


def test_acerto_cai_com_ruido_alto(treinado):
    m, _ = treinado
    c = {d["ruido"]: d["acerto"] for d in curva(m, [0.25, 4.0], teste_rep=10)}
    assert c[4.0] < c[0.25] - 0.3


def test_matriz_confusao_soma(treinado):
    _, rel = treinado
    assert np.array(rel["confusao"]).sum() == rel["teste"]


def test_adaptador_sensor_le_linhas():
    linhas = ["512,500,490,530", "lixo", "520,505,495,525", "1,2,3"]
    amostras = list(ler_linhas(linhas))
    assert len(amostras) == 2 and len(amostras[0]) == 4


def test_painel_responde(tmp_path):
    m, rel = treinar(ruido=0.2, repeticoes=10, teste_rep=5)
    rel["curva"] = curva(m, [0.0, 2.0], teste_rep=3)
    rel["frases"] = FRASES
    m.salvar(tmp_path / "modelo.npz")
    (tmp_path / "relatorio.json").write_text(json.dumps(rel))
    s = servidor(0, estado=Estado(tmp_path))
    th = threading.Thread(target=s.serve_forever, daemon=True)
    th.start()
    base = f"http://127.0.0.1:{s.server_address[1]}"
    try:
        html = urllib.request.urlopen(base + "/").read().decode()
        assert "Dados simulados" in html and "speechSynthesis" in html
        est = json.loads(urllib.request.urlopen(base + "/api/estado").read())
        assert est["frases"] == FRASES
        r = json.loads(urllib.request.urlopen(base + "/api/dizer?ruido=0.2").read())
        assert r["dita"] in FRASES and r["reconhecida"] in FRASES
        assert 0 <= r["confianca"] <= 1 and len(r["sinal"]) == CANAIS
    finally:
        s.shutdown()
