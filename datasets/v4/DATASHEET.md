# Datasheet: pixely dataset v4

## Motivação
Treinar o pixely v0.4 (crítico multirrótulo condicionado ao realismo, categoria e modo) com pelo menos 200 mil itens de
pixel art com licença aberta por item. O v3 parava em 89.813 itens por causa da regra de mistura do dono (animal +
antropomórfico ≥ 25%); no v4 essa regra sai da seleção e vai para o sampler do treino.

## Composição
**248.542 itens** (15.838 do v2, com o mesmo split, + 232.704 novos), em **24.043 grupos**. Split por grupo: treino
188.954, validação 27.335, teste 32.253.

| origem | itens |
|---|---|
| pool do v3 sem os limites de mistura | 141.215 |
| add-ons do servidor oficial do Wesnoth (475 add-ons, 2.629 grupos) | +58.209 |
| ContentDB do Luanti (de 3.333 pacotes baixados) | +49.118 |

| fonte | itens | | categoria | itens |
|---|---|---|---|---|
| wesnoth_addons (v2 + v3 + v4) | 72.923 | | prop | 66.968 |
| oga (OpenGameArt, 87 pacotes do v3) | 57.573 | | tile | 64.865 |
| contentdb | 49.118 | | personagem | 53.153 |
| cdda_v3 | 15.038 | | antropomorfico | 29.745 |
| lpc_v3 | 14.818 | | npc_monstro | 18.793 |
| opengfx | 8.528 | | animal | 7.964 |
| tuxemon_v3 | 7.969 | | ui | 3.644 |
| wesnoth | 7.359 | | efeito | 2.457 |
| outras (superpowers, crawl_main, crawl, pixel_dungeon, lpc, cdda_extra, mindustry, cdda, freeciv, tuxemon, wesnoth_v3) | 15.216 | | cenario | 831 |
| | | | retrato | 122 |

- Tipo: sprite 180.039, tile 67.825, cena 678. Opacos: 71.466 (28,8%).
- Resolução: baixa 141.463, média 92.676, alta 14.403. Modo: realista 210.999, chibi 31.801, hiper_realista 5.742.
- Animal + antropomórfico: 37.709 (15,2%); o sampler do treino leva a fração nos lotes a 25%.

## Coleta
- **ContentDB** (`contentdb_fetch.py`): API pública (3.523 pacotes com detalhe lido), zip da release dos 3.333 pacotes
  com licença de mídia aceita e sem `ai_disclosure = GENERATED`, 3 conexões com ≥ 1 s entre requisições, sha256 do zip
  na coluna `versao`. Foram extraídos 219.391 PNGs. Descartes na coleta: tamanho 23.026, poucas cores 18.220,
  vazio 1.407, não estrito 32.259, duplicata exata 23.776, duplicata dHash 5.297. Também saem atlas de UV de modelo 3D
  (várias ilhas sem uma dominante), peles de personagem e mob, fundos de menu e capturas de tela.
- **Add-ons do Wesnoth** (`wesnoth_addons_fetch.py`): índice das séries 1.14–1.20 do servidor oficial, `.tar.bz2` de
  1.336 add-ons (vence a série mais nova), só PNGs de `units/` e arquivos de licença, 1 req/s; 282 mil PNGs. Descartes:
  não estrito 47.420, duplicata dHash 55.278, duplicata exata 40.929, tamanho 412, poucas cores 617, fragmento 1.115.
  Mesmo pipeline de unidades do v2/v3 (filtro NC/ND por ART_LICENSE, recoloração de time, até 32 quadros por unidade e
  64 para animal e antropomórfico).
- Fontes pedidas e não usadas (termos proíbem crawler ou treino, ou falta licença aberta por item): ver `FONTES_V4.md`.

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
   (cena: ≤512 cores). Esse filtro tirou 28 mil candidatos no v3 e mais 79.679 no v4 (ContentDB e add-ons): render 3D,
   pintura digital, texturas fotográficas.
5. Dedup: hash exato e dHash 8×8 + tamanho entre grupos diferentes, contra todo o pool (o v2 vem primeiro).

## Rótulos
- Categoria por regra de fonte/pasta/nome, as mesmas 10 do v2. Tiles opacos de terreno são `tile`. Fundos, parallax e
  recortes de mapa são `cenario`. Peças parcialmente transparentes de tileset viram `prop`. Revisão visual nas folhas de
  contato `contato/`, sem revisão item a item: nos pacotes do OpenGameArt sobra ruído de rótulo (algumas peças de
  tileset em `ui`/`personagem` pelo nome da pasta, tiles de borda em `prop`). No ContentDB a categoria vem de heurística
  por nome de arquivo, com o mesmo tipo de ruído (ex. prop × ui).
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
- O split do v4 foi refeito para os grupos novos, então itens do teste do v3 podem estar no treino do v4. Comparações
  v0.3 × v0.4 só no teste do v4, com essa ressalva.

