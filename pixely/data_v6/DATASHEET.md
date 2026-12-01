# Datasheet: pixely dataset v6 (detalhado)

## Motivação
Base de pixel art com mais detalhe (altura ≥32/48, paletas mais ricas) para o gerador e o crítico do pixely.
Coleta bruta em `~/Downloads/pixel-art-training/`; build: `python3 -I build_v6.py`.

## Composição

**126.560 itens** em **11.822 grupos**. Split por grupo 90/5/5 (sintético só treino):
treino 114.998 · validação 5.394 · teste 6.168.

| bloco | meta | no v6 | nota |
|---|---|---|---|
| A multi-dir detalhe alto (personagens) | 1.500 | **720** | frames alto com `anim`+`dir`: 5.721; gap residual ~780 |
| B personagens avulsos (alto+médio) | 15.000 | **93.036** | meta de volume ok |
| C cenários (alto+médio) | 5.000 | **3.618** | abaixo da meta |
| D props (alto+médio) | 5.000 | **5.819** | meta ok |

### Detalhe
| detalhe | itens |
|---|---|
| alto | 54.138 |
| medio | 72.113 |
| baixo | 309 |

### Sintético
1.668 itens (`sintetico=1`, `origem_sintetica=render3d`) — **1,32%** do dataset (≤30% no treino).
Só no split treino. Origem: W08 (Quaternius CC0 / KayKit / etc.).

### Fontes (top)
wesnoth_addons 66.993 · lpc_v3 13.019 · oga 12.732 · stendhal 7.106 · wesnoth 6.284 · contentdb 6.052 ·
cdda_v3 2.276 · opengfx 1.844 · v6_w08 1.668 · mana_* / crawl / Solarus / Commons novos (`v6_*`).

## Coleta e build
1. Workers W01–W10 em `~/Downloads/pixel-art-training/` (política v5 + anti-IA pré-2023).
2. `build_v6.py`: importa v5 com `detalhe≥medio`, acrescenta W08/W01/W07/W05 (sem LPC makrohn),
   `pixel_estrito`, dedup SHA1+dHash contra o pool, colunas novas, split 90/5/5.
3. `atribuicoes.py data_v6` · amostra `amostras/detalhe_alto_200.png`.

## Limitações
- Bloco A estilo-alvo (personagens únicos detalhados multi-dir) ainda abaixo de 1.500.
- Cenários detalhados (C) abaixo de 5.000.
- Grande overlap potencial Wesnoth/ContentDB com v5 (dedup removeu ~10k na ingestão nova).
- Hedgewars e packs 3D-render continuam sob revisão visual se reintroduzidos.

## Licenças
Ver `ATRIBUICOES.md` e colunas `licenca`, `autoria`, `url`, `permissao`.
