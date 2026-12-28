# context.md — Sistema de Protocolos da Prefeitura (versão reduzida)

> Documento-base no modelo **SDD (Spec-Driven Development)**. Se o escopo mudar, este arquivo muda **antes** do código.
> Esta é a **versão reduzida e executável** (21/10/2026). O escopo completo de 10 etapas está guardado em `arquivo-escopo-completo/` como referência para evoluções futuras.

---

## 1. Visão geral

| Item | Descrição |
|---|---|
| **Objetivo** | O cidadão abre um pedido (entrada) e a prefeitura analisa e responde (saída), com número de protocolo, prazo e histórico. |
| **Natureza** | Projeto pequeno de demonstração, que roda localmente. |
| **Páginas** | Exatamente **2**: *Cidadão* (`/`) e *Atendimento* (`/atendimento`). |
| **Visual** | Simples e limpo, com cores inspiradas no gov.br (azul `#1351B4`), CSS próprio em um único arquivo. |
| **Stack** | Python 3.11+ · Flask 3 · Jinja2 · arquivos JSON · pytest. |
| **Prefeitura dos exemplos** | "Prefeitura Municipal de Exemplo" (fictícia). |

---

## 2. Páginas

### 2.1 Página do Cidadão — `/`
- **Abrir pedido:** nome, e-mail, assunto e descrição. Ao enviar, mostra o **número** (`AAAA/NNNNNN`), o **código de verificação** e o prazo previsto.
- **Consultar pedido:** número + código. Mostra situação, prazo, histórico e, se houver, a resposta da prefeitura. Não mostra nome nem e-mail.

### 2.2 Página de Atendimento — `/atendimento`
- Protegida por **senha única de atendimento** (formulário na própria página).
- Lista de protocolos com filtro por situação e indicação de atraso.
- Detalhe do protocolo selecionado, com histórico e ações:
  - `Aberto` → **Iniciar análise** (observação opcional);
  - `Em análise` → **Responder**: Deferido ou Indeferido, com texto obrigatório (mínimo de 10 caracteres).

---

## 3. Situações e transições

| Ação | De | Para | Texto |
|---|---|---|---|
| Abrir | — | `ABERTO` | descrição do pedido |
| Iniciar análise | `ABERTO` | `EM_ANALISE` | opcional |
| Responder | `EM_ANALISE` | `DEFERIDO` ou `INDEFERIDO` | **obrigatório** (mín. 10) |

Qualquer outra transição é recusada. Toda ação gera um registro no histórico. `DEFERIDO` e `INDEFERIDO` são finais.
**Prazo:** data de abertura + prazo do assunto (dias corridos). Atrasado = hoje depois do prazo e situação não final.

---

## 4. Erros tratados (cruciais)

| # | Situação de erro | Tratamento |
|---|---|---|
| E1 | Formulário inválido | Mensagem por campo; valores digitados preservados; nada é gravado. |
| E2 | Arquivo JSON inexistente | Tratado como lista vazia (primeira execução). |
| E3 | Arquivo JSON corrompido | O arquivo **não** é sobrescrito; página de erro "Dados indisponíveis" (código 503) e registro no log. |
| E4 | Falha durante a gravação | Escrita atômica (temporário + `os.replace`): o arquivo anterior continua íntegro. |
| E5 | Requisições simultâneas | *Lock* por arquivo; numeração nunca repete. |
| E6 | Consulta com número ou código errado | Mesma mensagem genérica nos dois casos (não revela se o número existe). |
| E7 | Ação fora da situação (ex.: duas pessoas agindo ao mesmo tempo) | Recusada com aviso; nada muda. |
| E8 | Acesso ao atendimento sem senha ou com senha errada | Formulário de senha com mensagem; nenhuma informação de protocolo exibida. |
| E9 | Formulário sem token CSRF | Código 400 com página "Sessão expirada". |
| E10 | Página inexistente / erro inesperado | Páginas 404 e 500 do sistema, sem detalhes técnicos. |
| E11 | Envio muito grande | Limite de 1 MB por requisição (413 com mensagem). |

---

## 5. Fora do escopo desta versão
Cadastro e login de cidadãos · perfis múltiplos e setores com filas próprias · anexos · encaminhamento entre setores · pedido de complemento · painel e cadastros administrativos · notificação por e-mail · limite de tentativas de senha · deploy · banco de dados relacional · marcas oficiais do gov.br ou de prefeituras reais.

---

## 6. Arquitetura

```
Navegador ──HTTP──► app/rotas.py        (2 páginas + ações POST, validação de entrada)
                       │
                       ▼
                   app/protocolos.py    (regras: abrir, consultar, transições, prazo)
                       │
                       ▼
                   app/armazenamento.py (JSON com escrita atômica e lock)
                       │
                       ▼
                   data/assuntos.json · data/protocolos.json · data/sequencia.json
```

Regra: as rotas nunca leem nem gravam JSON; só `armazenamento.py` faz isso.

```
protocolo-prefeitura/
├── app/
│   ├── __init__.py        # create_app, CSRF, tratadores de erro
│   ├── config.py
│   ├── armazenamento.py
│   ├── protocolos.py
│   ├── rotas.py
│   ├── templates/         # base, cidadao, atendimento, erro
│   └── static/estilo.css
├── data/assuntos.json     # assuntos de exemplo (versionado)
├── tests/
├── specs/versao-reduzida.md
├── run.py · requirements.txt · README.md · context.md
└── arquivo-escopo-completo/
```

---

## 7. Configuração

| Variável de ambiente | Padrão | Uso |
|---|---|---|
| `SECRET_KEY` | gerada aleatoriamente a cada execução | Assina a sessão. |
| `SENHA_ATENDIMENTO` | `atendimento123` (aviso no log) | Senha da página de atendimento. |

---

## 8. Registro

| Data | O quê |
|---|---|
| 21/10/2026 | Escopo completo de 10 etapas especificado (arquivado). |
| 21/10/2026 | Escopo reduzido para 2 páginas; spec `specs/versao-reduzida.md`; implementação executável. |
| 21/10/2026 | Versão reduzida **concluída**: 33 testes automatizados passando (CA01–CA15); CA16 e CA17 verificados no navegador (1280 px e 360 px, sem rolagem horizontal, foco visível). |
