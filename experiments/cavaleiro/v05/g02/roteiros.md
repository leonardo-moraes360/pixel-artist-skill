# Roteiros de cena (criatividade alta)

Gerados com `tools/roteiro.py --n 4 --seed 202` (saída bruta em `roteiros.json`; menor diferença entre pares: 6 eixos livres).
Nada foi travado com `--fixar`: o pedido não fixa luz, ponto de vista, escala nem paleta; ele fixa só o conteúdo
(cavaleiro de armadura sentado e escorado na árvore no 2º plano, campo florido com grama esmeralda na frente, caminho até a
vila no pé da colina no último plano, castelo fortificado no topo), que vale para todos os roteiros.

Pedido original (vale em todas as variantes): um cavaleiro com armadura, sentado, escorado em uma árvore em segundo plano;
em primeiro plano um campo florido colorido com grama cor de esmeralda; em último plano um caminho que se estende até uma
vila no pé de uma colina; no topo da colina um castelo medieval fortificado.

## Roteiro 1 — "O vento leva o recado"

- Enquadramento: horizonte alto e chão dominante (linha da terra a ~28% da altura; o campo ocupa mais de 2/3 da tela).
- Ponto de vista: cavaleiro de frente, em 3/4, com a cabeça virada para fora da cena, à esquerda.
- Momento e luz: céu nublado de luz difusa; a claridade mais forte vem de cima, um pouco à direita (sol atrás das nuvens).
- Clima de paleta: complementar vermelho × verde, com o verde esmeralda dominante e o vermelho só no cavaleiro e nas papoulas.
- Escala: cavaleiro grande (sentado, ~40% da altura da tela).
- Padrão a quebrar: personagem virado para a esquerda.
- Detalhe narrativo (elemento em movimento): uma fita vermelha amarrada no pulso da manopla — um favor de alguém do castelo —
  se solta ao vento para a esquerda, e o mesmo vento arranca pétalas das papoulas ao lado dele e as leva, cada vez menores,
  na direção do castelo. A bandeira do torreão tremula para o mesmo lado: ele está voltando, e o recado chega antes dele.

## Roteiro 2 — "Meio-dia, vista do alto"

- Enquadramento: camadas bem separadas, quase de parallax (campo, cerca viva, vila, colina).
- Ponto de vista: câmera alta, olhando de cima; o cavaleiro aparece encolhido sob a copa.
- Momento e luz: meio-dia de sol duro, sombras curtas e escuras sob a copa e sob o cavaleiro.
- Clima de paleta: complementar laranja × azul (telhados e caminho alaranjados, sombras e céu azuis).
- Escala: cavaleiro médio, equilibrado com o cenário.
- Padrão a quebrar: árvore do lado direito.
- Detalhe narrativo (contraste de escala): uma joaninha caminhando pela manopla de aço pousada no joelho; ele não se mexe
  para não espantá-la.

## Roteiro 3 — "Depois da emboscada"

- Enquadramento: diagonal forte da frente para o fundo (a borda do campo sobe da esquerda para a direita até a colina).
- Ponto de vista: câmera baixa, quase rente às flores, que ficam grandes e desfocadas na borda de baixo.
- Momento e luz: luz filtrada entre as folhas, em manchas sobre a armadura e a grama.
- Clima de paleta: análoga fria (azul, verde-azulado, violeta); a grama esmeralda puxa para o verde-azulado.
- Escala: cavaleiro pequeno numa paisagem enorme; o castelo domina o céu.
- Padrão a quebrar: luz vindo da direita.
- Detalhe narrativo (rastro de ação recente): uma flecha cravada no tronco, um palmo acima do elmo dele, e o escudo amassado
  caído na grama com a haste quebrada de outra flecha.

## Roteiro 4 — "A carta ao entardecer"

- Enquadramento: cavaleiro no terço esquerdo; castelo no terço direito.
- Ponto de vista: câmera baixa, quase rente ao chão.
- Momento e luz: entardecer quente em contraluz; castelo e árvore viram silhuetas contra o céu laranja.
- Clima de paleta: complementar vermelho × verde, com verde dominante (que no contraluz escurece).
- Escala: cavaleiro médio.
- Padrão a quebrar: horizonte fora do meio (horizonte baixo, a ~65% da altura).
- Detalhe narrativo (objeto pessoal): uma carta aberta no colo, com o lacre de cera vermelha partido, iluminada pela última luz.

## Miniaturas

`miniaturas.png` (48×27 cada, 4 valores, ampliadas 4×; gerador `miniaturas.py`).

## Escolha: Roteiro 1

O usuário não estava presente; escolhi pelos critérios da §2.7.4:

- **Silhueta legível:** no 1 o cavaleiro é grande e fica recortado contra o campo claro (valor escuro sobre meio-claro), com
  o tronco escuro atrás dando apoio; no 3 ele é pequeno demais para a pose ler (e a skill pede check de pose pelos ossos);
  no 4 o contraluz transforma tudo em silhueta, o que é bom para a forma mas apaga a grama esmeralda e as flores coloridas que o
  pedido pede explicitamente.
- **Ponto focal claro:** o 1 tem um único foco (cavaleiro + fita vermelha, o único vermelho saturado da cena) e a linha das
  pétalas leva o olho dele até o castelo; no 2 a câmera alta achata a figura e divide a atenção entre as camadas.
- **Leitura em cinza:** 1 e 4 leem melhor (3 valores bem separados); o 2 fica em faixas de valor parecido.
- **Distância da solução óbvia:** a solução que a skill tende a repetir é horizonte no meio, árvore emoldurando a esquerda,
  luz do alto à esquerda e caminho entrando por baixo; o 4 (entardecer, cavaleiro contemplando o castelo) é a mais próxima do
  clichê. O 1 inverte quase tudo: horizonte alto, árvore à direita, cavaleiro virado para a esquerda, luz de nuvem vinda de
  cima/direita, e o caminho nasce no meio do campo em vez de entrar pela borda.
- O detalhe do 1 também serve à continuidade entre planos que a skill exige: as pétalas encolhendo da frente para o fundo
  costuram a profundidade, junto com o caminho que estreita até a vila.
