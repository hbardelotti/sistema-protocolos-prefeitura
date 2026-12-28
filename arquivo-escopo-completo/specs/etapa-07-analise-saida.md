# Etapa 07 — Análise e saída

| Campo | Valor |
|---|---|
| **Objetivo** | Permitir que o setor peça complemento ao cidadão, que o cidadão responda, e que o setor registre a decisão, encerre e arquive o protocolo, gerando o comprovante de saída. |
| **Bloco** | 3 · Tramitação e saída |
| **Depende de** | Etapas 05 e 06 |
| **Cobre** | RF12, RF13, RF14 · RNF04 · RNF06 |
| **Commit** | `etapa-07: análise e saída` |

---

## 1. Contexto
É a **saída** do fluxo. Até a Etapa 06, o protocolo chega ao setor; aqui ele é resolvido. O setor pode precisar de mais informações (complemento), e a resposta formal ao cidadão (decisão) é o produto final do sistema, por isso exige texto, confirmação e um comprovante.

Recebe da Etapa 02: `tramitacao.aplicar()` e `executar()` com as ações `PEDIR_COMPLEMENTO`, `RESPONDER_COMPLEMENTO`, `DECIDIR` e `ARQUIVAR`. Recebe da Etapa 05: o serviço de anexos. Recebe da Etapa 06: a fila e o detalhe do setor, a linha do tempo interna e o tratamento de erros nas ações.

## 2. Escopo

### 2.1 Inclui
- Pedido de complemento pelo setor e resposta do cidadão (com anexos).
- Registro da decisão com confirmação, encerramento e arquivamento.
- Comprovante de saída.
- Seção "Encerrados" na fila do setor e seção "Pendências" na área do cidadão.

### 2.2 Não inclui
- Lista completa "Meus protocolos", detalhe do cidadão e aviso de novidade → Etapa 08.
- Reabertura de protocolo encerrado: fora desta versão.

## 3. Entregáveis

### E1 — Serviço de complemento (`app/servicos/complementos.py`)
`responder(protocolo_id, usuario, texto, arquivos) -> protocolo`
1. valida os anexos com `anexos.validar()` antes de qualquer gravação;
2. dentro de uma `transacao()`: chama `tramitacao.aplicar(…, "RESPONDER_COMPLEMENTO", …)`, salva os anexos com o `movimentacao_id` da nova movimentação e os acrescenta ao protocolo;
3. se algo falhar depois de salvar os arquivos, eles são apagados e o protocolo não muda.

`ultimo_pedido_de_complemento(protocolo)` → a movimentação `PEDIR_COMPLEMENTO` mais recente (texto, data e setor).

### E2 — Ações do setor no detalhe (`GET /setor/protocolos/<id>`)
O detalhe da Etapa 06 passa a mostrar as ações de acordo com a situação:

| Situação | Ações | Rota (`POST`) |
|---|---|---|
| `EM_ANALISE` | Encaminhar (Etapa 06) · **Pedir complemento** (texto obrigatório) · **Registrar decisão** | `…/complemento` · `…/decisao` |
| `AGUARDANDO_CIDADAO` | Nenhuma; mostra "Aguardando resposta do cidadão desde dd/mm/aaaa" e o texto pedido | — |
| `DEFERIDO` / `INDEFERIDO` / `CONCLUIDO` | **Arquivar** | `…/arquivar` |
| `ARQUIVADO` | Nenhuma; página só de leitura | — |

O formulário **Registrar decisão** tem:
- resultado em botões de opção, com explicação em texto: *Deferido* (pedido atendido), *Indeferido* (pedido negado, com o motivo), *Concluído* (solicitação informativa ou serviço realizado);
- texto da decisão (obrigatório, mínimo de 10 caracteres), que será lido pelo cidadão;
- caixa obrigatória "Confirmo que esta decisão encerra o protocolo e será enviada ao cidadão". Sem ela, a decisão é recusada com mensagem no campo.

### E3 — Fila do setor (`GET /setor/`)
Acrescenta a tabela "Encerrados — a arquivar" com os protocolos do setor em `DEFERIDO`, `INDEFERIDO` ou `CONCLUIDO`, mostrando a data de encerramento. Protocolos `ARQUIVADO` não aparecem na fila, mas o detalhe continua acessível pelo endereço.

