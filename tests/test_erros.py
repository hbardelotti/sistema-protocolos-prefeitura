from conftest import postar


def test_ca13_pagina_inexistente(client):
    resposta = client.get("/nao-existe")
    assert resposta.status_code == 404
    assert "Página não encontrada" in resposta.get_data(as_text=True)


def test_ca13_envio_muito_grande(client):
    resposta = postar(client, "/abrir", {"descricao": "x" * (1024 * 1024 + 10)})
    assert resposta.status_code == 413
    assert "Envio muito grande" in resposta.get_data(as_text=True)


def test_ca13_erro_inesperado_sem_detalhes_tecnicos(app):
    @app.get("/explodir")
    def explodir():
        raise RuntimeError("falha interna secreta")

    app.config["PROPAGATE_EXCEPTIONS"] = False
    resposta = app.test_client().get("/explodir")
    html = resposta.get_data(as_text=True)
    assert resposta.status_code == 500
    assert "Erro inesperado" in html
    assert "Traceback" not in html and "falha interna secreta" not in html


def test_assuntos_ausentes_nao_quebram_a_pagina(app, client):
    import os
    os.remove(os.path.join(app.config["DATA_DIR"], "assuntos.json"))
    html = client.get("/").get_data(as_text=True)
    assert "Nenhum assunto está disponível" in html
