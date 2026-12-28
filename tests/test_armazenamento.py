import json
import threading

import pytest

from app.armazenamento import ErroDeArmazenamento, RepositorioJSON, proximo_numero
from conftest import abrir_pedido, ler_protocolos


def test_ca03_numeros_seguidos(app, client, relogio):
    abrir_pedido(client)
    abrir_pedido(client)
    assert sorted(p["numero"] for p in ler_protocolos(app)) == ["2026/000001", "2026/000002"]


def test_ca03_numeracao_reinicia_por_ano(tmp_path):
    repo = RepositorioJSON(str(tmp_path / "sequencia.json"), dict)
    assert [proximo_numero(repo, 2026), proximo_numero(repo, 2026), proximo_numero(repo, 2027)] == [1, 2, 1]


def test_ca03_numeracao_nao_repete_com_concorrencia(tmp_path):
    repo = RepositorioJSON(str(tmp_path / "sequencia.json"), dict)
    numeros = []

    def gerar():
        numeros.append(proximo_numero(RepositorioJSON(repo.caminho, dict), 2026))

    threads = [threading.Thread(target=gerar) for _ in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(numeros) == list(range(1, 21))


def test_ca03_insercoes_simultaneas_nao_se_perdem(tmp_path):
    caminho = str(tmp_path / "itens.json")

    def inserir(i):
        with RepositorioJSON(caminho).transacao() as itens:
            itens.append(i)

    threads = [threading.Thread(target=inserir, args=(i,)) for i in range(20)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(RepositorioJSON(caminho).ler()) == list(range(20))


def test_ca10_json_corrompido_nao_e_sobrescrito(app, client):
    caminho = f"{app.config['DATA_DIR']}/protocolos.json"
    with open(caminho, "w", encoding="utf-8") as f:
        f.write('[{"numero": "2026/0000')  # gravação interrompida
    original = open(caminho, encoding="utf-8").read()

    abrir_pedido(client)  # tentativa de gravar
    from conftest import entrar_atendimento
    entrar_atendimento(client)
    resposta = client.get("/atendimento")

    assert resposta.status_code == 503
    assert "Dados indisponíveis" in resposta.get_data(as_text=True)
    assert open(caminho, encoding="utf-8").read() == original


def test_ca10_formato_inesperado_tambem_e_erro(tmp_path):
    caminho = tmp_path / "protocolos.json"
    caminho.write_text('{"nao": "é uma lista"}', encoding="utf-8")
    with pytest.raises(ErroDeArmazenamento):
        RepositorioJSON(str(caminho)).ler()


def test_ca11_falha_na_gravacao_preserva_dados(tmp_path, monkeypatch):
    caminho = str(tmp_path / "itens.json")
    repo = RepositorioJSON(caminho)
    with repo.transacao() as itens:
        itens.append("original")

    def falhar(*args, **kwargs):
        raise OSError("disco cheio")

    monkeypatch.setattr(json, "dump", falhar)
    with pytest.raises(ErroDeArmazenamento):
        with repo.transacao() as itens:
            itens.append("novo")
    monkeypatch.undo()

    assert repo.ler() == ["original"]
    assert [p.name for p in tmp_path.iterdir()] == ["itens.json"]  # sem temporários esquecidos


def test_ca11_excecao_na_transacao_nao_grava(tmp_path):
    repo = RepositorioJSON(str(tmp_path / "itens.json"))
    with pytest.raises(ValueError):
        with repo.transacao() as itens:
            itens.append("não deve ficar")
            raise ValueError
    assert repo.ler() == []
