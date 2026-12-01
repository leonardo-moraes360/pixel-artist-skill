# Fontes do pixely v6: detalhado (personagens e cenários)

Política de licenças: a do v4/v5 sem mudança. Regra anti-IA: commit/upload fixado antes de 2023-01-01.
Sintético próprio (`sintetico=1`, `origem_sintetica=render3d`) só no treino; teste/validação só reais.

Coleta bruta: `~/Downloads/pixel-art-training/` (10 workers). Build: `build_v6.py` → **126.560** itens
(`summary.json`). Progresso da coleta: `PROGRESSO.md` na pasta de downloads.

## Baseline herdada do v5

Ver `~/Downloads/pixel-art-training/BASELINE_V5.md` e `w10/BLOCOS.md`. Resumo: 51.326 `detalhe=alto`; bloco A com
~477–631 personagens multi-direção (meta 1.500 ainda aberta). Hardlinks do alto v5 em `w10/from_v5/alto/` (49.259).

## Fontes novas (coleta bruta — ainda não no `metadata.csv` do v6)

| fonte | origem @ commit | licença | o que entrou (bruto) | worker |
|---|---|---|---|---|
| solarus-free-resource-pack e afins | solarus-games/* / diarandor / oceans-heart / Fairyolica / trillium / nrfh (lista free) | CC-BY-SA 3/4 | ~1.754 PNG | W01 |
| ElizaWy/LPC | `386731c` (2022-12) | OGA-BY-3.0 | 46.792 | W02 |
| Universal LPC generator | `afa4d196` (2022-12) | por CSV (OGA-BY/CC/GPL) | ~15k (também W09) | W02/W09 |
| LiberatedPixelCup | `f61104a` (2018) | CC-BY-SA-3.0; GPL-3 | 8.365 | W02 |
| Valyria Tear / Project Cordon / Superpowers 2D | commits pré-2023 | LICENSES / CC0 | ~2.1k | W02 |
| unknown-horizons | `1e5973b` / `c2f4d607` | CC-BY-SA-3.0 | ~10k (dup W06/W09) | W06/W09 |
| Mana/TMW GitLab extras | tmwa-legacy, tmw-art, tmw2-art, fwo, evolved… | GPL / por arquivo | ~10k | W06 |
| lix | `0616acab` | CC0 | 1.335 | W06 |
| openclonk planet | `8a22e1f` | CC-BY-3.0 | 973 | W06 |
| CDDA tilesets (filtrado) | I-am-Erk/CDDA-Tilesets `d44b6539` | CC-BY-SA-3.0/4.0 | MShockXotto+, NeoDays, Retrodays, HitButton_iso, Mushroom-Dream | W09 |
| OpenTTD NewGRF (iron-horse, firs, road-hog) | andythenorth/* | GPL-2.0 | ~2.6k | W09 |
| mineclonia / voxelibre / technic | commits pré-2023 | GPL/CC-BY-SA/LGPL | ~5k | W09 |
| wesnoth core 1.16.6 + addons upload&lt;2023 | tag 2022-09-04 / servidor add-ons | GPL-2.0-or-later | 47.719 detalhados (9.607 multi-dir); overlap alto com v5 | W04 |
| commons (ampliação) | RPG_icons_7Soul1 + Lincity + Wesnoth cats | CC0 / GPL-2.0 / CC-BY-4.0 | **267** novos (619 já no v5) | W07 |
| contentdb (ampliação v6) | content.luanti.org, media_license ok, pré-2023 | CC0/CC-BY/GPL/MIT/… | **83.910** PNG / 472 packs (455 raw_v4 + 17 novos = 755 PNG); ASSISTED marcado | W03 |

## Fontes tentadas e não usadas / quarentena

Os vetos do v4/v5 continuam (itch.io crawler, OGA crawler, Pixabay, Vecteezy, pixelrepo, freepixel, magnific,
otomusu, datasets sintéticos de HF, Spriters Resource, etc.).

| fonte | motivo | worker |
|---|---|---|
| zsdx / zsxd / roth / ALTTP packs | fan art / marca Nintendo | W01/W09 |
| children-of-solarus | já no raw_v5 | W01 |
| Urbansquall (Fairyolica) | sem SPDX/licença nomeada | W01 |
| UndeadPeople* | sem LICENSE nomeada (~85k PNG tentadores) | W09 |
| CDDA Altica, BrownLikeBears, HollowMoon, IsoMSX+, Larwick_Overmap, SurveyorsMap, Ultica_iso | sem licença nomeada na raiz → `_quarentena_cdda/` | W09 |
| FreeCol | AA / pré-render (avaliado, fora) | W06 |
| Widelands, Pioneer, CorsixTH | pintado / 3D / assets proprietários | W06 |
| OpenDungeons / freedroid / flare (como personagem 3D) | render 3D | W02 |
| OpenRA map previews / HyperRogue sem PNG útil | fora de escopo | W09 |
| Codeberg search | 429 / 404 | W06 |
| categorias Commons inventadas / renomeadas | 404 ou vazias na sonda | W07 |
| raw_extra wes_* com HEAD ≥2023 | shallow sem SHA pré-2023 verificável (W04); alguns resgatados no W10 via commit fixo | W04/W10 |

## Sobreposições a deduplicar no build

Unknown Horizons; Solarus free-resource + sample-quest; Universal LPC `afa4d196`; Hedgewars (também **revisão visual**:
o v5 já suspeitava de arte renderizada).

## Bloco A (W05) — leitura correta da meta

12.807 “personagens” no contador bruto; **11.452 são camadas LPC**. Corpos de jogo multi-dir: ~1.114; com detalhe alto: **~660–723**. Gap estilo-alvo ≈ **840** → depende de sintético (W08) e/ou `PEDIDOS_PERMISSAO.md`.

## Sintético (W08 — concluído na coleta)

| | |
|---|---:|
| Personagens 4-dir | 138 |
| PNG (rest/idle/walk) | 552 / 752 / 752 |
| Modelos 3D CC0 | 155 |
| Fração do gap ~840 | ~16,4% |

`sintetico=1`, `origem_sintetica=render3d`. **Kenney fora** (`noai` / TDMRep). Quaternius QAL fora (só packs ainda CC0). Fração alvo no treino ≤ 30%; teste/validação só reais.
