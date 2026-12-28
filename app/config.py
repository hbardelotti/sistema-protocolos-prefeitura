"""Configuração da aplicação."""
import os
import secrets

PASTA_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SENHA_PADRAO = "atendimento123"


class Config:
    # Sem SECRET_KEY no ambiente, gera uma chave aleatória a cada execução:
    # é seguro, mas as sessões abertas se perdem quando o servidor reinicia.
    SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
    SENHA_ATENDIMENTO = os.environ.get("SENHA_ATENDIMENTO", SENHA_PADRAO)

    DATA_DIR = os.path.join(PASTA_PROJETO, "data")
    MAX_CONTENT_LENGTH = 1024 * 1024  # 1 MB por requisição

    NOME_PREFEITURA = "Prefeitura Municipal de Exemplo"
    NOME_SISTEMA = "Sistema de Protocolos"

    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
