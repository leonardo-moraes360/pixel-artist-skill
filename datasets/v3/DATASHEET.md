# Datasheet: dataset pixely v3

## Motivação
O crítico do pixely v0.2 só tinha visto sprites transparentes. Em cena, tile e fundo opacos a classe `limpo` saía da
distribuição (0,06–0,10 em cena limpa), e o v2 tinha quase nada de tile (160), UI (101), retrato (39) e cenário (426).
O v3 amplia o dataset com material de licença aberta por item, puxa para cima tiles, terreno, UI, efeitos, props e
cenas opacas (inclusive recortes de mapas renderizados), e marca por item se a imagem é opaca e se é pixel art
estrita. Com isso o crítico passa a servir de guarda de higiene em sprites **e** em imagens opacas.

## Composição
- **89.813 itens** (imagens distintas de origem: quadro, sprite, tile, recorte de mapa ou fundo; aumentação não conta),
  9.053 grupos. A meta era 100 mil: **não atingida**, e o motivo vem a seguir.
- O pool coletado tem **141.215 itens distintos e licenciados** (`raw_v3/pool/pool.csv`). A seleção final corta 51 mil
  para cumprir a regra de mistura, animal + antropomórfico ≥ 25%: há 22.456 itens dessas duas categorias no pool inteiro,
  o que limita o total a 22.456 / 0,25 ≈ 89,8 mil. Antes desse corte, cada pacote/fonte fica limitado a 4.000 itens por
  categoria (exceto animal e antropomórfico). Só `lpc-mountains` tinha 20 mil tiles de transição gerados.
  Para gerar o dataset com outra mistura, rode `build_v3.py seleciona` com outro `MIN_AA`/`MAX_POR_FONTE`.
- `animal` + `antropomorfico` = 22.456 (**25,0%**). Atenção: 12.384 dos antropomórficos (55% do eixo) são personagens
  compostos do LPC com cabeça de animal (`lpc_v3`). São pixel art legítima, mas pouco diversa: 10 tipos de cabeça.
- **Opacos: 21.406 (23,8%)**. São 16.904 tiles, 2.154 props, 1.090 UI, 648 cenas/fundos, 352 efeitos, 73 retratos etc.
  Coluna `opaco` (≥ 98% dos pixels opacos) e coluna `tipo` (`sprite` 68.881, `tile` 20.254, `cena` 678).
- **Pixel art estrita** (coluna `pixel_estrito`): 88.283. Os 1.530 itens marcados 0 vêm todos do v2 (unidades de add-ons
  do Wesnoth pintadas/renderizadas, com milhares de cores). Ficaram no dataset para preservar o v2, mas o crítico não
  treina com eles. Nenhum item novo com marca 0 entrou.
- O **v2 inteiro está contido** no v3 com o mesmo split (coluna `id_v2`). Os ids do v3 são `000000`–`015837` para o v2,
  na mesma ordem.

| fonte | personagem | npc_monstro | prop | tile | efeito | ui | retrato | cenario | animal | antropomorfico | total | opacos |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| oga (80 pacotes) | 2475 | 1519 | 11588 | 12716 | 1343 | 719 | 0 | 64 | 2861 | 0 | 33285 | 15058 |
| lpc_v3 | 2296 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 12384 | 14680 | 0 |
| wesnoth_addons | 4296 | 4061 | 137 | 0 | 0 | 0 | 0 | 0 | 923 | 2228 | 11645 | 0 |
| wesnoth | 3696 | 1094 | 247 | 0 | 0 | 0 | 0 | 0 | 692 | 1480 | 7209 | 0 |
| superpowers | 964 | 895 | 279 | 0 | 345 | 41 | 39 | 533 | 0 | 0 | 3096 | 438 |
| opengfx | 0 | 0 | 924 | 1330 | 0 | 607 | 76 | 0 | 0 | 0 | 2937 | 115 |
| crawl_main | 4 | 754 | 534 | 557 | 154 | 713 | 0 | 3 | 96 | 109 | 2924 | 1076 |
| tuxemon_v3 | 0 | 0 | 924 | 1330 | 0 | 0 | 0 | 227 | 0 | 0 | 2481 | 1589 |
| crawl | 83 | 542 | 759 | 644 | 125 | 225 | 0 | 0 | 80 | 16 | 2474 | 758 |
| cdda_v3 | 3 | 1 | 924 | 1330 | 95 | 0 | 7 | 0 | 0 | 0 | 2360 | 1130 |
| pixel_dungeon | 339 | 245 | 297 | 645 | 1 | 50 | 0 | 4 | 160 | 129 | 1870 | 736 |
| lpc | 530 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 580 | 1110 | 0 |
| cdda_extra | 76 | 703 | 0 | 0 | 0 | 0 | 0 | 0 | 272 | 25 | 1076 | 1 |
| mindustry | 0 | 142 | 574 | 126 | 0 | 45 | 0 | 0 | 0 | 0 | 887 | 307 |
| cdda | 23 | 479 | 0 | 0 | 0 | 0 | 0 | 0 | 315 | 4 | 821 | 0 |
| freeciv | 127 | 0 | 148 | 269 | 4 | 176 | 0 | 0 | 0 | 0 | 724 | 198 |
| tuxemon | 0 | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 92 | 10 | 120 | 0 |
| wesnoth_v3 | 0 | 0 | 31 | 83 | 0 | 0 | 0 | 0 | 0 | 0 | 114 | 0 |

