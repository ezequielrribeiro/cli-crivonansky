"""``/dev plugin``: gera um pacote de plugin instalável (pyproject + entry point)."""

import os
import re

NAME_RE = re.compile(r"^[a-z][a-z0-9-]*$")
DESCRIPTION = "Descreva o que este pack faz"

PYPROJECT = '''[build-system]
requires = ["setuptools>=77"]
build-backend = "setuptools.build_meta"

[project]
name = "crivonansky-pack-__NAME__"
version = "0.1.0"
description = "__DESC__"
requires-python = ">=3.10"
dependencies = []

[project.entry-points."crivonansky.packs"]
__NAME__ = "__PKG__.pack:PACK"

[tool.setuptools]
package-dir = {"" = "src"}

[tool.setuptools.packages.find]
where = ["src"]

[tool.crivonansky]
command = "__NAME__"
description = "__DESC__"
api = ">=2,<3"
runtime = "__RUNTIME__"
skills = ["crivonansky-__NAME__"]
source_root = "src"
'''

PACK_META = '''{
  "command": "__NAME__",
  "package": "__PKG__",
  "entry": "__PKG__.pack:PACK",
  "api": ">=2,<3",
  "version": "0.1.0",
  "description": "__DESC__",
  "runtime": "__RUNTIME__",
  "requirements": "__REQS__",
  "skills": ["crivonansky-__NAME__"],
  "source_root": "src"
}
'''

PACK = '''"""Pack ``/__NAME__``."""

from crivonansky.packs.args import Option
from crivonansky.packs.manifest import PackManifest, SubCommand

PACK = PackManifest(
    COMMAND="__NAME__",
    DESCRIPTION="__DESC__",
    SUBS={
        "run": SubCommand(
            "",
            "__PKG__.handlers.main:run",
            "Descreva este subcomando",
            options=(Option("exemplo", metavar="valor"),),
        ),
    },
)
'''

HANDLER = '''"""Handler de ``/__NAME__ run``."""


def run(pack, parsed):
    print("Executando __NAME__")

    # Args vem tipado/validado pelo schema do SubCommand.
    print("Args:", dict(parsed))

    # Contrato: (sucesso: bool, dados: dict | None)
    return True, {"args": dict(parsed)}
'''

INIT = '"""Pacote do plugin ``/__NAME__`` (descoberto por entry point)."""\n'

SKILL = '''---
name: crivonansky-__NAME__
description: >-
  Skill complementar do pack /__NAME__ do Crivonansky. Use ao operar este pack
  via CLI; carregue também a skill principal crivonansky para descoberta,
  política e diagnóstico.
license: MIT
metadata:
  pack: __NAME__
  version: "0.1.0"
---

# Pack /__NAME__

Skill adicional instalada ao lado da skill principal `crivonansky`.

## Escopo

__DESC__

## Uso

Descubra o CLI com a skill principal (`scripts/discover.py`) e execute o pack:

```text
<cli> /__NAME__ run [--exemplo <valor>]
```

O MCP é opcional: a integração padrão usa o CLI. Para detalhes do contrato do
pack, consulte `references/plugin-development.md` da skill principal.

## Regras

- Leia antes de escrever e peça aprovação para operações de escrita.
- Não edite o pacote instalado; o estado vai para `state_dir()`.
- Mantenha o handler devolvendo `(sucesso: bool, dados: dict | None)`.
'''

README = '''# __NAME__

Pack de plugin do Crivonansky. O manifesto fica em `src/__PKG__/pack.py` e o
pacote se registra pelo entry point `crivonansky.packs`.

```powershell
/pack install --ref __DIR__
/pack list
/pack doctor
```

Para distribuir: `/dev pack --name __NAME__` gera o `.crivopack` em `dist/`.

A skill adicional fica em `skills/crivonansky-__NAME__/SKILL.md`; ao instalar o
pack ela é anexada à skill principal `crivonansky` nos agentes integrados.

__VENV_NOTE__
'''

REQS = "# dependências do venv do pack (runtime=venv)\n"


def run(pack, parsed):
    name = str(parsed["name"]).strip()
    root = str(parsed.get("root") or "packs")
    use_venv = bool(parsed.get("venv"))

    if not NAME_RE.match(name):
        print("[red]nome inválido: use [a-z][a-z0-9-]* (kebab-case)[/red]")
        return False, {"error": "nome do comando inválido", "name": name}

    folder = name.replace("-", "_")
    package = f"crivonansky_pack_{folder}"
    base = os.path.join(root, name)
    if os.path.exists(base):
        print(f"[red]pacote já existe: {base}[/red]")
        return False, {"error": "pacote já existe", "path": base}

    venv_note = (
        f"Este pack usa venv próprio: `/dev venv --name {name}` cria "
        f"`state/packs/{name}/venv`; use `pack_python(\"{name}\")` nos handlers.\n"
        if use_venv
        else ""
    )
    replacements = {
        "__NAME__": name,
        "__PKG__": package,
        "__RUNTIME__": "venv" if use_venv else "",
        "__REQS__": "requirements.txt",
        "__VENV_NOTE__": venv_note,
    }
    files = {
        "pyproject.toml": PYPROJECT,
        "crivonansky-pack.json": PACK_META,
        "README.md": README,
        os.path.join("src", package, "__init__.py"): INIT,
        os.path.join("src", package, "pack.py"): PACK,
        os.path.join("src", package, "handlers", "__init__.py"): INIT,
        os.path.join("src", package, "handlers", "main.py"): HANDLER,
        os.path.join("skills", f"crivonansky-{name}", "SKILL.md"): SKILL,
    }
    if use_venv:
        files["requirements.txt"] = REQS

    try:
        for rel, template in files.items():
            content = template.replace("__DIR__", base.replace("\\", "/"))
            for key, value in replacements.items():
                content = content.replace(key, value)
            target = os.path.join(base, rel)
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "w", encoding="utf-8", newline="\n") as handle:
                handle.write(content)
    except OSError as exc:
        print(f"[red]falha ao criar o pacote: {exc}[/red]")
        return False, {"error": str(exc), "path": base}

    skill = os.path.join("skills", f"crivonansky-{name}")
    print(f"✅ Pacote criado: {base}")
    print(f"   skill adicional: {os.path.join(base, skill, 'SKILL.md')}")
    print(f"Instale com: /pack install --ref {base}")
    if use_venv:
        print(f"Venv próprio: /dev venv --name {name}")
    print("Depois: /pack list e /pack doctor")
    return True, {
        "name": name,
        "package": package,
        "path": base,
        "kind": "package",
        "runtime": "venv" if use_venv else "",
        "skill": f"crivonansky-{name}",
        "skills_path": os.path.join(base, skill),
    }
