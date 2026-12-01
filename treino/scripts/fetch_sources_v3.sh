#!/usr/bin/env bash
# Fontes novas do dataset pixely v3 (tiles, terreno, fundos, UI, efeitos, props, mapas), em commits FIXOS.
# Uso: ./fetch_sources_v3.sh [raw_v3_dir]. Licenças e motivo de cada fonte: data_v3/FONTES_V3.md.
# Só PNG/JSON/TMX/TSX/texto (sparse checkout); nenhum executável é baixado.
set -euo pipefail
RAW="${1:-raw_v3}"; mkdir -p "$RAW"
fetch() {  # nome url sha [sparse...]
  local name=$1 url=$2 sha=$3; shift 3
  if [ -d "$RAW/$name/.git" ]; then echo "ok: $name já existe"; return; fi
  git init -q "$RAW/$name"; git -C "$RAW/$name" remote add origin "$url"
  if [ $# -gt 0 ]; then git -C "$RAW/$name" sparse-checkout set --no-cone "$@"; fi
  git -C "$RAW/$name" fetch -q --depth 1 --filter=blob:none origin "$sha"
  git -C "$RAW/$name" checkout -q FETCH_HEAD
  echo "ok: $name @ $sha"
}
# Cataclysm DDA: todos os tilesets de sprite do commit já usado no v2 (terreno, móveis, itens, veículos, campos, retratos)
fetch cdda https://github.com/I-am-Erk/CDDA-Tilesets eab55f0e2e4686345e1fbc4b1ce8f2bb1b459bed \
  '/gfx/**/*.png' '/gfx/**/*.txt' '/gfx/**/*.md' '/gfx/**/*.json' '!/gfx/ASCII_Overmap/' '!/gfx/Larwick_Overmap/' '!/gfx/SurveyorsMap/' \
  '/LICENSE.txt' '/doc/'
# Dungeon Crawl Stone Soup: todos os rltiles (dngn, item, effect, gui, misc) no commit já usado no v2
fetch crawl https://github.com/crawl/crawl 93133b0ba98d222de2390e0e3cf5fc70dedf0bd2 \
  '/crawl-ref/source/rltiles/' '/crawl-ref/docs/license/' '/LICENSE*' '/crawl-ref/LICENCE*'
# Battle for Wesnoth: terreno, cenário e itens (mesmo commit do v2)
fetch wesnoth https://github.com/wesnoth/wesnoth 1f8b69bd14282c3cb27c617ad45af9fd8e540d51 \
  '/data/core/images/terrain/' '/data/core/images/scenery/' '/data/core/images/items/' '/data/core/images/misc/' \
  '/data/campaigns/*/images/terrain/' '/data/campaigns/*/images/scenery/' '/data/campaigns/*/images/items/' '/copyrights.csv' '/COPYING' '/README.md'
# Tuxemon: tilesets, mapas Tiled, NPCs e itens (mesmo commit do v2)
fetch tuxemon https://github.com/Tuxemon/Tuxemon 4e63c45b436d372daae9f802bb5efa44232fe151 \
  '/mods/*/gfx/' '/mods/*/maps/' '/mods/*/db/' '/LICENSE' '/ATTRIBUTIONS.md' '/mods/*/*.md' '/mods/*/*.txt'
# Universal LPC: mais animações (golpe, magia, estocada, dano) para os mesmos personagens compostos
fetch lpc https://github.com/LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator 86a3719ee4a7e2e9fb27c7c152e29a741d3e930a \
  '/spritesheets/body/bodies/*/*.png' '/spritesheets/head/heads/**/*.png' '/spritesheets/torso/**/slash.png' '/spritesheets/torso/**/spellcast.png' \
  '/spritesheets/legs/**/slash.png' '/spritesheets/legs/**/spellcast.png' '/spritesheets/feet/**/slash.png' '/spritesheets/feet/**/spellcast.png' \
  '/spritesheets/torso/**/thrust.png' '/spritesheets/legs/**/thrust.png' '/spritesheets/feet/**/thrust.png' '/CREDITS.csv' '/LICENSE'
# Shattered Pixel Dungeon (GPL-3.0) e Pixel Dungeon original (GPL-3.0)
fetch shattered https://github.com/00-Evan/shattered-pixel-dungeon 0fbf411d7e785c4cd99e2459d5361e2c534d65f6 \
  '/core/src/main/assets/**/*.png' '/LICENSE.txt' '/README.md'
fetch pixel_dungeon https://github.com/watabou/pixel-dungeon ca458a28f053612973d5d6059dae5f6f2ca4fcb7 \
  '/assets/*.png' '/LICENCE.txt' '/LICENSE*' '/README*'
# Mindustry (GPL-3.0): sprites-fonte
fetch mindustry https://github.com/Anuken/Mindustry 19a0f40d44514f4802a8b79770456e7e32e34da0 \
  '/core/assets-raw/sprites/' '/LICENSE' '/README.md'
# OpenGFX, gráficos base do OpenTTD (GPL-2.0)
fetch opengfx https://github.com/OpenTTD/OpenGFX bdea55136ab72c9acd69c8fc761bd8088398bef1 \
  '/sprites/png/' '/LICENSE' '/README.md' '/docs/' '/COPYING*' '/changelog.txt'
# Freeciv (GPL-2.0+): tilesets de pixel
fetch freeciv https://github.com/freeciv/freeciv 92270a750c089c1d460b4884869ea559f46af1cf \
  '/data/trident/' '/data/isotrident/' '/data/hex2t/' '/data/isophex/' '/data/misc/' '/data/*.tilespec' '/COPYING' '/AUTHORS' '/doc/README.graphics'
# Mais add-ons do Wesnoth (GPL; licença do repositório verificada; NC/ND de ART_LICENSE são excluídos no build): animais e antropomórficos
LIC=('/COPYING*' '/LICENSE*' '/ART_LICENSE*' '/**/*.license' '/README*' '/_info.cfg' '/*.pbl')
fetch wes_extra/wes_the_great_steppe_era https://github.com/ForestDragon-wesnoth/1The_Great_Steppe_Era 7c02f947a95cab0892bbba043ec0efcaddb737f6 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_spartan https://github.com/ForestDragon-wesnoth/Spartan 6fa19e0d6cb87d9c21c743cad11f19aaf8196f98 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_rage https://github.com/ForestDragon-wesnoth/1Rage 05659b73066fce1ad310befd20d5a7900d2f566a '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_new_era https://github.com/fstltna/Wesnoth-New-Era 217253626090653116e1587550ebb162b19cebff '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_era_of_hermes https://github.com/stefanbeeman/Era_of_Hermes d2cd9b24b91849e7e0d22959525279d8022be9a0 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_cagematchera https://github.com/mstgst/cagematchEra 65cb6256f25afa9df89e8c0721f241dcc7763fd8 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_era_of_magic https://github.com/inferno8/wesnoth-Era_of_Magic 17a1310c50f092fb6eac636502dccc5576fc4b52 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_a_song_of_fire https://github.com/inky17/a-song-of-fire 8c2d1fa6128da9cba7fb6d373c467589fceb8ed6 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_bad_moon_rising https://github.com/doofus-01/wesnoth-Bad_Moon_Rising 92dbd34d52aec7ceba9dbbdb27c261b2b7dd6df7 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_danse_macabre https://github.com/konecnyjakub/Danse_Macabre 46110bb4adad86f5b1649bf90389bbecd19b2da0 '/**/units/' "${LIC[@]}"
# EXCLUÍDO (ART_LICENSE.txt põe units/demons, units/humans, units/fae, units/guardians em CC BY-NC-ND): fetch wes_extra/wes_genesis https://github.com/cooljeanius/Genesis 0ba998e15a19644f0846589d03695ebcffc8b12e '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_roboke https://github.com/cooljeanius/Roboke 11e048741cdde2a097938b088c43e5a423d11557 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_dawn_of_thunder https://github.com/cooljeanius/dawn_of_thunder cbdfe7c83fb4486ba75c925c7658da0c0651f2ab '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_trinity https://github.com/doofus-01/wesnoth-Trinity a0fb605ccabda69db8f0ac59599dfd616cfe2258 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_undead_in_the_sewers https://github.com/matsjoyce/Undead_in_the_Sewers eeafdfabd45e5b1c70bd046ee05b0e3176c34b2f '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_chasing_the_light https://github.com/mavpii/Chasing_the_Light afbc409d7a3341d6fd43e0b75de9028ef3598271 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_legend_of_wesmere_revise https://github.com/knyghtmare/Legend_of_Wesmere_Revised b4bbcc40a9dd74b7b254eb0b47395541b4f69ed1 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_son_of_the_black_eye_eas https://github.com/cooljeanius/Son_Of_The_Black_Eye_Easy_Edition 1bf935edf5574eb9575c53f9bd161e54a2017624 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_greenwoods_tears https://github.com/aloneTurtle/Greenwoods_Tears f0cc3e8f3faeb8bed37d2b93d7e779a1e8f7be1c '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_war_and_home https://github.com/hopes-light/war_and_home 54187d4e9de0ed9ed6f711de874b142d705b8ebb '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_struggle_for_freedom https://github.com/knyghtmare/Struggle_For_Freedom 77d66cfe8c24492cb40748a3d470209d3c4f8471 '/**/units/' "${LIC[@]}"
fetch wes_extra/wes_electrifyre https://github.com/knyghtmare/Electrifyre fa9276b65fe86a509255176de9e617ea34735c25 '/**/units/' "${LIC[@]}"
