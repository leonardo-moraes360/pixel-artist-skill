# Roteiros de cena (g07)

Gerados com `tools/roteiro.py --seed 107 --n 4` (saída bruta em `roteiros_raw.json`). Nenhum eixo foi travado com `--fixar`: o pedido não define luz, ponto de vista nem escala. Menor diferença entre pares: 6 eixos livres (o mínimo exigido é 3).

O que vale para todos os roteiros, porque o pedido define: cavaleiro de armadura sentado, escorado numa árvore; campo florido colorido com grama esmeralda em primeiro plano; caminho até uma vila no pé de uma colina; castelo fortificado no topo da colina.

O detalhe narrativo de cada roteiro foi inventado por mim dentro da categoria que o `roteiro.py` sorteou.

## Roteiro 1: emoldurado, perfil, luz em manchas

- Enquadramento: o primeiro plano emoldura a cena, com galhos no canto de cima e uma faixa de flores na borda de baixo.
- Ponto de vista: perfil puro.
- Momento e luz: luz filtrada entre as folhas, em manchas.
- Paleta: tons pastel de manhã.
- Escala: personagem pequeno numa paisagem enorme.
- Padrão quebrado: horizonte fora do meio (alto, a 1/3 da altura).
- **Detalhe narrativo (rastro de ação recente):** uma flecha de penas vermelhas cravada no tronco, um palmo acima da cabeça do cavaleiro, e o escudo amassado caído nas raízes. Ele escapou de uma emboscada pouco antes.
- Conflito com o pedido: a paleta pastel enfraquece o "esmeralda". Eu manteria a grama saturada e deixaria o pastel só para o céu e o fundo.

## Roteiro 2: rente ao chão, céu dominante

- Enquadramento: horizonte baixo e céu dominante.
- Ponto de vista: câmera baixa, quase rente ao chão.
- Momento e luz: céu nublado, luz difusa.
- Paleta: dessaturada, com um único acento saturado no ponto focal.
- Escala: personagem grande, ocupando boa parte da altura.
- Padrão quebrado: árvore do lado direito.
- **Detalhe narrativo (contraste de escala):** uma joaninha vermelha andando pela manopla de aço pousada no joelho. O cavaleiro está parado há tanto tempo que ela tomou a mão dele por galho.
- Conflito com o pedido: uma paleta dessaturada contradiz "campo florido colorido". Com câmera rente ao chão, a vila e o caminho ficam espremidos numa faixa estreita.

## Roteiro 3: câmera alta, camadas, neblina de amanhecer (ESCOLHIDO)

- Enquadramento: composição em camadas bem separadas, quase de parallax (campo florido, prado com a árvore, campos e vila na neblina, colina com castelo, céu).
- Ponto de vista: câmera alta, olhando de cima.
- Momento e luz: amanhecer frio com neblina baixa no vale. O sol baixo fica à direita, fora do quadro.
- Paleta: análoga quente (âmbar, ocre e vermelho no céu, no caminho e no tabardo), sobre a grama esmeralda pedida.
- Escala: personagem médio, equilibrado com o cenário.
- Padrão quebrado: personagem virado para a esquerda.
- **Detalhe narrativo (elemento em movimento):** o cavaleiro acaba de soprar um dente-de-leão. Só restam 3 sementes no pompom, e as outras formam um rastro que atravessa o prado rumo ao castelo, sumindo na neblina. Ele tirou o elmo, que está largado entre as flores, e olha para casa antes de seguir viagem.

## Roteiro 4: chão dominante, de frente, caminho pela lateral

- Enquadramento: horizonte alto e chão dominante.
- Ponto de vista: personagem de frente, olhando para fora da cena.
- Momento e luz: céu nublado, luz difusa.
- Paleta: complementar vermelho × verde, com verde dominante.
- Escala: personagem pequeno numa paisagem enorme.
- Padrão quebrado: caminho entrando pela lateral esquerda, e não pela borda de baixo.
- **Detalhe narrativo (natureza tomando conta):** uma trepadeira de campainhas azuis subiu pela espada cravada no chão ao lado dele, e já floresce na guarda. A espada está ali há uma estação inteira.

## Miniaturas

O arquivo `miniaturas.png` traz as 4 lado a lado em 2×2, com cada miniatura nativa de 48×27 e 4 valores ampliada 6×. As miniaturas nativas estão em `miniatura_N_nativa.png` e o código está em `miniaturas.py`.
