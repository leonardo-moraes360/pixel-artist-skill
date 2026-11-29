# Roteiros de cena (g08)

Gerados com `tools/roteiro.py --seed 108 --n 4`, sem `--fixar`: o pedido fixa o conteúdo da cena (cavaleiro sentado escorado na árvore, campo florido esmeralda, caminho até a vila, castelo na colina), mas nenhum dos eixos de roteiro. A saída bruta está em `roteiro_saida.txt`. A menor diferença entre dois roteiros é de 6 eixos livres (o mínimo é 3).

Pedido base de todos os prompts: *Um cavaleiro com armadura, sentado, escorado em uma árvore em segundo plano; em primeiro plano um campo florido colorido com grama cor de esmeralda; em último plano um caminho que se estende até uma vila no pé de uma colina; no topo da colina um castelo medieval fortificado.*

## Roteiro 1 (escolhido)
- Enquadramento: o primeiro plano emoldura a cena (hastes altas e papoulas na borda esquerda, margaridas na direita).
- Ponto de vista: cavaleiro de frente, olhando para fora da cena.
- Momento e luz: amanhecer frio com neblina baixa; sol baixo à direita, atrás da cumeeira.
- Paleta: tons pastel de manhã no céu e nos planos distantes; a grama esmeralda e o vermelho da sobreveste guardam a saturação.
- Escala: cavaleiro médio, equilibrado com o cenário.
- Padrão quebrado: o caminho entra pela lateral esquerda, e não pela borda de baixo.
- **Detalhe narrativo (rastro de ação recente):** uma flecha de penas claras cravada no tronco, um palmo acima do elmo, com a casca rachada onde a ponta entrou. Conta que houve uma emboscada à noite e que o tiro passou rente; agora, de manhã, ele descansa com a espada fincada ao alcance da mão.

## Roteiro 2
- Enquadramento: camadas bem separadas, quase em parallax.
- Ponto de vista: câmera alta, olhando de cima.
- Momento e luz: meio-dia de sol duro e sombras curtas.
- Paleta: análoga quente (âmbar, ocre, vermelho).
- Escala: cavaleiro grande, ocupando boa parte da altura.
- Padrão quebrado: luz vinda da direita.
- **Detalhe narrativo (objeto pessoal):** um cavalinho de madeira entalhado, de criança, pousado na manopla aberta. Seria um presente de alguém da vila, que ele está levando de volta para casa.

## Roteiro 3
- Enquadramento: horizonte alto, com o chão dominando.
- Ponto de vista: nível do olhar.
- Momento e luz: luz filtrada entre as folhas, em manchas.
- Paleta: complementar laranja × azul.
- Escala: cavaleiro pequeno numa paisagem enorme.
- Padrão quebrado: horizonte fora do meio.
- **Detalhe narrativo (companheiro inesperado):** um filhote de raposa dormindo dentro do elmo que ele tirou e deixou de boca para cima na grama.

## Roteiro 4
- Enquadramento: diagonal forte da frente para o fundo.
- Ponto de vista: 3/4 por trás do cavaleiro.
- Momento e luz: amanhecer frio com neblina baixa.
- Paleta: dessaturada, com um único acento saturado no ponto focal.
- Escala: cavaleiro grande.
- Padrão quebrado: cavaleiro virado para a esquerda.
- **Detalhe narrativo (elemento em movimento):** pétalas do campo arrancadas pelo vento, voando por cima do ombro dele na direção do castelo para onde ele olha.

## Miniaturas e escolha

`miniaturas.png` mostra os quatro roteiros lado a lado, ampliados 4×. Os nativos estão em `miniaturas_nativas.png`, a 48×27 px cada, só com silhueta e 4 valores. O roteiro 1 foi escolhido pelos critérios da §2.7 da skill:

- **Silhueta legível:** o cavaleiro escuro contra o prado médio, com a árvore escura atrás e o céu claro, lê bem na miniatura. No roteiro 3 o cavaleiro some (2 px). No roteiro 4, visto de costas e encostado no tronco da borda direita, ele vira uma massa só.
- **Ponto focal claro:** o cavaleiro fica no terço direito e o caminho, vindo da esquerda, leva o olho dele até a vila e o castelo. No roteiro 2 a copa vista de cima e o cavaleiro grande disputam a atenção.
- **Leitura em cinza:** os planos se separam em 4 valores (céu claro, distância média-clara, prado médio, árvore e moldura escuras).
- **Distância da solução óbvia:** o caminho entra pela lateral, a massa principal fica à direita e a luz vem da direita. São três dos padrões da §6, enquanto a solução de sempre põe a árvore à esquerda, o caminho vindo de baixo e a luz do alto à esquerda.
- **Compatibilidade com o pedido:** o roteiro 4 (3/4 por trás) põe a árvore na frente das costas, o que contraria "escorado em uma árvore em segundo plano". O roteiro 2 (paleta âmbar) briga com a "grama cor de esmeralda" pedida.
