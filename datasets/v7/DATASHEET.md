# Datasheet: pixely dataset v7 (baseline sem IA)

**Último dataset do pixely sem nenhuma imagem gerada por IA e sem sintético.** A partir do v8 a diretriz muda e
passa a aceitar pixel art e pseudo pixel art sintéticas geradas por IA, sempre marcadas
([docs/propostas/2026-12-03-sintetico-ia.md](../../docs/propostas/2026-12-03-sintetico-ia.md)).

## Motivação
O v6 mais todos os personagens multi-direção com licença aberta e arte anterior a 2023 que a prospecção de
2026-12-03 achou com acesso automático. É a base de comparação para os modelos treinados com dados de IA.

## Composição
**165.429 itens**: os 164.892 do v6, com os mesmos ids e splits, mais 537 novos. O split dos grupos novos sai do hash
do nome do grupo (90/5/5). Treino 149.905, validação 7.682, teste 7.842.

| | v6 | v7 |
|---|---:|---:|
| bloco A (chaves h ≥ 48 com 2+ direções) | 1.266 | 1.292 |
| meta sem compostos LPC | 681 | 707 |

As fontes novas (Hero of Allacrost, Valyria Tear e os add-ons do Wesnoth com upload anterior a 2023) e os critérios
estão em [FONTES_V7.md](FONTES_V7.md). O resto da composição, a coleta e as limitações são as do v6
([../v6/DATASHEET.md](../v6/DATASHEET.md)).

## Licenças
Cada item mantém a licença da fonte (`licenca`, `autoria` e `url` em `metadata.csv`; atribuições em
`ATRIBUICOES.md`). `treino/scripts/checar_licencas.py datasets/v7`: 165.429 itens, 0 fora da regra. Nenhum NC ou ND,
nada gerado por IA, nenhum sintético.
