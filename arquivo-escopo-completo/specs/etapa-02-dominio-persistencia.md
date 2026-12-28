# Etapa 02 — Domínio e persistência

| Campo | Valor |
|---|---|
| **Objetivo** | Ter os dados persistidos em JSON com segurança e as regras centrais do domínio (situações, transições, linha do tempo, numeração e prazo) implementadas e testadas sem nenhuma tela. |
| **Bloco** | 1 · Fundação |
| **Depende de** | Etapa 01 |
| **Cobre** | Base de RF05, RF11 e RF18 · RNF04 · base de RNF03 |
| **Commit** | `etapa-02: domínio e persistência` |

---

## 1. Contexto
Todas as etapas de 4 a 9 mudam a situação de protocolos, registram movimentações ou calculam prazos. Se cada etapa implementasse essas regras na própria rota, elas ficariam espalhadas e inconsistentes. Esta etapa concentra o **núcleo do domínio** em serviços testados de forma isolada, para que as etapas seguintes só chamem esses serviços.

Recebe da Etapa 01: a fábrica `create_app()`, a configuração `DATA_DIR` e a infraestrutura de testes com pastas temporárias.

## 2. Escopo

### 2.1 Inclui
- Esquemas das entidades e validação ao gravar.
- Repositório genérico JSON com escrita atômica e *lock*, e um repositório por entidade.
- Relógio central da aplicação (UTC−03:00), substituível nos testes.
- Máquina de situações com todas as transições da seção 3.2 do `context.md`.
- Registro automático de movimentação a cada transição.
- Numeração sequencial por ano e cálculo de prazo e atraso.
- Comando `flask semear` com dados de exemplo (setores, assuntos e usuários).

### 2.2 Não inclui
- Abertura de protocolo com código de verificação e anexos → Etapa 05.
- Qualquer tela ou rota → Etapas 03 em diante.
- Login e sessão (o serviço recebe o usuário como parâmetro) → Etapa 04.
- Protocolos de exemplo no `semear` → Etapa 10.

## 3. Entregáveis

### E1 — Esquemas (`app/repositorios/esquemas.py`)
Uma função `validar(entidade, dados)` que confere campos obrigatórios, tipos e valores permitidos e lança `DadosInvalidos` com a lista de problemas. Datas e horas em ISO 8601; IDs `uuid4().hex`.

**usuario**
```json
{
  "id": "3f2a…", "perfil": "cidadao | atendente | servidor | admin",
  "nome": "Maria da Silva", "email": "maria@cidadao.exemplo",
  "cpf": "123.456.789-09 (só cidadão; null para internos)",
  "setor_id": "obrigatório para servidor; null para os demais",
  "senha_hash": "…", "ativo": true, "criado_em": "2026-10-21T20:00:00-03:00"
}
```

**setor** — `{"id", "sigla", "nome", "ativo"}`

**assunto** — `{"id", "nome", "descricao", "setor_id", "prazo_dias" (inteiro de 1 a 365), "ativo"}`

**protocolo**
```json
{
  "id": "…", "numero": "2026/000001", "codigo_verificacao": "K7P2X9QM",
  "solicitante_id": "…", "assunto_id": "…",
  "setor_atual_id": null, "atendente_id": null,
  "descricao": "…", "situacao": "ABERTO",
  "criado_em": "…", "prazo_em": "2026-11-05", "encerrado_em": null,
  "decisao": null, "novidade_cidadao": false,
  "anexos": [], "movimentacoes": []
}
```
- `decisao`: `{"resultado", "texto", "usuario_id", "data"}` ou `null`.
- **movimentação**: `{"id", "data", "acao", "usuario_id", "perfil", "situacao_anterior", "situacao_nova", "setor_origem_id", "setor_destino_id", "texto"}`.
- **anexo**: `{"id", "nome_original", "arquivo", "tipo" (pdf|jpg|png), "tamanho_bytes", "enviado_por", "enviado_em", "movimentacao_id"}`.

**sequencia** — `{"2026": 123}` (último número emitido por ano).

### E2 — Repositório base (`app/repositorios/base_json.py`)
Classe `RepositorioJSON(caminho)` com:
- `listar()`, `obter(id)` (retorna `None` se não existir), `inserir(obj)`, `atualizar(obj)` (erro se o ID não existir).
- `transacao()`: gerenciador de contexto que segura o *lock*, entrega a lista carregada e grava ao sair sem exceção. Se ocorrer exceção, nada é gravado.
- Escrita **atômica**: grava em arquivo temporário na mesma pasta e troca com `os.replace`.
- *Lock* por caminho de arquivo (`threading.RLock`), compartilhado entre instâncias.
- Arquivo inexistente equivale a lista vazia. JSON corrompido lança `ErroDeArmazenamento`, sem sobrescrever o arquivo.
- JSON gravado em UTF-8, com `ensure_ascii=False` e `indent=2` (legível).

### E3 — Repositórios por entidade (`app/repositorios/`)

