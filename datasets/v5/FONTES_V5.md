# Fontes do pixely v5: o que entrou, o que ficou de fora e por quê

O v5 parte do pool do v4 (248.542 itens, `raw_v4/pool`, copiado para `raw_v5/pool`) e acrescenta material em três
focos: **personagens de várias raças** fora do LPC, **cenas opacas** (mapas Tiled e do Solarus renderizados) e
**animações** (quadros de folhas de sprite com animação, direção e índice do quadro na coluna `extra`).

Política de licenças: a do v4 (CC0, CC BY, CC BY-SA, OGA-BY, GPL 2/3, MIT, Unlicense, 0BSD, WTFPL, Apache-2.0, BSD,
Zlib, ISC, LGPL, AGPL, EUPL, MPL). NC e ND seguem fora, assim como domínio público sem licença (a política não o lista),
GFDL sozinha e licença desconhecida (`???`, "missing license").

**Regra nova do v5 contra arte gerada por IA:** em projeto ainda ativo, o commit fixado é o último anterior a
2023-01-01, antes de geradores de imagem virarem ferramenta comum. No Commons vale o primeiro upload anterior a
2023-01-01, sem categorias de IA. Nenhum dataset sintético entra no treino.

## Fontes novas

Licença **por arquivo** sempre que o projeto a publica. O arquivo sem entrada (ou com licença fora da política) fica de
fora. Todas as fontes vêm de `fetch_sources_v5.sh` (sparse checkout, só PNG/XML/TMX/TSX/JSON/.dat/texto, commit fixo).

| fonte (`fonte`) | repositório @ commit | licença | o que entrou |
|---|---|---|---|
| `stendhal` | arianne/stendhal @ 008c251d (2022-12-31) | por arquivo em `doc/sources/graphics-*.txt` (OGA-BY, CC BY, CC BY-SA, CC0, GPL) | NPCs e monstros de ~40 raças (humano, elfo, elfo negro, anão, gnomo, goblin, orc, amazona, kobold, homem-rato, homem-sapo, minotauro, morto-vivo, demônio, troll, ogro, gigante etc.), folha 3 × 4 (andar: 3 quadros × 4 direções); recortes de mapas Tiled |
| `mana_tmwa` | themanaworld/tmwa-client-data @ 85390d33 | por arquivo em `license.md`; `license-missing` fica de fora | monstros, NPCs e raças jogáveis; ações e direções do XML do sprite; mapas Tiled |
| `mana_evol` | gitlab.com/evol/clientdata @ 00c57198 (2020-12-29) | por arquivo em `LICENSE` | idem (raças: humano, elfo, orc, ukar, demônio, tritan, raijin...) |
| `mana_tmw2` | gitlab.com/TMW2/clientdata @ 9e151abe (2022-12-25) | por arquivo em `LICENSE`; não listado = GPL-3 (regra do próprio LICENSE) | idem |
| `mana_sourceoftales` | gitlab.com/tales/sourceoftales @ 516b33a3 (2022-05-25) | CC BY-SA 3.0 + GPL-3 (`COPYING.txt`), autoria por arquivo em `AUTHORS.txt` | monstros, NPCs; mapas Tiled |
| `browserquest` | mozilla/BrowserQuest @ af32d247 (2012) | conteúdo CC BY-SA 3.0 (README) | personagem com 6 armaduras, NPCs e monstros com ataque/andar/parado em 3 direções; recortes do mapa do mundo. Fora: nyan cat, octocat, "rick" e firefox (personagens/marcas de terceiros) |
| `remixed` | NYRDS/remixed-dungeon @ df68a8ab (2022-12-25) | GPL-3.0 (repositório) | mobs e NPCs com parado/andar/ataque/morte (`spritesDesc/*.json`); mapas Tiled |
| `crossfire` | crossfire-projects/crossfire-arch @ a2e1728f (2022-12-17) | **só** arquivos com sidecar `<nome>.LICENSE` (CC BY, CC BY-SA, CC0, GPL) | monstros e raças jogáveis, um quadro por PNG |
| `solarus` | solarus-games/children-of-solarus @ 4d495304 (2018) | dados CC BY-SA 4.0 (`license.txt`; créditos por arquivo no mesmo arquivo) | herói (túnicas), NPCs, inimigos, animais e insetos com animações em 4 direções (`.dat`); mapas do Solarus renderizados |
| `commons` | Wikimedia Commons, páginas `/wiki/` (robots.txt bloqueia `/w/api.php`) | por arquivo (modelos de licença da página): CC0, CC BY, CC BY-SA, GPL | 380 itens de 222 arquivos (ícones de RPG de 7Soul1, itens, personagens, GIFs animados quadro a quadro) |

