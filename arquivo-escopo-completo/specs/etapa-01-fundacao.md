# Etapa 01 — Fundação do projeto

| Campo | Valor |
|---|---|
| **Objetivo** | Ter o esqueleto do monolito Flask rodando localmente, com estrutura de pastas, configuração, testes automatizados e o primeiro commit. |
| **Bloco** | 1 · Fundação |
| **Depende de** | — |
| **Cobre** | RNF07 (base de RNF02 e RNF08) |
| **Commit** | `etapa-01: fundação do projeto` |

---

## 1. Contexto
É o ponto de partida. Nenhuma regra de negócio entra aqui: o objetivo é que todas as etapas seguintes encontrem o mesmo esqueleto, a mesma forma de configurar a aplicação e a mesma forma de testar. A fábrica `create_app()` existe desde já para que os testes possam subir a aplicação com uma configuração isolada, sem tocar na pasta `data/` real.

**Pré-requisitos do ambiente:** Python 3.11 ou superior e Git instalados.

## 2. Escopo

### 2.1 Inclui
- Estrutura de pastas da seção 8.4 do `context.md`.
- `requirements.txt`, ambiente virtual, configuração e fábrica da aplicação.
- Duas rotas públicas (`/` e `/saude`) e a página de erro 404.
- Templates mínimos, ainda sem visual.
- Testes com `pytest`, `README.md`, `.gitignore` e repositório Git.

### 2.2 Não inclui
- Arquivos JSON, esquemas, repositórios e regras de situação → Etapa 2.
- Cabeçalho, rodapé, cores e componentes gov.br → Etapa 3.
- Login, sessão, perfis e CSRF → Etapa 4.

## 3. Entregáveis

### E1 — Estrutura de pastas
Pastas sem conteúdo recebem um `.gitkeep` vazio.

```
protocolo-prefeitura/
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── rotas/
│   │   ├── __init__.py
│   │   └── publico.py
│   ├── servicos/         (.gitkeep)
│   ├── repositorios/     (.gitkeep)
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   └── erros/404.html
│   └── static/css/govbr.css   (vazio; preenchido na Etapa 3)
├── data/                 (.gitkeep)
├── uploads/              (.gitkeep)
├── tests/
│   ├── conftest.py
│   └── test_fundacao.py
├── specs/                (specs já existentes)
├── docs/                 (.gitkeep)
├── .gitignore
├── requirements.txt
├── README.md
├── run.py
└── context.md
```

### E2 — Dependências
- `requirements.txt` com versões fixadas (`==`): `Flask` da série 3.x e `pytest` da série 8.x.
- Ambiente virtual em `.venv/`, não versionado.

### E3 — Configuração (`app/config.py`)

| Chave | Valor |
|---|---|
| `SECRET_KEY` | Lida da variável de ambiente `SECRET_KEY`. Se ausente, usa um valor fixo de desenvolvimento e **registra um aviso no log**. |
| `NOME_PREFEITURA` | `"Prefeitura Municipal de Exemplo"` |
| `NOME_SISTEMA` | `"Sistema de Protocolos"` |
| `DATA_DIR` | Caminho absoluto de `data/`. |
| `UPLOAD_DIR` | Caminho absoluto de `uploads/`. |
| `MAX_CONTENT_LENGTH` | 16 MB por requisição (3 anexos de até 5 MB + formulário; o limite por arquivo é aplicado na Etapa 5). |

A classe `ConfigTeste` herda da configuração padrão, define `TESTING = True` e recebe `DATA_DIR` e `UPLOAD_DIR` apontando para pastas temporárias criadas pelo teste.

### E4 — Fábrica da aplicação (`app/__init__.py`)
- `create_app(config=None)` cria a instância Flask, carrega a configuração (padrão ou a recebida), garante que `DATA_DIR` e `UPLOAD_DIR` existem, registra o Blueprint `publico` e o tratador de erro 404.
- `NOME_PREFEITURA` e `NOME_SISTEMA` ficam disponíveis em todos os templates (context processor).
- Importar o módulo não executa nada além de definições.

### E5 — Rotas (`app/rotas/publico.py`, Blueprint `publico`)

| Método | Rota | Resposta |
|---|---|---|
| GET | `/` | `index.html` com o título "Sistema de Protocolos". |
| GET | `/saude` | JSON `{"status": "ok"}`, código 200. |

### E6 — Templates mínimos
- `base.html`: HTML5 com `lang="pt-BR"`, `<meta charset="utf-8">`, `<meta name="viewport" content="width=device-width, initial-scale=1">`, link para `govbr.css` via `url_for`, `<title>` no formato `{% block titulo %}{% endblock %} · {{ NOME_SISTEMA }}`, um `<main id="conteudo">` com o bloco `conteudo`.
- `index.html`: herda de `base.html` e mostra `NOME_SISTEMA` em um `<h1>`.
- `erros/404.html`: herda de `base.html` e mostra "Página não encontrada" em um `<h1>`, com link para a página inicial.

### E7 — Ponto de entrada (`run.py`)
Cria a aplicação com `create_app()` e, quando executado diretamente, sobe o servidor em `127.0.0.1:5000` com `debug=True`.

### E8 — Testes
- `tests/conftest.py`: *fixtures* `app` (criada com `ConfigTeste` e pastas em `tmp_path`) e `client`.
- `tests/test_fundacao.py`: testes de CA03 a CA06.

### E9 — Arquivos de projeto
- `.gitignore`: `.venv/`, `__pycache__/`, `*.pyc`, `.env`, `.pytest_cache/`, `uploads/*` (exceto `uploads/.gitkeep`).
- `README.md`: o que é o projeto, como criar o ambiente virtual (Windows e Linux/macOS), instalar dependências, rodar o servidor e rodar os testes.

### E10 — Versionamento
- Repositório Git na raiz do projeto, com o commit `etapa-01: fundação do projeto`.

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | As dependências instalam sem erro em um ambiente virtual novo. | **Manual:** `python -m venv .venv`, ativar, `pip install -r requirements.txt` termina sem erro. |
| CA02 | O servidor sobe localmente. | **Manual:** `python run.py` mostra `http://127.0.0.1:5000` sem exceções. |
| CA03 | A página inicial responde. | Teste: `GET /` retorna 200 e o HTML contém "Sistema de Protocolos". |
| CA04 | A rota de saúde responde em JSON. | Teste: `GET /saude` retorna 200 e `response.get_json() == {"status": "ok"}`. |
| CA05 | Rotas inexistentes usam a página 404 do sistema. | Teste: `GET /nao-existe` retorna 404 e o HTML contém "Página não encontrada". |
| CA06 | O HTML base tem o mínimo de acessibilidade. | Teste: a página inicial contém `lang="pt-BR"`, a meta `viewport` e um `<main`. |
| CA07 | Os testes usam pastas isoladas. | Teste: após rodar os testes, a pasta `data/` do projeto continua só com `.gitkeep`. |
| CA08 | A estrutura de pastas corresponde à E1. | **Manual:** comparar a árvore de arquivos com a E1. |
| CA09 | Nada local foi versionado. | **Manual:** `git ls-files` não lista `.venv/`, `__pycache__/` nem arquivos em `uploads/` além de `.gitkeep`. |
| CA10 | O commit da etapa existe. | **Manual:** `git log --oneline` mostra `etapa-01: fundação do projeto`. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_fundacao.py` | CA03, CA04, CA05, CA06, CA07 |

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-01: fundação do projeto` foi feito.
