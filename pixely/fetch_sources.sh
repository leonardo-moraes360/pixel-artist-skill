#!/usr/bin/env bash
# Baixa as fontes do dataset pixely em commits FIXOS (reprodutível). Uso: ./fetch_sources.sh [raw_dir]
set -euo pipefail
RAW="${1:-raw}"; mkdir -p "$RAW"
fetch() {  # nome url sha [sparse...]
  local name=$1 url=$2 sha=$3; shift 3
  if [ -d "$RAW/$name/.git" ]; then echo "ok: $name já existe"; return; fi
  git init -q "$RAW/$name"; git -C "$RAW/$name" remote add origin "$url"
  if [ $# -gt 0 ]; then git -C "$RAW/$name" sparse-checkout set --no-cone "$@"; fi
  git -C "$RAW/$name" fetch -q --depth 1 --filter=blob:none origin "$sha"
  git -C "$RAW/$name" checkout -q FETCH_HEAD
  echo "ok: $name @ $sha"
}
fetch crawl_tiles https://github.com/crawl/tiles a6ea1655db5c044829d9eea19a232fa6fcac87b0
fetch superpowers https://github.com/sparklinlabs/superpowers-asset-packs e8674a03ab4456802f71f848c4df79eccca23f7a \
  '/medieval-fantasy/' '/ninja-adventure/' '/prehistoric-platformer/' '/rpg-battle-system/' '/space-shooter/' '/top-down-shooter/' '/backgrounds/' '/LICENSE.txt'
fetch lpc https://github.com/LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator 86a3719ee4a7e2e9fb27c7c152e29a741d3e930a \
  '/spritesheets/body/bodies/*/walk.png' '/spritesheets/head/heads/human/*/walk.png' '/spritesheets/hair/**/walk.png' \
  '/spritesheets/torso/**/walk.png' '/spritesheets/legs/**/walk.png' '/spritesheets/feet/**/walk.png' '/CREDITS.csv' '/LICENSE'
