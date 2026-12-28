import re

import pytest

from app.protocolos import ALFABETO_CODIGO
from conftest import PEDIDO_VALIDO, abrir_pedido, ler_protocolos, postar


def test_ca01_pedido_valido_gera_protocolo_completo(app, client, relogio):
    resposta = abrir_pedido(client)
    assert resposta.status_code == 302

    [p] = ler_protocolos(app)
    assert re.fullmatch(r"2026/\d{6}", p["numero"])
    assert len(p["codigo"]) == 8 and set(p["codigo"]) <= set(ALFABETO_CODIGO)
    assert p["situacao"] == "ABERTO"
    assert p["prazo_em"] == "2026-11-05"  # 21/10 + 15 dias
    assert len(p["movimentacoes"]) == 1

    html = client.get("/").get_data(as_text=True)
    assert p["numero"] in html and p["codigo"] in html
    # A confirmação aparece uma única vez.
    assert p["codigo"] not in client.get("/").get_data(as_text=True)


@pytest.mark.parametrize("campo, valor, mensagem", [
    ("nome", "Al", "nome completo"),
    ("email", "maria-sem-arroba", "e-mail válido"),
    ("assunto", "nao-existe", "Escolha um assunto"),
    ("descricao", "curta demais", "pelo menos 20"),
    ("descricao", "x" * 2001, "no máximo 2.000"),
])
def test_ca02_pedido_invalido_mostra_erro_e_nao_grava(app, client, campo, valor, mensagem):
    resposta = abrir_pedido(client, **{campo: valor})
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 400
    assert mensagem in html
    assert 'aria-invalid="true"' in html
    assert ler_protocolos(app) == []
    # Os outros valores digitados são preservados.
    if campo != "nome":
        assert PEDIDO_VALIDO["nome"] in html


def _abrir_e_obter(app, client):
    abrir_pedido(client)
    return ler_protocolos(app)[-1]


def test_ca04_consulta_mostra_andamento_sem_dados_pessoais(app, client, relogio):
    p = _abrir_e_obter(app, client)
    resposta = postar(client, "/consultar", {"numero": p["numero"], "codigo": p["codigo"].lower()})
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 200
    assert f"Protocolo {p['numero']}" in html
    assert "Pedido aberto" in html
    assert PEDIDO_VALIDO["nome"] not in html
    assert PEDIDO_VALIDO["email"] not in html
    assert PEDIDO_VALIDO["descricao"] not in html


def test_ca04_consulta_aceita_numero_sem_zeros(app, client, relogio):
    p = _abrir_e_obter(app, client)
    curto = p["numero"].split("/")[0] + "/" + str(int(p["numero"].split("/")[1]))
    html = postar(client, "/consultar", {"numero": curto, "codigo": p["codigo"]}).get_data(as_text=True)
    assert f"Protocolo {p['numero']}" in html


def test_ca05_consulta_nao_revela_se_numero_existe(app, client, relogio):
    p = _abrir_e_obter(app, client)
    errado = postar(client, "/consultar", {"numero": p["numero"], "codigo": "ZZZZZZZZ"})
    inexistente = postar(client, "/consultar", {"numero": "2026/999999", "codigo": p["codigo"]})
    assert errado.status_code == inexistente.status_code == 200
    mensagem = "Não encontramos um protocolo com esse número e código"
    assert mensagem in errado.get_data(as_text=True)
    assert mensagem in inexistente.get_data(as_text=True)


def test_ca12_formulario_sem_csrf_retorna_400(app, client):
    resposta = client.post("/abrir", data=PEDIDO_VALIDO)
    assert resposta.status_code == 400
    assert "Sessão expirada" in resposta.get_data(as_text=True)
    assert ler_protocolos(app) == []
