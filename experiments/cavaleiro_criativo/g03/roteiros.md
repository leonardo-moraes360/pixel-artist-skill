# Roteiros de cena (criatividade alta)

Gerados com `tools/roteiro.py "<pedido>" --n 4 --seed 103`, sem eixo fixado (o pedido trava o conteúdo: cavaleiro de armadura sentado e escorado numa árvore, campo florido com grama esmeralda à frente, caminho até uma vila no pé de uma colina, castelo fortificado no topo). Menor diferença entre pares: 6 eixos livres (mínimo 3). Saída bruta em `roteiros_seed103.json`. A ferramenta sorteia só a categoria do detalhe narrativo; o detalhe concreto de cada roteiro foi inventado para este pedido.

Miniaturas (48×27, silhueta e 4 valores): `miniaturas.png` (e `miniatura_1..4.png`).

## Roteiro 1: a carta antes da chuva
- Enquadramento: camadas bem separadas, quase parallax.
- Ponto de vista: 3/4 por trás do cavaleiro.
- Momento e luz: pouco antes da chuva; céu escuro, chão ainda iluminado.
- Paleta: tons pastel de manhã.
- Escala: cavaleiro pequeno numa paisagem enorme.
- Padrão quebrado: cavaleiro virado para a esquerda.
- Detalhe narrativo (objeto pessoal): uma carta aberta com selo de lacre vermelho no colo, com o mesmo brasão da flâmula do castelo. Ele foi chamado de volta e ainda não decidiu se vai.

## Roteiro 2: o ninho na guarda da espada (ESCOLHIDO)
- Enquadramento: cavaleiro descentrado, no terço direito.
- Ponto de vista: nível do olhar.
- Momento e luz: amanhecer frio com neblina baixa. O sol nasce fora do quadro, à direita, e a luz chega rasante.
- Paleta: análoga fria (azul, verde-azulado, violeta). A grama esmeralda e as flores coloridas do pedido ficam como acento no primeiro plano.
- Escala: cavaleiro grande.
- Padrão quebrado: caminho entrando pela lateral esquerda, não pela borda de baixo.
- Detalhe narrativo (marca do tempo): a espada que ele cravou no chão está ali há tanto tempo que um chapim-azul fez ninho de gravetos na guarda, com um ovo à mostra, e está pousado na borda. Ele não volta à guerra; está só olhando o castelo.

## Roteiro 3: a flecha no tronco
- Enquadramento: flores grandes em primeiro plano emoldurando a cena.
- Ponto de vista: câmera baixa, rente ao chão.
- Momento e luz: céu nublado, luz difusa.
- Paleta: dessaturada, com um único acento saturado no ponto focal.
- Escala: cavaleiro médio.
- Padrão quebrado: luz vindo da direita.
- Detalhe narrativo (rastro de ação recente): uma flecha de penas pretas cravada no tronco, a um palmo da cabeça dele, e o escudo amassado caído de lado. Ele acabou de escapar de uma emboscada na estrada.

## Roteiro 4: hera na bainha
- Enquadramento: horizonte baixo, céu dominante.
- Ponto de vista: cavaleiro de frente, olhando para fora da cena.
- Momento e luz: entardecer quente em contraluz.
- Paleta: análoga fria.
- Escala: cavaleiro pequeno.
- Padrão quebrado: horizonte fora do meio.
- Detalhe narrativo (natureza tomando conta): campainhas-roxas subindo pela bainha e pela manopla largadas na grama.

## Escolha (critérios da §2.7.4)
O usuário não estava presente, então a escolha foi minha, pelos critérios declarados da skill:
- **Silhueta legível:** no R2 o cavaleiro é grande e a pose sentada lê em preto (ver `painel.png`). No R1 e no R4 ele vira uma mancha de poucos pixels. No R4 o contraluz achata tudo em silhueta escura.
- **Ponto focal claro:** no R2 o cavaleiro fica no terço direito, com a luz rasante recortando o lado direito dele. No R3 as flores gigantes da moldura competem com o foco.
- **Leitura em cinza:** o R2 separa bem em 4 valores (céu claro e neblina; colina média; árvore escura; cavaleiro médio com recorte claro).
- **Distância da solução óbvia:** a solução óbvia é luz do alto à esquerda, árvore à esquerda, caminho subindo da borda de baixo e horizonte no meio. O R2 inverte luz, árvore e caminho.
- **Respeito ao pedido:** o R3 (paleta dessaturada) brigaria com o "campo florido colorido" e a "grama esmeralda" pedidos. O R2 só esfria o fundo e deixa a frente saturada.
