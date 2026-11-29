# g03: cavaleiro escorado na árvore, contraluz de entardecer

## Parâmetros resolvidos

`modo=realista (7,5 cabeças, cabeça 7 px, 52 px em pé) · detalhe=alto · res=cena 320x180 · tipo=cena (4 planos: campo florido / árvore, cavaleiro e campo médio / vila, caminho e colina / castelo, cordilheira e céu) · paleta=mestre de 64 cores (63 usadas) · criatividade=alta`

Suposições declaradas (o repositório não tem guia de estilo para esta cena): modo realista, detalhamento alto e 320x180 são os padrões da skill para `tipo=cena`. Variado pela criatividade: enquadramento, ponto de vista, momento e luz, clima de paleta, escala e detalhe narrativo (roteiro 3). Fixo pelo pedido: armadura, sentado e escorado na árvore do segundo plano, campo florido colorido com grama esmeralda na frente, caminho até a vila no pé da colina e castelo fortificado no topo.

## Roteiro escolhido e por quê

Roteiro 3 de `roteiros.md` (eixos sorteados por `roteiro.py --seed 203`): horizonte baixo com céu dominante, perfil puro, contraluz de entardecer, paleta complementar laranja x azul, personagem médio, caminho entrando pela lateral.

Por quê, pelos critérios da skill:
- é a silhueta mais legível das quatro miniaturas (perfil sentado, joelho erguido, contra a cordilheira clara);
- tem o ponto focal mais claro (árvore escura e cavaleiro contra o brilho do sol);
- tem a melhor leitura em cinza, porque a contraluz separa os valores em todos os planos;
- é a solução mais distante da óbvia;
- é o único roteiro que não contraria o pedido explícito: R1 pede paleta dessaturada, R2 puxa a grama para o âmbar, e em R4 o tronco esconde o cavaleiro.

## Padrões quebrados (§6)

1. **Caminho entrando pela lateral** (o padrão sorteado): o caminho nasce na borda esquerda, a 15 px de largura, e estreita até 1 px na vila.
2. **Luz do alto à esquerda**: a luz é uma contraluz baixa, vinda do fundo. O sol está em (178,108), atrás da cena, e cada objeto recebe recorte do lado virado para ele: o cavaleiro e o tronco à esquerda, as casas e o castelo à direita.
3. **Horizonte no meio**: o horizonte está em y=126 (70% da altura), com o céu dominante.
4. **Árvore ou massa principal emoldurando a esquerda**: a árvore fica no terço direito e corta a borda direita e a de cima.

O perfil virado para a direita também não aparece: o cavaleiro olha para a esquerda, para o castelo. Isso decorre da composição, não foi uma quebra sorteada.

## Detalhe narrativo

Uma **borboleta azul (3x2 px)** pousada no dorso da manopla de aço, caída sobre o joelho erguido. Categoria: contraste de escala. Ele está imóvel há tempo bastante para ela confiar. O elmo tirado na grama e a espada encostada no tronco contam a mesma pausa depois da viagem pelo caminho. A borboleta lê no tamanho nativo (azul-claro sobre aço, contra o campo enevoado) e não disputa com o rosto, que é o ponto de maior contraste.

## Paleta mestre (64 cores; `#45131f` ficou sem uso)

