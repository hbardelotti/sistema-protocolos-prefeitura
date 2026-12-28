# Etapa 04 — Autenticação e perfis

| Campo | Valor |
|---|---|
| **Objetivo** | Permitir que o cidadão se cadastre, que todos os perfis entrem e saiam do sistema, e garantir que cada perfil só acesse a sua área. |
| **Bloco** | 2 · Entrada |
| **Depende de** | Etapas 02 e 03 |
| **Cobre** | RF01, RF02, RF03 · RNF03 · RNF05 (cadastro) · RNF08 (senhas e CSRF) |
| **Commit** | `etapa-04: autenticação e perfis` |

---

## 1. Contexto
A partir da Etapa 05, toda ação depende de **quem** está agindo: o cidadão abre pedidos, o atendente faz a triagem, o servidor analisa. Esta etapa estabelece a identidade do usuário na sessão e o controle de acesso por perfil, além da proteção CSRF, que todos os formulários seguintes vão usar.

Recebe da Etapa 02: o repositório de usuários, o esquema `usuario` e os usuários de exemplo do `flask semear`. Recebe da Etapa 03: o layout, a macro `campo`, os alertas e a página 403.

## 2. Escopo

### 2.1 Inclui
- Cadastro do cidadão, entrada e saída.
- Sessão segura e carregamento do usuário a cada requisição.
- Decoradores de acesso, áreas iniciais de cada perfil e menu por perfil.
- Proteção CSRF para todos os formulários `POST`.

### 2.2 Não inclui
- Cadastro de usuários internos pelo administrador → Etapa 09.
- Recuperação de senha e login gov.br → fora do escopo.
- Conteúdo real das áreas de cada perfil → Etapas 05 a 09.

## 3. Entregáveis

### E1 — Serviço de autenticação (`app/servicos/autenticacao.py`)
- `cadastrar_cidadao(nome, email, cpf, senha, confirmacao, aceite)` → cria usuário com perfil `cidadao` ou lança `DadosInvalidos` com os erros **por campo**.
- `autenticar(email, senha)` → usuário ou `None`. Usuário inativo não autentica.
- Senha guardada com `generate_password_hash`; comparação com `check_password_hash`.
- Validações do cadastro:

| Campo | Regra |
|---|---|
| Nome | De 3 a 120 caracteres, sem contar espaços nas pontas. |
| E-mail | Formato válido, guardado em minúsculas, único no sistema. |
| CPF | 11 dígitos com dígitos verificadores válidos, guardado no formato `000.000.000-00`, único. |
| Senha | Mínimo de 8 caracteres e igual à confirmação. |
| Aceite | Caixa "Li e concordo com o uso dos meus dados apenas para o atendimento dos meus pedidos" marcada (RNF05). |

### E2 — Sessão (`app/rotas/auth.py` e fábrica)
- A sessão guarda **apenas** `usuario_id` e o token CSRF.
- Antes de cada requisição, o usuário é carregado em `g.usuario`; se ele não existir mais ou estiver inativo, a sessão é limpa.
- `session.clear()` ao entrar (evita fixação de sessão) e ao sair.
- Cookie com `HttpOnly` e `SameSite=Lax`.

### E3 — Rotas (Blueprint `auth`)

| Método | Rota | Comportamento |
|---|---|---|
| GET/POST | `/cadastro` | Formulário de cadastro. Sucesso: entra automaticamente, mensagem "Cadastro realizado" e redireciona para `/cidadao/`. Erro: mostra o formulário com mensagem por campo e mantém os valores digitados, exceto as senhas. |
| GET/POST | `/entrar` | E-mail e senha. Sucesso: redireciona para `proximo` (só caminhos internos que começam com `/`) ou para a área inicial do perfil. Erro: mensagem única "E-mail ou senha incorretos", sem revelar qual dos dois está errado. |
| POST | `/sair` | Encerra a sessão e volta para `/` com a mensagem "Você saiu do sistema". |

Usuário já autenticado que acessa `/entrar` ou `/cadastro` é redirecionado para a sua área.

### E4 — Controle de acesso (`app/rotas/acesso.py`)
- `@login_obrigatorio`: sem sessão → redireciona para `/entrar?proximo=<caminho>`.
- `@requer_perfil(*perfis)`: inclui o `login_obrigatorio`; perfil fora da lista → página 403.
- Área inicial por perfil:

| Perfil | Área inicial | Blueprint |
|---|---|---|
| cidadão | `/cidadao/` | `cidadao` |
| atendente | `/atendimento/` | `atendimento` |
| servidor | `/setor/` | `setor` |
| admin | `/admin/` | `admin` |

Nesta etapa, cada área inicial é uma página simples com `<h1>` ("Meus protocolos", "Fila de triagem", "Fila do setor", "Painel") e o nome do usuário. As etapas seguintes preenchem essas páginas.

### E5 — Menu por perfil (bloco `menu` do `base.html`)

| Situação | Itens |
|---|---|
| Sem login | Entrar · Cadastrar-se |
| cidadão | Meus protocolos |
| atendente | Fila de triagem |
| servidor | Fila do setor (com a sigla do setor) |
| admin | Painel |
| Qualquer logado | Nome do usuário · botão "Sair" (formulário `POST`) |

Cada etapa seguinte acrescenta ao menu os itens das telas que criar. O item da página atual recebe `aria-current="page"`.

### E6 — CSRF (`app/rotas/csrf.py`)
- Token aleatório (`secrets.token_urlsafe`) guardado na sessão.
- Macro `csrf()` que gera o `<input type="hidden" name="csrf_token">`, usada em **todo** formulário `POST`.
- Verificação em `before_request` para `POST`: token ausente ou diferente → 400 com página de erro "Sessão expirada. Recarregue a página e tente novamente."

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | O cidadão consegue se cadastrar e já entra no sistema. | Teste: `POST /cadastro` válido cria o usuário com perfil `cidadao`, redireciona para `/cidadao/` e a página mostra o nome dele. |
| CA02 | Cadastro inválido mostra erro por campo e não grava. | Teste parametrizado: e-mail repetido, CPF inválido, CPF repetido, senha curta, confirmação diferente e aceite desmarcado retornam 200 com a mensagem do campo, e `usuarios.json` não muda. |
| CA03 | A senha nunca é guardada em texto puro. | Teste: após o cadastro, o JSON não contém a senha digitada e `senha_hash` é verificável com `check_password_hash`. |
| CA04 | Os perfis entram com as credenciais de exemplo. | Teste: os 5 usuários do `semear` entram e caem na área inicial do seu perfil. |
| CA05 | Credenciais erradas recebem mensagem genérica. | Teste: e-mail inexistente e senha errada mostram a mesma mensagem "E-mail ou senha incorretos". |
| CA06 | Usuário inativo não entra e perde a sessão. | Teste: usuário com `ativo: false` não autentica; um usuário logado que é desativado é deslogado na requisição seguinte. |
| CA07 | Cada perfil só acessa a sua área. | Teste em matriz (5 situações × 4 áreas): sem login → 302 para `/entrar`; perfil dono da área → 200; outros perfis → 403. |
| CA08 | O redirecionamento após o login é seguro. | Teste: `proximo=/cidadao/` é respeitado; `proximo=https://externo.exemplo` e `proximo=//externo.exemplo` levam à área do perfil. |
| CA09 | Sair encerra a sessão. | Teste: após `POST /sair`, acessar `/cidadao/` redireciona para `/entrar`. |
| CA10 | Formulários sem token CSRF são recusados. | Teste: `POST /entrar` sem `csrf_token` ou com token errado retorna 400; com o token da página, funciona. |
| CA11 | O menu muda conforme o perfil. | Teste: anônimo vê "Entrar"; cidadão vê "Meus protocolos" e "Sair"; atendente não vê "Painel". |
| CA12 | O formulário de cadastro é acessível. | Teste: todos os campos de `/cadastro` têm `<label for>`; campos com erro têm `aria-invalid="true"`. **Manual:** o cadastro pode ser feito só pelo teclado. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_autenticacao.py` | CA01 a CA06, CA09, CA10 |
| `tests/test_acesso.py` | CA07, CA08, CA11 |
| `tests/test_cadastro_acessivel.py` | CA12 (parte automática) |

`tests/conftest.py` ganha as *fixtures* `dados_exemplo` (roda o `semear` na pasta temporária) e `entrar_como(perfil)`, e a função `postar(client, url, dados)`, que lê o token CSRF da página antes de enviar o formulário.

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-04: autenticação e perfis` foi feito.
