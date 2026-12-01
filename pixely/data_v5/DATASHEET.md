# Datasheet: pixely dataset v5

## Motivação
Ampliar o dataset do pixely (v4: 248.542 itens) em três pontos fracos: **personagens de várias raças** fora do LPC,
**cenas opacas reais** (o v4 tinha 678, quase todas do Tuxemon) e **animações** (quadros do mesmo personagem com ação,
direção e índice do quadro), que servem à próxima fase do pixely: um gerador condicionado em imagem
(frente → lado/costas, quadro → próximo quadro).

## Composição
**265.421 itens** (248.542 do v4 + 16.879 novos), em **25.468 grupos**. Split por grupo: treino 200.855, validação
29.812, teste 34.754.

| fonte nova | itens | personagens (pers. + antrop. + monstro) | animais | cenas | quadros com animação | grupos |
|---|---|---|---|---|---|---|
| stendhal | 8.851 | 6.098 | 607 | 2.146 | 6.705 | 649 |
| mana_evol | 2.007 | 1.586 | 48 | 373 | 1.634 | 110 |
| mana_tmw2 | 1.518 | 963 | 26 | 516 | 1.002 | 101 |
| mana_tmwa | 1.451 | 1.317 | 103 | 31 | 1.420 | 56 |
| solarus | 1.030 | 915 | 92 | 23 | 1.007 | 98 |
| remixed | 562 | 429 | 123 | 10 | 552 | 80 |
| browserquest | 558 | 428 | 105 | 25 | 533 | 37 |
| mana_sourceoftales | 336 | 238 | 10 | 88 | 248 | 23 |
| crossfire | 186 | 186 | 0 | 0 | 186 | 62 |
| commons | 380 | 119 | 2 | 0 | 169 | 222 |
| **total** | **16.879** | **12.279** | **1.116** | **3.212** | **13.456** | **1.438** |

O Commons traz também 210 ícones de interface (`ui`), 20 props e 4 retratos.

Por foco:
- **Raças:** 12.160 quadros de personagem (personagem 6.345, npc_monstro 5.361, antropomórfico 454) + 1.114 de animais.
  O Stendhal sozinho traz ~40 raças por pasta (humano, elfo, elfo negro, elfo albino, anão, gnomo, goblin, orc,
  amazona, kobold, homem-rato, homem-sapo, homem-ovelha, minotauro, ogro, troll, gigante, morto-vivo, múmia, vampiro,
  demônio, oni, gárgula, anjo, fada etc.). A família ManaPlus traz as raças jogáveis (humano, elfo, orc, ukar, demônio,
  tritan, raijin...) como corpo base.
- **Cenas:** 3.212 novas (785 de 256 px e 2.417 de 128 px), total de cenas 3.890 (o v4 tinha 678).
- **Animações:** 13.456 quadros (169 deles de GIFs do Commons, `dir=unica`) em ~1.130 grupos, com `anim`, `dir` e `quadro` em `extra`. Direções: direita 3.700,
  frente 3.058, costas 2.853, esquerda 2.785, diagonais 213, sem direção 678.

Totais do v5:
- Categoria: prop 67.001, tile 64.865, personagem 59.617, antropomórfico 30.199, npc_monstro 24.154, animal 9.080,
  cenário 4.068, ui 3.854, efeito 2.457, retrato 126.
- Tipo: sprite 193.706, tile 67.825, cena 3.890.
- Animal + antropomórfico: 39.279 (14,8%); o sampler do treino (`--aa-min 0.25`) continua levando a fração a 25%.

## Coleta
- `fetch_sources_v5.sh`: sparse checkout em commit fixo, só PNG/XML/TMX/TSX/JSON/.dat/texto. **Regra contra arte de
  IA:** em projeto ativo, o último commit anterior a 2023-01-01.
- Licença **por arquivo** quando o projeto a publica (Stendhal `doc/sources`, TMW `license.md` + `license-missing`,
  Evol e TMW2 `LICENSE`, Source of Tales `AUTHORS.txt`, Crossfire sidecar `.LICENSE`, Solarus `license.txt`). Sem
  entrada, `???`, NC/ND ou domínio público sem licença: fora. Descartes por licença na leitura: Stendhal 41
  personagens, TMW 35 folhas, TMW2 11, Evol 2, Crossfire 64 sidecars (52 "unknown", 12 "public domain").
- `commons_fetch.py` (Wikimedia Commons): 557 arquivos aceitos e baixados (originais; User-Agent com o link público do
  repositório, aprovado pelo dono). Depois dos filtros do gerador e do build, entram 380 itens de 222 arquivos (ver
  `FONTES_V5.md`).
- Descartes do build nas fontes novas (pixel art estrita e dedup): não estrito ~11 mil (sobretudo sprites sombreados do
  TMW/Evol/TMW2 com >64 cores e alta razão cor/pixel, e janelas de mapa de 256 px com >512 cores), duplicata exata
  ~6,5 mil (o mesmo sprite em TMW, Evol e TMW2; o mesmo quadro em duas animações), duplicata dHash ~1,5 mil.

