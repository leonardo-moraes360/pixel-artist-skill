# SkillOpt com modelo local: benchmark `pixelart`

Otimização da skill `pixel-artist` com o [SkillOpt](https://github.com/microsoft/SkillOpt) (commit `6836eb2`), usando
um LLM local servido por sglang (Inkling-2-Mini, `http://127.0.0.1:30000/v1`) nos dois papéis: alvo (executa a skill) e
otimizador (propõe edições). O SkillOpt só aceita uma edição se ela melhorar a nota de validação; a skill **não** é alterada
automaticamente — as edições viram proposta em `docs/propostas/`.

## Como funciona

1. Cada tarefa (`dados/{train,val,test}/tarefas.json`, 14/8/8) é um pedido de pixel art: sprite, animal, antropomórfico,
   prop, tile ou cena (inclui o pedido do cavaleiro).
2. O alvo recebe a skill como system prompt e responde com a linha de parâmetros + um script Python que salva `saida.png`.
3. O script roda **isolado** (`bwrap`: sem rede, só a pasta de trabalho e o Python visíveis, 90 s, 4 GB).
4. `pixelart/pontuar.py` dá a nota (0..1) com:

| componente | peso | o que mede |
|---|---|---|
| `pixel_art` | 2,5 | pixely v0.2: 1 − P(reamostrado) — a imagem parece pixel art (sem borrão, reamostragem, AA difuso) |
| `formato` | 2,0 | tamanho na faixa da tarefa, alfa binário, escala nativa, nº de cores |
| `atmosfera` | 2,0 | só cena: contraste e detalhe do fundo ≤ 0,5× os da frente |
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
cd ../../../SkillOpt && source ../pixel-artist-skill/experiments/skillopt/.env.skillopt
.venv/bin/python scripts/train.py --config configs/pixelart/default.yaml --backend openai_compatible \
  --optimizer_model /models/Inkling-2-Mini --target_model /models/Inkling-2-Mini --out_root outputs/pixelart_rN
.venv/bin/python ../pixel-artist-skill/experiments/skillopt/avaliar_repetido.py test 3 outputs/rep.json \
  original=../pixel-artist-skill/experiments/skillopt/skill_inicial.md otimizada=outputs/pixelart_rN/best_skill.md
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

## Limitações

- A nota mede higiene de pixel art, "parece pixel art" (pixely) e perspectiva atmosférica; não mede gosto (ver os votos do
  cavaleiro em `experiments/cavaleiro/`).
- O otimizador aprende os critérios da nota: regras numéricas que aparecem na skill otimizada vieram da própria nota.
- 8 tarefas por split: poucas para separar ganhos pequenos do ruído.
