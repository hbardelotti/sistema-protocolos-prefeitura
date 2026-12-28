# Etapa 08 — Consulta e acompanhamento

| Campo | Valor |
|---|---|
| **Objetivo** | Permitir que o cidadão acompanhe todos os seus protocolos, seja avisado de novidades e veja a linha do tempo, e que qualquer pessoa consulte a situação de um protocolo pelo número e código, sem expor dados pessoais. |
| **Bloco** | 3 · Tramitação e saída |
| **Depende de** | Etapas 05, 06 e 07 |
| **Cobre** | RF15, RF16, RF17, RF18 · RNF05 |
| **Commit** | `etapa-08: consulta e acompanhamento` |

---

## 1. Contexto
O fluxo de entrada e saída já funciona, mas o cidadão ainda não tem uma visão do conjunto dos seus pedidos, não é avisado quando algo muda, e quem não tem login não consegue saber em que pé está um protocolo. Esta etapa fecha o ciclo do lado do cidadão e cria a única página pública com dados de protocolo, por isso o cuidado com a LGPD (RNF05) é o ponto central.

Recebe da Etapa 02: o campo `novidade_cidadao`, marcado automaticamente pela tramitação. Recebe das Etapas 05 a 07: comprovantes, pendências e a parcial de linha do tempo com o modo interno.

## 2. Escopo

### 2.1 Inclui
- Lista "Meus protocolos" com novidades e paginação.
- Detalhe do protocolo para o cidadão.
- Aviso de novidade no menu e na área do cidadão.
- Consulta pública por número e código.
- Linha do tempo nos modos `cidadao` e `publico`.

### 2.2 Não inclui
- Notificação por e-mail: fora desta versão (decisão D04).
- Limite de tentativas na consulta pública: fora desta versão (registrado como evolução no README da Etapa 10).

## 3. Entregáveis

### E1 — Serviço de acompanhamento (`app/servicos/acompanhamento.py`)
- `protocolos_do_cidadao(usuario, grupo, pagina)` → `grupo` é `andamento` (situações não finais) ou `encerrados`; ordem do mais recente para o mais antigo; 10 por página; devolve itens e total de páginas.
- `contar_novidades(usuario)` → quantidade de protocolos do cidadão com `novidade_cidadao = true`.
- `marcar_como_visto(protocolo_id, usuario)` → zera `novidade_cidadao`, só se o usuário for o dono. Não é uma transição e não gera movimentação.
- `consultar_publico(numero, codigo)` → dados públicos do protocolo ou `None`.
  - Normaliza a entrada: remove espaços, código em maiúsculas, número sem zeros à esquerda aceito (`2026/123` vira `2026/000123`).
  - Compara o código com `secrets.compare_digest`.
  - Retorna `None` tanto para número inexistente quanto para código errado.

### E2 — Meus protocolos (`GET /cidadao/`)
- Mantém, no topo, a seção de pendências da Etapa 07.
- Alerta informativo "Você tem N protocolo(s) com novidades" quando houver.
- Duas abas (links com `aria-current`): **Em andamento** e **Encerrados**, via `?grupo=`.
- Tabela: Número (link para o detalhe), Assunto, Aberto em, Situação (`tag_situacao`), Prazo (texto da Etapa 06, só no grupo em andamento) e a *tag* "Novidade" quando for o caso.
- Paginação com a macro `paginacao`. Sem protocolos: "Você ainda não abriu nenhum protocolo." com link para "Novo protocolo".

### E3 — Detalhe do cidadão (`GET /cidadao/protocolos/<id>`)
- Só para o dono; outros recebem 404. Ao abrir, chama `marcar_como_visto()`.
- Mostra: número, código de verificação, situação, assunto, onde está ("No protocolo geral, aguardando triagem" ou a sigla e o nome do setor), data de abertura, prazo, descrição e os anexos enviados pelo próprio cidadão.
- Ações e links conforme a situação: "Responder complemento" (se `AGUARDANDO_CIDADAO`), "Comprovante de abertura" (sempre) e "Comprovante de encerramento" (se houver decisão).
- Se houver decisão, um cartão "Resposta da prefeitura" com resultado, data e texto.
- Linha do tempo no modo `cidadao` (E5).

### E4 — Aviso no menu
O item "Meus protocolos" mostra a quantidade de novidades quando ela for maior que zero, ex.: "Meus protocolos (2)", com o texto acessível "2 protocolos com novidades" (`<span class="visualmente-oculto">`, classe criada em `govbr.css` sem cor nova).

