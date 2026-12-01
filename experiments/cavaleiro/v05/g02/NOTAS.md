# Cavaleiro sob a árvore (g02, skill pixel-artist 0.5.0)

## Parâmetros resolvidos

`modo=realista (7,5 cabeças, cabeça 13 px) · detalhe=alto · res=cena 320×180 · tipo=cena (4 planos: campo florido / árvore + cavaleiro / prado do meio + caminho / vila, colina e castelo) · paleta=própria, 62 cores definidas (59 usadas) · luz=difusa de nuvem, de cima e um pouco à direita · criatividade=alta`

Variado pela criatividade: enquadramento (horizonte alto, chão dominante), ponto de vista (cavaleiro de frente em 3/4, olhando para fora da cena à esquerda), momento e luz (céu nublado), clima de paleta (vermelho × verde, verde dominante), escala (cavaleiro grande, ~42% da altura) e detalhe narrativo.
Suposições: não há guia de estilo, então a paleta e a luz são desta cena. O modo `realista` é o padrão (*). Fixo pelo pedido: armadura, pose sentada escorada na árvore, campo florido com grama esmeralda, caminho até a vila, castelo no topo da colina.

## Roteiro escolhido: 1, "O vento leva o recado"

Os quatro roteiros e as miniaturas estão em `roteiros.md` e `miniaturas.png` (`roteiro.py --n 4 --seed 202`, sem `--fixar`). Escolhi o 1 pelos critérios da §2.7.4:
- **Silhueta:** cavaleiro grande, escuro sobre o campo meio-claro.
- **Ponto focal:** um só, com o único vermelho saturado da cena.
- **Leitura em cinza:** boa.
- **Distância da solução óbvia:** é o roteiro que mais se afasta do clichê. O 4 (entardecer em contraluz) era o mais próximo do óbvio e escurecia a grama esmeralda que o pedido exige. O 3 deixava o cavaleiro pequeno demais para a pose ler.

## Detalhe narrativo

Uma fita vermelha, um favor de alguém do castelo, está amarrada no pulso da manopla apoiada no joelho e se solta ao vento para a esquerda. O mesmo vento leva o penacho vermelho do elmo largado na grama e arranca pétalas de papoula, que voam em direção ao castelo e ficam menores (de 2 px para 1 px, e do vermelho vivo para o vermelho apagado dos telhados). A bandeira da torre de menagem tremula para o mesmo lado. Ele está voltando para casa, e o vento chega antes dele. A fita e as pétalas leem no tamanho nativo e não competem com o rosto nem com o tabardo.

## Padrões quebrados (de forma consciente)

1. **Personagem virado para a esquerda** (é o padrão sorteado pelo roteiro): ele olha para fora da cena, do lado do castelo.
2. **Horizonte fora do meio:** a linha da terra fica a ~52/180 (29%), e o chão domina.
3. **Árvore e massa principal do lado direito**, em vez de emoldurar a esquerda.
4. **Luz que não vem do alto à esquerda:** é difusa de nuvem, de cima e um pouco à direita. As sombras de volume ficam à esquerda das peças, e as sombras projetadas são curtas, para baixo e para a esquerda.
5. **Caminho que não entra pela borda de baixo:** ele nasce no prado do meio (y≈122) e estreita até a vila.

## Paleta (59 cores usadas, de 62 definidas em `gerar_cena.py`)

As rampas são definidas no código. Hue-shift: sombras puxam para azul/violeta e luzes para amarelo. As rampas de terra distantes são a rampa esmeralda misturada com a cor do céu (`#c3cfd0`) em 16/32/48/72%, com menos tons quanto mais longe (4 → 3 → 3 → 2).

