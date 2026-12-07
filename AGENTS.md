# Instruções para agentes

Este repositório distribui a skill **pixel-artist** (pixel art para jogos), o binário **pixely** (MCP com o crítico,
o revisor e o gerador, em Go, com os modelos embutidos) e o que sustenta os dois: treino dos modelos, datasets e
experimentos.

**Recebeu o link para instalar?** Siga a seção [Instalar do README](README.md#instalar): ela tem um prompt pronto e
os comandos manuais (plugin pelo marketplace, binário com SHA256 conferido, MCP). Não altere arquivos do repositório
para instalar. Para conferir a instalação: o `SKILL.md` instalado começa com `name: "pixel-artist"`, `pixely versao`
mostra `"modelos_embutidos": true` e a sessão lista as ferramentas `revisar_sprite`, `checar_sprite`,
`normalizar_sprite`, `gerar_direcao`, `proximo_quadro` e `licencas`.

## Estrutura

| caminho | conteúdo |
|---|---|
| `.claude-plugin/marketplace.json` | catálogo do marketplace (1 plugin) |
| `plugins/pixel-artist/` | plugin: `plugin.json`, `.mcp.json` (MCP `pixely`), `hooks/hooks.json`, `skills/pixel-artist/SKILL.md` e `tools/` (análise em Python) |
| `cmd/pixely/`, `internal/` | binário `pixely`: `mcp`, `engine` (`ort`, `imagem`, `revisor`, `checar`, `normalizar`, `gerador`), `models`, `cache`. Arquitetura: [docs/desenvolvimento/binario.md](docs/desenvolvimento/binario.md) |
| `internal/testdata/goldens/` | saídas da antiga inferência Python, para provar paridade do Go (versionado) |
| `treino/` | pacote Python `pixely`: treino do crítico e do gerador, montagem dos datasets e export para ONNX ([treino/README.md](treino/README.md)) |
| `datasets/v1..v7/`, `v6s/`, `v7s/`, `v7_critico/` | DATASHEET, FONTES, ATRIBUICOES, metadados e `MANIFESTO.json`; imagens nas Releases `dataset-vN` |
| `experiments/` | `cavaleiro/`, `lotes/`, `replicacao/` (raposa, ruivo), `avaliacao/` (gosto, votos), `agentes/` (skillopt, inkling), `ia_sintetico/`, `sintese3d_desempenho/` |
| `docs/` | `desenvolvimento/` (binário, compilar, release), `resultados/`, `propostas/` (índice com status), `handoffs/`, `notas/` |
| `.github/` | CI de PR (com job `plano`), release por tag `v*`, gitleaks, CodeQL, Dependabot |

Releases: `vX.Y.Z` (binário e zip da skill), `pixely-v0.x` (modelos: o pacote ONNX fica em `pixely-v0.8`),
`dataset-vN` (imagens dos datasets) e `pesos-historicos` (checkpoints `.pt`).

## Regras

- A skill só muda com aprovação explícita do dono (seção 9 do `SKILL.md`). Propostas vão para `docs/propostas/`, e o
  índice com o status fica em [docs/propostas/README.md](docs/propostas/README.md). Ao mudar o `SKILL.md`, aumente a
  `version` do `plugin.json` (o CI confere).
- Commits sem linha de coautoria.
- Datasets: só licenças da política ([CONTRIBUTING.md](CONTRIBUTING.md#datasets)); mantenha `licenca`, `autoria` e
  `url` em cada item e regenere `ATRIBUICOES.md` (`python -m pixely.dataset.atribuicoes datasets/vN`). Itens LPC,
  Wesnoth, CDDA e Tuxemon exigem atribuição e CC-BY-SA/GPL.
- Modelos novos: exporte com `python -m pixely.exportar`, publique o pacote e atualize `internal/models/MANIFESTO`
  ([docs/desenvolvimento/release.md](docs/desenvolvimento/release.md)). A paridade do binário com os goldens é
  conferida no CI.

## Grafo (graphify) e vault Obsidian: consulta e atualização obrigatórias

O repositório tem dois mapas de conhecimento, ambos **obrigatórios** para qualquer agente que trabalhe aqui:

- **graphify** (`graphify-out/`): grafo de código e docs (`graph.json`, `GRAPH_REPORT.md`, `graph.html`). O que entra é controlado por `.graphifyignore` (imagens de dataset e `ATRIBUICOES.md` ficam fora).
- **Vault Obsidian**: a raiz do repositório é o vault (config em `.obsidian/`; datasets, `raw*/` e `runs*/` são ignorados). A exportação do grafo fica em `graphify-out/obsidian/`, navegável no mesmo vault. Notas novas vão para `docs/notas/`.

**Antes** de responder perguntas sobre o projeto ou começar uma tarefa:

1. Ler `graphify-out/GRAPH_REPORT.md` e consultar o grafo: `graphify query "<pergunta>"`, `graphify explain "<nó>"`, `graphify path "A" "B"`. Só depois recorrer a grep/leitura de arquivos.
2. Se `graphify-out/graph.json` não existir (clone novo), gerar com `/graphify . --obsidian` antes de seguir.
3. Consultar no vault as notas ligadas ao tema (backlinks de `docs/propostas/`, `docs/handoffs/`, `docs/notas/`).

**Depois** de qualquer mudança, antes de encerrar a tarefa ou commitar:

1. Código alterado: `graphify update .` (sem LLM).
2. Docs (`.md`) alterados ou criados: `/graphify . --update --obsidian` (reextrai só o que mudou e regenera o vault em `graphify-out/obsidian/`).
3. Decisão, achado ou handoff relevante: registrar como nota em `docs/notas/` (ou `docs/handoffs/`, `docs/propostas/`) com links Markdown relativos para os arquivos citados, para que entre no vault e no próximo `--update` do grafo.
4. Pasta nova que não deve entrar no grafo/vault: incluir em `.graphifyignore` e em `userIgnoreFilters` de `.obsidian/app.json`.

`graphify-out/` é local (está no `.gitignore`); `.obsidian/app.json`, `.obsidian/core-plugins.json` e `.graphifyignore` são versionados.
