# Fontes do pixely v6: detalhado (personagens e cenários)

Política de licenças: a do v4/v5 sem mudança. Regra anti-IA: commit/upload fixado antes de 2023-01-01.

**Sintético:** fora do `metadata.csv` até o dono aprovar o pipeline.

Build: `treino/pixely/dataset/build_v6.py` → **164.892** itens (`summary.json`). Coleta: `~/Downloads/pixel-art-training/`.

## Bloco A (critério `pares_v5.py`, h≥48)

Chave `(grupo, anim, folha)` com ≥1 coluna (`quadro`) em 2+ das dirs
`costas|esquerda|frente|direita`, cada quadro com **altura ≥ 48**.

| | |
|---|---:|
| chaves h≥48 com 2+ dirs | **1.266** |
| colunas 2+ dirs | **5.469** |
| meta sem compose LPC | **681** |
| meta alvo | 1.500 |

`v6_eliza_compose` / `v6_lpc_compose` ficam no dataset (treino do gerador) mas **não contam**
para a meta (silhuetas tipicamente 43–47; sem upscale). Gap da meta ≈ 819.

Principais contribuições novas: compose Eliza/LPC (treino) e Stendhal/Mana já no v5.

## Diagnóstico Wesnoth 1.16 (W04)

Manifesto: **47.719** PNG · `bloco_candidato=A`: **9.607** · `multi_dir_unit`: 8.842.

Funil do build:

| etapa | n |
|---|---:|
| manifesto | 47.719 |
| não-A | 38.112 |
| candidatos A | 9.607 |
| licença `GPL-compatible (add-ons.wesnoth.org)` (sem SPDX) | 6.072 |
| sem direção parseável no nome | 42 |
| parse OK (dir no stem) | 3.493 |
| aceitos após dedup/filtros | **1.814** |

Agrupamento: um `grupo`/`folha` por unidade (`human-loyalists/spearman`, `human-loyalists/lancer`, …);
`extra` com `anim`/`dir`/`quadro` compartilhados entre arquivos da unidade.

Por que quase não sobe o bloco A: a maior parte das unidades Wesnoth só publica diagonais
(`ne`/`se`/…) ou um subconjunto que, após mapear às 4 dirs do gerador, não forma coluna com 2+
dirs. Espelhar E/W a partir de um lado único seria uma opção (não feita nesta rodada).

## ElizaWy / Universal — composição

| fonte | commit / base | n personagens | frames | licença |
|---|---|---:|---:|---|
| `v6_eliza_compose` | ElizaWy/LPC `386731c` | 900 | 31.841 | OGA-BY-3.0 (Credits.txt) |
| `v6_lpc_compose` | `raw_v3/lpc` + `CREDITS.csv` (como `pares_lpc.py`) | 600 | 5.673 | união das camadas |

Eliza: corpo + cabeça + roupa + cabelo, anim `Walk`/`Run`, folha 4×N (64px), um grupo por personagem.
Universal: mesma lógica de `gerador/pares_lpc.py` (humano e cabeça animal, recolor).

## Outras ingestões

| fonte | itens (ordem de grandeza) | notas |
|---|---:|---|
| v5 medio+alto | 122.978 | baseline; 6 `Other` do ContentDB excluídos |
| W05 multi-dir | ~1.2k | sem `lpc_makrohn` |
| W06 Mana | ~600 | mapas pretos opacos rejeitados (`rej_mapa_preto`) |
| W01 Solarus subset | ~271 | sem trillium / frp / sample-quest |
| W07 Commons | 13 | autoria preenchida |
| sheets LPC fatiáveis | ~640 | só células; folhas inteiras rejeitadas |

## Exclusões com commit pré-2023

| fonte | commit | status |
|---|---|---|
| solarus-free-resource-pack | `adcc5ea1a1f2` (2022-09-11) | fora (overlap) |
| solarus-sample-quest | `f80552653d94` (2021-04-06) | fora (overlap) |
| trillium-gitlab | `baa28f2178ed` (2022-11-30) | fora (revisão) |
| trillium GitHub | `bb01f2403a88` (2020-10-06) | sem LICENSE no commit |

## Coluna `vista`

De `dir` no `extra`. Vazia se vista única / sem direção.
