# Etapa 03 — Fundação visual inspirada no gov.br

| Campo | Valor |
|---|---|
| **Objetivo** | Ter o layout base e uma biblioteca de componentes visuais reutilizáveis, inspirados no gov.br, acessíveis e responsivos, prontos para todas as telas seguintes. |
| **Bloco** | 1 · Fundação |
| **Depende de** | Etapas 01 e 02 |
| **Cobre** | RNF01 · RNF02 (base visual) |
| **Commit** | `etapa-03: fundação visual gov.br` |

---

## 1. Contexto
As telas das Etapas 04 a 09 precisam de formulários, tabelas, alertas e *tags* de situação. Se cada tela estilizar seus próprios elementos, o visual diverge e a acessibilidade fica por conta de cada página. Esta etapa cria **uma única fonte** de estilo (`govbr.css`, com variáveis) e **uma única forma** de montar componentes (macros Jinja). Daqui em diante, nenhuma tela escreve CSS próprio.

Recebe da Etapa 01: `base.html`, `govbr.css` vazio e as variáveis `NOME_PREFEITURA` e `NOME_SISTEMA` disponíveis nos templates. Recebe da Etapa 02: as constantes `ROTULOS` das situações, usadas nas *tags*.

**Identidade:** o visual é *inspirado* no gov.br. Não se usa a marca, o logotipo nem o brasão oficiais do gov.br ou de prefeituras reais. O cabeçalho mostra o nome fictício configurado.

## 2. Escopo

### 2.1 Inclui
- Variáveis de design (cores, tipografia, espaçamentos, bordas, sombras).
- Layout base: link "Ir para o conteúdo", cabeçalho, área de menu, *breadcrumb*, alertas de mensagens, conteúdo e rodapé.
- Macros dos componentes e a página de vitrine `/componentes`.
- Páginas de erro 403, 404 e 500 no novo layout.
- Estilos de impressão para os comprovantes.

### 2.2 Não inclui
- Itens do menu por perfil → Etapa 04.
- Telas de negócio → Etapas 04 a 09.
- Revisão completa de acessibilidade de todas as telas → Etapa 10.

## 3. Entregáveis

### E1 — Variáveis (`app/static/css/govbr.css`, bloco `:root`)

| Grupo | Variáveis mínimas |
|---|---|
| Cores | `--cor-primaria: #1351B4`, `--cor-primaria-escura: #0C326F`, `--cor-rodape: #071D41`, `--cor-texto: #333333`, `--cor-texto-suave`, `--cor-fundo: #FFFFFF`, `--cor-fundo-suave: #F8F8F8`, `--cor-borda`, `--cor-sucesso`, `--cor-aviso`, `--cor-erro`, `--cor-info` (e as versões de fundo claro de cada uma) |
| Tipografia | `--fonte: "Rawline", "Raleway", system-ui, sans-serif`, tamanhos `--texto-p` a `--texto-xl`, `--peso-normal`, `--peso-forte` |
| Espaço | `--esp-1` a `--esp-6` (escala de 4 px: 4, 8, 16, 24, 32, 48) |
| Forma | `--raio`, `--sombra` |

Nenhuma cor em hexadecimal fora do bloco `:root`. Sem CDN e sem fontes baixadas da internet.

### E2 — Layout (`app/templates/base.html`)
Ordem dos elementos:
1. Link "Ir para o conteúdo" (`href="#conteudo"`), visível ao receber foco.
2. `<header>` com `NOME_PREFEITURA`, `NOME_SISTEMA` (link para `/`) e o bloco `menu` (vazio nesta etapa).
3. `<nav aria-label="Trilha de navegação">` com o *breadcrumb*, quando a página o definir.
4. Mensagens `flash` renderizadas com a macro `alerta` (categorias `sucesso`, `aviso`, `erro`, `info`).
5. `<main id="conteudo">` com o bloco `conteudo`.
6. `<footer>` escuro com `NOME_PREFEITURA` e o aviso "Sistema de demonstração — dados fictícios".

Grade responsiva por CSS Grid/Flexbox, com largura máxima do conteúdo de 1200 px e margens laterais de 16 px no celular.

### E3 — Macros (`app/templates/macros/componentes.html`)

