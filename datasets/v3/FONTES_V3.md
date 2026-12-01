# Fontes do pixely v3: licenças, versões fixadas e o que entrou

Download reprodutível:

```bash
./fetch_sources.sh raw && ./fetch_sources_extra.sh raw_extra   # fontes do v2 (commits fixados)
./fetch_sources_v3.sh raw_v3                                    # fontes novas (git, sparse checkout, commits fixados)
python3 -I oga_fetch.py oga_lista_v3.txt raw_v3/oga             # OpenGameArt: licença lida da página, sha256 por arquivo
```

Só entram licenças compatíveis com treino e redistribuição de pesos: CC0, CC BY, CC BY-SA, OGA-BY e GPL (2/3).
NC e ND ficam de fora, assim como sites sem licença por item. Para cada item, o `metadata.csv` registra `fonte`,
`licenca`, `autoria`, `url` e `versao`: o commit do repositório ou, no OpenGameArt, `arquivo:sha256[:12]` do pacote
baixado. Quando a página do OpenGameArt lista várias licenças, o pacote é multilicenciado e quem usa escolhe uma delas.
A coluna `licenca` traz todas, separadas por `;`.

## Repositórios git

| fonte (`fonte`) | repositório @ commit | licença (onde está declarada) | o que entrou |
|---|---|---|---|
| `cdda_v3` | I-am-Erk/CDDA-Tilesets @ eab55f0e2e4686345e1fbc4b1ce8f2bb1b459bed | CC BY-SA 3.0 (`LICENSE.txt` do repositório); Mushroom-Dream: CC BY-SA 4.0 (`gfx/Mushroom-Dream/license.txt`) | terreno (`t_`), móveis (`f_`), peças de veículo (`vp_`), campos (`fd_`), itens e retratos de UltimateCataclysm, MShockXotto+, Altica, BrownLikeBears, HitButton_iso, Ultica_iso, IsoMSX+, Mushroom-Dream e MShockXotto+_Portraits |
| `crawl_main` | crawl/crawl @ 93133b0ba98d222de2390e0e3cf5fc70dedf0bd2 | CC0 (`crawl-ref/docs/license/cc0.txt`; RLTiles em domínio público) | `rltiles/dngn` (piso, parede, água, árvores, portas, altares...), `item`, `effect`, `gui` e `misc/icons`. Mesma exclusão do v2: arquivos de `TILES_UNDER_UNKNOWN_LICENSE.md` |
| `wesnoth_v3` | wesnoth/wesnoth @ 1f8b69bd14282c3cb27c617ad45af9fd8e540d51 | GPL-2.0+ / CC BY-SA 4.0 (README, `copyrights.csv`) | terreno-base (sem peças de transição), cenário e itens. A maior parte do terreno é pintura com muitas cores e caiu no filtro de pixel art estrita |
| `tuxemon_v3` | Tuxemon/Tuxemon @ 4e63c45b436d372daae9f802bb5efa44232fe151 | por tileset, em `ATTRIBUTIONS.md` | tiles 16×16 e **recortes de mapas Tiled renderizados** (192×192, opacos), só dos tilesets cuja cadeia de origem é toda CC0/CC BY/CC BY-SA: `core_outdoor`, `core_outdoor_nature`, `core_outdoor_water`, `core_city_and_country`, `core_indoor_stairs` (CC BY-SA 4.0) e `Superpowers_Tilesheet` (CC0) |
| `pixel_dungeon` | 00-Evan/shattered-pixel-dungeon @ 0fbf411d7e785c4cd99e2459d5361e2c534d65f6 e watabou/pixel-dungeon @ ca458a28f053612973d5d6059dae5f6f2ca4fcb7 | GPL-3.0 (`LICENSE.txt`; a arte está no repositório sob a mesma licença) | tiles de ambiente (16×16), itens (16×16), personagens e monstros (componentes das folhas), ícones |
| `mindustry` | Anuken/Mindustry @ 19a0f40d44514f4802a8b79770456e7e32e34da0 | GPL-3.0 (`LICENSE`) | `core/assets-raw/sprites`: blocos (pisos de ambiente opacos), unidades, itens, UI |
| `opengfx` | OpenTTD/OpenGFX @ bdea55136ab72c9acd69c8fc761bd8088398bef1 | GPL-2.0 (`README.md`, seção License) | `sprites/png`: terreno isométrico, árvores, casas, indústrias, veículos, GUI, rostos (retrato). O índice 0 da paleta é transparente; legendas das folhas são descartadas |
| `freeciv` | freeciv/freeciv @ 92270a750c089c1d460b4884869ea559f46af1cf | GPL-2.0-or-later (`COPYING`); artistas em `[info] artists` de cada `.spec` | células das grades dos `.spec` de trident, isotrident, hex2t, isophex e misc |
| `lpc_v3` | LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator @ 86a3719ee4a7e2e9fb27c7c152e29a741d3e930a | por camada (`CREDITS.csv`): OGA-BY 3.0 / CC BY-SA 3.0 / GPL 3.0 / CC BY 3.0+ | personagens compostos novos nas animações slash/spellcast/thrust (3 quadros por direção); 3/4 com cabeça de animal (antropomórficos) |
| `wesnoth_addons` (v3) | 22 repositórios de add-ons (tabela abaixo) | GPL (arquivo de licença do repositório; política do servidor de add-ons) | unidades, pelo mesmo pipeline do v2 (`fontes_extra.wesnoth_addons_items`) |

