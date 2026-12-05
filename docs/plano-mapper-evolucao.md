# Mapper → evolução do `/mapper` (referência: Trail-Code)

Status: **proposto**
Branch: `dev`
Baseline: `dev@77cd3c5` (análise feita com o mapa em `main@524f5d7`)
Referência: comparação `/mapper` × Trail-Code (`trailhq/Trail-Code`, antigo `nanonets/graft`)
Escopo: plano de melhorias — **sem implementação nesta etapa**

---

## 1. Objetivo

Evoluir o pack `/mapper` para fechar os principais gaps identificados na comparação com o
Trail-Code, **sem perder** o que hoje é diferencial do mapper:

- mapeamento de **banco/SQL** (tabelas, operações, FKs, SQL embutido em PHP);
- foco em **legado** (`php-mysql`, `java-oracle`, `dotnet-sqlserver`, `ruby-postgres`,
  `node-postgres`, `custom`);
- **auditoria de remoção** fail-closed;
- **redaction** (LGPD/segredos);
- **determinismo** (sem embeddings no código, sem LLM no caminho principal).

O alvo não é “virar o Trail-Code”. É incorporar os quatro pilares que ele tem e o mapper
não tem — **recall em linguagem natural, grafo de chamadas/blast radius, frescor
automático e memória de decisões** — mantendo o domínio de banco e a governança.

---

## 2. Princípios

1. **Determinismo primeiro.** Nenhuma fase depende de modelo/embedding. LLM só como
   opt-in explícito (via `/llm`, `/rag` ou `--deep`), nunca no caminho de leitura.
2. **Aditivo, não destrutivo.** O mapa atual (`code:skeleton` + `db:links` + `graph.sqlite`)
   continua sendo a base; as novidades são novas tabelas/tarefas/comandos.
3. **Contrato estável.** Toda tarefa segue `TaskSpec` + `TaskResult`; todo comando segue
   `SubCommand`/`Args`; MCP usa `mcp.shortcuts` (config), não código ad-hoc.
4. **Escopo do pack.** Continua sendo mapeamento (código + banco + contexto). Execução,
   patch, RAG e watcher seguem fora (`/docker`, `/dev`, `/dev git`, `/rag`, `/watcher`).
5. **Policy-aware.** Novas tarefas declaram `intent` (`read`/`write`); escrita exige
   `allow_write` e confirmação; redaction aplicada antes de stdout/clipboard/MCP.
6. **Medir antes de otimizar.** Fase 0 cria baseline e métricas para provar ganho.

---

## 3. Diagnóstico (gaps frente ao Trail-Code)

| Gap | Hoje no `/mapper` | No Trail-Code |
|---|---|---|
| NL → código | `code:brief` exige âncora explícita (`path/table/symbol/dir/changed`) | `trail ask` resolve a tarefa em nós rankeados |
| Chamadas transitivas | `code:symbol` acha def/ref; `graph.sqlite` **não tem arestas de chamada** | `callers -d N` + LSP opcional |
| Blast radius de diff | impacto só por âncora (`impact_by_table`/`impact_by_symbol`) | `trail blast --base origin/main` |
| Frescor | `knowledge:verify` detecta `stale`, mas exige `code:skeleton` manual | re-stat + rebuild por query (working tree) |
| Memória de decisões | inexistente | `learnings` em `.trail/` + `trail check` |
| Busca agrupada | `code:search` é ripgrep cru | `trail grep` agrupado por símbolo + coupling |
| Orientação | `level=map` lista arquivos | `trail map` com hubs/hotspots por in-degree |
| Integração | MCP sob demanda | hooks + statusline + injeção por prompt |
| Visualização | `MAP.md` | `trail viz` (context/code/outline) |
| Benchmark | 5 evals-ouro (`evals.py`) | SWE-bench + custo/tokens |

Base de código consultada (via MCP `crivonansky_map_*`):

