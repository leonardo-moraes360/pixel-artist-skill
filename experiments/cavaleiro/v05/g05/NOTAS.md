# g05: cavaleiro sob a árvore (skill pixel-artist 0.5.0)

## Parâmetros resolvidos
`modo=realista (7,5 cabeças, cabeça 14 px → 105 px em pé; sentado ocupa y 96–161) · detalhe=alto · res=cena 320×180 · tipo=cena (5 planos: frente florida, cavaleiro+árvore, meio-campo, vila, colina+castelo+céu) · paleta=mestre própria, 61 cores · luz=alto à direita, filtrada pela copa · criatividade=alta. Variado: composição (câmera baixa, camadas), ponto de vista, luz, clima de paleta (análoga fria + acento carmesim), escala, detalhe narrativo`

Não havia guia de estilo nem referência, então não há ficha de referência. Paleta, modo e resolução são suposições declaradas aqui.

## Roteiro escolhido
Variante 2, "Sombra das folhas" (seed 205). Câmera baixa e camadas quase de parallax; sol filtrado pela copa em manchas; paleta análoga fria; cavaleiro grande, de perfil, virado para a esquerda, olhando o caminho até a vila e o castelo. A justificativa da escolha, critério por critério, está em `roteiros.md`. Em resumo: é a melhor silhueta e o ponto focal mais claro das quatro, fica longe da solução óbvia e é a única variante sem conflito com o que o pedido fixa (as variantes 3 e 4 brigam com o "campo colorido" e com o "caminho até a vila").

## Detalhe narrativo
A espada está cravada no chão ao lado dele, com uma trepadeira verde subindo em espiral pela lâmina e flores rosa, azuis, violeta e uma amarela até a guarda. Ele está ali há tempo bastante para a planta tomar a arma (natureza tomando conta). Reforços menores: o elmo de pluma carmesim largado na raiz e pétalas soltas no ar à frente do rosto. Tudo isso lê no tamanho nativo sem competir com o rosto e o tronco do cavaleiro.

## Padrões quebrados (§6)
1. Perfil virado para a esquerda: é o padrão sorteado pelo roteiro.
2. Árvore e massa principal na lateral direita, não na esquerda.
3. Luz do alto à direita, não do alto à esquerda: a sombra projetada vai para a esquerda e o lado de luz de copa, tronco, colina, castelo e casas fica à direita.
4. O caminho não entra pela borda de baixo. Ele nasce no meio-campo, aos pés da espada, e sobe estreitando até a vila.

Todas servem à composição: o olhar dele (para a esquerda) e o caminho levam ao castelo, que fica no terço esquerdo.

## Paleta mestre (61 cores, quantizada por construção e conferida por código)
| Rampa | Cores (escuro → claro) |
| --- | --- |
| céu | #4e6aac #6683c0 #86a2d2 #a9c2e2 #cbdcec |
| nuvem | #bccde8 #e6eef6 |
| colina (névoa) | #4f7894 #5f8ba2 #729db0 #88b0bc |
| castelo/vila | #617498 #7589a6 #93a7c0 · telhado #6e6290 |
| campo longe / meio | #4f8f86 #68a592 · #2f6e5c #3d8667 #529e72 |
| grama esmeralda | #0e3a32 #145440 #1b6e4e #24895a #33a868 #5ccb84 |
| caminho | #8f9090 #b0aa9e #d2c9b6 |
| casca | #211c28 #382d3a #52434e #726064 |
| folhas | #0f2f30 #164538 #1f6048 #2e7c55 #4c9c60 |
| aço | #151a28 #2e3850 #4e5c7c #7a8bad #b2c2dc #ffffff (branco só no brilho especular) |
| carmesim (acento focal) | #3e0c1c #6e1628 #a42438 #d84a52 |
| pele / cabelo | #6a4244 #a46c58 #d69c7c · #3a2c38 |
| flores | violeta #6a44b0 #b898ec · azul #2c58c8 #6a9af2 · magenta #b0347e #ee78b4 · amarelo #dcb23a #fff0a0 |
| contorno | #0a1418 |

## Checks (resultados de `checks.py` → `checks.json`, `planos.py` → `planos.json`, painel em `painel_x3.png`)
- Paleta: 61 cores usadas, 0 fora da paleta mestre. PNG RGB opaco, 0 pixels semitransparentes.
- `planos.py --fundo 40,30,160,100 --foco 195,95,262,162 --perfil` (fundo = colina + castelo; foco = cavaleiro):
  - Razões fundo/frente: contraste 0,497 (alvo 0,3–0,5, **no limite**), saturação 0,55 (≤ 0,6), detalhe 0,40 (alvo 0,25–0,5). As três passam.
  - Contraste do foco 24,4 contra 9,3 do fundo: passa.
  - Perfil (12 faixas): 0,618 0,411 0,530 0,358 0,482 0,369 | 0,497 0,675 0,649 0,672 0,910 0,828. salto_max = 0,59 log2 (alvo ≤ 0,6, **no limite**), entre as faixas 0 e 1 (céu com copa). Do horizonte (faixa 6) para a frente o perfil cresce de forma aproximadamente monotônica, com duas quedas leves: a faixa 8 (−0,03) e a última (−0,08, onde o capim alto deixa áreas mais chapadas).
