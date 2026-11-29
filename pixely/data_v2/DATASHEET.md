# Datasheet — dataset pixely v2

## Motivação
O v1 (3.045 sprites) tinha pouca resolução alta, nenhuma categoria para animais e antropomórficos, e um crítico
limitado por recortes 32×32. O v2 amplia o dataset com pixel art **realista** de fontes abertas, cria as categorias
`animal` e `antropomorfico` e o eixo `modo` (chibi / realista / hiper_realista), para o pixely servir de verificador
independente no loop da skill `pixel-artist`.

## Composição
- **15.838 sprites**, 2.855 grupos de origem. Meta era 10–20 mil: atingida.
- `animal` + `antropomorfico` = 5.672 (**35,8%**; meta ≥30%).
- Resolução alta (>64 px) = 2.622 (**16,6%**; meta 20%: **não atingida**, ver limitações).
- O v1 inteiro está contido no v2 (mesmos grupos e o **mesmo split** do v1, opção `--v1-splits`), com uma mudança de rótulo:
  os monstros `mon/animals` e `mon/aquatic` do Crawl viraram `animal`, e `mon/draco` virou `antropomorfico`.

| fonte | personagem | npc_monstro | prop | tile | efeito | ui | retrato | cenario | animal | antropomorfico | total |
|---|---|---|---|---|---|---|---|---|---|---|---|
| crawl (v1) | 40 | 260 | 200 | 160 | 70 | 60 | 0 | 0 | 80 | 16 | 886 |
| superpowers (v1) | 296 | 346 | 275 | 0 | 304 | 41 | 39 | 426 | 0 | 0 | 1727 |
| lpc (v1 + antropomórficos) | 530 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 580 | 1110 |
| wesnoth | 1400 | 751 | 150 | 0 | 0 | 0 | 0 | 0 | 564 | 745 | 3610 |
| wesnoth_addons | 2000 | 1500 | 97 | 0 | 0 | 0 | 0 | 0 | 829 | 1935 | 6361 |
| cdda | 23 | 300 | 0 | 0 | 0 | 0 | 0 | 0 | 315 | 4 | 642 |
| cdda_extra | 76 | 400 | 0 | 0 | 0 | 0 | 0 | 0 | 272 | 25 | 773 |
| crawl_main | 4 | 400 | 0 | 0 | 0 | 0 | 0 | 0 | 96 | 109 | 609 |
| tuxemon | 0 | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 92 | 10 | 120 |

| categoria | treino | validação | teste | total |
|---|---|---|---|---|
| personagem | 3080 | 638 | 651 | 4369 |
| npc_monstro | 2776 | 655 | 544 | 3975 |
| prop | 497 | 122 | 103 | 722 |
| tile | 95 | 59 | 6 | 160 |
| efeito | 264 | 59 | 51 | 374 |
| ui | 78 | 10 | 13 | 101 |
| retrato | 28 | 6 | 5 | 39 |
| cenario | 301 | 62 | 63 | 426 |
| animal | 1581 | 364 | 303 | 2248 |
| antropomorfico | 2411 | 535 | 478 | 3424 |

| resolução | treino | validação | teste | total |
|---|---|---|---|---|
| baixa (≤32) | 2706 | 534 | 623 | 3863 |
| media (≤64) | 6420 | 1592 | 1341 | 9353 |
| alta (>64) | 1985 | 384 | 253 | 2622 |

| modo | treino | validação | teste | total |
|---|---|---|---|---|
| chibi | 1416 | 272 | 325 | 2013 |
| realista | 8631 | 1981 | 1805 | 12417 |
| hiper_realista | 1064 | 257 | 87 | 1408 |

## Coleta (commits fixos)
- `fetch_sources.sh`: Crawl tiles, Superpowers, Universal-LPC (agora com cabeças de animais), Battle for Wesnoth
  (core + campanhas oficiais, `1f8b69bd`), CDDA-Tilesets UltiCa (`eab55f0e`), Tuxemon (`4e63c45b`).
- `fetch_sources_extra.sh`: 22 repositórios de add-ons do Wesnoth, o repositório principal do Crawl e os tilesets
  MShockXotto+ e BrownLikeBears do CDDA. Licença (com link para a declaração oficial), commit e motivo de cada fonte em
  `FONTES_EXTRA.md` (cópia do relatório de coleta; as contagens de lá são antes dos `CAPS` do build).