- **Céu nublado:** `#a9b8bf #b8c6ca #c3cfd0 #d3dcd9`
- **Grama esmeralda:** `#0d302e #11503f #17724c #20955a #55bb76`. Mais 12 tons com névoa (terra1–terra4).
- **Caminho:** 5 tons de terra com névoa.
- **Castelo:** `#949da2 #a6aeb1 #bac0c0`. Telhados: `#a07f7b #b6978f`.
- **Casca:** `#241d2b … #8f7860` (5 tons; cabelo e couro usam a mesma rampa).
- **Copa:** `#0f2729 … #468d4e` (5 tons).
- **Aço:** `#1a1e2b #383f50 #5c677a #8894a4 #b6c0ca #eaeeee` (o último só como brilho especular pontual).
- **Tabardo, papoulas e fita:** `#4a1426 #7c1b2b #ad2a33 #d8493b`.
- **Pele:** `#7a4a45 #ae725e #d69e7e #ecc19c`.
- **Flores:** amarelo `#c49530 #efcd4b`, branco `#e6eadc`, violeta `#5a4a98 #8a78c8`, rosa `#d679a0`.
- **Contorno:** `#15131e`.

## Checks da skill

Comandos: `python -I gerar_cena.py && python -I checks.py`, e `planos.py` (abaixo).

| Check | Resultado |
| --- | --- |
| Paleta | 59 cores distintas no PNG, todas da paleta mestre (≤ 64). PNG RGB opaco, 0 pixels semitransparentes. |
| `planos.py --fundo 60,10,135,62 --foco 168,99,222,175 --perfil` | Fundo/frente: contraste **0,47** (alvo 0,3–0,5), saturação **0,25** (≤ 0,6), detalhe **0,30** (0,25–0,5). Todos passam. |
| Foco × fundo | Contraste do cavaleiro 17,3 contra 6,7 no fundo: passa. |
| Perfil (`--perfil`, 12 faixas) | Detalhe por faixa: `0.366 0.385 0.361 0.33 0.311 0.413 0.563 0.583 0.694 0.745 0.765 0.819`. **Salto máximo 0,45 log2** (≤ 0,6): passa. Do horizonte (faixa 4) para a frente o perfil cresce de forma monotônica. As faixas 0–3 ficam um pouco acima da 4 porque a copa da árvore (2º plano) ocupa o topo direito. |
| Continuidade entre planos | O caminho estreita de 11 px até 1 px na vila. As pétalas encolhem de 2 px para 1 px rumo ao castelo. Os tufos de grama passam de 3 px na frente para 2 px no meio e traços de 2×1 ao longe, e viram massa lisa na colina. As sebes afinam com a distância. |
| Transição entre planos | A névoa cresce de forma contínua com y (`f_dist`). Entre níveis de névoa há uma faixa de manchas de 2–4 px (dithering leve), só na transição. |
| Sombra projetada / contato | Sombra curta para baixo e para a esquerda, em tons da rampa da grama, sob o cavaleiro, o pé, o elmo, a espada e a base do tronco. Oclusão de contato no tronco atrás das costas. |
| Cantos em L na borda do cavaleiro | 0 / 303 px de borda (0%, alvo ≤ 2%). |
| Buracos na silhueta | 125 px: é o espaço negativo intencional entre o braço da frente, a perna erguida e o tronco (a grama aparece por ele). Duas frestas de 2 px entre o pé A e a coxa B foram fechadas. Na cena opaca não há alfa 0. |
| Área chapada | A cor mais frequente cobre 18,6% da silhueta do cavaleiro (≤ 40%). |
| Pixels isolados em área plana | 56: 7 no fundo (seteiras e janelas da vila, 1 px por desenho), 34 no meio (pétalas, flores de 1 px do prado distante, ponta da fita) e 15 na frente (pétalas e flores). São todos detalhe intencional. Antes de transformar os tufos distantes em traços 2×1 eram 167. |
| Contorno seletivo | Só no 1º e no 2º plano (cavaleiro, elmo, tronco). Na borda voltada para a luz usa o tom mais escuro da rampa do material, no resto `#15131e`. Peças de aço sobrepostas recebem contorno interno. A espada (peça < 6 px) tem 2 tons e não tem contorno. Fundo sem contorno. |
| pixely v0.2 (`runs/v02`, leitura relativa) | `reamostrado` **0,012** (perto de 0, ou seja, parece pixel art; é a única classe que vale em cena opaca). Entre a 1ª versão medida e a final: chuvisco caiu de 0,216 para 0,185 (−14%) e bandas subiu de 0,199 para 0,217 (+9%, dentro do limite de 10%). Não há versão anterior aprovada nem referência para comparar. |
| Painel cor / silhueta preta / cinza | `painel.png`: a silhueta preta lê como figura sentada, e o cavaleiro se separa do campo em cinza pelo valor e pelo contorno. |

