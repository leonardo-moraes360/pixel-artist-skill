# Proposta (aprovada e aplicada): continuidade entre planos, transição suave e pose

**Status:** aprovada e aplicada ao `SKILL.md` (plugin 0.5.0) em 2026-11-29; perfil de profundidade em `tools/planos.py --perfil`.
**Origem:** lote do cavaleiro com criatividade alta (skill 0.4.0, `experiments/cavaleiro/criativo/`). O dono aprovou g01,
g03 (vegetação), g04, g05 (vegetação) e g09, e apontou três problemas no conjunto:
1. os planos de trás ficam simples demais, sem detalhes de continuidade e integração entre os planos;
2. não há passagem entre o detalhe de um plano e o do outro (gradiente, desfoque ou controle de detalhe): a quebra é grande;
3. os personagens estão bons, mas o posicionamento do corpo peca: faltam ângulos e detalhes de pose.

## Evidência medida

`experiments/cavaleiro/criativo/perfil_planos.py` divide a cena em 12 faixas horizontais (de cima, longe, para baixo, perto)
e mede o detalhe (fração de pixels que mudam de cor para o vizinho) em cada uma.

- Nos dois lotes (20 cenas), a faixa do horizonte (colina, vila) cai para **0,08–0,18** de detalhe, e logo abaixo o chão
  sobe para 0,3–0,5: um **vale de detalhe** no fundo seguido de um degrau. É o "fundo simples" e a "quebra" das críticas 1 e 2.
- O maior salto entre faixas vizinhas vai de **0,61 a 1,73** em log2 no lote novo (1,0 = o detalhe dobra ou cai à metade de uma
  faixa para a seguinte) e chegou a 3,08 no lote antigo.
- As medidas não separam as cenas aprovadas das rejeitadas: o problema é do conjunto, como o dono disse.
- Causa na skill: a seção Cena (§6) pede fundo **≤** 0,5× o detalhe da frente, mas não tem piso nem pede continuidade; os
  subagentes cumpriram o teto esvaziando o fundo.

Achado adicional (não apontado pelo dono, medido): as 10 cenas "quebraram padrões" **espelhando** a composição antiga —
árvore à direita, cavaleiro no terço direito virado para a esquerda, castelo à esquerda. Diversidade
(`experiments/cavaleiro/diversidade.py`, `diversidade.json`): composição 0,97 → 1,14, paleta ΔE 15,1 → 18,0; o espelho não conta.

## 37. Fundo com piso de detalhe e elementos de continuidade (§6 Cena)
- Troque o teto por uma **faixa**: no plano mais distante, detalhe entre **0,25× e 0,5×** o da frente e contraste entre
  **0,3× e 0,5×**. Fundo abaixo do piso é tão errado quanto acima do teto.
- Todo plano de fundo tem **estrutura própria em escala menor**: campos com divisas e sulcos, sebes, árvores isoladas e
  grupos de copas, telhados com variação, muralhas com ameias e sombra — simplificados (1–2 tons, sem textura pixel a pixel),
  mas presentes.
- **Elementos de continuidade** atravessam os planos e costuram a profundidade: o caminho que estreita progressivamente,
  uma fileira de árvores ou cercas que diminui com a distância, um rio, o mesmo motivo (flores, arbustos, pedras) repetido em
  tamanho cada vez menor. Pelo menos um por cena.

## 38. Transição entre planos: o "desfoque" do pixel art (§6 Cena)
A distância se mostra por gradação contínua, não por degraus:
- **Plano intermediário de verdade** entre a frente e o fundo (meio-campo com detalhe médio: arbustos, sebes, textura de
  prado em densidade média), em vez de pular do campo florido direto para a colina lisa.
- **Textura que encolhe com a distância:** a mesma textura com célula cada vez menor (ex.: tufos de grama de 3 px perto,
  2 px no meio, 1 px adiante, massa lisa só no horizonte) e densidade decrescente.
- **Névoa em gradiente:** a mistura com a cor do céu cresce de forma contínua com a distância (por faixa ou por objeto),
  não um tom fixo por plano.
- **Sobreposição e bordas:** silhuetas de planos vizinhos se sobrepõem; na linha de encontro, use dithering leve ou uma faixa
  de tom intermediário — só na transição, com moderação (§6 Dithering).
- **Check:** perfil de profundidade (`perfil_planos.py`, a promover para `tools/planos.py --perfil`): nenhum salto de detalhe
  maior que **0,6 em log2** (≈ ×1,5) entre faixas vizinhas, exceto em bordas de silhueta intencionais, e perfil crescendo de
  forma aproximadamente monotônica do horizonte para a frente. Alvos iniciais, a calibrar com cenas de referência.

## 39. Pose: ângulos, apoio e escorço (§3, nova parte "Pose")
O cânone da §3 cuida da proporção; a pose precisa de regras próprias:
- **Linha de ação:** uma curva clara do tronco à cabeça define a pose; desenhe-a na camada `bones` antes de qualquer peça.
- **Peso e apoio:** marque os pontos de contato (pelve no chão, costas no tronco, pés, mão no joelho) e faça o corpo
  responder a eles: a coluna curva contra o tronco, os ombros caem, o peso afunda a grama/roupa no contato.
- **Ângulos plausíveis:** articulações com ângulos de verdade (joelho dobrado de 60° a 120°, quadril aberto, cotovelo
  apoiado); nenhum membro reto e paralelo a outro sem motivo.
- **Escorço:** o que aponta para a câmera encurta (coxa vista de frente, antebraço estendido para o observador); o que se
  afasta afina. Confira com o ponto de vista do roteiro.
- **Assimetria e sobreposição:** braços e pernas em posições diferentes; ordem de sobreposição clara (o que está na frente
  cobre o de trás) e espaço negativo entre membros para a silhueta ler.
- **Check:** overlay dos ossos na resolução nativa: linha de ação visível, pontos de apoio encostando em algo, ângulos dentro
  das faixas acima, comprimentos dos segmentos dentro do cânone (±1 px) já considerando o escorço.

## 40. Espelhar não é quebrar padrão (§6 Padrões a questionar)
Espelhar a composição padrão não conta como padrão quebrado. Com `criatividade=alta`, o padrão a quebrar é **o que o roteiro
sorteou** (`roteiro.py`), não uma escolha livre, e a posição da massa principal varia entre os roteiros.

## 41. Paleta das cenas (§2)
No lote, 4 de 10 cenas passaram da faixa moderna de 32–64 cores (77, 83, 86). Lembrete no fluxo de cena: a paleta mestre da
cena fica em ≤ 64 cores, salvo justificativa declarada; tons a mais tendem a virar gradiente e perdem a leitura de pixel art.

## Próximo teste
Mesmo pedido, novo lote com as regras aprovadas; comparar perfil de profundidade (salto máximo e piso do fundo), diversidade
e voto do dono com os dois lotes anteriores.
