---
name: Crivonansky
description: Protocolo para operar o Crivonansky e seus packs pelo MCP (crivonansky_commands, crivonansky_help, crivonansky_execute e atalhos crivonansky_map_*) e por caminhos locais descobertos em runtime; cobre verificação/início do MCP, cadastro de projeto no mapper, política read/write/destructive, configuração e diagnóstico.
---

# Crivonansky

Use esta skill para qualquer tarefa que envolva o CLI Crivonansky, seus packs
(`/mapper`, `/docker`, `/dev`, `/rag`, `/watcher`, `/db`, `/web`, `/desktop`,
`/llm`, `/pack`), o servidor MCP `crivonansky`, a configuração ou a distribuição
portátil.

**Princípio:** descubra a instalação em runtime. Não grave caminho de máquina em
skill, runfile ou script versionado; leia de variável de ambiente, da configuração
do OpenCode ou do processo vivo.

## Protocolo em 6 passos

1. Descubra raiz, Python e diretório de estado (seção 1).
2. Confirme que o MCP responde; se não, configure/reinicie (seção 2).
3. Resolva o projeto do mapper e confirme que está cadastrado (seção 3).
4. Descubra o comando e o intent efetivo (seção 5).
5. Execute leitura pelo MCP com parâmetros específicos (seções 5 e 6).
6. Escritas: peça aprovação e rode no CLI local; depois confirme o frescor.

## 1. Descobrir a instalação

Ordem de resolução:

1. Variáveis de ambiente:
   `CRIVONANSKY_HOME`, `CRIVONANSKY_CONFIG`, `CRIVONANSKY_PACKS`,
   `CRIVONANSKY_PYTHON`, `CRIVONANSKY_ROOT`, `CRIVONANSKY_CWD`,
   `CRIVONANSKY_ALLOW_WRITE`, `CRIVONANSKY_ALLOW_DESTRUCTIVE`.
2. Configuração do OpenCode (global `~/.config/opencode/opencode.json[c]` ou
   projeto `.opencode/opencode.json[c]`): `mcp.servers.crivonansky.command`
   aponta para o `mcp_server.py`; a raiz é a pasta desse arquivo.
3. Processo vivo do MCP (Windows):
   ```powershell
   Get-CimInstance Win32_Process |
     Where-Object { $_.CommandLine -match 'mcp_server\.py' } |
     Select-Object ProcessId, CommandLine
   ```
4. `python -m crivonansky --version` e `doctor --json` com o Python encontrado.
5. Se nada resolver, pergunte ao usuário. Não invente e não copie caminho de
   outra máquina.

A partir da raiz `<root>`:

| Item | Caminho |
|---|---|
| launcher | `<root>\crivonansky.cmd` ou `<root>\Crivonansky.exe` |
| Python | `<root>\.venv\Scripts\python.exe` (senão `CRIVONANSKY_PYTHON` ou `python`) |
| entrada do MCP | `<root>\mcp_server.py` |
| fontes dos packs | `<root>\packs` (`CRIVONANSKY_PACKS`) |
| estado do usuário | `CRIVONANSKY_HOME` ou `%LOCALAPPDATA%\crivonansky` |
| config efetiva | `CRIVONANSKY_CONFIG` ou `<estado>\crivonansky.json` |
| overlay local | `<config sem .json>.local.json` |
| store de packs | `<estado>\packs` |
| dados de um pack | `<estado>\workspace\<pack>` |
| venv do núcleo | `<estado>\runtime\venv` |

