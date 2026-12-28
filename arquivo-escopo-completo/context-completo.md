# context.md — Sistema de Protocolos da Prefeitura

> Documento-base do projeto, no modelo **SDD (Spec-Driven Development)**.
> Toda etapa parte deste arquivo. Se algo mudar no escopo, este documento é atualizado **antes** do código.
> As specs de cada etapa ficam em `specs/` e seguem o modelo `specs/_modelo.md`.

---

## 1. Visão geral

| Item | Descrição |
|---|---|
| **Nome provisório** | Sistema de Protocolos Municipal |
| **Prefeitura dos exemplos** | "Prefeitura Municipal de Exemplo" (fictícia, configurável em `NOME_PREFEITURA`) |
| **Objetivo** | Permitir que o cidadão abra um pedido (protocolo) junto à prefeitura, acompanhe sua tramitação e receba uma resposta formal (saída). |
| **Problema que resolve** | Pedidos feitos em papel ou por canais dispersos, sem número de rastreio, sem prazo visível e sem histórico do que aconteceu com cada solicitação. |
| **Natureza** | Projeto **pequeno, de demonstração**, que roda localmente. |
| **Padrão visual** | Inspirado no Design System do Governo Federal (gov.br), com CSS próprio. |
| **Idioma** | Português (interface, nomes no código, comentários e documentação). |
| **Metodologia** | SDD: especificação primeiro, execução em etapas padronizadas e verificáveis. |

---

## 2. Atores (perfis de usuário)

| Perfil | Código | O que faz |
|---|---|---|
| **Cidadão** | `cidadao` | Abre protocolos, anexa documentos, responde a pedidos de complemento, acompanha o andamento e recebe a resposta. |
| **Atendente (protocolo geral)** | `atendente` | Assume pedidos novos, confere a classificação do assunto e encaminha ao setor responsável. |
| **Servidor do setor** | `servidor` | Vinculado a **um** setor. Analisa os protocolos do seu setor, encaminha a outro setor, pede complemento, registra a decisão e arquiva. |
| **Administrador** | `admin` | Cadastra setores, assuntos (com prazo) e usuários internos; vê o painel. |
| **Público (sem login)** | — | Consulta a situação de um protocolo pelo número + código de verificação. |

---

## 3. Fluxo principal e máquina de situações

```
[ENTRADA]                                                         [SAÍDA]
Cidadão abre pedido ─► nº 2026/000123 + código + comprovante
   ─► Atendente assume (triagem) e encaminha ao setor
      ─► Setor analisa ── (pode pedir complemento ◄─► cidadão responde)
         ─► Setor registra a decisão (encerramento) ─► comprovante de saída
            ─► Setor arquiva
```

### 3.1 Situações

| Código | Rótulo na tela | Final? |
|---|---|---|
| `ABERTO` | Aberto | não |
| `EM_TRIAGEM` | Em triagem | não |
| `EM_ANALISE` | Em análise | não |
| `AGUARDANDO_CIDADAO` | Aguardando cidadão | não |
| `DEFERIDO` | Deferido | sim (encerrado) |
| `INDEFERIDO` | Indeferido | sim (encerrado) |
| `CONCLUIDO` | Concluído | sim (encerrado) |
| `ARQUIVADO` | Arquivado | sim |

### 3.2 Transições permitidas

| Ação | De | Para | Quem | Texto obrigatório? |
|---|---|---|---|---|
| `ABRIR` | — | `ABERTO` | cidadão | não (descrição do pedido) |
| `ASSUMIR_TRIAGEM` | `ABERTO` | `EM_TRIAGEM` | atendente | não |
| `ENCAMINHAR` | `EM_TRIAGEM` | `EM_ANALISE` | atendente | **sim** (despacho) |
| `ENCAMINHAR` | `EM_ANALISE` | `EM_ANALISE` (troca de setor) | servidor do setor atual | **sim** (despacho) |
| `PEDIR_COMPLEMENTO` | `EM_ANALISE` | `AGUARDANDO_CIDADAO` | servidor do setor atual | **sim** |
| `RESPONDER_COMPLEMENTO` | `AGUARDANDO_CIDADAO` | `EM_ANALISE` | cidadão dono do protocolo | **sim** |
| `DECIDIR` | `EM_ANALISE` | `DEFERIDO` / `INDEFERIDO` / `CONCLUIDO` | servidor do setor atual | **sim** (mín. 10 caracteres) |
| `ARQUIVAR` | `DEFERIDO` / `INDEFERIDO` / `CONCLUIDO` | `ARQUIVADO` | servidor do setor atual | não |

