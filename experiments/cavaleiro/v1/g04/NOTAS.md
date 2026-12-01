# Cavaleiro sob a árvore (g04)

## Parâmetros resolvidos

`modo=realista · detalhe=médio · res=média (cavaleiro ~7 cabeças de 9–10 px, ~63–70 px em pé; 40 px sentado) · tipo=2D side-view (cena estática) · paleta=mestre própria (64 cores) · luz=alto à esquerda · cena=256×160 px`

## Suposições

- Nada além do modo era citado no pedido e o projeto não tem guia de estilo (`docs/arte/` não existe). Por isso usei os padrões da skill: realista, médio, resolução média, 2D.
- É uma ilustração (cena) e não um sprite de jogo. Não há animação, direções, spritesheet nem `.aseprite` com camada `bones`. O "esqueleto" ficou nas coordenadas de juntas do script (ombro, cotovelo, pulso, quadril, joelho, tornozelo).
- Cavaleiro em perfil, olhando para a direita, de costas contra o tronco. Uma perna está dobrada com o antebraço apoiado no joelho e a outra está estendida. Usa elmo fechado com pluma carmesim. Coloquei, por conta própria, o escudo encostado no tronco e a espada fincada no chão.
- Planos: primeiro plano com o campo florido sobre grama esmeralda (y ≥ ~130). Segundo plano com a árvore e o cavaleiro. Último plano com o caminho de terra até a vila, a vila no pé da colina e o castelo fortificado no topo (torre de menagem, duas torres com telhado cônico, ameias, portão e bandeira). Há também uma estradinha que sobe da vila até o portão.
- Os planos do fundo são mais frios e menos saturados. O carmesim (pluma, saia, escudo) é o ponto quente de foco.
- Inventei a paleta. Ela não deriva de nenhuma referência.

## Arquivos

- `cena.png`: 256×160, RGB opaco, 64 cores. `cena_x4.png`: 1024×640 (nearest).
- `gerar_cena.py`: gerador. É determinístico, com seed 7.
- `checks.py`: checks. A saída está em `checks_saida.txt`.
- `painel.png`: painel do recorte do cavaleiro em cor, silhueta preta e escala de cinza, a 4×. `cena_cinza_x4.png`: a cena inteira em cinza.
- `_indices.npy`, `_mask_cavaleiro.npy`, `_mask_so_cavaleiro.npy`: intermediários usados pelos checks.

## Paleta mestre (64)

| Material | Cores (escuro → claro) |
| --- | --- |
| contorno | 1b1f2e |
| céu | 4f82cc 6e9ddc 93bbe9 bcd6f2 |
| nuvem / flor branca | cfdcee eaf1fa |
| colinas distantes | 86a3b6 9bb6c6 |
| colina do castelo | 4a6e68 5d8878 72a08a 8bb39c |
| pedra do castelo | 5d5a78 7f7d98 a2a1b8 c3c2d2 |
| telhado das torres | 4c5784 6876a6 |
| paredes da vila | bfae90 e6d8ba |
| telhados da vila | 7e4236 a85a40 |
| terra / caminho | 81633f ab875a d2ae78 ead0a0 |
| grama esmeralda | 125540 177553 1f9a65 2eb878 72d9a0 |
| campo distante | 7fb894 9ccaa6 |
| casca | 2b1d1a 4a3022 6b4630 8c6243 ad845c |
| folhagem | 0f3527 1a553a 2a7644 43984f 7cbf5f |
| aço | 2c3650 485878 6f84a4 a3b4cb dce5f1 + brilho ffffff |
| carmesim (pluma, saia, escudo, flor vermelha) | 561327 8c1d2f c2303b e5604c |
| ouro / flor amarela | 8a5a1a d29a2c f5d35e |
| flores | violeta 6a3a9e a466de · rosa c45a8a f38fbd · laranja f59a3a · azul 3e64c4 6c9cf2 |

O branco puro (ffffff) aparece só em 4 brilhos especulares no aço.

## Técnicas aplicadas

- Cada peça (membros em cápsula, couraça, elmo, tufos da copa, tronco, escudo) é sombreada pela direção da luz. A massa de sombra fica no lado de baixo e à direita, com largura k de 2 a 5 px conforme o tamanho da peça. O highlight fica na borda de cima e à esquerda. Não há pillow shading.
- O contorno é seletivo. Nas bordas de baixo e da direita usa a cor de contorno. Nas bordas de cima e da esquerda usa o tom mais escuro do próprio material. Isso também separa as peças de aço sobrepostas.
- Não há contorno nos planos do fundo, para que eles recuem. Há transições em xadrez de 2 px no céu e no gramado. A textura de casca e folhas desloca o pixel para o tom distinto seguinte da rampa.
- Limpeza de doubles: a borda da silhueta do cavaleiro foi limpa por código. Também por código, os espaços fechados entre braço, coxa e tronco foram preenchidos com aço em sombra, como o braço de trás.

## Checks da skill (saída de `checks.py`)

| Check | Resultado |
| --- | --- |
| Paleta | 64 cores usadas, 0 fora da paleta mestre, 0 pixels semitransparentes (RGB opaco) |
| Silhueta | 0 buracos na silhueta do cavaleiro com a espada |
| Linhas | Cavaleiro: 0 doubles. Ainda há 6/164 cantos em L (3,7%), todos em ângulos retos de verdade (elmo, sabatons). A espada tem 10/84 (11,9%) por causa da guarda reta e do pomo retangular. **Acima do limite de 2% da skill.** |
| Valor | Todos os 15 pares de materiais adjacentes têm diferença de luminância ≥ 12. Os menores são escudo × tronco (14,4), caminho × campo distante (15,8) e castelo × céu (16,4). Telhados × colina era 11,6 e passou a 33,4 depois que escureci os telhados. |
| Degraus de rampa | O menor degrau é 21 (casca). Não há tons repetidos. |
| Proporção | Elmo de 9–10 px. Sentado, mede 40 px do topo do elmo ao chão (≈ 4 cabeças até a pelve, conforme o cânone). Em pé daria ≈ 7 cabeças. |
| Prévia | Painel em cor, silhueta e cinza em `painel.png`. Prévia a 4× em `cena_x4.png`. |

## Não feito / pendente

- Não há `.aseprite` com camadas nem camada `bones`. Também não gerei normal map nem GIF, porque é uma cena estática.
- O check de cantos em L fica acima de 2% nos ângulos retos de propósito (espada, sabatons). Arredondar esses cantos exige decidir o desenho à mão.
- Não comparei com uma referência, porque nenhuma foi fornecida.
- Não registrei a rodada no log `skill-feedback.jsonl` (seção 9), porque a instrução era escrever só nesta pasta.