### Add-ons do Wesnoth acrescentados no v3

`wes_genesis` (cooljeanius/Genesis) foi **excluído inteiro**: o `ART_LICENSE.txt` põe pastas de unidades em CC BY-NC-ND.
Nos outros, os arquivos que algum `ART_LICENSE*.md` lista como NC/ND são removidos, como no v2.

| pasta | repositório @ commit | licença |
|---|---|---|
| wes_the_great_steppe_era | ForestDragon-wesnoth/1The_Great_Steppe_Era @ 7c02f947 | GPL-2.0 |
| wes_spartan | ForestDragon-wesnoth/Spartan @ 6fa19e0d | GPL-2.0 |
| wes_rage | ForestDragon-wesnoth/1Rage @ 05659b73 | GPL-3.0 |
| wes_new_era | fstltna/Wesnoth-New-Era @ 21725362 | GPL-2.0 |
| wes_era_of_hermes | stefanbeeman/Era_of_Hermes @ d2cd9b24 | GPL-2.0 |
| wes_cagematchera | mstgst/cagematchEra @ 65cb6256 | GPL-2.0 |
| wes_era_of_magic | inferno8/wesnoth-Era_of_Magic @ 17a1310c | GPL-2.0 |
| wes_a_song_of_fire | inky17/a-song-of-fire @ 8c2d1fa6 | GPL-2.0 |
| wes_bad_moon_rising | doofus-01/wesnoth-Bad_Moon_Rising @ 92dbd34d | GPL-2.0; arte própria CC BY-SA 4.0 (ART_LICENSE) |
| wes_danse_macabre | konecnyjakub/Danse_Macabre @ 46110bb4 | GPL-2.0 |
| wes_roboke | cooljeanius/Roboke @ 11e04874 | GPL-2.0 |
| wes_dawn_of_thunder | cooljeanius/dawn_of_thunder @ cbdfe7c8 | GPL-2.0 |
| wes_trinity | doofus-01/wesnoth-Trinity @ a0fb605c | GPL-2.0; arte própria CC BY-SA 4.0 (ART_LICENSE) |
| wes_undead_in_the_sewers | matsjoyce/Undead_in_the_Sewers @ eeafdfab | GPL-2.0 |
| wes_chasing_the_light | mavpii/Chasing_the_Light @ afbc409d | GPL-2.0 |
| wes_legend_of_wesmere_revise | knyghtmare/Legend_of_Wesmere_Revised @ b4bbcc40 | GPL-3.0 |
| wes_son_of_the_black_eye_eas | cooljeanius/Son_Of_The_Black_Eye_Easy_Edition @ 1bf935ed | GPL-2.0 |
| wes_greenwoods_tears | aloneTurtle/Greenwoods_Tears @ f0cc3e8f | GPL-2.0 |
| wes_war_and_home | hopes-light/war_and_home @ 54187d4e | GPL-2.0 (ART_LICENSE: arte do Wesnoth e derivadas GPL; Iris Morelle CC BY-SA 4.0) |
| wes_struggle_for_freedom | knyghtmare/Struggle_For_Freedom @ 77d66cfe | GPL-3.0 |
| wes_electrifyre | knyghtmare/Electrifyre @ fa9276b6 | GPL-3.0 |