### Pose pelos ossos (`ossos.json`, overlay em `ossos_x4.png`)

- **Linha de ação:** pelve (207,146) → peito (209,128) → fossa (210,116) → cabeça (205,106). É uma curva em C: as costas curvam contra o tronco, e a cabeça projeta para a esquerda, olhando para fora da cena.
- **Apoios:**
  - pelve no chão (base em y≈151, com sombra de contato);
  - costas e ombro de trás no tronco (contato de 0–1 px, com oclusão pintada na casca);
  - sola do pé A no chão;
  - antebraço da frente deitado sobre o joelho erguido (o joelho fica a 0,6 px do segmento do antebraço);
  - mão de trás no colo.
- **Ângulos:**
  - joelho A (erguido): **63°**;
  - joelho B (deitado, joelho para fora): **81°**;
  - cotovelo da frente: **73°**;
  - cotovelo de trás: **127°** (relaxado, mão apoiada).

  Os dois joelhos ficam na faixa de 60–120°. Os membros são assimétricos e nenhum fica paralelo a outro.
- **Segmentos contra o cânone** (cabeça = 13 px):

| Segmento | Medido | Cânone | Leitura |
| --- | --- | --- | --- |
| Cabeça | 13 | 13 | ok |
| Coxa A | 27,6 | 26 | +1,6, perto do limite de ±1 px |
| Canela A | 20,9 | 21,7 | ok |
| Fossa–pelve | 30 | 34,7 | Mais curto: o tronco está inclinado contra a árvore e sentado. Fica fora do ±1 px, mesmo considerando o escorço. |
| Coxa B | 24,7 | 26 | Escorço leve. |
| Canela B | 15,2 | 21,7 | Escorço forte: a canela vem em direção ao observador. |
| Braço da frente | 13,6 | 19,5 | Escorço: o cotovelo avança para a câmera. |
| Antebraço da frente | 14,4 | 16,2 | Escorço. |
| Ombros | 17 | 26 de frente | Largura aparente em 3/4. |

  Os desvios declarados por escorço não foram verificados por uma vista 3D. São estimativas da projeção.

## O que não foi feito ou ficou de fora

- Não há `.aseprite`, camadas em PNG nem `build.lua`: as peças existem só dentro do script, e a camada de ossos é entregue como overlay (`ossos_x4.png` + `ossos.json`).
- `disc.py`, `extract.py` e a comparação com a referência não se aplicam, porque não há referência. O crítico pixely foi lido só contra a primeira versão desta rodada.
- O registro em `docs/arte/skill-feedback.jsonl` (§9) não foi feito, porque esta tarefa proíbe alterar arquivos fora de `g02/`.
- O tronco do cavaleiro (fossa–pelve) ficou ~4 px mais curto que o cânone por causa da inclinação. É o desvio de anatomia mais visível.
- O rosto tem só 13 px de altura: olho, nariz e boca são de 1 px, e a expressão é mínima.

## Arquivos

- `gerar_cena.py`: gerador da cena. Produz `cena.png`, `cena_x4.png`, `ossos_x4.png`, `ossos.json`, `painel.png` e `_silh.npy` (máscara usada pelos checks).
- `miniaturas.py`: gera `miniaturas.png`.
- `checks.py`: checks de paleta, alfa, pixels isolados, cantos em L, buracos e pose.
- `roteiros.md` e `roteiros.json`: roteiros e saída bruta do `roteiro.py`.
