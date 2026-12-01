# g04 — "A raposa no elmo"

## Parâmetros

`modo=realista (7,5 cabeças, cabeça 14 px) · detalhe=alto · res=cena 320×180 · tipo=cena (4 planos: frente florida, segundo plano árvore+cavaleiro, meio-campo com caminho e cerca, fundo colina+vila+castelo) · paleta=mestre própria (63 cores, 62 usadas) · luz=sol alto à direita filtrado pela copa · criatividade=alta (variados: enquadramento, ponto de vista, luz, clima de paleta, escala, detalhe narrativo e padrões quebrados)`

Suposições declaradas: sem guia de estilo nem referência no projeto para esta cena, então paleta, luz e resolução foram
propostas aqui; o cavaleiro está sem elmo (o pedido diz "com armadura", não fixa o elmo), o que abriu o detalhe narrativo.

## Roteiros e escolha

`roteiro.py --n 4 --seed 204` (menor diferença entre pares: 6 eixos). Roteiros completos em `roteiros.md`, saída bruta em
`roteiros.json`, miniaturas 48×27 (silhueta + 4 valores) em `miniaturas.png` (`miniaturas.py` mede área e contraste do foco).

| Variante | Área do foco (px na miniatura) | Contraste foco × vizinhança (degraus de valor) |
| --- | --- | --- |
| 1 raposa no elmo | 80 | 0,94 |
| 2 pétalas para o castelo | 12 | 0,12 |
| 3 carta lacrada | 80 | 0,89 |
| 4 joaninha na manopla | 61 | 1,75 |

**Escolhida: variante 1.** Pelos critérios da skill:
- silhueta legível: empata com a 3 na maior área do cavaleiro; a 2 deixa o cavaleiro com 12 px e ele some;
- ponto focal claro: na miniatura o aço claro fica contra o tronco escuro. A 4 tem mais contraste, mas o cavaleiro vira uma
  mancha preta colada no tronco, e o horizonte baixo achata o caminho e a vila, que o pedido exige;
- leitura em cinza: céu claro, chão médio, copa e tronco escuros, aço médio-claro, quatro faixas de valor bem separadas. Na 3,
  o castelo escuro contra o céu de chuva some, e o castelo é um pedido explícito;
- distância da solução óbvia (árvore emoldurando a esquerda, caminho subindo da borda de baixo, horizonte no meio, luz alta à
  esquerda): a 1 muda tudo isso. Além disso, a paleta fria combina com a grama esmeralda pedida, enquanto a paleta quente da 3
  brigaria com ela.

## Padrões quebrados (§6)

1. **Horizonte fora do meio** (o sorteado): horizonte alto, a ~26% da altura (y≈47), com chão dominante.
2. **Árvore (massa principal) à direita**, não emoldurando a esquerda.
3. **Luz vindo da direita**: sol alto à direita, sombras projetadas para a esquerda.
4. **Personagem virado para a esquerda**: olha o caminho e o castelo.
5. **Caminho entrando pela lateral esquerda**, não pela borda de baixo.

Todas as quebras servem à leitura. O caminho e a cerca saem da borda esquerda e levam o olho até a vila e o castelo. Dali, a
estrada em zigue-zague na colina devolve o olho para baixo, até o cavaleiro na direita, que olha de volta para o castelo.

## Detalhe narrativo

Companheiro inesperado: o cavaleiro tirou o elmo e o deixou na grama ao lado. Um filhote de raposa se enrolou dentro dele e
dorme de olhos fechados, com a cauda de ponta branca saindo pela borda. É a única mancha laranja da cena (16×9 px), fica ao lado do
ponto focal sem competir com ele e conta há quanto tempo o cavaleiro está parado ali.

## Paleta (63 cores mestre, 62 na cena; ver `paleta.png`)

Rampas (escuro → claro): contorno 1 · céu 4 · colina 3 · pedra distante 3 · telhado 2 · campo distante 1 · grama do
meio-campo 4 · esmeralda 6 · terra 4 · casca 5 (cabelo, couro e madeira reusam a casca) · folha 5 · aço 6 · tabardo 3 ·
ouro 2 · pele 4 · raposa 4 · branco 1 · vermelho 2 · violeta 2 · azul de flor 1. A pele clara `#e8b394` ficou sem uso: o
rosto não caiu em nenhuma mancha de luz. O PNG final só tem cores da paleta (o script faz um `assert`). Ele é RGB opaco,
então não há semitransparência.

## Checks

Saídas brutas em `checks.json`, `planos.json` e `pixely.json`. Painel cor / silhueta preta / cinza em `painel_x4.png`.
Ossos sobre a cena em `bones.png` e `bones_x6.png`.

**Cena (`planos.py --frente 150,180 --fundo 40,0,170,62 --foco 168,95,232,174 --perfil`)**
- razões fundo/frente: contraste 0,49 (faixa 0,3–0,5 ✓), saturação 0,44 (≤ 0,6 ✓), detalhe 0,35 (faixa 0,25–0,5 ✓);
- contraste do foco 19,6 contra 7,4 do fundo ✓;
- perfil (12 faixas, de cima para baixo): 0,314 · 0,284 · 0,277 · 0,313 · 0,454 · 0,588 · 0,542 · 0,601 · 0,511 · 0,647 · 0,708 · 0,715.
  Maior salto: 0,54 log2 entre as faixas 3 e 4 (alvo ≤ 0,6 ✓). O perfil cresce de forma aproximada, com duas ressalvas: a
  copa da árvore deixa as faixas 0–1 um pouco acima da faixa 2, e há vales leves nas faixas 6 e 8 (meio-campo de tufos
  maiores, que mudam de cor com menos frequência);
