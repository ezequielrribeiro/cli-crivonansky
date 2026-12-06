# AGENTS.md — Crivonansky CLI

## Entrypoint & Run

- Entry: `python -m crivonansky` (`src/crivonansky/cli/run.py`) — bootstrap do runtime, registry, context, loader e executor (via `src/crivonansky/factory.py:build_executor()`), e então a TUI.
- REST API entry: `api_server.py` — FastAPI server exposing command execution over HTTP. Run via `python api_server.py` (or `.\api.ps1` which activates `.venv` first). Options: `--host` (default `127.0.0.1`), `--port` (default `8000`), `--reload`.
- Run: `python -m crivonansky` (ou `.\run.ps1`: ativa `.venv`, exporta `PYTHONPATH=src`/`CRIVONANSKY_PACKS` e roda `migrate` antes do comando).
- Instalação/atualização: `install.ps1` (raiz) instala uv, provisiona Python 3.12, roda `uv tool install` do wheel, instala os `.crivopack`, deixa `crivonansky` no PATH e integra a skill via CLI. O MCP é opcional e fica desativado por padrão (`crivonansky mcp config|remove`). `crivonansky update` usa `release.json` e, no Windows, delega a substituição a um helper destacado. Não há mais bootstrap de venv/pip.
- Launchers de checkout: `crivonansky.cmd`/`crivonansky.ps1` usam o `.venv` do `uv sync` e delegam para `python -m crivonansky`. O `Crivonansky.exe` stub e o zip portátil foram removidos.
- Diagnóstico: `crivonansky doctor [--json]` (python, uv, binários, state dir, config, packs e agentes).
- Dependencies: `uv sync --extra dev` (dev/testes; Python 3.10+). Cada pack declara as próprias deps no respectivo `packs/<nome>/pyproject.toml`; o núcleo instala só as base (textual, rich, fastapi...).

## Architecture

- **`src/crivonansky/`** — framework: `Command` (ABC), `CommandRegistry`, `CLIContext`, `CommandParser` (uses `shlex`), `CommandExecutor` (captures stdout via `io.StringIO`), `load_commands` (dynamic import via `importlib`), and `result_block` (the `crivonansky-result` envelope + clipboard used by `/help`).
- **`src/crivonansky/run/`** — task runner subsystem (gulp.js-style). `task`, `src`, `dest`, `series`, `parallel`, `watch`, `cmd`. Loads `runfile.py` dynamically. See dedicated section below.
- **`src/crivonansky/commands/`** — comandos embutidos no SDK: `/help` (`help.py`) e `/pack` (`pack.py` + `pack_handlers.py`); sempre disponíveis, sem instalação.
- **`src/crivonansky/packs/`** — pack infrastructure: `manifest.py` (`PackManifest`/`SubCommand`), `dispatch.py` (`PackCommand`), `confirm.py`/`progress.py` (ganchos de UI), `runtime.py` (venv por pack em `state/packs/<cmd>/venv`; `pack_python`/`pack_venv_dir`) and `config.py` (state dir, stdlib JSON). Shared helpers in `helpers/` (`proc.py`: PowerShell/Docker; `markdown.py`: HTML→Markdown). One command per domain, handlers imported lazily.
- **`src/crivonansky/plugins/`** — descoberta de packs (`discover_packs`): builtins, `--pack-dir`/`CRIVONANSKY_PACKS`, entry points do grupo `crivonansky.packs` e store em `state/packs`; `schema.py` valida o `crivonansky-pack.json`/`[tool.crivonansky]` (api, platform, entry, `runtime` = `""`/`"venv"` + `requirements`, `skills` = skills extras).
- **`packs/`** — todos os packs como distribuições independentes (`pyproject.toml` + `crivonansky-pack.json` + `src/crivonansky_pack_<nome>/`): `llm`, `docker`, `web`, `dev`, `db`, `desktop`, `rag`, `watcher` e `mapper`.
- **TUI** (`src/crivonansky/cli/app.py` + `log.py` + `logo.py`) — Textual app. Built-in commands `/clear` and `/quit` are handled in TUI, not as plugins. No `on_mount`, `logo.banner()` é escrito no log como texto inicial (arte em caracteres do boneco com cigarro escorado no nome estilizado — versão compacta em telas estreitas — seguida da dica de `/help`); o cabeçalho exibe só o título. Dropdown on `/` key (with descriptions and `Tab` completion), history with `↑`/`↓` (persisted via `platformdirs`; override with `CRIVONANSKY_HISTORY`). A barra de comando é um `TextArea` com quebra automática de linha (`Enter` envia, `Tab` completa); o histórico abre do último comando digitado para o primeiro. `WrappingRichLog` wraps at the panel width, re-renders on resize (reflow), pauses auto-scroll on wheel-up and adds search (`Ctrl+F`), save (`Ctrl+S`), end (`F2`), wrap toggle (`F4`) and clear (`Ctrl+L`). Output export honors `CRIVONANSKY_OUTPUT_DIR`.
- **Config files**: o template versionado é `src/crivonansky/crivonansky.example.json`; na primeira execução `crivonansky migrate` copia para `state_dir()/crivonansky.json`, mescla o overlay `crivonansky.local.json` e move workspaces antigos. `run.ps1` roda o migrate antes do comando.
- **`src/crivonansky/paths.py`** — `state_dir()` (`CRIVONANSKY_HOME` ou platformdirs), `config_file()`, `example_file()`, `pack_state_dir()`, `packs_store_dir()`, `runtime_dir()`. O pacote instalado é read-only; escrita sempre no state dir.
- **`src/crivonansky/api/`** — superfície pública para packs (`PackManifest`, `SubCommand`, `Option`, `Action`, `Args`, `paths`, `pack_python`, `pack_venv_dir`, `redact_*`, `result_block`, `proc`), estável dentro de `API_VERSION` (`src/crivonansky/version.py`).
- **`src/crivonansky/migrate.py`** — migração única (`python -m crivonansky migrate`): config inicial, merge de overlay/config antigos e workspaces legados.
- **`src/crivonansky/bootstrap/`** — verificação de Python/deps do runtime uv; não cria venv nem re-executa.
- **`src/crivonansky/uv.py`** — fachada do uv (`tool install`, `python install`, `venv`, `pip`).
- **`src/crivonansky/integration/`** — registro dos quatro agentes, instalação da skill principal + skills extras de packs e configuração opcional do MCP (`setup`, `skill`, `mcp config|remove`).
- **`src/crivonansky/skills/`** — skill Agent Skills empacotada (SKILL.md, references, scripts e pack-template).
- **`src/crivonansky/update.py`** — `crivonansky update` (`release.json`, download, hash, rollback).
- **`src/crivonansky/doctor.py`** — diagnóstico do núcleo (`crivonansky doctor`).