### E5 — Linha do tempo nos três modos (`parciais/linha_do_tempo.html`)

| Informação | `interno` (Etapa 06) | `cidadao` | `publico` |
|---|---|---|---|
| Data e hora | sim | sim | sim |
| Ação descrita | sim | sim | sim |
| Situação nova | sim | sim | sim |
| Setores de origem e destino | sigla | sigla | sigla |
| Quem agiu | nome e perfil | "Você", "Protocolo geral" ou a sigla do setor | não mostra |
| Texto (despacho, complemento, decisão) | sim | sim | **não** |
| Links de anexos | todos | só os do próprio cidadão | **não** |

### E6 — Consulta pública (`GET /consulta` e `POST /consulta`, Blueprint `publico`)
- Formulário com número do protocolo e código de verificação (com CSRF), e um texto explicando onde encontrar os dois (no comprovante de abertura).
- Resultado encontrado mostra **apenas**: número, assunto, situação, data de abertura, prazo previsto, setor atual (sigla e nome), data de encerramento e resultado (rótulo), quando houver, e a linha do tempo no modo `publico`.
- Não mostra: nome, CPF ou e-mail do solicitante, descrição do pedido, textos de despacho ou decisão, anexos, nomes de servidores.
- Não encontrado (qualquer motivo): o formulário volta com o alerta "Não encontramos um protocolo com esse número e código. Confira os dados do comprovante." e o número digitado preservado.
- "Consultar protocolo" entra no menu de quem não está logado e na página inicial.

### E7 — Página inicial (`GET /`)
Dois cartões de ação: "Abrir um pedido" (leva a `/entrar`, ou a "Novo protocolo" para o cidadão logado) e "Consultar um protocolo" (leva a `/consulta`).

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | O cidadão vê só os próprios protocolos, separados por grupo. | Teste: com protocolos de dois cidadãos, cada um vê só os seus; um `DEFERIDO` aparece em "Encerrados" e não em "Em andamento". |
| CA02 | A lista é paginada do mais recente para o mais antigo. | Teste: com 12 protocolos, a página 1 tem 10 itens começando pelo mais novo e a página 2 tem 2. |
| CA03 | A ação de um usuário interno gera aviso de novidade. | Teste: após o setor pedir complemento, `contar_novidades()` é 1, o menu mostra "Meus protocolos (1)" e a lista mostra a *tag* "Novidade". |
| CA04 | Abrir o detalhe zera a novidade. | Teste: após `GET /cidadao/protocolos/<id>`, a novidade daquele protocolo é `false` e a quantidade de movimentações não muda. |
| CA05 | A ação do próprio cidadão não gera aviso. | Teste: depois que o cidadão abre ou responde um protocolo, `novidade_cidadao` continua `false`. |
| CA06 | O detalhe mostra a situação, a resposta e os links certos. | Teste: protocolo `DEFERIDO` mostra o cartão "Resposta da prefeitura" e o link do comprovante de encerramento; protocolo `AGUARDANDO_CIDADAO` mostra o link "Responder complemento". |
| CA07 | A linha do tempo do cidadão não expõe servidores. | Teste: o detalhe do cidadão mostra a sigla do setor e o texto do despacho, mas não o nome do servidor nem do atendente. |
| CA08 | A consulta pública encontra o protocolo com número e código corretos. | Teste: `POST /consulta` com dados corretos mostra número, situação e setor; `2026/1` com o código certo também encontra `2026/000001`; código em minúsculas também funciona. |
| CA09 | A consulta pública não revela se o número existe. | Teste: número inexistente e código errado retornam exatamente a mesma mensagem e o mesmo código HTTP. |
| CA10 | A consulta pública não expõe dados pessoais nem textos (RNF05). | Teste: a página de resultado não contém o nome, o CPF e o e-mail do solicitante, a descrição, o texto do despacho, o texto da decisão, o nome do servidor nem links `/anexos/`. |
| CA11 | A consulta pública exige CSRF e é acessível sem login. | Teste: `POST /consulta` sem token retorna 400; `GET /consulta` sem login retorna 200 e todos os campos têm `<label for>`. |
| CA12 | Detalhe de outra pessoa não é acessível. | Teste: cidadão B recebe 404 no detalhe do protocolo do cidadão A, e a novidade de A não é alterada. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_acompanhamento.py` | CA01, CA02, CA03, CA04, CA05, CA06, CA07, CA12 |
| `tests/test_consulta_publica.py` | CA08, CA09, CA10, CA11 |

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-08: consulta e acompanhamento` foi feito.
