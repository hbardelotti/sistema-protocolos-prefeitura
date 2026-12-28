# Etapa 09 — Administração e painel

| Campo | Valor |
|---|---|
| **Objetivo** | Permitir que o administrador mantenha setores, assuntos e usuários internos pela interface, sem apagar histórico, e acompanhe os números do sistema em um painel. |
| **Bloco** | 4 · Gestão e entrega |
| **Depende de** | Etapas 02, 04 e 06 |
| **Cobre** | RF19, RF20, RF21, RF22 · RNF03 |
| **Commit** | `etapa-09: administração e painel` |

---

## 1. Contexto
Até aqui, setores, assuntos e usuários internos vêm só do `flask semear`. Para o sistema ser utilizável por uma prefeitura, o administrador precisa mantê-los. Como protocolos guardam referências a esses cadastros, nada é apagado: os registros são **desativados** (decisão D07). O painel resume os dados já existentes, sem guardar números à parte.

Recebe da Etapa 02: repositórios, esquemas e serviço de prazos. Recebe da Etapa 04: `@requer_perfil("admin")`, a área `/admin/` e o serviço de hash de senhas. Recebe da Etapa 06: o cálculo de atraso usado nas filas.

## 2. Escopo

### 2.1 Inclui
- Cadastro, edição, desativação e reativação de setores, assuntos e usuários internos.
- Regras de integridade para desativação.
- Painel com totais por situação, por setor e de atrasos.
- Itens de menu do administrador.

### 2.2 Não inclui
- Gestão de cidadãos (o cidadão cuida do próprio cadastro).
- Exclusão definitiva de qualquer cadastro: nunca nesta versão.
- Gráficos com biblioteca externa: o painel usa tabelas e barras feitas só com CSS.
- Detalhe de protocolo para o administrador.

## 3. Entregáveis

### E1 — Serviço de cadastros (`app/servicos/cadastros.py`)
Funções de criar, editar, desativar e reativar para cada entidade. Erros de validação saem como `DadosInvalidos` por campo; regras de integridade, como `AcaoNaoPermitida` com mensagem explicativa.

| Entidade | Validações | Regras de desativação |
|---|---|---|
| Setor | Sigla de 2 a 10 letras maiúsculas, única; nome de 3 a 120 caracteres. | Bloqueada se houver assunto **ativo** vinculado, servidor **ativo** no setor ou protocolo **não final** com `setor_atual_id` nele. |
| Assunto | Nome único de 3 a 120 caracteres; descrição até 500; setor **ativo**; prazo inteiro de 1 a 365. | Sempre permitida. Protocolos existentes não mudam. |
| Usuário interno | Nome de 3 a 120; e-mail válido e único (entre todos os usuários); perfil `atendente`, `servidor` ou `admin`; setor ativo obrigatório só para `servidor`; senha inicial de no mínimo 8 caracteres (só na criação). | O administrador não pode desativar a si mesmo; o sistema precisa manter pelo menos um admin ativo. |

Outras regras:
- Alterar o prazo de um assunto afeta só os protocolos abertos **depois** da alteração.
- Reativar um assunto exige que o setor dele esteja ativo.
- Ao trocar o setor de um servidor, ele passa a ver a fila do novo setor no próximo acesso.
- Itens desativados não aparecem nos `select` de abertura (Etapa 05) nem de encaminhamento (Etapa 06), mas continuam com o nome correto nas telas de protocolos antigos.

### E2 — Telas de cadastro (Blueprint `admin`)

| Rota | Conteúdo |
|---|---|
| `GET /admin/setores` | Tabela: sigla, nome, situação (Ativo/Inativo), botões "Editar" e "Desativar" ou "Reativar". Botão "Novo setor". |
| `GET/POST /admin/setores/novo` e `/admin/setores/<id>/editar` | Formulário com as validações da E1. |
| `POST /admin/setores/<id>/ativo` | Alterna a situação, com mensagem de sucesso ou o motivo do bloqueio. |
| `GET /admin/assuntos` e rotas equivalentes | Tabela: nome, setor (sigla), prazo, situação. |
| `GET /admin/usuarios` e rotas equivalentes | Tabela só de usuários internos: nome, e-mail, perfil, setor, situação. No formulário, o campo setor aparece para todos os perfis, com a ajuda "Obrigatório para servidores". |