`scripts/discover.ps1` (nesta skill) aplica essa lógica e devolve JSON. Use quando
quiser evitar repetir a descoberta:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/discover.ps1
```

## 2. Garantir o servidor MCP

Sinal de que está no ar: `crivonansky_commands` responde. Em Code Mode:

```js
await tools.crivonansky.crivonansky_commands()
```

Se não responder:

1. Veja o estado no host:
   ```powershell
   opencode mcp list
   ```
   Na TUI, `/mcps` permite conectar/reconectar o servidor. Se o CLI falhar por
   causa do banco da sessão, use a TUI ou confira o config diretamente.
2. Valide o runtime sem abrir um servidor interativo:
   ```powershell
   & <python> <root>\mcp_server.py --selftest
   ```
3. Garanta a entrada no config do OpenCode. O host sobe o processo via stdio:
   ```jsonc
   {
     "mcp": {
       "servers": {
         "crivonansky": {
           "type": "local",
           "command": ["<python>", "<root>/mcp_server.py"],
           "protocol": "legacy",
           "codemode": true
         }
       }
     }
   }
   ```
4. Reinicie/reabra o OpenCode ou a sessão, ou reconecte pelo `/mcps`. **Não**
   adianta rodar `python mcp_server.py` no terminal: ele fica lendo stdin e não
   se conecta à sessão atual.
5. Para liberar escrita, acrescente `environment` com
   `CRIVONANSKY_ALLOW_WRITE=1` (e `CRIVONANSKY_ALLOW_DESTRUCTIVE=1` só se
   necessário) e reinicie/reconecte. O padrão é somente leitura.
6. Diagnóstico: `mcp.log` configurado em `mcp.log`;
   `CRIVONANSKY_MCP_DEBUG=1` escreve no stderr do host.

## 3. Resolver o projeto (mapper)

Antes de qualquer tarefa de código ou banco:

1. Leia `<repo>/.crivonansky.json`; o campo `project` é o nome canônico.
2. Sem o arquivo, use o nome da pasta do workspace.
3. Confirme com `crivonansky_map_projects()` ou `/mapper projects` comparando
   `repo_path` normalizado (sem diferenciar `\`/`/` e caixa).
4. Se existir, passe `project` em todas as chamadas ou use o `default`.
5. Se **não** existir, cadastre (seção 4) antes de mapear. Não adivinhe.

O projeto efetivo vem de `--project` → `MAPPER_PROJECT` → `mapper.default`. Sem
`mapper.projects`, a seção plana é um único projeto. O workspace padrão é
`<mapper.workspace>/<slug-do-projeto>`.

> Em worktree, `legacy.repo_path` costuma apontar para o repositório principal.
> Se a tarefa precisa ler/alterar o worktree, cadastre-o como projeto próprio
> (ou ajuste `repo_path`); caso contrário, o mapper responde pelo repo principal.

## 4. Cadastrar projeto ausente

Cadastro é escrita: o MCP bloqueia por padrão. Faça no CLI local (com o Python da
distribuição e `PYTHONPATH=<root>\src`, `CRIVONANSKY_PACKS=<root>\packs`) ou peça
ao usuário. Faça merge, nunca reescreva a config inteira:

```python
from crivonansky.packs.config import set_section

