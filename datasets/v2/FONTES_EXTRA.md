# Fontes extras do pixely v2: relatório de coleta (2026-11-29)

Gerado pelo fork de coleta. Download: `./fetch_sources_extra.sh raw_extra` (commits fixos). Geradores: `fontes_extra.py`.
Contagem/teste: `python3 -I fontes_extra.py raw_extra <saida> --contra data_v2` (escala nativa, crop, filtro 8–256 px,
dedup exato + dHash, inclusive contra o `data_v2` construído no momento: 8.109 sprites).

## Resultado (depois de filtro e dedup contra o data_v2)

**14.873 sprites novos, 1.814 grupos.** Descartes: 125 por tamanho, 1.417 duplicatas exatas, 750 quase-duplicatas (dHash).

| fonte | personagem | npc_monstro | antropomorfico | animal | prop | total |
|---|---|---|---|---|---|---|
| wesnoth_addons | 6.769 | 2.991 | 1.927 | 851 | 95 | 12.633 |
| crawl_main | 4 | 846 | 109 | 96 | 0 | 1.055 |
| cdda_extra | 76 | 812 | 25 | 272 | 0 | 1.185 |
| **total** | 6.849 | 4.649 | 2.061 | 1.219 | 95 | 14.873 |

| fonte | baixa ≤32 | media ≤64 | alta >64 |
|---|---|---|---|
| wesnoth_addons | 575 | 9.340 | 2.718 |
| crawl_main | 1.024 | 31 | 0 |
| cdda_extra | 902 | 233 | 50 |
| **total** | 2.501 | 9.604 | 2.768 (18,6%) |

Modo (rótulo fraco): realista 12.748, hiper_realista 1.923 (Wesnoth, regra do build: altura >64 e ≥48 cores), chibi 166 (BrownLikeBears).

Animal + antropomórfico = 3.280 (22%). `personagem` domina (46%): use `CAPS` no build para equilibrar.

## Fontes aceitas

### Add-ons do Battle for Wesnoth (`wesnoth_addons_items`)
Política oficial do servidor de add-ons (`src/server/campaignd/server.cpp`, `default_license_notice`, no commit já pinado
1f8b69bd do wesnoth/wesnoth): *todo conteúdo de add-on deve ser GPL v2 ou posterior, exceto gráficos/áudio marcados
explicitamente como Creative Commons* (em `ART_LICENSE` ou `<arquivo>.license`). Além disso, **cada repositório abaixo tem
arquivo de licença próprio**, verificado:

