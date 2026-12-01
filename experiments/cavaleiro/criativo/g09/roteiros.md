# Roteiros de cena: cavaleiro sob a árvore (g09)

Pedido: cavaleiro de armadura sentado, escorado numa árvore (segundo plano); em primeiro plano um campo florido colorido com grama esmeralda; no último plano um caminho que vai até uma vila ao pé de uma colina, com um castelo medieval fortificado no topo.

Os eixos de cada roteiro foram sorteados com `tools/roteiro.py --n 4 --seed 109` (saída bruta em `roteiro_saida.txt`; menor diferença entre pares: 6 eixos livres). O script sorteia só a categoria do detalhe narrativo. O detalhe concreto de cada roteiro abaixo é meu.

Fixos em todos (vieram do pedido): cavaleiro de armadura sentado e escorado numa árvore, campo florido em primeiro plano, grama esmeralda, caminho até a vila, vila ao pé da colina e castelo fortificado no topo.

## V1: a paisagem engole o cavaleiro
- **Enquadramento:** horizonte baixo, com céu dominante.
- **Ponto de vista:** câmera baixa, quase rente ao chão.
- **Luz:** céu nublado de luz difusa.
- **Paleta:** complementar vermelho × verde, com verde dominante.
- **Escala:** personagem pequeno numa paisagem enorme.
- **Padrão quebrado:** a luz vem da direita, não do alto à esquerda.
- **Detalhe narrativo (natureza tomando conta):** a espada está fincada no chão ao lado dele, e uma trepadeira de flores vermelhas já subiu pela lâmina até a guarda. Faz muito tempo que ele não a arranca.
- **Prompt de arte:** pedido original + "horizonte baixo, céu nublado imenso, cavaleiro minúsculo sob a árvore à direita, verde dominante com acentos vermelhos das flores, luz difusa vindo da direita, espada fincada coberta por trepadeira florida".

## V2: o que ele está olhando
- **Enquadramento:** primeiro plano emoldurando a cena (galhos no topo, flores altas na base).
- **Ponto de vista:** 3/4 por trás do cavaleiro, que olha a vila e o castelo.
- **Luz:** sol filtrado pelas folhas, em manchas sobre a armadura e o chão.
- **Paleta:** complementar laranja × azul.
- **Escala:** personagem médio, equilibrado com o cenário.
- **Padrão quebrado:** o caminho entra pela lateral, não pela borda de baixo.
- **Detalhe narrativo (contraste de escala):** uma joaninha andando sobre a manopla de aço, apoiada no joelho. É a única coisa que se mexe perto dele.
- **Prompt de arte:** pedido original + "vista de costas em 3/4, moldura de galhos e flores, manchas de luz entre as folhas, laranja × azul, caminho cortando da lateral até a vila, joaninha vermelha na manopla".

## V3: o elmo que virou ninho
- **Enquadramento:** diagonal forte da frente para o fundo (o caminho rasga a imagem até o castelo).
- **Ponto de vista:** nível do olhar.
- **Luz:** sol duro de meio-dia, com sombras curtas.
- **Paleta:** tons pastel de manhã.
- **Escala:** personagem grande, ocupando boa parte da altura.
- **Padrão quebrado:** ponto focal fora do centro, com espaço negativo amplo.
- **Detalhe narrativo (marca do tempo):** o elmo apoiado no chão virou ninho de passarinho, com palha saindo pelo visor e um filhote espiando. O cavaleiro já não o usa há uma estação inteira.
- **Prompt de arte:** pedido original + "cavaleiro grande à esquerda, caminho em diagonal forte até a vila e o castelo, meio-dia com sombras curtas, pastel claro, elmo no chão servindo de ninho".

## V4: contraluz e companhia (escolhida)
- **Enquadramento:** personagem descentrado no terço direito da imagem.
- **Ponto de vista:** câmera baixa, quase rente ao chão (as flores da frente ficam grandes e o horizonte fica baixo).
- **Luz:** fim de tarde quente em contraluz. O sol baixo está atrás da vila, e a luz bate de trás nos objetos.
- **Paleta:** tons pastel (céu lilás-pêssego), com o verde esmeralda saturado só no primeiro plano.
- **Escala:** personagem médio, equilibrado com o cenário.
- **Padrão quebrado:** horizonte fora do meio da imagem.
- **Detalhe narrativo (companheiro inesperado):** um corvo pousou na joelheira do cavaleiro e encara o pedaço de pão na mão dele, de onde já caiu uma migalha. O elmo, com a pluma vermelha, foi largado na grama ao lado. Ele parou para comer e está dividindo o lanche.
- **Prompt de arte:** pedido original + "câmera baixa, horizonte abaixo do meio, sol se pondo atrás da vila, cavaleiro sem elmo no terço direito escorado na árvore, corvo pousado no joelho olhando o pão, elmo largado na grama, céu pastel, grama esmeralda viva em primeiro plano".
