# Etapa 05 — Entrada do pedido

| Campo | Valor |
|---|---|
| **Objetivo** | Permitir que o cidadão abra um protocolo com assunto, descrição e anexos, recebendo número, código de verificação, prazo previsto e comprovante de abertura. |
| **Bloco** | 2 · Entrada |
| **Depende de** | Etapas 02, 03 e 04 |
| **Cobre** | RF04, RF05, RF06, RF07, RF08 · RNF04 · RNF06 · RNF08 (anexos) |
| **Commit** | `etapa-05: entrada do pedido` |

---

## 1. Contexto
É a **entrada** do fluxo: o momento em que um pedido passa a existir oficialmente. Tudo o que acontece depois (triagem, análise, decisão, consulta) depende do que é gravado aqui: número único, código para a consulta pública, prazo e a primeira movimentação da linha do tempo.

Recebe da Etapa 02: `gerar_numero()`, `calcular_prazo()`, `registrar_abertura()`, o repositório de protocolos e o relógio. Recebe da Etapa 03: macros de formulário e estilos de impressão. Recebe da Etapa 04: `@requer_perfil("cidadao")`, `g.usuario` e o CSRF.

## 2. Escopo

### 2.1 Inclui
- Serviço de abertura de protocolo e serviço de anexos.
- Formulário de abertura, comprovante de abertura e download protegido de anexos.
- Item "Novo protocolo" no menu do cidadão.

### 2.2 Não inclui
- Lista "Meus protocolos" e página de detalhe com linha do tempo → Etapa 08.
- Envio de anexos na resposta a um complemento → Etapa 07 (reutiliza o serviço de anexos desta etapa).
- Consulta pública → Etapa 08.

## 3. Entregáveis

### E1 — Serviço de anexos (`app/servicos/anexos.py`)
- `validar(arquivos) -> lista de erros`, aplicado **antes** de qualquer gravação:

| Regra | Valor |
|---|---|
| Quantidade | No máximo 3 por envio (zero é permitido). |
| Tipos | PDF, JPG/JPEG e PNG. |
| Conferência | Extensão **e** assinatura dos primeiros bytes: PDF `%PDF-`, PNG `\x89PNG\r\n\x1a\n`, JPG `\xFF\xD8\xFF`. |
| Tamanho | No máximo 5 MB por arquivo; arquivo vazio é recusado. |

- `salvar(arquivos, protocolo_id, usuario, movimentacao_id) -> lista de anexos`: grava em `UPLOAD_DIR/<protocolo_id>/<uuid>.<ext>` (o nome original nunca é usado no disco) e devolve os registros no formato do esquema da Etapa 02.
- `caminho_do_anexo(protocolo, anexo_id)`: resolve o caminho e garante que ele está dentro de `UPLOAD_DIR`.

### E2 — Serviço de abertura (`app/servicos/protocolos.py`)
`abrir_protocolo(solicitante, assunto_id, descricao, arquivos) -> protocolo`

| Passo | Regra |
|---|---|
| 1. Validar | Assunto existe e está ativo; descrição de 20 a 2.000 caracteres; anexos válidos (E1). Qualquer erro → `DadosInvalidos` com erros por campo, **sem** consumir número. |
| 2. Identificar | `numero = gerar_numero()`; `codigo_verificacao` com 8 caracteres de `ABCDEFGHJKLMNPQRSTUVWXYZ23456789` (sem caracteres ambíguos), gerado com `secrets`. |
| 3. Prazo | `prazo_em = calcular_prazo(hoje, assunto.prazo_dias)`. |
| 4. Montar | `situacao = ABERTO`, `setor_atual_id = null`, `novidade_cidadao = false`. |
| 5. Linha do tempo | `registrar_abertura()` cria a movimentação `ABRIR`; os anexos ficam vinculados a ela. |
| 6. Gravar | Salva os anexos e insere o protocolo. Se a inserção falhar, os arquivos salvos são apagados. |

Uma falha depois do passo 2 pode deixar uma lacuna na numeração. Isso é aceito e registrado aqui; nunca se reutiliza um número.

