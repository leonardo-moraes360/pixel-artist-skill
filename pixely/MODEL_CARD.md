# Model card — pixely v0.2 (largura 64, profundidade 4)

## Uso pretendido
Verificador local de estilo, categoria e modo para a skill `pixel-artist`: pontuar sprites gerados (por exemplo, no loop
gerador × discriminador) e apontar o tipo de defeito. **Não** é gerador de imagens.

## Arquitetura
CNN de 4 blocos (conv3×3+BN+ReLU ×2, max-pool entre blocos; campo receptivo ~61 px), pooling global, dropout 0,3 e três
cabeças lineares (crítico, categoria, modo). 2.332.692 parâmetros. Entrada RGBA normalizada (transparente = 0).
- **Crítico:** sprite inteiro em escala **nativa** num canvas 64×64 (sem reamostrar); sprites maiores viram recortes 64×64
  (na inferência, janelas com passo 32 e média). No v0.1 era um recorte 32×32.
- **Categoria e modo:** sprite encaixado em 64×64 por fator inteiro.
- Checkpoint **por cabeça**: `runs/v02/best_critic.pt` (época 48) e `runs/v02/best_cat.pt` (época 37; inclui a cabeça
  de modo). Categorias, modos e configuração ficam gravados no checkpoint.

## Dados
Dataset pixely v2: 15.838 sprites com licença aberta, 2.855 grupos; split por grupo: treino 11.111, validação 2.510,
teste 2.217. 10 categorias (as 8 do v1 + `animal` e `antropomorfico`) e 3 modos. Ver `data_v2/DATASHEET.md`.

## Treino
AdamW (lr 2e-3, wd 5e-4), cosseno com warmup, label smoothing 0,05, pesos de classe na categoria e no modo, modo com
peso 0,3 na perda, gradient clipping 2,0, lote 128, até 60 épocas × 16.384 amostras geradas, early stopping por cabeça
(paciência 10). RTX 5090 (bf16), 28 workers gerando corrupções na CPU; ~3–5 min por run.

## Resultados (teste, avaliado uma vez)

| Tarefa | Acurácia | Macro-F1 | v0.1 no mesmo teste |
|---|---|---|---|
| Crítico (7 classes) | **0.858** | **0.853** | 0.439 / 0.426 |
| Categoria (10 classes) | **0.742** | **0.785** | 0.483 / 0.633 (só 8 classes) |
| Modo (3 classes, rótulo fraco) | 0.931 | 0.786 | — |

F1 por classe — crítico: limpo 0.69 | **flat 0.78** | **pillow 0.86** | **bandas 0.79** | chuvisco 0.87 | contorno_preto 0.99 | reamostrado 0.98
(v0.1 no teste do v2: flat 0.22 | pillow 0.36 | bandas 0.48). Meta do v2 (F1 ≥ 0,5 em flat, pillow e bandas): **atingida**.

F1 por classe — categoria: personagem 0.75 | npc_monstro 0.59 | prop 0.76 | tile 0.92 | efeito 0.80 | ui 0.79 | retrato 0.77 | cenario 0.88 | **animal 0.71** | **antropomorfico 0.89**.

F1 por classe — modo: chibi 0.94 | realista 0.96 | hiper_realista 0.46.

O v0.1 foi avaliado no teste do v2 com `eval_test.py --v01`: grupos do v1 mantêm o split do v1, então não há vazamento.
As categorias novas ficam de fora da conta do v0.1.

**Validação × teste na categoria:** acurácia 0.633 na validação e 0.742 no teste. Os splits são por grupo, e a
validação ficou com grupos mais difíceis (mais `animal`/`npc_monstro` ambíguos dos add-ons). Trate a diferença como
variância de split: a estimativa honesta da categoria está entre esses dois números.

## Seleção (validação)

Exploração da entrada do crítico (dataset v2 antes das fontes extras, 8.109 sprites, largura 32, 60 épocas × 8.192):

| entrada do crítico | crítico val | categoria val | observação |
|---|---|---|---|
| recorte 32×32 (v0.1) | 0.642 | 0.676 | |
| inteiro 64, prof. 3 | 0.790 | 0.752 | |
| inteiro 64, prof. 4 | 0.796 | 0.766 | |
| inteiro 128, prof. 4 | 0.419 | 0.531 | instável: melhor época 5 do crítico; descartado |
| inteiro 128, prof. 4, tile+cenario juntos | 0.185 | 0.407 | idem; a junção não foi avaliada numa config estável |

