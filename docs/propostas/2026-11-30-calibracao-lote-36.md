# Proposta (aprovada e aplicada): calibração dos checks a partir do lote de 36 referências

**Status:** aprovada e aplicada em 2026-11-30 (plugin 0.12.0): 76 e 82 no §8; 77, 78, 81 e 83 na §6; 79 na §1; 80 na §2 e em
`tools/roteiro.py --tipo`; 84 no §8 item 3.
**Origem:**
- `experiments/lotes/referencias/`: 36 assets originais, cada um com uma referência de estilo do dataset v3 e uma
  combinação diferente de parâmetros, desenhados no Aseprite por 12 subagentes com a skill 0.11.0. Votos em `votos.json`:
  o dono gostou de 18, sete deles marcados como excelentes.
- `experiments/replicacao/ruivo/`: replicação de um personagem em 6 rodadas.
- Rodada 15 da raposa.

## Evidência

**Votos por tipo de asset (gostou / total, excelentes entre parênteses):**

| grupo | gostou |
|---|---|
| cena, efeito, prop, UI | 7/8 (7) |
| tile | 1/2 |
| personagem e NPC/monstro | 8/12 (0) |
| animal e antropomórfico | 2/12 (0) |
| retrato | 0/2 |
| com animação idle | 2/8 (0) |

| realismo | gostou |
|---|---|
| estilizado | 7/11 |
| realista | 6/10 |
| chibi | 3/8 |
| hiper-realista | 2/7 |

**Os checks automáticos contra o voto.** No pixely v0.3, os itens que o dono aprovou têm **menos** "limpo" (0,30 contra
0,46; AUC 0,37) e mais "flat" (AUC 0,65) e "chuvisco" (AUC 0,67) que os demais. Com 36 itens isso não é significativo,
mas a direção é clara: as classes de defeito do pixely punem o que o dono gosta nos estilos chapados e texturizados.

**Conflitos medidos pelos subagentes:**
- **Chibi e estilizado contra o pixely:**
  - Com 2–3 tons por material, como a skill manda, o pixely dá "flat" 0,64–0,91. Nenhuma variação desceu de 0,87 no
    espantalho.
  - O volume por sólidos com poucos tons faz "bandas" subir (golem 0,01 → 0,27).
  - A referência do ruivo tem "bandas" 0,46 e barrou uma gola que melhorava erro e discriminador.
- **Pixels isolados (50–120% da referência):**
  - Reprova chibi e estilizado: 0,10–0,33× contra referências granuladas.
  - Reprova efeitos, onde as partículas são pixels isolados por natureza, e cenas (janelas, gaivota, farol).
  - Reprova o hiper-realista: centenas de pixels, contra referências chapadas de 5–15 cores.
  - Empurra para o que o pixely pune: o urso piorava no pixely com textura em pontos.
- **Cor quebrada feita por ruído por pixel:** salpicado; o "reamostrado" sobe (gárgula 0,016 → 0,165, lobo 0,13 → 0,20).
- **Realista com paleta de 8 cores:** 3–4 tons por material, e o volume vira faixas paralelas (mercenária, ferreira).
- **Roteiros:** o `roteiro.py` só sorteia eixos de cena. Em sprite, os subagentes variaram só o detalhe narrativo ou
  escolheram roteiros sem desenhar as miniaturas.
- **Oclusão:** concentrada no 1º pixel da junção; a faixa de 2–4 px quase não escurece.
- **Cantos em L:** reprovam pelo corte do quadro (borda de baixo do busto da capitã).
- **Peça plana com normal constante:** a cota de tons cai em ordem de varredura e vira listras (alças do ruivo).

## 76. O pixely como guarda, não como alvo (§8, item 4, "dois verificadores")
- Em cena e tile opacos, e em `chibi` e `estilizado`, o pixely vale como guarda de **borrão e reamostragem** (classe
  `reamostrado`). As classes `flat`, `bandas`, `pillow` e `chuvisco` só reprovam quando sobem acima do valor da
  **própria referência** (ou, sem referência, mais de 10% acima da versão anterior **e** acima do lote aprovado).