| Rampa | Cores |
| --- | --- |
| céu (8) + sol | `#262a55 #353e77 #4d5b96 #7878ab #b18ba6 #dd9a84 #f0bb78 #f8daa0` + `#fff1cf` |
| cordilheira, colina e castelo | `#c4909c` · `#716789 #807598 #9084a3 #bd979b` |
| telhados | `#74506a #a6656a` |
| grama esmeralda | `#0a3a30 #10543f #157350 #1c9460 #36b574 #9fd16a` |
| grama com névoa (misturas com `#c6a890`) | `#50715b #589b71 #68b07e #8f8f78 #93a282 #9bac88` |
| copa (fundo) | `#0b2626` (mais G0 a G3, G5 e `#f0bb78` no recorte) |
| flores (luz, sombra) | vermelha `#e8503e #a83038` · amarela `#f7d44c #c79a30` · branca `#f2ece0 #bcb4c4` · violeta `#9a6ad8 #6a44a8` · rosa `#f28cb4 #c05a8a` · azul `#5c9ee8 #3a66c0` · laranja `#f59a3c #c0682c` |
| borboleta | `#b4dcfa` (mais o azul das flores) |
| tabardo | `#45131f #742030` + `#a83038 #e8503e` (as mesmas das flores vermelhas) |
| pele | `#5e3430 #94574a #c07e62 #f0b486` |
| aço | `#181b2c` (contorno) `#2d3249 #4a5170 #747c9b #bcc3d6`; o brilho especular usa `#f8daa0` |
| casca e cabelo | `#22161c #382828 #523d30 #76573c #c98a52` |
| caminho | `#57403a #7e5e4b #a37d5d #cba374` |

Toda cor é quantizada à rampa do próprio material. O chão é calculado em Lab (sombra mais névoa contínua com a distância) e quantizado para a cor mais próxima do subconjunto grama + névoa.

## Checks (`verificar.py`, saída completa em `checks.json`; painel em `painel.png`)

- **Paleta e alfa**: 63 cores distintas, 0 fora da paleta mestre. `cena.png` é RGB opaca, sem semitransparência. `cena_x4.png` tem 1280x720 (nearest).
- **Silhueta do cavaleiro**: 418 px, 0 buracos. Cantos em L na linha de contorno: 0,0% (alvo ≤ 2%). A maior cor cobre 25,6% da silhueta (alvo ≤ 40%).
- **Valor** (ΔL* entre as cores-base, sem contar o contorno; alvo ≥ 12): aço x tabardo 13,3; pele x cabelo 25,7; cavaleiro x entorno 12,3; tabardo x tronco no contato 12,5; espada x tronco 34,4.
- **Pixels isolados**: chuvisco (pixel solto em área plana) = 0. Outros 22 são soltos de propósito (flores de 1 px do meio-plano e janelas acesas do castelo). Os demais isolados estão em textura com vizinhança mista: pontas de tufo, flores e pontilhado das faixas do céu.
- **`planos.py --frente 152,180 --fundo 40,60,150,126 --foco 206,119,249,150 --perfil`**:
  - razões fundo/frente: contraste **0,49** (faixa 0,3–0,5), saturação **0,59** (≤ 0,6), detalhe **0,40** (faixa 0,25–0,5). Passa nas três.
  - foco: contraste 18,9, maior que o do fundo (8,35). Passa.
  - perfil (12 faixas, de cima para baixo): `0.403 0.347 0.396 0.412 0.391 0.321 0.272 0.301 0.454 0.556 0.712 0.802`. Maior salto 0,59 em log2, entre as faixas 7 e 8 (alvo ≤ 0,6). Passa. Do horizonte para a frente o perfil cresce de forma monotônica (0,27 → 0,80).
