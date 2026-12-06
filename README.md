# Crivonansky CLI

Framework de CLI extensível com interface TUI (Terminal User Interface) baseada em [Textual](https://textual.textualize.io/).

![Crivonansky TUI](https://img.shields.io/badge/CLI-TUI-blue)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)

---

## Funcionalidades

- Interface TUI com input, output com quebra automática de linha (sem scroll horizontal) e dropdown de comandos
- Arte em caracteres do boneco (com cigarro) escorado no nome estilizado, exibida como texto inicial no painel de saída
- Carregamento dinâmico de plugins (packs em `packs/`, descobertos por entry point)
- Comandos com prefixo `/` e suporte a argumentos (`--flag valor`)
- Histórico de comandos navegável com `↑`/`↓`, persistido entre sessões
- Dropdown de comandos ao digitar `/`, com descrição e compleção por `Tab`
- Busca no output (`Ctrl+F`), exportação em texto puro (`Ctrl+S`) e toggle de quebra de linha (`F4`)
- Geração automática de novos plugins via comando interno
- Task runner no estilo gulp.js (tasks com src/dest, series/parallel, watch mode)
- Integração híbrida: tasks podem chamar comandos da CLI via `cmd()`
- API REST (FastAPI) que executa comandos da CLI via HTTP

---

## Requisitos

- **Windows 10/11** para o instalador oficial.
- **uv** e **Python 3.12** são provisionados pelo instalador.
- Docker/MySQL são opcionais; `/desktop` exige Windows.

## Instalação

Em um PowerShell:

```powershell
irm https://github.com/ezequielrribeiro/cli-crivonansky/releases/latest/download/install.ps1 | iex
```

O instalador baixa o uv, provisiona Python, instala o wheel com `uv tool install`,
instala os packs, deixa `crivonansky` no PATH e integra a **skill via CLI** nos
quatro agentes suportados. O MCP não é configurado por padrão; ele é opcional
para quem quer conectar um agente/sistema que fale MCP. Abra um terminal novo e
rode:

```powershell
crivonansky --version
crivonansky doctor
```

Para instalar a partir de um bundle local, use
`powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1`.

## Integração com agentes

```text
crivonansky setup --agents auto
crivonansky skill install --agent auto
crivonansky skill list
```

Suportados nesta versão: OpenCode, Claude Code, Codex e omp (oh-my-pi). A
integração padrão é **CLI + skill**; o MCP fica desativado. O `setup` aceita
`--mcp lite|full` apenas para quem precisa de MCP, e `crivonansky mcp remove`
desativa o servidor de um agente.

Packs podem trazer skills adicionais (`crivonansky-<pack>`), instaladas ao lado
da skill principal do Crivonansky.

## Distribuição

A versão publicada está em
[github.com/ezequielrribeiro/cli-crivonansky/releases](https://github.com/ezequielrribeiro/cli-crivonansky/releases):
wheel/sdist do núcleo, os `.crivopack` (packs não vão para pip), `install.ps1`,
`release.json` e `SHA256SUMS`. O pacote portátil e o `Crivonansky.exe` stub foram
descontinuados.

```powershell
uv run python scripts/release.py --clean
```

O workflow de release publica em tags `v*`. Guia completo em
[`docs/instalacao.md`](docs/instalacao.md).

## Atualização

```powershell
crivonansky update --check
crivonansky update --all
crivonansky update --rollback
```

`--all` atualiza núcleo, packs e skill; a configuração de MCP existente não é
alterada. `--rollback` volta apenas à versão imediatamente anterior. No Windows,
o núcleo é trocado por um helper destacado.

Para criar um pack próprio: `/dev plugin --name <nome>` gera o pacote, a skill
adicional `skills/crivonansky-<nome>/SKILL.md` e o `/dev pack --name <nome>`
gera o `.crivopack`.

## Desenvolvimento

- **Núcleo**: `uv sync --extra dev`, `.\run.ps1` (ou `crivo`) e
  `uv run python -m pytest tests -q`.
- **Pack novo**: `/dev plugin --name meu-pack [--venv]`; teste com
  `/pack install --ref packs/meu-pack` ou pelo `CRIVONANSKY_PACKS`.
- **Venv próprio**: declare `runtime: "venv"` + `requirements.txt`; `/dev venv
  --name packs/meu-pack` cria `state/packs/meu-pack/venv`; use
  `pack_python("meu-pack")` nos handlers.
- **Artefato**: `/dev pack --name meu-pack` gera
  `packs/meu-pack/dist/meu-pack-0.1.0.crivopack`.
- Passo a passo completo em [`docs/instalacao.md`](docs/instalacao.md).

## Execução

```bash
python -m crivonansky
```

Na primeira execução, `crivonansky migrate` copia o `crivonansky.example.json` para o
state dir (`%LOCALAPPDATA%\crivonansky` no Windows) e mescla o overlay local.

No checkout, `crivonansky.cmd`/`crivonansky.ps1` usam o `.venv` criado por
`uv sync`. Diagnóstico: `crivonansky doctor`.

### Atalhos da TUI

| Atalho | Ação |
|---|---|
| `↑` / `↓` | Navega pelo histórico (persistido em `platformdirs`/`CRIVONANSKY_HISTORY`) |
| `Tab` | Completa o comando destacado no dropdown |
| `Ctrl+F` | Busca no output; `Enter` vai para a próxima ocorrência, `Esc` fecha |
| `Ctrl+S` | Salva o output em texto puro (`crivonansky-output-*.txt` ou `CRIVONANSKY_OUTPUT_DIR`) |
| `F2` | Volta ao fim do log e retoma o auto-scroll |
| `F4` | Liga/desliga a quebra de linha |
| `Ctrl+L` | Limpa o log |
| `Ctrl+Q` | Sai |

O output quebra automaticamente na largura do terminal e é re-renderizado ao
redimensionar a janela (reflow), sem barra de rolagem horizontal. Ao iniciar, a
arte em caracteres (boneco com cigarro escorado no nome estilizado) é escrita como texto
inicial no painel de saída — em terminais com menos de 60 colunas é usada uma
versão compacta. A arte some com `/clear` ou `Ctrl+L`.

### REST API

Para subir a API REST (FastAPI) e executar comandos via HTTP:

```bash
python api_server.py            # ou .\api.ps1 (ativa o .venv)
```

Opções: `--host` (default `127.0.0.1`), `--port` (default `8000`), `--reload` (hot-reload do uvicorn). Veja a seção [API REST](#api-rest).

---

## Comandos disponíveis

| Comando | Descrição |
|---|---|
| `/help` | Lista os comandos com o texto de ajuda de cada plugin (bloco `crivonansky-result`, copiado para o clipboard) |
| `/clear` | Limpa a tela |
| `/quit` | Sai da aplicação |
| `/desktop` | Windows: `apps` (apps e workspaces + Virtual Desktop), `task` (start/resume/report/list) e `metrics` (relatório do trimestre) |
| `/docker` | Ambientes e contêineres Docker: `env` (`list`, `start`, `stop`, `init`), `exec`, `shell`, `logs` |
| `/db` | Dumps MySQL: `tools` (`--optimize`, `--install`) |
| `/web` | Páginas web em Markdown: `convert --site <url>` e `capture` (`start`, `capture`, `stop`) |
| `/dev` | Tasks do runfile (`run`, `watch`, `list`, `init`), `git` e scaffold de packs (`plugin`) |
| `/llm` | Envia um prompt para um LLM via API do [CapoeiraHost](https://github.com/ezequielrribeiro/capoeira-host) (`send --prompt`) |
| `/mapper` | Pack de **mapeamento** de código-fonte e banco (`code:*` com recall/callers/blast/notes, `db:*`, `context:pack`, `knowledge:verify|evals`, `audit:*`, `graph:stats|viz`), ciclo de vida (`install`, `prepare`, `config`), `ask`, `hooks` e relatórios (`run`, `tasks`, `runs`, `prompt`) |
| `/rag` | Cliente multi-fonte de RAG: `list`, `import`, `sync`, `search`, `serve` (`start`, `stop`, `status`) e `ask` |
| `/watcher` | Observadores genéricos de clipboard e pasta: `list`, `clip` e `folder` (`start`, `stop`, `status`) e `run`; executa blocos `crivonansky` com a política do MCP |

### Packs de domínio

`/docker`, `/db`, `/web`, `/dev`, `/llm`, `/desktop`, `/rag` e `/watcher` agrupam
comandos por domínio: **um comando, vários subcomandos**, com os handlers importados só
quando usados. Os nomes
antigos (`/environment`, `/docker-container-run`, `/container-terminal`, `/db-tools`,
`/convert-site`, `/site-capture`, `/run`, `/run-git-cmd`, `/generate-plugin`,
`/send-capoeira-host`, `/load-app`, `/task`, `/metrics-report`) **foram removidos** —
scripts e runfiles devem usar a forma de pack (`/docker env`, `/dev run`,
`/desktop apps`).

```text
commands/packs/<nome>/
  pack.py            # PACK = PackManifest(COMMAND, DESCRIPTION, SUBS, ...)
  handlers/*.py      # def run(pack, args) -> (sucesso, dados | None)
```

O scaffold sai de `/dev plugin --name <nome>`.

### Ambientes Docker (`/docker env`)

Os ambientes ficam em `crivonansky.json` (config única dos packs), na seção
`docker.environments`. Para criar a seção com um exemplo:

```text
/docker env init
```

O arquivo criado tem o formato:

```json
{
  "version": 1,
  "docker": {
    "environments": {
      "meu-projeto": "C:/caminho/para/o/docker-compose.yml"
    }
  }
}
```

Cada chave é o nome usado nos demais subcomandos e o valor é o caminho absoluto do
`docker-compose.yml` (ou um objeto `{"compose": "..."}`). Use barras normais (`C:/...`)
ou escape as invertidas (`C:\\...`). Se a seção já existir, `init` não sobrescreve —
use `init --force` para recriá-la. Não há mais fallback para `environment_conf.json`:
a seção `docker.environments` é a única fonte.

```text
/docker env list                 # status dos ambientes e containers
/docker env list --running
/docker env start --env meu-projeto
/docker env stop --env meu-projeto
/docker exec --container php-5 --command "php -v"
/docker shell --container php-5  # terminal PowerShell no container
/docker logs --container php-5 --lines 50
```

Os nomes antigos `/environment`, `/docker-container-run` e `/container-terminal` foram
removidos; use a forma `/docker ...`.

### Mapper (`/mapper`)

O `/mapper` é o pack de **mapeamento** de código-fonte e banco de dados. A biblioteca e
o runtime ficam em `commands/complements/mapper{,_core}/` (venv, dependências, fixture,
workspace e `mapper.yaml` próprios); a porta de entrada é `commands/packs/mapper/`.
Execução, patch, monitores, estado, validação e RAG **não** fazem parte do pack: use
`/docker`, `/dev`, `/dev git` e `/rag`. O MCP nativo expõe todos os comandos.

Quando chamado com argumentos, executa o subcomando e sai com exit code (sem abrir a
TUI). Sem argumentos, abre a TUI normalmente.

| Subcomando | Uso | O que faz |
|---|---|---|
| `install` | `install [--force] [--skip-docker] [--check-only] [--python CAMINHO]` | Valida pré-requisitos, cria o venv e grava a seção `mapper` em `crivonansky.local.json` |
| `prepare` | `prepare [--full]` | Executa `db:snapshot` → `code:skeleton` → `db:links` |
| `config` | `config` | Mostra plugin, config, workspace, fixture, venv e perfil de stack |
| `run` | `run <task> [--chave valor ...] [--yes] [--dry-run]` | Executa uma tarefa do catálogo |
| `ask` | `ask --question "pergunta" [--context map,brief,skeleton,db,code[,rag:<fonte>]] [--budget TOKENS]` | Monta prompt com contexto e copia para o clipboard |
| `prompt` | `prompt [--no-clipboard]` | Copia o prompt de instrução do LLM |
| `tasks` | `tasks` | Lista o catálogo de tarefas |
| `hooks` | `hooks install\|uninstall\|status` | Gerencia hooks `post-commit`/`post-merge` |

Todos aceitam `--config CAMINHO` (JSON com seção `mapper` ou `harness.yaml` legado).
`MAPPER_DB_USER` / `MAPPER_DB_PASSWORD` alimentam as tarefas `db:*` (`HARNESS_DB_*`
continua aceito como fallback legado).

Exemplos:

```powershell
# ciclo completo
python crivonansky.py mapper install
python crivonansky.py mapper prepare   # banco via dump ou já no ar

# fixture de exemplo (opcional, fora do pack)
python crivonansky.py dev run --task fixture_setup
python crivonansky.py docker env stop --env exemplo-locadora

# uso do catálogo
python crivonansky.py mapper run db:schema --table tb_veiculos
python crivonansky.py mapper ask --question "como funciona o aluguel?" --context map,code

# diagnóstico
python crivonansky.py mapper config
python crivonansky.py mapper run env:check
```

Tarefas de leitura rodam direto; tarefas de escrita pedem confirmação `y/N`. Cada
execução gera um bloco `crivonansky-result` e mantém `workspace/runs/<id>/` apenas para
logs de progresso (sem histórico indexado). A referência completa e o passo a passo para
apontar o pack para um projeto real estão em `commands/complements/mapper/README.md`.

### RAG (`/rag`)

O `/rag` é o **cliente** de uma ou mais instâncias de RAG. O backend padrão é o
[`local-rag-system`](https://github.com/ezequielrribeiro/local-rag-system), mas o pack
fala HTTP (`/health` e `/api/search`) e não importa o backend. Navegação em código
continua JIT no `/mapper`; o `/rag` cobre manuais, tickets, wiki e outros documentos.

As fontes ficam na seção `rag` do `crivonansky.json` (dados da máquina no overlay
`crivonansky.local.json`):

```json
"rag": {
  "default": "docs",
  "top_k": 5,
  "timeout": 60,
  "sources": {
    "docs": {
      "purpose": "manuais e tickets",
      "api": "http://127.0.0.1:8001",
      "path": "commands/complements/rag/vendor/local-rag-system",
      "python": ".venv/Scripts/python.exe"
    }
  }
}
```

| Subcomando | Uso | O que faz |
|---|---|---|
| `list` | `list [--check]` | Mostra as fontes; `--check` consulta o `/health` |
| `import` | `import --path <dir> [--source docs] [--kind manuals\|tickets\|wiki\|schema\|code]` | Copia documentos para o staging da fonte |
| `sync` | `sync [--source docs] [--full]` | Publica o staging no backend e roda `main.py ingest` |
| `search` | `search --query "..." [--source docs] [--top-k 5] [--doc-type auto\|user\|tech\|support] [--json]` | Consulta a API e renderiza os trechos |
| `serve` | `serve start\|stop\|status [--source docs] [--host H] [--port N] [--timeout S]` | Controla o processo do backend por fonte |
| `ask` | `ask --question "..." [--source docs] [--context map,db] [--budget TOKENS]` | Monta prompt com trechos do RAG + contexto do `/mapper` |

`/rag ask --context map,db` consulta o `/mapper` pelo registry (sem import direto). No
sentido inverso, `mapper ask --context rag:docs` só consulta o RAG quando a fonte é
pedida explicitamente e o pack `/rag` está registrado.

O staging e os logs ficam em `state/workspace/rag/` (gitignored). O backend mantém o
próprio venv e `requirements.txt`; o pack não adiciona dependências ao interpretador do CLI.

### Watcher (`/watcher`)

Observador genérico de eventos que executa comandos do CLI a partir de blocos
`crivonansky`. A entrega inicial cobre clipboard e pasta:

````text
```crivonansky
# comentário
/docker env list
/mapper run code:search --pattern=alugar
```
````

```text
/watcher list [--check]
/watcher clip   start|stop|status [--name clip] [--foreground] [--dry-run]
/watcher folder start|stop|status [--path <dir>] [--include "*.md,*.txt"]
                                   [--settle-ms N] [--include-existing] [--foreground]
/watcher run    (--text "..." | --file <caminho> | --clipboard) [--dry-run]
```

- O bloco contém **linhas de comando** (uma por linha); não há shell, pipes nem YAML.
- `clip` ignora o conteúdo inicial e blocos `crivonansky-result`; `folder` espera o
  arquivo estabilizar e aplica regras `blocks`, `command` ou `ignore`.
- A execução usa a política global do MCP: `read` roda; `write` exige
  `watcher.allow_write`; `destructive` exige também `watcher.allow_destructive`;
  `denied` nunca roda. `--yes` não vem do bloco.
- O observador roda como processo destacado (`--foreground` para depurar); PID, stop
  file e logs ficam em `commands/complements/watcher/workspace/` (gitignored).
- Configuração em `watcher.sources` do `crivonansky.json` (dados da máquina no
  `crivonansky.local.json`); `pyperclip` é necessário apenas para o clipboard.

### Comandos utilitários

```bash
# Envia um prompt em texto plano para um LLM via CapoeiraHost
/llm send --host 127.0.0.1 --port 8080 --prompt "um texto \"qualquer\""
/llm send --prompt "resuma este texto" --model claude-sonnet --system "seja breve"

# Executa um comando git em um diretório raiz (o comando deve iniciar com "git")
/dev git --root-dir "C:\projetos\projeto-exemplo" --command "git diff --check"

# Executa um comando dentro de um container Docker Linux
/docker exec --container php-5 --command "php -v"
```

Os três comandos imprimem o output na tela do Crivonansky **e** o devolvem em
`data.output` (`(sucesso, dados)`), permitindo consumir o resultado em fluxos
criados com `/dev run` (via `cmd()`).

### Atalhos de teclado

| Tecla | Ação |
|---|---|
| `Enter` | Executa comando ou seleciona item do dropdown |
| `↑` / `↓` | Navega no histórico de comandos |
| `/` | Abre dropdown de comandos |
| `Escape` | Fecha dropdown |

---

## Estrutura do projeto

```
crivonansky/
├── core/                  # Núcleo do framework
│   ├── command.py         # Classe base abstrata
│   ├── registry.py        # Registro de comandos
│   ├── context.py         # Injeção de dependências
│   ├── parser.py          # Parsing de entrada (shlex)
│   ├── executor.py        # Orquestração (captura stdout)
│   ├── loader.py          # Carga dinâmica de plugins
│   ├── factory.py         # build_executor() — wiring comum (TUI/API)
│   ├── packs/             # Infra dos packs (manifest, dispatch, registry, config, helpers)
│   └── run/               # Task runner (gulp.js-style)
│       ├── __init__.py    # Re-exports públicos
│       ├── vinyl.py       # Arquivo virtual (VinylFile)
│       ├── task.py        # Definição de task
│       ├── task_registry.py # Registro de tasks
│       ├── series_parallel.py # series() / parallel()
│       ├── pipeline.py    # PipeStream (.pipe/.dest)
│       ├── src.py         # src() — leitura via glob
│       ├── dest.py        # dest() — escrita em disco
│       ├── transforms.py  # Transformações built-in
│       ├── watcher.py     # Watch mode (watchdog)
│       ├── loader.py      # load_runfile() dinâmico
│       └── api.py         # API pública (task, src, dest, cmd)
├── src/crivonansky/       # SDK (núcleo)
│   ├── cli/               # TUI + entrypoints
│   ├── commands/          # /help e /pack (builtins)
│   ├── plugins/           # descoberta (entry points + store)
│   ├── packs/             # manifesto, dispatch, config e ganchos de UI
│   ├── mcp/               # servidor MCP
│   ├── run/               # task runner
│   ├── security/          # redact
│   ├── api/               # superfície pública para packs
│   ├── paths.py           # state dir e config
│   └── migrate.py         # migração única
├── packs/                 # um projeto independente por pack
│   ├── mapper/            # /mapper (fixture, tasks, install.ps1)
│   ├── desktop/           # /desktop apps|task|metrics
│   ├── docker/            # /docker env|exec|shell|logs
│   ├── db/                # /db tools
│   ├── web/               # /web convert|capture
│   ├── dev/               # /dev run|git|plugin
│   ├── llm/               # /llm send
│   ├── rag/               # /rag list|import|sync|search|serve|ask
│   └── watcher/           # /watcher list|clip|folder|run
├── .opencode/skills/      # cópia da skill para o checkout
│   └── crivonansky/       # SKILL.md + references + scripts
├── install.ps1            # instalador/atualizador Windows (uv + wheel + packs)
├── release.json           # manifesto gerado na release
├── mcp_server.py          # shim de dev do MCP (entry point: crivonansky-mcp)
├── api_server.py          # API REST (FastAPI)
├── runfile.py             # Tasks do usuário (opcional)
├── pyproject.toml         # dist do núcleo + extra [dev]
└── tests/
```

---

## Task Runner (`/dev run`)

O Crivonansky possui um task runner inspirado no gulp.js. Defina tasks em um
`runfile.py`; o loader procura o arquivo no diretório atual e nos pais, e carrega
`runfile.local.py` (não versionado, no `.gitignore`) por cima. Use o overlay para
caminhos/containers da máquina.

```python
from crivonansky.run import task, src, dest, series, parallel, watch, cmd

@task
def build():
    """Compila arquivos para dist"""
    return src("src/**/*").pipe(dest("dist"))

@task(deps=["clean"])
def rebuild():
    """Clean + build em sequência"""
    return series(clean, build)

@task(inputs=["src/**/*"], outputs=["dist/**"])
def build_cached():
    """Só executa se as entradas mudaram"""
    return src("src/**/*").pipe(dest("dist"))

@task(options={"env": "dev", "force": False})
def deploy(env, force):
    """Opções tipadas via CLI: --env prod --option force=true"""
    return cmd(f"/docker env start --env {env}", check=not force)

@task
def dev():
    """Watch mode (fila, ignore e debounce)"""
    watch("src/**/*", build)

async def notify():
    """Tasks async são aguardadas automaticamente"""
    ...
```

### Comandos do task runner

| Comando | Descrição |
|---|---|
| `/dev run init` | Cria um `runfile.py` de exemplo |
| `/dev run list [--json]` | Lista tasks, deps, opções, inputs e outputs |
| `/dev run --task <nome> [opções]` | Executa uma task (`default` se omitido) |
| `/dev run --task <nome> --watch` | Executa e monitora arquivos (foreground) |
| `/dev run --task <nome> --watch --watch-background` | Inicia o watcher e retorna |
| `/dev run --task <nome> --dry-run` | Mostra o grafo sem executar |
| `/dev run --task <nome> --continue` | Continua a série/paralelo após falha |
| `/dev run --task <nome> --json` | Resultado e eventos em JSON |
| `/dev run --task <nome> --no-cache` | Desativa o cache incremental |
| `/dev run --task <nome> --force` | Ignora o cache e reexecuta |
| `/dev run --task <nome> --cwd <dir> --runfile <arquivo>` | Altera diretório/runfile |
| `/dev run --task <nome> --workspaces <glob> [--filter <glob>]` | Executa a task em cada workspace com runfile |
| `/dev run --task <nome> --cache-dir <dir>` | Cache compartilhado |
| `/dev run --task <nome> --subprocess` | Executa em processo separado |
| `/dev run --task <nome> --option chave=valor` | Opção de task (alternativa a `--chave`) |

O `--task` é o único argumento nomeado global; opções específicas da task podem ser
passadas como `--env prod` (quando não colidem com flags globais) ou
`--option env=prod`. O antigo `/run` foi removido.

### API disponível no runfile.py

| Função/objeto | Descrição |
|---|---|
| `task(name?, deps?, options?, inputs?, outputs?, retries?, timeout?, cwd?, env?)` | Decorator — registra uma função como task |
| `src(patterns, base?, ignore?, cwd?, encoding?, remove_bom?)` | Glob com negação/braces; retorna `PipeStream` |
| `dest(directory, flatten?, preserve_mode?, preserve_mtime?)` | Transform que escreve arquivos no disco |
| `series(...tasks)` / `parallel(...tasks)` | Composição sequencial/paralela (aninhável) |
| `watch(patterns, ...tasks, debounce?, ignore?, initial?, background?)` | Monitora arquivos com fila e debounce |
| `cmd(line, check?, cwd?, env?, timeout?)` | Executa comando da CLI; falha levanta `CommandError` por padrão |
| `TaskOption` | Especifica tipo/default/required/choices de uma opção de task |
| `concat(filename)` | Transform de stream que concatena arquivos |
| `register_transform` | Registra um transform nomeado para `pipe("nome")` |
| `mapper_run` / `mapper_skeleton` / `mapper_verify` / `mapper_brief` | Helpers para tasks que atualizam/consultam o mapper |

`@task` aceita funções `async`; `parallel` executa em threads e propaga exceções.
Tasks com `inputs`/`outputs` usam `.crivonansky/run-cache.json` (mtime + tamanho;
`TaskCache(use_hash=True)` para SHA-256). Eventos de execução são gravados em
`state/workspace/dev/runs/*.jsonl`. Packs podem publicar tasks no entry point
`crivonansky.run.tasks` e transforms em `crivonansky.run.transforms`.

Referência completa: [`docs/task-runner.md`](docs/task-runner.md).

---

## API REST

O Crivonansky expõe uma API REST (FastAPI) que executa os mesmos comandos da TUI via HTTP, usando o mesmo parser (`shlex`) e executor.

### Endpoints

| Endpoint | Descrição |
|---|---|
| `GET /health` | Health check — `{"status": "ok"}` |
| `GET /commands` | Lista todos os comandos registrados (`name`, `description`) |
| `GET /commands/{name}` | Detalhe + uso/ajuda do comando (aceita com ou sem `/` inicial) |
| `POST /execute` | Executa uma linha de comando |

`/help` monta a lista de comandos com o texto de ajuda de cada plugin e devolve no mesmo
envelope das tarefas do mapper (bloco `crivonansky-result`), copiado para o clipboard.
Sem clipboard disponível o bloco continua sendo impresso normalmente.

### Executando comandos

`POST /execute` recebe `{"command": "/docker env start --env dev"}` e retorna `{success, output, data, error}`:

```bash
curl -X POST http://127.0.0.1:8000/execute \
  -H "Content-Type: application/json" \
  -d '{"command": "/help"}'
```

```json
{
  "success": true,
  "output": "```crivonansky-result\nharness: 1\nid: c-1a2b3c4d\ntask: help\nstatus: success\n...\n  Comandos disponíveis (21):\n...",
  "data": {"count": 21, "clipboard": true},
  "error": null
}
```

- **`success`** — indica sucesso/falha da execução (negócio).
- **`output`** — texto capturado do `print()` do comando (com markup Rich).
- **`data`** — dicionário opcional retornado pelo comando; **`error`** — mensagem de falha quando houver.
- Para comandos bloqueantes (`/dev run --task default --watch`, `/web capture`), envie `timeout` em segundos: `{"command": "/dev run --task default --watch", "timeout": 30}`.

### Códigos de status

| Status | Significado |
|---|---|
| `200` | Executou (com `success: true/false` conforme o resultado) |
| `400` | Comando vazio |
| `404` | Comando inexistente |
| `408` | Timeout excedido |

Note que cada requisição cria um executor **novo** (via `crivonansky/factory.py:build_executor()`), garantindo isolamento de estado entre requisições concorrentes.

---

## MCP (opcional)

A integração padrão dos agentes é **CLI + skill**; o MCP fica desativado a menos
que o usuário peça para conectar um agente/sistema que fale MCP.

O entry point instalado é `crivonansky-mcp` (`crivonansky.mcp.server:main`).
Quando habilitado, o padrão é **lite**: `crivonansky_help` e
`crivonansky_execute`. `--full` acrescenta `crivonansky_commands` e os atalhos
`crivonansky_map_*`; o catálogo aceita `summary=true` para economizar contexto.

| Ferramenta | Função |
|---|---|
| `crivonansky_help` | ajuda de um comando (`/docker env list`) |
| `crivonansky_execute` | executa uma linha ou `{command, args, params}` |
| `crivonansky_commands` | catálogo completo (somente `--full`) |

As restrições são globais, na seção `mcp` do `crivonansky.json`:

```json
"mcp": {
  "allow_write": false,
  "allow_destructive": false,
  "timeout": 1800,
  "max_timeout": 3600,
  "max_chars": 80000,
  "default_intent": "write",
  "deny_patterns": ["(?i)\\bgit\\s+push\\b.*--force"],
  "allowed_roots": ["."],
  "redact": {"enabled": true},
  "shortcuts": {},
  "log": ""
}
```

> O `/mapper` já tem classificação embutida: `code:skeleton`, `db:snapshot`,
> `db:links`, `code:brief` e `knowledge:verify` são `read` e atualizam o mapa
> sem `allow_write`. Não é preciso (e não se deve) sobrescrever `/mapper` em
> `mcp.commands`.

Exemplo de configuração (`.opencode/opencode.jsonc`):

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "crivonansky": {
        "type": "local",
        "command": ["C:/Users/<voce>/.local/bin/crivonansky-mcp.exe", "--lite"],
        "enabled": true
      }
    }
  }
}
```

O MCP não é gerado pelo `crivonansky setup` por padrão. Para habilitar num
agente/sistema específico:

```powershell
crivonansky mcp config --agent opencode --mode lite
crivonansky mcp config --agent opencode --mode full
crivonansky mcp remove --agent all
```

- Leituras rodam direto; `write` exige `mcp.allow_write` (ou
  `CRIVONANSKY_ALLOW_WRITE=1`); `destructive` exige `mcp.allow_destructive`.
- `denied` e comandos interativos (`/docker shell`, `/dev run watch`, `/llm`)
  nunca executam por configuração de pack.
- O MCP adiciona `--no-clipboard` só em subcomandos que o declaram (ou
  passthrough), então não sobrescreve a área de transferência por engano.
- Variáveis: `CRIVONANSKY_CLI`, `CRIVONANSKY_CWD`, `CRIVONANSKY_TIMEOUT`,
  `CRIVONANSKY_MAX_CHARS`, `CRIVONANSKY_ALLOW_WRITE`,
  `CRIVONANSKY_ALLOW_DESTRUCTIVE`, `CRIVONANSKY_MCP_DEBUG`.
- Teste sem cliente: `crivonansky-mcp --selftest`.

### Skill (`crivonansky`)

A fonte canônica fica em
[`src/crivonansky/skills/crivonansky`](src/crivonansky/skills/crivonansky); o
checkout mantém uma cópia em
[`.opencode/skills/crivonansky`](.opencode/skills/crivonansky). A skill ensina o
agente a descobrir a instalação em runtime, operar o CLI, resolver o projeto do
`/mapper`, respeitar a política de escrita e criar packs. `crivonansky setup`
instala nos agentes suportados. Packs com `skills` no manifesto produzem skills
adicionais (`crivonansky-<pack>`), anexadas ao lado da skill principal.

O script
[`scripts/discover.py`](.opencode/skills/crivonansky/scripts/discover.py)
devolve em JSON a raiz, o Python, o CLI, o `crivonansky-mcp`, o diretório de
estado e a config, sem caminho fixo.

No OpenCode, use `@crivonansky` ou deixe a skill ser carregada automaticamente
quando a tarefa envolver o CLI, os packs ou o MCP. A skill `mapper` continua
sendo a referência para navegação de código.

---

## Como criar um plugin

### Via comando interno

```bash
/dev plugin --name meu-comando
```

Isso cria `packs/meu-comando/` (`pack.py` + `handlers/main.py`) com o
subcomando `run` e a skill adicional `skills/crivonansky-meu-comando/SKILL.md`.
A skill é anexada à skill principal do Crivonansky quando o pack é instalado e
os agentes já estão integrados. Reinicie a CLI para usar o novo comando.

### Manualmente

Crie um pack em `commands/packs/<nome>/` (`commands/*.py` está congelado para comandos
novos):

```python
# commands/packs/meu_pack/pack.py
from core.packs.args import Option
from core.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="meu-comando",
    DESCRIPTION="Descreva o que este pack faz",
    SUBS={
        "run": SubCommand(
            "",
            "commands.packs.meu_pack.handlers.main:run",
            options=(Option("exemplo", metavar="valor"),),
        ),
    },
)
```

```python
# commands/packs/meu_pack/handlers/main.py
def run(pack, parsed):
    print("Executando meu-comando")
    return True, {"args": dict(parsed)}
```

### Como funciona

- `core/packs/registry.py` descobre `commands/packs/*/pack.py` e registra **um**
  comando por pack
- Handlers só são importados quando o subcomando é executado
- O handler recebe `(pack, args)` e devolve `(sucesso: bool, dados: dict | None)`
- `pack.parse_args` foi substituído pelo schema do `SubCommand` (`options`/`actions`);
  o handler recebe um `Args` já validado e convertido. `pack.context.registry` dá acesso
  ao registro de comandos

---

## Tecnologias

- [Textual](https://textual.textualize.io/) — Framework TUI
- [Rich](https://rich.readthedocs.io/) — Output estilizado
- [FastAPI](https://fastapi.tiangolo.com/) — API REST
- [uvicorn](https://www.uvicorn.org/) — Servidor ASGI
- [watchdog](https://github.com/gorakhargosh/watchdog) — Watch mode
- `importlib` — Carga dinâmica de plugins

---

## Licença

MIT
