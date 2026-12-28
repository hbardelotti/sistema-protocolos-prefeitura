"""Regras de negócio dos protocolos: abrir, consultar, analisar e responder."""
import os
import re
import secrets
import uuid
from datetime import date, datetime, timedelta, timezone

from flask import current_app

from .armazenamento import ErroDeArmazenamento, RepositorioJSON, proximo_numero

FUSO = timezone(timedelta(hours=-3))  # horário de Brasília (sem horário de verão)

SITUACOES = {
    "ABERTO": "Aberto",
    "EM_ANALISE": "Em análise",
    "DEFERIDO": "Deferido",
    "INDEFERIDO": "Indeferido",
}
FINAIS = ("DEFERIDO", "INDEFERIDO")
ALFABETO_CODIGO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # sem 0/O e 1/I, que se confundem
EMAIL = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NUMERO = re.compile(r"^(\d{4})/(\d{1,6})$")

AVISO_MUDOU = "Este protocolo mudou de situação. Confira os dados atualizados."


class DadosInvalidos(Exception):
    """Erros de preenchimento, por campo: {"campo": "mensagem"}."""

    def __init__(self, erros):
        super().__init__("Dados inválidos")
        self.erros = erros


class AcaoInvalida(Exception):
    """A ação não é permitida na situação atual do protocolo."""


class NaoEncontrado(Exception):
    """O protocolo não existe."""


def agora():
    """Único ponto de acesso à hora atual (substituído nos testes)."""
    return datetime.now(FUSO)


# ---------------------------------------------------------------- dados

def _caminho(nome):
    return os.path.join(current_app.config["DATA_DIR"], nome)


def _protocolos():
    return RepositorioJSON(_caminho("protocolos.json"), list)


def _sequencia():
    return RepositorioJSON(_caminho("sequencia.json"), dict)


def listar_assuntos():
    assuntos = RepositorioJSON(_caminho("assuntos.json"), list).ler()
    for assunto in assuntos:
        if not isinstance(assunto, dict) or not {"id", "nome", "setor", "prazo_dias"} <= assunto.keys():
            raise ErroDeArmazenamento("O arquivo assuntos.json tem um formato inesperado.")
    return assuntos


def _movimentacao(acao, situacao_nova, autor, texto=None):
    return {
        "data": agora().isoformat(timespec="seconds"),
        "acao": acao,
        "situacao_nova": situacao_nova,
        "autor": autor,
        "texto": texto,
    }


# ------------------------------------------------------------- entrada

def abrir(nome, email, assunto_id, descricao):
    nome = (nome or "").strip()
    email = (email or "").strip().lower()
    assunto_id = (assunto_id or "").strip()
    descricao = (descricao or "").strip()

    erros = {}
    if not 3 <= len(nome) <= 120:
        erros["nome"] = "Informe seu nome completo (de 3 a 120 caracteres)."
    if len(email) > 254 or not EMAIL.match(email):
        erros["email"] = "Informe um e-mail válido, como nome@exemplo.com."
    assunto = next((a for a in listar_assuntos() if a["id"] == assunto_id), None)
    if assunto is None:
        erros["assunto"] = "Escolha um assunto da lista."
    if len(descricao) < 20:
        erros["descricao"] = "Descreva o pedido com pelo menos 20 caracteres."
    elif len(descricao) > 2000:
        erros["descricao"] = "A descrição pode ter no máximo 2.000 caracteres."
    if erros:
        raise DadosInvalidos(erros)

    momento = agora()
    numero = f"{momento.year}/{proximo_numero(_sequencia(), momento.year):06d}"
    protocolo = {
        "id": uuid.uuid4().hex,
        "numero": numero,
        "codigo": "".join(secrets.choice(ALFABETO_CODIGO) for _ in range(8)),
        "nome": nome,
        "email": email,
        "assunto_id": assunto["id"],
        "assunto": assunto["nome"],
        "setor": assunto["setor"],
        "descricao": descricao,
        "situacao": "ABERTO",
        "criado_em": momento.isoformat(timespec="seconds"),
        "prazo_em": (momento.date() + timedelta(days=int(assunto["prazo_dias"]))).isoformat(),
        "encerrado_em": None,
        "resposta": None,
        "movimentacoes": [_movimentacao("Pedido aberto", "ABERTO", "Cidadão")],
    }
    with _protocolos().transacao() as protocolos:
        protocolos.append(protocolo)
    return protocolo


# ------------------------------------------------------------ consulta