| pasta | repositório @ commit | licença (arquivo) |
|---|---|---|
| wes_war_of_legends | knyghtmare/War_of_Legends @ 9ef02e80dd2820a0210426b475a43ab88462dce2 | GPL-2.0 (COPYING.txt) |
| wes_loti | Dugy/Legend_of_the_Invincibles @ eec6b77233fb0e51826e5f255be9a45f94fcae4f | GPL-3.0 (LICENSE) |
| wes_archaic_era | doofus-01/wesnoth-Archaic_Era @ 726a3bbd353730fd1f59749085dc556e5a024db6 | units: CC BY-SA 4.0 (ART_LICENSE); derivados GPL-2.0 |
| wes_flight_freedom | cooljeanius/Flight_Freedom @ 9c18b7455fc2121c73eb30e41805ea21e7c5881a | GPL-2.0 (COPYING.txt) |
| wes_aria | knyghtmare/wesnoth-Aria_of_the_Dragon_Slayer @ 8c0514c97a51cd7a95fcab88041756b452f9aa31 | GPL-2.0 (COPYING.txt) + GPL-3.0 (LICENSE) |
| wes_song_winds | knyghtmare/wesnoth-A_Song_of_the_Winds @ 5be1326ef16774547a5e6b2a04fb518cd8e39477 | GPL-2.0 + GPL-3.0 |
| wes_war_jewel | knyghtmare/wesnoth-War_of_the_Jewel @ 47d27590798c26c98f1af12c9ece9a198081aef4 | GPL-2.0 + GPL-3.0 |
| wes_anlera | rwallac/ANLEra @ 0dd745cd792c5bb612733e23e2170fd49845b1a9 | GPL-2.0 (COPYING.txt); créditos em ART_LICENSE.txt |
| wes_after_storm | project-ethea/After_the_Storm @ 4a5727caa06ec70c4985c7c04fa70bb781fe3b2e | GPL-2.0+ (COPYING); **arquivos CC BY-NC-ND listados em ART_LICENSE.md EXCLUÍDOS** (92) e pasta `Naia/` excluída |
| wes_iftu | project-ethea/Invasion_from_the_Unknown @ 6394b706f5f863a24b916a1a4d7a571119c27c0c | idem; 19 arquivos NC-ND excluídos |
| wes_rootless | AnekronCZ/The_Rootless @ ba85f943d94304606f14ecdf7680e7db32236867 | GPL-3.0 (LICENSE) + CC BY-SA 4.0 (ART_LICENSE.md) |
| wes_ashen_hearts | knyghtmare/Ashen_Hearts @ 40557db65a9889bec01b8d6b6a9d9f9b61855a16 | GPL-2.0 + GPL-3.0 |
| wes_wild_frontiers | virtualghetto/Wild_Frontiers @ 577dc2ecbf8695e2fd4030faad8362173277f8b2 | GPL-2.0 |
| wes_new_order | nemaara/A_New_Order @ f1188a12f25549917f67b8f8d1f5b1fc1817460e | GPL-2.0 (parte também CC BY-SA 3.0, LICENSE.important.txt) |
| wes_terrador | cooljeanius/The_War_of_Terrador @ 3af58ef44edaee5f98fe4957a692595d13ff78d2 | GPL-2.0 (COPYING.txt, ART_LICENSE) |
| wes_eom | sevu/EoM @ ffdd92badcc077153a88910c840529a3c70f32ab | GPL-2.0 (COPYING) |
| wes_eoma_resources | inferno8/wesnoth-Era_of_Magic_Resources @ a8ef3de2c0df011d4c53808d783530a6e418e2eb | CC BY-SA 4.0 (ART_LICENSE) / GPL-2.0 (LICENSE) |
| wes_marinaccio_dragons | slavrenyuk/Rich_Marinaccios_Dragons @ e95fd9190bd6267554f7bc32041c54da458718be | GPL-2.0 |
| wes_tales_of_two | Ley-line/Tales_of_Two @ 5c85b035b0b66d50902a08e09431d7390ff2c740 | GPL-2.0 |
| wes_german_era | Refumee/TBfW_German_Community_Era @ 035bc08f6457439fac01f86712c374d4de05c041 | GPL-2.0 |
| wes_ilthan | Tinend/Wesnoth-Era-of-Ilthan @ efb48f8bfa8c6296764c1892a2806dea10a9e8a6 | GPL-2.0 (LICENSE) |
| wes_idaamub | rodolphecombe/idaamub @ dd09c77e9f2224c410c81eac1df96092bce6fb7a | GPL-3.0 |
| wes_earths_gut | cooljeanius/The_Earths_Gut @ 37e5e81660c795422dbd04e981843645835ed9b6 | GPL-2.0 (copying.txt) |
| wes_revenge | rps29/wesnoth-campaign-the-revenge @ 3a2e6c85af847df69e4a4321d54cb62e661a76ea | GPL-3.0 |
| wes_unstoppable_legion | cooljeanius/The_Unstoppable_Legion @ 689827c5a4e0ecfd3b3f96896bc71007299233d0 | GPL-2.0 |

Pipeline: recolor da faixa magenta com `team_recolor` (cor de time sorteada por unidade); exclui ColorMap/mask/shadow/halo
(`WES_SKIP` do build), retratos, `attacks/`, projéteis, ícones, itens, e quadros de efeito/morte (flash, beam, vortex, portal,
smoke, `-die`, `-death`, `-dying`...), que viravam partículas. Grupo = add-on + pasta da facção (grosso de propósito: o mesmo
herói aparece em várias pastas). Quadros por unidade: 16; 40 para animal/antropomórfico (poses distintas, mesmo grupo).

Categoria: palavras-chave inteiras no caminho (`WES_REGRAS`: cavaleiros→personagem; drake/saurian/naga/merfolk/gnoll/kobold/
minotaur/harpy/centaur/tengu/lizardman...→antropomórfico; navios/carroças/máquinas de cerco→prop; mortos-vivos/elementais/
golems/trolls/ogros...→npc_monstro; animais reais, dragões, wyverns, grifos→animal; resto→personagem). Quando nada casa,
a facção decide (`WES_PASTA`, ex. `khthon`→animal, `carapaces`→antropomórfico, `steelhive`→npc_monstro); `WES_PASTA_FORCADA`
vence as palavras-chave (`darkblood-salamanders` do Era of Magic são lagartos humanoides armados, não animais).

