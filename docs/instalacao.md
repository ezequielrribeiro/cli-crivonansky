# Instalação e uso do Crivonansky

## Requisitos

- **Python 3.10+** (3.12/3.13 recomendados). O launcher procura `python`/`py` no PATH.
- **Windows** para `/desktop` (área de trabalho virtual, tasks e métricas).
- **Docker** opcional (`/docker`); **MySQL** opcional (`/db`).
- `/web capture` usa Selenium; o backend do `/rag` é externo.

O núcleo instala as dependências base sozinho na primeira execução. Packs declaram
as próprias dependências.

## Baixar a release

**https://github.com/ezequielrribeiro/cli-crivonansky/releases/latest**

A release atual é a **v0.2.3**. Cada release publica 14 arquivos: o núcleo (wheel +
sdist), o pacote portátil, o `Crivonansky.exe`, os 9 `.crivopack` (um por pack) e o
`SHA256SUMS`.

Pelo navegador, baixe o arquivo desejado. Pelo terminal (GitHub CLI), baixe tudo:

```powershell
gh release download v0.2.3 -R ezequielrribeiro/cli-crivonansky -D .\crivo-release
```

Confira a integridade antes de usar:

```powershell
cd .\crivo-release
$line = Select-String SHA256SUMS -Pattern "crivonansky-0.2.3-portable.zip"
(Get-FileHash .\crivonansky-0.2.3-portable.zip -Algorithm SHA256).Hash.ToLower() -eq `
  $line.Line.Split(' ')[0]
```

## Canais

### 1. Pacote portátil (Windows)

Baixe `crivonansky-0.2.3-portable.zip` e extraia:

```powershell
Expand-Archive .\crivonansky-0.2.3-portable.zip -DestinationPath .\Crivonansky
cd .\Crivonansky
powershell -NoProfile -ExecutionPolicy Bypass -File .\setup.ps1
.\Crivonansky.exe
```

O zip contém:

```
Crivonansky.exe          # launcher (duplo clique)
crivonansky.cmd          # alternativa via terminal
mcp_server.py            # entrada do MCP (OpenCode etc.)
setup.ps1                # cria .venv e prepara o /mapper
requirements-portable.txt
src/crivonansky/         # SDK
packs/                   # fontes dos packs (descobertos por CRIVONANSKY_PACKS)
```

> O `.exe` é um **launcher**: exige **Python 3.10+** no PATH (`python`/`py`). O
> `setup.ps1` cria `.venv\` e instala as dependências base + as do `/mapper`;
> `crivonansky.cmd` e `Crivonansky.exe` passam a usar esse `.venv`
> automaticamente.

Sem `setup.ps1`, na primeira execução o Crivonansky:

1. cria `%LOCALAPPDATA%\crivonansky` (config, runtime, packs e dados);
2. copia o `crivonansky.example.json` para lá;
3. cria `runtime\venv` e instala as dependências base;
4. reabre a TUI já com tudo pronto.

As execuções seguintes abrem direto (~1 s). Sem abrir a TUI:

```powershell
.\Crivonansky.exe --version
.\Crivonansky.exe doctor
```

MCP (OpenCode), usando o `.venv` portátil:

```jsonc
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "crivonansky": {
        "type": "local",
        "command": [
          "C:/caminho/Crivonansky/.venv/Scripts/python.exe",
          "C:/caminho/Crivonansky/mcp_server.py"
        ],
        "protocol": "legacy",
        "codemode": true
      }
    }
  }
}
```

O `/mapper` precisa de `sqlglot`/`pyperclip` no **interpretador do CLI** (não só
no venv do pack). O `setup.ps1` e `/mapper install` cuidam disso; `code:*`
funciona mesmo sem `sqlglot`, e `db:*` avisa quando falta.

### Skill do OpenCode (checkout)

O checkout versiona a skill de protocolo em
`.opencode/skills/crivonansky/SKILL.md` (com `scripts/discover.ps1`). Ela descobre
a distribuição em runtime (variáveis de ambiente, config do OpenCode e processo
do MCP), verifica/inicia o servidor, resolve e cadastra o projeto no `/mapper` e
aplica a política de escrita do MCP. Use `@crivonansky` no OpenCode; a skill
`mapper` continua responsável pela navegação de código.

A distribuição portátil não inclui `.opencode/`; a skill é para quem trabalha no
checkout do repositório. Para usar em outro projeto, copie a pasta para
`~/.config/opencode/skills/` ou aponte `skills` na config do OpenCode.

Instalar um pack offline a partir dos `.crivopack` da release:

```powershell
.\Crivonansky.exe /pack install --ref .\crivo-release\docker-0.1.1.crivopack
```

Offline: defina `CRIVONANSKY_WHEELHOUSE` com uma pasta de wheels e o bootstrap
instala com `--no-index`. Para pular o bootstrap: `--no-bootstrap` ou
`CRIVONANSKY_NO_BOOTSTRAP=1`.

### 2. Wheel (pip/pipx)

```powershell
python -m venv .crivo
.\.crivo\Scripts\Activate.ps1
pip install .\crivo-release\crivonansky-0.2.3-py3-none-any.whl
crivo /help
```

Packs **não** são distribuídos em pip: instale pelo `.crivopack` (sem pip):

```powershell
crivo /pack install --ref .\crivo-release\docker-0.1.1.crivopack
crivo /pack list
crivo /pack doctor
```

### 3. Checkout (desenvolvimento)

```powershell
pip install -e ".[dev]"
.\crivonansky.cmd
```

## Primeiros passos

Com a TUI aberta:

```text
/help                 # comandos disponíveis + versão
/pack list            # packs descobertos e a origem de cada um
/pack doctor          # valida API, plataforma, config e duplicidade
/docker env list      # depende de docker.environments na config
/mapper install       # instala as deps do mapper no interpretador do CLI
/clear                # limpa o log
/quit                 # sai
```

Sem TUI (útil para scripts e CI):

```powershell
crivonansky --version
crivonansky doctor
crivonansky /pack list
crivonansky docker env list      # o "/" inicial é opcional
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
  pip e é o **único formato publicado na release**. `/pack install` também aceita
  wheel/diretório/git localmente (desenvolvimento).
