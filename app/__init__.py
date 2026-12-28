"""Fábrica da aplicação: configuração, proteção CSRF e páginas de erro."""
import logging
import os
import secrets
from datetime import datetime

from flask import Flask, abort, render_template, request, session

from .armazenamento import ErroDeArmazenamento
from .config import SENHA_PADRAO, Config
from .protocolos import SITUACOES, info_prazo

log = logging.getLogger(__name__)


def create_app(config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if config:
        app.config.update(config)
    os.makedirs(app.config["DATA_DIR"], exist_ok=True)

    if app.config["SENHA_ATENDIMENTO"] == SENHA_PADRAO and not app.testing:
        log.warning("Usando a senha de atendimento padrão. Defina SENHA_ATENDIMENTO para trocá-la.")

    from .rotas import bp
    app.register_blueprint(bp)

    _configurar_csrf(app)
    _configurar_templates(app)
    _configurar_erros(app)
    return app


def _configurar_csrf(app):
    def csrf_token():
        if "_csrf" not in session:
            session["_csrf"] = secrets.token_urlsafe(32)
        return session["_csrf"]

    app.jinja_env.globals["csrf_token"] = csrf_token

    @app.before_request
    def verificar_csrf():
        if request.method == "POST":
            esperado = session.get("_csrf", "")
            recebido = request.form.get("csrf_token", "")
            if not esperado or not secrets.compare_digest(esperado, recebido):
                abort(400)


def _configurar_templates(app):
    @app.context_processor
    def variaveis():
        return {
            "NOME_PREFEITURA": app.config["NOME_PREFEITURA"],
            "NOME_SISTEMA": app.config["NOME_SISTEMA"],
            "SITUACOES": SITUACOES,
            "info_prazo": info_prazo,
        }

    @app.template_filter("data_br")
    def data_br(valor, com_hora=True):
        if not valor:
            return "—"
        try:
            momento = datetime.fromisoformat(valor)
        except ValueError:
            return valor
        if com_hora and "T" in valor:
            return momento.strftime("%d/%m/%Y às %H:%M")
        return momento.strftime("%d/%m/%Y")


def _configurar_erros(app):
    def pagina(codigo, titulo, mensagem):
        return render_template("erro.html", titulo=titulo, mensagem=mensagem), codigo

    @app.errorhandler(400)
    def requisicao_invalida(_erro):
        return pagina(400, "Sessão expirada",
                      "Não foi possível confirmar o envio do formulário. "
                      "Volte, recarregue a página e tente novamente.")

    @app.errorhandler(404)
    def nao_encontrada(_erro):
        return pagina(404, "Página não encontrada",
                      "O endereço acessado não existe ou o protocolo não foi encontrado.")

    @app.errorhandler(413)
    def muito_grande(_erro):
        return pagina(413, "Envio muito grande",
                      "O formulário enviado passou do limite de 1 MB. Reduza o texto e tente novamente.")

    @app.errorhandler(ErroDeArmazenamento)
    def dados_indisponiveis(erro):
        log.error("Erro de armazenamento: %s", erro)
        return pagina(503, "Dados indisponíveis",
                      "Não foi possível acessar os dados do sistema agora. Nenhuma informação foi perdida. "
                      "Avise o responsável técnico e tente novamente mais tarde.")

    @app.errorhandler(500)
    def erro_interno(_erro):
        return pagina(500, "Erro inesperado",
                      "Algo deu errado do nosso lado. Tente novamente em alguns instantes.")
