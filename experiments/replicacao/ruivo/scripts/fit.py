"""Ajuste de geometria (skill §8.3, geometria antes de tom): move vértices dos polígonos das peças (±lim px do
ponto inicial) para maximizar o IoU por material entre o mapa de peças visível e o mapa de material da referência.
Só mexe em coordenadas de vértices; nenhum pixel da referência entra no sprite.
Uso: python3 -I fit.py params.json ref_mat.npy saida_params.json [--pecas a,b,...] [--lim 3] [--voltas 3]
"""
import sys, os, json, copy
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruivo, ficha

def label_map(P, masks=None):
    lab = np.full((ruivo.H, ruivo.W), -1)
    for i, p in enumerate(P['parts']): lab[(masks[i] if masks else ruivo.mask_of(p))] = i
    return lab

def obj(P, rmat, masks):
    lab = label_map(P, masks)
    gm = np.full(lab.shape, -1)
    for i, p in enumerate(P['parts']): gm[lab == i] = ficha.MATS.index(p['mat'])
    ra = rmat >= 0; ga = gm >= 0
    s = (ra & ga).sum() / max((ra | ga).sum(), 1)          # silhueta
    for k in range(7):
        a, b = rmat == k, gm == k
        if a.sum(): s += (a & b).sum() / max((a | b).sum(), 1)
    from scipy import ndimage as ndi
    s -= 0.01 * (ndi.binary_fill_holes(ga) & ~ga).sum()   # buraco na silhueta é defeito (§8.4), não ganho de IoU
    return s

def main():
    args = sys.argv[1:]
    P = ruivo.load_params(args[0]); rmat = np.load(args[1]); out = args[2]
    lim = int(args[args.index('--lim') + 1]) if '--lim' in args else 3
    voltas = int(args[args.index('--voltas') + 1]) if '--voltas' in args else 3
    sel = args[args.index('--pecas') + 1].split(',') if '--pecas' in args else [p['name'] for p in P['parts']]
    masks = [ruivo.mask_of(p) for p in P['parts']]
    best = obj(P, rmat, masks); print('inicio', round(best, 4))
    orig = {p['name']: copy.deepcopy(p.get('polys', [])) for p in P['parts']}
    for v in range(voltas):
        for i, p in enumerate(P['parts']):
            if p['name'] not in sel: continue
            for pi, poly in enumerate(p.get('polys', [])):
                for vi in range(len(poly)):
                    x0, y0 = orig[p['name']][pi][vi]
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        x, y = poly[vi]
                        nx, ny = x + dx, y + dy
                        if abs(nx - x0) > lim or abs(ny - y0) > lim: continue
                        poly[vi] = (nx, ny); masks[i] = ruivo.mask_of(p)
                        s = obj(P, rmat, masks)
                        if s > best + 1e-6: best = s
                        else: poly[vi] = (x, y); masks[i] = ruivo.mask_of(p)
        print('volta', v, round(best, 4))
    user = json.load(open(args[0]))
    ov = user.get('parts_override', {})
    for p in P['parts']:
        if p['name'] in sel and p.get('polys'):
            ov.setdefault(p['name'], {})['polys'] = [[list(map(int, q)) for q in poly] for poly in p['polys']]
    user['parts_override'] = ov
    json.dump(user, open(out, 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