- `packs/mapper/src/crivonansky_pack_mapper/graphdb.py:15-89` — DDL atual (sem call edges);
- `graphdb.py:295-327` — `impact_by_table`, `impact_by_symbol`, `files_by_surface`;
- `briefing.py:14-76` — settings do brief, `_anchor`, frescor;
- `tasks/brief.py:12-67` — contrato do `code:brief`;
- `tasks/jit.py:572-614` — registro de `code:search/read/outline/symbol`;
- `astsym.py:1-100` — extração de símbolos (ast-grep + fallback regex);
- `evals.py:10-54` — 5 casos-ouro;
- `pack.py:16-57` — `TASKS` e `LOAD_TASKS`;
- `docs/plano-integracao-portable-mcp-mapper.md:509-585` — atalhos `mcp.shortcuts`.

---

## 4. Não-objetivos

- Vetorizar código-fonte ou trocar a navegação JIT por embeddings.
- Criar servidor/daemon obrigatório (auto-refresh pode ser stat local, sem processo extra).
- Substituir `/rag` (docs) ou `/llm` (geração) — apenas **consumir** quando o usuário pedir.
- Reescrever o parser em tree-sitter (pode ser avaliado depois para linguagens específicas).
- Time server / workspace compartilhado (o Trail-Code tem como “soon”; aqui fica fora).
- Construir um subsistema de learnings na v1 (schema/FTS/lifecycle/`code:check`);
  a F4 é convenção mínima, opcional e sem escrita.
- Auto-update/telemetria.

---

## 5. Arquitetura alvo

```text
                       ┌─────────────────────────────────────────────┐
  pergunta NL ───────► │ code:recall  (novo)  NL → âncora            │
                       └───────────────┬─────────────────────────────┘
                                       ▼
  âncora ─────────────► code:brief  ───────────────────────────────┐
                       │  frescor (manifest + files.hash/mtime)     │
                       │  impacto (table_ops / symbols / call_edges)│
                       │  notas Markdown (scan no brief)  (novo)    │
                       └─────────────────────────────────────────────┘
                                       ▲
  código ─────────────► code:skeleton / db:links ──► graph.sqlite
                       │  files, symbols, imports, tables,         │
                       │  table_ops, fk_inferred, includes,        │
                       │  index_cache                              │
                       │  + call_edges (novo)                      │
                       │  (notas Markdown ficam fora do graph)      │
                       └─────────────────────────────────────────────┘
                                       ▲
  diff git ───────────► code:blast / code:callers (novos)
```

O mapa continua em `workspace/knowledge/` (gitignored), com `graph.path` configurável;
notas ficam em `notes.path` (fora de `knowledge/`).

---

## 6. Fases

### F0 — Baseline, métricas e evals

**Problema.** Hoje só existem 5 evals de tabela; não há número de “tool calls/tokens por
tarefa” para provar ganho.

**Proposta.**
- Ampliar `evals.GOLD` para ≥ 20 casos, cobrindo `table`, `symbol`, `path`, `dir` e
  `changed`, com `expected` de arquivos e (quando possível) linhas.
- Criar `mapper.metrics.v1`: por execução, registrar tarefa, duração, tokens estimados,
  nº de itens, `hit/miss`, e gravar em `<run_dir>/metrics.jsonl`.
- Novo comando `mapper evals [--json] [--budget N]` para rodar os casos-ouro e reportar
  `precision@k`/`recall@k`.
- Documentar baseline no topo deste plano após a primeira execução.

**Arquivos.** `evals.py`, `core/catalog.py` (registro), `tasks/env.py` ou novo
`tasks/evals.py`, `manifest.py`, `tests/mapper/test_evals.py`, `tests/mapper/test_metrics.py`.

**Aceite.**
- `mapper evals` roda em CI e falha se `recall@5` cair abaixo do baseline.
- `metrics.jsonl` é gravado sem vazar PII (passa por `redact`).
- Baseline registrado (números no plano).

