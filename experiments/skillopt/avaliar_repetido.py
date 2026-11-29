"""Avalia skills no mesmo split várias vezes, para separar efeito da skill do ruído da geração.
Uso (no venv do SkillOpt, com .env.skillopt carregado):
  python avaliar_repetido.py <split: train|val|test> <repeticoes> <saida.json> nome=skill.md [nome=skill.md ...]
"""
import json, sys, statistics
from pathlib import Path

import skillopt.model as M
from skillopt.model.openai_compatible_backend import configure_openai_compatible
from skillopt.envs.pixelart.rollout import run_batch

split, reps, saida = sys.argv[1], int(sys.argv[2]), sys.argv[3]
skills = dict(a.split('=', 1) for a in sys.argv[4:])
M.set_backend('openai_compatible'); M.set_target_backend('openai_compatible')
configure_openai_compatible(model='/models/Inkling-2-Mini', target_model='/models/Inkling-2-Mini')
itens = json.loads((Path(__file__).parent / 'dados' / split / 'tarefas.json').read_text())
res = {}
for nome, caminho in skills.items():
    texto = Path(caminho).read_text()
    res[nome] = []
    for r in range(reps):
        out = Path(saida).with_suffix('') / f'{nome}_r{r}'
        rs = run_batch(items=itens, skill_content=texto, out_root=str(out), workers=3)
        res[nome].append({x['id']: x['soft'] for x in rs})
        print(nome, r, round(statistics.mean(x['soft'] for x in rs), 3), flush=True)
resumo = {}
for nome, rodadas in res.items():
    medias = [statistics.mean(d.values()) for d in rodadas]
    falhas = [sum(1 for v in d.values() if v == 0.0) for d in rodadas]
    resumo[nome] = {'medias': [round(m, 3) for m in medias], 'media': round(statistics.mean(medias), 3),
                    'desvio': round(statistics.stdev(medias), 3) if len(medias) > 1 else None,
                    'scripts_que_falharam': falhas,
                    'por_tarefa': {k: round(statistics.mean(d[k] for d in rodadas), 3) for k in rodadas[0]}}
json.dump({'split': split, 'repeticoes': reps, 'resumo': resumo, 'bruto': res}, open(saida, 'w'), indent=1, ensure_ascii=False)
print(json.dumps({k: {kk: v[kk] for kk in ('medias', 'media', 'desvio', 'scripts_que_falharam')} for k, v in resumo.items()}, ensure_ascii=False))