- continuidade: o caminho estreita de ~30 px (cortado pela borda esquerda) até 1 px e segue como estrada em zigue-zague até o portão do castelo. A cerca ao
  lado diminui junto (postes de 9 px a 2 px, de madeira com 2 tons perto e de pedra distante com 1–2 tons longe). As flores
  se repetem em escala decrescente: cruzes de 3–5 px na frente, 2×2 no meio-campo próximo e pontos de 1 px mais adiante. Os
  arbustos também diminuem com a distância;
- transição: tufos com célula de 3 → 2 → 1 px, névoa contínua (mistura com o céu proporcional à distância), dithering só na
  linha de encontro campos/meio-campo e meio-campo/esmeralda;
- sombra projetada para a esquerda sob o cavaleiro, o elmo, a árvore (copa) e os arbustos; oclusão de contato sob a pelve, os
  pés e o elmo, e no tronco onde as costas e o escudo encostam;
- contorno só no primeiro e no segundo plano; o fundo usa apenas os tons do próprio plano.

**Pose pelos ossos (§3; `checks.json → pose`, overlay em `bones_x6.png`)**: `tudo_ok = true`
- segmentos contra o cânone (cabeça = 14 px): cabeça 14,1/14, fossa→pelve 37,0/37, braço longe 20,9/21, antebraço perto
  17,2/18, canela longe 27,6/28 (dentro de ±1 px). Com escorço (o segmento aponta para a câmera e só encurta): ombros em 3/4
  18,1/28, braço perto 18,0/21, antebraço longe 14,3/18, coxa longe 22,8/28 (joelho erguido na direção da câmera), coxa perto
  26,1/28, canela perto 21,6/28;
- ângulos: joelho longe 66,7°, joelho perto 119,3°, cotovelo perto 110,8°, cotovelo longe 118,8°, todos na faixa 60–120°;
  nenhum membro reto nem paralelo a outro;
- linha de ação: pelve → peito → fossa → cabeça com curva de 4,8 px; a coluna curva contra o tronco;
- apoios: costas no tronco (109 px de contato), pelve no chão, os dois pés no chão, cotovelo longe apoiado no joelho erguido e
  manopla perto pousada na coxa.

**Personagem**
- silhueta: nenhum furo de 1–2 px (o único furo de 1 px foi preenchido como oclusão). Fica um espaço negativo de 46 px entre a
  coxa erguida, a canela e o braço, intencional (§3: espaço negativo entre membros);
- cantos em L na borda da silhueta: 1,5% (≤ 2% ✓); maior cor da silhueta: 22,5% (≤ 40% ✓);
- valor medido nas fronteiras reais (L* médio de cada lado, faixa de 2 px): cavaleiro/chão 12,7 ✓, cavaleiro/tronco 15,4 ✓
  (com luz de recorte e oclusão no tronco), cavaleiro/meio-campo 34,0 ✓, raposa/elmo 16,5 ✓, escudo/tronco 27,0 ✓. Pelo tom
  base das rampas, aço/esmeralda (3,6) e raposa/aço (5,8) ficariam abaixo de 12; nos pixels reais, a sombra da copa no
  chão, o contorno e a abertura escura do elmo garantem a separação;
- contorno seletivo: lado da luz no tom mais escuro do próprio material, lado da sombra e base na cor de contorno; linhas
  internas onde uma peça cobre outra; brilho especular de no máximo 1 px por peça de aço, só quando ela está iluminada.

**Paleta e entrega**: 62 cores distintas, todas da paleta mestre; PNG opaco 320×180; `cena_x4.png` com 1280×720 em nearest.

**Pixels isolados**: 1.928 na cena e 64 no cavaleiro. Na cena, são as flores de 1 px, as pontas das lâminas e os tufos do
meio-campo (textura intencional). No cavaleiro, são os pixels especulares, as junções de placas e os pixels do rosto (olho,
nariz, boca).

**Crítico pixely v0.2** (`runs/v02`, local): `reamostrado` = 0,012 ("parece pixel art": perto de 0 ✓). É a única classe que
vale para cena opaca. As outras (bandas 0,25, pillow 0,19, chuvisco 0,19, flat 0,17) não têm versão anterior nem referência
para leitura relativa, então ficam só registradas.

## O que não foi feito ou ficou fraco

- O usuário não escolheu a variante: a escolha foi minha, pelos critérios acima.
- Não há `.aseprite` nem camadas exportadas: o pedido é uma ilustração. Os ossos foram entregues só como overlay (`bones*.png`).
- O registro em `docs/arte/skill-feedback.jsonl` (§9) não foi feito, porque a instrução proíbe escrever fora desta pasta.
- Não houve discriminador de referência (não há referência). O crítico foi lido só em valor absoluto, porque esta é a
  primeira versão.
- Pontos fracos visíveis:
  - as divisas convergentes dos campos perto da vila lembram raios;
  - a colina tem dois bosques ovais que pesam um pouco;
  - o cabelo do cavaleiro lê como uma touca escura;
  - o braço longe apoiado no joelho é a parte menos legível da pose em tamanho nativo.
