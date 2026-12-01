# Roteiros de cena (g10)

Gerados com `tools/roteiro.py --n 4 --seed 210`, sem `--fixar` (o pedido fixa o conteúdo, não os eixos de composição).
Menor diferença entre pares: 6 eixos livres (mínimo 3).

Pedido: cavaleiro de armadura sentado, escorado numa árvore (segundo plano); campo florido colorido com grama esmeralda
(primeiro plano); caminho até uma vila no pé de uma colina (último plano); castelo medieval fortificado no topo da colina.

## Variante 1
- Enquadramento: horizonte alto e chão dominante
- Ponto de vista: nível do olhar
- Luz: pouco antes da chuva, céu escuro e chão iluminado
- Paleta: tons pastel de manhã
- Escala: personagem médio, equilibrado com o cenário
- Padrão quebrado: personagem virado para a esquerda
- Detalhe (objeto pessoal): uma carta lacrada com o selo do castelo, aberta no colo do cavaleiro.
- Prompt: pedido + "horizonte alto, chão dominante; céu de chuva escuro com o campo ainda iluminado; pastel; cavaleiro médio
  virado para a esquerda olhando o castelo; carta aberta no colo".

## Variante 2 (escolhida)
- Enquadramento: diagonal forte da frente para o fundo
- Ponto de vista: personagem de frente, olhando para fora da cena
- Luz: entardecer quente em contraluz
- Paleta: análoga fria (azul, verde-azulado, violeta)
- Escala: personagem grande, ocupando boa parte da altura
- Padrão quebrado: caminho entrando pela lateral, e não pela borda de baixo
- Detalhe (natureza tomando conta): a espada fincada no chão ao lado dele tem uma trepadeira florida subindo pela lâmina
  até a guarda — ele está parado ali há tempo bastante para a planta crescer.
- Prompt: pedido + "o caminho entra pela borda direita e sobe em diagonal até a vila; cavaleiro grande de frente, rosto
  virado para fora da cena; sol baixo atrás do vale, recorte quente nas bordas; céu e sombras violeta e azul, grama
  esmeralda; espada fincada com trepadeira florida".

## Variante 3
- Enquadramento: composição em camadas bem separadas, quase de parallax
- Ponto de vista: câmera alta, olhando de cima
- Luz: luz filtrada entre as folhas, em manchas
- Paleta: análoga quente (âmbar, ocre, vermelho)
- Escala: personagem pequeno numa paisagem enorme
- Padrão quebrado: árvore ou massa principal do lado direito
- Detalhe (contraste de escala): uma joaninha vermelha pousada na manopla de aço.
- Prompt: pedido + "vista do alto, faixas de campo, vila e colina em camadas; manchas de sol entre as folhas; âmbar e ocre;
  cavaleiro pequeno sob a árvore à direita; joaninha na manopla".

## Variante 4
- Enquadramento: diagonal forte da frente para o fundo
- Ponto de vista: perfil puro
- Luz: pouco antes da chuva, céu escuro e chão iluminado
- Paleta: complementar vermelho × verde, com verde dominante
- Escala: personagem pequeno numa paisagem enorme
- Padrão quebrado: luz vindo da direita, e não do alto à esquerda
- Detalhe (elemento em movimento): pétalas do campo levadas pelo vento em direção ao castelo.
- Prompt: pedido + "perfil puro, diagonal do caminho; céu de tempestade, chão aceso pela direita; verde dominante com
  acentos vermelhos; cavaleiro pequeno; rastro de pétalas voando para o castelo".

## Miniaturas e escolha

`miniaturas.png`: 4 miniaturas de 48×27 (silhueta + 4 valores), ampliadas 4×.

Critérios da skill (§2.7.4):
- **Silhueta legível**: V2 tem o cavaleiro grande, recortado contra o tronco escuro e o céu claro; V3 e V4 deixam o
  personagem com poucos pixels, e a silhueta some.
- **Ponto focal claro**: em V2, a diagonal do caminho e a contraluz levam o olhar ao cavaleiro; em V1, o castelo e a
  árvore disputam com ele.
- **Leitura em cinza**: V2 separa três massas (céu claro, colina média, árvore e cavaleiro escuros, com o cavaleiro um
  degrau acima do tronco); V3 vira faixas de mesmo valor.
- **Distância da solução óbvia**: V2 quebra três padrões (caminho pela lateral, luz de contraluz em vez de alto à esquerda,
  árvore à direita), e o cavaleiro fica de frente em vez de perfil.

Escolhida: **V2**. O usuário não estava presente, então a escolha foi feita por esses critérios, sem combinar variantes.