- Quando a referência tem o traço (ex.: `bandas` 0,46), o gerado pode chegar até o valor dela sem reprovar.
- O "limpo" do pixely não é critério de aceite: ele andou na direção oposta à do voto do dono.

## 77. Pixels isolados por nível e por tipo (§6, regra de pixels isolados)

| caso | regra |
|---|---|
| `realista` com referência | 50–120% da referência (como hoje) |
| `chibi` e `estilizado` | sem piso; teto de 120% da referência, só fora de textura intencional |
| `hiper-realista` | conte só pixels isolados fora de aglomerados da cor quebrada (item 78); teto de 120% da referência ou 2% da silhueta, o que for maior |
| efeito (partículas, faíscas) | não se aplica |
| cena | detalhe intencional (janela, ave, farol, corda) não conta |
| sem referência | só a regra do chuvisco: nada de pixel solto em área plana |

## 78. Cor quebrada em aglomerados (§6, cor quebrada no hiper-realista)
A modulação de matiz e croma vem em aglomerados de 2–5 px, que seguem a forma ou a textura do material: pinceladas,
manchas de oxidação, veios. Nunca vem em ruído pixel a pixel.
- **Check:** pixels da cor quebrada que ficam isolados (sem vizinho da mesma cor) somam ≤ ~5% da região. O
  `reamostrado` do pixely não sobe em relação à versão sem a cor quebrada.

## 79. Compatibilidade realismo × paleta (§1, Compatibilidade)
- `realista` pede 4–6 tons por material; com menos de ~4 tons por material disponíveis (ex.: 8 cores para 3+ materiais),
  avise e proponha `estilizado`, ou rampas compartilhadas declaradas.
- `hiper-realista` pede ≥ ~10 tons por material.
- Volume por sólidos com 3 tons vira faixas paralelas ao eixo: nesses casos use 2 planos e um brilho por peça.

## 80. Roteiro para sprite e prop (§2, item 7, e `tools/roteiro.py`)
Com criatividade média ou alta em sprite, prop, ícone ou efeito, os roteiros variam eixos próprios:
- pose ou estado (repouso, ação, reação);
- ângulo de vista;
- proporção dentro do realismo;
- silhueta dominante (vertical, horizontal, diagonal);
- detalhe narrativo;
- material ou acabamento.

As 3 miniaturas de silhueta são obrigatórias antes de escolher. Em `roteiro.py`, um `--tipo sprite|prop|efeito` usa
esses eixos no lugar dos de cena.

## 81. Oclusão em gradiente (§6, oclusão em cavidades e contatos)
A oclusão escurece em gradiente ao longo de 2–4 px a partir da junção (mais escura no contato, sumindo no 4º px), e não
como uma linha de 1 px.
- **Check:** o L* médio da faixa de 2–4 px fica ≥ 4 abaixo da mediana da peça (o 1º px fica fora da medida).

## 82. Cantos em L ignoram a borda de corte (§8, check de linhas)
No enquadramento `retrato` ou `plano médio`, a borda da silhueta cortada pelo quadro não entra na contagem de cantos em L.

## 83. Peça plana com variação mínima (§6, regra de cota de tons)
Toda peça recebe pelo menos um gradiente fraco na direção da luz (ou a seção do sólido) antes de aplicar a cota de tons.
Com campo constante, a cota cai em ordem de varredura e vira listras horizontais.

## 84. Critério de aceite para mudança só de textura (§8, item 3)
Mudança que só altera textura (dobras, trama, pelo) é aceita se o erro por região não piorar e o histograma local de valor
da região ficar mais perto do da referência (distância de histograma menor), além dos dois verificadores.

## Próximos testes (não são regras)
Os votos apontam onde a skill está mais fraca:
- seres vivos: animais e antropomórficos (2/12) e retratos (0/2);
- animação idle (2/8);
- hiper-realista em sprite pequeno (2/7).

O próximo lote deve concentrar nesses casos, com as regras 76–84 aplicadas.
