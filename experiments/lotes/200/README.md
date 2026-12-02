# Lote 200: skill 0.12.0 (Claude) em voto cego

200 briefs (`briefs.json`, `a001`–`a200`) para medir a skill pixel-artist **0.12.0** em
escala, com temas diversificados e referência de estilo sorteada do teste do dataset v4
(mesma categoria e resolução, `pixel_estrito=1`). Refs únicas por item.

## Distribuição por bloco

| Bloco | n | `categoria` no brief |
|---|---:|---|
| Animais | 35 | animal |
| Antropomórfico | 20 | antropomorfico |
| Itens | 40 | prop (37) + ui (3) |
| Tiles | 35 | tile (30) + cenario (5) |
| Humanos | 25 | personagem |
| Monstros | 20 | npc_monstro |
| Elfos | 6 | personagem |
| Anões | 6 | personagem |
| Fadas | 5 | personagem (4) + antropomorfico (1) |
| Orcs | 4 | npc_monstro |
| Goblins | 4 | npc_monstro |
| **Total** | **200** | |

| Realismo | n | Resolução | n |
|---|---:|---|---:|
| realista | 70 | baixa (32 px) | 70 |
| estilizado | 60 | média (48 px) | 60 |
| chibi | 40 | alta (64 px) | 50 |
| hiper-realista | 30 | alta (96 px) | 20 |

36 com idle de 4 quadros (~18%); 164 estáticos. Sem bloqueios de ref no metadata
(todas as refs com categoria+resolução exactas e `ref_id` únicos).

## Produção

- **Skill:** pixel-artist 0.12.0.
- **Origem:** só Claude (`origem` = `claude:aNNN`). Sem inkling neste lote.
- **Paralelo:** 20 workers × 10 itens (`workers.json`), até 3 passadas por item, com
  `verificar.py` (altura, alfa binário, cobertura, teto de cores pelo realismo, 4 quadros).
- Artefatos em `geracoes/lote_200/claude/aNNN/` (fora do git): `gen_*.py`, PNG, sheet se
  animado, ampliação e `NOTAS.md`.

## Voto cego

Os 200 itens entraram no voto cego (`experiments/gosto/`, lote `lote_200`) em ordem aleatória,
com a referência ao lado. A `descricao` leva só tema · realismo · resolução (+ ` · 4 quadros`
se animado); a origem não aparece na página.

**Status (2026-11-30):** postado, **esperando os votos do dono** em http://127.0.0.1:8765/.

Classificadores já votaram às cegas (não leem o voto do dono):
- `classificador:w96_gosto` — modelo de gosto congelado (`modelo_w96.npz`): 122× razoável, 78× bom.
- `classificador:w96` — higiene pixely (quartil de P(`limpo`), controle): 58× ruim, 101× razoável,
  41× bom.
- `modelo_w96_banco.npz` ainda não existia; `classificador:w96_gosto98` não rodou.

Concordância com o dono sai em `/resultados` depois dos votos.
