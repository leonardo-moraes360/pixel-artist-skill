"""Seleção gulosa de mudanças com o critério dos dois verificadores (skill §8.4 e §10).
Uma mudança só entra se: média por região cai (>= 0,1), P(real) do discriminador >= atual - 0,002, e no pixely v0.3
'limpo' não cai mais de 10% e flat/pillow/bandas/chuvisco não sobem mais de 10% (tolerância absoluta de 0,01).
Uso: python3 -I greedy.py base.json candidatos.json saida.json ref_nativa.png ref_mat.npy disc.json [disc2.json]
candidatos.json = {"nome": [[["chave", "subchave", ...], valor], ...], ...}  (valor null apaga a chave)
"""
import sys, os, json, copy, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))

def apply(p, edits):
    p = copy.deepcopy(p)
    for path, val in edits:
        d = p
        for k in path[:-1]: d = d.setdefault(k, {})
        if val is None: d.pop(path[-1], None)
        else: d[path[-1]] = val
    return p

def evaluate(p, ref, rmat, discs, tmp, name):
    f = os.path.join(tmp, name + '.json'); json.dump(p, open(f, 'w'))   # cotas sempre medidas na geometria atual (regra 48b)
    subprocess.run([sys.executable, '-I', os.path.join(HERE, 'ruivo.py'), 'medir-cotas', f, ref, rmat, f], check=True)
    r = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'rodada.py'), f, os.path.join(tmp, name + '.png'), ref, rmat] + discs,
                       capture_output=True, text=True, check=True)
    j = json.loads(r.stdout.strip().splitlines()[-1])
    if TEXTURA: j['hist'] = round(hist_dist(os.path.join(tmp, name + '.png'), ref, TEXTURA), 3)
    return json.load(open(f)), j

TEXTURA = None   # caixa (x0,y0,x1,y1): mudança só de textura (skill §8.3: a métrica por pixel não a enxerga)

def hist_dist(png, ref, box):
    import numpy as np
    from PIL import Image
    def h(p):
        a = np.array(Image.open(p).convert('RGBA'))[box[1]:box[3], box[0]:box[2]]; al = a[..., 3] > 0
        L = a[..., :3][al] @ np.array([0.299, 0.587, 0.114]); return np.histogram(L, bins=12, range=(0, 256))[0] / max(al.sum(), 1)
    return float(np.abs(h(png) - h(ref)).sum())

def ok(new, cur):
    if TEXTURA:   # textura: média por região não piora (> 0,1) e o histograma local de valor chega mais perto da ref
        if new['media'] > cur['media'] + 0.1 or new['hist'] >= cur['hist'] - 0.005: return False
    elif new['media'] > cur['media'] - 0.1: return False
    pn, pc = list(new['P_real'].values())[0], list(cur['P_real'].values())[0]
    if pn < pc - 0.002: return False
    a, b = new['pixely'], cur['pixely']
    if a['limpo'] < b['limpo'] * 0.9: return False
    return all(a[k] <= max(b[k] * 1.1, b[k] + 0.01) for k in ('flat', 'pillow', 'bandas', 'chuvisco'))

def short(j):
    px = j['pixely']
    return f"hist {j.get('hist')} media {j['media']} {j['regioes']} P {list(j['P_real'].values())} limpo {px['limpo']} pillow {px['pillow']} flat {px['flat']} bandas {px['bandas']} chuv {px['chuvisco']}"

def main():
    global TEXTURA
    args = sys.argv[1:]
    if '--textura' in args:
        i = args.index('--textura'); TEXTURA = tuple(map(int, args[i + 1].split(','))); del args[i:i + 2]
    base, cands, out, ref, rmat = args[:5]; discs = args[5:]
    cur_p = json.load(open(base)); cands = json.load(open(cands))
    tmp = tempfile.mkdtemp(dir=os.environ.get('TMPDIR'))
    cur_p, cur = evaluate(cur_p, ref, rmat, discs, tmp, 'base'); print('base', short(cur), flush=True)
    log = {'base': cur, 'aceitas': [], 'rejeitadas': {}}
    remaining = dict(cands)
    while remaining:
        results = {}
        for n, e in remaining.items():
            p, j = evaluate(apply(cur_p, e), ref, rmat, discs, tmp, n); results[n] = (p, j)
            print('  ', n, ('OK ' if ok(j, cur) else 'nao'), short(j), flush=True)
        good = [n for n, (p, j) in results.items() if ok(j, cur)]
        if not good:
            for n, (p, j) in results.items(): log['rejeitadas'][n] = j
            break
        best = min(good, key=lambda n: results[n][1]['media'])
        cur_p, cur = results[best]; log['aceitas'].append([best, cur]); print('ACEITA', best, short(cur), flush=True)
        del remaining[best]
    json.dump(cur_p, open(out, 'w'), ensure_ascii=False, indent=1)
    json.dump(log, open(out.replace('.json', '_greedy_log.json'), 'w'), ensure_ascii=False)

if __name__ == '__main__':
    main()
