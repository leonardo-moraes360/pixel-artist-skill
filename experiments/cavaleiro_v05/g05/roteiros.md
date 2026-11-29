# Roteiros de cena (criatividade alta)

Pedido: cavaleiro de armadura sentado, escorado numa árvore (segundo plano); campo florido colorido com grama esmeralda (primeiro plano); caminho até uma vila no pé de uma colina (último plano); castelo medieval fortificado no topo da colina.

Os eixos foram sorteados com `tools/roteiro.py --n 4 --seed 205`. A saída bruta está em `roteiro_raw.txt`; a menor diferença entre pares é de 6 eixos livres. Nada foi travado com `--fixar`: o pedido fixa os elementos e os planos, não o enquadramento nem a luz. Em todas as variantes ficam fixos a grama esmeralda, as flores coloridas, a árvore em que ele se escora, o caminho até a vila e o castelo no alto da colina.

## Variante 1: "Antes da chuva"
- Enquadramento: horizonte alto, com o chão ocupando 3/4 do quadro.
- Ponto de vista: 3/4 por trás do cavaleiro, que olha para o caminho.
- Luz: céu de chumbo antes da chuva, com o campo esmeralda iluminado por uma fresta de sol.
- Paleta: análoga quente (âmbar e ocre no céu e na luz), com a grama esmeralda como contraponto.
- Escala: cavaleiro pequeno numa paisagem enorme.
- Padrão quebrado: horizonte fora do meio.
- Detalhe narrativo (rastro de ação recente): uma flecha quebrada cravada no tronco, logo acima da cabeça dele, e o escudo amassado no chão.
- Prompt: pedido original + o que está acima.

## Variante 2: "Sombra das folhas" (ESCOLHIDA)
- Enquadramento: camadas bem separadas, quase de parallax (frente florida, meio-campo, vila, colina, céu).
- Ponto de vista: câmera baixa, quase rente às flores.
- Luz: sol filtrado pela copa, que pinta manchas de luz no cavaleiro e no chão.
- Paleta: análoga fria (azul, verde-azulado, violeta). A grama esmeralda e as flores violeta, azuis e magenta cabem nela; o carmesim fica como acento só no ponto focal.
- Escala: cavaleiro grande no quadro.
- Padrão quebrado: personagem virado para a esquerda, mais a árvore e a massa principal à direita e a luz vindo do alto à direita.
- Detalhe narrativo (natureza tomando conta): a espada está cravada no chão há tempo bastante para uma trepadeira florida subir pela lâmina até a guarda.
- Prompt: pedido original + o que está acima.

## Variante 3: "Corvo"
- Enquadramento: primeiro plano emoldurando a cena, com galhos e flores nas bordas.
- Ponto de vista: perfil puro.
- Luz: céu nublado, luz difusa.
- Paleta: dessaturada, com um único acento saturado no cavaleiro.
- Escala: cavaleiro médio, em equilíbrio com o cenário.
- Padrão quebrado: luz vindo da direita.
- Detalhe narrativo (companheiro inesperado): um corvo pousado na ombreira, bicando a fivela.
- Conflito: a paleta dessaturada briga com o "campo florido colorido" do pedido, que não pode variar.

## Variante 4: "Ninho"
- Enquadramento: horizonte baixo, céu dominante.
- Ponto de vista: câmera alta, olhando de cima.
- Luz: amanhecer frio com neblina baixa.
- Paleta: análoga quente.
- Escala: cavaleiro grande.
- Padrão quebrado: ponto focal fora do centro, com amplo espaço negativo.
- Detalhe narrativo (marca do tempo): o elmo no colo virou ninho de pássaro.
- Conflito: com a câmera alta e o horizonte baixo, o caminho e a vila ficam espremidos numa faixa fina.

## Miniaturas
`miniaturas.png` (4 × 48×27, ampliadas 6×, só silhueta e 4 valores). Arquivos individuais: `miniatura_1..4.png`.

## Escolha (por critérios declarados, sem o usuário presente)
| Critério | V1 | V2 | V3 | V4 |
| --- | --- | --- | --- | --- |
| Silhueta legível | fraca: cavaleiro pequeno e de costas, colado ao tronco | **forte**: perfil sentado e grande contra o campo claro | boa | média: vista de cima achata a pose |
| Ponto focal claro | médio | **forte**: cavaleiro escuro sob a copa contra o meio-campo claro, com acento carmesim | bom | bom |
| Leitura em cinza | boa: céu escuro contra chão claro | **boa**: 4 massas bem separadas | média: tudo em tons médios | boa |
| Distância da solução óbvia | alta | **alta**: câmera baixa, árvore à direita, figura virada para a esquerda, luz da direita, caminho que não entra pela borda de baixo | média: árvore central e perfil são comuns | alta |
| Cabe no pedido sem ferir o explícito | sim | **sim** | não (paleta dessaturada × campo colorido) | parcial (caminho e vila espremidos) |

V2 ganha em silhueta e ponto focal, empata em distância do óbvio e é a única sem ressalva no que o pedido fixa.