**Riscos.** Custo de montar gold de projeto real; mitigar começando pela fixture e
depois um repositório legado pequeno.

---

### F1 — `code:recall`: NL → âncora

**Problema.** O agente precisa saber onde olhar para pedir `code:brief`. O Trail-Code
resolve isso com `trail ask`.

**Proposta.**
- Nova tarefa `code:recall` (`intent=read`), `required=["query"]`,
  `optional=["limit","scope","json","min_score"]`.
- Ranking determinístico (sem embedding):
  1. tokenizar a query (lowercase, stem leve, stopwords PT/EN);
  2. pontuar `symbols.name`, `symbols.kind`, `files.path`, `files.surface`,
     `table_ops.table_name` e `tables.name`;
  3. bônus por match exato de identificador (`snake_case`/`camelCase`);
  4. bônus por in-degree (F2) quando existir;
  5. opcional: complementar com `/rag search` se disponível e `--rag <fonte>`.
- Saída `mapper.recall.v1`: `hit` (`STRONG|WEAK|MISS`), `candidates[]`
  (`anchor`, `score`, `reason`, `next`), e `fallback` com comando sugerido
  (`code:brief --path …`).
- `code:brief` ganha `--query` como atalho: resolve via `code:recall` e segue para o brief
  (mantendo as âncoras explícitas).

**Contrato CLI/MCP.**
```text
/mapper run code:recall --query "onde o aluguel é devolvido?" [--limit 5] [--json]
```
Atalho MCP `map_recall` em `mcp.shortcuts` (config, sem código novo).

**Arquivos.** Novo `tasks/recall.py`; `pack.py` (`TASKS` + `_load_tasks`);
`briefing.py` (`--query` → `_anchor`); `docs/plano-integracao-portable-mcp-mapper.md`;
`README.md`/`AGENTS.md`; `tests/mapper/test_recall.py`.

**Aceite.**
- Em ≥ 80% dos casos-ouro, a âncora correta aparece no top-3.
- Quando não há match, devolve `MISS` explícito (nunca âncora inventada).
- `code:brief --query` encadeia sem regressão nos testes atuais.

**Riscos.** Falsos positivos por nomes genéricos (`get`, `save`); mitigar com
`min_score`, penalização de símbolos muito curtos e `reason` visível.

---

### F2 — Grafo de chamadas, `code:callers` e `code:blast`

**Problema.** `graph.sqlite` tem `symbols`/`imports`/`includes`, mas **não tem arestas de
chamada**; não há blast radius transitivo nem impacto por diff.

**Proposta.**
- Estender o DDL de `graphdb.py` com:
  ```sql
  CREATE TABLE call_edges (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_file TEXT NOT NULL,
    from_symbol TEXT,
    to_symbol TEXT NOT NULL,
    line INTEGER,
    kind TEXT NOT NULL DEFAULT 'call',      -- call | ref | import | extends | implements
    confidence TEXT NOT NULL DEFAULT 'heuristic'  -- parsed | heuristic
  );
  CREATE INDEX idx_call_to ON call_edges(to_symbol);
  CREATE INDEX idx_call_from ON call_edges(from_symbol);
  ```
- Popular no `code:skeleton` (via `astsym.py`, extraindo chamadas) e/ou no `db:links`
  (refs); usar `confidence` para separar ast-grep de ripgrep.
- Nova tarefa `code:callers` (`read`): `required=["name"]`,
  `optional=["direction","depth","min_confidence","json"]`; `direction=in|out`, `depth`
  transitivo (BFS com limite).
- Nova tarefa `code:blast` (`read`): `optional=["base","format","depth","json"]`;
  `git diff --name-only <base>...HEAD` → arquivos → símbolos → `callers(in, depth)` →
  tabelas/`table_ops` → áreas; saída `mapper.blast.v1` e `--format markdown` para PR.

**Contrato CLI.**
```text
/mapper run code:callers --name salvar_veiculo --direction in --depth 2
/mapper run code:blast --base origin/main --format markdown --depth 2
```

