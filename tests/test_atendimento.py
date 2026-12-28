import pytest

from conftest import abrir_pedido, entrar_atendimento, ler_protocolos, postar


@pytest.fixture
def protocolo(app, client, relogio):
    abrir_pedido(client)
    return ler_protocolos(app)[0]


def test_ca06_atendimento_exige_senha(client, protocolo):
    html = client.get("/atendimento").get_data(as_text=True)
    assert "Acesso restrito" in html
    assert protocolo["numero"] not in html

    errada = entrar_atendimento(client, senha="errada")
    assert errada.status_code == 401
    assert "Senha incorreta" in errada.get_data(as_text=True)

    assert entrar_atendimento(client).status_code == 302
    assert protocolo["numero"] in client.get("/atendimento").get_data(as_text=True)


def test_ca06_acoes_sem_senha_nao_alteram(app, client, protocolo):
    resposta = postar(client, f"/atendimento/{protocolo['id']}/analise")
    assert resposta.status_code == 302
    assert ler_protocolos(app)[0]["situacao"] == "ABERTO"


def test_ca06_sair_encerra_acesso(client, protocolo):
    entrar_atendimento(client)
    postar(client, "/atendimento/sair")
    assert "Acesso restrito" in client.get("/atendimento").get_data(as_text=True)


def test_ca07_fluxo_de_saida(app, client, protocolo):
    entrar_atendimento(client)
    url = f"/atendimento/{protocolo['id']}"

    postar(client, f"{url}/analise", {"observacao": "Vistoria agendada."})
    assert ler_protocolos(app)[0]["situacao"] == "EM_ANALISE"

    postar(client, f"{url}/resposta", {"resultado": "DEFERIDO", "texto": "A poda foi realizada em 25/10."})
    p = ler_protocolos(app)[0]
    assert p["situacao"] == "DEFERIDO"
    assert p["encerrado_em"] and p["resposta"]["texto"] == "A poda foi realizada em 25/10."
    assert [m["acao"] for m in p["movimentacoes"]] == ["Pedido aberto", "Análise iniciada", "Resposta: Deferido"]

    html = postar(client, "/consultar", {"numero": p["numero"], "codigo": p["codigo"]}).get_data(as_text=True)
    assert "Resposta da prefeitura: Deferido" in html
    assert "A poda foi realizada em 25/10." in html
    assert "Vistoria agendada." not in html  # observação interna não aparece ao cidadão


@pytest.mark.parametrize("dados", [
    {"resultado": "DEFERIDO", "texto": "123456789"},
    {"resultado": "TALVEZ", "texto": "Resposta suficientemente longa."},
    {"texto": "Resposta suficientemente longa."},
])
def test_ca08_resposta_exige_texto_e_resultado(app, client, protocolo, dados):
    entrar_atendimento(client)
    postar(client, f"/atendimento/{protocolo['id']}/analise")
    resposta = postar(client, f"/atendimento/{protocolo['id']}/resposta", dados)
    assert resposta.status_code == 400
    assert ler_protocolos(app)[0]["situacao"] == "EM_ANALISE"


def test_ca09_acoes_fora_da_situacao_sao_recusadas(app, client, protocolo):
    entrar_atendimento(client)
    url = f"/atendimento/{protocolo['id']}"

    resposta = postar(client, f"{url}/resposta", {"resultado": "DEFERIDO", "texto": "Resposta válida aqui."},
                      follow_redirects=True)
    assert "mudou de situação" in resposta.get_data(as_text=True)
    assert ler_protocolos(app)[0]["situacao"] == "ABERTO"

    postar(client, f"{url}/analise")
    resposta = postar(client, f"{url}/analise", follow_redirects=True)
    assert "mudou de situação" in resposta.get_data(as_text=True)
    assert len(ler_protocolos(app)[0]["movimentacoes"]) == 2


def test_ca09_protocolo_inexistente_retorna_404(client, protocolo):
    entrar_atendimento(client)
    assert client.get("/atendimento?id=nao-existe").status_code == 404
    assert postar(client, "/atendimento/nao-existe/analise").status_code == 404


def test_ca14_prazo_e_atraso(client, protocolo, relogio):
    entrar_atendimento(client)
    assert "Vence em 15 dias" in client.get("/atendimento").get_data(as_text=True)
    relogio(2026, 11, 7)  # prazo era 05/11
    html = client.get("/atendimento").get_data(as_text=True)
    assert "Atrasado há 2 dias" in html
    assert 'class="tag tag-atrasado"' in html


def test_ca15_filtro_por_situacao(app, client, protocolo):
    abrir_pedido(client, assunto="foco-dengue")
    entrar_atendimento(client)
    segundo = [p for p in ler_protocolos(app) if p["id"] != protocolo["id"]][0]
    postar(client, f"/atendimento/{segundo['id']}/analise", follow_redirects=True)  # consome a mensagem

    html = client.get("/atendimento?situacao=ABERTO").get_data(as_text=True)
    assert protocolo["numero"] in html and segundo["numero"] not in html
    html = client.get("/atendimento?situacao=EM_ANALISE").get_data(as_text=True)
    assert segundo["numero"] in html and protocolo["numero"] not in html
