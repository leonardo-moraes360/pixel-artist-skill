# Lote de seres vivos: Claude × inkling com a mesma skill, em voto cego

Pontos fracos do lote de 36: animal e antropomórfico (2/12 aprovados), retrato (0/2) e idle (2/8). Este lote tem 12
briefs (`briefs.json`): 6 animais, 3 antropomórficos, 2 retratos e 2 personagens, 7 deles com idle de 4 quadros.
A referência de estilo de cada um foi sorteada do teste do dataset v4, na mesma categoria e resolução.

Cada brief foi desenhado **duas vezes**, com a skill pixel-artist 0.12.0 e a mesma entrega técnica (`verificar.py`:
altura, alfa binário, cobertura, teto de cores pelo realismo, 4 quadros com mudança de 0,3% a 35%):
- **Claude**: 4 subagentes com 3 itens cada, até 3 passadas. Eles **veem** a referência e o próprio resultado ampliado.
- **inkling** (Inkling-2-Mini local): `rodar_inkling.py`, laço de `experiments/agentes/inkling_dev/delegar.py` com até 6 voltas.
  Ele **não vê imagens**: a referência vai como texto (paleta, tamanho, cor do contorno) e o retorno é só o do
  verificador. Rodou um item por vez, com a GPU limitada a 400 W: 3 pedidos simultâneos levaram a placa ao teto de
  energia. Os 12 passaram no verificador em 2 a 5 voltas (4 a 12 min por item).

Os 24 itens entraram no voto cego (`experiments/avaliacao/gosto/`, lote `lote_vivos`) em ordem aleatória, com a referência ao
lado. A origem fica gravada no campo `origem` (`claude:xNN` ou `inkling:xNN`) e não aparece na página. Votaram às cegas
`classificador:w96` (quartil de P(`limpo`)) e `classificador:w96_gosto` (modelo de gosto, que não viu esses itens).

Arquivos (geradores, PNGs, sheets, ampliações, `NOTAS.md` dos subagentes e `log.jsonl` do inkling) em
`geracoes/lote_vivos/{claude,inkling}/xNN/`, fora do git.

## Resultado (votos do dono, 2026-11-30)

| item | tema | categoria · realismo | Claude | inkling |
|---|---|---|---|---|
| x01 | raposa-vermelha (idle) | animal · realista | razoável | ruim |
| x02 | coruja-das-neves (idle) | animal · estilizado | bom | razoável |
| x03 | lobo uivando | animal · realista | razoável | razoável |
| x04 | sapo guerreiro (idle) | antropomórfico · chibi | **excelente** | razoável |
| x05 | gato mago (idle) | antropomórfico · estilizado | **excelente** | razoável |
| x06 | homem-lagarto mercador | antropomórfico · realista | bom | bom |
| x07 | retrato de anã ferreira | retrato · realista | bom | ruim |
| x08 | retrato de elfo idoso | retrato · estilizado | bom | ruim |
| x09 | cavalo de tração (idle) | animal · realista | razoável | razoável |
| x10 | menina com cesta (idle) | personagem · chibi | **excelente** | razoável |
| x11 | caçador com arco (idle) | personagem · realista | bom | razoável |
| x12 | urso-pardo em pé | animal · hiper-realista | razoável | razoável |

- **Claude × inkling:** nota média 1,92 × 0,83 (0 = ruim, 3 = excelente). Claude ficou acima em 8 pares, empatou em 4
  e nunca abaixo (Wilcoxon p = 0,008). Aprovados (bom ou mais): 8/12 × 1/12. Com a mesma skill, o modelo pesa: o
  inkling serve para escrever ferramentas, não para desenhar.
- **Skill 0.12 nos pontos fracos do lote de 36** (só Claude): animal + antropomórfico 4/8 aprovados (antes 2/12),
  retrato 2/2 (antes 0/2), idle 5/7 (antes 2/8). Os setups são diferentes, então a comparação é indicativa.
- **Ainda fraco: animal realista.** Raposa, lobo, cavalo e urso ficaram todos em "razoável". Os subagentes apontaram o
  mesmo: massas fundidas, corpo em "tubo sobre colunas", quadril e patas humanos. Estilizado e chibi deram excelente.
- **Classificadores** (ρ de Spearman com o voto do dono):
  - P(`limpo`) do pixely v0.4: −0,32 nos 24 itens e −0,71 nos 12 do Claude (p = 0,01). Arte rica parece "menos limpa",
    como no lote de 36. Use só como guarda de higiene.
  - Modelo de gosto (treinado só com os 66 votos antigos; nunca viu esses itens): +0,35 nos 24, +0,55 no Claude
    (p = 0,065) e +0,68 no inkling (p = 0,016). É o primeiro sinal positivo fora da amostra, mas com 6 testes e n = 12
    por grupo pode ser acaso. A confirmar no próximo lote.
