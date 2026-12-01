# Roteiros de cena — cavaleiro escorado na árvore (g02)

Pedido original: um cavaleiro com armadura, sentado, escorado numa árvore no segundo plano; no primeiro plano, um campo florido e colorido com grama cor de esmeralda; no último plano, um caminho que vai até uma vila no pé de uma colina, com um castelo medieval fortificado no topo.

Gerado com `tools/roteiro.py "<pedido>" --n 4 --seed 102` (saída bruta em `roteiro_saida.txt`). A menor diferença entre pares foi de 6 eixos livres (o mínimo é 3). Nenhum eixo foi travado com `--fixar`. O que o pedido define explicitamente vale sobre qualquer roteiro: armadura, pose sentada escorada na árvore, campo florido **colorido**, grama esmeralda, caminho, vila, colina e castelo.

Cada prompt de arte é o pedido original somado ao roteiro da variante.

## Variante 1 — "A carta do castelo" (escolhida)
- Enquadramento: o primeiro plano emoldura a cena, com a copa no alto à direita e o campo florido na base.
- Ponto de vista: cavaleiro de frente, olhando para fora da cena (o olhar sai para a esquerda, rumo ao castelo).
- Momento e luz: fim de tarde com luz filtrada entre as folhas, em manchas. O sol vem do alto à direita.
- Paleta: complementar laranja × azul (tabardo e flores quentes contra céu e aço frios).
- Escala: cavaleiro grande (cabeça de 14 px, cerca de 41% da altura da cena com a cabeça e as pernas).
- Padrão quebrado: ponto focal fora do centro, com espaço negativo amplo à esquerda.
- **Detalhe narrativo (objeto pessoal):** uma carta aberta no colo, com o **lacre vermelho do castelo**. Ele a segura na manopla e, em vez de lê-la, olha para o castelo. A carta acabou de chegar e o chama de volta. O elmo ficou largado na grama, à beira do caminho, sinal de que a parada é longa.

## Variante 2 — "A emboscada na estrada"
- Enquadramento: camadas bem separadas, quase em parallax.
- Ponto de vista: perfil puro.
- Momento e luz: meio-dia de sol duro, com sombras curtas.
- Paleta: tons pastel de manhã.
- Escala: cavaleiro médio, equilibrado com o cenário.
- Padrão quebrado: horizonte fora do meio (baixo, em cerca de 70%).
- **Detalhe narrativo (rastro de ação recente):** o escudo amassado está encostado na raiz e uma flecha com penas pretas está cravada no tronco, um palmo acima do elmo. Ele acabou de escapar de uma emboscada no caminho.

## Variante 3 — "A raposa que ficou"
- Enquadramento: cavaleiro descentrado, no terço esquerdo da imagem.
- Ponto de vista: câmera baixa, quase rente ao chão. As lâminas de grama do primeiro plano viram silhuetas enormes.
- Momento e luz: amanhecer frio, com neblina baixa sobre o caminho e a vila.
- Paleta: análoga quente (âmbar, ocre, vermelho) no céu do amanhecer.
- Escala: cavaleiro pequeno numa paisagem enorme.
- Padrão quebrado: personagem virado para a esquerda.
- **Detalhe narrativo (companheiro inesperado):** uma raposa jovem dorme enrolada sobre a capa dobrada no colo dele. Ele passou a noite ali e não quer acordá-la.

## Variante 4 — "Pétalas rumo ao castelo"
- Enquadramento: horizonte alto e chão dominante.
- Ponto de vista: 3/4 por trás do cavaleiro.
- Momento e luz: pouco antes da chuva, com céu escuro e chão ainda iluminado.
- Paleta: análoga fria (azul, verde-azulado, violeta), com as flores coloridas mantidas porque o pedido as exige.
- Escala: cavaleiro médio.
- Padrão quebrado: personagem virado para a esquerda.
- **Detalhe narrativo (elemento em movimento):** a rajada que antecede a chuva arranca pétalas do campo e as leva num rastro pelo caminho até o castelo. A cena mostra para onde ele vai assim que levantar.

## Miniaturas
`miniaturas.png` mostra as quatro variantes, da esquerda para a direita, em 48×27 px cada, só com silhueta e 4 valores (ampliadas 6×; a versão nativa é `miniaturas_nativo.png`). O gerador é `miniaturas.py`.

## Escolha (critérios da §2.7, sem o usuário presente)
| Critério | V1 | V2 | V3 | V4 |
| --- | --- | --- | --- | --- |
| Silhueta legível | **boa**: cavaleiro grande, pose sentada clara contra o tronco | boa, mas o perfil some no tronco | fraca: cavaleiro de poucos px | média: costas e tronco se fundem |
| Ponto focal claro | **sim**: carta clara no colo, no meio do valor escuro | médio | fraco | médio (o castelo compete) |
| Leitura em cinza | **3 massas nítidas** (céu claro, chão médio, árvore escura) | bandas horizontais iguais | boa | boa |
| Distância da solução óbvia | **alta**: árvore à direita, luz da direita, espaço negativo | baixa: perfil e camadas são o padrão | alta | alta |

V1 venceu porque foi a única boa nos quatro critérios. V3 e V4 se afastam tanto do óbvio quanto ela, mas perdem a legibilidade do cavaleiro, que é o ponto focal do pedido.
