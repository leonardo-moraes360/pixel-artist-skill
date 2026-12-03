# Fontes do pixely v7: v6 + personagens multi-direção para o bloco A

Política de licenças e regra anti-IA: as do v6, sem mudança (licença aberta por item; arte em commit ou upload
anterior a 2023-01-01). Build: `treino/pixely/dataset/build_v7.py`, que parte do v6 inteiro, com os mesmos ids e
splits. Os grupos novos recebem o split pelo hash do nome do grupo (90/5/5). Resultado: **165.429** itens
(`summary.json`).

| | v6 | v7 |
|---|---:|---:|
| itens | 164.892 | 165.429 |
| bloco A (chaves h ≥ 48 com 2+ direções) | 1.266 | 1.292 |
| meta sem compostos LPC | 681 | **707** |

A prospecção que levou a estas fontes está em [docs/notas/2026-12-03-literatura-detalhe-pixel-art.md](../../docs/notas/2026-12-03-literatura-detalhe-pixel-art.md)
e na seção g06 de [docs/resultados/gerador.md](../../docs/resultados/gerador.md). Dentro das regras, todas as fontes
abertas encontradas somam pouco: o resto da meta depende de download manual do dono (OpenGameArt, Kenney) ou do
sintético 3D.

## Fontes novas

| fonte (`fonte`) | origem @ commit | licença | itens | bloco A |
|---|---|---|---:|---:|
| `v7_allacrost` | [segafan/Hero-of-Allacrost](https://github.com/segafan/Hero-of-Allacrost) @ `4f1bede6d250` (2015-09-27), `game/img/sprites/characters/*_{walk,run}.png` | GPL-2.0-or-later (`game/LICENSES`: todo `img/` original do Allacrost) | 397 | 18 |
| `v7_valyria` | [ValyriaTear/ValyriaTear](https://github.com/ValyriaTear/ValyriaTear) @ `1c882efff325` (2022-01-02), `data/entities/map/**`, quadros pelos `.lua` de animação | por arquivo em `LICENSES.txt` | 6 | 2 |
| `v7_wesnoth_addon` | add-ons do servidor do Wesnoth já baixados no v4 (`treino/raw_v4/wes_addons`), só os com último upload anterior a 2023-01-01 | GPL-2.0-or-later (política do servidor) | 134 | 2 (+4 em itens do v6) |

- **Allacrost:** folhas 192×256 em 6 colunas × 4 linhas, com as linhas frente, costas, esquerda e direita (conferido
  no desenho e nos `.lua` do Valyria Tear, que herdam o formato). Cada folha tem um pixel de marcação no canto, apagado
  antes do recorte (`sem_isolados`). Altura de 43 a 63 px (mediana 57).
- **Valyria Tear:** a maior parte das folhas repete o Allacrost e cai na deduplicação. O `LICENSES.txt` (2021-12-16)
  ainda lista as folhas pelo nome antigo `X_walk.png`; para `X_spritesheet.png` sem linha própria vale a linha do nome
  antigo (mesmo desenho, renomeado em 2015). Ficaram fora 15 folhas sem linha de licença nem nome antigo, ou com
  licença ambígua ("CC-BY-SA-3.0 / GPLv2").
- **Wesnoth:** o servidor guarda só a versão mais recente de cada add-on, então valem os add-ons cujo último upload é
  anterior a 2023 (17 com personagens). Saíram os add-ons com ART_LICENSE ou `*.license` próprios (13) e os sem arquivo
  de licença (54). Os 158 quadros que já estavam no v6 (vindos do v4 sem direção) só ganharam `anim`, `dir`, `quadro` e
  `folha` no `extra`. O Wesnoth publica sobretudo frente, costas e diagonais, por isso quase não sobe o bloco A.

| add-on | último upload | série | quadros |
|---|---|---|---:|
| Rich_Marinaccio_s_Dragons | 2018-12-19 | 1.14 | 114 |
| Default___Saurians | 2018-05-28 | 1.14 | 34 |
| War_of_the_Gods_Extras | 2021-11-23 | 1.16 | 27 |
| Shards_Era | 2022-08-02 | 1.16 | 18 |
| War_of_the_Gods | 2021-11-23 | 1.16 | 17 |
| Alternate_Default_Core | 2019-11-05 | 1.14 | 17 |
| Obscured_Folklore_Era | 2018-12-07 | 1.14 | 14 |
| Aria_of_the_Dragon-Slayer | 2021-02-24 | 1.14 | 14 |
| A_Whim_of_Fate | 2021-09-09 | 1.16 | 11 |
| Return_of_the_Monster, A_Sanguine_Tale | 2022 | 1.16 | 7 cada |
| Arabian_Nights, Blessed_Altar_Mod, The_Library_Of_Kratemaqht | 2018–2020 | 1.14 | 3 cada |
| Winds_of_Fate, Extra_Advancements_for_Default, Era_of_the_Ravagers | 2020–2022 | | 1 cada |

## Reproduzir

```bash
cd treino
C1=4f1bede6d250d68df0bdc829f58519e186f0d1f8; C2=1c882efff325c941c59aa59c93fb1256258ac845
# Allacrost: game/img/sprites/characters/*_{walk,run}.png, game/LICENSES, game/COPYING em raw_v7/allacrost/ (+ COMMIT)
# Valyria Tear: data/entities/map/**/*.{png,lua} e LICENSES.txt em raw_v7/valyria/ (+ COMMIT)
# (raw.githubusercontent.com/<repo>/<commit>/<caminho>; listas de arquivos pela API de árvores do GitHub)
python -m pixely.dataset.build_v7
python -m pixely.dataset.atribuicoes ../datasets/v7
python scripts/checar_licencas.py ../datasets/v7
```

Fontes avaliadas e recusadas na mesma prospecção: Freedoom (BSD, mas estilo FPS em 8 rotações), Flare e Widelands
(render 3D), openpixels (personagens < 48 px), pacotes do itch.io (CC0/CC-BY, mas sem prova de upload anterior a 2023)
e pseudo pixel art (os candidatos eram pinturas em escala nativa, sem grade de pixel a recuperar).
