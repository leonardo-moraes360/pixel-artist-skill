# Roteiros de cena — cavaleiro sob a árvore (g01)

Pedido: cavaleiro com armadura, sentado, escorado numa árvore em segundo plano; primeiro plano com campo florido colorido
e grama cor de esmeralda; ao fundo um caminho até uma vila no pé de uma colina; castelo medieval fortificado no topo.

Sorteio: `roteiro.py "<pedido>" --seed 101 --n 4` (saída bruta em `roteiro_saida.txt`). Nenhum eixo travado: o pedido
define conteúdo e planos, não enquadramento, luz, paleta nem escala. Fixo em todas as variantes, por ser pedido explícito:
os 5 elementos e a ordem dos planos (campo na frente, cavaleiro + árvore no meio, caminho/vila/colina/castelo atrás) e a
grama esmeralda. Menor diferença entre pares: 6 eixos livres (mínimo 3).

## Variante 1 — "A borboleta na manopla"
- Enquadramento: cavaleiro descentrado, no terço direito.
- Ponto de vista: câmera baixa, quase rente ao chão (as flores da frente ficam grandes e cortadas pela borda).
- Momento e luz: tarde, luz filtrada pela copa, em manchas; o sol vem da **direita**.
- Paleta: complementar laranja × azul (aço e sombras azuladas, luz e manchas de sol alaranjadas; a grama segue esmeralda).
- Escala: personagem médio, equilibrado com o cenário.
- Padrão quebrado (sorteado): luz vindo da direita.
- Detalhe narrativo (contraste de escala): **uma borboleta laranja pousada na ponta dos dedos da manopla**, que o cavaleiro
  estende devagar e olha de perto; ele está parado há tanto tempo, depois da viagem, que ela pousou nele. O laranja é o único
  acento saturado no aço azul.

## Variante 2 — "A raposa e o alforje"
- Enquadramento: horizonte alto, chão dominante.
- Ponto de vista: 3/4 por trás do cavaleiro, que olha para o castelo.
- Momento e luz: entardecer quente em contraluz (sol atrás do castelo, recorte de luz no elmo e nos ombros).
- Paleta: análoga fria (azul, verde-azulado, violeta), grama esmeralda puxada para o azul.
- Escala: personagem grande, ocupando boa parte da altura.
- Padrão quebrado (sorteado): caminho entrando pela lateral esquerda, não pela borda de baixo.
- Detalhe narrativo (companheiro inesperado): **uma raposa jovem com o focinho enfiado no alforje aberto ao lado dele,
  roubando o pão comprado na vila** — conta que ele já passou pela vila e ainda não subiu ao castelo.

## Variante 3 — "O elmo que virou vaso"
- Enquadramento: camadas bem separadas, quase parallax.
- Ponto de vista: perfil puro.
- Momento e luz: meio-dia de sol duro, sombras curtas.
- Paleta: pastel de manhã.
- Escala: personagem pequeno numa paisagem enorme.
- Padrão quebrado (sorteado): ponto focal fora do centro, com espaço negativo amplo (céu).
- Detalhe narrativo (natureza tomando conta): **o elmo tirado e deixado na grama, com margaridas brotando pela viseira e
  uma trepadeira subindo pela lança fincada ao lado** — ele está ali há dias, não minutos.

## Variante 4 — "O estandarte ao vento"
- Enquadramento: primeiro plano emoldurando (flores altas e galhos nas bordas).
- Ponto de vista: câmera alta, olhando de cima.
- Momento e luz: céu nublado, luz difusa.
- Paleta: análoga quente (âmbar, ocre, vermelho).
- Escala: personagem médio.
- Padrão quebrado (sorteado): personagem virado para a esquerda.
- Detalhe narrativo (elemento em movimento): **o estandarte rasgado dele, amarrado num galho baixo, tremulando na direção
  do castelo, com pétalas do campo levadas pelo mesmo vento** — o vento aponta para onde ele ainda vai.

## Escolha (critérios da §2.7.4; o usuário não estava presente, então a escolha é minha e declarada)

| Critério | V1 | V2 | V3 | V4 |
| --- | --- | --- | --- | --- |
| Silhueta legível | boa: sentado de lado, perna dobrada e braço estendido destacam do tronco | média: de costas, colada no tronco | fraca: muito pequeno | média: vista de cima achata a pose |
| Ponto focal claro | sim: laranja único no aço azul, no terço direito | sim (recorte de luz), mas rosto escondido | não: some na paisagem | médio: estandarte disputa o foco |
| Leitura em cinza | boa: cavaleiro escuro (sombra da copa) com manchas claras sobre campo iluminado | boa (contraluz) | média | fraca: luz difusa, poucos valores |
| Distância do óbvio | alta: câmera baixa, luz da direita, árvore à direita, caminho pela lateral | alta | média | média |
| Cumpre o pedido | colina + castelo + vila cabem no céu da esquerda | horizonte alto espreme colina e castelo | sim | câmera alta esconde a colina atrás do castelo |

**Escolhida: Variante 1.** Combina a melhor silhueta e o foco mais claro com a maior distância da composição padrão.
Incorporo dela também o "virado para a esquerda" da V4 (o cavaleiro olha a borboleta e, atrás dela, o castelo), sem trazer o
resto daquele roteiro.
