# Instalação e uso do Crivonansky

## Requisitos

- **Python 3.10+** (3.12/3.13 recomendados). O launcher procura `python`/`py` no PATH.
- **Windows** para `/desktop` (área de trabalho virtual, tasks e métricas).
- **Docker** opcional (`/docker`); **MySQL** opcional (`/db`).
- `/web capture` usa Selenium; o backend do `/rag` é externo.

O núcleo instala as dependências base sozinho na primeira execução. Packs declaram
as próprias dependências.

## Canais

### 1. Pacote portátil (Windows)

Baixe `crivonansky-<versão>-portable.zip` e extraia. Ele contém:

```
Crivonansky.exe        # launcher (duplo clique)
crivonansky.cmd        # alternativa via terminal
src/crivonansky/       # SDK
packs/                 # fontes dos packs (descobertos por CRIVONANSKY_PACKS)
```

Na primeira execução o Crivonansky:

1. cria `%LOCALAPPDATA%\crivonansky` (config, runtime, packs e dados);
2. copia o `crivonansky.example.json` para lá;
3. cria `runtime\venv` e instala as dependências base;
4. reabre a TUI já com tudo pronto.

Offline: defina `CRIVONANSKY_WHEELHOUSE` com uma pasta de wheels e o bootstrap
instala com `--no-index`. Para pular o bootstrap: `--no-bootstrap` ou
`CRIVONANSKY_NO_BOOTSTRAP=1`.

### 2. Wheel (pip/pipx)

```powershell
pip install crivonansky-<versão>-py3-none-any.whl
crivo /help
```

Packs entram por `pip install crivonansky_pack_<nome>-<versão>-py3-none-any.whl` ou
por `/pack install` (formato `.crivopack`, sem pip).

### 3. Checkout (desenvolvimento)

```powershell
pip install -e ".[dev]"
.\crivonansky.cmd
```

## Packs

```text
/pack list
/pack install --ref <wheel|.crivopack|diretório|git+URL> [--force] [--offline]
/pack remove --name <comando> [--purge]
/pack update --name <comando> | --all
/pack doctor
```

- `.crivopack` é um zip com `pack.json` + a package do pack; instala no store sem
  pip e é o formato recomendado para máquinas offline.
- `--purge` também apaga os dados do pack em `state/workspace/<nome>`.
- `/mapper` precisa de um venv próprio: `/mapper install` (cria
  `state/packs/mapper/.venv`).

## Onde ficam os dados

Tudo em `state_dir()` = `%LOCALAPPDATA%\crivonansky` (ou `CRIVONANSKY_HOME`):

| Caminho | Conteúdo |
|---|---|
| `crivonansky.json` | config efetiva (criada pelo `migrate`) |
| `crivonansky.local.json` | overlay da máquina (paths, containers) |
| `runtime/venv` | dependências base do núcleo |
| `packs/<nome>` | packs instalados via `/pack install` (store) |
| `workspace/<pack>` | dados: knowledge, runs, logs, graph.sqlite, fila do watcher |

O pacote instalado é **read-only**; nada é escrito dentro dele.

## Configuração

- `crivonansky migrate` copia o `crivonansky.example.json` do SDK e mescla configs
  antigas (raiz do repositório) e workspaces legados. É idempotente
  (`--dry-run`, `--force`, `--quiet`, `--repo`).
- Precedência: `--config` → `CRIVONANSKY_CONFIG` → `state_dir()/crivonansky.json`.
- Variáveis: `CRIVONANSKY_HOME`, `CRIVONANSKY_PACKS`, `CRIVONANSKY_PYTHON`,
  `CRIVONANSKY_WHEELHOUSE`, `CRIVONANSKY_NO_BOOTSTRAP`.

## Diagnóstico

```powershell
crivonansky doctor          # python, state dir, config, packs, runtime, deps
crivonansky doctor --json
crivonansky --version
```

## Atualização e rollback

| Ação | Como |
|---|---|
| Atualizar um pack | `/pack update --name <comando>` (reinstala da origem gravada) ou pip |
| Atualizar o núcleo | `pip install --upgrade` / substituir o zip portátil |
| Reverter o núcleo | instale o wheel da release anterior (`pip install <caminho>/crivonansky-<versão>.whl`) ou restaure o zip anterior |
| Reverter um pack | `/pack remove --name <x>` e instalar a versão anterior |
| Preservar dados | faça backup de `state_dir()/workspace` antes |
| Remover tudo | apague `state_dir()` (config, runtime, packs e dados) |

As tags `w1-sdk` … `w7-release` marcam as ondas de migração; cada uma foi validada
com a suíte completa (600+ testes) e um smoke do wheel.

## Release (mantenedores)

```powershell
python scripts/release.py --clean --exe --portable
```

Gera em `dist/`: sdist e wheel do núcleo, wheel + `.crivopack` de cada pack,
`Crivonansky.exe`, `crivonansky-<versão>-portable.zip` e `SHA256SUMS`.
O workflow `.github/workflows/release.yml` roda o mesmo em tags `v*` e publica no
GitHub Releases.
