"""Acesso aos arquivos JSON.

É o único módulo que lê ou grava arquivos de dados. Garante:
- escrita atômica (arquivo temporário + os.replace): uma falha no meio
  da gravação nunca deixa o arquivo pela metade;
- lock por arquivo: requisições simultâneas não perdem registros;
- arquivo corrompido nunca é sobrescrito.
"""
import json
import os
import tempfile
import threading
from contextlib import contextmanager


class ErroDeArmazenamento(Exception):
    """Os dados não puderam ser lidos ou gravados."""


_locks = {}
_guarda_locks = threading.Lock()


def _lock_do_arquivo(caminho):
    chave = os.path.abspath(caminho)
    with _guarda_locks:
        if chave not in _locks:
            _locks[chave] = threading.RLock()
        return _locks[chave]


class RepositorioJSON:
    def __init__(self, caminho, padrao=list):
        self.caminho = caminho
        self.padrao = padrao  # tipo esperado: list ou dict
        self._lock = _lock_do_arquivo(caminho)

    def _ler(self):
        if not os.path.exists(self.caminho):
            return self.padrao()
        nome = os.path.basename(self.caminho)
        try:
            with open(self.caminho, encoding="utf-8") as arquivo:
                dados = json.load(arquivo)
        except (json.JSONDecodeError, UnicodeDecodeError) as erro:
            raise ErroDeArmazenamento(f"O arquivo de dados {nome} está corrompido.") from erro
        except OSError as erro:
            raise ErroDeArmazenamento(f"Não foi possível ler {nome}.") from erro
        if not isinstance(dados, self.padrao):
            raise ErroDeArmazenamento(f"O arquivo de dados {nome} tem um formato inesperado.")
        return dados

    def _gravar(self, dados):
        pasta = os.path.dirname(self.caminho)
        os.makedirs(pasta, exist_ok=True)
        descritor, temporario = tempfile.mkstemp(dir=pasta, prefix=".tmp-", suffix=".json")
        try:
            with os.fdopen(descritor, "w", encoding="utf-8") as arquivo:
                json.dump(dados, arquivo, ensure_ascii=False, indent=2)
                arquivo.flush()
                os.fsync(arquivo.fileno())
            os.replace(temporario, self.caminho)
        except BaseException as erro:
            try:
                os.remove(temporario)
            except OSError:
                pass
            if isinstance(erro, OSError):
                nome = os.path.basename(self.caminho)
                raise ErroDeArmazenamento(f"Não foi possível gravar {nome}.") from erro
            raise

    def ler(self):
        with self._lock:
            return self._ler()

    @contextmanager
    def transacao(self):
        """Lê os dados, entrega para alteração e grava ao final.

        Se ocorrer qualquer exceção dentro do bloco, nada é gravado.
        """
        with self._lock:
            dados = self._ler()
            yield dados
            self._gravar(dados)


def proximo_numero(repositorio_sequencia, ano):
    """Reserva e devolve o próximo número sequencial do ano (1, 2, 3...)."""
    with repositorio_sequencia.transacao() as sequencia:
        chave = str(ano)
        atual = sequencia.get(chave, 0)
        if not isinstance(atual, int) or atual < 0:
            raise ErroDeArmazenamento("O arquivo de sequência tem um valor inválido.")
        sequencia[chave] = atual + 1
        return atual + 1
