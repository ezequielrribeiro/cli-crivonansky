# Desenvolvimento de packs

Use quando o usuário pedir para criar, alterar ou empacotar um pack. Não faça
scaffold sem pedido explícito.

## Contrato

Um pack é uma distribuição independente:

```text
meu-pack/
├── crivonansky-pack.json
├── pyproject.toml
├── requirements.txt          # opcional (runtime="venv")
└── src/crivonansky_pack_meu_pack/
    ├── __init__.py
    ├── pack.py               # PackManifest
    └── handlers/
        ├── __init__.py
        └── main.py           # run(pack, parsed) -> (bool, dict | None)
```

O manifesto declara `command`, `entry`, `api` (`>=2,<3`), `version`,
`description` e, se necessário, `runtime: "venv"` + `requirements`.
O handler sempre devolve `(sucesso, dados | None)`; nunca `None`.

## Fluxo na distribuição

1. Descubra a instalação (`scripts/discover.py`).
2. Verifique `pack list` e se `/dev` está instalado.
3. Se `/dev` não existir, instale o `.crivopack` do pack `dev` da release (com
   aprovação) ou copie `assets/pack-template` da skill.
4. Trabalhe fora do pacote instalado, por exemplo `~/crivonansky-packs`.
5. Scaffold:
   ```text
   <cli> /dev plugin --name meu-pack --root ~/crivonansky-packs
   ```
   ou copie `assets/pack-template` e substitua `__NAME__`/`__PKG__`.
6. Implemente `pack.py` e `handlers/`; mantenha imports pesados dentro dos
   handlers para a descoberta continuar barata.
7. Teste:
   ```text
   <cli> /pack install --ref ~/crivonansky-packs/meu-pack --force
   <cli> /pack doctor
   <cli> /help
   ```
8. Gere o artefato:
   ```text
   <cli> /dev pack --name ~/crivonansky-packs/meu-pack
   ```
   ou `python -m crivonansky.crivopack <dir>`.
9. Distribua o `.crivopack`; instale com `/pack install --ref <arquivo>`.

## Regras

- Não escreva no pacote instalado, em `knowledge/` ou em `state/` sem pedido.
- Não instale/remova packs sem aprovação.
- Atualize a versão em `pyproject.toml` **e** `crivonansky-pack.json`.
- `.crivopack` não resolve dependências: declare `runtime: "venv"` e use
  `pack_python("<nome>")`.
- Teste em um diretório temporário antes de publicar.