### E4 — Resposta do cidadão (`GET/POST /cidadao/protocolos/<id>/complemento`)
- Só para o cidadão dono do protocolo e só em `AGUARDANDO_CIDADAO`; nos demais casos, 404.
- Mostra o número, o assunto e o texto do pedido de complemento (E1), com a data e o setor.
- Formulário: resposta (`textarea`, obrigatória) e anexos (mesmas regras da Etapa 05).
- Sucesso: volta para `/cidadao/` com a mensagem "Resposta enviada. O protocolo voltou para análise do setor."

### E5 — Pendências do cidadão (`GET /cidadao/`)
A área inicial do cidadão ganha a seção "Pedidos que aguardam sua resposta", com número, assunto e link "Responder" para cada protocolo em `AGUARDANDO_CIDADAO`. Sem pendências, a seção mostra "Nenhuma pendência no momento." (A lista completa de protocolos vem na Etapa 08.)

### E6 — Comprovante de saída (`GET /cidadao/protocolos/<id>/comprovante-saida`)
- Disponível para o cidadão dono quando o protocolo tem `decisao` (situações encerradas e `ARQUIVADO`); nos demais casos, 404.
- Mostra: nome da prefeitura, título "Comprovante de encerramento de protocolo", número, código de verificação, assunto, data de abertura, data de encerramento, resultado (rótulo), texto da decisão e setor responsável (sigla e nome). O nome do servidor **não** aparece: a resposta é do setor.
- Mesmo padrão de impressão do comprovante de abertura.

### E7 — Linha do tempo interna
A parcial da Etapa 06 passa a descrever as novas ações: "Complemento solicitado", "Complemento respondido pelo cidadão" (com links para os anexos daquela resposta), "Decisão: Deferido" e "Protocolo arquivado".

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | O ciclo de complemento funciona de ponta a ponta. | Teste: setor pede complemento → `AGUARDANDO_CIDADAO`; cidadão responde → volta a `EM_ANALISE` no mesmo setor; o setor registra a decisão `DEFERIDO`. Cada passo acrescenta 1 movimentação. |
| CA02 | O pedido de complemento exige texto. | Teste: `POST …/complemento` com texto vazio retorna 400 e o protocolo continua `EM_ANALISE`. |
| CA03 | A resposta do cidadão aceita anexos e os vincula à resposta. | Teste: resposta com 1 PNG grava o anexo com `movimentacao_id` igual ao da movimentação `RESPONDER_COMPLEMENTO`. |
| CA04 | Resposta com anexo inválido não muda nada. | Teste: resposta com um `.exe` volta com erro; o protocolo continua `AGUARDANDO_CIDADAO` e nada é salvo em `uploads/`. |
| CA05 | Só o dono responde, e só quando há pendência. | Teste: outro cidadão recebe 404; o dono recebe 404 se o protocolo estiver `EM_ANALISE`. |
| CA06 | A decisão exige texto e confirmação. | Teste parametrizado: sem resultado, resultado fora da lista, texto com 9 caracteres e confirmação desmarcada são recusados; o protocolo continua `EM_ANALISE`. |
| CA07 | A decisão encerra o protocolo. | Teste: decisão `INDEFERIDO` válida grava `decisao` com resultado, texto, usuário e data, e preenche `encerrado_em`. |
| CA08 | Só o setor atual decide. | Teste: servidor de outro setor recebe 404 no detalhe e não consegue decidir por `POST` direto (protocolo inalterado). |
| CA09 | Arquivar só vale para encerrados. | Teste: arquivar `DEFERIDO` funciona e o protocolo sai da fila; arquivar `EM_ANALISE` é recusado com o aviso "mudou de situação". |
| CA10 | O comprovante de saída mostra a resposta oficial. | Teste: após a decisão, o comprovante contém número, rótulo do resultado, texto da decisão e sigla do setor, e **não** contém o nome do servidor. Antes da decisão, retorna 404. |
| CA11 | O cidadão vê suas pendências. | Teste: com um protocolo `AGUARDANDO_CIDADAO`, `GET /cidadao/` mostra o número e o link "Responder"; sem pendências, mostra "Nenhuma pendência no momento." |
| CA12 | A linha do tempo interna registra o ciclo completo. | Teste: após o ciclo do CA01 mais o arquivamento, o detalhe do setor mostra 7 itens (abrir, assumir, encaminhar, pedir complemento, responder, decidir, arquivar), em ordem. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_complemento.py` | CA01, CA02, CA03, CA04, CA05, CA11 |
| `tests/test_decisao.py` | CA06, CA07, CA08, CA09, CA10, CA12 |

`tests/conftest.py` ganha a função `levar_ate(situacao)`, que cria um protocolo e executa as ações necessárias (pelos serviços) até a situação pedida.

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-07: análise e saída` foi feito.