## Commands

| Command | File | Notes |
|---|---|---|
| `/help` | `src/crivonansky/commands/help.py` | Lists commands with each plugin `help_text` inside a `crivonansky-result` block (copied to clipboard) |
| `/pack` | `src/crivonansky/commands/pack.py` | Instalador de plugins: `list`, `install --ref <wheel\|dir\|.crivopack\|git+URL>`, `remove --name`, `update --name\|--all`, `doctor` |
| `/desktop` | `packs/desktop/src/crivonansky_pack_desktop/pack.py` | `PLATFORM=win32`. `apps` (apps/workspaces + Virtual Desktop), `task` (start/resume/report/list) e `metrics` (trimestre). `VirtualDesktop11.exe` em `state/workspace/desktop/bin/` (não versionado) |
| `/docker` | `packs/docker/src/crivonansky_pack_docker/pack.py` | Ambientes e contêineres: `env list\|start\|stop\|init` (config única), `exec`, `shell`, `logs` |
| `/db` | `packs/db/src/crivonansky_pack_db/pack.py` | Dumps MySQL: `tools --optimize\|--install`. Binário em `state/workspace/db/bin/mysql`; utilitários em `crivonansky_pack_db/tools/` |
| `/web` | `packs/web/src/crivonansky_pack_web/pack.py` | Páginas web em Markdown: `convert --site <url>` e `capture start\|capture\|stop`. Handlers em `handlers/` |
| `/dev` | `packs/dev/src/crivonansky_pack_dev/pack.py` | Tasks do runfile (`run`, `watch`, `list`, `init`), `git` e ciclo de vida de pack (`plugin` gera o pacote, `pack` gera o `.crivopack`, `venv` prepara o runtime isolado) |
| `/llm` | `packs/llm/src/crivonansky_pack_llm/pack.py` | Envia prompt para o CapoeiraHost (`send --prompt`) |
| `/mapper` | `packs/mapper/src/crivonansky_pack_mapper/pack.py` | Pack único de **mapeamento** (`code:*` com recall/callers/blast/notes, `db:*`, `context:pack`, `knowledge:verify|evals`, `audit:*`, `graph:stats|viz`) + lifecycle (`install`, `prepare`, `config`), `ask`, `hooks` e relatórios. Biblioteca em `crivonansky_pack_mapper/{,core/}` |
| `/rag` | `packs/rag/src/crivonansky_pack_rag/pack.py` | Cliente multi-fonte de RAG: `list`, `import`, `sync`, `search`, `serve` e `ask`. Biblioteca em `crivonansky_pack_rag/core/` |
| `/watcher` | `packs/watcher/src/crivonansky_pack_watcher/pack.py` | Observadores genéricos: `list`, `clip` (`start\|stop\|status`), `folder` (`start\|stop\|status`) e `run`. Executa blocos `crivonansky` com a política global do MCP. Biblioteca em `crivonansky_pack_watcher/core/` |

## Mapper plugin (`/mapper`)

The mapper keeps its code under `packs/mapper/src/crivonansky_pack_mapper/`; o
runtime (`venv`, `vendor`) fica em `state/packs/mapper/` e os dados
(`workspace/` com `mapper.yaml`, `knowledge/`, `runs/`) em `state/workspace/mapper/`.
A fixture versionada fica em `fixture/exemplo-locadora/` dentro do pacote. O ponto
de entrada é
`packs/mapper/src/crivonansky_pack_mapper/pack.py`; it is a **single pack**, with no capabilities.

Escopo: apenas mapeamento de código-fonte e banco de dados. Execução, patch, monitores,
estado, validação e RAG **não** pertencem a este pack (use `/docker`, `/dev`,
`/dev git` e o MCP nativo; RAG/`/rag` virá em plano próprio).

Code navigation is **JIT** (`code:search`/`read`/`outline`/`symbol` over a light
`skeleton/project.json`); source code is not vectorized.

