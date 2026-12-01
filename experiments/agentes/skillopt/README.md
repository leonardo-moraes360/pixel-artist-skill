# SkillOpt com modelo local: benchmark `pixelart`

Otimização da skill `pixel-artist` com o [SkillOpt](https://github.com/microsoft/SkillOpt) (commit `6836eb2`), usando
um LLM local servido por sglang (Inkling-2-Mini, `http://127.0.0.1:30000/v1`) nos dois papéis: alvo (executa a skill) e
otimizador (propõe edições). O SkillOpt só aceita uma edição se ela melhorar a nota de validação; a skill **não** é alterada
automaticamente — as edições viram proposta em `docs/propostas/`.

## Como funciona

1. Cada tarefa (`dados/{train,val,test}/tarefas.json`, 20/20/20, com 3–5 de cada tipo por split) é um pedido de pixel art:
   sprite, animal, antropomórfico, prop, tile ou cena (inclui o pedido do cavaleiro).
2. O alvo recebe a skill como system prompt e responde com a linha de parâmetros + um script Python que salva `saida.png`.
3. O script roda **isolado** (`bwrap`: sem rede, só a pasta de trabalho e o Python visíveis, 90 s, 4 GB). Se quebrar, o
   alvo recebe as últimas linhas do erro do Python e devolve o script inteiro corrigido, como no uso real
   (`PIXELART_CORRECOES`, padrão 1); cada correção usada multiplica a nota por `PIXELART_PENALIDADE_CORRECAO` (0,9).
4. `pixelart/pontuar.py` dá a nota (0..1) com:

| componente | peso | o que mede |
|---|---|---|
| `pixel_art` | 2,5 | pixely v0.2: 1 − P(reamostrado) — a imagem parece pixel art (sem borrão, reamostragem, AA difuso) |
| `formato` | 2,0 | tamanho na faixa da tarefa, alfa binário, escala nativa, nº de cores |
| `atmosfera` | 2,0 | só cena: contraste do fundo entre 0,3× e 0,5× o da frente e detalhe entre 0,25× e 0,5× (piso e teto, como na skill 0.5.0) |
| `transicao` | 1,5 | só cena: maior salto de detalhe entre 12 faixas horizontais vizinhas ≤ 0,6 em log2 (nota cai até 0 em 1,5) |
| `riqueza` | 1,5 | tons suficientes para volume; nenhuma cor cobrindo > 45% |
| `pixely` | 1,5 | só sprite: P(limpo) do crítico (em cena opaca ele sai da distribuição) |
| `fundo` | 1,0 | sprite transparente com silhueta 10–90%; cena/tile opaco |
| `limpeza` | 1,0 | pixels isolados e cantos em L |
| `parametros` | 0,5 | a resposta trouxe a linha de parâmetros resolvidos |

O pixely como juiz de "parece pixel art" foi testado em cenas: original 0,01 de P(reamostrado), bilinear 0,68–0,85,
desfoque 0,96–0,97; JPEG fica parcial (0,29–0,42) e redução bicúbica quase não é detectada (0,09–0,23).

## Rodar

```bash
git clone https://github.com/microsoft/SkillOpt ../../../SkillOpt && git -C ../../../SkillOpt checkout 6836eb2
(cd ../../../SkillOpt && uv venv --python 3.12 .venv && VIRTUAL_ENV=.venv uv pip install -e .)
./instalar.sh                      # liga o benchmark, aplica patch_extra_body.py, gera config e .env.skillopt
cd ../../../SkillOpt && source ../pixel-artist-skill/experiments/agentes/skillopt/.env.skillopt
.venv/bin/python scripts/train.py --config configs/pixelart/default.yaml --backend openai_compatible \
  --optimizer_model /models/Inkling-2-Mini --target_model /models/Inkling-2-Mini --out_root outputs/pixelart_rN
.venv/bin/python ../pixel-artist-skill/experiments/agentes/skillopt/avaliar_repetido.py test 3 outputs/rep.json \
  original=../pixel-artist-skill/experiments/agentes/skillopt/skill_inicial.md otimizada=outputs/pixelart_rN/best_skill.md
```

Requisitos: `bwrap` e `prlimit` no sistema; o venv do pixely (`pixely/.venv`) com numpy, scipy, Pillow e torch.

## Problemas encontrados e correções

- **Contexto estourado na reflexão** (60 mil tokens contra 65 mil do modelo): a skill entrava duas vezes por item.
  A conversa salva não leva mais a skill, a resposta é cortada em 6 mil caracteres e o minibatch é 2.
- **Respostas vazias** (metade da validação): o modelo gastava os 24 mil tokens raciocinando. O backend
  `openai_compatible` do SkillOpt não repassa `reasoning_effort`; `patch_extra_body.py` repassa
  `OPENAI_COMPATIBLE_EXTRA_BODY` (alvo `low`, otimizador `medium`).
- **Gate padrão fraco para 8 tarefas**: métrica binária e atualização lenta aceita sem validação. Configurado
  `gate_metric: soft` e `slow_update_gate_with_selection: true`.

## Resultado da rodada r4 (`resultados_r4/`)

- Treino: 4 passos, 2 aceitos (validação 0,645 → 0,660), 2 rejeitados; 25 min; ~1,5 milhão de tokens; 140 chamadas.
- **Ruído:** a mesma skill reavaliada na validação deu 0,660 e 0,724. O gate aceita ganhos menores que isso.
- **Teste, 3 repetições por skill** (`avaliacao_repetida_teste.json`):

| skill | médias | média ± desvio | scripts quebrados (de 24) | nota quando o script roda |
|---|---|---|---|---|
| original | 0,500 / 0,541 / 0,606 | 0,549 ± 0,054 | 7 | 0,775 |
| otimizada | 0,585 / 0,752 / 0,734 | 0,690 ± 0,092 | 4 | 0,828 |

Evidência moderada (diferença ≈ 2,3× o erro com n = 3). Comparação visual: `resultados_r4/teste_original_x_otimizada.png`.
A skill otimizada está em `skill_otimizada_r4.md`; a revisão das edições está em
`docs/propostas/2026-11-29-skillopt-inkling.md`.

## Ruído e correção (`resultados_v03/`)

Antes do ajuste, ~30% dos scripts quebravam e cada quebra valia 0: a mesma skill variava até 0,2 entre repetições, e o ganho
da r4 não se repetiu numa segunda medição (0,690 → 0,485 com a mesma skill; `v020_v030_r4_teste_antes_da_correcao.json`).
Com a rodada de correção e 20 tarefas por split (`v020_x_v030_teste.json`, 3 repetições):

| skill | médias | média ± desvio | sem imagem após correção (de 20) | correções usadas |
|---|---|---|---|---|
| 0.2.0 | 0,741 / 0,737 / 0,760 | 0,746 ± 0,012 | 1 / 1 / 1 | 4 / 7 / 4 |
| 0.3.0 | 0,793 / 0,751 / 0,755 | 0,766 ± 0,023 | 0 / 1 / 2 | 9 / 6 / 7 |

- O desvio entre repetições caiu de 0,05–0,22 para 0,01–0,02: o benchmark agora separa ganhos de ~0,05.
- 0.3.0 × 0.2.0: +0,020 pareado por tarefa (vence em 13 de 20), não significativo (t = 0,58). Por componente, as regras da
  0.3.0 fizeram o que miravam: fundo certo 0,70 → 0,93, formato 0,78 → 0,86, perspectiva atmosférica 0,26 → 0,34.
- Por tipo, a 0.3.0 perde em tile (0,93 → 0,85) e animal (0,56 → 0,51).

## Resultado da rodada r5 (`resultados_r5/`): sem ganho

Ponto de partida: skill 0.5.0, com o benchmark já pontuando piso do fundo e transição entre planos. Treino: 6 passos, 3
aceitos e 3 rejeitados; 50 min; ~4,9 milhões de tokens; 341 chamadas. Validação 0,744 → 0,868 e teste (uma rodada)
0,759 → 0,804. A skill está em `skill_otimizada_r5.md`.

**Teste, 3 repetições por skill** (`resultados_r5/avaliacao_repetida_teste.json`):

| skill | médias | média ± desvio | sem imagem após correção (de 20) | nota quando gera |
|---|---|---|---|---|
| 0.5.0 | 0,632 / 0,799 / 0,732 | 0,721 ± 0,084 | 4 / 0 / 2 | 0,801 |
| otimizada r5 | 0,706 / 0,713 / 0,702 | 0,707 ± 0,005 | 2 / 3 / 3 | 0,816 |

- Pareado por tarefa: −0,014; a otimizada vence em 9 de 20 (t = −0,54). Os ganhos de validação e teste da rodada foram
  ruído aceito pelo gate.
- O desvio da 0.5.0 voltou a 0,08 por causa de scripts que quebram mesmo após a correção (cada um vale 0). Quando a imagem
  sai, as duas skills dão quase a mesma nota.
- As edições não viraram proposta. Uma delas (mínimo de 16 cores por sprite) contraria as paletas retrô de 4–8 cores da
  skill; as regras numéricas de cor e contorno vieram da própria nota.
- Próximo passo, se houver r6: reduzir a falha de script do modelo-alvo (mais de uma rodada de correção, ou exemplos de
  script que funcionam no prompt) antes de otimizar a skill; com 2–4 falhas por rodada, o ruído é maior que os ganhos.

## Limitações

- A nota mede higiene de pixel art, "parece pixel art" (pixely) e perspectiva atmosférica; não mede gosto (ver os votos do
  cavaleiro em `experiments/cavaleiro/`) nem diversidade (`experiments/cavaleiro/diversidade.py` mede, fora do benchmark).
- O otimizador aprende os critérios da nota: regras numéricas que aparecem na skill otimizada vieram da própria nota.
- O "limpo" do pixely nos sprites fica em 0,20–0,25 e não separa versões da skill.