As fontes `crawl`, `superpowers`, `lpc`, `wesnoth`, `cdda`, `cdda_extra`, `crawl_main`, `wesnoth_addons` e `tuxemon` são as do
v2: o v2 inteiro mais o que os CAPS do v2 cortavam e, em `crawl_main` e `wesnoth_addons`, material novo do mesmo
repositório ou de 21 add-ons novos (ver `FONTES_V3.md`).

| categoria | treino | validação | teste | total | v2 |
|---|---|---|---|---|---|
| personagem | 10473 | 2137 | 2302 | 14912 | 4369 |
| npc_monstro | 7465 | 1664 | 1324 | 10453 | 3975 |
| prop | 11810 | 3272 | 2284 | 17366 | 722 |
| tile | 13358 | 2607 | 3065 | 19030 | 160 |
| efeito | 1683 | 115 | 269 | 2067 | 374 |
| ui | 2001 | 485 | 90 | 2576 | 101 |
| retrato | 87 | 18 | 17 | 122 | 39 |
| cenario | 586 | 155 | 90 | 831 | 426 |
| animal | 3863 | 1021 | 607 | 5491 | 2248 |
| antropomorfico | 11850 | 2500 | 2615 | 16965 | 3424 |
| **total** | 63176 | 13974 | 12663 | 89813 | 15838 |

| tipo | treino | validação | teste | total |
|---|---|---|---|---|
| sprite | 48277 | 11149 | 9455 | 68881 |
| tile | 14432 | 2687 | 3135 | 20254 |
| cena | 467 | 138 | 73 | 678 |

| modo (rótulo fraco) | treino | validação | teste | total |
|---|---|---|---|---|
| chibi | 17414 | 2784 | 3927 | 24125 |
| realista | 44443 | 10796 | 8633 | 63872 |
| hiper_realista | 1319 | 394 | 103 | 1816 |

| resolução | treino | validação | teste | total |
|---|---|---|---|---|
| baixa (≤32) | 34626 | 7325 | 7235 | 49186 |
| media (≤64) | 24498 | 5677 | 4871 | 35046 |
| alta (>64) | 4052 | 972 | 557 | 5581 |

## Coleta (versões fixadas)
- `fetch_sources.sh` e `fetch_sources_extra.sh` (fontes do v2), `fetch_sources_v3.sh` (git sparse checkout com commits
  fixados; só PNG, JSON, TMX/TSX e texto) e `oga_fetch.py oga_lista_v3.txt` (OpenGameArt; sha256 por arquivo em
  `raw_v3/oga/manifest.json`). Licença, commit e motivo de cada fonte: `FONTES_V3.md`.
- Construção:
  ```bash
  python3 -I build_v3.py coleta raw raw_extra raw_v3 raw_v3/pool --v2 data_v2      # pool (dedup + filtros)
  python3 -I build_v3.py seleciona raw_v3/pool data_v3 --v2 data_v2                # mistura + split
  python3 -I atribuicoes.py data_v3 && python3 -I contato.py data_v3 --n 192
  ```
  O pool desta versão foi montado em fases: `coleta` completa, depois `--anexar` com `--so lpc_v3` (`--lpc-n 1100
  --lpc-ini 300`, `--lpc-n 650 --lpc-ini 1400`), `--refazer oga --so oga` (depois da correção da cor-chave magenta) e
  `--refazer tuxemon_v3 --so tuxemon_mapas,tuxemon_tiles,wesnoth_addons_v3`. Repetir a sequência reproduz o pool.

## Pré-processamento
1. Alfa binarizado (≥128) e escala nativa (desfaz ampliação inteira por nearest), como no v2. Folhas antigas do
   OpenGameArt com magenta (255,0,255) como cor-chave têm o magenta tratado como transparente. No OpenGFX, o índice 0 da
   paleta é transparente.
2. Fatiamento: componentes conexos (folhas de sprite), grade da folha (tilesets: 16 ou 32 px, margem de 1 px detectada),
   grades dos `.spec` (Freeciv), caixas azuis (OpenGFX), variações lado a lado (CDDA, pela largura do tile da pasta).
3. **Mapas Tiled do Tuxemon**: cada mapa é renderizado com todas as camadas visíveis (flip/rotação respeitados) e cortado em
   janelas de 12×12 tiles (192 px) sem sobreposição, até 12 por mapa. A janela só entra se todo tile de toda camada vier
   de um tileset permitido, se ela estiver 100% opaca e se nenhuma cor cobrir mais de 60% dela (janela só de grama sai).
