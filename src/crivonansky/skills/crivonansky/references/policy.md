# Política e configuração

## Intents

| Intent | Comportamento |
|---|---|
| `read` | executa direto |
| `write` | exige aprovação/allow_write |
| `destructive` | exige aprovação e allow_destructive |
| `denied` | nunca executa pelo MCP |

O MCP classifica por `mcp.commands` → padrões embutidos → `mcp.default_intent`.
Comando desconhecido nunca é `read`.

Bloqueios fixos: `/docker shell`, `/dev run watch`/`--watch`/`--watch-background`, `/watcher run` e
`/watcher {clip,folder} start`.

## Config e estado

- `crivonansky.json` é a base; `crivonansky.local.json` é o overlay da máquina.
- `CRIVONANSKY_CONFIG` aponta outro arquivo; `CRIVONANSKY_HOME` muda o estado.
- O pacote é read-only. Escrita sempre em `<state_dir>`: `packs/`, `workspace/`,
  `runtime/` e `updates/`.
- Mapper por projeto: `knowledge/` e `runs/` em
  `<state_dir>/workspace/mapper/<slug>`. Não edite `knowledge/`; regenere.
- Hooks do mapper são instalados no git do workspace.

## MCP lite

O `setup` configura `crivonansky-mcp --lite` (ferramentas `execute` e `help`).
Use `--mcp full` para expor também o catálogo `commands`, ou `--mcp off` para
remover o servidor. A skill continua funcionando via CLI.
