#!/usr/bin/env bash
# Fontes do dataset pixely v5 (personagens de várias raças, cenas de mapas Tiled e animações), em commits FIXOS.
# Uso: ./fetch_sources_v5.sh [raw_v5_dir]. Licenças e motivo de cada fonte: data_v5/FONTES_V5.md.
# Só PNG/XML/TMX/TSX/JSON/.dat/texto (sparse checkout); nenhum executável é baixado.
#
# Regra do v5 contra arte gerada por IA: em projeto ainda ativo, o commit fixado é o ÚLTIMO ANTERIOR a 2023-01-01
# (antes de geradores de imagem virarem ferramenta comum). O BrowserQuest para em 2012.
set -euo pipefail
RAW="${1:-raw_v5}/git"; mkdir -p "$RAW"
fetch() {  # nome url sha [sparse...]
  local name=$1 url=$2 sha=$3; shift 3
  if [ -d "$RAW/$name/.git" ] && git -C "$RAW/$name" rev-parse -q --verify HEAD >/dev/null 2>&1 \
     && [ "$(git -C "$RAW/$name" rev-parse HEAD)" = "$sha" ]; then echo "ok: $name já existe"; return; fi
  [ -d "$RAW/$name/.git" ] || { git init -q "$RAW/$name"; git -C "$RAW/$name" remote add origin "$url"; }
  if [ $# -gt 0 ]; then git -C "$RAW/$name" sparse-checkout set --no-cone "$@"; fi
  git -C "$RAW/$name" fetch -q --depth 1 --filter=blob:none origin "$sha"
  git -C "$RAW/$name" checkout -q FETCH_HEAD
  echo "ok: $name @ $sha"
}
MANA=('/graphics/**/*.png' '/graphics/**/*.xml' '/maps/**/*.tmx' '/maps/**/*.tsx' '/*.xml' '/monsters/' '/npcs/' '/items/' '/license*' '/LICENSE*' '/ART_LICENSE*'
      '/COPYING*' '/AUTHORS*' '/README*' '/GPL' '/CC BY-SA 3.0' '/CC BY 4.0' '/MIT')
# Stendhal (GPL-2+; arte com licença por arquivo em doc/sources/graphics-*.txt): NPCs, monstros de várias raças, roupas e mapas Tiled
fetch stendhal https://github.com/arianne/stendhal 008c251d4792c72a4de598ac6dacf32bc8139ab9 \
  '/data/sprites/**/*.png' '/tiled/**/*.tmx' '/tiled/**/*.tsx' '/tiled/**/*.png' '/doc/sources/' '/doc/Licenses/' '/LICENSE.txt' '/README.md' '/doc/AUTHORS.txt'
# BrowserQuest (Mozilla; conteúdo CC-BY-SA 3.0): personagens, monstros com folhas de animação e o mapa do mundo
fetch browserquest https://github.com/mozilla/BrowserQuest af32d247cac3495ca430d0effbb88dd5f3250b2c \
  '/client/img/1/' '/client/sprites/' '/tools/maps/' '/LICENSE' '/README.md'
# The Mana World (tmwa-client-data; GPL-2 / CC-BY-SA 3.0 / CC0 por arquivo em license.md; license-missing fica de fora)
fetch tmwa https://github.com/themanaworld/tmwa-client-data 85390d339df51a7968075098ca4424c2a3902ce9 "${MANA[@]}"
# Evol Online (licença por arquivo em LICENSE)
fetch evol https://gitlab.com/evol/clientdata.git 00c5719808872ca7dc6459fb7c45a1f1ac2ea183 "${MANA[@]}"
# Moubootaur Legends / TMW2 (licença por arquivo em LICENSE; não listado = GPL-3)
fetch tmw2 https://gitlab.com/TMW2/clientdata.git 9e151abe45637a945f2f39a9a93aafd3a8dc8d60 "${MANA[@]}"
# Source of Tales (arte CC-BY-SA 3.0 + GPL-3, autoria em AUTHORS.txt)
fetch sourceoftales https://gitlab.com/tales/sourceoftales.git 516b33a3b51741d8b2c10696d78f8982567c8ecc \
  '/sprites/' '/tiles/' '/maps/' '/*.xml' '/items/' '/AUTHORS.txt' '/COPYING.txt' '/README.md' '/cc-by-sa-3.0.txt' '/gpl-3.0.txt' '/cc0.txt'
# Crossfire (arquétipos e imagens; GPL-2+ do projeto, sidecar *.LICENSE quando a arte veio de fora)
fetch crossfire https://github.com/crossfire-projects/crossfire-arch a2e1728f20d8b1cfc81ff9a54a28adaaef18039c
# Remixed Dungeon (GPL-3): sprites de mobs e heróis (folhas de quadros) e mapas Tiled
fetch remixed https://github.com/NYRDS/remixed-dungeon df68a8abce4524e016704ddff58fda05cae9eee9 \
  '/RemixedDungeon/src/main/assets/**/*.png' '/RemixedDungeon/src/main/assets/**/*.json' '/TiledMaps/' '/LICENSE.txt' '/README.md'
# Pixel Wheels (assets CC-BY-SA 4.0): NÃO usado. As pistas são .tmx, mas os PNGs dos tilesets só existem como .ase e são
# gerados no build do jogo (core/assets-src). Ver FONTES_V5.md.
# Children of Solarus (dados CC-BY-SA 4.0; créditos por arquivo em license.txt): sprites com animações (.dat) e mapas do Solarus
fetch solarus https://github.com/solarus-games/children-of-solarus 4d495304f3960bfbfbe1c6f2b003773f6adbfd6e \
  '/data/sprites/' '/data/tilesets/' '/data/maps/' '/data/enemies/*.dat' '/license.txt' '/readme.md'