| File | Responsibility |
|---|---|
| `mcp_server.py` (raiz) | Fachada fina do MCP nativo; a implementação vive em `src/crivonansky/mcp/` (`server`, `catalog`, `policy`, `runner`) e expõe todos os comandos por `commands`/`help`/`execute`, com restrições globais na seção `mcp` e escrita bloqueada por padrão |
| `packs/mapper/src/crivonansky_pack_mapper/pack.py` + `handlers/` | Entrada do `/mapper`: `MapperPackManifest`, lifecycle, `ask`, `hooks` e subcomandos comuns |
| `crivonansky_pack_mapper/core/pack_manifest.py` | `MapperPackManifest` (TASKS + loader; só constantes, sem PyYAML) |
| `crivonansky_pack_mapper/core/commands.py` | Implementação de `run`/`tasks`/`prompt`, sem despacho |
| `crivonansky_pack_mapper/core/cli.py` | Fachada de compatibilidade: `execute()` delega ao `PackCommand` |
| `crivonansky_pack_mapper/core/packs.py` | Descoberta via `crivonansky.plugins.discover_packs()` e mapa `tarefa -> dono` |
| `crivonansky_pack_mapper/ops.py` | `install`, `prepare`, `config` (fixture via `/dev run --task fixture_setup` e `/docker env`) |
| `crivonansky_pack_mapper/install.ps1` | Cria o venv em `state/packs/mapper/venv` com `uv`, instala o `requirements.txt`, prepara `state/workspace/mapper` e grava a seção `mapper` no `crivonansky.local.json` |
| `crivonansky_pack_mapper/core/bootstrap.py` | Checks PyYAML/pyperclip/sqlglot in the current interpreter and returns a uv hint; **never** mutates `sys.path` |
| `crivonansky_pack_mapper/core/config.py` | Loads the `mapper:` section of `crivonansky.json` (precedence: `--config` → `MAPPER_CONFIG`/`HARNESS_CONFIG` → `crivonansky.json` → legacy `workspace/mapper.yaml`/`harness.yaml`) and resolves relative paths |
| `crivonansky_pack_mapper/core/engine.py`, `formatter.py`, `sinks.py` | Execução direta das tarefas (sem contrato de blocos), envelope de resultado e sinks |
| `crivonansky_pack_mapper/core/task_types.py` | `TaskResult`/`TaskContext`/`TaskSpec` (nunca nomear de `types.py`) |
| `crivonansky_pack_mapper/core/progress.py` | Progresso ao vivo das tarefas longas (sink da TUI, stderr, log) |
| `crivonansky_pack_mapper/filters.py` | Recorte compartilhado de diretórios/arquivos do repositório legado |
| `crivonansky_pack_mapper/profiles.py` | Perfis de stack (`legacy.stack`): extensões, linguagens, imports e dialeto SQL |
| `crivonansky_pack_mapper/astsym.py` | Símbolos (ast-grep + fallback regex/chaves) para o esqueleto e o `db:links` |
| `src/crivonansky/security/redact.py` | Sanitização de saída (LGPD/segredos); `crivonansky_pack_mapper/core/redact.py` é só um reexport de compatibilidade |
| `crivonansky_pack_mapper/asking.py` | Montagem do `ask`: mapa e orçamento de tokens |
| `crivonansky_pack_mapper/tasks/` | Catálogo do pack de mapeamento (`code:*`, `db:*`, `context:pack`, `knowledge:verify|evals`, `audit:*`, `graph:stats|viz`, `env:check`, `prompt`) |
| `crivonansky_pack_mapper/manifest.py` | Manifesto de frescor (`knowledge/manifest.json`), `knowledge:verify` e status por arquivo |
| `crivonansky_pack_mapper/notes.py` | Notas Markdown (`notes.path`, frontmatter `touches`) consumidas pelo brief |
| `crivonansky_pack_mapper/metrics.py` | Métricas opt-in (`metrics.enabled`) em `runs/metrics/`, com redact |
| `crivonansky_pack_mapper/refresh.py` | Refresh opt-in (`--refresh`, `refresh.mode=stat|hash`) |
| `crivonansky_pack_mapper/graphdb.py` | Store SQLite (`graph.sqlite`), cache incremental e consultas de impacto |
| `crivonansky_pack_mapper/briefing.py` | Montagem do `code:brief` (âncora, impacto, budget, omissões) |
| `crivonansky_pack_mapper/audit.py` | Ledger de remoção/migração e verificação fail-closed |
| `crivonansky_pack_mapper/evals.py` | 5 tarefas-ouro e métricas do brief (`runs/evals/`) |
| `crivonansky_pack_mapper/scripts/` | `eval_brief.py` (M5) e `benchmark.py` (X.2) |
| `crivonansky_pack_mapper/core/` | Infra compartilhada: engine, config, formatter, sinks, redact, `args.py`, `paths.py` e `packs.py` |

Lifecycle subcommands:

```text
/mapper install [--force] [--skip-docker] [--check-only] [--python CAMINHO] [--config CAMINHO] [--project NOME]
/mapper prepare [--full] [--config CAMINHO] [--project NOME]
/mapper config [--config CAMINHO] [--project NOME]
/mapper projects [--config CAMINHO]
```

Contract subcommands:

```text
/mapper run <task> [--chave valor ...] [--yes] [--dry-run] [--config CAMINHO] [--project NOME]
/mapper ask --question "pergunta" [--context map,brief,skeleton,db,code[,rag:<fonte>]] [--budget TOKENS] [--project NOME]
/mapper prompt | tasks | run env:check
/mapper hooks install|uninstall|status [--project NOME]
```