def normalizar_numero(numero):
    """Aceita '2026/123' ou '2026/000123' e devolve '2026/000123' (ou None)."""
    correspondencia = NUMERO.match((numero or "").strip())
    if not correspondencia:
        return None
    return f"{correspondencia.group(1)}/{int(correspondencia.group(2)):06d}"


def consultar(numero, codigo):
    """Devolve o protocolo se número e código conferem; senão, None.

    Número inexistente e código errado têm o mesmo resultado, para não
    revelar quais números existem.
    """
    erros = {}
    if not (numero or "").strip():
        erros["numero"] = "Informe o número do protocolo."
    if not (codigo or "").strip():
        erros["codigo"] = "Informe o código de verificação."
    if erros:
        raise DadosInvalidos(erros)

    numero = normalizar_numero(numero)
    codigo = (codigo or "").strip().upper()
    if numero is None:
        return None
    for protocolo in _protocolos().ler():
        if protocolo["numero"] == numero:
            if secrets.compare_digest(protocolo["codigo"].encode(), codigo.encode()):
                return protocolo
            return None
    return None


# --------------------------------------------------------- atendimento

def listar(situacao=None):
    protocolos = _protocolos().ler()
    if situacao:
        protocolos = [p for p in protocolos if p["situacao"] == situacao]
    # Em andamento primeiro, do prazo mais próximo ao mais distante.
    return sorted(protocolos, key=lambda p: (p["situacao"] in FINAIS, p["prazo_em"], p["numero"]))


def contar_por_situacao():
    contagem = {codigo: 0 for codigo in SITUACOES}
    for protocolo in _protocolos().ler():
        contagem[protocolo["situacao"]] = contagem.get(protocolo["situacao"], 0) + 1
    return contagem


def obter(protocolo_id):
    for protocolo in _protocolos().ler():
        if protocolo["id"] == protocolo_id:
            return protocolo
    raise NaoEncontrado()


def _alterar(protocolo_id, situacao_esperada, alteracao):
    """Aplica a alteração dentro de uma transação, conferindo a situação."""
    with _protocolos().transacao() as protocolos:
        protocolo = next((p for p in protocolos if p["id"] == protocolo_id), None)
        if protocolo is None:
            raise NaoEncontrado()
        if protocolo["situacao"] != situacao_esperada:
            raise AcaoInvalida(AVISO_MUDOU)
        alteracao(protocolo)
        return protocolo


def iniciar_analise(protocolo_id, observacao=""):
    observacao = (observacao or "").strip()
    if len(observacao) > 1000:
        raise DadosInvalidos({"observacao": "A observação pode ter no máximo 1.000 caracteres."})

    def alteracao(protocolo):
        protocolo["situacao"] = "EM_ANALISE"
        protocolo["movimentacoes"].append(
            _movimentacao("Análise iniciada", "EM_ANALISE", "Atendimento", observacao or None)
        )

    return _alterar(protocolo_id, "ABERTO", alteracao)


def responder(protocolo_id, resultado, texto):
    resultado = (resultado or "").strip()
    texto = (texto or "").strip()
    erros = {}
    if resultado not in FINAIS:
        erros["resultado"] = "Escolha Deferido ou Indeferido."
    if len(texto) < 10:
        erros["texto"] = "Escreva a resposta ao cidadão com pelo menos 10 caracteres."
    elif len(texto) > 2000:
        erros["texto"] = "A resposta pode ter no máximo 2.000 caracteres."
    if erros:
        raise DadosInvalidos(erros)

    def alteracao(protocolo):
        momento = agora().isoformat(timespec="seconds")
        protocolo["situacao"] = resultado
        protocolo["encerrado_em"] = momento
        protocolo["resposta"] = {"resultado": resultado, "texto": texto, "data": momento}
        protocolo["movimentacoes"].append(
            _movimentacao(f"Resposta: {SITUACOES[resultado]}", resultado, "Atendimento")
        )

    return _alterar(protocolo_id, "EM_ANALISE", alteracao)


# --------------------------------------------------------------- prazo

def info_prazo(protocolo, hoje=None):
    """Texto do prazo e se está atrasado, para exibição."""
    if protocolo["situacao"] in FINAIS:
        return {"texto": "Encerrado", "atrasado": False}
    hoje = hoje or agora().date()
    dias = (date.fromisoformat(protocolo["prazo_em"]) - hoje).days
    if dias > 1:
        texto = f"Vence em {dias} dias"
    elif dias == 1:
        texto = "Vence amanhã"
    elif dias == 0:
        texto = "Vence hoje"
    else:
        texto = f"Atrasado há {-dias} dia" + ("s" if dias < -1 else "")
    return {"texto": texto, "atrasado": dias < 0}