4. Filtros: 8–256 px por lado (cenas até 1024), ≥40 px opacos, ≥3 cores. **Pixel art estrita** para todo item novo:
   alfa parcial em ≤5% dos pixels na origem e paleta ≤256 cores, sem ter ao mesmo tempo >64 cores e >0,25 cor por pixel
   (cena: ≤512 cores). Esse filtro tirou 28 mil candidatos: render 3D, pintura digital, terreno pintado do Wesnoth.
5. Dedup: hash exato e dHash 8×8 + tamanho entre grupos diferentes, contra todo o pool (o v2 vem primeiro). Foram
   75,8 mil duplicatas exatas e 24,7 mil quase-duplicatas descartadas, contando todas as fases de coleta.

## Rótulos
- Categoria por regra de fonte/pasta/nome, as mesmas 10 do v2. Tiles opacos de terreno são `tile`. Fundos, parallax e
  recortes de mapa são `cenario`. Peças parcialmente transparentes de tileset viram `prop`. Revisão visual nas folhas de
  contato `contato/`, sem revisão item a item: nos pacotes do OpenGameArt sobra ruído de rótulo (algumas peças de
  tileset em `ui`/`personagem` pelo nome da pasta, tiles de borda em `prop`).
- `modo` continua rótulo fraco por fonte: chibi (Superpowers, Tuxemon, BrownLikeBears, Pixel Dungeon, Mindustry, Kenney e
  a maior parte do OpenGameArt 16 px) e realista (LPC, Crawl, CDDA, Wesnoth, OpenGFX, Freeciv). `hiper_realista` só vem do
  Wesnoth, pela regra do v2.
- `opaco`, `tipo` e `pixel_estrito` são deterministas (ver acima).

## Splits
- Por grupo (folha, unidade, personagem composto, pacote/folha do OpenGameArt, mapa), estratificado pela categoria
  dominante do grupo, ~70/15/15.
- **Grupos que existiam no v2 mantêm o split do v2**, então todos os 15.838 itens do v2 ficam no mesmo split. O
  material novo de um grupo antigo (por exemplo, quadros a mais de uma unidade do Wesnoth) segue o split do grupo.
- Mesmo objeto em tilesets diferentes do CDDA = mesmo grupo (`cdda/<nome>`). Mapas do Tuxemon: grupo = família do mapa
  (primeiro token do nome), porque mapas irmãos repetem trechos. Folhas do Pixel Dungeon e do Shattered com o mesmo
  nome caem no mesmo grupo (redesenhos).

## Vieses e limitações conhecidos
- **Meta de 100 mil não atingida** (89.813), pela regra de 25% de animal + antropomórfico. Sem ela, o pool tem 141 mil.
- **Antropomórficos dominados pelo LPC composto** (12.384 de 16.965), pouco diversos. Fora o LPC, animal + antropomórfico
  aberto e de pixel art estrita é escasso: Wesnoth, CDDA, Crawl, DawnLike e alguns pacotes LPC de animais.
- **Cenas opacas continuam poucas** (678 do tipo `cena`, 831 itens em `cenario`). O opaco do dataset é sobretudo tile
  (16.904). Mapas renderizados só saem do Tuxemon, porque os outros mapas abertos encontrados dependem de tilesets com
  licença fora da lista ou de arte pintada.
- OpenGameArt é 37% do dataset, e cada pacote tem estilo próprio (DawnLike, LPC, Kenney 1-bit...). A seleção nivela as
  cotas entre fontes, mas o estilo "16 px de roguelike" pesa.
- `retrato` segue minúsculo (122).
- Ruído de rótulo nos pacotes do OpenGameArt (regra por nome de pasta e por opacidade).
- Versionamento (decisão do dono): o git guarda só `metadata.csv`, os documentos e os scripts. `images/` (~370 MB) e
  `contato/` ficam fora (.gitignore) e são reconstruídos com `fetch_sources_v3.sh`, `oga_fetch.py` e `build_v3.py`
  (commits e sha256 fixados por fonte em `FONTES_V3.md`).

## Licenças
Ver `ATRIBUICOES.md` e as colunas `licenca`, `autoria`, `url`, `versao` e `extra` do `metadata.csv`. Licenças presentes:
CC0, CC BY 3.0/4.0, OGA-BY 3.0, CC BY-SA 3.0/4.0 e GPL 2.0/2.0+/3.0. Nenhum item NC ou ND. Itens CC BY-SA e GPL exigem
atribuição e redistribuição pela mesma licença (LPC, Wesnoth, CDDA, Tuxemon, Pixel Dungeon, Mindustry, OpenGFX, Freeciv e
boa parte do OpenGameArt). Pacotes multilicenciados do OpenGameArt (licenças separadas por `;`) podem ser usados sob
qualquer uma delas.
