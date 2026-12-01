# Roteiros de cena (criatividade alta)

Gerados com `tools/roteiro.py --n 4 --seed 201`, sem `--fixar`, porque o pedido não define enquadramento, luz, paleta, escala nem o detalhe narrativo. Saída bruta em `roteiro_saida.txt` e os prompts de cada variante em `roteiros.json`. Pares diferem em pelo menos 6 eixos livres (o mínimo é 3).

Pedido (vale para todas as variantes): cavaleiro de armadura sentado, escorado numa árvore no segundo plano; campo florido colorido com grama esmeralda no primeiro plano; caminho até uma vila no pé de uma colina no último plano; castelo medieval fortificado no topo da colina.

## Variante 1 (escolhida)
- Enquadramento: diagonal forte da frente para o fundo.
- Ponto de vista: personagem de frente, olhando para fora da cena.
- Momento e luz: entardecer quente em contraluz.
- Paleta: complementar vermelho × verde, com verde dominante.
- Escala: personagem grande, ocupando boa parte da altura.
- Padrão a quebrar: árvore ou massa principal do lado direito.
- Detalhe (rastro de ação recente): uma flecha de penas vermelhas cravada no tronco, um palmo acima da cabeça dele. Ela errou por pouco: a luta acabou agora, e ele se deixou cair ali, com o elmo largado na grama.
- Roteiro: o sol se põe atrás da serra, à direita da colina, e o castelo aparece como silhueta contra o céu alaranjado. A árvore fica à direita da imagem, com a copa contra a luz e a borda de baixo dourada. O cavaleiro está sentado de frente para nós, com os olhos fechados e a cabeça encostada no tronco: joelho direito erguido com o antebraço apoiado, perna esquerda caída de lado, a mão na coxa, a espada encostada na árvore. As sombras vêm na direção do observador. O caminho entra pela borda esquerda e afina em diagonal até a vila.

## Variante 2
- Horizonte baixo e céu dominante · nível do olhar · meio-dia de sol duro · paleta dessaturada com um único acento saturado no ponto focal · personagem médio · personagem virado para a esquerda.
- Detalhe (companheiro inesperado): um pardal pousado na ombreira, bicando a correia de couro.
- Roteiro: céu branco-azulado ocupando dois terços da imagem; o cavaleiro de perfil para a esquerda, sob uma árvore de sombra curta; o castelo pequeno no alto à direita.

## Variante 3
- Primeiro plano emoldurando (flores grandes na borda) · câmera rente ao chão · amanhecer frio com neblina baixa · análoga quente (âmbar, ocre, vermelho) · personagem pequeno numa paisagem enorme · caminho entrando pela lateral.
- Detalhe (natureza tomando conta): uma trepadeira com flores brancas enroscada na lâmina da espada fincada no chão.
- Roteiro: as hastes e as flores no primeiro plano viram moldura; a colina e o castelo dominam o centro, saindo da neblina; o cavaleiro é uma figura pequena junto à árvore.

## Variante 4
- Horizonte baixo e céu dominante · perfil puro · céu nublado de luz difusa · análoga fria (azul, verde-azulado, violeta) · personagem grande · horizonte fora do meio.
- Detalhe (elemento em movimento): pétalas levadas pelo vento, saindo do campo em direção ao castelo.
- Roteiro: o cavaleiro grande, de perfil, ocupa a esquerda; o céu cinza-azulado tem luz chapada; o castelo fica pequeno à direita, no fim da faixa de campo.

## Miniaturas e escolha
`miniaturas.png`: quatro miniaturas de 48×27 px, só com silhueta e 4 valores, ampliadas 4×.

Critérios da skill (§2, item 7.4) e como cada variante se saiu:
- **Silhueta legível**: na V1, o contraluz põe a árvore, o cavaleiro e a colina escuros contra o céu claro. Na V4, a luz difusa achata os valores.
- **Ponto focal claro**: na V1, o cavaleiro grande com o acento vermelho fica no terço direito. Na V3, o cavaleiro pequeno perde para a colina.
- **Leitura em cinza**: a V1 separa 3 a 4 valores (céu claro, colina média, massas escuras). A V2 (meio-dia dessaturado) e a V4 (nublado) ficam com o meio do cinza embolado.
- **Distância da solução óbvia**: a V1 quebra a árvore à esquerda, a luz do alto à esquerda e o caminho entrando por baixo, e o cavaleiro está de frente em vez de perfil para a direita.
- **Compatível com o pedido**: o pedido manda campo colorido e grama esmeralda. A V2 (dessaturada) e a V3 (análoga quente) brigam com isso, e na V2 e na V4 o horizonte baixo encolhe o campo do primeiro plano. Na V1, o verde dominante com acento vermelho reforça o pedido.

Escolha: **Variante 1**.
