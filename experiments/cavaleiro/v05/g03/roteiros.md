# Roteiros de cena (g03)

Pedido: cavaleiro de armadura, sentado e escorado numa árvore (segundo plano); campo florido colorido com grama esmeralda na frente; caminho até uma vila no pé de uma colina ao fundo; castelo medieval fortificado no topo da colina.

Os eixos saíram de `tools/roteiro.py --n 4 --seed 203`, sem `--fixar`: o pedido não trava nenhum eixo do roteiro, só o conteúdo. A menor diferença entre pares de roteiros é de 6 eixos livres (o mínimo exigido é 3). A saída bruta, com os prompts de arte, está em `roteiros.json`. O detalhe narrativo concreto de cada roteiro foi inventado aqui, dentro da categoria sorteada. Miniaturas (48x27, silhueta e 4 valores): `miniaturas.png`.

## Roteiro 1: "O vento leva as pétalas"
- Enquadramento: diagonal forte da frente para o fundo. Ponto de vista: nível do olhar.
- Luz: céu nublado de luz difusa. Paleta: dessaturada, com um único acento saturado no ponto focal.
- Escala: personagem grande. Padrão quebrado: luz vindo da direita.
- Detalhe narrativo (elemento em movimento): uma rajada arranca pétalas do campo e as leva em fila, pela diagonal do caminho, até o castelo. É o primeiro vento de uma tempestade que vem chegando.
- Cena: cavaleiro grande à esquerda, de costas para o tronco; o caminho corta a imagem do canto de baixo à direita até a vila no alto à esquerda.
- Conflito com o pedido: a paleta dessaturada briga com o "campo florido colorido com grama esmeralda", que é explícito e prevalece. Sobraria pouca coisa do roteiro.

## Roteiro 2: "Antes da chuva"
- Enquadramento: flores e galhos na borda emoldurando a cena. Ponto de vista: câmera alta, olhando de cima.
- Luz: pouco antes da chuva, céu escuro e chão iluminado. Paleta: análoga quente (âmbar, ocre, vermelho).
- Escala: personagem pequeno numa paisagem enorme. Padrão quebrado: personagem virado para a esquerda.
- Detalhe narrativo (rastro de ação recente): uma flecha cravada no tronco, um palmo acima da cabeça dele, e o escudo amassado de lado. A emboscada foi há pouco.
- Conflito com o pedido: a paleta âmbar puxa a grama esmeralda para o oliva, e o cavaleiro pequeno visto de cima perde a leitura de "sentado e escorado".

## Roteiro 3: "Entardecer em contraluz" (ESCOLHIDO)
- Enquadramento: horizonte baixo e céu dominante (o céu ocupa cerca de 65% da altura). Ponto de vista: perfil puro.
- Luz: entardecer quente em contraluz, com o sol baixo no fundo entre o castelo e a árvore. Paleta: complementar laranja x azul (céu índigo e pêssego, aço e grama frios contra o recorte quente).
- Escala: personagem médio, equilibrado com o cenário (52 px em pé, cerca de 28 px sentado).
- Padrão quebrado (sorteado): caminho entrando pela lateral esquerda, e não pela borda de baixo.
- Detalhe narrativo (contraste de escala): uma borboleta azul de 3x2 px pousada no dorso da manopla de aço que ele deixou cair sobre o joelho. Ele está parado há tempo bastante para ela confiar. O elmo tirado e a espada encostada no tronco reforçam a pausa.
- Cena: árvore e cavaleiro no terço direito; ele olha para a esquerda, para o castelo recortado contra o brilho do sol. O caminho vem da borda esquerda, estreita e chega à vila no sopé, logo abaixo do sol.

## Roteiro 4: "O elmo virou ninho"
- Enquadramento: horizonte alto e chão dominante. Ponto de vista: 3/4 por trás do personagem.
- Luz: meio-dia de sol duro e sombras curtas. Paleta: complementar vermelho x verde, com o verde dominante.
- Escala: personagem pequeno numa paisagem enorme. Padrão quebrado: luz vindo da direita.
- Detalhe narrativo (marca do tempo): um ninho de pardal dentro do elmo largado no capim, com um filhote espiando pela viseira.
- Conflito com o pedido: visto de 3/4 por trás, o próprio tronco esconde o cavaleiro escorado, e o cavaleiro pequeno some no campo.

## Escolha

Critérios da skill (§2, item 7.4), aplicados às miniaturas:

| Critério | R1 | R2 | R3 | R4 |
| --- | --- | --- | --- | --- |
| Silhueta legível | fraca: o cavaleiro grande se funde com o tronco | fraca: cavaleiro de 2-3 px | **forte**: perfil sentado, joelho erguido, contra a cordilheira clara | fraca: o tronco cobre o cavaleiro |
| Ponto focal claro | médio | fraco | **forte**: árvore escura e cavaleiro contra o céu de entardecer | fraco |
| Leitura em cinza | média (nublado achata os valores) | boa (céu escuro x chão claro) | **forte**: contraluz separa o escuro do claro em todos os planos | média |
| Distância da solução óbvia | média | alta | **alta**: quebra luz do alto à esquerda, horizonte no meio, árvore à esquerda e caminho por baixo | média |
| Respeita o pedido explícito | não (paleta dessaturada) | parcial (grama sai do esmeralda) | **sim** | parcial |

Escolhido: **roteiro 3**. É o único que passa nos quatro critérios sem contrariar o pedido explícito: grama esmeralda e flores coloridas continuam saturadas no primeiro plano, e o laranja x azul fica no céu e na luz.