Itens por fonte e por foco: tabela em `DATASHEET.md` (16.879 novos: 12.160 quadros de personagem das fontes de jogo +
119 do Commons, 1.116 de animal, 3.212 cenas; 13.456 quadros com animação).

### Wikimedia Commons
`commons_fetch.py` lê só `/wiki/Category:` e `/wiki/File:` a 1 req/s, porque o robots.txt bloqueia `/w/` e `/api/`.
A paginação das categorias (`/w/index.php`) também é bloqueada: 358 arquivos de categorias com mais de 200 itens não
foram listados. Os originais vêm de `upload.wikimedia.org`, que responde 429 a robô sem contato. O User-Agent leva só o
link público do repositório (aprovado pelo dono), e o crawler respeita 429 + Retry-After.
- Das 1.017 imagens PNG/GIF de 50 categorias de pixel art, 557 passaram em licença, data (primeiro upload antes de
  2023-01-01, sem categoria de IA) e categoria. Saíram 383 com upload em 2023 ou depois, 55 com licença fora da
  política (domínio público, GFDL sozinha, "Attribution") e 22 em categorias excluídas (sprites de jogos comerciais,
  "Pre-rendered sprites").
- No gerador entram só arquivos listados a partir de categorias de sprite, ícone ou "X em pixel art" (`CM_ORIGEM`). As
  categorias genéricas ("Art at pixel scale", por profundidade de cor) traziam fotos pontilhadas, capturas, diagramas
  e glifos.
- Também saem: arquivos com dithering, foto, captura, diagrama, mapa, fonte ou meme no nome ou nas categorias, e todo
  item opaco (no Commons, quase sempre retrato de pessoa real, pintura ou tela de interface).
- Pixel art ampliada por fator não inteiro é reduzida pela grade estimada (`desamplia_grade`, aceita se a reconstrução
  bate em ≥ 97% dos pixels). Arte desenhada direto em alta resolução (> 256 px) sai pelo limite de tamanho do build
  (938 quadros, sobretudo GIFs de personagem de 900 × 400).
- Categoria por regra sobre título + categorias: rótulo fraco, sobretudo `ui` (210) e `personagem` (119).

### Como as cenas são feitas
- Mapas Tiled ortogonais (`fontes_v5.mapa_janelas`): todas as camadas visíveis, exceto colisão/lógica/objetos e
  camadas semitransparentes; tiles maiores que a grade (árvores, casas) ancorados no canto inferior esquerdo, como no
  Tiled; flip e rotação respeitados; tilesets de lógica do editor (`logic`, `placeholder`, `plain_colors`...) nunca
  entram. Uma janela de 256 px só sai se **todo** tile de toda camada que cai nela vier de tileset com licença aceita,
  se ela for 100% opaca, se tiver estrutura (≥ 8 pilhas de tiles distintas, a dominante ≤ 55%), se nenhuma cor
  cobrir mais de 35% e se o vazio escuro (cavernas, fora do mapa) for ≤ 8%. Até 12 janelas por mapa, sem sobreposição,
  das mais variadas para as menos.
- O build só aceita cena com ≤ 512 cores (pixel art estrita). Janela de 256 px que passa disso é dividida em 4
  quadrantes de 128 px, e entra o quadrante que respeita o limite e ainda tem estrutura (`cena_partes`). Em seguida,
  `cena_informativa` exige ≥ 4 cores médias distintas entre os blocos de 16 px, a dominante ≤ 70% (tira chão liso). A
  regra foi aplicada também ao pool já coletado (1.436 recortes saíram).
