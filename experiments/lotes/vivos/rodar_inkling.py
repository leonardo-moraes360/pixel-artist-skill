"""Lado inkling do lote de seres vivos: para cada brief, o inkling escreve `gen_xNN.py` (numpy + px_lib), que gera o PNG
(e o sheet de 4 quadros nos animados). O laço de delegar.py roda o gerador e o verificar.py e devolve o erro até passar.

Uso (da raiz do repositório): python3 -I experiments/lotes/vivos/rodar_inkling.py [--so x01,x02] [--paralelo 3]
Saída: geracoes/lote_vivos/inkling/xNN/ (fora do git). O inkling não vê imagens: a referência vai descrita em texto.
"""
import os, sys, json, shutil, argparse, subprocess
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SKILL = os.path.expanduser('~/.claude/plugins/cache/pixel-artist-skill/pixel-artist/0.12.0/skills/pixel-artist/SKILL.md')
PXLIB = os.path.join(RAIZ, 'geracoes/lote_refs/r05/px_lib.py')
EXEMPLO = os.path.join(RAIZ, 'geracoes/lote_refs/r05/gen_r05.py')
PY = os.path.join(RAIZ, 'pixely/.venv/bin/python')

def descreve_ref(path):
    a = np.array(Image.open(path).convert('RGBA')); m = a[..., 3] > 0
    cols, cnt = np.unique(a[m][:, :3], axis=0, return_counts=True)
    o = np.argsort(-cnt)[:16]
    L = (cols * [0.299, 0.587, 0.114]).sum(1)
    borda = m & ~np.pad(m, 1)[2:, 1:-1] | m & ~np.pad(m, 1)[:-2, 1:-1] | m & ~np.pad(m, 1)[1:-1, 2:] | m & ~np.pad(m, 1)[1:-1, :-2]
    bc, bn = np.unique(a[borda][:, :3], axis=0, return_counts=True)
    escura = float((bc[np.argsort(-bn)[:1]] * [0.299, 0.587, 0.114]).sum()) if len(bc) else 0
    return (f'{a.shape[1]}x{a.shape[0]} px, {len(cols)} cores; cores mais usadas (hex, da mais frequente): '
            + ', '.join('#%02x%02x%02x' % tuple(cols[i]) for i in o)
            + f'; cor mais comum na borda da silhueta: luminância {escura:.0f}/255 ' + ('(contorno escuro)' if escura < 60 else '(contorno colorido/seletivo)'))

TAREFA = """Escreva `{gen}`: um gerador Python (numpy + `px_lib`, mesma API do exemplo gen_r05.py) que DESENHA um asset ORIGINAL de
pixel art seguindo a skill pixel-artist 0.12.0 (SKILL.md no contexto). Construção por sólidos e massas, luz única do alto à
esquerda, rampas por material ordenadas por luminância, contorno conforme o realismo, sombra em volume (sem pillow
shading), sem pixels isolados soltos, alfa binário.

Asset: {tema}.
Parâmetros: categoria={categoria} · realismo={realismo} · resolução={resolucao} · tipo={tipo} · animação={animacao}.
Referência de estilo (só paleta, luz, contorno e textura; nunca composição nem pixels): {ref_desc}.

Entrega técnica (o teste confere):
- O script roda da própria pasta (`cd` nela) e grava `{item}.png` com ALTURA exata de {altura} px e largura <= 1,6× a altura,
  RGBA com alfa 0 ou 255, cobertura opaca >= 12%, no máximo {teto} cores.
{anim}- Importe `px_lib` da mesma pasta (já está lá). Não leia arquivos externos além dele. Sem dependências novas.
- Declare no docstring do topo as suposições e as regras da skill aplicadas.
"""
ANIM = """- Animado: grave também `{item}_sheet.png` com 4 quadros lado a lado (largura 4×W, altura H); quadro 0 idêntico ao
  `{item}.png`; entre quadros vizinhos mudam entre 0,3% e 35% dos pixels (idle: respiração de 1 px, piscar, cauda ou
  tecido; pivô nos pés fixo).
"""
TETO = {'chibi': 16, 'estilizado': 24, 'realista': 48, 'hiper-realista': 256}

def um(b):
    import re
    pasta = os.path.join(RAIZ, 'geracoes/lote_vivos/inkling', b['item']); os.makedirs(pasta, exist_ok=True)
    shutil.copy(PXLIB, pasta)
    ref = os.path.join(RAIZ, 'datasets/v4/images', b['ref_id'] + '.png'); shutil.copy(ref, os.path.join(pasta, 'ref.png'))
    animado = not b['animacao'].startswith('sem')
    altura = int(re.search(r'(\d+)\s*px', b['resolucao']).group(1))
    tarefa = TAREFA.format(gen='gen_%s.py' % b['item'], altura=altura, teto=TETO[b['realismo']], ref_desc=descreve_ref(ref),
                           anim=ANIM.format(item=b['item']) if animado else '', **b)
    tp = os.path.join(pasta, 'tarefa.md'); open(tp, 'w').write(tarefa)
    gen = os.path.join(pasta, 'gen_%s.py' % b['item'])
    teste = (f'cd {pasta} && {PY} -I gen_{b["item"]}.py && {PY} -I {RAIZ}/experiments/lotes/vivos/verificar.py {pasta} {b["item"]} '
             f'"{b["resolucao"]}" {b["realismo"]} {int(animado)}')
    r = subprocess.run([sys.executable, '-I', os.path.join(RAIZ, 'experiments/agentes/inkling_dev/delegar.py'), '--tarefa', tp, '--saida', gen,
                        '--contexto', SKILL, PXLIB, EXEMPLO, '--teste', teste, '--max', '6', '--esforco', 'medium',
                        '--log', os.path.join(pasta, 'log.jsonl')], cwd=RAIZ, capture_output=True, text=True)
    linha = (r.stdout.strip().splitlines() or ['{}'])[-1]
    return b['item'], linha

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('--so', default=''); ap.add_argument('--paralelo', type=int, default=3)
    a = ap.parse_args()
    bs = json.load(open(os.path.join(RAIZ, 'experiments/lotes/vivos/briefs.json')))
    if a.so: bs = [b for b in bs if b['item'] in a.so.split(',')]
    with ThreadPoolExecutor(a.paralelo) as ex:
        for item, linha in ex.map(um, bs): print(item, linha[:400], flush=True)
