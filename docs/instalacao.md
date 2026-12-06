# Instalação e uso do Crivonansky

## Requisitos

- **Windows 10/11** (o instalador oficial é PowerShell).
- **Internet** para baixar uv, Python, o wheel e os packs.
- **Docker** opcional (`/docker`), **MySQL** opcional (`/db`), **Docker/MySQL**
  para o mapper quando aplicável.
- `/desktop` exige Windows; `/web capture` usa Selenium; o backend do `/rag` é
  externo.

O usuário **não precisa ter Python nem uv**. O instalador provisiona os dois.

## Instalação do zero

Em um PowerShell:

```powershell
irm https://github.com/ezequielrribeiro/cli-crivonansky/releases/latest/download/install.ps1 | iex
```

Ou, a partir de um bundle local:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1
```

O instalador:

1. instala o **uv** (winget quando disponível; senão o instalador oficial);
2. provisiona **Python 3.12**;
3. baixa o **wheel** do núcleo e os `.crivopack` da release;
4. instala o núcleo com `uv tool install` (com as dependências do mapper);
5. adiciona o binário ao **PATH do usuário**;
6. baixa e instala os packs;
7. roda `crivonansky migrate`;
8. integra a skill e o **MCP lite** nos agentes detectados;
9. roda `crivonansky doctor`.

Abra um terminal novo e confira:

```powershell
crivonansky --version
crivonansky doctor
```

O binário fica no `uv tool bin` (`%USERPROFILE%\.local\bin`) e o comando
`crivonansky` fica disponível no terminal.

## Integração com agentes

Esta versão suporta exatamente quatro agentes:

| Agente | Skill (usuário) | MCP |
|---|---|---|
| OpenCode | `~/.config/opencode/skills/crivonansky` | `opencode.json[c]` |
| Claude Code | `~/.claude/skills/crivonansky` | `~/.claude.json` |
| Codex | `~/.agents/skills/crivonansky` | `~/.codex/config.toml` |
| omp (oh-my-pi) | `~/.omp/agent/skills/crivonansky` | `~/.omp/agent/mcp.json` |

O `setup` detecta os agentes presentes e instala a skill + MCP lite:

```powershell
crivonansky setup --agents auto --mcp lite
```

Opções:

```text
crivonansky setup --agents all
crivonansky setup --agents opencode,claude
crivonansky setup --agents codex --scope project --root .
crivonansky setup --mcp full
crivonansky setup --mcp off
crivonansky setup --dry-run
```

Gerenciar só a skill:

```text
crivonansky skill install --agent auto
crivonansky skill install --agent claude --scope user --force
crivonansky skill list
crivonansky skill remove --agent opencode
```

O **MCP lite** expõe `crivonansky_execute` e `crivonansky_help`. A skill instrui
o agente a usar o MCP lite **primeiro** e o CLI apenas como fallback (quando o
agente não tem MCP ou as ferramentas não estão disponíveis). Use `--mcp full`
para acrescentar o catálogo `commands` (com `summary=true` para economizar
contexto). `--mcp off` remove o servidor; a skill continua funcionando via CLI,
mas sem a política do MCP.

### Caminhos de projeto

Para versionar a skill no repositório:

```powershell
crivonansky skill install --agent opencode,claude,codex,omp --scope project --root .
```

Isso grava `.opencode/skills`, `.claude/skills`, `.agents/skills` e
`.omp/skills` na raiz informada.

## Atualização

```powershell
crivonansky update --check
crivonansky update --all
crivonansky update --packs
crivonansky update --core
crivonansky update --rollback
```

- `--check` compara a versão atual com `release.json` e devolve `2` quando há
  atualização.
- `--all` atualiza núcleo, packs, skill e MCP; `state/workspace` é preservado.
- `--rollback` volta **apenas para a versão imediatamente anterior**.
- No Windows, o núcleo é substituído por um helper destacado; feche/reconecte o
  agente ao final.

O instalador também é idempotente:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File .\install.ps1 -Update
```

Se o PATH não atualizar na sessão, abra um terminal novo.

## Packs

```text
crivonansky /pack list
crivonansky /pack install --ref <wheel|.crivopack|diretório|git+URL> [--force]
crivonansky /pack update --all
crivonansky /pack doctor
crivonansky /pack remove --name <comando> [--purge]
```

Os packs são distribuídos como `.crivopack` (zip com `pack.json` + package).
O `/mapper` precisa de `sqlglot`/`pyperclip` no interpretador do CLI; o
instalador já inclui essas dependências no `uv tool install`.

## Desenvolver um pack

1. Trabalhe fora do pacote instalado (ex.: `~/crivonansky-packs`).
2. Scaffold:

   ```text
   crivonansky /dev plugin --name meu-pack --root ~/crivonansky-packs
   ```

   Ou copie `assets/pack-template` da skill (quando `/dev` não estiver
   instalado).
3. Implemente `pack.py` e `handlers/`.
4. Teste:

   ```text
   crivonansky /pack install --ref ~/crivonansky-packs/meu-pack --force
   crivonansky /pack doctor
   crivonansky /help
   ```

5. Gere o artefato:

   ```text
   crivonansky /dev pack --name ~/crivonansky-packs/meu-pack
   ```

6. Distribua o `.crivopack`; instale com `/pack install --ref`.

O contrato completo está em
`src/crivonansky/skills/crivonansky/references/plugin-development.md`.

## Onde ficam os dados

`state_dir()` = `%LOCALAPPDATA%\crivonansky` (ou `CRIVONANSKY_HOME`):

| Caminho | Conteúdo |
|---|---|
| `crivonansky.json` | config efetiva |
| `crivonansky.local.json` | overlay da máquina |
| `packs/<nome>` | packs instalados |
| `workspace/<pack>` | knowledge, runs, logs e graph.sqlite |
| `updates/` | manifesto, wheel/packs baixados e versão anterior |
| `agents.json` | skill instalada por agente |

O pacote instalado é read-only.

## Diagnóstico

```powershell
crivonansky doctor
crivonansky doctor --json
uv --version
uv tool list
uv tool dir --bin
```

Problemas comuns:

| Sintoma | Ação |
|---|---|
| `crivonansky` não encontrado | abra terminal novo; confira o PATH do usuário |
| `uv` ausente | rode `install.ps1` novamente |
| MCP não conecta | `crivonansky-mcp --selftest`; reconecte o agente |
| Mapper sem `db:*` | falta `sqlglot`; rode `/mapper install` |
| Update travado no Windows | feche o MCP/CLI e rode `install.ps1 -Update` |

## Release (mantenedores)

```powershell
uv sync --extra dev
uv run python -m pytest tests -q
uv run python scripts/release.py --clean
```

Gera em `dist/`: wheel + sdist, os `.crivopack`, `install.ps1`, `release.json`
e `SHA256SUMS`. O workflow `.github/workflows/release.yml` publica em tags `v*`.
