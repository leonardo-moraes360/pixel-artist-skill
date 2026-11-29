# Roteiros de cena (g04)

Gerados com `roteiro.py --n 4 --seed 104` (saída crua em `roteiro_saida.txt`; menor diferença entre pares: 6 eixos livres).
Nada foi travado com `--fixar`. O que o pedido fixou vale em todos: cavaleiro de armadura sentado e escorado numa árvore
(segundo plano), campo florido com grama esmeralda (primeiro plano), caminho até uma vila no pé de uma colina (último plano)
e castelo fortificado no topo. Em todos a grama continua esmeralda; o "clima de paleta" vale para céu, luz e materiais.

Miniaturas em `miniaturas.png` (48×27, 4 valores, ampliadas 4×, da esquerda para a direita V1–V4).

## V1: "Antes da chuva" (ESCOLHIDO)
- Enquadramento: diagonal forte da frente para o fundo: cavaleiro e árvore à direita, caminho subindo em diagonal até a vila, castelo no alto à esquerda.
- Ponto de vista: câmera baixa, quase rente ao chão; flores do primeiro plano grandes, cortadas pela borda de baixo.
- Luz: pouco antes da chuva. Céu de tempestade escuro e o sol baixo, escondido atrás da colina, iluminando o campo por baixo das nuvens.
- Paleta: análoga fria (azul-ardósia, verde-azulado, violeta). Tabardo e penacho violeta; a grama esmeralda é o verde mais saturado.
- Escala: personagem médio (sentado ≈ 40 px numa cena de 180 px).
- Padrão quebrado: árvore, a massa principal, à direita.
- Detalhe narrativo: o cavaleiro segura uma margarida que já perdeu quase todas as pétalas, e o vento leva as pétalas em fila até o castelo. Ele está longe de casa olhando para ela, e a chuva está chegando.

## V2: "Meio-dia"
- Enquadramento: personagem descentrado no terço esquerdo.
- Ponto de vista: nível do olhar.
- Luz: meio-dia de sol duro, sombras curtas.
- Paleta: complementar laranja × azul.
- Escala: cavaleiro minúsculo numa paisagem enorme.
- Padrão quebrado: horizonte fora do meio (a 40% da altura).
- Detalhe narrativo: um corvo pousado na ombreira, bicando a fivela solta do tabardo enquanto o cavaleiro dorme.

## V3: "Neblina do amanhecer"
- Enquadramento: horizonte alto, chão dominante.
- Ponto de vista: 3/4 por trás do cavaleiro, que olha o castelo.
- Luz: amanhecer frio com neblina baixa cobrindo a vila.
- Paleta: análoga quente (âmbar, ocre, vermelho) no céu e na armadura.
- Escala: cavaleiro grande, ocupando boa parte da altura.
- Padrão quebrado: ponto focal fora do centro, com espaço negativo amplo.
- Detalhe narrativo: a espada deitada na grama tem flores enroscadas no punho; ele passou a noite toda ali.

## V4: "Camadas de cima"
- Enquadramento: camadas paralelas bem separadas, quase parallax.
- Ponto de vista: câmera alta, olhando de cima.
- Luz: céu nublado, luz difusa.
- Paleta: análoga quente (âmbar, ocre, vermelho).
- Escala: personagem médio.
- Padrão quebrado: horizonte fora do meio (castelo cortado no alto do quadro).
- Detalhe narrativo: uma joaninha andando na manopla de aço pousada no joelho.

## Escolha (sem o usuário presente, pelos critérios da §2.7)
- Silhueta legível: V1 e V3 são as melhores. V2 encolhe o cavaleiro a poucos pixels. Em V4 a câmera alta achata a pose sentada.
- Ponto focal claro: em V1 o chão claro contra o céu escuro põe o cavaleiro iluminado contra o tronco escuro. Em V3 a figura de costas domina, mas o rosto não aparece.
- Leitura em cinza: V1 tem a separação mais forte (céu 0–1, chão 2–3). V4 fica toda em meio-tom.
- Distância da solução óbvia: V1 quebra a árvore à esquerda, o horizonte no meio, o perfil para a direita e o caminho entrando pela borda de baixo.
- Detalhe que lê no tamanho nativo: as pétalas brancas sobre o céu escuro leem em 1 px. A joaninha (V4) e o corvo (V2) não caberiam na escala de cada roteiro.
- Resultado: V1.