set_section(
    "mapper",
    {
        "projects": {
            "<nome>": {
                "legacy": {
                    "repo_path": r"<repo>",
                    "stack": "python",       # ou php-mysql, etc.
                    "extensions": [".py"],
                    "encoding": "utf-8",
                }
            }
        }
    },
    force=True,  # só autoriza gravar; o merge preserva o restante da seção
)
```

Depois:

- `/mapper install --skip-docker` (preserva projetos e instala dependências).
- `crivonansky_execute({ command: "/mapper run code:skeleton",
  params: { project: "<nome>", full: true } })` para o mapa inicial (leitura), ou
  `/mapper prepare --project <nome>` no CLI (escrita, inclui banco).
- Confirme com `crivonansky_map_verify({ project: "<nome>", json: true })`.

Se `repo_path` não existir ou for inválido, pare e pergunte.

## 5. Ferramentas MCP

Três ferramentas genéricas:

| Ferramenta | Uso |
|---|---|
| `crivonansky_commands` | catálogo de packs, subcomandos, ações, opções e intent |
| `crivonansky_help({ command })` | ajuda detalhada e intent efetivo do subcomando/ação |
| `crivonansky_execute({ command, args?, params?, yes?, dry_run?, timeout? })` | executa um comando |

Em Code Mode o caminho é `tools.crivonansky.<ferramenta>`. Os atalhos do mapper
aparecem com o nome completo:

```js
tools.crivonansky.crivonansky_map_projects()
tools.crivonansky.crivonansky_map_verify({ project: "<nome>", json: true })
tools.crivonansky.crivonansky_map_brief({ project: "<nome>", symbol: "<s>" })
tools.crivonansky.crivonansky_map_search({ project: "<nome>", pattern: "<regex>" })
tools.crivonansky.crivonansky_map_read({ project: "<nome>", file: "<rel>" })
tools.crivonansky.crivonansky_map_symbol({ project: "<nome>", name: "<s>", kind: "both" })
tools.crivonansky.crivonansky_map_index({ project: "<nome>" })
```

`crivonansky_execute`:

- `command` aceita a linha completa (`"/mapper run code:search --pattern=x"`) ou
  só o comando; `params` evita problemas de aspas.
- `params` usa snake_case e vira `--kebab-case=valor`.
- Booleanos viram `true`/`false`; listas viram itens separados por vírgula;
  `null` é ignorado.
- `args` é anexado literalmente.
- `yes` só tem efeito com `mcp.allow_write`; não use para contornar política.
- `dry_run` só funciona onde o comando declara `--dry-run` (passthrough sempre).
- `timeout` é limitado por `mcp.max_timeout`.
- Em Code Mode, resultado com `isError` (inclusive bloqueio de política) rejeita a
  promise; use `try/catch` ou `Promise.allSettled` e leia a mensagem. Isso não é
  falha de transporte.

Exemplo:

```js
await tools.crivonansky.crivonansky_execute({
  command: "/mapper run code:search",
  params: { project: "<nome>", pattern: "build_executor\\(", max_results: 20 },
})
```

## 6. Política (intents)

A classificação vem de `mcp.commands` → padrões embutidos → `mcp.default_intent`.
A primeira regra que casa vence. Intents:

| Intent | Comportamento |
|---|---|
| `read` | executa direto |
| `write` | bloqueado salvo `mcp.allow_write` (ou `CRIVONANSKY_ALLOW_WRITE=1`) |
| `destructive` | exige também `mcp.allow_destructive` |
| `denied` | nunca executa; bloqueio fixo ou configurado |

- `--yes` **não** libera escrita; só o `allow_write` libera.
- Bloqueios fixos: `/docker shell`, `/dev run watch`, `/watcher run` e
  `/watcher {clip,folder} start`.
- `mcp.allowed_roots` limita o `cwd`; caminho fora dele é recusado.
- `mcp.deny_patterns` é regex sobre a linha completa.
- `mcp.redact` pode mascarar CPF/CNPJ/e-mail/telefone; não trate a saída mascarada
  como valor original.
- Comando desconhecido nunca é `read`: cai em `default_intent` (normalmente
  `write`).
- Para escritas, prefira: explicar o comando, pedir aprovação e rodar no CLI
  local. Não altere `allow_write` silenciosamente.

Leituras mais comuns: `/mapper run code:*|db:*` (exceto `prepare`), `/mapper
projects|tasks|config|prompt|ask`, `/pack list|doctor`, `/docker env list|logs`,
`/dev run list`, `/rag list|search|ask|serve status`, `/watcher list|... status`,
`/web convert`, `/desktop metrics`.

## 7. Receitas rápidas

**Mapper (código):** `code:brief` exige âncora (`path`, `table`, `symbol`, `dir`
ou `changed=true`); `code:search` exige `pattern`; `code:read` exige `file`
relativo ao repo; `code:symbol` aceita `kind=def|ref|both`; `code:skeleton` e
`map_index` regeneram o mapa. Para detalhes de tarefas e parâmetros, combine com
a skill `mapper` ou use `/mapper tasks` e `/mapper prompt`.

**Frescor:** `map_verify` devolve `fresh|stale|dirty|unknown`. `stale` → rode
`map_index`; `dirty/unknown` → prefira `map_search`/`map_read` e regenere. Depois
de editar arquivos, `map_index`. Se mudou schema/SQL, `db:snapshot` + `db:links`.

**Packs:** `/pack list --json`, `/pack doctor`. Instalação/remoção são escritas e
destrutivas; rode no CLI local.

**Docker:** `/docker env list --running`, `/docker logs --container <nome>`.
`start/stop/init`, `exec` e `shell` são escritas/negados.

**Dev:** `/dev run list` é leitura; `/dev run`, `/dev git`, `/dev plugin`,
`/dev pack` e `/dev venv` são escritas. `watch` é negado no MCP.

**RAG:** `/rag list`, `/rag search --query ...`, `/rag ask`; `import`, `sync` e
`serve start` são escritas.

**Watcher:** `list` e `clip/folder status` são leitura; `start`/`run` são negados
(só o usuário inicia); `stop` é escrita.

**Saída:** o MCP devolve texto; blocos `crivonansky-result` trazem o payload em
`details:`. `[truncado: ...]` significa que há mais conteúdo: refine com `path`,
`glob`, `max_results`, `max_lines` ou `budget`. `status: denied|error` no bloco é
política/parâmetro, não falha de transporte.

## 8. Configuração, estado e caminhos

- `crivonansky.json` é a base; `crivonansky.local.json` é o overlay da máquina
  (merge profundo, valores locais vencem). Dados de máquina (paths, containers,
  endpoints) vão no overlay.
- `CRIVONANSKY_CONFIG` aponta outro arquivo; `CRIVONANSKY_HOME` muda o estado.
- O pacote é somente leitura. Escrita sempre em `<estado>`: `packs/`, `workspace/`
  e `runtime/`.
- Mapper por projeto: `knowledge/` (mapa, manifesto, `graph.sqlite`) e `runs/`
  ficam em `<estado>\workspace\mapper\<slug>`. **Não edite `knowledge/`**;
  regenere.
- Config do mapper: seção `mapper` (plana ou `projects` + `default`). O workspace
  padrão é `<workspace>/<slug>`; `tools.python` deve apontar para o Python que
  roda o CLI.
- Hooks do mapper são instalados no git do workspace; `hooks status` é leitura.

## 9. Criar ou manter um plugin

Comando novo é **pack**, não plugin solto:

1. `/dev plugin --name <nome>` cria `packs/<nome>/` com `pyproject.toml`,
   `crivonansky-pack.json` e `src/crivonansky_pack_<nome>/`.
2. Implemente o manifesto em `pack.py` (`COMMAND`, `DESCRIPTION`, `SUBS`) e os
   handlers com `def run(pack, args) -> (bool, dict | None)`.
3. Use `owns_help = True` quando o pack quiser controlar `--help` por subcomando.
4. Instale com `/pack install --ref packs/<nome> --force` (escrita, local) e
   valide com `/pack doctor`.
5. Gere o artefato offline com `/dev pack --name <nome>` (ou
   `python -m crivonansky.crivopack packs/<nome>`).
6. Dependências extras: `runtime: "venv"` + `requirements.txt`; no handler, use
   `pack_python("<nome>")` para o interpretador do pack.
7. Convenções: comando kebab-case, arquivo snake_case, classe PascalCase +
   `Command`; retorno sempre `(sucesso, dados | None)`.

## 10. Diagnóstico

- `crivonansky doctor --json` (Python, estado, config, packs, runtime e deps).
- `/pack list`, `/pack doctor`, `crivonansky --version`.
- `mcp.log` da seção `mcp`; `CRIVONANSKY_MCP_DEBUG=1` para stderr.
- `MAPPER_PROGRESS=off|log|stderr|auto` controla o progresso de tarefas longas.
- Sem `sqlglot`, `db:*` fica indisponível; `code:*` continua.
- Timeout: aumente `timeout` até `mcp.max_timeout` e reduza o escopo.
- `cwd fora de mcp.allowed_roots`: ajuste `cwd`/`allowed_roots` ou peça ao
  usuário.

## 11. Guardrails

- Leia antes de escrever: `crivonansky_commands` → `crivonansky_help` →
  execução de leitura.
- Nunca contorne a política; não ligue `allow_write`/`allow_destructive` sem
  aprovação explícita.
- Não edite `knowledge/`, não reescreva config inteira e não grave caminho de
  máquina em arquivo versionado.
- Não exponha segredos/PII; respeite o `redact`.
- No Windows, use `--opcao=valor` quando o valor começa com `--`, cite caminhos
  com espaço e lembre que o parser usa `shlex` com `posix=False`.
- A TUI é para humano; automação usa uma invocação por comando (MCP ou CLI).
