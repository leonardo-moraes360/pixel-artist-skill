# Datasheet: pixely dataset v7_critico (base unificada para o crítico v0.6)

Unificação de [datasets/v7](../v7/DATASHEET.md) (base prioritária, 165.429 itens detalhados) + [datasets/v5](../v5/DATASHEET.md) (cobertura completa de `cenario`, `tile`, `prop`, `efeito`, `ui`, `animal` e `opaco`), construída por [build_critico_v06.py](../../treino/pixely/dataset/build_critico_v06.py). Sem dados sintéticos e sem imagens geradas por IA (`sintetico=0`).

## Motivação
1. **Cobertura completa de categorias e opacos:** o `v6`/`v7` foca personagens detalhados e deixou de fora parte dos tiles, props, efeitos, UI e cenas do `v5` (3.890 cenas opacas no `v7_critico` contra 678 no `v4`).
2. **Escala nativa de 4 níveis de `modo`:** padroniza o rótulo `modo` na escala oficial da skill (`chibi`, `estilizado`, `realista`, `hiper_realista`), corrigindo inconsistências históricas de fonte para o retreinamento do crítico `v0.6` (`treino/pixely/critico/train.py`).

## Composição
**307.819 itens** em **27.879 grupos** (165.429 do `v7` + 142.390 exclusivos do `v5`, após deduplicação exata por MD5 que descartou 122.978 duplicatas).

- **Splits (por grupo, 0 vazamento):** `treino` 267.140 · `validacao` 18.804 · `teste` 21.875 (`split_alinhado_por_grupo`: 14.768).
- **Modos (4 níveis):** `realista` 133.973 · `estilizado` 128.305 · `chibi` 39.799 · `hiper_realista` 5.742.
- **Categorias:** `personagem` 98.770 · `prop` 66.966 · `tile` 64.848 · `antropomorfico` 33.497 · `npc_monstro` 24.154 · `animal` 9.079 · `cenario` 4.068 · `ui` 3.854 · `efeito` 2.457 · `retrato` 126.
- **Tipo / opacidade:** `sprite` 236.121 · `tile` 67.808 · `cena` 3.890 (`opaco=1`: 74.859).
- **Detalhe:** `baixo` 142.035 · `medio` 101.976 · `alto` 63.808.

Resumo estruturado em [summary.json](summary.json) e detalhes de construção na nota [2026-12-05-complemento-datasets-v7-v7s-ia.md](../../docs/notas/2026-12-05-complemento-datasets-v7-v7s-ia.md).

## Licenças
`treino/scripts/checar_licencas.py datasets/v7_critico`: **307.819 itens conferidos, 0 fora da regra**. Cada item mantém `licenca`, `autoria` e `url` da fonte original; atribuições em [ATRIBUICOES.md](ATRIBUICOES.md). Nenhum NC ou ND, nenhum sintético e nada gerado por IA.
