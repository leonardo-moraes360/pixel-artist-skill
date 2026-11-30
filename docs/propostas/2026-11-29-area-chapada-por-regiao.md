# Proposta (aprovada e aplicada): planos de valor e cor quebrada por região do corpo

**Status:** aprovada e aplicada em 2026-11-29 (plugin 0.9.0): 57 na §6 (sombreamento) e na tabela de realismo da §1 (10–16 tons
no hiper), 58 no §8 item 4, 59 em `tools/regioes.py`.
**Origem:** cavaleiro hiper-realista em plano médio (skill 0.8.0, `geracoes/cavaleiro_hiper_pm/`, 192×108, cabeça 17 px).
O dono concordou com a avaliação da rodada e acrescentou: o personagem ainda fica muito chapado em algumas partes,
principalmente rosto, pés, mãos e, em parte, as pernas.

## Evidência

O check atual de área chapada olha a silhueta inteira (nenhuma cor com mais de ~40%). Medi rosto, mãos, pés e pernas com as
máscaras de peça do gerador:

| região | caixa | tons | maior cor | faixa de L* (p5–p95) |
|---|---|---|---|---|
| rosto | 17×17 | 12 | 17,7% | 68 |
| mãos | 14×14 | 10 | 27,3% | 55 |
| pés | 46×12 | 17 | 31,6% | 55 |
| pernas | 61×37 | 20 | 23,1% | 65 |
| couraça (comparação) | 23×25 | 10 | 25,7% | 65 |

Pelo número de tons, pela maior cor e pela faixa de valor, nenhuma região é chapada. Um limite de "≥ 6 tons e nenhuma cor
acima de 35%" aprovaria todas: **não é isso que o dono está vendo.**

O que separa as regiões que ele apontou é a **estrutura** dos valores. Dividindo cada região em três faixas de valor
(sombra, meio-tom e luz, pelos tercis de L*) e contando as manchas contíguas de cada faixa:

| região | manchas por faixa (sombra / meio / luz) | maior mancha, % da faixa | manchas de ≤ 2 px |
|---|---|---|---|
| rosto | 6 / 7 / 4 | 69 / 89 / 91 | 9 de 17 |
| mãos | 12 / 9 / 7 | 52 / 38 / 85 | 22 de 28 (79%) |
| pés | 10 / 16 / 28 | 28 / 52 / 21 | 34 de 54 (63%) |
| pernas | 26 / 34 / 47 | 19 / 65 / 23 | 73 de 107 (68%) |
| couraça | 10 / 8 / 3 | 41 / 50 / 83 | 10 de 21 (48%) |

São dois defeitos diferentes com o mesmo resultado visual:
1. **Rosto com poucos planos:** cada faixa é praticamente uma mancha só (89% e 91% em meio-tom e luz). O rosto vira três
   blocos de valor, sem subformas (testa, maçã, ponte do nariz, órbita, queixo). Lê como chapado por falta de planos.
2. **Mãos, pés e pernas fragmentados:** a maioria das manchas tem 1–2 px. Os tons variam, mas sem formar massas; no tamanho
   nativo os pontinhos se misturam num cinza médio e a peça lê como chapada, ou suja. É chuvisco de valor dentro da peça.
- Peça pequena piora os dois: as duas mãos juntas têm 99 px. Textura de desgaste em 2–5 px, que funciona numa placa grande,
  vira ruído numa manopla de 7 px de largura.

## Segunda medição: versão vertical e comparação com o alvo

A versão vertical (`geracoes/cavaleiro_hiper_vertical/`, 160×300, cabeça 34 px) recebeu mais modelagem em rosto, mãos,
pés e pernas. Os planos passaram (rosto com maior mancha de 37–46% por faixa e 8–10 subformas de ≥ 3 px), a fragmentação
ficou em 52–69%, e **o dono ainda achou chapado**. Então medi o que separa o cavaleiro do esqueleto de referência, por
janela de 4×4 px:

| recorte | tons distintos por janela 4×4 | desvio de L* na janela | pixels com vizinhança 3×3 de uma cor só |
|---|---|---|---|
| esqueleto, tórax e armadura (grade de 6 e 9 px, 96 cores) | 8,5–9,0 | 8,9–9,5 | 3–6% |
| esqueleto, fundo | 6,5–7,5 | 7,3–7,4 | 2–7% |
| cavaleiro vertical, corpo | 4,1 | 12,6 | 7% |
| cavaleiro vertical, aço | 4,0 | 14,5 | 9% |
| cavaleiro vertical, fundo | 3,0 | 3,7 | 21% |

- O cavaleiro tem **mais** contraste local que o alvo (desvio de L* 12,6–14,5 contra ~9) e **metade** dos tons por janela.
  Cada plano é um tom chapado com degrau duro para o vizinho: a forma está lá, mas lê como recorte de cores (posterizado).
