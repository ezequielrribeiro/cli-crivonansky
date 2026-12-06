---
name: crivonansky
description: Operate the Crivonansky CLI and packs (mapper, docker, dev, rag, watcher, db, web, desktop, llm, pack) for code/database mapping, pack authoring, agent integration, configuration and diagnostics.
license: MIT
compatibility: Requires uv (Python comes with uv); Docker/MySQL optional; /desktop on Windows.
metadata:
  version: "0.4"
  homepage: https://github.com/ezequielrribeiro/cli-crivonansky
---

# Crivonansky

Use Crivonansky through **MCP lite** when the tools are available; use the shell
CLI only as fallback.

## 1. Choose the path (in order)

1. If `crivonansky_execute` exists, use it:
   - `crivonansky_help({command})` for usage.
   - `crivonansky_execute({command: "/mapper run code:search", params: {...}})`.
2. Otherwise run `python scripts/discover.py`, read `cli`, and run:
   - `<cli> /<pack> <sub> [--option=value ...]`.

Do not use both paths for the same task. MCP applies the read/write policy; the
CLI fallback does not.

## 2. Work

- Read before writing: `doctor`, `pack list`, `/mapper projects`, then the
  specific read command.
- Mapping: start with `/mapper run code:brief` using an anchor (`path`, `table`,
  `symbol`, `dir` or `changed=true`). Use `code:search`, `code:read` and
  `code:symbol` for exact content; the map is orientation, not source of truth.
- Freshness: after edits run `/mapper run code:skeleton`; if stale, regenerate
  before trusting it. For schema/SQL changes, run `db:snapshot` and `db:links`.
- Writes (`/pack install`, `/mapper install|prepare`, `/dev run`, `/docker env
  start`, `/rag sync`, `/watcher start`) require user approval. If MCP blocks a
  write, ask for `allow_write`; do not bypass via shell without explicit consent.
- Output is a `crivonansky-result` block; read `details:`. `[truncado: ...]`
  means refine with `path`, `glob`, `max_results`, `max_lines` or `budget`.

## 3. References

Load only when needed:

- `references/commands.md` — command catalog and recipes.
- `references/mapper.md` — project resolution, tasks and freshness.
- `references/policy.md` — intents, config and state paths.
- `references/plugin-development.md` — build/install a pack from a distribution.
- `references/troubleshooting.md` — runtime, MCP and common errors.

## 4. CLI fallback

Use `python scripts/crivo.py /<pack> ...` when the MCP tools are not present or
the agent has no MCP support. The CLI is the same engine; MCP is only an adapter.