Notes:

- Só `/mapper` é registrado; não há capacidades nem `--capability`.
- **Vários projetos**: `mapper.projects` (nome → bloco) + `default`; o projeto efetivo vem
  de `--project` → `MAPPER_PROJECT` → `default`, o bloco é mesclado sobre a base da seção e
  o workspace padrão vira `<workspace base>/<slug>`. Sem `projects`, a seção plana continua
  valendo (um projeto). `knowledge/`, `runs/` e `graph.sqlite` seguem o workspace do projeto;
  `/mapper projects` lista o que está declarado e os hooks gravam `--project` no script.
- `prepare` runs `db:snapshot` → `code:skeleton` → `db:links`. The skeleton must run
  before `db:links` so the `symbol` field of the links can be resolved. O banco vem de
  `legacy.schema_dump` ou de um MySQL já no ar; o pack não sobe/derruba contêineres.
- A fixture versionada sobe por `/dev run --task fixture_setup` (setup.ps1) e para por
  `/docker env stop --env exemplo-locadora` (compose em `docker.environments`).
- `code:skeleton` has levels (`index`/`map`/`dir`/`part`) and writes `MAP.md` +
  `dirs/*.md`; `split_map` (`skeleton.map_split`) writes the complete map as
  `map/part-NNN.md` + an index in `MAP.md` when it exceeds `map_part_chars`.
  `legacy.exclude`/`skeleton.exclude` and `skeleton.max_symbols` control the scan/output.
  PHP files with mixed HTML are masked before parsing, so symbols/SQL after `<script>`
  or HTML comments are not lost.
- Python SQL extraction in `db:links` and `code:skeleton` (the `tables` field / `tab:`
  in `MAP.md`) uses `ast`, so comments, triple-quoted strings, prefixes and implicit
  concatenation are respected;
  `from datetime import datetime` is not read as `FROM datetime`, and text that only
  mentions a keyword (`update.php`) is discarded. Files that do not compile fall back
  to the textual extractor with comments masked.
- `db:links` accepts schema-qualified tables, literal (`schema_a.tb_x`) or PHP
  interpolated (`{$this->db}.tb_x`, `$this->db.tb_x`); the qualifier is masked before
  `sqlglot` and returned as `schema`/`schema_ref` in the link. Class properties resolve
  only from a unique literal (`private $tabela = 'tb_x';`), and the table is stored
  without the qualifier. `code:brief` lists one item per file and summarizes the other
  spans in `also` (`also_omitted` for the excess).
- `prompt` (core) builds its catalog from the live registry on every run: tasks, params,
  intent and description. No hardcoded task list and no clipboard call in the handler;
  output uses the normal sinks (`crivonansky-result` block + clipboard, `--no-clipboard`
  honored).
- `policy.redact` is on by default (PII, secrets, sensitive `db:query` columns); the
  canonical implementation lives in `src/crivonansky/security/redact.py` so the native MCP applies
  the same policy.
- Patch application is **not** part of the pack: use `/dev git` (`git apply`). Execution
  uses `/docker` and `/dev`. Watch/state/validation/clean/RAG are out of scope.
- `packs/mapper/src/crivonansky_pack_mapper/pack.py` e `crivonansky_pack_mapper/core/pack_manifest.py`
  must remain importable **without** PyYAML/sqlglot: `discover()` os importa no boot.
  So that `/mapper install` works on a bare host venv, keep heavy imports inside methods.
- Mapper runtime deps são declaradas em `packs/mapper/pyproject.toml` (entram com o
  wheel) e em `crivonansky_pack_mapper/requirements.txt`. As tarefas rodam **dentro**
  do processo do CLI, então o `/mapper install` instala os requirements no
  `HostPython` (o `sys.executable` do CLI) além de manter
  `state/packs/mapper/venv` para `tools.python`/diagnóstico.
  `bootstrap.ensure_deps()` only checks — it never inserts site-packages into `sys.path`.
  `tasks/db.py` e `tasks/links.py` importam `sqlglot` de forma tolerante: `code:*`
  funciona sem ele; `db:snapshot`/`db:query` respondem `unavailable` e `db:links`
  cai no modo heurístico.
- **Never name a mapper module after a stdlib module.** The plugin had a `types.py`
  that shadowed the stdlib `types` whenever the mapper folder landed on `sys.path`
  (pip/venv subprocesses, running from the folder) and broke installs; it is now
  `task_types.py`. `tests/mapper/test_package_layout.py` guards this.
- Long tasks (`db:links`, `install`) report progress through
  `mapper/progress.py` (sink for the TUI, `stderr` on the CLI, `<run_dir>/progress.log`);
  `MAPPER_PROGRESS=off|log|stderr|auto` controls the channel. The TUI runs commands in a
  worker so it stays responsive.
- `run.ps1` forwards `@args` to `python -m crivonansky`, so `.\run.ps1 mapper ...` works.
- Mapper tests: `uv run python -m pytest tests/mapper -q` (ou o venv do plugin).
- Full reference: `crivonansky_pack_mapper/README.md`.

### Integração MCP/instalação