Qualquer outra combinação é **inválida** e deve ser rejeitada pela camada de serviço.
Toda ação aplicada gera **uma movimentação** na linha do tempo (RNF04).

### 3.3 Prazo
- `prazo_em = data de abertura + prazo_dias do assunto` (dias corridos).
- Um protocolo está **atrasado** quando a data de hoje é posterior a `prazo_em` e a situação não é final.
- A contagem não é suspensa enquanto o protocolo está `AGUARDANDO_CIDADAO` (simplificação aceita nesta versão).

---

## 4. Requisitos funcionais

| Código | Grupo | Requisito | Etapa |
|---|---|---|---|
| RF01 | Autenticação | Cadastro do cidadão | 4 |
| RF02 | Autenticação | Login e logout | 4 |
| RF03 | Autenticação | Acesso por perfil | 4 |
| RF04 | Entrada | Formulário de abertura (assunto, descrição, anexos) | 5 |
| RF05 | Entrada | Número de protocolo sequencial por ano (`AAAA/NNNNNN`) | 5 (regra na 2) |
| RF06 | Entrada | Código de verificação para consulta pública | 5 |
| RF07 | Entrada | Anexos (PDF, JPG, PNG; até 5 MB cada; até 3 por envio) | 5 |
| RF08 | Entrada | Comprovante de abertura (tela imprimível) | 5 |
| RF09 | Tramitação | Fila de triagem do atendente | 6 |
| RF10 | Tramitação | Encaminhamento entre setores com despacho obrigatório | 6 |
| RF11 | Tramitação | Prazo por assunto e indicação de atraso | 6 (regra na 2) |
| RF12 | Tramitação | Pedido de complemento e resposta do cidadão | 7 |
| RF13 | Saída | Registro da decisão | 7 |
| RF14 | Saída | Encerramento com comprovante de saída e arquivamento | 7 |
| RF15 | Saída | Aviso de novidade ao cidadão (dentro do sistema) | 8 |
| RF16 | Consulta | Área do cidadão com a lista dos seus protocolos | 8 |
| RF17 | Consulta | Consulta pública por número + código | 8 |
| RF18 | Consulta | Linha do tempo exibida | 8 (registro na 2) |
| RF19 | Administração | Cadastro de setores | 9 |
| RF20 | Administração | Cadastro de assuntos com prazo e setor padrão | 9 |
| RF21 | Administração | Cadastro de usuários internos | 9 |
| RF22 | Administração | Painel com totais | 9 |

---

## 5. Fora do escopo (nesta versão)

- Login real via conta gov.br (o login é próprio do sistema).
- Uso da marca, logotipo ou brasão oficiais do gov.br ou de prefeituras reais.
- Notificação por e-mail ou SMS (o aviso é apenas dentro do sistema).
- PDF gerado pelo servidor (o comprovante é uma tela imprimível; o navegador salva em PDF).
- Assinatura digital certificada (ICP-Brasil).
- Pagamento de taxas e boletos.
- Integração com sistemas legados.
- Aplicativo mobile nativo (a interface é responsiva).
- Deploy em servidor ou hospedagem (roda apenas localmente).
- Banco de dados relacional (a persistência é em arquivos JSON).
- Recuperação de senha por e-mail.
- Suspensão de prazo enquanto aguarda o cidadão.

---

## 6. Requisitos não funcionais

| Código | Requisito |
|---|---|
| RNF01 | Interface responsiva (de 360 px até desktop) sem rolagem horizontal. |
| RNF02 | Acessibilidade seguindo e-MAG / WCAG 2.1 nível AA (contraste mínimo 4,5:1, navegação por teclado, foco visível, rótulos em formulários). |
| RNF03 | Controle de acesso por perfil: cada ator só vê e faz o que lhe cabe. |
| RNF04 | Rastreabilidade: nenhuma mudança de situação sem registro na linha do tempo. |
| RNF05 | LGPD: coleta mínima; consulta pública não expõe dados do solicitante nem textos de despacho. |
| RNF06 | Anexos limitados a PDF, JPG e PNG, até 5 MB cada, conferidos por extensão **e** assinatura do arquivo. |
| RNF07 | Código versionado em Git, com um commit por etapa (`etapa-NN: <nome>`). |
| RNF08 | Segurança básica: senhas com hash, token CSRF em todo formulário `POST`, anexos nunca servidos como arquivos estáticos. |

