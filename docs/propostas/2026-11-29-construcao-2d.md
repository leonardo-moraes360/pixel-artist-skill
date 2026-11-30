# Proposta (aprovada e aplicada): construção 2D — cabeça Loomis, manequim com interpenetração e linhas de fluxo

**Status:** aprovada e aplicada em 2026-11-29 (plugin 0.11.0): 68 na §3; 69 e 72 na §6 (Construção por sólidos); 70 na
ordem de construção; 71 e 73 na §6 (metal); 74 no §8.
**Origem:** depois que o redesenho 2D pelas regras de volume (0.10.0) resolveu o flat do corpo, o dono apontou um problema
novo: "a montagem do corpo parte a parte e a transição entre elas está esquisita; o rosto melhorou o flatness, mas sofre do
mesmo problema de montagem e transição". Três rodadas 2D, todas sem modelo 3D, testaram técnicas clássicas de construção:
- `geracoes/cavaleiro_construcao/`: cabeça Loomis e manequim com interpenetração. Voto do dono: "rosto resolvido".
- `geracoes/cavaleiro_construcao_v2/`: corpo todo pelas linhas de fluxo, com armadura como forma projetada. Voto do dono:
  "ficou sensacional, muito bom" (sobre a construção), e pediu para aplicar ao resto do corpo.

## Evidência

**Causa:** na versão 2D por volume, cada sólido era desenhado e empilhado inteiro na frente ou atrás do vizinho. Onde duas
formas se cruzam, a borda visível era só o contorno da peça da frente, e não a curva de interseção. No rosto, cada marco
(nariz, órbita, boca) foi posto em 2D separado e as normais foram misturadas depois, sem uma rotação de cabeça comum. Por
isso nariz, olho e boca não ficavam na mesma superfície curva.

**O que as medidas mostraram:** o salto de valor nas costuras entre peças não explica o problema (2D por volume 4,6 L*;
3D 5,8; 2D anterior 7,3). As medidas de montagem tentadas (quinas côncavas no contorno, salto do terminador nas juntas)
também não separam as versões de forma confiável. A avaliação continua sendo visual, com os painéis ×4 por região.

| medida (cavaleiro vertical) | construção v2 | construção | 2D por volume | 3D |
| --- | --- | --- | --- | --- |
| planos do rosto (maior mancha luz / sombra) | igual à construção | 70% / 52% (passa) | — / 74% (falha) | — |
| inflexões no contorno ombro→braço | 12 | 8 | 8 | 12 |
| salto do terminador nas juntas (÷ largura) | 0,24 | 0,31 | 0,32 | 0,36 |
| sobreposições com sombra (`volume.py`) | 5/11 | 4/11 | 4/11 | 6/11 |
| pixely v0.3 `pillow` | 0,094 | 0,077 | 0,070 | 0,070 |

**O que cada técnica resolveu:**
- **Cabeça Loomis:** a cabeça virou uma superfície só, perto da cabeça 3D, com as proporções do cânone (olhos 0,479,
  nariz 0,476, boca 0,33). Pescoço e mandíbula se fundem sem degrau.
- **Linhas de fluxo e armadura como forma projetada (v2):**
  - ombreiras com crista e lâminas em leque, perto do 3D;
  - couraça em planos;
  - contorno do ombro com as mesmas inflexões do 3D.
- **O que piorou na v2:**
  - ombreiras grandes demais, cobrindo boa parte do braço;
  - coxotes e joelheiras como placas chapadas, piores que as coxas arredondadas da construção;
  - pés com contraste demais;
  - `pillow` subiu, provavelmente pela faixa clara e escura em toda borda de lâmina.

## 68. Cabeça por construção Loomis (§3, substitui o modo de montar da regra "Cabeça por marcos")
- Declare **uma rotação de cabeça** (giro, inclinação e torção) antes de qualquer pixel.
- A cabeça parte da esfera do crânio cortada pelo plano lateral, com a linha de centro e as linhas da sobrancelha, da base
  do nariz e do queixo, todas curvadas por essa mesma rotação.
- Os marcos (órbitas, maçãs, nariz em cunha com asas, focinho da boca com lábios, queixo, mandíbula, orelha no plano
  lateral) ficam **sobre** essas linhas.
- Os planos do rosto são deslocamentos de uma superfície única da cabeça, com fusão suave entre planos vizinhos. Não são
  peças coladas nem normais de marcos misturadas. Cabelo e barba são cascas sobre a mesma superfície.