### E3 — Formulário de abertura (`GET/POST /cidadao/protocolos/novo`)
- Campos: assunto (`select` com os assuntos ativos, mostrando o prazo, ex.: "Poda ou remoção de árvore — prazo de 15 dias"), descrição (`textarea` com contador de limite informado em texto) e anexos (`file`, `multiple`, `accept=".pdf,.jpg,.jpeg,.png"`).
- Texto de ajuda com os limites dos anexos.
- Os dados do solicitante vêm da sessão e são mostrados apenas para leitura (nome e CPF), sem campo editável.
- Erro: o formulário volta com mensagem por campo e mantém assunto e descrição.
- Sucesso: redireciona para o comprovante com a mensagem "Protocolo 2026/000001 aberto com sucesso".

### E4 — Comprovante de abertura (`GET /cidadao/protocolos/<id>/comprovante`)
- Mostra: nome da prefeitura, título "Comprovante de abertura de protocolo", número, código de verificação, data e hora de abertura, solicitante (nome), assunto, prazo previsto, descrição, lista de anexos (nome e tamanho) e a orientação "Guarde o número e o código de verificação para consultar o andamento".
- Botão "Imprimir ou salvar em PDF" (`type="button"`, chama `window.print()`), escondido na impressão.
- Só o cidadão dono do protocolo acessa; outro cidadão recebe 404 (não revela que o protocolo existe).

### E5 — Download de anexos (`GET /anexos/<protocolo_id>/<anexo_id>`, Blueprint `anexos`)
- Acesso: o cidadão dono do protocolo e qualquer usuário interno (atendente, servidor, admin). Os demais recebem 404; sem login, redireciona para `/entrar`.
- Envia com `as_attachment=True` e `download_name` igual ao nome original.
- A pasta `uploads/` **não** é exposta como estática.

### E6 — Menu
Acrescenta "Novo protocolo" ao menu do cidadão.

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | Um pedido válido vira um protocolo completo. | Teste: `POST` com assunto, descrição e 1 PDF grava um protocolo com número `AAAA/NNNNNN`, código de 8 caracteres do alfabeto permitido, `situacao = ABERTO`, `prazo_em` correto e 1 anexo. |
| CA02 | A abertura gera a primeira movimentação. | Teste: o protocolo novo tem exatamente 1 movimentação, com ação `ABRIR`, situação anterior `null`, nova `ABERTO` e `usuario_id` do cidadão; o anexo tem `movimentacao_id` dela. |
| CA03 | Números são sequenciais entre pedidos. | Teste: dois pedidos seguidos recebem `…/000001` e `…/000002`. |
| CA04 | Pedido inválido não grava nada nem consome número. | Teste parametrizado: assunto inexistente, assunto inativo, descrição com 19 caracteres e com 2.001 caracteres retornam o formulário com erro; `protocolos.json` e `sequencia.json` não mudam. |
| CA05 | Anexos fora das regras são recusados. | Teste parametrizado: 4 arquivos, `.exe`, arquivo `.pdf` com conteúdo de texto (assinatura errada), arquivo vazio e PDF de 5 MB + 1 byte são recusados com mensagem; nada é salvo em `uploads/`. |
| CA06 | Anexos são guardados com nome seguro. | Teste: um anexo enviado como `../../etc/senha.pdf` é salvo dentro de `uploads/<id>/` com nome `<uuid>.pdf`, e `nome_original` guarda o nome enviado. |
| CA07 | O comprovante mostra os dados da abertura. | Teste: o comprovante contém número, código, assunto, prazo previsto formatado (`dd/mm/aaaa`) e o nome do anexo. |
| CA08 | Só o dono vê o comprovante. | Teste: outro cidadão recebe 404; sem login, 302 para `/entrar`. |
| CA09 | O download de anexo respeita o acesso. | Teste: dono e atendente recebem o arquivo com o nome original; outro cidadão recebe 404; `GET /uploads/...` retorna 404. |
| CA10 | Os dados do solicitante não podem ser forjados. | Teste: enviar `solicitante_id` de outro usuário no formulário não tem efeito; o protocolo fica com o usuário da sessão. |
| CA11 | O formulário é acessível e o comprovante, imprimível. | Teste: todos os campos do formulário têm `<label for>`. **Manual:** a visualização de impressão do comprovante mostra só o conteúdo, sem menu e sem botões. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_anexos.py` | CA05, CA06, CA09 |
| `tests/test_abertura.py` | CA01, CA02, CA03, CA04, CA07, CA08, CA10, CA11 (parte automática) |

`tests/conftest.py` ganha a função `arquivo_falso(tipo, tamanho)`, que gera em memória arquivos PDF, PNG e JPG mínimos com a assinatura correta.

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-05: entrada do pedido` foi feito.
