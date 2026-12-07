# Decisões sobre pendências secundárias (2026-12-07)

Triagem e encerramento pelo dono das quatro pendências secundárias acumuladas do ciclo `v6`–`v8` e da pesquisa de animação.

## Resumo das decisões

| item | arquivo principal | decisão (2026-12-07) |
|---|---|---|
| 1. `experiments/lotes/400` (220 itens) | [experiments/lotes/400/README.md](../../experiments/lotes/400/README.md) | **Aprovado e fechado** (os 220 votos já estavam no banco local; apuração concluída em [resultado_810_dino.json](../../experiments/avaliacao/gosto/resultado_810_dino.json)) |
| 2. Pedidos de permissão do `v6` | [datasets/v6/PEDIDOS_PERMISSAO.md](../../datasets/v6/PEDIDOS_PERMISSAO.md) | **Descartado e fechado** (nenhuma mensagem enviada; mantido só como registro histórico) |
| 3. Modelo de gosto DINOv2 | [experiments/avaliacao/gosto/README.md](../../experiments/avaliacao/gosto/README.md) | **Mantido como opcional fora do binário `pixely`** (uso local em Python, sem embutir no Go) |
| 4. Plano em 3 camadas do Paprika | [2026-12-06-como-funciona-animacao-pixel-art-guia-paprika.md](2026-12-06-como-funciona-animacao-pixel-art-guia-paprika.md) | **Encerrado / pausado por hora** (arquivado como referência técnica para eventual retomada futura) |

---

## 1. `experiments/lotes/400` — aprovado e fechado

- Verificação em `experiments/avaliacao/gosto/dados/votos.db` confirmou que os **220 itens** (`lote_400` 160, `lote_400_teste` 40, `lote_400_repeticao` 20) já haviam sido votados integralmente pelo dono em 2026-12-01 (**830/830** votos no banco, 0 pendentes).
- **Teto de consistência humana (`lote_400_repeticao`, n=20):** exata **50,0%** (10/20), ±1 nível **100,0%** (20/20), binária (`nota ≥ 2`) **85,0%** (17/20), kappa ponderado **0,792** e Spearman **0,844**.
- **Sinal dos 200 itens novos:** `claude-completo` (n=140) média **1,37** (40,0% ≥ 2) contra `claude-rascunho` (n=60) média **0,83** (21,7% ≥ 2). P(`limpo`) (`classificador:w96`) seguiu inverso ao gosto (Spearman **−0,211**, kappa **−0,174**).
- **DINOv2-small nos 810 itens únicos (sem repetição):** LOGO PCA 16 com AUC ponderada **0,740** (`lote_400` 0,775, `lote_400_teste` 0,732); LOGO PCA 64 com AUC média **0,695** e ponderada **0,741** (`lote_400` **0,782**, `lote_400_teste` **0,772**). Em holdout estrito (treino nos 610 votos pré-400), atingiu AUC **0,767** (`lote_400`) e **0,695** (`lote_400_teste`), subindo para **0,732** (`ρ = +0,390`) ao incluir `lote_400` no treino.

## 2. `datasets/v6/PEDIDOS_PERMISSAO.md` — descartado e fechado

- O rascunho de contato para packs comerciais/itch.io (Pipoya, ElvGames, CraftPix, LimeZu, Cup Nooble e Gumroad) nasceu para cobrir o déficit do Bloco A do `v6` ([DATASHEET.md](../../datasets/v6/DATASHEET.md)), antes da entrega de `v7s` (36.872 sprites 3D em 128 px com 8 direções e normal maps) e `v8_ia` (2.687 personagens em 96/128 px com OKLab) em [2026-12-05-complemento-datasets-v7-v7s-ia.md](2026-12-05-complemento-datasets-v7-v7s-ia.md).
- Decisão: descartar o envio e encerrar o rascunho no arquivo original.

## 3. Modelo de gosto DINOv2 — opcional, fora do binário `pixely`

- O `dinov2-small` ([dino.py](../../experiments/avaliacao/gosto/dino.py)) pesa **85 MB** em safetensors (~42 MB em FP16), quase dobrando o pacote de modelos embutidos do binário Go ([binario.md](../desenvolvimento/binario.md), hoje ~46 MB comprimidos para crítico + categoria + gerador).
- Como o classificador captura preferência pessoal do dono — não defeito técnico objetivo — e a regra 94 ([2026-11-30-revisor-pixely.md](../propostas/2026-11-30-revisor-pixely.md)) já o define apenas como sinal opcional de ordenação, permanece fora do binário `pixely`, disponível localmente em `experiments/avaliacao/gosto/` (com pesos atualizados nos 810 itens únicos em `modelo_810_dino.npz`, fora do git).

## 4. Plano em 3 camadas do Paprika — encerrado por hora

- O guia [2026-12-06-como-funciona-animacao-pixel-art-guia-paprika.md](2026-12-06-como-funciona-animacao-pixel-art-guia-paprika.md) fica **pausado/encerrado por hora** como referência arquivada.
- O foco ativo segue no próprio `pixely`, cujas ferramentas determinísticas de animação (enquadramento 1:1, quantização conjunta OKLab de spritesheet e auditoria temporal) já foram aplicadas nas Fases 1 e 2 de [2026-12-06-animacao-ciclos-completos-e-keyframes.md](../propostas/2026-12-06-animacao-ciclos-completos-e-keyframes.md).