### Dungeon Crawl, repositório principal (`crawl_main_items`)
crawl/crawl @ 93133b0ba98d222de2390e0e3cf5fc70dedf0bd2, `crawl-ref/source/rltiles/{mon,player/base}`. LICENSE da raiz:
"The majority of Crawl's tiles and artwork are released under the CC0 license... see https://github.com/crawl/tiles".
Exclui os arquivos de `TILES_UNDER_UNKNOWN_LICENSE.md` do crawl/tiles (HEAD = a6ea1655, o mesmo commit já pinado no v1).
`mon/animals|aquatic|mutantbeast`→animal, `mon/demihumanoids|draco`→antropomórfico, resto de `mon/`→npc_monstro;
`tentacles`, `statues`, `sprint`, `panlord`, `mon/player` excluídos. `player/base`: raças animais (naga, minotauro, gnoll,
kobold, tengu, centauro, merfolk, octopode, barachi...)→antropomórfico. Muitos tiles já estavam no release de 2015 (dedup).

### Cataclysm DDA, outros tilesets (`cdda_extra_items`)
I-am-Erk/CDDA-Tilesets @ eab55f0e (mesmo commit do v2), só `mon_*`. Licença: LICENSE.txt da raiz (CC BY-SA 3.0) e o
`tileset.txt` de cada tileset ("imported from Cataclysm: Dark Days Ahead under CC BY-SA 3.0"; MShockXotto+ inclui folha DCSS CC0).
- **MShockXotto+** (realista, 1.019) e **BrownLikeBears** (chibi 20×20, 166).
- Categoria: lista de PERMISSÃO de animais reais e dinossauros (`CDDA_ANIMAL`); humanos e humanoides (`CDDA_HUMANO_X`,
  `CDDA_ANTRO_X`); o resto do bestiário (fae, robôs, aberrações, gummies, marshmallows...) → npc_monstro. A regra do UltiCa
  ("tudo que não é zumbi é animal") classificava errado nesses tilesets.
- Grupo `cdda/<nome>`: o mesmo monstro em tilesets diferentes e no UltiCa cai no mesmo grupo (sem vazamento entre splits).

## Descartadas (e por quê)
- **Pinterest** e sites de repostagem: sem licença por item (decisão do dono). Nada baixado.
- **CDDA HollowMoon, GiantDays, NeoDays, Retrodays**: licença ok, mas folha de contato mostrou silhuetas monocromáticas e glifos
  estilo ASCII (pouca informação de pixel art). Chibi_Ultica, HitButton_iso, Ultica_iso, IsoMSX+: sem `mon_*` no commit.
- **ProditorMagnus/Ageless**, **ancestral/Wesnoth-Bestiary**, **benoitkugler/A_Tale_of_Sand_and_Snow**, **cooljeanius/ANO_art**:
  sem arquivo de licença no repositório (ou NOASSERTION sem texto claro). A política do servidor implicaria GPL, mas sem
  declaração no repo a regra "licença verificável por item/pacote" não fecha.
- Arquivos **CC BY-NC-ND** do After the Storm e Invasion from the Unknown (listados em ART_LICENSE.md) e pasta `Naia/`
  (licença em arquivo não baixado): excluídos.
- **OpenGameArt / Hugging Face**: não coletados nesta rodada. Exigiria raspar licença por arte e fatiar folhas heterogêneas
  (grupos por personagem frágeis); com os add-ons do Wesnoth a meta de 10 mil já fechou com licença por repositório.
- **Freeciv**: unidades amplio2 são renderizações, não pixel art.
- **LPC outras animações**: não incluídas (mesmos personagens compostos já presentes; só aumentaria correlação).

## Problemas conhecidos
- `personagem` concentra 46% do extra; aplicar CAPS por fonte×categoria no build.
- Add-ons reaproveitam sprites do mainline: dedup dHash removeu os iguais, mas variantes recoloridas/editadas podem restar
  em grupos diferentes do Wesnoth principal (vazamento leve possível entre `wesnoth` e `wesnoth_addons`).
- Rótulos por palavra-chave têm ruído residual (ex.: `spider_gum` do CDDA como animal; alguns cavaleiros de wyvern em personagem).
- hiper_realista continua regra fraca (altura >64 e ≥48 cores), dominado por unidades montadas e dragões grandes.
- Autoria registrada por repositório (contribuidores do add-on); créditos individuais estão em README/ART_LICENSE de cada repo.
