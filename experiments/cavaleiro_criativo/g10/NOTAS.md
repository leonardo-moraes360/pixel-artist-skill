# g10: cavaleiro escorado na árvore (pixel-artist 0.4.0, criatividade alta)

## Parâmetros

`modo=realista · detalhe=alto · res=cena 320×180 (cavaleiro sentado ≈ 60 px, cabeça 14 px, de pé daria ~105 px) · tipo=cena (4 planos: flores na frente / cavaleiro e carvalho / campo e caminho / vila, colina e castelo) · paleta=própria, 78 cores (77 usadas) · luz=sol baixo da direita, por baixo de nuvens de tempestade · criatividade=alta (varia: enquadramento, ponto de vista, luz, clima de paleta, escala e detalhe narrativo)`

Suposições: o projeto não tem guia de estilo, então a paleta foi criada para esta cena. O pedido não fixava pose, lado nem luz.

## Roteiros e escolha

Os 4 roteiros estão em `roteiros.md`, sorteados com `roteiro.py --seed 110 --n 4` (menor diferença entre pares: 6 eixos). As miniaturas estão em `miniaturas.png` (48×27, 4 valores, com a silhueta do cavaleiro embaixo de cada uma) e são geradas por `miniaturas.py`.

**Escolhido: roteiro 3, "O elmo que virou ninho".** Critérios declarados:

| Critério | R1 | R2 | R3 | R4 |
| --- | --- | --- | --- | --- |
| Silhueta legível (área do cavaleiro na miniatura) | 59 px | 13 px (some) | **118 px** | 53 px |
| Ponto focal claro (contraste cavaleiro × vizinhança, 0–255) | 94 | 112 | **103** | 66 |
| Leitura em cinza | boa | boa, mas o personagem é minúsculo | boa: céu escuro em cima, chão claro, figura escura | contraluz achata tudo |
| Distância da solução óbvia | média (perfil para a direita, árvore à esquerda) | alta | **alta** (virado para a esquerda, árvore à direita, luz da direita, caminho em diagonal) | média |
| Compatível com "grama esmeralda" | sim | parcial (âmbar) | sim: o sol baixo acende o campo | não (contraluz escurece o campo) |

O R2 tem o maior contraste, mas a figura fica pequena demais para ser o foco. O R3 é o único que vai bem em todos os critérios. Da paleta "pastel de manhã" ficaram só os planos distantes (lilás, cinza-rosado, verde-água), porque o pedido fixa a grama esmeralda.

## Padrões quebrados (§6)

1. Personagem **virado para a esquerda**, olhando para o elmo e para o castelo.
2. **Árvore do lado direito**, e não emoldurando a esquerda.
3. **Luz vindo da direita** (sol baixo por baixo da tempestade), e não do alto à esquerda.
4. O caminho nasce perto dos pés do cavaleiro e corre na diagonal até a vila, sem entrar pela borda de baixo.

O horizonte (~y 80 de 180) e o castelo (no terço esquerdo) também saíram do centro.

## Detalhe narrativo (marca do tempo)

O elmo fechado do cavaleiro está caído de lado na grama, à esquerda, e virou ninho: tem palha saindo pela abertura do pescoço, três ovos azuis à vista e um pisco (dorso marrom, peito laranja) pousado no alto da cúpula. Ele está ali há tanto tempo que um pássaro se mudou para o elmo. O detalhe lê no tamanho nativo (elmo de 17×13 px, fenda e respiros visíveis), fica fora do ponto focal e está na linha do olhar do cavaleiro.

## Paleta (78 cores, rampas escuro → claro)

- céu de tempestade 4 + névoa lilás 4; serra 2; colina 2; pedra 2; telha 2; flâmula 1; prado distante 2.
- caminho perto 4 (também usado na palha) e caminho longe 2.
- **grama esmeralda 6** (`#0a3324` … `#86e3a6`).
- casca 5; copa 5 (verde mais frio que a grama, para separar).
- aço 6 (`#1a1d2c` … `#dfe6f0`); tabardo carmim 5; ouro 2; pele 5; cabelo/barba/couro/pássaro 3.
- 7 flores × 2 tons (vermelha, amarela, branca, violeta, laranja, rosa, azul); ovo 1; contorno 1 (`#120f1a`).

A definição completa está em `PAL`, no `gerar_cena.py`.

## Construção