Commits completos em `fetch_sources_v3.sh` e na coluna `versao`.

### Fontes do v2 sem os CAPS

O v2 limitava fonte × categoria (`CAPS` de `build_dataset.py`, 10.898 descartes) e quadros por unidade (16, ou 40 para
animal e antropomórfico). O v3 roda os mesmos geradores na mesma ordem e com os mesmos sorteios. Os CAPS não consomem o
gerador aleatório, então os itens do v2 reaparecem e saem no dedup exato, e o que sobra é o material cortado. O v3 também
permite até 64 quadros por unidade e usa todos os componentes das folhas do Superpowers, além dos fundos inteiros como
cena opaca.

## OpenGameArt.org

`oga_fetch.py` lê a página de cada pacote e só baixa quando **todas** as licenças listadas estão na lista permitida.
Grava autor, data, texto de atribuição pedido pelo autor e o sha256 de cada arquivo em `raw_v3/oga/manifest.json`. Os zips
são extraídos só com imagens e texto, e nenhum executável é baixado. Pacotes recusados ou indisponíveis: `kyrodian-legends-overworld-props`
(HTTP 403 na coleta), `farm-animals` (sem arquivo de imagem), `pixel-platformer` (página sem licença legível). Pacotes de arte
vetorial ou suavizada (`platformer-art-complete-pack`, `free-platformer-game-tileset`) ficaram de fora de propósito.

Itens por pacote no dataset final (depois de filtro, dedup e mistura):

