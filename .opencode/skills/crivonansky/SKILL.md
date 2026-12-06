---
name: crivonansky
description: Operate the Crivonansky CLI and packs (mapper, docker, dev, rag, watcher, db, web, desktop, llm, pack) for code/database mapping, pack authoring, agent integration, configuration and diagnostics.
license: MIT
compatibility: Requires uv (Python comes with uv); Docker/MySQL optional; /desktop on Windows.
metadata:
  version: "0.5"
  homepage: https://github.com/ezequielrribeiro/cli-crivonansky
---

# Crivonansky

Integre pelo **CLI**. O MCP é opcional e só entra quando o usuário pedir para
conectar um agente/sistema que fale MCP.

## 1. Descobrir

Execute `python scripts/discover.py` e leia `cli`, `python`, `state_dir` e
`config`. Nunca presuma caminho de máquina. Em seguida:

```text
<cli> --version
<cli> doctor
<cli> /pack list
```

## 2. Trabalhar

- Leia antes de escrever: `doctor`, `pack list`, `/mapper projects` e o comando
  específico.
- Mapeamento: comece com `/mapper run code:brief` usando âncora (`path`, `table`,
  `symbol`, `dir` ou `changed=true`). Use `code:search`, `code:read` e
  `code:symbol` para o conteúdo exato; o mapa é orientação, não fonte da verdade.
- Frescor: depois de editar, rode `/mapper run code:skeleton`; se mudou
  schema/SQL, rode `db:snapshot` e `db:links`.
- Escritas (`/pack install`, `/mapper install|prepare`, `/dev run`,
  `/docker env start`, `/rag sync`, `/watcher start`) exigem aprovação do
  usuário. Não contorne isso pelo shell.
- A saída é um bloco `crivonansky-result`; leia `details:`. `[truncado: ...]`
  pede refino com `path`, `glob`, `max_results`, `max_lines` ou `budget`.

## 3. Skills adicionais

Packs podem publicar skills extras (`crivonansky-<pack>`). Elas são instaladas
ao lado desta skill principal por `crivonansky skill install`/`setup` e por
`/pack install`. Carregue a skill do pack quando a tarefa for daquele domínio.

## 4. Referências

Carregue só quando precisar:

- `references/commands.md` — catálogo e receitas.
- `references/mapper.md` — projeto, tarefas e frescor.
- `references/policy.md` — intents, config e permissões.
- `references/plugin-development.md` — criar/instalar/distribuir packs.
- `references/troubleshooting.md` — runtime, MCP e erros comuns.

## 5. Execução

Fora da TUI, use o CLI em modo não interativo e o exit code:

```text
<cli> /mapper run code:search --pattern alugar
<cli> /docker env list
```

O wrapper `python scripts/crivo.py /<pack> ...` resolve o binário em runtime.

## 6. MCP (opcional)

Não configure MCP por padrão. Se o usuário pedir integração com um agente ou
sistema MCP, ofereça:

```text
<cli> mcp config --agent <id|all> --mode lite
<cli> mcp remove --agent <id|all>
```

O MCP aplica a política `read`/`write`/`destructive`/`denied`; a skill continua
funcionando sem ele.
