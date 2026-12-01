# Datasheet: pixely dataset v6 (detalhado)

## Motivação
Base de pixel art com mais detalhe (altura ≥32/48, paletas mais ricas) para o gerador e o crítico do pixely.
Coleta bruta em `~/Downloads/pixel-art-training/`; build: `python3 -I build_v6.py`.

## Composição

**127.455 itens** em **11.187 grupos**. Split por grupo 90/5/5:
treino 115.792 · validação 5.575 · teste 6.088.

| bloco | meta | no v6 | nota |
|---|---|---|---|
| A multi-dir detalhe alto (personagens) | 1.500 | **689** | critério `pares_v5.py`: 2+ dirs, h≥48; frames 8.875 |
| B personagens avulsos (alto+médio) | 15.000 | **100.066** | meta de volume ok; Wesnoth ainda dominante |
| C cenários (alto+médio) | 5.000 | **3.514** | abaixo da meta |
| D props (alto+médio) | 5.000 | **5.833** | meta ok |

### Detalhe
| detalhe | itens |
|---|---|
| alto | 54.705 |
| medio | 72.756 |
| baixo | 0 |

### Sintético
**0 itens.** W08 ficou só na coleta bruta; reentrada depende de aprovação do pipeline pelo dono
(ver `FONTES_V6.md`).

### Vista
Preenchida a partir de `dir` no `extra` quando existe. Vazia em vista única / sem direção
(documentado; não inventada). Contagens em `summary.json` → chave `vista`.

### Fontes (top)
wesnoth_addons · lpc_v3 · oga · stendhal · wesnoth · contentdb · cdda_v3 · opengfx · mana_* ·
v6_raw_extra · crawl · Solarus subset · Liberated Pixel Cup · Commons (`v6_*`).

## Coleta e build
1. Workers W01–W10 em `~/Downloads/pixel-art-training/` (política v5 + anti-IA pré-2023).
2. `build_v6.py` (revisão pós-PR #45):
   - importa v5 `detalhe≥medio`; seed de hashes com v5 `baixo` (dedup contra v1–v5);
   - ingere W05 / W04 multi-dir / W02 sheets (Eliza+Universal) / W06 mana / W01 Solarus sem
     trillium·frp·sample-quest / W07 commons;
   - rejeita sintético, `Other (Free/Open)`, folhas/atlas/texto/fragmentos, `detalhe=baixo`;
   - `pixel_estrito`, dedup SHA1+dHash, `vista` de `dir`, split 90/5/5 por grupo.
3. `atribuicoes.py data_v6` · amostra `amostras/detalhe_alto_200.png`.

## Limitações
- Bloco A estilo-alvo ainda abaixo de 1.500 (sem sintético nesta revisão).
- Cenários detalhados (C) abaixo de 5.000.
- Grande fração Wesnoth/ContentDB; o sampler pode precisar de peso por fonte.
- ContentDB bruto W03 e boa parte das sheets LPC ainda não fatiados no build.
- Hedgewars e packs 3D-render continuam fora / sob revisão visual.

## Licenças
Ver `ATRIBUICOES.md` e colunas `licenca`, `autoria`, `url`, `permissao`.
Nenhum `Other (Free/Open)`; autoria preenchida nos itens Commons/GPL desta revisão.
