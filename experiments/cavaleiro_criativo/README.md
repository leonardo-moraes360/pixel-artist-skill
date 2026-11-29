# Experimento: cavaleiro com criatividade alta (skill 0.4.0)

Mesmo pedido do `experiments/cavaleiro/`, agora com `criatividade=alta`, executado 10 vezes em subagentes separados
(`roteiro.py --seed 101..110`). Cada pasta `gNN/` tem `roteiros.md` (os roteiros considerados e o detalhe narrativo),
`miniaturas.png`, `cena.png`, o gerador e `NOTAS.md` (roteiro escolhido, padrões quebrados, checks).

**Voto do dono:** aprovadas g01, g03 (vegetação), g04, g05 (vegetação), g09. Críticas ao conjunto: planos de trás simples
demais e sem continuidade; quebra entre planos sem transição; pose dos personagens sem ângulos e detalhes de posicionamento.
Registro em `skill-feedback.jsonl`.

| Arquivo | Conteúdo |
|---|---|
| `comparativo.png` | as 10 lado a lado |
| `perfil_planos.py` | detalhe por faixa horizontal, maior salto entre faixas e piso do fundo |
| `diversidade.json` | diversidade dos dois lotes (`experiments/cavaleiro/diversidade.py`) |

**O que mudou em relação ao lote anterior:** variedade de luz e clima e um detalhe narrativo diferente em cada cena;
diversidade de composição 0,97 → 1,14 e de paleta ΔE 15,1 → 18,0. **O que não mudou:** as 10 espelharam a composição antiga, e a
faixa do horizonte continua com detalhe 0,08–0,18 e saltos de até 1,7 (log2) entre faixas vizinhas. Proposta:
`docs/propostas/2026-11-29-planos-transicao-pose.md`.
