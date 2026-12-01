# Datasheet: pixely dataset v6 (detalhado)

## Motivação
Base de pixel art com mais detalhe (altura ≥32/48, paletas mais ricas) para o gerador e o crítico do pixely.
Coleta bruta em `~/Downloads/pixel-art-training/`; build: `cd treino && python -m pixely.dataset.build_v6`.

## Composição

**164.892 itens** · split 90/5/5 (treino 149.391 · validação 7.662 · teste 7.839).

### Bloco A (critério do handoff / `pares_v5.py`)

Conta só chaves `(grupo, anim, folha)` com **≥1 coluna** (`quadro`) coberta por 2+ das dirs
`costas|esquerda|frente|direita`, e cada quadro usado com **altura ≥ 48**.

| | n | nota |
|---|---:|---|
| chaves h≥48 com 2+ dirs | **1.266** | inclui compose LPC |
| colunas 2+ dirs | **5.469** | |
| **meta (sem compose LPC)** | **681** | `v6_eliza_compose` e `v6_lpc_compose` ficam no dataset para treino do gerador, mas **não contam** para a meta 1.500 (silhuetas tipicamente 43–47 px; sem upscale) |
| meta alvo | 1.500 | gap ~819 |

### Outros blocos
| bloco | meta | no v6 |
|---|---|---|
| B personagens avulsos (alto+médio) | 15.000 | **137.508** |
| C cenários (alto+médio) | 5.000 | **3.514** |
| D props (alto+médio) | 5.000 | **5.833** |

### Detalhe / sintético
alto 63.437 · medio 101.455 · baixo 0 · sintético **0**.

## Coleta e build
1. Workers W01–W10 em `~/Downloads/pixel-art-training/`.
2. `build_v6.py`: v5 medio+alto; W05; W04 Wesnoth agrupado; Eliza/LPC compose; sheets fatiáveis;
   Mana/Solarus/Commons; rejeita `Other`, mapas pretos, folhas/grades (`rej_grade`), `detalhe=baixo`.
3. `python -m pixely.dataset.atribuicoes ../datasets/v6` (créditos por fonte/`v6_*`).

## Limitações
- Meta A (681) ainda longe de 1.500 sem sintético aprovado / permissões / fontes ≥48 px.
- Compose LPC permanece no dataset (treino), excluído da meta.
- Wesnoth: muitas unidades só com diagonais; addons `GPL-compatible` sem SPDX fora.

## Licenças
Ver `ATRIBUICOES.md`. Autoria dos compostos Eliza lista os nomes dos `Credits.txt` das camadas.