Tudo é gerado por código (`gerar_cena.py`, seed 110, numpy/scipy/Pillow).

- **Sombreamento das peças:** cada peça (coxas, canelas, joelheiras, sabatons, peitoral, tabardo, braço, antebraço, manopla, ombreira, gorjal) recebe um campo de luz calculado pela normal da forma e pela profundidade até a borda, com a luz L3 = (0,65; −0,35; 0,68). O campo é quantizado na rampa do material por cotas de tom (aço: 24/22/26/20/8 %). Peças com menos de 6 px usam 2 tons.
- **Cabeça:** desenhada à mão (15×15), com olho na metade da cabeça, nariz saliente e barba.
- **Contorno seletivo:** do lado da luz, a borda usa o tom mais escuro do próprio material; do resto, a cor de contorno. Contorno interno entre peças sobrepostas. Luz de recorte de 1 px no aço voltado para o sol.
- **Sombra projetada:** a do cavaleiro e a do tronco caem para a esquerda e para trás, 2 degraus abaixo na rampa do chão. Há oclusão de contato no assento e na base do tronco, e sombra própria sob o elmo.
- **Perspectiva atmosférica:** os planos distantes têm 1–2 tons por material, sem contorno nem textura pixel a pixel, e seus valores foram puxados para a névoa. Uma brecha clara na névoa atrás do castelo segura o contraste do fundo.
- **Vegetação:** a grama tem textura em aglomerados que se intensificam para a frente. As flores ficam em manchas de cor dominante, com 35 % avulsas: 1 px no fundo, 2 px no meio, cruz com sombra e miolo na frente. Lâminas de grama de 3–8 px ocupam o primeiro plano.

## Checks (rodar `python -I checks.py` e `planos.py`)

| Check | Resultado |
| --- | --- |
| Paleta | 77 cores distintas, **0 fora da paleta mestre** |
| Alfa | cena opaca, só alfa 255 (sem semitransparência) |
| `planos.py --frente 144,180 --fundo 0,28,175,88 --foco 182,88,272,148` (colina, vila e castelo) | fundo/frente: contraste **0,42** (≤ 0,5 ✓), saturação **0,29** (≤ 0,6 ✓), detalhe **0,21** (≤ 0,5 ✓); contraste do foco 21,5 ≥ fundo 7,6 ✓ |
| `planos.py ... --fundo 40,14,115,48` (só o castelo e o céu em volta) | contraste **0,49** ✓, saturação 0,39 ✓, detalhe 0,34 ✓, foco ≥ fundo ✓ |
| L-corners na borda do cavaleiro | 8/405 = **1,98 %** (≤ 2 % ✓, no limite) |
| Área chapada | maior cor no cavaleiro = 13,4 % (≤ 40 % ✓) |
| Sombra projetada | presente; luminância do chão na sombra 88 contra 102 no campo aberto ✓ |
| Buracos na silhueta | 38 px de fundo cercados pelo cavaleiro: é o espaço negativo entre o braço, a perna dobrada e a perna estendida (cena opaca, não é transparência) |
| Pixels isolados | fundo 0,9 % (ameias e ponta das torres, que são intencionais); cavaleiro 70/2105 (AA e brilho do aço, o brasão e o rosto); campo 4 % e frente 24 % são flores de 1 px e pontas de lâmina, ou seja, textura intencional. Sobra chuvisco de grama ainda não limpo no meio do campo |
| Leitura em cinza | média do cavaleiro 86 contra 80 na vizinhança: a separação em cinza vem do contorno escuro e do aço claro, não da média |

**Ainda não foi feito:**

- O crítico pixely não rodou (o pacote da Release `pixely-v0.2` não foi baixado e precisa de PyTorch).
- Não há referência, então não houve ficha, discriminador nem marcos medidos.
- A proporção foi conferida pelas coordenadas do cânone no script (cabeça 14 px, pelve 4 cabeças abaixo do topo, coxa e canela ≈ 2 cabeças), não por overlay.
- O registro no `skill-feedback.jsonl` (§9) não foi feito porque a tarefa restringe a escrita a esta pasta.

## Arquivos

- `roteiros.md`, `miniaturas.py` e `miniaturas.png`.
- `gerar_cena.py`, que gera `cena.png` (320×180 nativa), `cena_x4.png` (nearest), `painel.png` (cor | silhueta | cinza) e `mascaras.npz`.
- `checks.py` e `NOTAS.md`.