Todas as tabelas mostram primeiro os ativos e depois os inativos, em ordem alfabética. Toda mudança termina com redirecionamento e mensagem (padrão *post/redirect/get*).

### E3 — Serviço do painel (`app/servicos/painel.py`)
`calcular(hoje=None)` devolve, a partir de `protocolos.json` no momento da chamada:
- total por situação (as 8, inclusive as com zero);
- protocolos em andamento (não finais) por setor, inclusive "Sem setor (protocolo geral)" para `ABERTO` e `EM_TRIAGEM`;
- atrasados: total e por setor;
- abertos nos últimos 30 dias;
- tempo médio, em dias, entre abertura e encerramento dos protocolos encerrados (ou "—" se não houver).

### E4 — Tela do painel (`GET /admin/`)
- Quatro números em destaque: em andamento, atrasados, abertos nos últimos 30 dias, tempo médio de atendimento.
- Tabela "Por situação" e tabela "Em andamento por setor" (com a coluna de atrasados).
- Barras horizontais feitas com CSS, cada uma com o valor escrito ao lado (a informação não depende só da barra).

### E5 — Menu do administrador
Painel · Setores · Assuntos · Usuários.

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | O administrador cria e edita setores. | Teste: criar "SEMOB · Secretaria de Mobilidade" faz o setor aparecer na lista e no `select` de encaminhamento; editar o nome muda o texto nas duas telas. |
| CA02 | Cadastros inválidos são recusados por campo. | Teste parametrizado: sigla repetida, sigla com minúsculas, assunto com prazo 0, assunto com setor inativo, usuário com e-mail repetido e servidor sem setor voltam ao formulário com erro, sem gravar. |
| CA03 | Setor em uso não pode ser desativado. | Teste: desativar SEOB com assunto ativo vinculado é recusado com o motivo; após desativar o assunto e não haver servidor ativo nem protocolo em andamento no setor, a desativação funciona. |
| CA04 | Itens desativados somem das escolhas, mas não do histórico. | Teste: após desativar um assunto, ele não aparece em "Novo protocolo", e um protocolo antigo desse assunto continua mostrando o nome dele no detalhe. |
| CA05 | Mudar o prazo não altera protocolos antigos. | Teste: um protocolo aberto com prazo de 15 dias mantém `prazo_em` depois que o assunto passa a ter 30; um novo protocolo usa 30. |
| CA06 | O administrador cria usuários internos que conseguem entrar. | Teste: um atendente criado pela tela entra com a senha inicial e cai em `/atendimento/`; a senha não aparece em texto puro no JSON. |
| CA07 | O sistema nunca fica sem administrador. | Teste: o admin não consegue desativar a si mesmo; desativar o único outro admin ativo também é recusado quando ele é o último. |
| CA08 | Nada é apagado. | Teste: depois de todas as operações dos testes desta etapa, a quantidade de registros em `setores.json`, `assuntos.json` e `usuarios.json` nunca diminui. |
| CA09 | Os números do painel batem com os dados. | Teste: com protocolos montados em situações conhecidas (relógio fixo), `calcular()` devolve os totais esperados, e a soma por situação é igual ao total de protocolos do JSON. |
| CA10 | O painel mostra os números com texto. | Teste: `GET /admin/` mostra os 4 números em destaque e as 8 situações, inclusive as com zero; cada barra tem o valor escrito. |
| CA11 | Só o administrador acessa a área. | Teste: cidadão, atendente e servidor recebem 403 em todas as rotas `/admin/…`, inclusive nos `POST`. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_cadastros.py` | CA01, CA02, CA03, CA04, CA05, CA06, CA07, CA08 |
| `tests/test_painel.py` | CA09, CA10 |
| `tests/test_acesso_admin.py` | CA11 |

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-09: administração e painel` foi feito.