| Arquivo | Métodos além dos básicos |
|---|---|
| `usuarios.py` | `obter_por_email(email)` (sem diferenciar maiúsculas) |
| `setores.py` | `listar_ativos()` |
| `assuntos.py` | `listar_ativos()` |
| `protocolos.py` | `obter_por_numero(numero)`, `listar_por_solicitante(id)`, `listar_por_situacao(*situacoes)`, `listar_por_setor(setor_id)` |
| `sequencia.py` | `proximo(ano) -> int`, atômico (ler, incrementar e gravar sob o mesmo *lock*) |

`app/repositorios/__init__.py` expõe funções de acesso (`usuarios()`, `protocolos()`…) que montam o caminho a partir de `current_app.config["DATA_DIR"]`.

### E4 — Erros de negócio (`app/servicos/erros.py`)
`ErroDeNegocio` (base), `DadosInvalidos`, `TransicaoInvalida`, `AcaoNaoPermitida`, `ErroDeArmazenamento`. Toda mensagem é em português e pode ser mostrada ao usuário.

### E5 — Relógio (`app/servicos/relogio.py`)
- `agora()` retorna `datetime` com fuso fixo UTC−03:00; `hoje()` retorna a data correspondente.
- Nenhum outro módulo chama `datetime.now()` diretamente. Os testes substituem `agora()` com `monkeypatch`.

### E6 — Situações (`app/servicos/situacoes.py`)
- Constantes das 8 situações, `ROTULOS` (texto na tela), `FINAIS` (as 4 situações finais) e `ENCERRADAS` (Deferido, Indeferido, Concluído).
- A tabela de transições da seção 3.2 do `context.md` representada **como dados** (lista de regras: ação, situações de origem, situação de destino, perfis, texto obrigatório), e não como sequência de `if`.

### E7 — Serviço de tramitação (`app/servicos/tramitacao.py`)
Duas funções:
- `aplicar(protocolo, acao, usuario, texto=None, setor_destino_id=None, resultado=None) -> movimentacao`: **pura**, sem leitura nem gravação em arquivo. Valida e altera o dicionário recebido (passos 2 a 7 abaixo). Permite que outro serviço (ex.: resposta de complemento com anexos, na Etapa 07) faça a transição e outras alterações dentro da mesma transação.
- `executar(protocolo_id, acao, usuario, texto=None, setor_destino_id=None, resultado=None) -> protocolo`: abre **uma** `transacao()` do repositório de protocolos, carrega o protocolo, chama `aplicar()` e grava. É a função usada pelas rotas.

Passos:
1. carrega o protocolo (inexistente → `DadosInvalidos`) — só em `executar()`;
2. localiza a regra pela ação e situação atual (sem regra → `TransicaoInvalida`);
3. confere o perfil do usuário e o vínculo: servidor só age se `usuario.setor_id == protocolo.setor_atual_id`; cidadão só age no próprio protocolo (`AcaoNaoPermitida`);
4. confere o texto obrigatório (vazio ou só espaços → `DadosInvalidos`), o setor de destino (`ENCAMINHAR` exige setor ativo e diferente do atual) e o resultado (`DECIDIR` exige um dos três finais encerrados; texto com mínimo de 10 caracteres);
5. aplica os efeitos: muda a situação; `ASSUMIR_TRIAGEM` grava `atendente_id`; `ENCAMINHAR` troca `setor_atual_id`; `DECIDIR` grava `decisao` e `encerrado_em`;
6. acrescenta **uma** movimentação com todos os campos do esquema;
7. marca `novidade_cidadao = true` quando quem agiu não é o próprio cidadão;
8. grava — só em `executar()`. Se qualquer passo falhar, o protocolo no arquivo continua exatamente como estava.

Também expõe `registrar_abertura(protocolo, usuario)`, usada pela Etapa 05, que acrescenta a movimentação `ABRIR` (situação anterior `null`, nova `ABERTO`).

### E8 — Numeração (`app/servicos/numeracao.py`)
`gerar_numero(ano=None) -> "AAAA/NNNNNN"`, usando `sequencia.proximo(ano)` e o ano de `relogio.hoje()` quando o ano não é informado. A sequência reinicia em `000001` a cada ano.

### E9 — Prazos (`app/servicos/prazos.py`)
- `calcular_prazo(data_abertura, prazo_dias) -> date` (dias corridos).
- `esta_atrasado(protocolo, hoje=None) -> bool`: verdadeiro só se a situação não é final e `hoje > prazo_em`.
- `dias_restantes(protocolo, hoje=None) -> int` (negativo quando atrasado).

### E10 — Comando `flask semear` (`app/comandos.py`, registrado na fábrica)
- Cria setores, assuntos e usuários de exemplo. Senhas gravadas **só como hash**.
- Se já existirem dados, recusa com mensagem clara; `--reset` apaga os JSON (e o conteúdo de `uploads/`) antes de semear.

