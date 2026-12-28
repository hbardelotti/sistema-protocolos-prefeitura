# Etapa 10 — Qualidade e entrega

| Campo | Valor |
|---|---|
| **Objetivo** | Comprovar que o sistema inteiro funciona de ponta a ponta, que cada requisito tem prova, que as telas atendem ao mínimo de acessibilidade e que qualquer pessoa consegue instalar e demonstrar o projeto seguindo a documentação. |
| **Bloco** | 4 · Gestão e entrega |
| **Depende de** | Etapas 01 a 09 |
| **Cobre** | Verificação de RF01–RF22 · RNF01, RNF02, RNF05, RNF07, RNF08 |
| **Commit** | `etapa-10: qualidade e entrega` (e a *tag* `v1.0`) |

---

## 1. Contexto
Cada etapa trouxe os próprios testes, mas nenhuma delas provou o fluxo **completo**, com todos os perfis, só pelas rotas, como um usuário faria. Esta etapa não acrescenta funcionalidades: ela fecha o projeto com provas transversais (ponta a ponta, acessibilidade e segurança em todas as páginas), rastreabilidade entre requisitos e testes, dados prontos para demonstração e a documentação de entrega.

Recebe das Etapas 01 a 09: o sistema completo e a suíte de testes de cada etapa.

## 2. Escopo

### 2.1 Inclui
- Teste de ponta a ponta usando só as rotas HTTP.
- Varredura automática de acessibilidade e de CSRF em todas as páginas.
- Lista de verificação manual de acessibilidade.
- Matriz de rastreabilidade RF → etapa → critérios → testes.
- Protocolos de exemplo no `flask semear`.
- Roteiro de demonstração e `README.md` final.
- *Tag* `v1.0` no Git.

### 2.2 Não inclui
- Novas funcionalidades. Qualquer falha encontrada aqui é corrigida na etapa de origem, com o critério de aceite correspondente revisado, e registrada na seção 11 do `context.md`.
- Deploy: fora do escopo.

## 3. Entregáveis

### E1 — Teste de ponta a ponta (`tests/test_ponta_a_ponta.py`)
Um único teste que usa **apenas** o cliente HTTP (nenhuma chamada direta a serviços ou repositórios) e percorre, com o relógio fixo:
1. um cidadão novo se cadastra;
2. abre um protocolo com um anexo e confere o comprovante;
3. o atendente assume a triagem e encaminha a SEOB com despacho;
4. o servidor de Obras encaminha a SEFIN; o de Finanças pede complemento;
5. o cidadão vê a novidade, responde com um anexo;
6. Finanças registra a decisão `DEFERIDO` e arquiva;
7. o cidadão abre o comprovante de encerramento;
8. a consulta pública mostra `Arquivado` sem dados pessoais;
9. o painel do administrador mostra 1 protocolo arquivado.

Ao final, confere que o protocolo tem 8 movimentações (abrir, assumir, encaminhar a SEOB, encaminhar a SEFIN, pedir complemento, responder, decidir, arquivar), na ordem esperada.

### E2 — Varredura de páginas (`tests/test_varredura.py`)
Uma lista declarada de páginas `GET` (públicas e de cada perfil, com um protocolo em cada situação criado pela *fixture*) é visitada, e em **cada** página verifica-se:
- código 200;
- `lang="pt-BR"`, `<title>` não vazio, exatamente um `<h1>` e um `<main id="conteudo">`;
- todo `input` (exceto `hidden`), `select` e `textarea` com `<label for>` correspondente;
- toda `<img>` com `alt`;
- nenhum `id` repetido;
- todo `<form method="post">` com o campo `csrf_token`.

A lista de páginas fica no próprio teste, e um teste auxiliar confere que toda rota `GET` registrada no Flask (exceto `static`, `saude` e downloads) está na lista, para que nenhuma tela fique de fora.

### E3 — Verificação manual de acessibilidade (`docs/checklist-acessibilidade.md`)
Tabela com cada item, a tela verificada, o resultado (OK/Falha) e a data:
- navegação completa do fluxo do cidadão só pelo teclado, com foco sempre visível;
- link "Ir para o conteúdo" funcionando;
- zoom de 200% sem perda de conteúdo nem rolagem horizontal;
- larguras de 360 px e 1280 px nas telas principais;
- mensagens de erro anunciadas por leitor de tela (NVDA ou o leitor do sistema) em um formulário;
- nenhuma informação transmitida só por cor (*tags* e barras do painel).

