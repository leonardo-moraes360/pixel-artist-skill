"""Rollout do benchmark pixelart: o modelo-alvo recebe a skill como system prompt e um pedido de pixel art, responde com
a linha de parâmetros e um script Python; o script roda isolado (bubblewrap: sem rede, só a pasta de trabalho e o
Python visíveis, tempo e memória limitados) e a imagem recebe nota de `pontuar.py`.

Variáveis de ambiente:
  PIXELART_PY        Python com numpy/scipy/Pillow para rodar o script gerado (padrão: venv do pixely)
  PIXELART_SCORE_PY  Python que roda pontuar.py (precisa de torch para o pixely; padrão: o mesmo)
  PIXELART_TIMEOUT   segundos para o script gerado (padrão 90)
  PIXELART_CORRECOES rodadas de correção quando o script quebra: o modelo recebe o erro do Python e devolve o script
                     inteiro corrigido, como no uso real (padrão 1; 0 = nota só da primeira tentativa)
  PIXELART_PENALIDADE_CORRECAO fator aplicado à nota por correção usada (padrão 0,9: robustez ainda conta, mas a nota
                     passa a medir principalmente a arte)
"""
from __future__ import annotations

import json, os, re, subprocess, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from skillopt.model import chat_target_messages
from skillopt.envs.task_output import confined_task_output_dir

AQUI = Path(__file__).resolve().parent
REPO = AQUI.parents[2]
PY = os.environ.get('PIXELART_PY', str(REPO / 'pixely' / '.venv' / 'bin' / 'python'))
SCORE_PY = os.environ.get('PIXELART_SCORE_PY', PY)
TIMEOUT = int(os.environ.get('PIXELART_TIMEOUT', '90'))
UV_PY = Path.home() / '.local' / 'share' / 'uv' / 'python'
LIMITE_RESPOSTA = int(os.environ.get('PIXELART_LIMITE_RESPOSTA', '6000'))   # caracteres da resposta mantidos para a reflexão
CORRECOES = int(os.environ.get('PIXELART_CORRECOES', '1'))
PENALIDADE = float(os.environ.get('PIXELART_PENALIDADE_CORRECAO', '0.9'))
PESO_PARAMETROS = 0.5   # mesmo peso de pontuar.PESOS['parametros']

REGRAS = """

---
Regras deste ambiente (avaliação automática):
1. Antes do código, escreva a linha de parâmetros resolvidos (modo=… · detalhe=… · res=… · tipo=… · paleta=…).
2. Depois, escreva UM único bloco ```python autocontido que desenhe a arte e salve `saida.png` no diretório atual,
   na resolução nativa (sem ampliar), usando só numpy e Pillow.
3. O script roda sem rede, sem acesso a arquivos externos e com limite de {t} s. Não peça confirmação: decida e declare
   as suposições."""

def _codigo(texto: str) -> str | None:
    blocos = re.findall(r"```(?:python|py)?\s*\n(.*?)```", texto or '', re.S)
    return max(blocos, key=len) if blocos else None

def _tem_parametros(texto: str) -> bool:
    fora = re.sub(r"```.*?```", '', texto or '', flags=re.S)
    return bool(re.search(r"modo\s*=", fora) and re.search(r"detalhe\s*=", fora))

def _executar(codigo: str, pasta: Path) -> tuple[bool, str]:
    pasta.mkdir(parents=True, exist_ok=True)
    (pasta / 'saida.png').unlink(missing_ok=True)
    (pasta / 'gerar.py').write_text(codigo, encoding='utf-8')
    venv = Path(PY).parents[1]
    cmd = ['prlimit', '--as=4294967296', '--',
           'bwrap', '--ro-bind', '/usr', '/usr', '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
           '--symlink', 'usr/bin', '/bin', '--ro-bind', str(venv), str(venv), '--ro-bind', str(UV_PY), str(UV_PY),
           '--bind', str(pasta), '/work', '--chdir', '/work', '--proc', '/proc', '--dev', '/dev', '--tmpfs', '/tmp',
           '--unshare-all', '--die-with-parent', '--new-session', PY, '-I', 'gerar.py']
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
    except subprocess.TimeoutExpired:
        return False, f'script passou de {TIMEOUT} s'
    if not (pasta / 'saida.png').exists():
        err = (p.stderr or p.stdout or '').strip().splitlines()
        return False, 'script não gerou saida.png' + (':\n' + '\n'.join(err[-25:])[-2500:] if err else ' (sem mensagem de erro)')
    return True, ''

def _pontuar(png: Path, tarefa: dict, pasta: Path) -> dict:
    tj = pasta / 'tarefa.json'; tj.write_text(json.dumps(tarefa, ensure_ascii=False), encoding='utf-8')
    env = dict(os.environ, PIXELY_CPU='1')
    p = subprocess.run([SCORE_PY, '-I', '-W', 'ignore', str(AQUI / 'pontuar.py'), str(png), str(tj)],
                       capture_output=True, text=True, timeout=300, env=env)
    if p.returncode != 0:
        return {'comp': {}, 'pesos': {}, 'falhas': ['erro na avaliação: ' + (p.stderr.strip().splitlines() or [''])[-1][:200]]}
    return json.loads(p.stdout)

