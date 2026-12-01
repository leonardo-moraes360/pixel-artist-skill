# Lote misto (skill 0.12, só Claude), em voto cego

Objetivos: (1) confirmar se o sinal positivo do modelo de gosto no lote de seres vivos generaliza; (2) ter uma linha de
base de animais realistas antes da proposta `docs/propostas/2026-11-30-anatomia-quadrupedes.md`.

12 briefs variados (`briefs.json`): cervo, javali e gato realistas; baú, mesa de alquimista, tile de muro, cavaleira,
goblin, golem de cristal, explosão arcana, ícones de UI e cabana na floresta. A referência de estilo de cada um foi
sorteada do teste do dataset v4. Quatro subagentes Claude fizeram 3 itens cada, com o verificador de
`experiments/lotes/vivos/verificar.py`. **Ressalva:** o brief dos três animais pedia, numa frase, para estudar a anatomia
real do quadrúpede (proporção, articulações, massa do peito e da garupa).

## Resultado (votos do dono, 2026-11-30)

| item | tema | categoria · realismo | dono |
|---|---|---|---|
| y01 | cervo com galhada | animal · realista | bom |
| y02 | javali farejando | animal · realista | bom |
| y03 | gato deitado | animal · realista | bom |
| y04 | baú de tesouro aberto | prop · estilizado | **excelente** |
| y05 | mesa de alquimista | prop · realista | bom |
| y06 | muro de pedra com hera (tile) | tile · realista | bom |
| y07 | cavaleira com estandarte | personagem · realista | bom |
| y08 | goblin ladino | npc_monstro · chibi | razoável |
| y09 | golem de cristal | npc_monstro · estilizado | bom |
| y10 | explosão arcana | efeito · estilizado | **excelente** |
| y11 | ícones de UI | ui · chibi | bom |
| y12 | cabana na floresta (cena) | cenario · realista | **excelente** |

- **11/12 aprovados**, nota média 2,17: a maior até aqui.
- **Animais realistas: 3/3 bons**, contra 0/4 no lote de seres vivos (raposa, lobo, cavalo e urso, todos razoáveis). A
  única diferença de processo foi a frase sobre anatomia no brief. É evidência a favor das regras 85–91 da proposta.
- **Modelo de gosto** (treinado com os 66 votos antigos): ρ −0,13 (p = 0,68). O sinal positivo do lote de seres vivos
  (+0,55/+0,68) **não se confirmou**. P(`limpo`): ρ +0,11. Com quase tudo "bom", a variância do voto foi pequena, o que
  limita qualquer correlação.
