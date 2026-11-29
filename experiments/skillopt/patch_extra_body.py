"""Patch local no SkillOpt (commit 6836eb2): o backend openai_compatible descarta reasoning_effort. Este patch faz a
variável OPENAI_COMPATIBLE_EXTRA_BODY (JSON; ou TARGET_/OPTIMIZER_OPENAI_COMPATIBLE_EXTRA_BODY por papel) ir como
`extra_body` da requisição. Sem isso o inkling gasta todos os tokens raciocinando e devolve resposta vazia.
Uso: python3 patch_extra_body.py <SkillOpt>/skillopt/model/openai_compatible_backend.py   (idempotente)"""
import sys

p = sys.argv[1]
s = open(p).read()
if 'OPENAI_COMPATIBLE_EXTRA_BODY' in s:
    print('patch já aplicado'); sys.exit(0)
alvo = '    if timeout is not None:\n        kwargs["timeout"] = timeout\n\n    last_err'
assert s.count(alvo) == 1, 'ponto do patch não encontrado (versão do SkillOpt diferente?)'
novo = ('    if timeout is not None:\n        kwargs["timeout"] = timeout\n'
        '    _extra = os.environ.get(f"{role.upper()}_OPENAI_COMPATIBLE_EXTRA_BODY") or os.environ.get("OPENAI_COMPATIBLE_EXTRA_BODY")\n'
        '    if _extra:\n        import json as _json\n        kwargs["extra_body"] = _json.loads(_extra)\n\n    last_err')
open(p, 'w').write(s.replace(alvo, novo))
print('patch aplicado')