**Arquivos.** `graphdb.py` (DDL + `callers`, `blast`); `astsym.py` (extração de chamadas);
`tasks/jit.py` (`code:callers`); novo `tasks/blast.py`; `tasks/skeleton.py` e
`tasks/links.py` (popular edges); `pack.py`; `tests/mapper/test_graphdb.py`,
`test_callers.py`, `test_blast.py`.

**Aceite.**
- Em um diff de gold (ex.: fixture), `code:blast` lista os arquivos-irmãos que o PR real
  tocou (padrão SWE-bench).
- `code:callers --depth` respeita o limite e não entra em ciclo.
- `confidence` visível; `--min_confidence parsed` filtra heurística.
- `code:blast --format markdown` é estável para comentário de PR.

**Riscos.** Extração de chamadas em linguagens dinâmicas (PHP `$this->`, JS) gera
falso positivo/negativo; mitigar com `confidence` e testes por stack
(`test_links_profile.py`).

---

### F3 — Frescor por arquivo e auto-refresh incremental

**Problema.** O manifesto é do projeto inteiro e o mapa só atualiza quando alguém roda
`code:skeleton`; o Trail-Code revalida a working tree a cada query.

**Proposta.**
- `knowledge:verify` ganha `--path <arquivo>` (status por arquivo) e o brief marca
  spans `stale` usando `files.hash`/`files.mtime` (já existentes).
- Auto-refresh opcional antes de `code:search/read/brief/symbol/callers`:
  `stat(size+mtime)` da árvore; se mudou, reindexar **apenas** os arquivos alterados via
  `index_cache` (`graphdb.py`), sem reconstruir tudo.
- Flags: `--no-refresh` por comando e `MAPPER_NO_REFRESH=1` global; config
  `refresh.mode = off|stat|hash` (default `stat`).
- `code:skeleton --check` para CI (falha se o mapa divergiu).

**Arquivos.** `manifest.py` (status por path), `graphdb.py` (`reindex_changed`),
`briefing.py` (spans stale), `tasks/jit.py`/`tasks/brief.py` (hook de refresh),
`config.py`, `tests/mapper/test_manifest.py`, `test_freshness.py`.

**Aceite.**
- Editar um arquivo e rodar `code:brief` reflete a mudança (ou marca `stale`) sem
  `code:skeleton` manual.
- Tempo de refresh ocioso < 100 ms em repositório pequeno/médio.
- `--no-refresh` reproduz o comportamento atual.

**Riscos.** Repositórios gigantes; limitar por `max_files`/`max_file_mb` e permitir
`refresh.mode=off`.

---

### F4 — Notas de decisão (opcional, pós-F3): convenção + brief

**Problema.** O mapper não guarda “por que”, “o que foi descartado”, “cuidado com X”.
É um gap de valor frente ao Trail-Code, mas **não é mapeamento** — é conhecimento.
Um subsistema completo (schema, FTS, lifecycle, `code:check`) adicionaria complexidade
desproporcional ao pack e duplicaria o que Graft/Trail-Code já fazem melhor.

**Proposta (v1 mínima).**
- Notas são **arquivos Markdown** em `notes.path` (default `<workspace>/notes/`,
  configurável; opcionalmente `<repo>/.mapper/notes/` para versionar). Ficam **fora** de
  `workspace/knowledge/`, que é regenerado por `code:skeleton`/`db:links`.
- Frontmatter mínimo:
  ```yaml
  title: Manter retry em 4
  touches: [codigo-fonte/aluguel/devolver.php, tb_alugueis, salvar_veiculo]
  ```
  Corpo livre (sugestão: `Decidido` / `Testado e descartado` / `Cuidado`).
- `code:brief` faz um **scan linear** dos `.md`, casa `touches` com a âncora
  (path normalizado, símbolo ou tabela) e inclui até `brief.notes_max` notas dentro do
  orçamento existente, registrando omissões.
