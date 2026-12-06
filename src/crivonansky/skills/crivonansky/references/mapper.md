# Mapper

## Resolver o projeto

1. Leia `<repo>/.crivonansky.json`; o campo `project` é o nome canônico.
2. Sem o arquivo, use o nome da pasta do repositório.
3. Confirme com `<cli> /mapper projects` (compare `repo_path` sem diferenciar
   `\`/`/` e caixa).
4. Passe `--project <nome>` em todas as chamadas quando houver mais de um.
5. Se o projeto não existir, cadastre antes de mapear. Não adivinhe.

Em worktree, `legacy.repo_path` pode apontar para o repositório principal. Se a
tarefa precisa ler/alterar o worktree, cadastre-o como projeto próprio.

## Brief

`code:brief` exige uma âncora: `path`, `table`, `symbol`, `dir` ou
`changed=true`.

```text
<cli> /mapper run code:brief --path src
<cli> /mapper run code:brief --symbol build_executor --budget 3000
<cli> /mapper run code:brief --changed
```

O brief é orientação: confirme no código com `code:search`/`code:read`.

## Frescor

- `fresh`: pode confiar no mapa.
- `stale`: rode `code:skeleton`.
- `dirty`/`unknown`: prefira `code:search`/`code:read` e regenere.

Depois de editar arquivos, rode `code:skeleton`. Se mudou schema/SQL, rode
`db:snapshot` e `db:links`.

## Consultas

`db:query` é somente leitura; use `--sql` com SELECT. `db:schema --table` mostra
colunas e chaves. `knowledge:verify --json` devolve o manifesto e o status.
