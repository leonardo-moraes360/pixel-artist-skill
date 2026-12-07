# pixely

Modelo pequeno de visão computacional para pixel art, treinado localmente (CPU ou GPU), que apoia a skill `pixel-artist`.

- **Crítico de defeitos** (autossupervisionado): classifica o sprite em `limpo`, `flat`, `pillow`, `bandas`, `chuvisco`,
  `contorno_preto` ou `reamostrado`. Os exemplos com defeito são gerados corrompendo sprites reais (`pixely/critico/corrupt.py`).
  Na v0.2 o crítico vê o sprite inteiro em escala nativa (canvas 64×64); na v0.1, um recorte 32×32. Na v0.3 ele também
  treina com recortes **opacos** em escala nativa (tiles, cenas, fundos) e serve de guarda de higiene em imagem opaca;
  `reamostrado` cobre bilinear, desfoque, JPEG e redução bicúbica. Na **v0.4** o crítico é **multirrótulo** (vários
  defeitos ao mesmo tempo), ganha 6 classes tiradas das regras da §6 da skill (`doubles`, `degraus`, `alfa_parcial`,
  `rgb_float`, `preto_puro`, `grade`) e é **condicionado ao nível de realismo** pedido (`--realismo`): contorno completo,
  por exemplo, é correto em `chibi` e defeito nos outros níveis.
- **Categoria** (supervisionada por regra de pasta, revisada visualmente): `personagem`, `npc_monstro`, `prop`, `tile`,
  `efeito`, `ui`, `retrato`, `cenario`, `animal`, `antropomorfico`.
- **Modo** (rótulo fraco por fonte): `chibi`, `realista`, `hiper_realista`.

Resolução (baixa ≤32, média ≤64, alta >64 px) é regra determinística pela altura, não tarefa de aprendizado.
Resultados e limitações: [MODEL_CARD.md](MODEL_CARD.md).

## Baixar datasets e pesos

As imagens e os checkpoints ficam nas Releases (sha256 em `datasets/MANIFESTO.json`):

```bash
python -m pixely.dataset.baixar v5            # extrai em ../datasets/v5/ (images/ + metadados)
python -m pixely.dataset.baixar --pesos       # checkpoints v0.1 a v0.5 em runs/
```

## Datasets