## Pré-processamento
Igual ao do v4 (alfa binarizado, escala nativa, filtro de pixel art estrita, dedup exato + dHash contra todo o pool).
Novidades:
1. **Quadros por XML/JSON/.dat** da própria engine: ManaPlus (`<imageset>` + `<action>/<animation>`, com `<include>`
   resolvido), BrowserQuest (`client/sprites/*.json`), Remixed (`spritesDesc/*.json`), Solarus (`animation{...}` com
   `directions`), Stendhal (grade 3 × 4). Cada índice de quadro entra uma vez por personagem.
2. **Cenas:** renderizador Tiled genérico (`fontes_v5.mapa_janelas`) e de mapas do Solarus. Critérios em
   `FONTES_V5.md`: licença de cada tile, opacidade total, estrutura, cor dominante ≤ 35%, vazio escuro ≤ 8%; janela de
   256 px com >512 cores vira quadrantes de 128 px; `cena_informativa` tira chão liso.
3. Direção normalizada (`dir_norm`): frente (para a câmera), costas, esquerda, direita, diagonais, `unica`.

## Rótulos
- Categoria: pasta de raça (Stendhal) ou regra por nome (`fontes_extra.WES_REGRAS`; em pasta de monstro, nome sem
  termo de pessoa vira `npc_monstro`). Ruído conhecido: projéteis e efeitos dentro de pastas de inimigo (Solarus,
  ManaPlus), portas/objetos em `npcs` (13 itens como `prop`), bases de raça "para tingir" (corpo claro em roupa de
  baixo) como `personagem`.
- `modo`: chibi para todas as fontes novas, exceto Crossfire (realista).
- Revisão visual: folhas de contato por fonte em `data_v5/contato/` (fora do git), conferidas antes da inclusão (sem
  render 3D, atlas de UV ou arte pintada). `cenas_fora.png` mostra o que `cena_informativa` tirou.

## Splits
- Grupos do v2 mantêm o split do v2; **grupos do v4 e da primeira versão do v5 (PR #38) mantêm o split**
  (`build_v3.py seleciona --split-de <metadata anterior>`; 0 itens mudaram de split). Os ids (`id`) foram renumerados
  ao entrar o Commons, então use `grupo` + `extra`, não o id, para comparar com a versão do PR #38. Grupos novos: 70/15/15 estratificado pela categoria dominante.
- Animação: todos os quadros e direções de um personagem no mesmo grupo. Na família ManaPlus o grupo é o nome do PNG,
  e o mesmo personagem em TMW, Evol e TMW2 vira um grupo só.
- Cenas: grupo = pasta/família do mapa (trechos vizinhos ficam juntos); janela e quadrantes da mesma janela, idem.

## Uso
- Reconstrução: `./fetch_sources_v5.sh raw_v5`; cópia de `raw_v4/pool` para `raw_v5/pool` (as imagens podem ser
  hardlinks; o `pool.csv` precisa ser cópia real, porque o build o reescreve); depois
  `python3 -I build_v3.py coleta raw raw_extra raw_v3 raw_v5/pool --v2 data_v2 --raw-v5 raw_v5 --anexar --so <geradores>`
  com `stendhal,stendhal_mapas,mana,mana_mapas,browserquest,browserquest_mapa,remixed,remixed_mapas,crossfire,solarus,solarus_mapas`,
  depois `commons_fetch.py categorias|arquivos|baixa|originais raw_v5/commons` e `--so commons`,
  e `python3 -I build_v3.py seleciona raw_v5/pool data_v5 --v2 data_v2 --tudo --split-de data_v4`.
  Nesta versão os mapas foram coletados em duas passadas (a segunda acrescentou os quadrantes) e o filtro
  `cena_informativa` foi aplicado ao pool depois. Rodar a coleta numa passada só, com o código atual, dá o mesmo
  critério, mas não os mesmos ids.
- Treino: igual ao v4 (`train.py --aa-min 0.25 --fonte-pow 0.5`). As fontes novas são pequenas perto de
  wesnoth_addons/oga/contentdb, e o `--fonte-pow 0.5` as favorece.
- Pares para o gerador condicionado: agrupe por `grupo` + `folha` + `anim` e ordene por `dir`/`quadro` (coluna `extra`).

## Vieses e limitações
- Cenas continuam poucas (3.890 de 265 mil) e quase todas no estilo RPG top-down de 32 px (Stendhal, Mana). O limite
  de 512 cores corta mapas com tilesets ricos; o BrowserQuest perde quase tudo (mediana de 1.740 cores em 256 px).
- Sprites sombreados do TMW/Evol/TMW2 caem no filtro de pixel art estrita (>64 cores com muitas cores por pixel).
- Stendhal domina as fontes novas (52%). Muitos NPCs do Stendhal derivam da mesma base (Cabbit/AntumDeluge, OGA).
- BrowserQuest sem a direção esquerda (é espelhada no jogo). Remixed e Crossfire sem direção.
- Commons: rótulo de categoria fraco; ruído pequeno (algumas telas de interface e logotipos em `ui`).

## Licenças
Ver `ATRIBUICOES.md` e as colunas `licenca`, `autoria`, `url`, `versao` e `extra`. Política do v4 sem mudança. Em
sprite, várias licenças separadas por `;` indicam arquivo multilicenciado (vale qualquer uma). Em **cena** (recorte de
mapa), `;` lista as licenças de todos os tilesets usados, e todas valem ao mesmo tempo. Evol e TMW2 pedem link para
evolonline.org / tmw2.org nos créditos.