- **Continuidade entre planos**: o caminho estreita de 15 px a 1 px. Os mourões ao longo dele caem de 7 px a 1 px. Os tufos crescem com a proximidade (1 px junto ao horizonte, 2–3 px no meio, 4–5 px na frente), e as flores também (1 px, 2 px, 3 px e cruz de 5 px). A névoa cresce em gradiente com a distância, com uma faixa de tom intermediário entre o campo verde e o enevoado.
- **Sombra projetada**: as sombras irradiam do pé do sol no horizonte. A da árvore desce para a direita (1.417 px). Há oclusão de contato sob o cavaleiro, o elmo e as raízes, e nas costas dele contra o tronco. As árvores do meio-plano projetam sombra para longe do sol.
- **Pose pelos ossos** (`ossos.png`, `ossos_x8.png`, `camada_bones.png`):
  - segmentos dentro do cânone com tolerância de ±1 px: cabeça 7,3; topo da cabeça até a base da pelve 28,1 (4 cabeças = 28); coxas 14,2 e 13,4 (14); canelas 12,2 e 11,4 (12); braços 10,0 e 10,4 (10,5); antebraços 9,2 e 8,5 (9).
  - ângulos: joelho da frente 85,7° e joelho de trás 115,6° (faixa 60–120°); cotovelo apoiado na coxa 102,5°; cotovelo de trás, apoiado no chão, 127,3°; quadril 58° e 71°.
  - linha de ação: curva em C, com flecha de 2,6 px da pelve à cabeça. As costas acompanham o tronco e a cabeça vai para a frente.
  - apoios: base da pelve no chão (y=149); costas encostadas no tronco (distância 0 px); pés no chão; antebraço sobre o joelho.
  - assimetria: braço da frente dobrado sobre o joelho e o de trás estendido no chão; perna da frente erguida e a de trás mais baixa e aberta.
- **Crítico pixely v0.2** (`pixely.json`): `reamostrado` 0,009, perto de 0, ou seja, "parece pixel art". Pela skill, numa cena opaca só essa classe vale. As outras classes (flat 0,39, bandas 0,29) ficam registradas apenas como referência e não servem de juiz.

## O que não passou ou ficou no limite

- **Caixa do fundo**: escolhi `40,60,150,126` (colina e castelo, com o mínimo de céu), como `planos.py` recomenda. Com caixas que pegam mais céu, o contraste do fundo sobe por causa do brilho do entardecer:
  - `30,48,175,126` dá 0,70;
  - a faixa padrão dá 0,89, e a saturação e o detalhe também falham, porque ela pega a copa e o sol.
- **Margens apertadas**: contraste (0,49), saturação (0,59) e salto do perfil (0,59) passam por pouco.
- **Perfil acima do horizonte**: não é monotônico. As faixas do céu (0,32–0,41) têm mais detalhe que as da colina (0,27–0,30) porque a copa, que é segundo plano, ocupa o alto à direita. Foi uma escolha consciente de composição (a árvore emoldura a direita). Nenhum salto passa de 0,6.
- **Contraluz**: em quase todas as peças a massa de sombra fica com a maior parte da área, e a luz vira recorte de 1–2 px. A borda da silhueta virada para o sol usa esse recorte em vez do tom mais escuro da rampa, como permite a "luz de recorte opcional no ponto focal".
- **Alguns pixels removidos**: a limpeza de silhueta tirou pontas de 1 px e cantos convexos da união das peças. A cabeça, desenhada à mão, ficou protegida.
- **Entregáveis que não fiz**:
  - não gerei `.aseprite` nem `build.lua`; a camada de ossos sai como PNG (`camada_bones.png`);
  - não gerei normal maps;
  - não registrei a rodada em `docs/arte/skill-feedback.jsonl`, porque a instrução era escrever só nesta pasta.
- **Dois verificadores**: não houve otimização automática, então não usei discriminador de referência. O segundo verificador foi o pixely, mais a inspeção visual.

## Arquivos

- `gerar.py`: script gerador.
- `verificar.py`: checks.
- `miniaturas.py`: miniaturas.
- `cena.png` e `cena_x4.png`: a cena nativa e ampliada.
- `miniaturas.png` e `miniatura_1..4.png`: miniaturas dos roteiros.
- `roteiros.md` e `roteiros.json`: roteiros.
- `painel.png`: painel cor / silhueta / cinza.
- `ossos.png`, `ossos_x8.png` e `camada_bones.png`: overlay e camada de ossos.
- `checks.json`, `pixely.json` e `mascaras.npz`: saídas de verificação.

Para reproduzir:
`/home/leonardo/workspace/pessoal/pixel-artist-skill/pixely/.venv/bin/python -I gerar.py && .../python -I verificar.py`
