import os
import re
import shutil
from datetime import datetime

import pytest

from app import create_app
from app import protocolos as servico
from app.config import PASTA_PROJETO

SENHA = "senha-de-teste"
PEDIDO_VALIDO = {
    "nome": "Maria da Silva",
    "email": "maria@cidadao.exemplo",
    "assunto": "poda-arvore",
    "descricao": "Árvore com galhos sobre a fiação na Rua das Flores, 120.",
}


@pytest.fixture
def app(tmp_path):
    pasta = tmp_path / "data"
    pasta.mkdir()
    shutil.copy(os.path.join(PASTA_PROJETO, "data", "assuntos.json"), pasta / "assuntos.json")
    app = create_app({"TESTING": True, "DATA_DIR": str(pasta), "SENHA_ATENDIMENTO": SENHA,
                      "SECRET_KEY": "teste"})
    return app


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def relogio(monkeypatch):
    """Fixa a hora em 21/10/2026 10:00 (UTC-3); use relogio(ano, mes, dia) para mudar."""
    atual = {"valor": datetime(2026, 10, 21, 10, 0, tzinfo=servico.FUSO)}
    monkeypatch.setattr(servico, "agora", lambda: atual["valor"])

    def mudar(ano, mes, dia, hora=10):
        atual["valor"] = datetime(ano, mes, dia, hora, 0, tzinfo=servico.FUSO)

    return mudar


def token(client):
    html = client.get("/").get_data(as_text=True)
    return re.search(r'name="csrf_token" value="([^"]+)"', html).group(1)


def postar(client, url, dados=None, **kwargs):
    dados = dict(dados or {})
    dados["csrf_token"] = token(client)
    return client.post(url, data=dados, **kwargs)


def abrir_pedido(client, **mudancas):
    dados = {**PEDIDO_VALIDO, **mudancas}
    return postar(client, "/abrir", dados)


def entrar_atendimento(client, senha=SENHA):
    return postar(client, "/atendimento/entrar", {"senha": senha})


def ler_protocolos(app):
    with app.app_context():
        return servico.listar()