- **Sem** tabela nova no `graph.sqlite`, **sem** FTS, **sem** tarefa de escrita, **sem**
  `code:check`, **sem** lifecycle. O usuário/agente cria as notas com as ferramentas de
  arquivo que já existem.

**Contrato CLI.** Nenhum comando novo obrigatório; o consumo é automático no brief:
```text
/mapper run code:brief --table tb_alugueis   # inclui notas cujo touches casa
```
Opcional (conveniência): `code:notes [--touches ...]` apenas lista/casa notas — sem escrita.

**Arquivos.** Novo `notes.py` (frontmatter + match); `briefing.py` (seção Notas);
`config.py` (`notes.path`, `brief.notes_max`); `tests/mapper/test_notes.py`.

**Aceite.**
- Uma nota em `notes/` aparece no brief da âncora correspondente e **não** aparece em
  âncora não relacionada.
- Zero mudança de schema (`graph.sqlite` intacto) e zero tarefa `write` nova.
- `pytest tests/mapper -q` verde.

**Gatilho para evoluir (F4b).** Só com uso real: > ~500 notas, necessidade de gate em PR
ou pedido de time. Aí sim avaliar índice/FTS, lifecycle e `code:check` — como otimização,
não como requisito.

**Riscos.** Notas desatualizadas sem aviso (aceitável no v1; `notes --stale` fica para a
F4b). Garantir que `notes.path` não caia dentro de `knowledge/`.

---

### F5 — Busca agrupada e orientação por coupling

**Problema.** `code:search` é ripgrep cru; `level=map` lista arquivos sem hubs/hotspots.

**Proposta.**
- `code:search --group symbol --rank coupling`: agrupa hits por símbolo e ordena por
  in-degree (F2; fallback para `symbols` sem edges).
- `code:skeleton level=map` inclui bloco **hubs/hotspots** por in-degree, além dos
  diretórios.
- `code:search --in <path>` e `--fixed`/`--ignore-case` para paridade de uso.

**Arquivos.** `tasks/jit.py`, `tasks/skeleton.py`, `graphdb.py` (consulta in-degree),
`tests/mapper/test_jit.py`, `test_skeleton_rank.py`.

**Aceite.**
- Agrupamento e ordering determinísticos.
- Hubs do mapa batem com os símbolos mais referenciados da fixture.

---

### F6 — Viewer, atalhos MCP e integração com agente

**Problema.** Não há visualização; MCP é sob demanda; sem statusline/hook.

**Proposta.**
- `graph:viz [--export <dir>]`: gera um `index.html` autocontido com abas
  **Contexto** (nós do mapa), **Código** (símbolos/`call_edges`) e **Outline**
  (arquivo → classe → método). Sem servidor; export para CI/GitHub Pages.
- Atalhos MCP novos em `mcp.shortcuts`: `map_recall`, `map_callers`, `map_blast`,
  `map_notes`, `map_check`; `map_note` documentado como write.
- Statusline/hook opcional: `mapper hooks statusline` mostra frescor e nº de notas;
  integração com o `/watcher`/hooks do Crivonansky fica como follow-up, sem acoplar o pack.

**Arquivos.** novo `viewer/` (template + assets), `tasks/graph.py` (`graph:viz`),
`docs/plano-integracao-portable-mcp-mapper.md`, `hooks.py`, `tests/mapper/test_viz.py`.

**Aceite.**
- `graph:viz --export site/` produz HTML abrível offline.
- Atalhos MCP respondem e respeitam `read`/`write`.

---

## 7. Roadmap (impacto × esforço)

