# Datasheet: pixely dataset v6 (detalhado)

## Motivação
Base de pixel art com mais detalhe (altura ≥32/48, paletas mais ricas) para o gerador e o crítico do pixely.
Coleta bruta em `~/Downloads/pixel-art-training/`; build: `python3 -I build_v6.py`.

## Composição

**165.031 itens** em **12.076 grupos**. Split 90/5/5:
treino 149.568 · validação 7.617 · teste 7.846.

| bloco | meta | no v6 | nota |
|---|---|---|---|
| A multi-dir (critério `pares_v5.py`) | 1.500 | **1.266** | grupos com ≥1 coluna (mesmo `quadro`) em 2+ das 4 dirs; **5.469** colunas |
| B personagens avulsos (alto+médio) | 15.000 | **137.647** | meta ok |
| C cenários (alto+médio) | 5.000 | **3.514** | abaixo da meta |
| D props (alto+médio) | 5.000 | **5.833** | meta ok |

### Detalhe
| detalhe | itens |
|---|---|
| alto | 63.540 |
| medio | 101.491 |
| baixo | 0 |

### Sintético
**0 itens.** W08 só na coleta bruta até aprovação do pipeline.

### Vista
Preenchida a partir de `dir` no `extra` quando existe. Vazia em vista única (documentado).

### Fontes novas relevantes
- `v6_eliza_compose`: 900 personagens compostos (ElizaWy/LPC @ `386731c`, OGA-BY-3.0)
- `v6_lpc_compose`: 600 personagens compostos (Universal LPC / `pares_lpc.py` + `CREDITS.csv`)
- Wesnoth 1.16 multi-dir reparseado e agrupado por unidade (`folha` compartilhada)

## Coleta e build
1. Workers W01–W10 em `~/Downloads/pixel-art-training/`.
2. `build_v6.py` (pós-reavaliação PR #45):
   - v5 `detalhe≥medio` + seed hashes do v5 `baixo`;
   - W05 / W04 Wesnoth / Eliza compose / LPC compose / sheets fatiáveis / Mana / Solarus / Commons;
   - rejeita sintético, `Other (Free/Open)`, `GPL-compatible` sem SPDX, mapas pretos, folhas/atlas, `detalhe=baixo`;
   - contagem A = critério de coluna do `gerador/pares_v5.py`.
3. `atribuicoes.py data_v6` · amostra `amostras/detalhe_alto_200.png`.

## Limitações
- Bloco A ainda ~234 abaixo de 1.500.
- Wesnoth multi-dir: a maior parte das unidades só tem diagonais (ne/se) — fora das 4 dirs do gerador.
- Cenários (C) abaixo de 5.000; Wesnoth ainda dominante no volume.

## Licenças
Ver `ATRIBUICOES.md`. Autoria preenchida; sem `Other (Free/Open)`.