def _cortar(t: str) -> str:
    t = t or ''
    return t if len(t) <= LIMITE_RESPOSTA else t[:LIMITE_RESPOSTA] + f'\n[... {len(t) - LIMITE_RESPOSTA} caracteres cortados]'

def _rollout_one(item: dict, skill: str, out_root: Path, max_tokens: int) -> dict:
    user = item['pedido'] + REGRAS.format(t=TIMEOUT)
    pasta = Path(confined_task_output_dir(str(out_root), str(item['id']), map_unsafe=True))   # <out_root>/predictions/<id>
    pasta.mkdir(parents=True, exist_ok=True)
    msgs = [{'role': 'system', 'content': skill}, {'role': 'user', 'content': user}]
    conversa = [{'role': 'user', 'content': user}]      # a skill não entra na conversa salva (o otimizador já a recebe)
    respostas, erros_exec, ok, codigo = [], [], False, None
    for tentativa in range(CORRECOES + 1):
        resposta, _ = chat_target_messages(msgs, max_completion_tokens=max_tokens)
        resposta = resposta if isinstance(resposta, str) else str(resposta or '')
        respostas.append(resposta); conversa.append({'role': 'assistant', 'content': _cortar(resposta)})
        codigo = _codigo(resposta)
        if codigo is None:
            erro = 'resposta sem bloco de código Python'
        else:
            ok, erro = _executar(codigo, pasta / 'exec')
        if ok: break
        erros_exec.append(erro.splitlines()[0] if erro else '')
        if tentativa < CORRECOES:
            pedido_corr = (f'O script falhou ao rodar no ambiente isolado:\n{erro}\n\nCorrija e responda de novo com a linha de '
                           'parâmetros e o script INTEIRO corrigido num único bloco ```python.')
            msgs += [{'role': 'assistant', 'content': resposta}, {'role': 'user', 'content': pedido_corr}]
            conversa.append({'role': 'user', 'content': pedido_corr})
    params = _tem_parametros(respostas[0]) or _tem_parametros(respostas[-1])
    correcoes = len(respostas) - 1
    falhas, comp = [], {}
    if not params: falhas.append('faltou a linha de parâmetros resolvidos antes do código')
    if correcoes: falhas.append(f'o script precisou de {correcoes} correção(ões): ' + ' | '.join(erros_exec)[:300])
    if ok:
        av = _pontuar(pasta / 'exec' / 'saida.png', item['restricoes'], pasta)
        comp = {k: v for k, v in av.get('comp', {}).items() if isinstance(v, float)}
        falhas += av.get('falhas', [])
        comp['parametros'] = 1.0 if params else 0.0
        pesos = dict(av.get('pesos', {})); pesos['parametros'] = PESO_PARAMETROS
        soft = sum(comp[k] * pesos[k] for k in comp) / sum(pesos[k] for k in comp) * (PENALIDADE ** correcoes)
    else:
        falhas.append('nenhuma tentativa gerou saida.png')
        soft = 0.0
    soft = round(float(soft), 4)
    hard = int(soft >= 0.75)
    avaliacao = (f"Avaliação automática: nota {soft:.2f} (aprovado se ≥ 0,75). Componentes: "
                 + ', '.join(f'{k}={v:.2f}' for k, v in comp.items()) + '. Falhas: ' + ('; '.join(falhas) or 'nenhuma') + '.')
    conversa.append({'role': 'user', 'content': avaliacao})
    (pasta / 'conversation.json').write_text(json.dumps(conversa, ensure_ascii=False, indent=1), encoding='utf-8')
    return {'id': str(item['id']), 'hard': hard, 'soft': soft, 'predicted_answer': respostas[-1][-4000:],
            'task_description': item['pedido'], 'question': item['pedido'], 'task_type': item.get('task_type', 'pixelart'),
            'fail_reason': '; '.join(falhas), 'componentes': comp, 'correcoes': correcoes, 'gerou': ok,
            'target_user_prompt': user, 'n_turns': len(respostas)}

def run_batch(*, items: list[dict], skill_content: str, out_root: str, workers: int = 2,
              max_completion_tokens: int = 24000) -> list[dict]:
    out = Path(out_root); out.mkdir(parents=True, exist_ok=True)
    def um(it):
        try:
            return _rollout_one(it, skill_content, out, max_completion_tokens)
        except Exception as e:  # falha de chamada ao modelo: nota 0, registrada
            return {'id': str(it['id']), 'hard': 0, 'soft': 0.0, 'fail_reason': f'erro no rollout: {type(e).__name__}: {e}'[:400],
                    'task_description': it['pedido'], 'question': it['pedido'], 'task_type': it.get('task_type', 'pixelart')}
    with ThreadPoolExecutor(max_workers=max(1, workers)) as ex:
        res = list(ex.map(um, items))
    (out / 'rollouts.json').write_text(json.dumps(res, ensure_ascii=False, indent=1), encoding='utf-8')
    return res
