# Versão reduzida — Sistema de Protocolos em 2 páginas

| Campo | Valor |
|---|---|
| **Objetivo** | Ter um sistema executável localmente em que o cidadão abre e consulta pedidos e a prefeitura os analisa e responde, com os erros cruciais tratados. |
| **Depende de** | `context.md` (versão reduzida) |
| **Cobre** | Seções 2, 3 e 4 do `context.md` |
| **Commit** | `versao-reduzida: sistema de protocolos em 2 páginas` |

---

## 1. Contexto
O escopo completo (10 etapas, arquivado) foi reduzido para uma demonstração enxuta e funcional. Esta spec aproveita as decisões já tomadas (Flask, JSON com escrita atômica, numeração `AAAA/NNNNNN`, código de verificação, prazo por assunto, histórico de movimentações) e corta perfis, anexos, setores e telas administrativas.

## 2. Escopo

### 2.1 Inclui
- Página do Cidadão: abrir pedido e consultar pedido.
- Página de Atendimento: senha única, lista com filtro, detalhe, iniciar análise e responder.
- Armazenamento JSON seguro e os 11 tratamentos de erro da seção 4 do `context.md`.
- Visual simples em um único CSS.

### 2.2 Não inclui
Tudo o que está na seção 5 do `context.md`.

## 3. Entregáveis

| # | Arquivo | Conteúdo |
|---|---|---|
| E1 | `app/armazenamento.py` | `RepositorioJSON` (listar, obter, inserir, `transacao()`), escrita atômica, *lock* por arquivo, `ErroDeArmazenamento` para JSON corrompido; `proximo_numero(ano)`. |
| E2 | `app/protocolos.py` | `abrir()`, `consultar()`, `iniciar_analise()`, `responder()`, `listar()`, prazo e atraso, validações com erros por campo, `agora()` substituível nos testes. |
| E3 | `app/rotas.py` | `GET /`, `POST /abrir`, `POST /consultar`, `GET /atendimento`, `POST /atendimento/entrar`, `POST /atendimento/sair`, `POST /atendimento/<id>/analise`, `POST /atendimento/<id>/resposta`. |
| E4 | `app/__init__.py` | `create_app(config)`, CSRF, tratadores 400, 404, 413, 500 e 503. |
| E5 | `app/templates/` | `base.html`, `cidadao.html`, `atendimento.html`, `erro.html`. |
| E6 | `app/static/estilo.css` | Visual simples, variáveis de cor, foco visível, responsivo. |
| E7 | `data/assuntos.json` | 5 assuntos de exemplo com setor e prazo. |
| E8 | `tests/` | Testes de todos os critérios automatizados. |
| E9 | `README.md`, `requirements.txt`, `run.py` | Como instalar, rodar e testar. |

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | Pedido válido gera protocolo com número, código, prazo e histórico. | Teste: `POST /abrir` válido grava `AAAA/NNNNNN`, código de 8 caracteres, `ABERTO`, `prazo_em` correto e 1 movimentação; a página mostra número e código. |
| CA02 | Pedido inválido mostra erro por campo e não grava (E1). | Teste parametrizado: nome curto, e-mail inválido, assunto inexistente, descrição curta e longa. |
| CA03 | A numeração é sequencial e não repete sob concorrência (E5). | Teste: 20 *threads* geram 20 números distintos; dois pedidos seguidos geram `…/000001` e `…/000002`. |
| CA04 | A consulta mostra o andamento sem dados pessoais. | Teste: consulta com número e código corretos mostra a situação e o histórico, e não contém nome nem e-mail do solicitante. |
| CA05 | A consulta não revela se o número existe (E6). | Teste: número inexistente e código errado retornam a mesma mensagem. |
| CA06 | O atendimento exige senha (E8). | Teste: sem senha, a página não mostra protocolos; senha errada mostra erro; senha certa mostra a lista. |
| CA07 | O fluxo de saída funciona. | Teste: iniciar análise → `EM_ANALISE`; responder `DEFERIDO` com texto → final; a consulta do cidadão mostra a resposta. Cada ação acrescenta 1 movimentação. |
| CA08 | A resposta exige texto e resultado válidos. | Teste: texto com 9 caracteres ou resultado fora da lista é recusado, e a situação não muda. |
| CA09 | Ações fora da situação são recusadas sem efeito (E7). | Teste: responder um protocolo `ABERTO` ou iniciar análise de um `EM_ANALISE` mostra aviso e nada muda. |
| CA10 | JSON corrompido não é sobrescrito (E3). | Teste: com `protocolos.json` inválido, a página retorna 503 "Dados indisponíveis" e o arquivo continua igual. |
| CA11 | Falha na gravação preserva os dados (E4). | Teste: com `json.dump` forçado a falhar, o arquivo anterior continua íntegro. |
| CA12 | CSRF é exigido (E9). | Teste: `POST /abrir` sem token retorna 400. |
| CA13 | Erros 404, 413 e 500 usam páginas do sistema (E10, E11). | Teste: rota inexistente → 404; corpo maior que 1 MB → 413; exceção inesperada → 500 sem `Traceback`. |
| CA14 | Prazo e atraso aparecem no atendimento. | Teste: com relógio fixo depois do prazo, o protocolo aparece com "Atrasado". |
| CA15 | O filtro por situação funciona. | Teste: `?situacao=ABERTO` só lista protocolos abertos. |
| CA16 | O sistema roda localmente. | **Manual:** `python run.py` e as 2 páginas abrem em `http://127.0.0.1:5000`. |
| CA17 | O visual é simples, legível e responsivo. | **Manual:** as 2 páginas em 360 px e 1280 px, sem rolagem horizontal da página e com foco visível ao navegar com Tab. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_cidadao.py` | CA01, CA02, CA04, CA05, CA12 |
| `tests/test_atendimento.py` | CA06, CA07, CA08, CA09, CA14, CA15 |
| `tests/test_armazenamento.py` | CA03, CA10, CA11 |
| `tests/test_erros.py` | CA13 |

## 6. Definição de pronto
A versão está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro, a seção 8 do `context.md` foi atualizada e o commit `versao-reduzida: sistema de protocolos em 2 páginas` foi feito.
