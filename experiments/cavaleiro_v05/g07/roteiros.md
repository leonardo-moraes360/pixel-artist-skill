# Roteiros de cena (criatividade alta)

Gerados com `tools/roteiro.py "<pedido>" --n 4 --seed 207`, sem eixos fixados (o pedido não fixa enquadramento, luz, paleta nem escala). Menor diferença entre pares: 6 eixos livres (o mínimo é 3). O roteiro.py sorteia a categoria do detalhe narrativo; o detalhe concreto de cada variante foi inventado para este pedido.

**Pedido original:** cavaleiro com armadura, sentado e escorado numa árvore no segundo plano; no primeiro plano, um campo florido colorido com grama cor de esmeralda; no último plano, um caminho que vai até uma vila no pé de uma colina; no topo da colina, um castelo medieval fortificado.

O que vale em todas as variantes: tudo o que está no pedido (grama esmeralda, flores coloridas, árvore, caminho, vila, colina, castelo) prevalece sobre o clima de paleta sorteado.

---

## Variante 1
- Enquadramento: personagem descentrado, no terço da imagem
- Ponto de vista: personagem de frente, olhando para fora da cena
- Momento e luz: pouco antes da chuva, céu escuro e chão iluminado
- Clima de paleta: dessaturada, com um único acento saturado no ponto focal
- Escala: personagem grande, ocupando boa parte da altura
- Padrão a quebrar: o caminho entra pela lateral, não pela borda de baixo
- Detalhe narrativo (companheiro inesperado): um corvo pousado no espaldar, puxando com o bico a fita do brasão do cavaleiro, que dorme

**Prompt:** pedido original + "cavaleiro grande no terço esquerdo, de frente, olhar perdido para fora do quadro; céu de chumbo antes da chuva, faixa de sol ainda acendendo o campo; tudo dessaturado, exceto a fita vermelha; caminho entrando pela direita até a vila; corvo puxando a fita."

## Variante 2
- Enquadramento: horizonte baixo, céu dominante
- Ponto de vista: perfil puro
- Momento e luz: céu nublado, luz difusa
- Clima de paleta: análoga fria (azul, verde-azulado, violeta)
- Escala: personagem médio, em equilíbrio com o cenário
- Padrão a quebrar: horizonte fora do meio da imagem
- Detalhe narrativo (objeto pessoal): um medalhão aberto na manopla, com um retrato pequeno virado para o castelo

**Prompt:** pedido original + "horizonte em 1/4 da altura, céu nublado ocupando o quadro, castelo pequeno contra as nuvens; cavaleiro de perfil puro sob a árvore; paleta fria, a grama esmeralda puxando para o verde-azulado; medalhão aberto na mão."

## Variante 3
- Enquadramento: horizonte alto, chão dominante
- Ponto de vista: câmera alta, olhando de cima
- Momento e luz: luz filtrada entre as folhas, em manchas
- Clima de paleta: tons pastel de manhã
- Escala: personagem pequeno numa paisagem enorme
- Padrão a quebrar: árvore ou massa principal do lado direito
- Detalhe narrativo (rastro de ação recente): escudo amassado caído de lado e uma flecha quebrada cravada no tronco, acima da cabeça dele

**Prompt:** pedido original + "vista de cima, o campo florido ocupa quase todo o quadro, o caminho serpenteia até a vila e o castelo lá no alto; cavaleiro pequeno à sombra de uma copa à direita, manchas de luz pela folhagem; pastel de manhã; escudo amassado e flecha no tronco."

## Variante 4 (escolhida)
- Enquadramento: diagonal forte da frente para o fundo
- Ponto de vista: na altura do olhar (do cavaleiro sentado)
- Momento e luz: entardecer quente, em contraluz
- Clima de paleta: complementar, laranja × azul
- Escala: personagem grande, ocupando boa parte da altura
- Padrão a quebrar: personagem virado para a esquerda
- Detalhe narrativo (marca do tempo): o elmo que ele tirou está emborcado na grama e virou ninho, com gravetos, dois ovos e um passarinho de peito laranja pousado na borda; uma trepadeira com flor já sobe pelo metal

**Prompt:** pedido original + "o caminho corta a cena em diagonal, da borda esquerda até a vila no pé da colina, e sobe em zigue-zague até o castelo; sol baixo atrás da colina (contraluz), o castelo vira silhueta fria contra o céu laranja → azul; árvore à direita, com o cavaleiro sentado de costas no tronco, virado para a esquerda, olhando a vila; recorte de luz quente nas bordas da armadura; elmo-ninho na grama, no eixo do olhar dele."

---

## Escolha (sem o usuário presente; critérios declarados da §2.7)

| Critério | V1 | V2 | V3 | V4 |
| --- | --- | --- | --- | --- |
| Silhueta legível | boa (de frente, grande) | boa (perfil) | fraca (personagem pequeno, visto de cima) | boa (grande, joelho erguido, contra o céu claro e o tronco escuro) |
| Ponto focal claro | médio (o corvo compete) | médio (o castelo contra o céu compete) | fraco | forte (diagonal e olhar levam ao cavaleiro e ao castelo) |
| Leitura em cinza | boa | média (paleta fria, valores próximos) | média (pastel achata os valores) | boa (contraluz: céu claro × massas escuras) |
| Distância da solução óbvia | média | média | alta | alta (contraluz, virado para a esquerda, árvore à direita) |
| Conflito com o pedido | dessaturar contraria o "campo colorido" | a paleta fria enfraquece a grama esmeralda | pastel enfraquece a grama esmeralda | nenhum (o laranja × azul deixa a grama esmeralda e as flores como notas quentes/saturadas na frente) |

**Escolhida: Variante 4.** Tem a silhueta e o ponto focal mais claros, a melhor leitura em cinza, fica longe da composição padrão (árvore à esquerda, luz do alto à esquerda, caminho subindo da borda de baixo) e é a única que não briga com nada pedido explicitamente.
