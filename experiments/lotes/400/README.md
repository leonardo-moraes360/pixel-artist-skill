# Lote 400: cobertura × qualidade × ref × treino/teste

200 briefs (`c001`–`c200`) + 20 repetições cegas para treinar/testar o modelo de
gosto do dono. Skill alvo: pixel-artist 0.12.0.

## Status

**Concluído e encerrado em 2026-12-07** (decisão do dono; ver [2026-12-07-decisoes-pendencias-secundarias.md](../../../docs/notas/2026-12-07-decisoes-pendencias-secundarias.md)).
Os 220 itens foram integralmente votados pelo dono em 2026-12-01 (`lote_400` 160 + `lote_400_teste` 40 + `lote_400_repeticao` 20; banco em `experiments/avaliacao/gosto/dados/votos.db` com 830/830 votos e 0 pendentes).

## Matriz de cobertura (categoria × realismo)

| categoria | chibi | estilizado | realista | hiper-realista | total |
|---|---:|---:|---:|---:|---:|
| personagem | 5 | 5 | 5 | 5 | 20 |
| npc_monstro | 5 | 5 | 5 | 5 | 20 |
| animal | 5 | 5 | 5 | 5 | 20 |
| antropomorfico | 5 | 5 | 5 | 5 | 20 |
| retrato | 2 | 3 | 8 | 7 | 20 |
| prop | 5 | 5 | 5 | 5 | 20 |
| tile | 5 | 5 | 5 | 5 | 20 |
| efeito | 7 | 8 | 3 | 2 | 20 |
| ui | 8 | 8 | 3 | 1 | 20 |
| cenario | 2 | 3 | 8 | 7 | 20 |

Nenhuma categoria >15% (todas 20/200 = 10%).

## Contagens

| eixo | distribuição |
|---|---|
| categoria | 20× cada |
| realismo | chibi 49, estilizado 52, realista 52, hiper-realista 47 |
| resolução | alta (64 px): 54, alta (96 px): 51, baixa (32 px): 56, média (48 px): 39 |
| animação | 60 idle 4 quadros (30%), 140 estáticos |
| com_ref | 100 com referência (50%), 100 sem |
| qualidade | completo 140 (70%), rascunho 60 (30%) |
| split | treino 160, teste 40 (4 por categoria) |

## Lotes na UI

| lote | conteúdo | postado |
|---|---|---:|
| `lote_400` | 160 treino (`claude-completo:` / `claude-rascunho:`) | 160 |
| `lote_400_teste` | 40 teste (mesma regra de origem) | 40 |
| `lote_400_repeticao` | 20 já votados (origem `repeticao:<id>`) | 20 |

Postagem: 220 itens numa ordem só embaralhada. `descricao` = tema · realismo ·
resolução [· 4 quadros]; origem nunca na descrição. Referência: path do dataset se
`com_ref`, senão `None`.

## Produção

- Completo → `geracoes/lote_400/claude-completo/<item>/`
- Rascunho → `geracoes/lote_400/claude-rascunho/<item>/`
- Repetições copiadas → `geracoes/lote_400/repeticao/<id_original>/`
- Completude verificada: 200/200 PNGs (+ sheets animados)

## Classificadores (cegos; só nos 220 deste lote)

| votante | n | média | distribuição |
|---|---:|---:|---|
| `classificador:w96_gosto` | 220 | 1,40 | razoável 133 · bom 87 |
| `classificador:w96_gosto98` | 220 | 1,00 | razoável 220 |
| `classificador:w96` | 220 | 0,88 | ruim 63 · razoável 120 · bom 37 |

## Resultados apurados (fechamento em 2026-12-07)

### Votos do dono (`220/220`)

| lote | n | média | `nota ≥ 2` | distribuição (`0 / 1 / 2 / 3`) |
|---|---:|---:|---:|---|
| `lote_400` (treino) | 160 | 1,24 | 35,0% (56) | `50 / 54 / 23 / 33` |
| `lote_400_teste` (teste) | 40 | 1,07 | 32,5% (13) | `17 / 10 / 6 / 7` |
| `lote_400_repeticao` (cega) | 20 | 1,80 | 65,0% (13) | `3 / 4 / 7 / 6` |

Nos 200 itens novos (`lote_400` + `lote_400_teste`):

- **Qualidade:** `claude-completo` (n=140) média **1,37** (`40,0%` ≥ 2) vs. `claude-rascunho` (n=60) média **0,83** (`21,7%` ≥ 2) — o voto cego separa claramente produção completa de rascunho.
- **Referência:** `com_ref` (n=100) média **1,15** (`34,0%` ≥ 2) vs. `sem_ref` (n=100) média **1,27** (`35,0%` ≥ 2).
- **Realismo:** `estilizado` 1,37 (n=52) · `chibi` 1,31 (n=49) · `realista` 1,23 (n=52) · `hiper-realista` 0,91 (n=47).
- **Categoria (n=20 cada):** `ui` **2,25** (80%) · `efeito` **2,20** (65%) · `tile` **2,10** (70%) · `prop` 1,15 (30%) · `antropomorfico` 0,95 (20%) · `cenario` 0,85 (25%) · `personagem` 0,80 (10%) · `animal` 0,70 (25%) · `retrato` 0,60 (10%) · `npc_monstro` 0,50 (10%).

### Teto de consistência humana (`lote_400_repeticao`, n=20)

- **Concordância exata:** 50,0% (10/20)
- **Dentro de ±1 nível:** **100,0%** (20/20)
- **Binário (`nota ≥ 2`):** **85,0%** (17/20)
- **Kappa ponderado quadrático:** **0,792** · **Spearman:** **0,844**

### Concordância dos classificadores vs. dono

| classificador | conjunto | métrica |
|---|---|---|
| `classificador:w96` (P(`limpo`)) | 220 itens | exata 26,8% · ±1 67,7% · kappa **−0,174** · Spearman **−0,211** (inverso ao gosto) |
| `classificador:w96_gosto` | 220 itens | exata 27,3% · ±1 76,8% · kappa 0,055 · Spearman 0,080 |
| `classificador:w96_gosto98` | 220 itens | deu "razoável" para todos (kappa 0,000) |
| **DINOv2-small** (PCA 16, treino pré-400 = 610) | `lote_400` (160) / `lote_400_teste` (40) | AUC **0,767** (ρ +0,409) / AUC **0,695** (ρ +0,382) |
| **DINOv2-small** (PCA 16, treino 770 c/ `lote_400`) | `lote_400_teste` (40) | AUC **0,732** (ρ +0,390) |
| **DINOv2-small** (PCA 64, LOGO 810 únicos) | `lote_400` / `lote_400_teste` | AUC **0,782** / **0,772** (ponderada geral **0,741**) |

JSON completo em [resultado_810_dino.json](../../avaliacao/gosto/resultado_810_dino.json).

## Arquivos

- `briefs.json` — 200 briefs
- `workers.json` — partilha de produção
- `repeticao.json` — 20 repetições (notas só no manifesto)