---

## 7. Padrão visual — inspirado no gov.br

- Recriado com **CSS próprio** em `app/static/css/govbr.css`, sem biblioteca externa e sem CDN (funciona offline).
- **Estrutura de página:** cabeçalho com nome da prefeitura fictícia e do sistema, menu do perfil, *breadcrumb*, conteúdo central, rodapé institucional escuro.
- **Tipografia:** `"Rawline", "Raleway", system-ui, sans-serif` (usa a fonte se estiver instalada; senão, a do sistema).
- **Cores principais:** azul institucional `#1351B4` (ações e links), azul escuro `#071D41` (rodapé), fundo claro neutro.
- **Componentes:** botões (primário/secundário), campos com rótulo e mensagem de erro, alertas (sucesso, aviso, erro, informação), tabela, *tag* de situação, cartão, *breadcrumb*, paginação simples.
- **Impressão:** folha de estilo `@media print` para os comprovantes.

---

## 8. Arquitetura e stack

### 8.1 Decisões

| Item | Decisão | Motivo |
|---|---|---|
| Estilo | **Monolito** com páginas renderizadas no servidor | Simples de rodar e demonstrar. |
| Linguagem | **Python 3.11+** | — |
| Framework | **Flask 3** com Blueprints | Leve e sem dependência de banco relacional. |
| Templates | **Jinja2** | Herança de layout (`base.html`) e macros de componentes. |
| Persistência | **Arquivos JSON**, um por entidade | Sem instalação de banco; dados legíveis. |
| Autenticação | Sessão do Flask + senha com hash (`werkzeug.security`) | Perfis reais. |
| Anexos | Pasta `uploads/<id_protocolo>/`, servidos por rota com controle de acesso | RNF08. |
| Fuso horário | Deslocamento fixo **UTC−03:00** (sem `zoneinfo`) | Funciona igual em Windows e Linux. |
| Execução | Somente local (`python run.py`) | Sem deploy. |

### 8.2 Camadas

```
Navegador
   ↓ HTTP (formulários HTML)
Rotas (Blueprints)            → recebem a requisição, validam a entrada, checam o perfil
   ↓
Serviços (regras de negócio)  → aplicam a máquina de situações, prazos, numeração
   ↓
Repositórios (acesso a dados) → únicos que leem e escrevem os arquivos JSON
   ↓
data/*.json
```

**Regra:** rotas nunca acessam JSON diretamente, e nenhuma rota muda a situação de um protocolo sem passar pelo serviço de tramitação.

### 8.3 Arquivos de dados

| Arquivo | Conteúdo |
|---|---|
| `data/usuarios.json` | Cidadãos e usuários internos (perfil, setor, hash da senha). |
| `data/setores.json` | Setores da prefeitura. |
| `data/assuntos.json` | Assuntos, com setor padrão e prazo em dias. |
| `data/protocolos.json` | Protocolos, com movimentações (linha do tempo) e anexos embutidos. |
| `data/sequencia.json` | Último número emitido por ano, ex.: `{"2026": 123}`. |

Cuidados: escrita **atômica** (arquivo temporário + `os.replace`), *lock* por arquivo, IDs gerados pela aplicação (`uuid4().hex`). Os esquemas completos estão na spec da Etapa 2.

### 8.4 Estrutura de pastas

```
protocolo-prefeitura/
├── app/
│   ├── __init__.py          # create_app()
│   ├── config.py
│   ├── rotas/               # publico, auth, cidadao, atendimento, setor, admin, anexos
│   ├── servicos/            # tramitacao, protocolos, prazos, relogio, autenticacao, painel...
│   ├── repositorios/        # base_json + um repositório por entidade
│   ├── templates/           # base.html, macros/, páginas por perfil
│   └── static/css/govbr.css
├── data/                    # JSON (dados de exemplo via `flask semear`)
├── uploads/                 # anexos (não versionados)
├── tests/
├── specs/                   # specs SDD (uma por etapa)
├── docs/                    # roteiro de demonstração (Etapa 10)
├── requirements.txt
├── run.py
├── README.md
└── context.md
```

### 8.5 Dependências
- `Flask` (inclui Jinja2 e Werkzeug) e `pytest`. Nenhuma outra sem justificativa registrada aqui.