### E4 — Matriz de rastreabilidade (`docs/rastreabilidade.md`)
Tabela com uma linha por RF (RF01 a RF22) e por RNF (RNF01 a RNF08): requisito, etapa, critérios de aceite que o comprovam e arquivos de teste. Um teste (`tests/test_rastreabilidade.py`) lê o arquivo e confere que todos os códigos aparecem e que todo arquivo de teste citado existe.

### E5 — Protocolos de exemplo (`flask semear --com-protocolos`)
Além dos cadastros da Etapa 02, cria protocolos da cidadã de exemplo para a demonstração:
- pelo menos 1 protocolo em cada uma das 8 situações, com as movimentações coerentes (criados pelos serviços, não escritos à mão no JSON);
- 2 protocolos atrasados em andamento;
- 1 protocolo com novidade não vista.

### E6 — Roteiro de demonstração (`docs/roteiro-demonstracao.md`)
Passo a passo de até 15 minutos, com as contas de exemplo, que mostra: consulta pública, cadastro, abertura com anexo e comprovante, triagem, encaminhamento, complemento, decisão, comprovante de encerramento, linha do tempo e painel. Cada passo diz o que clicar e o que deve aparecer.

### E7 — `README.md` final
- O que é o projeto e para que serve (com aviso de que usa dados fictícios).
- Requisitos, instalação no Windows e no Linux/macOS, `flask semear --com-protocolos`, como rodar e como testar.
- Contas de demonstração.
- Estrutura de pastas e arquitetura em camadas (resumo da seção 8 do `context.md`).
- Metodologia SDD: links para `context.md` e para as specs.
- Limitações conhecidas e evoluções possíveis: e-mail, limite de tentativas na consulta pública, banco relacional, login gov.br, suspensão do prazo enquanto aguarda o cidadão.

### E8 — Erros em produção local
Com `debug` desligado (`FLASK_DEBUG=0`), uma exceção não tratada mostra a página 500 do sistema, sem rastreamento de pilha.

### E9 — Versão
*Tag* `v1.0` no commit desta etapa.

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | O fluxo completo funciona só pelas rotas. | Teste: `test_ponta_a_ponta.py` passa e o protocolo termina com as 8 movimentações da E1, na ordem esperada. |
| CA02 | Todas as páginas passam na varredura de acessibilidade. | Teste: `test_varredura.py` passa para todas as páginas da lista. |
| CA03 | Nenhuma tela fica fora da varredura. | Teste: toda rota `GET` registrada (com as exceções declaradas) está na lista de páginas. |
| CA04 | Todo formulário `POST` tem CSRF. | Teste: incluído na varredura (E2). |
| CA05 | Todo requisito tem prova. | Teste: `test_rastreabilidade.py` confirma que RF01–RF22 e RNF01–RNF08 estão na matriz e que os arquivos de teste citados existem. |
| CA06 | A verificação manual de acessibilidade foi feita. | **Manual:** `docs/checklist-acessibilidade.md` preenchido, com todos os itens "OK" ou com a falha corrigida e reverificada. |
| CA07 | Os dados de demonstração cobrem todas as situações. | Teste: após `semear --com-protocolos`, há pelo menos 1 protocolo em cada situação, 2 atrasados e 1 com novidade, e todos passam pela validação de esquema. |
| CA08 | Erro inesperado não expõe detalhes técnicos. | Teste: com uma rota de teste que lança exceção e `TESTING`/`DEBUG` desligados para esse caso, a resposta é 500, usa a página do sistema e não contém `Traceback`. |
| CA09 | A instalação do zero funciona seguindo o README. | **Manual:** em uma pasta nova, clonar o repositório e seguir o README até o sistema rodar com os dados de exemplo, sem passos não documentados. |
| CA10 | O roteiro de demonstração funciona. | **Manual:** executar o roteiro inteiro com os dados de exemplo, em até 15 minutos, sem desvios. |
| CA11 | A suíte completa passa. | **Manual:** `pytest` sem falhas e sem testes ignorados. |
| CA12 | A versão está marcada. | **Manual:** `git tag` lista `v1.0` apontando para o commit `etapa-10: qualidade e entrega`. |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_ponta_a_ponta.py` | CA01 |
| `tests/test_varredura.py` | CA02, CA03, CA04 |
| `tests/test_rastreabilidade.py` | CA05 |
| `tests/test_semear.py` (ampliado) | CA07 |
| `tests/test_erros.py` | CA08 |

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-10: qualidade e entrega` foi feito.