| Setores | Assuntos (setor · prazo) |
|---|---|
| SEOB · Secretaria de Obras | Reparo de buraco em via (SEOB · 30 dias) |
| SEFIN · Secretaria de Finanças | Segunda via de IPTU (SEFIN · 5) · Revisão de lançamento de IPTU (SEFIN · 30) |
| SEMA · Secretaria de Meio Ambiente | Poda ou remoção de árvore (SEMA · 15) |
| SME · Secretaria de Educação | Vaga em creche (SME · 20) |
| SMS · Secretaria de Saúde | Denúncia de foco de dengue (SMS · 7) |

| Usuário (e-mail) | Perfil | Senha de demonstração |
|---|---|---|
| `admin@prefeitura.exemplo` | admin | `admin123` |
| `atendente@prefeitura.exemplo` | atendente | `atendente123` |
| `obras@prefeitura.exemplo` | servidor (SEOB) | `servidor123` |
| `financas@prefeitura.exemplo` | servidor (SEFIN) | `servidor123` |
| `maria@cidadao.exemplo` | cidadão | `cidadao123` |

Os domínios `.exemplo` são fictícios de propósito. As senhas de demonstração ficam documentadas no `README.md`.

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | Gravar e ler funciona para todas as entidades. | Teste: `inserir` seguido de `obter` devolve o mesmo dicionário para cada repositório. |
| CA02 | Dados fora do esquema não são gravados. | Teste: inserir usuário sem `email`, assunto com `prazo_dias = 0` e servidor sem `setor_id` lança `DadosInvalidos`, e o arquivo não muda. |
| CA03 | Falha durante a escrita não corrompe o arquivo. | Teste: com `json.dump` forçado a falhar via `monkeypatch`, o arquivo original continua íntegro e legível. |
| CA04 | JSON corrompido não é sobrescrito. | Teste: arquivo com conteúdo inválido faz `listar()` lançar `ErroDeArmazenamento`, e o conteúdo do arquivo continua o mesmo. |
| CA05 | Escritas simultâneas não perdem registros. | Teste: 20 *threads* inserindo ao mesmo tempo resultam em exatamente 20 registros. |
| CA06 | A numeração é sequencial, única e anual. | Teste: chamadas seguidas geram `2026/000001`, `2026/000002`; o primeiro número de 2027 é `2027/000001`; 20 *threads* geram 20 números distintos. |
| CA07 | Toda transição válida da seção 3.2 funciona. | Teste parametrizado: para cada regra, a situação final e os efeitos (setor, decisão, `encerrado_em`) estão corretos. |
| CA08 | Transições inválidas são rejeitadas sem efeito. | Teste parametrizado: cada combinação (ação, situação) fora da tabela lança `TransicaoInvalida`, e o protocolo no arquivo não muda. |
| CA09 | Perfil e vínculo são respeitados. | Teste: servidor de outro setor, cidadão que não é o dono e atendente tentando `DECIDIR` recebem `AcaoNaoPermitida`. |
| CA10 | Textos obrigatórios são exigidos. | Teste: `ENCAMINHAR`, `PEDIR_COMPLEMENTO`, `RESPONDER_COMPLEMENTO` e `DECIDIR` com texto vazio ou só espaços lançam `DadosInvalidos`; `DECIDIR` com 9 caracteres também. |
| CA11 | Cada transição gera exatamente uma movimentação completa (RNF04). | Teste: após cada ação válida, `len(movimentacoes)` cresce em 1 e a nova movimentação tem todos os campos do esquema, com data vinda do relógio. |
| CA12 | Prazo e atraso são calculados corretamente. | Teste: abertura em 21/10/2026 com prazo de 15 dias resulta em 05/11/2026; com o relógio em 06/11 o protocolo está atrasado; se estiver `DEFERIDO`, não está. |
| CA13 | O comando de dados de exemplo funciona e é seguro. | Teste com `app.test_cli_runner()`: `semear` cria 5 setores, 6 assuntos e 5 usuários; uma segunda execução sem `--reset` recusa; nenhum JSON contém a senha em texto puro. |
| CA14 | O relógio é o único acesso à hora. | **Manual:** busca por `datetime.now` no projeto só encontra `app/servicos/relogio.py`. |
| CA15 | `aplicar()` não toca em arquivos. | Teste: com o repositório substituído por um objeto que falha a qualquer acesso, `aplicar()` sobre um dicionário em memória funciona para uma transição válida. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_repositorios.py` | CA01, CA02, CA03, CA04, CA05 |
| `tests/test_numeracao.py` | CA06 |
| `tests/test_tramitacao.py` | CA07, CA08, CA09, CA10, CA11, CA15 |
| `tests/test_prazos.py` | CA12 |
| `tests/test_semear.py` | CA13 |

`tests/conftest.py` ganha a *fixture* `relogio_fixo` (substitui `relogio.agora`) e uma função auxiliar `fabricar_protocolo(situacao=…, setor_atual_id=…)` que grava um protocolo pronto em qualquer situação, para os testes da máquina.

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-02: domínio e persistência` foi feito.