Regularização da categoria (inteiro 64, prof. 3): dropout 0,5 → val 0.743; + wd 2e-3 e smoothing 0,1 → 0.743 (contra 0.752
sem): **não ajudou**. Um terceiro run (wd 5e-3) falhou porque o dataset estava sendo reconstruído; não foi repetido.

Varredura final no v2 completo (inteiro 64, 60 épocas × 16.384, paciência 10):

| run | parâmetros | treino | crítico treino / val | categoria treino / val | modo val (baseline) | diagnóstico |
|---|---|---|---|---|---|---|
| w16 | 73.748 | 11.111 | 0.82 / 0.78 | 0.83 / 0.56 | 0.83 (0.79) | crítico ok (gap 0.04); categoria overfitting (0.28) |
| w32 | 290.324 | 11.111 | 0.87 / 0.81 | 0.87 / 0.62 | 0.86 | crítico gap 0.06; categoria overfitting (0.25) |
| w64 | 1.152.020 | 11.111 | 0.85 / 0.82 | 0.85 / 0.57 | 0.86 | crítico ok (0.03); categoria overfitting (0.29) |
| **w64 prof. 4** | 2.332.692 | 11.111 | 0.90 / **0.85** | 1.00 / **0.63** | 0.90 | crítico gap 0.06; categoria overfitting (0.37) |
| w96 | 2.585.108 | 11.111 | 0.87 / 0.83 | 0.96 / 0.64 | 0.86 | crítico ok (0.04); categoria overfitting (0.32) |
| w64, 25% dos grupos | 1.152.020 | 2.321 | 0.88 / 0.81 | 1.00 / 0.60 | 0.86 | |
| w64, 50% dos grupos | 1.152.020 | 5.793 | 0.87 / 0.82 | 0.90 / 0.57 | 0.87 | |

## Diagnóstico
- **Crítico: resolvido o gargalo do v0.1.** Ver o sprite inteiro em escala nativa levou a validação de 0.64 (recorte 32)
  para 0.79–0.85. O gap treino−val é pequeno (0.03–0.06) e a curva de aprendizado está plana (25% → 100% dos dados: 0.81 →
  0.82): mais capacidade/profundidade ajuda mais que mais dados.
- **Categoria: overfitting forte e quase insensível a dados.** Gap 0.25–0.37; 25% → 100% dos dados não melhorou a validação.
  O limite parece ser a **definição das classes**, não a quantidade: na validação, 38% de `animal` vai para `npc_monstro`
  e 20–26% de `antropomorfico` vai para `personagem`/`npc_monstro` (criaturas animalescas de jogos de fantasia ficam na
  fronteira). Regularização clássica não ajudou.
- **Modo:** a acurácia (0.90 val) fica perto do baseline majoritário (0.79) porque `realista` é 78% dos dados; o macro-F1
  (0.80 val) mostra que chibi × realista é aprendido. `hiper_realista` (F1 0.46 no teste) não é confiável: rótulo fraco,
  quase só unidades montadas do Wesnoth.

## Limitações
- Corrupções sintéticas aproximam os defeitos reais; `limpo` ainda é a classe mais fraca do crítico (F1 0.69): o modelo
  às vezes acusa defeito em sprite limpo.
- Sprites maiores que 64 px são avaliados por janelas; defeitos de forma em escala maior que a janela podem passar.
- 63% do dataset é Wesnoth: estilo 3/4 de hexágono domina. Estilo chibi de alta resolução (como a raposa) continua raro.
- Pesos em JSON (`pixely_weights.json`, 102 MB) não estão versionados; gere com `train.py` ou publique como asset de Release.

## Próximos passos
1. Categoria: revisar a fronteira `animal` × `npc_monstro` e `antropomorfico` × `personagem` (critério escrito + revisão
   por grupo), em vez de mais dados ou regularização.
2. `hiper_realista`: rotular por item com critério da skill, ou retirar o eixo até haver dados.
3. Crítico: testar profundidade 4 com largura 96 e canvas 128 com LR menor (o 128 divergiu com lr 2e-3).
4. Usar o v0.2 como segundo verificador da raposa (pendências da v12).

---

## Histórico: v0.1 (largura 32, profundidade 3, dataset v1)
Teste do v1: crítico 0.464 (macro-F1 0.439), categoria 0.787 (0.780). Pesos em `runs/w32/best.pt`. Diagnóstico da época:
crítico em underfitting por ver só recortes 32×32; categoria em overfitting (gap 0.14–0.17).
