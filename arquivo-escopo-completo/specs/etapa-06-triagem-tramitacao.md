# Etapa 06 — Triagem e tramitação

| Campo | Valor |
|---|---|
| **Objetivo** | Permitir que o atendente assuma e encaminhe pedidos novos e que os setores recebam, visualizem e reencaminhem protocolos, sempre com despacho e com o prazo visível. |
| **Bloco** | 3 · Tramitação e saída |
| **Depende de** | Etapas 02, 04 e 05 |
| **Cobre** | RF09, RF10, RF11 · RNF03 · RNF04 |
| **Commit** | `etapa-06: triagem e tramitação` |

---

## 1. Contexto
Depois de aberto, o protocolo precisa chegar ao setor certo. Esta etapa cria o caminho **entre** a entrada e a análise: a fila de triagem do atendente, o encaminhamento com despacho e a fila de cada setor. É também aqui que o prazo aparece para quem trabalha os pedidos.

Recebe da Etapa 02: o serviço `tramitacao.executar()` (ações `ASSUMIR_TRIAGEM` e `ENCAMINHAR`) e o serviço de prazos. Recebe da Etapa 04: os perfis e as áreas `/atendimento/` e `/setor/`. Recebe da Etapa 05: protocolos abertos e o download de anexos.

## 2. Escopo

### 2.1 Inclui
- Serviço de filas, com dados prontos para exibição.
- Fila de triagem e detalhe do protocolo para o atendente.
- Fila do setor e detalhe do protocolo para o servidor, com reencaminhamento.
- Indicação de prazo e atraso nas filas e no detalhe.
- Linha do tempo no modo **interno** (parcial reutilizável).

### 2.2 Não inclui
- Pedido de complemento, decisão e arquivamento → Etapa 07.
- Linha do tempo nos modos cidadão e público → Etapa 08.
- Troca do assunto (reclassificação) de um protocolo: fora desta versão. Se o assunto estiver errado, o atendente encaminha ao setor correto e explica no despacho.

## 3. Entregáveis

### E1 — Serviço de filas (`app/servicos/filas.py`)
- `fila_triagem()` → duas listas: **Aguardando triagem** (`ABERTO`) e **Em triagem** (`EM_TRIAGEM`, com o nome do atendente).
- `fila_setor(setor_id)` → protocolos com `setor_atual_id = setor_id` e situação `EM_ANALISE` ou `AGUARDANDO_CIDADAO`.
- Cada item traz: id, número, assunto (nome), data de abertura, `prazo_em`, `dias_restantes`, `atrasado` e situação.
- Ordem: `prazo_em` crescente (o mais urgente primeiro); em empate, número crescente.
- `texto_prazo(dias_restantes)` → "Vence em N dias", "Vence amanhã", "Vence hoje", "Atrasado há N dias".

### E2 — Fila de triagem (`GET /atendimento/`)
- Duas tabelas (macro `tabela`), uma por lista da E1, com colunas: Número (link para o detalhe), Assunto, Aberto em, Prazo, Situação (`tag_situacao`).
- Protocolo atrasado mostra a *tag* "Atrasado" **com texto**, não só com cor.
- Acima das tabelas, o resumo "N aguardando triagem · N atrasados".
- Lista vazia mostra a mensagem "Nenhum protocolo aguardando triagem."

### E3 — Detalhe para o atendente (`GET /atendimento/protocolos/<id>`)
- Dados: número, situação, assunto, setor padrão do assunto, prazo (texto da E1), solicitante (nome, e-mail e CPF, visíveis só para usuários internos), descrição, anexos com link de download.
- Linha do tempo no modo interno (E6).
- Ações conforme a situação:

| Situação | Ação na tela | Rota |
|---|---|---|
| `ABERTO` | Botão "Assumir triagem" | `POST /atendimento/protocolos/<id>/assumir` |
| `EM_TRIAGEM` | Formulário "Encaminhar": setor (`select` com setores ativos, já marcando o setor padrão do assunto) + despacho (`textarea`, obrigatório) | `POST /atendimento/protocolos/<id>/encaminhar` |
| Outras | Sem ações; aviso "Este protocolo já está com o setor <sigla>." | — |

### E4 — Fila do setor (`GET /setor/`)
- Título "Fila do setor — <sigla> · <nome>".
- Uma tabela com as mesmas colunas da E2, mais a indicação "Aguardando cidadão" quando for o caso.
- Resumo "N em análise · N aguardando cidadão · N atrasados".

