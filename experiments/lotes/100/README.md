# Lote 100: skill 0.12.0 (Claude) em voto cego

100 briefs (`briefs.json`, `z001`–`z100`) para medir a skill pixel-artist **0.12.0** em escala, com
distribuição mista e referência de estilo sorteada do teste do dataset v4 (mesma categoria e
resolução, `pixel_estrito=1`).

| Categoria | n | Realismo | n | Resolução | n |
|---|---:|---|---:|---|---:|
| animal | 40 | realista | 42 | baixa (32 px) | 41 |
| prop | 15 | estilizado | 33 | média (48 px) | 30 |
| efeito | 10 | chibi | 19 | alta (64 px) | 22 |
| ui | 10 | hiper-realista | 6 | alta (96 px) | 7 |
| personagem | 7 | | | | |
| tile | 7 | | | | |
| npc_monstro | 6 | | | | |
| cenario | 3 | | | | |
| antropomorfico | 2 | | | | |

21 com idle de 4 quadros; 79 estáticos.

## Produção

- **Skill:** pixel-artist 0.12.0.
- **Origem:** só Claude (`origem` = `claude:zNNN`). Sem inkling neste lote.
- **Paralelo:** 10 workers × 10 itens (`workers.json`), até 3 passadas por item, com
  `verificar.py` (altura, alfa binário, cobertura, teto de cores pelo realismo, 4 quadros).
- Artefatos em `geracoes/lote_100/claude/zNNN/` (fora do git): `gen_*.py`, PNG, sheet se
  animado, ampliação e `NOTAS.md`.

## Voto cego

Os 100 itens entraram no voto cego (`experiments/gosto/`, lote `lote_100`) em ordem aleatória,
com a referência ao lado. A `descricao` leva só tema · realismo · resolução (+ ` · 4 quadros`
se animado); a origem não aparece na página.

**Status (2026-11-30):** postado, **esperando os votos do dono** em http://127.0.0.1:8765/.

Classificadores já votaram às cegas (não leem o voto do dono):
- `classificador:w96_gosto` — modelo de gosto congelado (`modelo_w96.npz`): 49× razoável, 51× bom.
- `classificador:w96` — higiene pixely (quartil de P(`limpo`), controle): 27× ruim, 58× razoável,
  15× bom.
- `modelo_w96_banco.npz` ainda não existia; `classificador:w96_gosto98` não rodou.

Concordância com o dono sai em `/resultados` depois dos votos.
