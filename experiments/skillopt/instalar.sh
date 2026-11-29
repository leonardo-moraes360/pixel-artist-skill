#!/usr/bin/env bash
# Liga o benchmark pixelart a um clone do SkillOpt e gera a configuração.
# Uso: ./instalar.sh [caminho_do_SkillOpt] [base_url] [modelo]
#   padrão: ../../../SkillOpt (clone no commit 6836eb2), http://127.0.0.1:30000/v1, /models/Inkling-2-Mini
set -euo pipefail
AQUI="$(cd "$(dirname "$0")" && pwd)"
SO="$(cd "${1:-$AQUI/../../../SkillOpt}" && pwd)"
URL="${2:-http://127.0.0.1:30000/v1}"
MODELO="${3:-/models/Inkling-2-Mini}"
REPO="$(cd "$AQUI/../.." && pwd)"

ln -sfn "$AQUI/pixelart" "$SO/skillopt/envs/pixelart"
for f in scripts/train.py scripts/eval_only.py; do
  if ! grep -q 'envs.pixelart.adapter' "$SO/$f"; then
    python3 - "$SO/$f" <<'EOF'
import sys
p = sys.argv[1]; s = open(p).read()
import re
m = re.search(r'def _register_builtins\(\) -> None:\n(    """.*?"""\n)?', s, re.S)
assert m, 'ponto de registro não encontrado'
alvo = m.group(0)
s = s.replace(alvo, alvo + '    try:\n        from skillopt.envs.pixelart.adapter import PixelArtAdapter\n        _ENV_REGISTRY["pixelart"] = PixelArtAdapter\n    except ImportError:\n        pass\n')
open(p, 'w').write(s)
EOF
  fi
done

python3 "$AQUI/patch_extra_body.py" "$SO/skillopt/model/openai_compatible_backend.py"

mkdir -p "$SO/configs/pixelart"
cp "$REPO/plugins/pixel-artist/skills/pixel-artist/SKILL.md" "$AQUI/skill_inicial.md"
cat > "$SO/configs/pixelart/default.yaml" <<EOF
_base_: ../_base_/default.yaml

model:
  optimizer_backend: openai_compatible
  target_backend: openai_compatible
  optimizer: $MODELO
  target: $MODELO
  reasoning_effort: medium

train:
  num_epochs: 2
  batch_size: 7
  accumulation: 1
  seed: 42

gradient:
  minibatch_size: 2
  merge_batch_size: 2
  analyst_workers: 2

optimizer:
  learning_rate: 3
  min_learning_rate: 1
  use_slow_update: true
  slow_update_gate_with_selection: true   # a atualização lenta também passa pela validação
  slow_update_samples: 4
  longitudinal_traj_char_budget: 24000
  use_meta_skill: false

evaluation:
  use_gate: true
  gate_metric: soft          # nota contínua 0..1 (8 tarefas de validação: a binária é áspera demais)
  eval_test: true

env:
  name: pixelart
  skill_init: $AQUI/skill_inicial.md
  split_mode: split_dir
  split_dir: $AQUI/dados
  workers: 4
  analyst_workers: 2
  max_completion_tokens: 24000
  exec_timeout: 900
  limit: 0
EOF

cat > "$AQUI/.env.skillopt" <<EOF
export OPENAI_COMPATIBLE_BASE_URL=$URL
export OPENAI_COMPATIBLE_API_KEY=local
export OPENAI_COMPATIBLE_MAX_TOKENS=24000
export OPENAI_COMPATIBLE_TIMEOUT_SECONDS=900
export TARGET_OPENAI_COMPATIBLE_EXTRA_BODY='{"reasoning_effort": "low"}'
export OPTIMIZER_OPENAI_COMPATIBLE_EXTRA_BODY='{"reasoning_effort": "medium"}'
EOF
echo "ok: benchmark ligado em $SO; config em configs/pixelart/default.yaml; variáveis em $AQUI/.env.skillopt"