| pasta | sprites | conteúdo |
| --- | --- | --- |
| `datasets/v1/` | 3.045 | v1: Crawl, Superpowers, LPC (8 categorias). Base do v0.1. Ver [v1/DATASHEET.md](../datasets/v1/DATASHEET.md) e [v1/ATRIBUICOES.md](../datasets/v1/ATRIBUICOES.md). |
| `datasets/v2/` | 15.838 | v2: v1 + Battle for Wesnoth (core, campanhas e 22 add-ons), Cataclysm DDA, Crawl atual, Tuxemon, LPC antropomórficos. Ver [v2/DATASHEET.md](../datasets/v2/DATASHEET.md) e [v2/ATRIBUICOES.md](../datasets/v2/ATRIBUICOES.md). |
| `datasets/v3/` | 89.813 | v3: v2 inteiro (mesmo split) + o que os CAPS do v2 cortavam + CDDA (terreno, móveis, itens), Crawl (dngn/item/gui), Tuxemon (tiles e recortes de mapas renderizados), Pixel Dungeon/Shattered, Mindustry, OpenGFX, Freeciv, LPC (mais animações), 21 add-ons do Wesnoth e 80 pacotes do OpenGameArt. 21.406 opacos. Ver [v3/DATASHEET.md](../datasets/v3/DATASHEET.md), [v3/FONTES_V3.md](../datasets/v3/FONTES_V3.md) e [v3/ATRIBUICOES.md](../datasets/v3/ATRIBUICOES.md). |
| `datasets/v4/` | 248.489 | v4: pool do v3 sem limites de mistura + 475 add-ons do servidor oficial do Wesnoth (+58.209) + ContentDB do Luanti (+49.065, licenças livres por pacote). A regra animal + antropomórfico ≥ 25% vai para o sampler do treino. O git guarda `metadata.csv.gz`. Ver [v4/DATASHEET.md](../datasets/v4/DATASHEET.md), [v4/FONTES_V4.md](../datasets/v4/FONTES_V4.md) e [v4/ATRIBUICOES.md](../datasets/v4/ATRIBUICOES.md). |
| `datasets/v5/` | 265.368 | v5: pool do v4 + personagens de várias raças com animação (Stendhal, The Mana World, Evol, Moubootaur Legends, Source of Tales, BrowserQuest, Remixed Dungeon, Crossfire, Children of Solarus, Wikimedia Commons: +13.456 quadros com `anim`/`dir`/`quadro` em `extra`) e +3.212 cenas de mapas renderizados, com licença por arquivo e commits anteriores a 2023. Grupos do v4 mantêm o split. Ver [v5/DATASHEET.md](../datasets/v5/DATASHEET.md), [v5/FONTES_V5.md](../datasets/v5/FONTES_V5.md) e [v5/ATRIBUICOES.md](../datasets/v5/ATRIBUICOES.md). |
| `datasets/v6/` | 164.892 | v6: foco em personagens detalhados e compostos multi-direção (ElizaWy/LPC, Universal LPC, Wesnoth, ManaPlus, Tuxemon, Stendhal, Solarus, BrowserQuest). Ver [v6/DATASHEET.md](../datasets/v6/DATASHEET.md), [v6/FONTES_V6.md](../datasets/v6/FONTES_V6.md) e [v6/ATRIBUICOES.md](../datasets/v6/ATRIBUICOES.md). |
| `datasets/v6s/` | 120.518 | v6s: sintético por render 3D pixelizado (4 direções, só treino, modelos abertos KayKit/Kenney/Quaternius/OpenGameArt/Khronos). Base de pré-treino do gerador (`g06`/`g08`). Ver [v6s/DATASHEET.md](../datasets/v6s/DATASHEET.md) e [v6s/ATRIBUICOES.md](../datasets/v6s/ATRIBUICOES.md). |
| `datasets/v7/` | 165.429 | v7: baseline final sem IA (v6 + Hero of Allacrost, Valyria Tear e add-ons do Wesnoth anteriores a 2023). Ver [v7/DATASHEET.md](../datasets/v7/DATASHEET.md), [v7/FONTES_V7.md](../datasets/v7/FONTES_V7.md) e [v7/ATRIBUICOES.md](../datasets/v7/ATRIBUICOES.md). |
| `datasets/v7s/` | 36.872 | v7s: síntese 3D Fase 2 (8 direções completas, 100% com normal map OpenGL `_n.png`, paleta adaptativa rica e variantes modulares; só treino). Ver [v7s/DATASHEET.md](../datasets/v7s/DATASHEET.md) e [v7s/ATRIBUICOES.md](../datasets/v7s/ATRIBUICOES.md). |
| `datasets/v7_critico/` | 307.819 | v7_critico: união deduplicada (`v7` + `v5`) com 4 níveis nativos de `modo` (`chibi`, `estilizado`, `realista`, `hiper_realista`) e cobertura completa de opacos/cenas para o crítico v0.6. Ver [v7_critico/DATASHEET.md](../datasets/v7_critico/DATASHEET.md) e [v7_critico/ATRIBUICOES.md](../datasets/v7_critico/ATRIBUICOES.md). |

Split **por grupo** (folha, unidade ou personagem; quadros do mesmo personagem nunca ficam em splits diferentes) ~70/15/15.
No v2, os grupos do v1 mantêm o split do v1. Para reconstruir a partir das fontes (commits fixados):

