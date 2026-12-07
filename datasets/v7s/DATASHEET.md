# Datasheet: pixely dataset v7s (sintético 3D — Fase 2: 8 direções, normal maps e paleta rica)

## Motivação
Evolução do [v6s](../v6s/DATASHEET.md) para destravar a Fase 2 do gerador (96–128 px, 5/8 direções e pipeline modular em [2026-12-05-sprites-modulares-pixely.md](../../docs/propostas/2026-12-05-sprites-modulares-pixely.md)):
1. **8 direções completas** (`s`, `sl`, `l`, `nl`, `n`, `no`, `o`, `so`) — o `v6s` tinha 0 diagonais.
2. **Normal map OpenGL (`_n.png`)** em 100% dos sprites (validado por `pixely checar --normal-map`, com inversão do canal R nas direções espelhadas `so`/`o`/`no`).
3. **Paleta adaptativa rica:** modelos texturizados (`oga_*`) renderizados em 36–84 cores (p10/p50/p90 de **38/56/75**), aproximando os detalhados reais (p50/p90 de 33/94), enquanto low-poly fica em 24–44 cores para evitar `rgb_float`.
4. **Foco sem dominância de low-poly chapado:** catálogo focado ([catalogo_v7s_foco.json](../../treino/pixely/sintese3d/catalogo_v7s_foco.json), 247 entradas) priorizando detalhados OGA, pares modulares (`base`/`equipado`, `base`/`peasant`/`ranger`, `leve`/`medio`/`pesado`) e animais/quadrúpedes.

## Composição
**36.872 sprites** em **66 grupos** (`split=treino`, `sintetico=1`, `origem_sintetica=render3d`, `versao=v7s`, `fonte=v7_render3d`). 65 grupos têm `h ≥ 96`. **36.872 normal maps** (`100%`).

- **Direções (equilibradas):** `s` 4.507 · `sl` 4.570 · `l` 4.652 · `nl` 4.494 · `n` 4.397 · `no` 4.667 · `o` 4.770 · `so` 4.815.
- **Origens:** `oga` 13.441 (36,5%) · `kenney` 8.812 · `kaykit` 7.231 · `qt` 6.819 · `khronos` 569.
- **Categorias:** `personagem` 21.795 · `animal` 12.422 · `npc_monstro` 2.655.
- **Modos:** `chibi` 19.819 · `estilizado` 9.553 · `realista` 7.500.
- **Detalhe:** `alto` 32.440 (88,0%) · `medio` 4.244 · `baixo` 188.
- **Resolução:** `alta` 24.564 (66,6%) · `media` 12.091 · `baixa` 217.
- **Paleta (`n_cores`):** geral p10/p50/p90/max = **25/38/67/84** (no `v6s`: 21/24/30/36); nos OGA detalhados = **38/56/75/84**.
- **Grupos com variantes modulares (`variante=` em `extra`, 9 grupos):** `kaykit_{barbarian,knight,mage,rogue,rogue_hooded}` (`base` vs `equipado`), `oga_modular_{female,male}` (`leve`/`medio`/`pesado`) e `qt_universal_{female,male}` (`base`/`peasant`/`ranger`).

## Pares gerados (`pares_v5.py --dirs 8`)
| arquivo (`treino/runs_gerador/dados/`) | lado | personagens-animações | quadros | diagonais | colunas 2+ dirs |
|---|---:|---:|---:|---:|---:|
| `v7s_pares_64_d8.npz` | 64 | 271 | 11.794 | 5.991 | 1.741 |
| `v7s_pares_96_d8.npz` | 96 | 557 | 24.445 | 12.298 | 3.632 |
| `v7s_pares_128_d8.npz` | 128 | 734 | 36.523 | 18.316 | 5.102 |

## Licenças
`treino/scripts/checar_licencas.py datasets/v7s`: **36.872 itens conferidos, 0 fora da regra**. CC0-1.0 30.537 · CC-BY-3.0 4.433 · CC-BY-SA-3.0 1.333 · CC0 + CC-BY-4.0 569. Atribuições em [ATRIBUICOES.md](ATRIBUICOES.md).