### E5 — Detalhe para o setor (`GET /setor/protocolos/<id>`)
- Mesmos dados da E3.
- Só abre se `setor_atual_id` for o setor do servidor; caso contrário, 404.
- Ação desta etapa: formulário "Encaminhar a outro setor" (`select` sem o setor atual + despacho obrigatório), em `POST /setor/protocolos/<id>/encaminhar`, disponível em `EM_ANALISE`.
- Após encaminhar, o servidor volta para a fila do setor com a mensagem "Protocolo encaminhado para <sigla>", pois deixa de ter acesso ao protocolo.

### E6 — Linha do tempo, modo interno (`app/templates/parciais/linha_do_tempo.html`)
- Lista ordenada (`<ol>`) da mais antiga para a mais recente.
- Cada item: data e hora (`dd/mm/aaaa hh:mm`), descrição da ação em texto ("Pedido aberto", "Triagem assumida", "Encaminhado de SEOB para SEFIN"…), nome e perfil de quem agiu, situação nova e o texto (despacho), quando houver.
- A parcial recebe um parâmetro `modo`; nesta etapa só o modo `interno` é implementado.

### E7 — Tratamento de erros nas ações
| Erro do serviço | Resposta |
|---|---|
| `DadosInvalidos` (ex.: despacho vazio) | Mostra o detalhe de novo, com código 400, mensagem no campo e o texto digitado preservado. |
| `TransicaoInvalida` ou `AcaoNaoPermitida` (ex.: outro usuário já agiu) | Redireciona para o detalhe com o alerta de aviso "Este protocolo mudou de situação. Confira os dados atualizados." |

Nenhuma rota altera o protocolo sem passar por `tramitacao.executar()`.

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | A fila de triagem mostra os pedidos novos por urgência. | Teste: com 3 protocolos `ABERTO` de prazos diferentes, `GET /atendimento/` lista os 3 em ordem crescente de prazo. |
| CA02 | O atendente assume a triagem. | Teste: `POST …/assumir` muda para `EM_TRIAGEM`, grava `atendente_id` e acrescenta 1 movimentação `ASSUMIR_TRIAGEM`. |
| CA03 | Encaminhar exige despacho. | Teste: `POST …/encaminhar` com despacho vazio retorna 400 com a mensagem do campo; o protocolo continua `EM_TRIAGEM`. |
| CA04 | O encaminhamento leva o protocolo ao setor. | Teste: encaminhar para SEOB deixa `EM_ANALISE` com `setor_atual_id` de SEOB, e o protocolo aparece em `GET /setor/` para o servidor de Obras. |
| CA05 | Cada setor só vê os seus protocolos. | Teste: o servidor de Finanças não vê o protocolo de Obras na fila e recebe 404 no detalhe dele. |
| CA06 | O setor reencaminha com despacho. | Teste: Obras encaminha para SEFIN; o protocolo sai da fila de Obras, entra na de Finanças, e a movimentação registra origem SEOB, destino SEFIN e o despacho. |
| CA07 | O prazo e o atraso aparecem corretamente. | Teste com relógio fixo: protocolo com prazo vencido há 2 dias mostra "Atrasado há 2 dias" e a *tag* "Atrasado"; com prazo amanhã, "Vence amanhã"; o resumo conta os atrasados. |
| CA08 | Ações fora da situação são recusadas com aviso. | Teste: `POST …/assumir` em protocolo `EM_TRIAGEM` redireciona com o aviso "mudou de situação" e não cria movimentação. |
| CA09 | Os perfis certos acessam cada rota. | Teste: cidadão e servidor recebem 403 em `/atendimento/…`; atendente e cidadão recebem 403 em `/setor/…`. |
| CA10 | A linha do tempo interna mostra todo o histórico. | Teste: após abrir, assumir e encaminhar, o detalhe mostra 3 itens em ordem, com o despacho e o nome do atendente. |
| CA11 | Os dados do solicitante só aparecem para usuários internos. | Teste: o CPF do solicitante aparece no detalhe do atendente; nenhuma página do cidadão criada até aqui mostra o CPF de outra pessoa. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_filas.py` | CA01, CA07 |
| `tests/test_triagem.py` | CA02, CA03, CA04, CA08, CA10, CA11 |
| `tests/test_tramitacao_setor.py` | CA05, CA06, CA09 |

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-06: triagem e tramitação` foi feito.
