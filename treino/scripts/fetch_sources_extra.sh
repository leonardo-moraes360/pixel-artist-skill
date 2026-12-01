#!/usr/bin/env bash
# Fontes extras do dataset pixely v2 (animais, antropomórficos, resolução alta), em commits FIXOS.
# Uso: ./fetch_sources_extra.sh [raw_extra_dir]. Licenças e contagens: raw_extra/RELATORIO.md.
set -euo pipefail
RAW="${1:-raw_extra}"; mkdir -p "$RAW"
fetch() {  # nome url sha [sparse...]
  local name=$1 url=$2 sha=$3; shift 3
  if [ -d "$RAW/$name/.git" ]; then echo "ok: $name já existe"; return; fi
  git init -q "$RAW/$name"; git -C "$RAW/$name" remote add origin "$url"
  if [ $# -gt 0 ]; then git -C "$RAW/$name" sparse-checkout set --no-cone "$@"; fi
  git -C "$RAW/$name" fetch -q --depth 1 --filter=blob:none origin "$sha"
  git -C "$RAW/$name" checkout -q FETCH_HEAD
  echo "ok: $name @ $sha"
}
LIC=('/COPYING*' '/LICENSE*' '/ART_LICENSE*' '/**/*.license' '/README*' '/_info.cfg' '/*.pbl')

# Dungeon Crawl Stone Soup, repositório principal (tiles atuais; CC0 salvo a lista de licença desconhecida)
fetch crawl_main https://github.com/crawl/crawl 93133b0ba98d222de2390e0e3cf5fc70dedf0bd2 \
  '/crawl-ref/source/rltiles/mon/' '/crawl-ref/source/rltiles/player/base/' '/crawl-ref/source/rltiles/*.md' \
  '/crawl-ref/source/rltiles/*.txt' '/crawl-ref/docs/license/' '/LICENSE*' '/crawl-ref/LICENCE*' '/crawl-ref/source/rltiles/README*'

# Cataclysm DDA: outros tilesets do mesmo commit já usado no v2 (só monstros mon_*)
fetch cdda_extra https://github.com/I-am-Erk/CDDA-Tilesets eab55f0e2e4686345e1fbc4b1ce8f2bb1b459bed \
  '/gfx/*/**/mon_*.png' '/gfx/*/*.txt' '/gfx/*/*.md' '/gfx/*/LICENSE*' '/LICENSE.txt' '/README.md'

# Add-ons do Battle for Wesnoth (servidor exige GPL v2+ ou CC BY-SA declarado; cada repo tem COPYING/LICENSE próprio)
fetch wes_war_of_legends https://github.com/knyghtmare/War_of_Legends 9ef02e80dd2820a0210426b475a43ab88462dce2 '/**/images/units/' "${LIC[@]}"
fetch wes_loti https://github.com/Dugy/Legend_of_the_Invincibles eec6b77233fb0e51826e5f255be9a45f94fcae4f '/**/images/units/' "${LIC[@]}"
fetch wes_archaic_era https://github.com/doofus-01/wesnoth-Archaic_Era 726a3bbd353730fd1f59749085dc556e5a024db6 '/**/images/units/' "${LIC[@]}"
fetch wes_flight_freedom https://github.com/cooljeanius/Flight_Freedom 9c18b7455fc2121c73eb30e41805ea21e7c5881a '/**/images/units/' "${LIC[@]}"
fetch wes_aria https://github.com/knyghtmare/wesnoth-Aria_of_the_Dragon_Slayer 8c0514c97a51cd7a95fcab88041756b452f9aa31 '/**/images/units/' "${LIC[@]}"
fetch wes_song_winds https://github.com/knyghtmare/wesnoth-A_Song_of_the_Winds 5be1326ef16774547a5e6b2a04fb518cd8e39477 '/**/images/units/' "${LIC[@]}"
fetch wes_war_jewel https://github.com/knyghtmare/wesnoth-War_of_the_Jewel 47d27590798c26c98f1af12c9ece9a198081aef4 '/**/images/units/' "${LIC[@]}"
fetch wes_anlera https://github.com/rwallac/ANLEra 0dd745cd792c5bb612733e23e2170fd49845b1a9 '/**/images/units/' "${LIC[@]}"
fetch wes_after_storm https://github.com/project-ethea/After_the_Storm 4a5727caa06ec70c4985c7c04fa70bb781fe3b2e '/**/images/units/' "${LIC[@]}"
fetch wes_iftu https://github.com/project-ethea/Invasion_from_the_Unknown 6394b706f5f863a24b916a1a4d7a571119c27c0c '/**/images/units/' "${LIC[@]}"
fetch wes_rootless https://github.com/AnekronCZ/The_Rootless ba85f943d94304606f14ecdf7680e7db32236867 '/**/images/units/' "${LIC[@]}"
fetch wes_ashen_hearts https://github.com/knyghtmare/Ashen_Hearts 40557db65a9889bec01b8d6b6a9d9f9b61855a16 '/**/images/units/' "${LIC[@]}"
fetch wes_wild_frontiers https://github.com/virtualghetto/Wild_Frontiers 577dc2ecbf8695e2fd4030faad8362173277f8b2 '/**/images/units/' "${LIC[@]}"
fetch wes_new_order https://github.com/nemaara/A_New_Order f1188a12f25549917f67b8f8d1f5b1fc1817460e '/**/images/units/' "${LIC[@]}"
fetch wes_terrador https://github.com/cooljeanius/The_War_of_Terrador 3af58ef44edaee5f98fe4957a692595d13ff78d2 '/images/Birilaz/' '/images/Terradorians/' '/images/Xylash/' '/images/Zederians/' "${LIC[@]}"
fetch wes_eom https://github.com/sevu/EoM ffdd92badcc077153a88910c840529a3c70f32ab '/images/celestials/' '/images/devlings/' '/images/elementals/' "${LIC[@]}"
fetch wes_eoma_resources https://github.com/inferno8/wesnoth-Era_of_Magic_Resources a8ef3de2c0df011d4c53808d783530a6e418e2eb '/**/units/' "${LIC[@]}"
fetch wes_marinaccio_dragons https://github.com/slavrenyuk/Rich_Marinaccios_Dragons e95fd9190bd6267554f7bc32041c54da458718be '/**/units/' "${LIC[@]}"
fetch wes_tales_of_two https://github.com/Ley-line/Tales_of_Two 5c85b035b0b66d50902a08e09431d7390ff2c740 '/**/units/' "${LIC[@]}"
fetch wes_german_era https://github.com/Refumee/TBfW_German_Community_Era 035bc08f6457439fac01f86712c374d4de05c041 '/**/units/' "${LIC[@]}"
fetch wes_ilthan https://github.com/Tinend/Wesnoth-Era-of-Ilthan efb48f8bfa8c6296764c1892a2806dea10a9e8a6 '/**/units/' "${LIC[@]}"
fetch wes_idaamub https://github.com/rodolphecombe/idaamub dd09c77e9f2224c410c81eac1df96092bce6fb7a '/**/units/' "${LIC[@]}"
fetch wes_earths_gut https://github.com/cooljeanius/The_Earths_Gut 37e5e81660c795422dbd04e981843645835ed9b6 '/**/units/' "${LIC[@]}"
fetch wes_revenge https://github.com/rps29/wesnoth-campaign-the-revenge 3a2e6c85af847df69e4a4321d54cb62e661a76ea '/**/units/' "${LIC[@]}"
fetch wes_unstoppable_legion https://github.com/cooljeanius/The_Unstoppable_Legion 689827c5a4e0ecfd3b3f96896bc71007299233d0 '/**/units/' "${LIC[@]}"
