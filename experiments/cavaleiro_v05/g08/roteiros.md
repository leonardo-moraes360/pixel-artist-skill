# Roteiros de cena (g08)

Gerados com `tools/roteiro.py "<pedido>" --n 4 --seed 208`, sem `--fixar`. O pedido trava o conteúdo: cavaleiro de armadura sentado e escorado na árvore no segundo plano, campo florido com grama esmeralda na frente, caminho até a vila no pé da colina, castelo no topo. Os prompts completos estão em `roteiros.json`. Menor diferença entre dois roteiros: 6 eixos livres (o mínimo é 3).

O detalhe narrativo de cada roteiro foi inventado por mim dentro da categoria sorteada.

## Roteiro 1: o campo ao meio-dia
- Enquadramento: horizonte baixo, com o céu dominando.
- Ponto de vista: perfil puro.
- Luz: meio-dia de sol duro, com sombras curtas.
- Paleta: análoga quente (âmbar, ocre, vermelho). A grama continua esmeralda porque o pedido manda.
- Escala: cavaleiro pequeno numa paisagem enorme.
- Padrão quebrado: ponto focal fora do centro, com muito espaço negativo.
- Detalhe (natureza tomando conta): uma trepadeira com flores enrolada na lança fincada ao lado dele.

## Roteiro 2: a neblina do amanhecer
- Enquadramento: horizonte alto, com o chão dominando.
- Ponto de vista: câmera baixa, quase rente ao chão. As flores do primeiro plano ficam enormes.
- Luz: amanhecer frio, com neblina baixa que esconde a vila.
- Paleta: dessaturada, com um único acento saturado (o tabardo).
- Escala: cavaleiro médio.
- Padrão quebrado: árvore do lado direito.
- Detalhe (rastro de ação recente): uma flecha cravada no tronco, acima da cabeça dele, e o escudo amassado.

## Roteiro 3: o céu de chuva
- Enquadramento: camadas bem separadas, quase em parallax.
- Ponto de vista: câmera alta, olhando de cima.
- Luz: pouco antes da chuva, com céu escuro e chão iluminado.
- Paleta: tons pastel de manhã.
- Escala: cavaleiro grande.
- Padrão quebrado: o caminho entra pela lateral.
- Detalhe (contraste de escala): uma joaninha andando na manopla de aço.

## Roteiro 4: o veterano no entardecer (escolhido)
- Enquadramento: horizonte alto (y = 62 de 180, ou 34%), com o chão dominando.
- Ponto de vista: tronco de 3/4 de frente, com a cabeça em perfil olhando para fora da cena, à esquerda, na direção do castelo.
- Luz: entardecer quente em contraluz. O sol está baixo, atrás e um pouco à esquerda.
- Paleta: complementar, céu laranja × azul-violeta, aço azulado, tabardo azul.
- Escala: cavaleiro pequeno. Sentado, ele tem cerca de 35 px de altura (y de 102 a 136) numa cena de 180.
- Padrão quebrado: cavaleiro virado para a esquerda.
- Detalhe (marca do tempo): o elmo, largado no capim ao lado do quadril, virou vaso. Saem flores e capim pela viseira e pela nuca, e a mão dele ainda descansa em cima do elmo. O cavaleiro está parado ali há tempo suficiente para o campo crescer dentro do elmo; o cabelo e a barba grisalhos sustentam a mesma ideia de um veterano que já não usa o elmo.

## Miniaturas (`miniaturas.png`, 48×27 cada, silhueta e 4 valores)

| Roteiro | Contraste de valor entre o cavaleiro e o entorno | Área do cavaleiro | Leitura |
| --- | --- | --- | --- |
| 1 | 101 | 11 px | Contraste alto, mas o cavaleiro tem 11 px na miniatura (cerca de 15 px sentado na cena): a silhueta não lê. |
| 2 | 49 | 25 px | A silhueta se funde no tronco e na sombra. É o pior em cinza. |
| 3 | 69 | 165 px | Lê bem, mas a câmera alta e o cavaleiro grande tiram a árvore do segundo plano e cortam a vila. Fica longe do pedido. |
| 4 | 61 | 30 px | O cavaleiro se funde no tronco escuro, o que se resolve com luz de recorte e com o tabardo azul. Ponto focal claro: o caminho leva o olho até ele. |

**Escolha: roteiro 4.** Avaliei pelos critérios da skill:
- Silhueta legível: o 1 falha (11 px).
- Ponto focal claro: no 4, o caminho que estreita termina nos pés do cavaleiro, e ele olha para o castelo. Assim o olho percorre a imagem do cavaleiro até o castelo.
- Leitura em cinza: o 2 é o pior. O 4 tem o problema do tronco escuro, que se resolve com o recorte.
- Distância da solução óbvia: o 4 tem contraluz ao entardecer em vez de luz do alto à esquerda, árvore à direita em vez de emoldurar a esquerda, cavaleiro virado para a esquerda e horizonte alto. É o que mais se afasta da composição padrão.

O horizonte alto também dá espaço para o caminho até a vila que o pedido descreve. O usuário não estava presente para escolher.
