# Etapa NN — <Nome da etapa>

| Campo | Valor |
|---|---|
| **Objetivo** | <uma frase: o que existe ao final que não existia antes> |
| **Bloco** | <1 · Fundação / 2 · Entrada / 3 · Tramitação e saída / 4 · Gestão e entrega> |
| **Depende de** | <etapas> |
| **Cobre** | <RFs e RNFs> |
| **Commit** | `etapa-NN: <nome>` |

---

## 1. Contexto
Por que esta etapa existe e o que ela recebe pronto das etapas anteriores.

## 2. Escopo

### 2.1 Inclui
- ...

### 2.2 Não inclui
- ... → Etapa X

## 3. Entregáveis
Cada entregável nomeia arquivos e comportamentos concretos.

### E1 — <nome>
...

## 4. Critérios de aceite

| Código | Critério | Como verificar |
|---|---|---|
| CA01 | <condição observável> | <comando, teste ou ação na tela> |

## 5. Testes automatizados exigidos

| Arquivo | Cobre |
|---|---|
| `tests/test_<nome>.py` | CA.. |

Critérios marcados como **manual** na coluna "Como verificar" não têm teste automatizado e são conferidos à mão.

## 6. Definição de pronto
A etapa está concluída quando todos os critérios de aceite estão atendidos, `pytest` passa por inteiro (incluindo os testes das etapas anteriores), a seção 11 do `context.md` foi atualizada para "Concluída" com a data e o commit `etapa-NN: <nome>` foi feito.
