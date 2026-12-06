# Política e configuração

## Intents

| Intent | Comportamento |
|---|---|
| `read` | executa direto |
| `write` | exige aprovação do usuário |
| `destructive` | exige aprovação explícita |
| `denied` | nunca executa |

A política é aplicada pelo MCP quando ele está configurado. Sem MCP, a skill
continua exigindo aprovação antes de qualquer escrita pelo CLI.

## Config e estado

- `crivonansky.json` é a base; `crivonansky.local.json` é o overlay da máquina.
- `CRIVONANSKY_CONFIG` aponta outro arquivo; `CRIVONANSKY_HOME` muda o estado.
- O pacote é read-only. Escrita sempre em `<state_dir>`: `packs/`, `workspace/`,
  `runtime/` e `updates/`.
- Mapper por projeto: `knowledge/` e `runs/` em
  `<state_dir>/workspace/mapper/<slug>`. Não edite `knowledge/`; regenere.
- Hooks do mapper são instalados no git do workspace.

## MCP (opcional)

A integração padrão é **CLI + skill**. O `setup` não configura MCP. Para conectar
um agente/sistema que fale MCP:

```text
<cli> mcp config --agent <id|all> --mode lite   # execute + help
<cli> mcp config --agent <id|all> --mode full   # acrescenta o catálogo
<cli> mcp remove --agent <id|all>               # desativa
```