- `--purge` também apaga os dados do pack em `state/workspace/<nome>`.
- `/mapper` precisa das dependências (`sqlglot`, `pyperclip`) no interpretador
  do CLI: `/mapper install` instala no `HostPython` e mantém
  `state/packs/mapper/.venv` para `tools.python`/diagnóstico.

## Desenvolver um pack

Um pack é um pacote independente com `pyproject.toml` + `crivonansky-pack.json` +
`src/crivonansky_pack_<nome>/`. O fluxo:

1. **Scaffold** — cria manifesto, pyproject, entry point e um handler de exemplo:

   ```text
   /dev plugin --name meu-pack
   ```

2. **Implementar** — edite `packs/meu-pack/src/crivonansky_pack_meu_pack/pack.py`
   (subcomandos) e `handlers/`.

3. **Testar em dev** — o `run.ps1` exporta `CRIVONANSKY_PACKS=packs`, então o pack
   aparece em `/help` sem instalar. Para instalar no store:

   ```text
   /pack install --ref packs/meu-pack --force
   /pack doctor
   ```

4. **Gerar o `.crivopack`**:

   ```text
   /dev pack --name meu-pack
   # → packs/meu-pack/dist/meu-pack-0.1.0.crivopack
   ```

   Sem TUI (funciona em qualquer versão):

   ```powershell
   python -m crivonansky.crivopack packs/meu-pack -o dist/meu-pack-0.1.0.crivopack
   ```

5. **Distribuir/instalar** em outra máquina:

   ```text
   /pack install --ref dist/meu-pack-0.1.0.crivopack
   ```

6. **Nova versão** — mude `version` em `pyproject.toml` **e** em
   `crivonansky-pack.json` (o `.crivopack` lê o json), gere de novo e instale com
   `--force`.

7. **Remover** — `/pack remove --name meu-pack [--purge]` (`--purge` apaga também
   `state/workspace/meu-pack`).

> O `.crivopack` não resolve dependências: se o pack usar bibliotecas extras,
> instale-as no interpretador (ou mantenha um venv próprio, como o `/mapper` faz em
> `state/packs/mapper/.venv`). Declare-as em `pyproject.toml` para documentação.
>
> A partir do `v0.1.1`, `/dev pack`, `/dev venv` e `runtime: "venv"` estão
> incluídos na release. No checkout, `pip install -e ".[dev]"` habilita tudo.
>
> O `.crivopack` inclui os arquivos de apoio da raiz do pack (`requirements.txt`,
> `install.ps1`, `README.md`), então o venv é reproduzível na máquina de destino.

### Pack com venv próprio

Quando o pack precisa de dependências isoladas (ex.: `sqlglot`, `selenium`), declare
um runtime próprio:

```json
{
  "command": "meu-pack",
  "runtime": "venv",
  "requirements": "requirements.txt"
}
```

- O `/pack install` cria `state/packs/<nome>/venv` e instala o `requirements.txt` do
  pacote (que vai dentro do `.crivopack`). `--no-deps` pula a etapa; `--offline` usa
  o `CRIVONANSKY_WHEELHOUSE`.
- O venv fica **fora** do pacote (que é read-only) e é identificado pelo comando, não
  pela versão.
- Em desenvolvimento:

  ```text
  /dev plugin --name meu-pack --venv    # scaffold já com requirements.txt/runtime
  /dev venv --name packs/meu-pack       # cria/atualiza o venv
  /dev venv --name packs/meu-pack --force
  ```

- No handler, rode subprocessos com o interpretador do pack:

  ```python
  import subprocess
  from crivonansky.api import pack_python

  subprocess.run([pack_python("meu-pack"), "-m", "meu_tool"], check=True)
  ```

- `/pack doctor` acusa venv ausente ou desatualizado (o marker compara o hash do
  `requirements.txt`).
- `/pack remove --name meu-pack` apaga o venv junto; `--purge` apaga também
  `state/workspace/meu-pack`.
- Se a criação do venv falhar durante o `/pack install`, a instalação é desfeita para
  não deixar o pack pela metade.

| Situação | Comportamento |
|---|---|
| `/pack install` de um pack `runtime=venv` | cria o venv e instala o `requirements.txt`; falha desfaz a instalação |
| `--no-deps` | instala o pack sem criar o venv (você gerencia) |
| `--offline` | pip com `--no-index --find-links $CRIVONANSKY_WHEELHOUSE` |
| `requirements.txt` mudou | `/pack doctor` acusa venv desatualizado; `/dev venv --force` ou `/pack install --force` |
| `/pack remove` | remove o venv do store (`--purge` remove também `state/workspace/<nome>`) |
| pack instalado por pip com `runtime=venv` | não suportado de propósito: venv por pack é para `.crivopack` |

> O `/mapper` usa um venv próprio semelhante, mas com instalador específico
> (`install.ps1`) por causa da fixture e do `tools.python`. Para packs novos, use
> `runtime: "venv"` + `pack_python()`.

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