- Mapas do Solarus: tiles e `dynamic_tile` de cada camada sobre a cor de fundo do tileset; a janela com mais de 10% de
  cor de fundo (área sem tile) sai.
- Grupo de split da cena: família/pasta do mapa, para trechos vizinhos ficarem no mesmo split.
- Obra composta: a coluna `licenca` de uma cena lista **todas** as licenças dos tilesets usados, e todas valem ao
  mesmo tempo (diferente de um arquivo multilicenciado, em que vale qualquer uma).

### Animações (`extra`)
`anim=<andar|parado|ataque|morte|magia|...>;dir=<frente|costas|esquerda|direita|frente_esquerda|...|unica>;quadro=<i>;folha=<png>`
(+ `indice=` na grade da folha quando o XML/JSON o dá). `frente` = virado para a câmera (baixo). Todos os quadros e
direções de um personagem ficam no mesmo grupo (`stendhal/<nome>`, `mana/<nome do png>`, `browserquest/<id>`,
`remixed/<mob>`, `solarus/<sprite>`, `crossfire/<arquétipo>`). Na família ManaPlus o grupo é o nome do PNG, então o
mesmo personagem em TMW, Evol e TMW2 cai num grupo só. O Remixed não tem direção (`dir=direita`, como no Pixel Dungeon);
no BrowserQuest a esquerda é a direita espelhada pelo jogo e não está na folha.

## Fontes tentadas e não usadas

| fonte | motivo |
|---|---|
| Pixel Wheels (agateau/pixelwheels) | Pistas em Tiled e assets CC BY-SA 4.0, mas os PNGs dos tilesets não estão no repositório: são gerados de `.ase` no build |
| Crossfire sem sidecar | O repositório de arquétipos não tem arquivo de licença. Só a arte com `<nome>.LICENSE` entra (52 sidecars dizem "unknown", 12 "public domain": fora) |
| Lix (SimonN/LixD, CC0) | Licença ok, mas o material é terreno (fora dos focos) e uma folha só de personagem; adiado |
| C-Dogs SDL, OpenSurge, exemplos do Tiled | Licença por arquivo, mas o conteúdo é sobretudo prop/UI (fora dos focos) ou o volume não justifica |
| Hedgewars, Freedroid RPG, Flare, Widelands, FreeCol | Arte renderizada em 3D ou pintada, ou licença de arte ambígua |
| `jainr3/diffusiondb-pixelart` (HF) | DiffusionDB é saída do Stable Diffusion: gerado por IA |
| `bghira/free-to-use-pixelart` (HF) | Raspado do PixilArt, cujo robots.txt declara `Content-Signal: ai-train=no`. O "MIT" é declaração do coletor, não dos autores |
| `ebrahimelgazar/pixel-art` (Kaggle) | "Coletado de um jogo online" não identificado; Apache-2.0 declarado pelo uploader, sem cadeia até o autor; JPEG 16×16 (com perda, não é pixel art estrita) |
| Tag `pixel-art` do Hugging Face | Quase tudo sintético (cópias do `pixel-art-atlas-1.4m` gerado com Krea, `azygod/pixelart-172k`, `CDS899/...-synthetic-925k`), ripado de jogo comercial (Pokémon, Spriters Resource, Mother 2, Minecraft) ou reempacotamento do LPC que já está no dataset. Nenhum tem licença por item rastreável até o autor |
| PixelGPT 24×24 (unstonio.itch.io, pago) | A página declara "synthetic, AI-assisted pixel-art dataset" (divulgação de IA do itch.io: "AI Assisted: Graphics"); a licença proíbe redistribuir parte substancial |
| arXiv 2208.06413 (Tiny Hero, RPG Maker 2000/XP/VX Ace) | Sem fonte nem licença declaradas; o material de RPG Maker vem de software comercial |
| RPG Maker, Spriters Resource, ripagens em geral | Arte de jogos comerciais |

Os vetos do v4 continuam: OpenGameArt (robots.txt bloqueia bots de IA), itch.io, Pixabay, Vecteezy, Freepik,
pixelrepo e freepixel (ver `data_v4/FONTES_V4.md`).
