# Diagnóstico

## Instalação e uv

```text
<cli> doctor --json
uv --version
uv tool list
uv tool dir --bin
```

- `crivonansky` não encontrado: abra um terminal novo; o instalador adiciona o
  `uv tool bin` ao PATH do usuário.
- `uv` ausente: rode `install.ps1` novamente.
- Dependências ausentes no checkout: `uv sync --extra dev`.

## MCP

- Teste sem cliente: `<cli> mcp serve` ou `crivonansky-mcp --selftest`.
- OpenCode: `opencode mcp list`; reconecte com `/mcps`.
- Claude Code: `claude mcp list`.
- Codex: `codex mcp list`.
- omp: `/mcp list` e `/mcp reload`.
- Log: `mcp.log` configurado em `mcp.log`; `CRIVONANSKY_MCP_DEBUG=1` escreve no
  stderr.

## Mapper

- `map_verify`/`knowledge:verify` devolve `fresh|stale|dirty|unknown`.
- Sem `sqlglot`, `db:*` fica indisponível; `code:*` continua.
- `MAPPER_PROGRESS=off|log|stderr|auto` controla o progresso.

## Output

- `[truncado: ...]`: refine com `path`, `glob`, `max_results`, `max_lines` ou
  `budget`.
- `status: denied|error` no bloco é política/parâmetro, não falha de transporte.