```bash
scripts/fetch_sources.sh raw                 # Crawl, Superpowers, LPC, Wesnoth, CDDA UltiCa, Tuxemon (sparse)
scripts/fetch_sources_extra.sh raw_extra     # add-ons do Wesnoth, Crawl principal, outros tilesets do CDDA
python -m pixely.dataset.build_dataset raw ../datasets/v2 --v1-splits ../datasets/v1/metadata.csv --extra raw_extra
python -m pixely.dataset.contato ../datasets/v2          # folhas de contato por categoria (revisão visual dos rótulos)
python -m pixely.dataset.atribuicoes ../datasets/v2      # regenera ATRIBUICOES.md a partir do metadata.csv
# v3 (pool de 141 mil itens -> seleção com animal + antropomórfico >= 25%; detalhes em ../datasets/v3/DATASHEET.md)
scripts/fetch_sources_v3.sh raw_v3 && python -m pixely.dataset.oga_fetch pixely/dataset/oga_lista_v3.txt raw_v3/oga
python -m pixely.dataset.build_v3 coleta raw raw_extra raw_v3 raw_v3/pool --v2 ../datasets/v2
python -m pixely.dataset.build_v3 seleciona raw_v3/pool ../datasets/v3 --v2 ../datasets/v2
python -m pixely.dataset.atribuicoes ../datasets/v3 && python -m pixely.dataset.contato ../datasets/v3 --n 192
# v4 (crawlers com licença por pacote; o pool parte de uma cópia de raw_v3/pool; seleção sem limites de mistura)
python -m pixely.dataset.contentdb_fetch lista raw_v4/contentdb && python -m pixely.dataset.contentdb_fetch baixa raw_v4/contentdb
python -m pixely.dataset.wesnoth_addons_fetch raw_v4/wes_addons
cp -a raw_v3/pool raw_v4/pool
python -m pixely.dataset.build_v3 coleta raw raw_extra raw_v3 raw_v4/pool --v2 ../datasets/v2 --raw-v4 raw_v4 --anexar --so wesnoth_addons_v4
python -m pixely.dataset.build_v3 coleta raw raw_extra raw_v3 raw_v4/pool --v2 ../datasets/v2 --raw-v4 raw_v4 --anexar --so contentdb
python -m pixely.dataset.build_v3 seleciona raw_v4/pool ../datasets/v4 --v2 ../datasets/v2 --tudo && python -m pixely.dataset.atribuicoes ../datasets/v4
# v5 (repositórios em commit fixo anterior a 2023; licença por arquivo; o pool parte de uma cópia de raw_v4/pool)
scripts/fetch_sources_v5.sh raw_v5
mkdir -p raw_v5/pool && cp -al raw_v4/pool/images raw_v5/pool/images && cp raw_v4/pool/pool.csv raw_v4/pool/coleta_stats.json raw_v5/pool/
python -m pixely.dataset.build_v3 coleta raw raw_extra raw_v3 raw_v5/pool --v2 ../datasets/v2 --raw-v5 raw_v5 --anexar \
  --so stendhal,stendhal_mapas,mana,mana_mapas,browserquest,browserquest_mapa,remixed,remixed_mapas,crossfire,solarus,solarus_mapas
python -m pixely.dataset.build_v3 seleciona raw_v5/pool ../datasets/v5 --v2 ../datasets/v2 --tudo --split-de ../datasets/v4 && python -m pixely.dataset.atribuicoes ../datasets/v5
```

No v3 o split segue por grupo; os grupos do v2 mantêm o split do v2, e o v2 inteiro está contido no v3 (coluna `id_v2`).
Colunas novas do `metadata.csv`: `tipo` (sprite/tile/cena), `opaco`, `pixel_estrito`, `versao` (commit ou sha256).

## Ambiente

```bash
python3 -m venv .venv && source .venv/bin/activate      # Python 3.12 testado
pip install torch --index-url https://download.pytorch.org/whl/cu128   # GPU Blackwell (sm_120) precisa de CUDA >= 12.8
pip install -e ".[treino,dev]"                # de treino/: pacote pixely + torch, onnx, ruff, pytest
```

## Treinar

```bash
export PIXELY_WORKERS=28     # gera os lotes (corrupções na CPU) em paralelo
# configuração do v0.2
python -m pixely.critico.train --out runs/v02 --data ../datasets/v2 --width 64 --depth 4 --critic-input whole --critic-canvas 64 \
  --epochs 60 --per-epoch 16384 --batch 128 --patience 10
python -m pixely.critico.report runs/v02        # curvas, capacidade, curva de aprendizado, confusão, diagnóstico
python -m pixely.critico.eval_test runs/v02          # teste: uma vez, depois de escolher pela validação
# configuração do v0.3 (crítico compatível com opaco; dataset v3)
python -m pixely.critico.train --out runs/v03 --data ../datasets/v3 --width 64 --depth 4 --critic-input whole --critic-canvas 64 \
  --epochs 90 --per-epoch 32768 --batch 128 --patience 12 --opaque-frac 0.4 --val-reps 2
python -m pixely.critico.eval_test runs/v03
# configuração do v0.4 (multirrótulo condicionado ao realismo, regras da skill, sampler com A+A >= 25%; dataset v4)
python -m pixely.critico.train --out runs/v04 --data ../datasets/v4 --width 96 --depth 4 --critic-input whole --critic-canvas 64 \
  --opaque-frac 0.4 --epochs 90 --patience 12 --per-epoch 65536 --batch 128 --val-reps 2 \
  --defeitos v4 --multi --aa-min 0.25 --fonte-pow 0.5
python -m pixely.critico.eval_test runs/v04
# configuração do v0.5 (= v0.4 + mapa de defeito por pixel; grade recalibrada) e o embedding de estilo
python -m pixely.critico.train --out runs/v05 --data ../datasets/v4 --width 96 --depth 4 --critic-input whole --critic-canvas 64 \
  --opaque-frac 0.4 --epochs 90 --patience 12 --per-epoch 65536 --batch 128 --val-reps 2 \
  --defeitos v4 --multi --mapa --aa-min 0.25 --fonte-pow 0.5
python -m pixely.critico.ssl --data ../datasets/v4 --out runs/v05 --width 64 --depth 4 --epochs 30 --per-epoch 65536 --batch 256
python ../experiments/avaliacao/pixely_estudos/avaliar_sinteticos.py --run runs/v04 --n 1000 --saida runs/v04/sinteticos.json  # gerado por IA x feito à mão
python -m pixely.critico.eval_test runs/v02 --data ../datasets/v3 --saida runs/v03/v02_no_teste_v3.json   # v0.2 no teste do v3
python ../experiments/avaliacao/pixely_estudos/avaliar_higiene.py --runs runs/v02 runs/v03 --data ../datasets/v3 --saida runs/v03/higiene.json  # cenas e raposa
```

