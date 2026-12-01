# Roteiros de cena (g09)

Pedido: cavaleiro de armadura sentado, escorado numa árvore no segundo plano; campo florido colorido com grama esmeralda em primeiro plano; ao fundo, caminho até uma vila no pé de uma colina com castelo medieval fortificado no topo.

Gerados com `tools/roteiro.py "<pedido>" --n 4 --seed 209`, sem `--fixar`: o pedido não trava nenhum eixo do roteiro. A saída bruta está em `roteiro_saida.txt`. Menor diferença entre pares: 6 eixos livres (mínimo 3). Ao lado de cada categoria sorteada vai o detalhe narrativo concreto que inventei para ela.

## Roteiro 1: manhã fria, cavaleiro pequeno
- Enquadramento: personagem descentrado no terço da imagem. Ponto de vista: de frente, olhando para fora da cena.
- Luz: amanhecer frio com neblina baixa. Paleta: análoga fria (azul, verde-azulado, violeta).
- Escala: personagem pequeno numa paisagem enorme. Padrão quebrado: árvore ou massa principal à direita.
- Detalhe (objeto pessoal): uma carta dobrada com lacre vermelho no colo, com o mesmo brasão da bandeira do castelo.
- Prompt: pedido original + este roteiro (formato do `roteiro.py`).

## Roteiro 2: contraluz, cavaleiro grande de costas
- Enquadramento: horizonte alto e chão dominante. Ponto de vista: 3/4 por trás do personagem.
- Luz: entardecer quente em contraluz. Paleta: análoga quente (âmbar, ocre, vermelho).
- Escala: personagem grande. Padrão quebrado: personagem virado para a esquerda.
- Detalhe (contraste de escala): uma joaninha caminhando na manopla de aço apoiada no joelho.

## Roteiro 3: antes da chuva, câmera alta, caminho pela lateral (ESCOLHIDO)
- Enquadramento: diagonal forte da frente para o fundo (flores embaixo à esquerda → cavaleiro → caminho → castelo no alto à esquerda).
- Ponto de vista: câmera alta, olhando de cima.
- Luz: pouco antes da chuva, céu escuro de tempestade e chão iluminado por um sol baixo que entra pela direita, sob as nuvens.
- Paleta: complementar vermelho × verde, com verde dominante (grama esmeralda; tabardo, pluma, papoulas e telhados em vermelho).
- Escala: personagem médio, equilibrado com o cenário.
- Padrão quebrado: caminho entrando pela lateral direita, e não pela borda de baixo.
- Detalhe (companheiro inesperado): um cabrito fugido da vila mordisca a pluma vermelha do elmo que o cavaleiro tirou e largou na grama.

## Roteiro 4: perfil sob a copa, luz em manchas
- Enquadramento: personagem descentrado no terço. Ponto de vista: perfil puro.
- Luz: filtrada entre as folhas, em manchas. Paleta: análoga quente.
- Escala: personagem médio. Padrão quebrado: luz vindo da direita.
- Detalhe (marca do tempo): o elmo no chão virou ninho de pássaro, com um filhote espiando pela viseira.

## Miniaturas e escolha

`miniaturas.png` mostra as 4 miniaturas de 48×27, só silhueta e 4 valores, ampliadas 6×.

Escolhi o roteiro 3 pelos critérios da §2.7 da skill:
- **Leitura em cinza:** é a única miniatura com separação de valor em grandes massas. O céu escuro (valores 0–1) fica contra o chão claro (valores 2–3), e a árvore escura emoldura o cavaleiro de valor médio sobre a grama clara.
- **Ponto focal claro:** o cavaleiro fica no cruzamento da diagonal que liga as flores ao castelo, encostado na massa mais escura da cena.
- **Silhueta legível:** a escala média mantém a cabeça com cerca de 10 px. O roteiro 1 deixa o cavaleiro com cerca de 3 px de largura, ilegível. O roteiro 2 esconde o rosto e cobre o castelo com as costas.
- **Distância da solução óbvia:** a cena-padrão seria céu claro, árvore à esquerda e caminho entrando por baixo. Aqui o céu é de tempestade, a árvore fica à direita, a luz vem da direita e o caminho entra pela lateral.
- **Coerência com o pedido:** a paleta vermelho × verde com verde dominante reforça a grama esmeralda pedida. O roteiro 4 (âmbar) e o 2 (quente) brigariam com ela.