| pacote | autor (página) | licenças | itens |
|---|---|---|---|
| [dawnlike-16x16-universal-rogue-like-tileset-v181](https://opengameart.org/content/dawnlike-16x16-universal-rogue-like-tileset-v181) | DragonDePlatino | CC-BY 4.0 | 4125 |
| [lpc-submissions-merged](https://opengameart.org/content/lpc-submissions-merged) | DeadlyEssence01 | CC-BY-SA 3.0, GPL 3.0, GPL 2.0 | 2859 |
| [lpc-mountains](https://opengameart.org/content/lpc-mountains) | bluecarrot16 | CC-BY-SA 4.0, CC-BY-SA 3.0 | 2254 |
| [liberated-pixel-cup-lpc-base-assets-sprites-map-tiles](https://opengameart.org/content/liberated-pixel-cup-lpc-base-assets-sprites-map-tiles) | bart | CC-BY-SA 3.0, GPL 3.0 | 1952 |
| [16x16-rpg-tileset](https://opengameart.org/content/16x16-rpg-tileset) | hilau | CC-BY-SA 3.0, GPL 3.0 | 1652 |
| [lpc-walls](https://opengameart.org/content/lpc-walls) | bluecarrot16 | CC-BY-SA 3.0 | 1484 |
| [lpc-floors](https://opengameart.org/content/lpc-floors) | bluecarrot16 | CC-BY-SA 4.0 | 1311 |
| [dungeon-crawl-32x32-tiles-supplemental](https://opengameart.org/content/dungeon-crawl-32x32-tiles-supplemental) | MedicineStorm | CC0 | 1279 |
| [lpc-jungle](https://opengameart.org/content/lpc-jungle) | bluecarrot16 | CC-BY 4.0 | 1212 |
| [roguelikerpg-pack-1700-tiles](https://opengameart.org/content/roguelikerpg-pack-1700-tiles) | Kenney | CC0 | 1119 |
| [denzis-public-domain-art](https://opengameart.org/content/denzis-public-domain-art) | DENZI | CC0 | 996 |
| [roguelike-modern-city-pack](https://opengameart.org/content/roguelike-modern-city-pack) | Kenney | CC0 | 793 |
| [hero-spritesheets-ars-notoria](https://opengameart.org/content/hero-spritesheets-ars-notoria) | Balmer | CC0 | 773 |
| [lpc-farming-tilesets-magic-animations-and-ui-elements](https://opengameart.org/content/lpc-farming-tilesets-magic-animations-and-ui-elements) | daneeklu | CC-BY-SA 3.0, GPL 3.0 | 679 |
| [lpc-wooden-furniture](https://opengameart.org/content/lpc-wooden-furniture) | bluecarrot16 | CC-BY-SA 4.0, CC-BY-SA 3.0, GPL 3.0 | 512 |
| [rpg-tiles-cobble-stone-paths-town-objects](https://opengameart.org/content/rpg-tiles-cobble-stone-paths-town-objects) | Zabin | CC-BY-SA 3.0 | 488 |
| [lpc-wolf-animation](https://opengameart.org/content/lpc-wolf-animation) | William.Thompsonj | CC-BY 4.0, CC-BY 3.0, GPL 3.0, GPL 2.0, OGA-BY 3.0 | 462 |
| [roguelike-indoor-pack](https://opengameart.org/content/roguelike-indoor-pack) | Kenney | CC0 | 462 |
| [roguelike-caves-dungeons-pack](https://opengameart.org/content/roguelike-caves-dungeons-pack) | Kenney | CC0 | 435 |
| [lpc-spider](https://opengameart.org/content/lpc-spider) | William.Thompsonj | CC-BY 4.0, CC-BY 3.0, GPL 3.0, GPL 2.0, OGA-BY 3.0 | 433 |
| [lpc-terrains](https://opengameart.org/content/lpc-terrains) | bluecarrot16 | CC-BY-SA 4.0, CC-BY-SA 3.0 | 427 |
| [tiny-creatures](https://opengameart.org/content/tiny-creatures) | Clint Bellanger | CC0 | 388 |
| [zelda-like-tilesets-and-sprites](https://opengameart.org/content/zelda-like-tilesets-and-sprites) | ArMM1998 | CC0 | 372 |
| [lpc-horses](https://opengameart.org/content/lpc-horses) | bluecarrot16 | CC-BY 3.0, CC-BY-SA 3.0, GPL 3.0, GPL 2.0, OGA-BY 3.0 | 360 |
| [lpc-birds](https://opengameart.org/content/lpc-birds) | bluecarrot16 | CC-BY 4.0, CC-BY 3.0, CC-BY-SA 4.0, CC-BY-SA 3.0, GPL 3.0, GPL 2.0, OGA-BY 3.0 | 353 |
| [tiny-16-basic](https://opengameart.org/content/tiny-16-basic) | Sharm | CC-BY 4.0, CC-BY 3.0, OGA-BY 3.0 | 309 |
| [generic-platformer-tiles](https://opengameart.org/content/generic-platformer-tiles) | surt | CC0 | 298 |
| [lpc-cavern-and-ruin-tiles](https://opengameart.org/content/lpc-cavern-and-ruin-tiles) | Reemax | CC-BY-SA 3.0, GPL 3.0, GPL 2.0 | 273 |
| [monochrome-rpg](https://opengameart.org/content/monochrome-rpg) | Kenney | CC0 | 270 |
| [24x32-characters-16x16-tiles](https://opengameart.org/content/24x32-characters-16x16-tiles) | Cabbit | CC-BY 3.0, OGA-BY 3.0 | 250 |
| [lpc-city-outside](https://opengameart.org/content/lpc-city-outside) | Reemax | CC-BY-SA 3.0, GPL 3.0, GPL 2.0 | 239 |
| [outdoor-tiles-again](https://opengameart.org/content/outdoor-tiles-again) | Buch | CC-BY 3.0 | 234 |
| [16x16-fantasy-tileset](https://opengameart.org/content/16x16-fantasy-tileset) | Jerom | CC-BY-SA 3.0 | 228 |
| [pixel-farm-and-shack](https://opengameart.org/content/pixel-farm-and-shack) | pixel32 | CC0 | 226 |
| [rpg-icons](https://opengameart.org/content/rpg-icons) | DitzyDM | CC-BY-SA 3.0 | 226 |
| [lpc-monsters](https://opengameart.org/content/lpc-monsters) | bluecarrot16 | CC-BY-SA 3.0, GPL 3.0 | 198 |
| [32x32-fantasy-tileset](https://opengameart.org/content/32x32-fantasy-tileset) | Jerom | CC-BY-SA 3.0 | 196 |
| [dungeon-tileset](https://opengameart.org/content/dungeon-tileset) | Buch | CC0 | 193 |
| [seasonal-platformer-tiles](https://opengameart.org/content/seasonal-platformer-tiles) | GrafxKid | CC0 | 180 |
| [tiny-rpg-forest](https://opengameart.org/content/tiny-rpg-forest) | ansimuz | CC0 | 179 |
| [tiny-battle](https://opengameart.org/content/tiny-battle) | Kenney | CC0 | 179 |
| [lpc-style-farm-animals](https://opengameart.org/content/lpc-style-farm-animals) | daneeklu | CC-BY 3.0, GPL 2.0 | 156 |
| [lpc-interior-castle-tiles](https://opengameart.org/content/lpc-interior-castle-tiles) | Sharm | CC-BY 4.0, CC-BY 3.0, CC-BY-SA 4.0, CC-BY-SA 3.0, GPL 3.0, OGA-BY 3.0 | 153 |
| [lpc-imp](https://opengameart.org/content/lpc-imp) | William.Thompsonj | CC-BY 4.0, CC-BY 3.0, GPL 3.0, GPL 2.0, OGA-BY 3.0 | 131 |
| [warped-city](https://opengameart.org/content/warped-city) | ansimuz | CC0 | 128 |
| [micro-roguelike](https://opengameart.org/content/micro-roguelike) | Kenney | CC0 | 128 |
| [tiny-town](https://opengameart.org/content/tiny-town) | Kenney | CC0 | 117 |
| [gothicvania-church-pack](https://opengameart.org/content/gothicvania-church-pack) | ansimuz | CC0 | 114 |
| [pixel-shmup](https://opengameart.org/content/pixel-shmup) | Kenney | CC0 | 107 |
| [gothicvania-town](https://opengameart.org/content/gothicvania-town) | ansimuz | CC0 | 104 |
| [lpc-dungeon-elements](https://opengameart.org/content/lpc-dungeon-elements) | William.Thompsonj | CC-BY 4.0, CC-BY 3.0, GPL 3.0, GPL 2.0, OGA-BY 3.0 | 104 |
| [lpc-adobe-building-set](https://opengameart.org/content/lpc-adobe-building-set) | William.Thompsonj | CC-BY 4.0, CC-BY 3.0, GPL 3.0, GPL 2.0, OGA-BY 3.0 | 101 |
| [lpc-castle](https://opengameart.org/content/lpc-castle) | Evert | CC-BY 3.0 | 101 |
| [lpc-tile-atlas](https://opengameart.org/content/lpc-tile-atlas) | adrix89 | CC-BY-SA 3.0, GPL 3.0 | 96 |
| [overworld-tiles-0](https://opengameart.org/content/overworld-tiles-0) | Buch | CC-BY 3.0 | 91 |
| [lpc-cats-and-dogs](https://opengameart.org/content/lpc-cats-and-dogs) | bluecarrot16 | CC-BY 3.0, CC-BY-SA 3.0, GPL 3.0, GPL 2.0, OGA-BY 3.0 | 84 |
| [gothicvania-cemetery-pack](https://opengameart.org/content/gothicvania-cemetery-pack) | ansimuz | CC0 | 80 |
| [cats](https://opengameart.org/content/cats) | AntumDeluge | CC-BY 3.0, CC-BY-SA 3.0, GPL 3.0, GPL 2.0, OGA-BY 3.0 | 72 |
| [tiny-ski](https://opengameart.org/content/tiny-ski) | Kenney | CC0 | 66 |
| [lpc-golem](https://opengameart.org/content/lpc-golem) | William.Thompsonj | CC-BY 4.0, CC-BY 3.0, GPL 3.0, GPL 2.0, OGA-BY 3.0 | 65 |
| [pokemon-inspired-16x16-tiles](https://opengameart.org/content/pokemon-inspired-16x16-tiles) | Red_Voxel | CC-BY-SA 3.0 | 61 |
| [lpc-animated-water-and-waterfalls](https://opengameart.org/content/lpc-animated-water-and-waterfalls) | ZaPaper | CC-BY-SA 3.0 | 54 |
| [magic-cliffs-environment](https://opengameart.org/content/magic-cliffs-environment) | ansimuz | CC0 | 44 |
| [lpc-trees](https://opengameart.org/content/lpc-trees) | bluecarrot16 | CC-BY-SA 3.0 | 41 |
| [lpc-tile-atlas2](https://opengameart.org/content/lpc-tile-atlas2) | adrix89 | CC-BY-SA 3.0, GPL 3.0 | 37 |
| [pixel-line-platformer](https://opengameart.org/content/pixel-line-platformer) | Kenney | CC0 | 37 |
| [lpc-house-insides](https://opengameart.org/content/lpc-house-insides) | Lanea Zimmerman (AKA Sharm) | CC-BY-SA 3.0, GPL 3.0 | 28 |
| [lpc-fish](https://opengameart.org/content/lpc-fish) | FiveBrosStopMosYT | CC-BY-SA 4.0, CC-BY-SA 3.0 | 26 |
| [rpg-town-pixel-art-assets](https://opengameart.org/content/rpg-town-pixel-art-assets) | ansimuz | CC0 | 23 |
| [space-ship-shooter-pixel-art-assets](https://opengameart.org/content/space-ship-shooter-pixel-art-assets) | ansimuz | CC0 | 17 |
| [bat-sprite](https://opengameart.org/content/bat-sprite) | bagzie | OGA-BY 3.0 | 16 |
| [tiny-16-expanded-character-sprites](https://opengameart.org/content/tiny-16-expanded-character-sprites) | withthelove | CC-BY 3.0, OGA-BY 3.0 | 15 |
| [pixel-explosion-12-frames](https://opengameart.org/content/pixel-explosion-12-frames) | JROB774 | CC-BY 3.0 | 5 |
| [pixel-art-forest](https://opengameart.org/content/pixel-art-forest) | tosuto | CC-BY 4.0, CC-BY 3.0, CC-BY-SA 4.0, CC-BY-SA 3.0 | 5 |
| [cyberpunk-street-environment](https://opengameart.org/content/cyberpunk-street-environment) | ansimuz | CC-BY 3.0 | 4 |
| [lpc-snake](https://opengameart.org/content/lpc-snake) | Baŝto | CC-BY-SA 4.0, GPL 3.0, GPL 2.0 | 4 |
| [space-background-3](https://opengameart.org/content/space-background-3) | ansimuz | CC0 | 4 |
| [mountain-at-dusk-background](https://opengameart.org/content/mountain-at-dusk-background) | ansimuz | CC0 | 3 |
| [country-side-platform-tiles](https://opengameart.org/content/country-side-platform-tiles) | ansimuz | CC0 | 3 |
| [industrial-parallax-background](https://opengameart.org/content/industrial-parallax-background) | ansimuz | CC0 | 2 |

## Fontes avaliadas e recusadas

- **SuperTux** e **Flare**: arte suavizada/renderizada, com alfa parcial. Não é pixel art estrita.
- **CDDA**: HollowMoon, GiantDays, NeoDays e Retrodays ficaram de fora (glifos e silhuetas, decisão já tomada no v2).
  PenAndPaper também (traço antisserrilhado), assim como os mapas de overworld. Também saem as pastas cujo `credits.txt`
  cita render 3D, modelo, Sketchfab, Blendswap, Wikimedia ou foto.
- **Tuxemon**: tilesets com XYG Open Source License (Kelvin Shadewing) ou de LimeZu ("purchased"). Isso tira
  `core_indoor_floors`, `core_indoor_walls`, `core_set pieces` e `core_buildings`, e com eles os mapas que dependem deles.
- **Kenney pelo kenney.nl**: o site bloqueia clientes automáticos (HTTP 403). Os pacotes de pixel art do Kenney entraram pelas
  cópias que o próprio Kenney publica no OpenGameArt (CC0).
- Pinterest, buscas de imagem e repostagens: sem licença por item.
