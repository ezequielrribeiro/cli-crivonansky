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

Use the Crivonansky CLI through the shell. Discover the installation at runtime;
never assume machine paths.

## 1. Discover

Run:

```text
python scripts/discover.py
```

Read `cli`, `python`, `state_dir` and `config`. Then run commands as:

```text
<cli> /<pack> <sub> [--option=value ...]
```

The leading `/` is optional outside the TUI. If the skill has a `crivo.py`
wrapper, `python scripts/crivo.py /<pack> ...` is equivalent.

## 2. Work

- Read before writing: `doctor`, `pack list`, `/mapper projects`, then the
  specific read command.
- Mapping: start with `/mapper run code:brief` using an anchor (`path`, `table`,
  `symbol`, `dir` or `changed=true`). Use `code:search`, `code:read` and
  `code:symbol` for exact content; the map is orientation, not source of truth.
- Freshness: after edits run `/mapper run code:skeleton`; if the map is stale,
  regenerate before trusting it. For schema/SQL changes, run `db:snapshot` and
  `db:links`.
- Writes (`/pack install`, `/mapper install|prepare`, `/dev run`, `/docker env
  start`, `/rag sync`, `/watcher start`) require user approval. Never bypass
  approvals.
- Output is a `crivonansky-result` block; read `details:`. `[truncado: ...]`
  means refine with `path`, `glob`, `max_results`, `max_lines` or `budget`.

## 3. References

Load only when needed:

- `references/commands.md` — command catalog and recipes.
- `references/mapper.md` — project resolution, tasks and freshness.
- `references/policy.md` — intents, config and state paths.
- `references/plugin-development.md` — build/install a pack from a distribution.
- `references/troubleshooting.md` — runtime, MCP and common errors.

## 4. MCP

The default integration is MCP lite (`crivonansky_execute` + `crivonansky_help`).
If the tools are available, prefer `crivonansky_execute({command, params})` for
structured calls; otherwise use the CLI. MCP is an adapter, not a requirement.