- O alvo varia a cor o tempo todo em passos pequenos: oito ou nove tons próximos num quadrado de 4×4, mudando valor e,
  sobretudo, matiz e croma (osso esverdeado, ferrugem, musgo, reflexo do céu). É "cor quebrada": a forma vem dos planos de
  valor, e a superfície vem da modulação contínua dentro de cada plano.
- Isso inverte o que eu tinha proposto: a fragmentação em manchas de 1–2 px **não** é o problema no hiper (o alvo é ainda
  mais fragmentado). O problema é tom de menos por área e passo de valor grande demais.
- Ressalva: a referência é JPEG redimensionado, o que infla um pouco os tons por janela. Quantizada a 96 cores e com média por
  bloco de 6–9 px, o efeito do JPEG é pequeno perto da diferença de 2×.

## 57. Planos de valor e cor quebrada (§6, regra de sombreamento)
Em personagem a partir de `realista`, cada região do corpo (rosto, mãos, pés, pernas, tronco, braços) é modelada em
**planos**: luz, meio-tom e sombra formam massas contíguas que descrevem a forma, mais reflexo e oclusão onde couber.
- Subformas mínimas por região, cada uma com lado de luz e lado de sombra: rosto (testa, órbita, maçã, ponte e ponta do
  nariz, boca, queixo, mandíbula); mão (dorso, nós, dedos separados, polegar); pé (peito do pé, bico, calcanhar, sola com
  contato); perna (coxa, joelho, canela, cada placa com faixa de reflexo própria).
- No `hiper-realista`, **nenhum plano é um tom chapado**: dentro de cada plano a cor é modulada em passos pequenos de valor
  (≤ ~5 L* entre vizinhos) e, principalmente, de matiz e croma (temperatura da luz, reflexo do céu e do chão, sujeira,
  oxidação, musgo). A rampa de cada material é bidimensional (valor × matiz/croma), não uma fila de tons: 10–16 tons por
  material em vez de 6–10. Degrau duro de valor fica só nas bordas de forma (silhueta, sobreposição, sulco entre placas).
- Em `realista` e abaixo, planos com 1–2 tons continuam válidos; a cor quebrada é o que separa o hiper.
- Peça com menos de ~10 px no menor lado: no máximo 3 planos e um brilho, modulados por matiz, sem pontos de valor soltos.

## 58. Check de superfície (§8, item 4)
Para cada região do personagem (máscaras de peça do gerador ou recorte manual):
- **Planos:** divida os pixels em três faixas de valor pelos tercis de L*. Na faixa de luz e na de sombra, pelo menos 2
  manchas de ≥ 3 px em regiões com 150 px ou mais, e a maior mancha da faixa com no máximo ~80%. Abaixo disso, faltam
  subformas.
- **Cor quebrada (só `hiper-realista`):** em janelas 4×4 inteiras dentro da região, média de ≥ 7 tons distintos, desvio de
  L* na janela ≤ ~10 e ≤ 5% dos pixels com vizinhança 3×3 de uma cor só. No fundo do hiper, ≥ 6 tons por janela.
  Alvo calibrado na referência do dono (8,5–9 tons, desvio ~9, 3–6%).
- Mostre rosto, mãos e pés ampliados ×4 no painel da rodada.
- O check de silhueta inteira (nenhuma cor > ~40%) continua, mas não substitui este.

## 59. Ferramenta
Acrescentar `tools/regioes.py`: recebe a cena e uma máscara rotulada (ou caixas `nome=x0,y0,x1,y1`) e imprime, por região,
tons, maior cor, faixa de L*, manchas por faixa de valor, tons por janela 4×4, desvio de L* na janela, fração de vizinhança
uniforme e a ampliação ×4. Os limites são iniciais, a calibrar com a próxima rodada e com os votos.

## Próximo teste
Refazer o cavaleiro vertical com rampas bidimensionais e cor quebrada dentro dos planos (mesma composição e pose), medir com o
check 58 e comparar com a tabela acima: o alvo é sair de 4 para 7+ tons por janela 4×4 sem subir o desvio de L*.

## Aprovação do limite de cores (2026-11-29)
A rodada com cor quebrada (`geracoes/cavaleiro_hiper_cor/`, mesma pose e composição) passou no check 58 com 7,1–9,5 tons por
janela 4×4, mas precisou de 220 cores: com 128, os tons por janela ficavam em 5,7–6,1 e o fundo reprovava. O dono comparou com
a versão vertical anterior, achou melhor e aceitou as 220 cores. O limite do `hiper-realista` passa de 128 para ~256 (§1 e §2).
Pendente medido na rodada: variação de L* nas mãos (12,2) e nos pés (10,6) acima de ~10, por causa dos sulcos entre dedos e
placas, que são borda de forma.
