# Experimento: cavaleiro com a skill 0.5.0 (criatividade alta)

Mesmo pedido de `experiments/cavaleiro/` e `experiments/cavaleiro/criativo/`, executado 10 vezes em subagentes separados
com a skill 0.5.0 (continuidade entre planos, transição suave, pose; `roteiro.py --seed 201..210`). Cada pasta `gNN/` tem
`roteiros.md`, `miniaturas.png`, `cena.png`, o gerador, `NOTAS.md` e, quando salvo, `cena_ossos_x4.png` (check de pose).

**Voto do dono:** aprovadas g01, g03, g05, g06. "Melhorou bastante". Crítica ao conjunto: na maioria o castelo não se integra
ao morro onde está. Registro em `skill-feedback.jsonl`.

## Comparação com os lotes anteriores

| métrica | lote 1 (0.2.0) | criativo (0.4.0) | 0.5.0 |
|---|---|---|---|
| maior salto de detalhe entre faixas vizinhas (mediana, log2) | 1,22 | 1,06 | 0,56 |
| cenas com salto ≤ 0,6 | 0/10 | 0/10 | 10/10 |
| detalhe mínimo na faixa do horizonte (mediana) | 0,139 | 0,136 | 0,312 |
| piso do fundo (detalhe do meio ÷ frente, mediana) | 0,48 | 0,39 | 0,64 |
| diversidade de composição | 0,968 | 1,139 | 1,136 |
| diversidade de paleta (ΔE) | 15,1 | 18,0 | 17,8 |
| dispersão da massa escura (x) | 0,05 | 0,088 | 0,105 |

Perfil: `../cavaleiro_criativo/perfil_planos.py`; diversidade: `diversidade.json` (`../cavaleiro/diversidade.py`).
Cores por cena: 59–64.

**O que melhorou:** a quebra entre planos sumiu nas 10 cenas e o fundo ganhou detalhe (faixa do horizonte com o dobro de
detalhe). A diversidade se manteve no nível do lote criativo. Todas checaram a pose com o overlay de ossos.

**O que continua:** a maioria repete a árvore à direita (só a g06 a pôs à esquerda). `planos.py` só passa com a caixa do
fundo escolhida à mão; a faixa padrão reprova.

**Castelo e morro (crítica do dono):** o castelo é desenhado como silhueta à parte e colado no topo:
base reta pousada sobre a curva do morro, sem rocha aflorando nem muralha descendo a encosta, sem sombra do castelo no
morro, o caminho não chega ao portão e nada (árvores, casas) sobrepõe a base. Na g03 o castelo nem tem morro.