| Fase | Entrega | Impacto | Esforço | Depende de |
|---|---|---|---|---|
| F0 | Baseline + evals + métricas | alto (mede tudo) | baixo/médio | — |
| F1 | `code:recall` NL → âncora | **muito alto** | médio | F0 |
| F2 | `call_edges` + `callers` + `blast` | **muito alto** | alto | F0 |
| F3 | Frescor por arquivo + auto-refresh | alto | médio | F2 (opcional) |
| F4 | Notas (Markdown + brief), opcional | baixo | baixo | F1 (opcional) |
| F5 | Busca agrupada + hubs | médio | baixo | F2 |
| F6 | Viewer + MCP + statusline | médio | médio | F2 (F4 opcional) |

Ordem sugerida: **F0 → F1 → F2 → F3 → F5 → F6**. F1 e F2 podem correr em paralelo depois
da F0; F4 é opcional, pode entrar a qualquer momento depois de F1 e não bloqueia nada.

---

## 8. Métricas de sucesso

- **Recall@3** do `code:recall` ≥ 80% nos casos-ouro.
- **Blast recall**: nos diffs de gold, `code:blast` cobre ≥ 80% dos arquivos-irmãos que o
  PR real tocou.
- **Frescor**: `code:brief` reflete edição sem `code:skeleton` em < 1 s (repo médio).
- **Eficiência do agente**: reduzir tool calls por tarefa (baseline F0 → pós-F1/F2).
- **Notas (opcional)**: uma nota em `notes/` aparece no brief da âncora correspondente;
  nenhum falso match em âncora não relacionada.
- **Sem regressão**: `pytest tests/mapper -q` verde; determinismo preservado (sem rede/LLM
  no caminho `read`).

---

## 9. Riscos transversais

| Risco | Mitigação |
|---|---|
| Scope creep (virar Trail-Code) | checklist de não-objetivos; manter DB/SQL/audit/redact como diferencial |
| Política de escrita | F4 v1 não cria tarefa `write` (notas são arquivos); `code:note`/`code:check` só na F4b |
| Performance em repo grande | `refresh.mode=off`, `max_file_mb`, reindex só do que mudou |
| Falso positivo em call graph | `confidence` + `--min_confidence`; testes por stack |
| Determinismo | nenhum embedding/LLM no `read`; `--deep`/RAG só opt-in |
| Compatibilidade do catálogo | atualizar `TASKS` + `_load_tasks` + `pack.py` + docs + testes |
| PII/segredos nas notas | `redact` obrigatório; `keep_raw_log=false` |

---

## 10. Definição de pronto (por fase)

- Tarefa registrada em `tasks/*.py` e `pack.py` (`TASKS` + `_load_tasks`).
- `TaskSpec` com `intent`, `required`/`optional` e `handler`.
- Testes em `tests/mapper/` cobrindo sucesso, erro e truncamento.
- `README.md` (seção de tarefas) e `AGENTS.md` atualizados.
- Atalho MCP em `docs/plano-integracao-portable-mcp-mapper.md` quando aplicável.
- `pytest tests/mapper -q` verde.
- Métrica da fase registrada em `metrics.jsonl`/evals.

---

## 11. Apêndice — mapa Trail-Code → `/mapper`

| Trail-Code | Proposta no `/mapper` |
|---|---|
| `trail ask` | `code:recall` + `code:brief --query` |
| `trail callers -d N` | `code:callers --direction in|out --depth N` |
| `trail blast` | `code:blast --base --format markdown` |
| `trail grep` agrupado | `code:search --group symbol --rank coupling` |
| `trail map` hubs/hotspots | `code:skeleton level=map` + bloco hubs |
| `trail skeleton` / `file_api` | `code:outline` (já existe) |
| auto-refresh working tree | F3 (stat + reindex incremental) |
| `.trail/learnings` + `trail check` | F4 v1: Markdown + `touches` no brief; `trail check` só na F4b |
| `trail viz` | `graph:viz --export` |
| `trail init` hooks/statusline | F6 (`mapper hooks statusline`, follow-up) |
| MCP `trail_*` | atalhos `map_*` (já existe o padrão; adicionar os novos) |
| SWE-bench/bench | F0 (evals + métricas) |