- **Este repositório é o projeto `cli-crivonansky`** em `.crivonansky.json`.
  Ao navegar/alterar o código, use as skills `crivonansky` (protocolo geral) e
  `mapper` (navegação). O MCP `crivonansky` (`map_brief`/`map_verify` antes;
  `map_index` depois de editar) é opcional e só existe se habilitado.
- A skill de protocolo é versionada em `.opencode/skills/crivonansky/SKILL.md`
  (com `scripts/discover.py`). Ela descobre raiz/Python/config em runtime — não
  grave caminho de máquina no arquivo — instrui **CLI primeiro** e deixa o MCP
  como opção, cobre cadastro de projeto no mapper e política de escrita. A fonte canônica fica em
  `src/crivonansky/skills/crivonansky`; `.opencode/skills/crivonansky` é a cópia
  usada no checkout.
- `mcp_server.py` (raiz) é shim de desenvolvimento; o entry point instalado é
  `crivonansky-mcp` (`crivonansky.mcp.server:main`). Quando habilitado, o MCP lite
  é o padrão (`execute` + `help`); `--full` acrescenta `commands`. `crivonansky
  mcp remove --agent <id|all>` desativa.
- Packs podem declarar `skills` no manifesto. `/dev plugin` cria
  `skills/crivonansky-<nome>/SKILL.md`; `/pack install` e `skill install` anexam
  essas skills ao lado da skill principal `crivonansky`.
- `config_template` grava o workspace padrão em
  `paths.pack_state_dir("mapper")` (`%LOCALAPPDATA%\crivonansky\workspace\mapper`),
  nunca dentro do pacote. `--workspace` sobrescreve.
- `hooks.py` exporta `PYTHONPATH`/`CRIVONANSKY_PACKS`, define
  `CRIVONANSKY_NO_CLIPBOARD=1` e passa `--no-clipboard` no script gerado.
- A distribuição oficial é wheel + `.crivopack` + `install.ps1` + `release.json`.
  O zip portátil e o `Crivonansky.exe` stub foram removidos.
  `tests/test_mcp_portability.py` guarda o shim de dev e o import sem Rich;
  `tests/mapper/test_optional_sqlglot.py` guarda o modo sem sqlglot.

## RAG plugin (`/rag`)