- Continuidade entre planos: o caminho estreita de 30 px para 2 px até a vila. A cerca ao lado dele encolhe de 7 px para 1 px. As flores diminuem com a distância (cruz de 5 px → cruz de 3 px → 2 px → 1 px com haste) e os tufos de grama também (3–4 px → 2 → 1). A névoa é contínua: as três rampas do chão se misturam por dithering só na faixa de encontro.
- Sombra projetada e oclusão de contato: 56 px de tom escuro de chão sob a pelve e os pés, 76 px na base do tronco, mais sombras curtas para a esquerda sob a espada, as árvores do meio-campo e a base das casas. A sombra da copa no chão tem manchas de luz.
- Silhueta do cavaleiro: 0 buracos (folgas de 1–10 px entre peças viraram juntas escuras da armadura). Cantos em L na borda: 0,9% (≤ 2%). Maior cor: 26,7% da silhueta (≤ 40%).
- Valor: L* médio de 33,9 no cavaleiro contra 46,4 na vizinhança (diferença de 12,5, ≥ 12). Bases adjacentes: aço–carmesim 20,9, pele–cabelo 31,1, aço–casca 27,4. A comparação entre as bases aço e grama dá só 7. Quem separa o cavaleiro do fundo é ele estar na sombra da copa, com manchas de luz, e o contorno; a leitura em cinza no painel confirma.
- Pixels isolados: 2 em área plana, as janelas do castelo, que ficaram de propósito. Os outros 2.190 isolados são textura e flores intencionais; 72% deles estão no primeiro plano.
- Pose pelos ossos (`ossos.json`, overlay em `ossos_x4.png`, camada em `bones_layer.png`):
  - Linha de ação: cabeça → pescoço → cintura → pelve, tronco inclinado 14° para trás contra a árvore.
  - Apoios: costas no tronco (distância de 0 px entre silhueta e casca), pelve no chão (y 161, com oclusão), pés no chão (y 160 e 161) e mão da frente caída sobre o joelho levantado.
  - Ângulos: joelho da frente 70°, joelho de trás 110° (os dois dentro de 60–120°); cotovelo da frente 99°, de trás 137° (apoiado no chão, quase todo oculto atrás do tronco); quadris 64° e 84°. Braços e pernas são assimétricos.
  - Segmentos contra o cânone (cabeça = 14 px): cabeça 14,3; pescoço→pelve 37,1 (alvo 37,3); coxas 28,3 e 28,6 (28); canelas 23,8 e 22,6 (23,3); braço da frente 21,4 (21); antebraços 17,0 e 16,2 (16,8). Tudo dentro de ±1 px, exceto o braço de trás (19,3, −1,7), que aponta um pouco para longe da câmera e fica oculto.
  - Escorço: os membros estão no plano do perfil, então não há encurtamento a compensar.
- Crítico pixely v0.2 (pesos locais `pixely/runs_v2/final/w32`): reamostrado 0,024 (perto de 0, ou seja, parece pixel art) e chuvisco 0,034. Pela §8, em cena opaca só a classe `reamostrado` vale; as outras saem da distribuição.

## O que não foi feito / limitações
- Não há versão anterior nem referência, então o crítico e o discriminador não foram lidos de forma relativa. O pixely rodou com os pesos locais do repositório, sem conferir o SHA256 da Release.
- Não entreguei `.aseprite` com camadas por peça, só a camada `bones` em PNG e o overlay. As peças existem no script (`add_piece`), mas não foram exportadas uma a uma.
- A manopla sobre o joelho e o braço de trás ficaram simplificados (massa de 2–3 tons). O olho é 1 px e lê pouco no tamanho nativo.
- O "personagem grande" do roteiro ficou moderado: sentado, ocupa cerca de 37% da altura do quadro. Crescer mais esconderia a vila e o castelo, que o pedido exige.
- Duas métricas passaram no limite: o contraste fundo/frente (0,497) e o salto do perfil (0,59).
- O registro em `docs/arte/skill-feedback.jsonl` (§9) não foi feito, porque a instrução era escrever só nesta pasta.

## Arquivos
`cena.png` (320×180 nativa), `cena_x4.png` (4× nearest), `gerar_cena.py` (gerador), `miniaturas.py` / `miniaturas.png` / `miniatura_1..4.png`, `roteiros.md`, `roteiro_raw.txt`, `checks.py` / `checks.json`, `planos.json`, `pixely.json`, `painel_x3.png` (cor / silhueta preta / cinza + cena em cinza), `ossos_x4.png`, `bones_layer.png`, `ossos.json` e `_mascara_cavaleiro.npy` (máscara usada pelos checks).

Para reproduzir:
`/home/leonardo/workspace/pessoal/pixel-artist-skill/pixely/.venv/bin/python -I gerar_cena.py && …/python -I checks.py && …/python -I miniaturas.py`