| Macro | Parâmetros principais | Regras |
|---|---|---|
| `botao(texto, tipo="primario", submit=True, href=None)` | `primario`, `secundario`, `perigo` | `<a>` quando houver `href`; `<button>` nos demais casos. |
| `campo(nome, rotulo, tipo="text", valor="", erro=None, ajuda=None, obrigatorio=False, opcoes=None)` | `text`, `email`, `password`, `textarea`, `select`, `file` | `<label for>` sempre ligado ao `id`; erro ligado por `aria-describedby` com `aria-invalid="true"`; obrigatório marcado com texto, não só com cor. |
| `alerta(mensagem, categoria="info")` | 4 categorias | `role="alert"` para erro e `role="status"` para as demais; ícone ou prefixo textual além da cor. |
| `tag_situacao(situacao)` | código da situação | Mostra o rótulo de `ROTULOS`; uma cor por situação. |
| `tabela(colunas, linhas, legenda)` | — | `<caption>`, `<th scope="col">`; rolagem horizontal só dentro da tabela no celular. |
| `cartao(titulo)` | usado com `{% call %}` | — |
| `breadcrumb(itens)` | lista de `(texto, url)` | O último item tem `aria-current="page"` e não é link. |
| `paginacao(pagina, total_paginas, url)` | — | Links "Anterior" e "Próxima" com rótulos claros. |

### E4 — Estados de interação
- Todo elemento focável tem `:focus-visible` com contorno de pelo menos 2 px e contraste adequado.
- `:hover` nos botões e links, sem depender só de cor para indicar link no texto (sublinhado).

### E5 — Impressão (`@media print`)
- Esconde menu, *breadcrumb*, botões e rodapé; mostra o conteúdo em preto sobre branco.
- Classes utilitárias `.so-tela` e `.so-impressao`.

### E6 — Vitrine (`GET /componentes`, Blueprint `publico`)
Página que mostra todos os componentes da E3 em todas as variações, as 8 *tags* de situação, um formulário de exemplo com erro de validação e uma tabela com 5 linhas. Serve de referência visual e de teste.

### E7 — Páginas de erro
`erros/403.html`, `erros/404.html` e `erros/500.html` no layout novo, cada uma com título, explicação curta e link para a página inicial. Os tratadores 403 e 500 são registrados na fábrica.

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | Todas as cores vêm das variáveis. | Teste: nenhuma cor hexadecimal aparece em `govbr.css` fora do bloco `:root`. |
| CA02 | Os pares de cor usados para texto têm contraste mínimo de 4,5:1. | Teste: lê as variáveis de `:root` e calcula o contraste (fórmula WCAG) de: texto/fundo, texto/fundo-suave, primária/fundo, branco/primária, branco/rodapé, e texto de cada alerta e *tag* sobre seu fundo. |
| CA03 | O layout tem os marcos de navegação. | Teste: `GET /` contém o link "Ir para o conteúdo" apontando para `#conteudo`, `<header>`, `<main id="conteudo">` e `<footer>`, nessa ordem. |
| CA04 | A vitrine mostra todos os componentes. | Teste: `GET /componentes` retorna 200 e contém as 8 situações rotuladas, os 3 tipos de botão, as 4 categorias de alerta e uma `<caption>`. |
| CA05 | Campos de formulário são acessíveis. | Teste: na vitrine, todo `<input>`, `<select>` e `<textarea>` tem um `<label for>` correspondente, e o campo com erro tem `aria-invalid="true"` e `aria-describedby` apontando para a mensagem. |
| CA06 | O *breadcrumb* marca a página atual. | Teste: o último item da trilha da vitrine tem `aria-current="page"`. |
| CA07 | Há foco visível. | Teste: `govbr.css` contém regra `:focus-visible` com `outline`. **Manual:** navegar a vitrine só com Tab mostra onde está o foco em todos os elementos. |
| CA08 | O layout é responsivo. | **Manual:** no modo responsivo do navegador, a vitrine em 360 px e em 1280 px não tem rolagem horizontal da página (a tabela rola só dentro de si). |
| CA09 | A impressão esconde o que não é conteúdo. | **Manual:** visualização de impressão da vitrine não mostra menu, botões nem rodapé. |
| CA10 | As páginas de erro usam o layout. | Teste: 403, 404 e 500 retornam o código correto e contêm `<header>` e o link para a página inicial. |
| CA11 | Não há marcas oficiais nem recursos externos. | Teste: o HTML de `/` e `/componentes` não contém `http://` nem `https://` em `src` ou `href` de folhas de estilo, scripts ou imagens. **Manual:** nenhum logotipo oficial na pasta `static/`. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_visual.py` | CA01, CA02, CA03, CA04, CA05, CA06, CA07 (parte automática), CA10, CA11 (parte automática) |

O teste de contraste implementa a fórmula de luminância relativa da WCAG 2.1, sem dependência externa. A análise de HTML usa `html.parser` da biblioteca padrão.

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-03: fundação visual gov.br` foi feito.