`/rag` is the **client** of one or more RAG backends (default
[`local-rag-system`](https://github.com/ezequielrribeiro/local-rag-system)); it speaks
HTTP (`/health`, `/api/search`) and never imports the backend. Code navigation stays JIT
in `/mapper`; `/rag` covers manuals, tickets, wikis and other documents.

| File | Responsibility |
|---|---|
| `packs/rag/src/crivonansky_pack_rag/pack.py` + `handlers/` | `/rag list`, `import`, `sync`, `search`, `serve` (`start`/`stop`/`status`) and `ask` |
| `crivonansky_pack_rag/core/sources.py` | Reads `rag.sources`, resolves `path`/`python`/inbox and merges `doc_types` |
| `crivonansky_pack_rag/core/client.py` | `GET /health` and `POST /api/search` (stdlib `urllib`) |
| `crivonansky_pack_rag/core/ingest.py` | `import` (staging) → `publish` (`data/raw/<doc_type>/<prefix>/<kind>`) → `main.py ingest` |
| `crivonansky_pack_rag/core/serve.py` | start/stop/status of the backend process per source (pid/log in `runs/`) |
| `crivonansky_pack_rag/core/prompt.py`, `render.py` | `ask` budget and result rendering |

Contract:

```text
/rag list [--check]
/rag import --path <dir> [--source docs] [--kind manuals|tickets|wiki|schema|code]
/rag sync   [--source docs] [--full]
/rag search --query "..." [--source docs] [--top-k 5] [--doc-type auto|user|tech|support] [--json]
/rag serve  start|stop|status [--source docs] [--host H] [--port N] [--timeout S]
/rag ask    --question "..." [--source docs] [--context map,db] [--budget TOKENS] [--no-clipboard]
```

Notes:

- Each source has `purpose`, `api`, `path`/`python` (only for `sync`/`serve`), `raw`,
  `raw_prefix` and `doc_types`; `rag.default` selects the source when `--source` is
  omitted. Machine paths belong in `crivonansky.local.json`.
- `import` copies `.md`/`.txt`/`.pdf`/`.json` into
  `state/workspace/rag/sources/<source>/inbox/<kind>/` (gitignored);
  `--kind tickets` converts `tickets.json` to Markdown. `sync` mirrors the staging into
  the backend and runs `python main.py ingest [--full]`.
- The pack uses only the stdlib. `sync` and `serve start` require a local backend
  (`path` + `python` + `main.py`); a source with only `api` is client-only.
- `mapper ask --context rag:<source>` consults `/rag search` via the registry (no direct
  import); if `/rag` is not registered or unavailable, the context becomes a note.
- MCP classifies `/rag` as `read` for `list`, `search`, `ask` and `serve status`;
  everything else is `write` (`src/crivonansky/mcp/policy.py`).
- Tests: `python -m pytest tests/test_packs_rag.py -q`.

## Watcher plugin (`/watcher`)

Observadores genéricos que executam comandos do CLI a partir de blocos
`crivonansky`. A entrega inicial cobre **clipboard** e **pasta**; o loop e as
fontes são desacoplados para permitir novas origens depois.

| File | Responsibility |
|---|---|
| `packs/watcher/src/crivonansky_pack_watcher/pack.py` + `handlers/` | Entrada do `/watcher`: `list`, `clip`, `folder` e `run` |
| `crivonansky_pack_watcher/core/config.py` | Seção `watcher`, presets, paths do workspace e serialização do spec |
| `crivonansky_pack_watcher/core/blocks.py` | Extração/parsing dos fences `crivonansky` (linhas de comando; sem YAML) |
| `crivonansky_pack_watcher/core/sources.py` | `ClipboardSource` e `FolderSource` (polling, settle, include/exclude) |
| `crivonansky_pack_watcher/core/rules.py` | Regras `blocks`/`command`/`ignore` e placeholders `{file}`, `{file_q}`, ... |
| `crivonansky_pack_watcher/core/executor.py` | Política global, injeção de `--yes`/`--no-clipboard`, subprocesso, redact |
| `crivonansky_pack_watcher/core/loop.py` | Loop, dedupe, estado, logs e resultado no clipboard (opt-in) |
| `crivonansky_pack_watcher/core/process.py`, `daemon.py` | Processo destacado, PID/stop/log, `--foreground` e `status` |

Contrato:

```text
/watcher list [--check]
/watcher clip   start|stop|status [...]
/watcher folder start|stop|status [...]
/watcher run    (--text ... | --file ... | --clipboard) [--dry-run] [--max-commands N]
```

- Blocos são **linhas de comando** (`/docker env list`), não o YAML antigo de
  `harness: 1 / task:`; não há shell.
- `start` sobe um processo destacado por padrão (`--foreground` para depuração);
  PID, stop file, spec e logs ficam em `state/workspace/watcher/`
  (gitignored), com `runs/` e `state/`.
- `clip` ignora o conteúdo inicial do clipboard e blocos `crivonansky-result`;
  `folder` espera `settle_ms`, aplica a primeira regra e nunca move/apaga arquivos.
- Escrita é bloqueada por padrão: `read` executa; `write` exige
  `watcher.allow_write`; `destructive` exige também `watcher.allow_destructive`;
  `denied` nunca executa. `--yes` não vem do bloco.
- Filhos recebem `CRIVONANSKY_NO_CLIPBOARD=1`; o resultado do watcher só volta ao
  clipboard com `write_result=true` na fonte.
- MCP (`src/crivonansky/mcp/policy.py`): `list`/`clip status`/`folder status` são `read`,
  `stop` é `write`; `start` e `run` são bloqueios fixos.
- Testes: `python -m pytest tests/test_watcher_core.py tests/test_watcher_executor.py tests/test_watcher_loop.py tests/test_packs_watcher.py -q`.

## REST API (`api_server.py`)

FastAPI server that executes CLI commands over HTTP.

| Endpoint | Description |
|---|---|
| `GET /health` | Health check — `{"status":"ok"}` |
| `GET /commands` | Lists all registered commands (`name`, `description`) |
| `GET /commands/{name}` | Command detail + usage/help (accepts with or without leading `/`) |
| `POST /execute` | Executes a command line. Body: `{"command": "/docker env start --env dev", "timeout": 5}` |

`POST /execute` response: `{success, output, data, error}`. Uses `shlex` via `CommandExecutor`, identical to the TUI. Status codes: **400** empty command, **404** unknown command, **408** timeout, **200** otherwise (with `success` flag). `timeout` (seconds) is optional for blocking commands (`/dev run --task default --watch`, `/web capture`).

Each request builds a **fresh** executor via `src/crivonansky/factory.py:build_executor()` — state isolation between requests (avoids races in `executor.last_result` and per-command instance state). `importlib` caches modules, so reload cost is low.

## Task Runner (`src/crivonansky/run/`)

A gulp.js-inspired task runner. Define tasks in `runfile.py` using the `crivonansky.run` API. The loader finds `runfile.py` in the current directory or any parent, then loads `runfile.local.py` (gitignored) on top; machine/company-specific tasks belong there.

```python
from crivonansky.run import task, src, dest, series, parallel, watch, cmd, TaskOption

@task
def build():
    return src("src/**/*").pipe(dest("dist"))

@task(deps=["clean"])
def rebuild():
    return series(clean, build)

@task(options={"env": "dev"}, inputs=["src/**/*"], outputs=["dist/**"])
def deploy(env):
    return cmd(f"/docker env start --env {env}")
```

### API

| Function | Description |
|---|---|
| `task(name?, deps?, options?, inputs?, outputs?, retries?, timeout?, cwd?, env?)` | Decorator — registers a function as a task |
| `src(patterns, base?, ignore?, cwd?, encoding?, remove_bom?)` | Glob with negation/braces → `PipeStream` |
| `dest(directory, flatten?, preserve_mode?, preserve_mtime?)` | Transform that writes `VinylFile` to disk |
| `series(...tasks)` / `parallel(...tasks)` | Composite; nested; parallel propagates exceptions |
| `watch(patterns, ...tasks, debounce?, ignore?, initial?, background?)` | Queue + worker; `WatchHandle` in background |
| `cmd(line, check?, cwd?, env?, timeout?)` | Runs a CLI command; failure raises `CommandError` by default |
| `TaskOption` | Declares type/default/required/choices for task options |
| `concat(filename)` | Stream transform that concatenates files |
| `register_transform` | Named transform for `pipe("name")` |

### Modules in `src/crivonansky/run/`

| File | Contents |
|---|---|
| `vinyl.py` | `VinylFile` — virtual file (path, relative, base, contents, stat, cwd) |
| `task_registry.py` | `TaskRegistry` — stores task name → `TaskDefinition` |
| `task.py` | `TaskDefinition` — deps, options, retries, timeout, cwd/env, async |
| `context.py` | `RunContext` — completed/running, events, cancel, cache, options |
| `options.py` | `TaskOption` and coercion/normalization |
| `series_parallel.py` | `Composite`, `series()`, `parallel()` |
| `pipeline.py` | `PipeStream`, `StreamTransform` |
| `src.py` / `globs.py` | `src()` and glob resolution (negation, braces, base) |
| `dest.py` | `dest()` — writes files, preserves metadata |
| `transforms.py` | `rename`, `replace`, `filter`, `through`, `concat` |
| `cache.py` | `TaskCache` — `.crivonansky/run-cache.json` |
| `events.py` | `JsonlEventLogger`, `CompositeSink` |
| `plugins.py` | Transform registry + `crivonansky.run.transforms` entry point |
| `task_plugins.py` | Task discovery + `crivonansky.run.tasks` entry point |
| `api.py` | Public API (`task`, `src`, `dest`, `cmd`, `run_task`, etc.) |
| `watcher.py` | `WatchHandle` (watchdog) with queue/debounce/ignore/stop |
| `loader.py` | `load_runfile()` — discovery + dynamic import + local overlay |

### /dev run command

| Subcommand | Description |
|---|---|
| `/dev run init` | Scaffolds a `runfile.py` with examples |
| `/dev run list [--json]` | Lists tasks, deps, options, inputs and outputs |
| `/dev run --task <name>` | Executes a task (default: `default`) |
| `/dev run --task <name> --watch` | Runs once then watches (foreground; `--watch-background` returns) |
| `/dev run --task <name> --dry-run` | Walks the graph without executing |
| `/dev run --task <name> --continue` | Continues series/parallel after a failure |
| `/dev run --task <name> --json` | Result + events as JSON |
| `/dev run --task <name> --no-cache` / `--force` | Cache control |
| `/dev run --task <name> --cwd <dir> --runfile <file>` | Runfile discovery override |
| `/dev run --task <name> --workspaces <glob> [--filter <glob>]` | Runs in each workspace with a runfile |
| `/dev run --task <name> --cache-dir <dir>` | Shared on-disk cache |
| `/dev run --task <name> --subprocess` | Runs in a separate process |
| `/dev run --task <name> --option k=v` | Task option (or `--k v` when not a global flag) |

### Execution model

- `TaskDefinition.run(ctx)` resolves deps first, then executes the function. Deps are deduplicated per run; cycles raise `TaskCycleError`.
- Returning `Composite` executes it; returning `PipeStream` consumes the pipeline; returning `False` or a dict with `success=False` fails.
- `series()` stops on failure unless `--continue`; `parallel()` uses a thread pool, propagates exceptions and respects `fail_fast`.
- Functions may be `async`; awaitables are run automatically.
- `cmd()` calls `CommandExecutor.execute_with_options()` (cwd/env/timeout) and raises `CommandError` on failure by default.
- Tasks with `inputs`/`outputs` use `.crivonansky/run-cache.json`; events go to `state/workspace/dev/runs/*.jsonl`.
- `WatchHandle` runs tasks in a worker thread with queue/debounce; `Ctrl+X` cancels between tasks.
- `dev.tasks.allow`/`dev.tasks.deny` em `crivonansky.json` restringem tasks (`kind=task_denied`).
- Full reference: `docs/task-runner.md`.

## Key conventions

- **Plugin naming**: kebab-case for command name (`name = "my-command"`), snake_case for filename (`my_command.py`), PascalCase + `Command` suffix for class (`MyCommandCommand`).
- **Plugin discovery**: não há mais plugin solto; `/help` e `/pack` são builtins do SDK. Packs vêm de `crivonansky.plugins.discover_packs()` — builtins, `--pack-dir`/`CRIVONANSKY_PACKS`, entry points `crivonansky.packs` e store `state/packs`.
- **New commands are packs, not loose plugins**: crie um **pacote instalável** com `/dev plugin --name <nome>` (pyproject + entry point + `crivonansky-pack.json` em `packs/<nome>/`) e instale com `/pack install --ref packs/<nome>`. Gere o artefato offline com `/dev pack --name <nome>` (ou `python -m crivonansky.crivopack packs/<nome>`). O manifesto fica em `src/crivonansky_pack_<nome>/pack.py` e handlers implementam `def run(pack, args) -> (bool, dict | None)`.
- **Pack attributes**: `owns_help = True` makes the dispatcher own `--help` (per-subcommand help). Old command names were **removed** (no alias window): scripts and runfiles must use the pack form (`/docker env`, `/dev run`, `/desktop apps`).
- **Config files**: packs leem a config efetiva em `state_dir()/crivonansky.json` via `src/crivonansky/packs/config.py` (env `CRIVONANSKY_CONFIG`, overlay `crivonansky.local.json` ao lado, criada por `crivonansky migrate`). There is no legacy fallback for `docker.environments`, `desktop.workspaces`, `desktop.metrics_file` and `desktop.apps` — they live only there. The mapper uses the `mapper:` section of the same file (install writes it to the local overlay); `workspace/harness.yaml` is still read as a legacy fallback when that section is absent. `/rag` reads `rag.sources` from the same file; endpoints/paths are machine data and belong in the local overlay. `/watcher` reads `watcher.sources` (clipboard/folder, rules and machine paths) from the same file.
- **`--help` / `-h`**: intercepted by `CommandExecutor` before `execute()` unless `command.owns_help` is true (packs handle it themselves). Plugins override `help_text` class attribute to customize.
- **`execute` return contract**: every `execute(args)` must `return (sucesso: bool, dados: dict | None)`. `True` = success, `False` = failure; `dados` is an optional dict with developer-defined info. No code path may return `None` (the executor defensively treats `None` as `(True, None)`). The executor stores the tuple in `executor.last_result` for programmatic use.
- **Parameters**: every parameter is named (`--option value` or `--option=value`); the only positional token is the action/verb (`env start`, `task report`) or the mapper task. Kebab-case on the command line, snake_case in the dict. Booleans accept `--flag`, `--no-flag` and `--flag=false`. `--option=value` is required when the value starts with `--`. Schema in `SubCommand.options`/`actions`; validation and typed coercion in `src/crivonansky/packs/args.py`. Mapper task parameters are declared in `TaskSpec.required`/`optional` and parsed by `crivonansky_pack_mapper/core/args.py`; the `run` subcommand uses `SubCommand(passthrough=True)` and receives the raw argv.
- **`parse_args` (legacy)**: `Command.parse_args` still exists but pack handlers must not use it — the dispatcher validates and hands an `Args` object to `run(pack, parsed)`. `tests/test_packs_contract.py` guards this. `passthrough=True` is the only exception: the handler gets `list[str]` and calls the central parser of that catalog (`mapper_core/args.py`), never `Command.parse_args`.
- **Errors**: validation failures return `(False, {"error", "kind", "usage", ...})` (`kind` = `missing_required`, `missing_value`, `invalid_value`, `unknown_option`, `invalid_action`, `unexpected_argument`).
- **Output**: commands use `print()` — stdout is captured by `CommandExecutor` via `io.StringIO` and displayed in the TUI's `WrappingRichLog` (automatic line wrapping; no horizontal scroll).
- **Error display**: use `print("[red]...[/red]")` — Rich markup is rendered by the TUI.
- **Progress lines**: the mapper progress sink writes through `crivonansky.cli.app._write_progress`, which escapes Rich markup so literal prefixes like `[db:links]` survive. Do not interpolate raw bracket text into Rich markup elsewhere in the TUI.

## Windows-specific

- **PowerShell spawning**: all new windows go through `src/crivonansky/packs/helpers/proc.py:ps_launch` (`start powershell -NoExit -Command "..."`); `/desktop task` usa o interpretador atual (`sys.executable -m crivonansky_pack_desktop.tasks.cli`), e `ps_launch` recusa rodar fora do Windows.
- **Windows paths**: `CommandParser` uses `shlex` with `posix=False` on Windows, so backslashes in `--config C:\...`, `--file`, `--out` and similar are preserved (quotes are stripped).
- **TUI confirmations**: write tasks use `engine.set_confirm_handler(...)`; the TUI registers a `ConfirmScreen` modal (`y`/`n`) instead of `input()` in the worker thread.
- **Virtual desktops**: `/desktop apps` resolve `VirtualDesktop11.exe` em `state/workspace/desktop/bin/` (não versionado); sem o binário, avisa e não move a janela.
- **Docker**: `/docker` (env/exec/shell/logs) assume Docker is available; `start`/`stop` keep the PowerShell window on Windows and capture output elsewhere.

## Testing

- Run the automated tests with `uv run python -m pytest tests -q` (ou `.venv\Scripts\python.exe -m pytest tests -q`).
- Packs have dedicated coverage: `tests/test_packs_dispatch.py`, `tests/test_packs_config.py`, `tests/test_packs_commands.py`, `tests/test_packs_docker_db.py`, `tests/test_packs_desktop.py` and `tests/test_packs_rag.py`.
- Distribuição/plugins: `tests/test_packaging.py`, `tests/test_paths.py`, `tests/test_api_surface.py`, `tests/test_no_legacy_imports.py`, `tests/test_migrate.py`, `tests/test_runtime_bootstrap.py`, `tests/test_doctor.py`, `tests/test_plugins_schema.py`, `tests/test_plugins_discovery.py` e `tests/test_pack_command.py`.
- TUI tests (`tests/test_tui.py`) run headless via `App.run_test` inside `asyncio.run` (no `pytest-asyncio` dependency) and cover wrapping, reflow, search, history and status.
- Validation is manual: `python -m crivonansky` (ou `.\run.ps1`) e digite os comandos.
- Release: `uv run python scripts/release.py --clean` gera wheel/sdist do núcleo, **somente** `.crivopack` dos packs, `install.ps1`, `release.json` e `SHA256SUMS` em `dist/`; `.github/workflows/release.yml` publica em tags `v*`. Guia do usuário em `docs/instalacao.md`.
- Syntax check: `.venv\Scripts\python.exe -m py_compile <file>`.

## Config files

| File | Used by |
|---|---|
| `src/crivonansky/crivonansky.example.json` | Template versionado do SDK; `crivonansky migrate` copia para `state_dir()/crivonansky.json` |
| `state_dir()/crivonansky.json` | Config efetiva do usuário (`CRIVONANSKY_CONFIG`/`CRIVONANSKY_HOME`), com o overlay `crivonansky.local.json` ao lado |
