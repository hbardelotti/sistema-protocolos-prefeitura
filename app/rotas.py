"""Rotas: página do Cidadão (/) e página de Atendimento (/atendimento)."""
import secrets

from flask import (Blueprint, abort, current_app, flash, redirect, render_template,
                   request, session, url_for)

from . import protocolos as servico
from .protocolos import AcaoInvalida, DadosInvalidos, NaoEncontrado

bp = Blueprint("principal", __name__)

MSG_NAO_ENCONTRADO = ("Não encontramos um protocolo com esse número e código. "
                      "Confira os dados no comprovante e tente novamente.")


# ------------------------------------------------------------- Cidadão

def _pagina_cidadao(status=200, **contexto):
    contexto.setdefault("form", {})
    contexto.setdefault("erros", {})
    contexto.setdefault("form_consulta", {})
    contexto.setdefault("erros_consulta", {})
    return render_template(
        "cidadao.html",
        assuntos=servico.listar_assuntos(),
        criado=session.pop("protocolo_criado", None),
        **contexto,
    ), status


@bp.get("/")
def cidadao():
    return _pagina_cidadao()


@bp.post("/abrir")
def abrir():
    form = request.form
    try:
        protocolo = servico.abrir(form.get("nome"), form.get("email"),
                                  form.get("assunto"), form.get("descricao"))
    except DadosInvalidos as erro:
        return _pagina_cidadao(400, form=form, erros=erro.erros)
    session["protocolo_criado"] = {
        "numero": protocolo["numero"],
        "codigo": protocolo["codigo"],
        "assunto": protocolo["assunto"],
        "prazo_em": protocolo["prazo_em"],
    }
    return redirect(url_for("principal.cidadao") + "#confirmacao")


@bp.post("/consultar")
def consultar():
    form = request.form
    try:
        protocolo = servico.consultar(form.get("numero"), form.get("codigo"))
    except DadosInvalidos as erro:
        return _pagina_cidadao(400, form_consulta=form, erros_consulta=erro.erros)
    if protocolo is None:
        return _pagina_cidadao(form_consulta={"numero": form.get("numero", "")},
                               consulta_erro=MSG_NAO_ENCONTRADO)
    return _pagina_cidadao(consulta=protocolo)


# --------------------------------------------------------- Atendimento

def _autenticado():
    return session.get("atendimento") is True


def _pagina_atendimento(status=200, selecionado_id=None, **contexto):
    if not _autenticado():
        return render_template("atendimento.html", autenticado=False, **contexto), status
    situacao = request.args.get("situacao")
    if situacao not in servico.SITUACOES:
        situacao = None
    selecionado_id = selecionado_id or request.args.get("id")
    selecionado = None
    if selecionado_id:
        try:
            selecionado = servico.obter(selecionado_id)
        except NaoEncontrado:
            abort(404)
    contexto.setdefault("form", {})
    contexto.setdefault("erros", {})
    return render_template(
        "atendimento.html",
        autenticado=True,
        lista=servico.listar(situacao),
        contagem=servico.contar_por_situacao(),
        filtro=situacao,
        selecionado=selecionado,
        **contexto,
    ), status


@bp.get("/atendimento")
def atendimento():
    return _pagina_atendimento()


@bp.post("/atendimento/entrar")
def entrar():
    senha = request.form.get("senha", "")
    correta = current_app.config["SENHA_ATENDIMENTO"]
    if not secrets.compare_digest(senha.encode(), correta.encode()):
        return _pagina_atendimento(401, erro_senha="Senha incorreta.")
    session.clear()  # nova sessão ao entrar
    session["atendimento"] = True
    return redirect(url_for("principal.atendimento"))


@bp.post("/atendimento/sair")
def sair():
    session.clear()
    flash("Você saiu do atendimento.", "info")
    return redirect(url_for("principal.atendimento"))


def _executar(protocolo_id, acao, mensagem_sucesso):
    if not _autenticado():
        flash("Entre com a senha de atendimento para continuar.", "aviso")
        return redirect(url_for("principal.atendimento"))
    try:
        protocolo = acao()
    except DadosInvalidos as erro:
        return _pagina_atendimento(400, selecionado_id=protocolo_id, form=request.form, erros=erro.erros)
    except AcaoInvalida as erro:
        flash(str(erro), "aviso")
        return redirect(url_for("principal.atendimento", id=protocolo_id))
    except NaoEncontrado:
        abort(404)
    flash(mensagem_sucesso.format(numero=protocolo["numero"]), "sucesso")
    return redirect(url_for("principal.atendimento", id=protocolo_id))


@bp.post("/atendimento/<protocolo_id>/analise")
def iniciar_analise(protocolo_id):
    return _executar(
        protocolo_id,
        lambda: servico.iniciar_analise(protocolo_id, request.form.get("observacao")),
        "Análise do protocolo {numero} iniciada.",
    )


@bp.post("/atendimento/<protocolo_id>/resposta")
def responder(protocolo_id):
    return _executar(
        protocolo_id,
        lambda: servico.responder(protocolo_id, request.form.get("resultado"), request.form.get("texto")),
        "Resposta registrada. O protocolo {numero} foi encerrado.",
    )
