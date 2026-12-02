# Lote 300: skill 0.12.0 (Claude) sem referência de estilo

200 briefs (`briefs.json`, `b001`–`b200`) para medir a skill pixel-artist **0.12.0**
**sem referência de estilo do dataset**. Mesmas categorias/blocos do `lote_200`, temas
distintos. Campos `ref_id` / `ref_licenca` / `ref_autoria` / `ref_fonte` vazios — workers
não abrem `pixely/data_v4/images/`.

## Status

**Produzido, postado e classificadores votaram.** Aguardando votos do dono em
http://127.0.0.1:8765/ (200 pendentes, só `lote_300`). Sem refs na UI (`ref=NULL`).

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

36 com idle de 4 quadros (~18%); 164 estáticos. Sem refs de dataset.

## Produção

- **Skill:** pixel-artist 0.12.0.
- **Origem:** só Claude (`origem` = `claude:bNNN`). Sem inkling neste lote.
- **Referência:** nenhuma (produção sem referência de estilo do dataset).
- **Paralelo:** 20 workers × 10 itens (`workers.json`), até 3 passadas por item, com
  `verificar.py`.
- Artefatos em `geracoes/lote_300/claude/bNNN/` (fora do git): `<item>.png` e, se
  animado, `<item>_sheet.png` (sheet usada no post).

## Voto cego

Os 200 itens entraram no `experiments/gosto/` (lote `lote_300`) em ordem aleatória,
com `referencia=None` (`banco.postar_item` aceita `ref_path=None`; a UI omite o painel
de referência quando `ref` é NULL). A `descricao` leva só tema · realismo · resolução
(+ ` · 4 quadros` se animado); a origem fica em `origem` e não aparece na página.

Classificadores (cegos; `modelo_w96_banco.npz` não existe → sem `w96_gosto98`):

| votante | n | média | distribuição |
|---|---:|---:|---|
| `classificador:w96_gosto` | 200 | 1,50 | razoável 101 · bom 99 |
| `classificador:w96` | 200 | 0,92 | ruim 60 · razoável 97 · bom 43 |

Aguardando os 200 votos do dono.