---

## 9. Padrão de execução (SDD)

Cada etapa passa sempre por quatro fases:

1. **Especificação**: a spec em `specs/etapa-NN-nome.md`, no modelo `specs/_modelo.md`.
2. **Execução**: implementar só o que a spec pede.
3. **Verificação**: conferir cada critério de aceite pela coluna "Como verificar".
4. **Registro**: atualizar a seção 11 e fazer o commit `etapa-NN: <nome>`.

### Regras
- Uma etapa só começa quando a anterior estiver concluída.
- Critério de aceite precisa ser **observável**: um comando, um teste ou uma ação na tela.
- `pytest` roda **todos** os testes, inclusive os das etapas anteriores. Regressão bloqueia a etapa.
- Mudança de escopo durante uma etapa: parar, atualizar este arquivo e a spec, depois continuar.

---

## 10. Roteiro — 10 etapas em 4 blocos

| # | Etapa | Spec | RFs | Bloco |
|---|---|---|---|---|
| 1 | Fundação do projeto | `specs/etapa-01-fundacao.md` | — | 1 · Fundação |
| 2 | Domínio e persistência | `specs/etapa-02-dominio-persistencia.md` | base de RF05, RF11, RF18 | 1 · Fundação |
| 3 | Fundação visual gov.br | `specs/etapa-03-visual-govbr.md` | — | 1 · Fundação |
| 4 | Autenticação e perfis | `specs/etapa-04-autenticacao-perfis.md` | RF01–RF03 | 2 · Entrada |
| 5 | Entrada do pedido | `specs/etapa-05-entrada-pedido.md` | RF04–RF08 | 2 · Entrada |
| 6 | Triagem e tramitação | `specs/etapa-06-triagem-tramitacao.md` | RF09–RF11 | 3 · Tramitação e saída |
| 7 | Análise e saída | `specs/etapa-07-analise-saida.md` | RF12–RF14 | 3 · Tramitação e saída |
| 8 | Consulta e acompanhamento | `specs/etapa-08-consulta-acompanhamento.md` | RF15–RF18 | 3 · Tramitação e saída |
| 9 | Administração e painel | `specs/etapa-09-administracao-painel.md` | RF19–RF22 | 4 · Gestão e entrega |
| 10 | Qualidade e entrega | `specs/etapa-10-qualidade-entrega.md` | todos (verificação) | 4 · Gestão e entrega |

---

## 11. Registro de andamento

| Etapa | Situação | Data | Observações |
|---|---|---|---|
| 1 | Especificada | 21/10/2026 | — |
| 2 | Especificada | 21/10/2026 | — |
| 3 | Especificada | 21/10/2026 | — |
| 4 | Especificada | 21/10/2026 | — |
| 5 | Especificada | 21/10/2026 | — |
| 6 | Especificada | 21/10/2026 | — |
| 7 | Especificada | 21/10/2026 | — |
| 8 | Especificada | 21/10/2026 | — |
| 9 | Especificada | 21/10/2026 | — |
| 10 | Especificada | 21/10/2026 | — |

---

## 12. Decisões

| # | Decisão | Adotado | Data |
|---|---|---|---|
| D01 | Arquitetura e stack | Monolito Flask + Jinja2 + JSON, execução local (seção 8) | 21/10/2026 |
| D02 | Numeração de requisitos | RF01–RF22 (seção 4) | 21/10/2026 |
| D03 | Comprovantes | Tela imprimível com `@media print`, sem gerar PDF no servidor | 21/10/2026 |
| D04 | Notificação | Só aviso dentro do sistema; e-mail fora desta versão | 21/10/2026 |
| D05 | Número do protocolo | `AAAA/NNNNNN`, sequência reinicia a cada ano | 21/10/2026 |
| D06 | Specs | Uma por etapa, em `specs/`, no modelo `_modelo.md` | 21/10/2026 |
| D07 | Exclusão de cadastros | Setores, assuntos e usuários são **desativados**, nunca apagados (preserva o histórico) | 21/10/2026 |
| D08 | Nome da prefeitura | Fictício ("Prefeitura Municipal de Exemplo"), configurável | 21/10/2026 |

> D02 a D08 foram adotadas como padrão porque estavam propostas e ainda não tinham sido respondidas. Qualquer uma pode ser revista: basta atualizar esta tabela e a spec afetada.