## Uso
- O git versiona `metadata.csv.gz` (o CSV tem 79 MB); `train.py` lê o `.gz` direto. Imagens fora do git; reconstrução:
  crawlers `contentdb_fetch.py` e `wesnoth_addons_fetch.py`, depois
  `python3 -I build_v3.py coleta raw raw_extra raw_v3 raw_v4/pool --v2 data_v2 --raw-v4 raw_v4 --anexar --so wesnoth_addons_v4`
  (idem `--so contentdb`), partindo de uma cópia de `raw_v3/pool`, e
  `python3 -I build_v3.py seleciona raw_v4/pool data_v4 --v2 data_v2 --tudo`.
- Treino: `train.py --aa-min 0.25 --fonte-pow 0.5`. A regra de mistura (animal + antropomórfico ≥ 25%) é aplicada no
  sampler, não na seleção do dataset. `--fonte-pow 0.5` dá peso 1/raiz do tamanho da fonte/pacote, para nenhum pacote
  grande dominar os lotes.
- O crítico não treina com os 1.530 itens do v2 marcados `pixel_estrito = 0`.

## Distribuição
- Split por grupo: treino 188.954, validação 27.335, teste 32.253 (ver tabelas de categoria, tipo, modo e resolução
  acima).
- Opacos: 71.466 (28,8%). Pixel art estrita: 247.012 (99,4%).
- Fontes novas do v4: `wesnoth_addons` 72.923 (29,3%) e `contentdb` 49.118 (19,8%).

## Vieses e limitações conhecidos
- **Tile/prop dominam** (ContentDB é sobretudo textura 16×16): tile 64.865 e prop 66.968 somam 131.833 itens (53,0%).
- **Cena opaca real continua com 678 itens** (tipo `cena`; 831 itens em `cenario`). O opaco do dataset é sobretudo tile
  (60.671). Mapas renderizados só saem do Tuxemon, porque os outros mapas abertos encontrados dependem de tilesets com
  licença fora da lista ou de arte pintada.
- **Categorias do ContentDB vêm de heurística por nome de arquivo** (ruído de rótulo, ex. prop × ui).
- **Split do v4 refeito para grupos novos**: itens do teste do v3 podem estar no treino do v4. Comparações v0.3 × v0.4
  só no teste do v4, com essa ressalva.
- **95 pacotes do ContentDB com `ai_disclosure = ASSISTED` entraram** (marcados na coluna `extra`); 176 pacotes com
  `GENERATED` ficaram fora.
- Antropomórficos dominados pelo LPC composto (12.384 de 29.745), pouco diversos. Fora o LPC, animal + antropomórfico
  aberto e de pixel art estrita é escasso: Wesnoth, CDDA, Crawl, DawnLike e alguns pacotes LPC de animais.
- OpenGameArt é 23,2% do dataset, e cada pacote tem estilo próprio (DawnLike, LPC, Kenney 1-bit...). Sem os limites de
  mistura do v3, quem equilibra fontes é o sampler (`--fonte-pow 0.5`); o estilo "16 px de roguelike" pesa.
- `retrato` segue minúsculo (122).
- Ruído de rótulo nos pacotes do OpenGameArt (regra por nome de pasta e por opacidade) e no ContentDB (heurística por
  nome de arquivo).
- Versionamento (decisão do dono): o git guarda só `metadata.csv.gz`, os documentos e os scripts. `images/` e
  `contato/` ficam fora (.gitignore) e são reconstruídos com os crawlers e `build_v3.py` (commits e sha256 fixados por
  fonte em `FONTES_V3.md` e `FONTES_V4.md`).

## Licenças
Ver `ATRIBUICOES.md` e as colunas `licenca`, `autoria`, `url`, `versao` e `extra` do `metadata.csv`. Política ampliada no
v4 (aprovação do dono, 2026-11-30): além das do v3 (CC0, CC BY, CC BY-SA, OGA-BY, GPL 2/3), entram as permissivas MIT,
Unlicense, 0BSD, WTFPL, Apache-2.0, BSD, Zlib e ISC e as copyleft LGPL, AGPL, EUPL e MPL (e "Other (Free/Open)" do
ContentDB, que só aceita licença livre). NC e ND seguem fora: os pesos são usados em jogos comerciais por quem usa a
skill. Todas as aceitas permitem uso, modificação e redistribuição. Itens CC BY-SA e GPL exigem atribuição e
redistribuição pela mesma licença (LPC, Wesnoth, CDDA, Tuxemon, Pixel Dungeon, Mindustry, OpenGFX, Freeciv e boa parte do
OpenGameArt). Pacotes multilicenciados do OpenGameArt (licenças separadas por `;`) podem ser usados sob qualquer uma
delas.
