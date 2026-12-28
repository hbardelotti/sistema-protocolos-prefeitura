# Sistema de Protocolos da Prefeitura

![Python](https://img.shields.io/badge/Python-3.11+-blue) ![Flask](https://img.shields.io/badge/Flask-3.1-black) ![Testes](https://img.shields.io/badge/pytest-33%20testes%20passando-green)

Sistema simples de **entrada e saída de pedidos** de uma prefeitura fictícia. O cidadão abre um pedido e recebe um número de protocolo; a prefeitura analisa e responde; o cidadão consulta o andamento e a resposta.

Projeto de demonstração desenvolvido com **SDD (Spec-Driven Development)**: o escopo está em [`context.md`](context.md) e os critérios de aceite em [`specs/versao-reduzida.md`](specs/versao-reduzida.md).

> Todos os dados são fictícios. O visual é inspirado no padrão gov.br, sem usar marcas oficiais.

## Páginas

| Página | Endereço | O que faz |
|---|---|---|
| **Cidadão** | `/` | Abrir um pedido (gera número, código de verificação e prazo) e consultar um pedido pelo número + código. |
| **Atendimento** | `/atendimento` | Com a senha de atendimento: lista com filtro por situação e prazo, detalhe com histórico, iniciar análise e responder (Deferido/Indeferido). |

Situações: `Aberto` → `Em análise` → `Deferido` ou `Indeferido`.

## Como rodar

Requisitos: **Python 3.11 ou superior**.

**Windows (PowerShell)**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python run.py
```

**Linux / macOS**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python run.py
```

Abra **http://127.0.0.1:5000** no navegador.

- Senha da página de Atendimento: **`atendimento123`**.
- Para trocar a senha, defina a variável de ambiente `SENHA_ATENDIMENTO` antes de rodar (PowerShell: `$env:SENHA_ATENDIMENTO="nova-senha"`; Linux/macOS: `export SENHA_ATENDIMENTO=nova-senha`).
- Para manter as sessões ao reiniciar o servidor, defina também `SECRET_KEY`.
- Para ver detalhes técnicos de erros durante o desenvolvimento: `FLASK_DEBUG=1`.

## Como testar

```bash
pytest
```

Os testes usam uma pasta temporária e não mexem nos dados reais.

## Dados

Ficam na pasta `data/`, em JSON:

| Arquivo | Conteúdo |
|---|---|
| `assuntos.json` | Assuntos disponíveis, com setor e prazo em dias (pode ser editado à mão). |
| `protocolos.json` | Protocolos e histórico (criado ao abrir o primeiro pedido). |
| `sequencia.json` | Último número emitido por ano. |

Para recomeçar do zero, apague `protocolos.json` e `sequencia.json` com o servidor desligado.

## Erros tratados

- Formulários inválidos mostram a mensagem no campo e não gravam nada.
- Arquivo de dados corrompido **não é sobrescrito**: o sistema mostra "Dados indisponíveis" e registra o problema no log.
- Gravação atômica: uma falha no meio da gravação não deixa o arquivo pela metade.
- Pedidos simultâneos não repetem número nem perdem registros.
- A consulta não revela se um número de protocolo existe.
- Ações fora da situação (ex.: duas pessoas respondendo ao mesmo tempo) são recusadas com aviso.
- Proteção CSRF em todos os formulários; páginas próprias para 400, 404, 413, 500 e 503.

## Estrutura

```
app/
  __init__.py       fábrica da aplicação, CSRF e páginas de erro
  config.py         configuração
  rotas.py          as 2 páginas e suas ações
  protocolos.py     regras: abrir, consultar, analisar, responder, prazo
  armazenamento.py  leitura e gravação segura dos JSON
  templates/        base, cidadao, atendimento, erro, macros
  static/estilo.css
data/               arquivos JSON
tests/              testes automatizados (pytest)
specs/              spec da versão reduzida
arquivo-escopo-completo/  escopo original de 10 etapas (referência)
```

## Limitações conhecidas

Senha única para o atendimento (sem usuários individuais), sem limite de tentativas de senha, sem anexos, sem envio de e-mail e sem banco de dados. Essas evoluções estão especificadas em `arquivo-escopo-completo/`.


---

Desenvolvido por **Henrique Ribeiro Bardelotti** — estudante de Análise e Desenvolvimento de Sistemas na Fatec Taquaritinga. A ideia nasceu do meu trabalho com trâmites administrativos no serviço público municipal.
[LinkedIn](https://linkedin.com/in/henrique-r-2b9874138)
