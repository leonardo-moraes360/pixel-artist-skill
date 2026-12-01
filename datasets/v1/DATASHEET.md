# Datasheet — dataset pixely v1

## Motivação
Dataset de sprites de pixel art para treinar o **pixely**, um modelo pequeno de visão computacional que apoia a skill `pixel-artist`:
(1) crítico de defeitos de estilo (flat, pillow shading, bandas largas, chuvisco, contorno preto, reamostragem) e
(2) classificação de categoria de asset. Criado porque features extraídas de uma única referência não generalizam.

## Composição
- **3045 sprites** (alvo mínimo: 200), 927 grupos de origem (folha/pasta).
- Fontes: {'crawl': 790, 'superpowers': 1729, 'lpc': 526}.
- Categorias da skill (personagem, NPC/monstro, prop, tile, efeito, UI, retrato, cenário) por regra de pasta; resolução pela altura (baixa ≤32, média ≤64, alta >64 px).

| categoria | treino | validação | teste | total |
|---|---|---|---|---|
| personagem | 604 | 131 | 124 | 859 |
| npc_monstro | 434 | 90 | 89 | 613 |
| prop | 335 | 75 | 65 | 475 |
| tile | 105 | 51 | 4 | 160 |
| efeito | 264 | 57 | 55 | 376 |
| ui | 70 | 17 | 13 | 100 |
| retrato | 28 | 6 | 5 | 39 |
| cenario | 298 | 62 | 63 | 423 |

| resolução | treino | validação | teste | total |
|---|---|---|---|---|
| baixa | 1165 | 275 | 184 | 1624 |
| media | 815 | 177 | 184 | 1176 |
| alta | 158 | 37 | 50 | 245 |

## Coleta e pré-processamento
1. Escala nativa: imagens ampliadas por fator inteiro (nearest) são reduzidas ao tamanho original (23 casos).
2. Alfa binarizado (≥128 opaco). Spritesheets fatiadas por componente conectado (8-conectividade) — até 6 quadros por folha.
3. Cenários grandes: recortes 64×64 com ≥6 cores (recortes lisos descartados).
4. LPC: personagens compostos (corpo, cabeça, pés, pernas, torso completo, cabelo) da animação `walk`; roupas e cabelo recoloridos (a fonte usa paleta neutra para recolor), 8 quadros por personagem (4 direções × parado/meio passo).
5. Filtros: 8–256 px por lado, ≥40 px opacos. Duplicatas exatas e quase-duplicatas (dHash) entre grupos removidas (250).
6. Limite por fonte/categoria para o Crawl não dominar (2185 descartados pelo limite).

## Splits
- Por **grupo** (todos os quadros de uma folha ficam no mesmo split), estratificado pela categoria dominante do grupo: ~70/15/15.
- Validação: escolha de hiperparâmetros e early stopping. Teste: avaliado uma única vez, no fim.

## Vieses e limitações conhecidos
- Estilos concentrados em 3 fontes; Crawl domina a resolução baixa e é visto de cima; LPC é 3/4 top-down com proporção semelhante.
- Resolução alta tem poucos itens (245); retrato e UI são pequenos.
- Rótulos de categoria por regra de pasta têm ruído (ex.: elementos de cenário da Superpowers que são props).
- Sem personagens no estilo chibi de alta resolução como a referência da raposa: o modelo vê esse estilo como fora da distribuição.

## Licenças
Ver `ATRIBUICOES.md` e as colunas `licenca`, `autoria`, `url` em `metadata.csv`. Itens LPC exigem atribuição e CC-BY-SA (share-alike).
