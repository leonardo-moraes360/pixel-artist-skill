# Fontes do pixely v6: detalhado (personagens e cenários)

Política de licenças: a do v4/v5 sem mudança. Regra anti-IA: commit/upload fixado antes de 2023-01-01.

**Sintético:** removido desta revisão do v6. O W08 existe na coleta bruta, mas não entra no
`metadata.csv` até o dono aprovar o pipeline (pixelização real, um grupo por personagem,
`extra` no formato `anim/dir/quadro/folha`, `vista` correta, proveniência pré-2023 ou autor
estabelecido).

Coleta bruta: `~/Downloads/pixel-art-training/` (10 workers). Build: `build_v6.py` → **127.455** itens
(`summary.json`). Progresso da coleta: `PROGRESSO.md` na pasta de downloads.

## Baseline herdada do v5

Ver `~/Downloads/pixel-art-training/BASELINE_V5.md` e `w10/BLOCOS.md`. Resumo: 51.326 `detalhe=alto`;
bloco A com ~477–631 personagens multi-direção (meta 1.500 ainda aberta). Hardlinks do alto v5 em
`w10/from_v5/alto/` (49.259). O build importa só v5 `detalhe≥medio` e usa o v5 `baixo` só como
seed de hashes (SHA1+dHash) para deduplicar itens novos.

## O que entrou no `metadata.csv` (build pós-revisão)

| fonte / ingest | origem @ commit | licença | itens aprox. | notas |
|---|---|---|---:|---|
| v5 medio+alto | data_v5 | herdada | 122.978 | baseline; sem sintético |
| W05 multi-dir | manifests W05 (sem `lpc_makrohn`) | por item | 1.207 | bloco A |
| W04 Wesnoth 1.16 multi-dir | tag/core 2022-09 + addons upload&lt;2023 | GPL-2.0-or-later | 1.204 | só com `dir` parseável |
| W02 ElizaWy sheets | ElizaWy/LPC `386731c` (2022-12) | OGA-BY-3.0 | 23 frames | fatias com `anim/dir/quadro/folha` |
| W02 Universal/LPC sheets | Universal LPC `afa4d196` (2022-12) | por CSV | 640 frames | idem |
| W06 Mana/TMW | mana-* / tmw* pré-2023 | GPL / por arquivo | 1.103 | |
| W01 Solarus (subset) | oceans-heart, diarandor, Fairyolica, nrfh, quest-editor… | CC-BY-SA 3/4 | 287 | **sem** trillium / free-resource-pack / sample-quest |
| W07 Commons | RPG_icons_7Soul1 + Lincity + Wesnoth | CC0 / GPL / CC-BY | 13 | autoria preenchida |

Dedup no build: `dup_exata` 9.631 · `dup_dhash` 1.957 (inclui contra v5 baixo). Rejeições de
folha/atlas/texto/fragmento/licença/`Other (Free/Open)` aplicadas aos itens novos.

## Coletado mas fora desta revisão do build

| fonte | commit pré-2023 | motivo de ficar fora |
|---|---|---|
| solarus-free-resource-pack | `adcc5ea1a1f2` (2022-09-11) | overlap forte com sample-quest / oceans-heart; fora até revisão de overlap |
| solarus-sample-quest | `f80552653d94` (2021-04-06) | idem |
| trillium-gitlab | `baa28f2178ed` (2022-11-30) | commit ok; fora nesta revisão (revisão visual / overlap com oceans-heart) |
| trillium (GitHub) | `bb01f2403a88` (2020-10-06) | sem LICENSE no commit; substituído pelo gitlab na coleta |
| W08 sintético | — | pipeline sem aprovação do dono; formato incompatível com `pares_v5.py` |
| ContentDB bruto W03 (~84k) | releases pré-2023 | só o subset já no v5 + filtros; restante ainda não fatiado/dedupado no build |
| ElizaWy/LPC PNGs crus (não-folha) | `386731c` | só sheets fatiáveis no formato A; resto é camada/atlas |
| unknown-horizons, lix, openclonk, hedgwars | commits pré-2023 | overlap / revisão visual (3D/pintado) |
| CDDA quarentena | — | sem licença nomeada na raiz |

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
| Vuena / kayquer / placebound / probe legacy (W08) | repos 2026 / Mixamo / proveniência duvidosa | W08 |
| Kenney / Quaternius QAL | `noai` / TDMRep | W08 |

## Bloco A (critério `pares_v5.py`)

Personagens = chaves `(grupo, anim, folha)` com **2+ direções** e altura ≥ 48.

| | |
|---|---:|
| frames h≥48 com `dir` | 8.875 |
| chaves | 2.039 |
| personagens 2+ dirs | **689** |
| meta | 1.500 |
| gap | ~811 |

Sem sintético nesta revisão. Próximo ganho: fatiar mais sheets LPC/Eliza, reavaliar trillium-gitlab /
solarus-frp com commits acima, ou sintético aprovado no formato certo.

## Coluna `vista`

Preenchida quando há `dir` no `extra` (frente / costas / lado / tres_quartos). Fica **vazia** em
sprites de vista única (`dir=unica` ou sem direção no path) — a maioria do v5 e de props/cenas.
Não inventamos vista.