- Reprodução: `./fetch_sources.sh raw && ./fetch_sources_extra.sh raw_extra && python3 -I build_dataset.py raw data_v2 --v1-splits data/metadata.csv --extra raw_extra`.

## Pré-processamento
1. Escala nativa (desfaz ampliação inteira por nearest); alfa binarizado (≥128).
2. **Wesnoth:** a faixa magenta de cor de time é recolorida com uma das 10 cores de time do jogo (mesmo algoritmo do
   `color_range.cpp`), sorteada por unidade; sem isso o modelo aprenderia magenta como cor de material. Excluídos
   `*_ColorMap`, máscaras, sombras, halos, ícones, efeitos (`storm`, poeira, chamas) e, só no Wesnoth, quadros
   fragmentados (partículas de morte) e quadros com fundo opaco (425 descartados).
3. Até 16 quadros (poses) por unidade do Wesnoth; até 40 por unidade animal/antropomórfica nos add-ons.
4. **Tuxemon:** frente e costas 64×64 da linha de cima de cada folha; só monstros com licença **e** autor identificáveis
   em `ATTRIBUTIONS.md` (os demais, inclusive autor "N/A", foram excluídos).
5. **LPC antropomórfico:** cabeças `boarman, lizard, minotaur, mouse, pig, rabbit, rat, sheep, wolf, wartotaur` sobre
   corpos humanos, com roupa recolorida e sem cabelo humano; 8 quadros (4 direções × parado/meio passo).
6. Filtros: 8–256 px por lado, ≥40 px opacos. Duplicatas exatas e quase-duplicatas (dHash) entre grupos removidas (2.178).
7. Limites por fonte×categoria (`CAPS`) para humanos do Wesnoth não dominarem (10.898 descartados pelo limite).

## Rótulos
- Categoria por regra de pasta/nome, revisada com folhas de contato (`contato/`, uma por categoria e por modo).
  Erros encontrados e corrigidos na revisão: `bat` casando com `battleprincess` (humanos em `animal`), cabelo humano sobre
  cabeças de animal no LPC, partículas e fundo opaco no Wesnoth, humanos e robôs do CDDA em `animal`.
- `modo` é **rótulo fraco por fonte**: chibi (Superpowers, Tuxemon, BrownLikeBears), realista (LPC, Crawl, CDDA, Wesnoth),
  hiper_realista (Wesnoth com altura >64 px e ≥48 cores). Não foi revisado item a item.

## Splits
- Por **grupo** (folha, unidade, monstro ou personagem composto), estratificado pela categoria dominante do grupo, ~70/15/15.
- Nas campanhas e add-ons do Wesnoth o grupo é a pasta de 1º nível (o mesmo herói aparece em níveis diferentes).
- Grupos que existiam no v1 mantêm o split do v1 (913 grupos), para avaliar o v0.1 no teste do v2 sem vazamento.

## Vieses e limitações conhecidos
- **Wesnoth domina** (63% dos itens): vista 3/4 em hexágono, iluminação e paleta parecidas. O modelo pode confundir
  "parece Wesnoth" com "realista".
- **Resolução alta 16,6%**, abaixo da meta de 20%. Hiper-realista com licença aberta é escasso: os 1.408 itens vêm só do
  Wesnoth, muitos são unidades montadas, e o teste tem só 87.
- `tile`, `ui` e `retrato` continuam pequenos e não cresceram no v2 (o teste de `tile` tem 6 itens).
- Ruído de rótulo restante: humanos isolados em `animal` nos add-ons, criaturas ambíguas (aranha de goma do CDDA).
- Sprites editados a partir do Wesnoth principal podem aparecer em grupos diferentes nos add-ons; o dHash remove
  quase-duplicatas, mas edições maiores passam.
- Pinterest e outros sites de repostagem foram descartados (sem licença por item). OpenGameArt e Hugging Face não foram
  usados nesta versão.

## Licenças
Ver `ATRIBUICOES.md` e as colunas `licenca`, `autoria`, `url` e `extra` em `metadata.csv`. Licenças presentes: CC0,
CC BY 3.0/4.0, OGA-BY 3.0, CC BY-SA 3.0/4.0, GPL 2.0+/3.0. Nenhum item NC ou ND. Itens CC BY-SA e GPL exigem
redistribuição pela mesma licença e atribuição.