Desempenho do pipeline (cache, avaliação numa passada, channels_last; gerador com `--compilar`): ver
[docs/resultados/pipeline-treino.md](../docs/resultados/pipeline-treino.md).

Opções principais de `train.py`: `--data`, `--width`, `--depth 3|4`, `--critic-input patch|whole`, `--critic-canvas`,
`--frac` (curva de aprendizado por grupo), `--modo-weight` (0 desliga a cabeça de modo), `--merge-cats tile+cenario`,
`--drop`, `--wd`, `--cat-smooth`, `--opaque-frac` (v0.3: fração das amostras do crítico vindas de itens opacos),
`--val-reps` (amostras do crítico por item na validação). O early stopping e o checkpoint são **por cabeça** (`best_critic.pt`, `best_cat.pt`);
o run só para quando as duas esgotam a paciência.

| Variável | Efeito |
| --- | --- |
| `PIXELY_WORKERS=N` | processos que geram os lotes de treino do crítico (padrão: núcleos − 4, no máximo 28; antes era 0 = serial) |
| `PIXELY_CACHE=dir` | cache em disco das imagens decodificadas e dos conjuntos fixos de avaliação do crítico (padrão `treino/.cache`, fora do git; ~1,6 GB por dataset v4 + ~1,5 GB por conjunto fixo). Apague a pasta para forçar a regeração |
| `PIXELY_THREADS=N` | threads do PyTorch na CPU |
| `PIXELY_CPU=1` | força CPU mesmo com GPU disponível |

Na GPU o treino usa bf16. Um run do v0.2 leva ~3–5 min numa RTX 5090 (o v0.1 levava ~18 min na CPU com 8× menos amostras);
o do v0.3, ~27 min (dataset 6× maior, 90 épocas × 32.768 amostras, ~1 GB de VRAM com lote 128).

## Usar os modelos

A inferência (crítico, revisor e gerador) roda no binário `pixely`, em Go, com os modelos embutidos: veja o
[README do repositório](../README.md#instalar). Para levar um modelo treinado aqui para o binário:

```bash
python -m pixely.exportar --run runs/v05 --gerador runs_gerador/g08c --dados-gerador v6,v6s --cfg-padrao 1.4 --saida runs_gerador/pacote
```

O pacote (crítico fp16, categoria fp16, gerador int8, `meta.json`, licenças e atribuições) é publicado numa Release e
fixado em `internal/models/MANIFESTO`: [docs/desenvolvimento/release.md](../docs/desenvolvimento/release.md).

## Saídas de um treino

`runs/<nome>/`: `best_critic.pt` e `best_cat.pt` (pesos + metadados: categorias, modos, entrada), `pixely_weights.json`
(mesmos pesos em JSON; não versionado no v0.2 por ter 102 MB), `history.json` (curvas por época), `result.json`
(métricas, matrizes de confusão, baseline, argumentos). `runs/v02/varredura/` guarda os relatórios das varreduras que
escolheram a configuração. `runs/v03/`: `RELATORIO.md` (v0.2 × v0.3), `higiene.json`, `v02_no_teste_v3.json`,
`pixely_votos_v03.json` e `varredura/varredura_v03.json`. `runs/v04/`: pesos, `result.json` (validação e teste),
`history.json`, `train.log`, `sinteticos.json` e os mesmos dados da largura 64 (`w64_result.json`, `w64_sinteticos.json`).

## Revisor em 3 camadas

O revisor (hipóteses pelo mapa de defeito, correção contrafactual na região, invariância a espelho e matiz) agora faz
parte do binário: `pixely revisar sprite.png --realismo realista [--corrigido c.png] [--painel p.png]` ou a
ferramenta MCP `revisar_sprite`. Especificação: [docs/desenvolvimento/binario.md](../docs/desenvolvimento/binario.md).