- Mostre a camada de construção (esfera, plano lateral, linhas) no painel da rodada.
- **Check:** os marcos caem sobre as linhas de construção projetadas (±1 px); proporções a ±1 px; planos do rosto como na §8.

## 69. Manequim com interpenetração (§6, Construção por sólidos)
- Cada sólido tem uma **profundidade que varia ao longo dele**, e a visibilidade é decidida pixel a pixel (o mais perto
  aparece). Onde dois sólidos se cruzam, a borda visível é a curva de interseção, não o contorno inteiro da peça da frente.
- Proibido empilhar peças inteiras "na frente" ou "atrás" de outra.
- **Junções orgânicas** (pescoço com mandíbula, deltoide com braço sob a armadura, mão com punho) se fundem com raio de
  transição de 2–4 px numa cabeça de ~34 px, preenchendo a quina côncava. Peças de armadura continuam separadas, com
  sobreposição e sombra (regras de sombra entre peças e de lâminas).
- Peças de armadura são **vestidas sobre o manequim**: profundidade e normal seguem o corpo de baixo, mais a espessura.

## 70. Linhas de fluxo antes das peças (§6, Ordem de construção, passo 1)
- Depois da silhueta e da pose, desenhe a linha de ação e as curvas de fluxo do contorno externo, em C e em S alternados
  (peito→cintura dos dois lados, ombro→braço, quadril→coxa→joelho→canela).
- O contorno das peças é desenhado **a partir** dessas curvas, com pontos de inflexão claros e alternância
  convexo/côncavo. Nada de arco contínuo de círculo.
- O terminador continua de uma peça para a vizinha ao longo do fluxo.
- Mostre a camada de fluxo no painel da rodada.

## 71. Armadura como forma projetada (§6, materiais: metal)
- **Perfil:** largura dada por pontos de controle com inflexões, no referencial do eixo do osso.
- **Seção facetada:** arestas duras onde a peça tem crista ou quilha (dois planos), faces com terminador definido.
- **Ombreira:**
  - cúpula achatada com crista na direção do braço e até 3 lâminas em leque;
  - largura de até ~1,3× a largura do deltoide;
  - cobre no máximo ~1/3 do braçal: na v2, maior que isso, ela pesou o tronco e escondeu o braço.
- **Couraça:** plano frontal e laterais com terminador onde a lateral vira para a frente, quilha dura, gola dobrada, degrau
  para a escarcela.
- **Faixa de espessura das lâminas (1–2 px com o próprio plano de luz):** só nas bordas voltadas para a luz ou para o
  observador. Uma faixa clara e escura em toda borda fez o `pillow` do pixely subir na v2.

## 72. Peças de perna mantêm o volume do corpo (§6)
- Coxote, joelheira e greva são cascas sobre coxa, joelho e canela arredondados: seguem a massa do quadríceps, a esfera do
  joelho e a barriga da perna, e não viram placas chapadas.
- A joelheira tem a cúpula do joelho como base, mais a aba em leque e a aresta. Ela fica por cima do encaixe entre coxote e
  greva, com interpenetração por pixel.
- Na v2, placas facetadas sem o volume embaixo leram piores que as coxas arredondadas da construção.

## 73. Pés e contraste (§6)
- O sabatão segue o contraste das pernas. O reflexo do ambiente fica com o mesmo contraste reduzido das peças pequenas, e o
  quase-preto ao lado do quase-branco só aparece no bico e na crista.

## 74. Check visual por região (§8)
- No painel de cada rodada de personagem a partir de `realista`, mostre ×4 por região: cabeça e ombro, braço e mão, perna e
  joelho, pé, com a camada de construção e a de fluxo ao lado.
- A montagem é conferida aí, contra a versão anterior. Ainda não há métrica automática de montagem confiável: as tentadas
  (quinas côncavas, salto do terminador, salto de valor nas costuras) não separaram as versões.

## 75. Registro
Os geradores `loomis.py`, `knight_c.py` e `corpo_v2.py` (em `geracoes/`, fora do git) servem de referência de
implementação. A arte final continua sendo desenhada em 2D, sem modelo 3D, e o 3D segue opcional, só para conferir a forma.

## Próximo teste
Montar a versão combinada: cabeça da construção, ombros e peito da v2 com as ombreiras dentro do limite da regra 71, pernas
como na regra 72 e pés como na 73. Comparar os painéis ×4 por região com as quatro versões anteriores e colher o voto do dono.
