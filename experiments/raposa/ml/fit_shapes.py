"""Ajuste de formas por descida coordenada: move vértices de polígonos ±1 px para maximizar a IoU
da parte *visível* de um material contra a máscara do mesmo material na referência.

Uso: python3 -I fit_shapes.py ref.png anchors.json params.json saida_params.json grupo [grupo ...]
Grupos: green (tunic, sleeve_l, sleeve_r, collar), blade, boots (boot_l, boot_r), chest, ears, muzzle, tailtip,
        ears_out (v14: orelhas inteiras contra a silhueta)
O resultado é gravado em params['poly'] (o gerador lê dali). Não altera nada além dos polígonos listados.
Regularização: cada vértice fica a no máximo MAX_DESLOC px da posição inicial (não vira um traçado livre),
e o perímetro não pode crescer mais que 15% (evita serrilhado e franjas).
"""
import sys, json, os
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'scripts'))
import extract as ex
import fox

OX, OY = 57, 30
MAX_DESLOC = 6
GROUPS = {
    'green': (['tunic', 'sleeve_l', 'sleeve_r', 'collar'], 'green', None),
    'blade': (['blade'], 'blade', None),
    'boots': (['boot_l', 'boot_r'], 'leather', (176, 204)),   # faixa de y no recorte
    'chest': (['chest'], 'cream', (86, 108)),
    'ears': (['ear_in_l', 'ear_in_r'], 'cream', (0, 52)),
    'muzzle': (['muzzle'], 'cream', (58, 94)),
    'tailtip': (['tail_tip'], 'cream', (100, 140), (0, 34)),
    # v14: orelhas inteiras contra a SILHUETA da referência (material None = qualquer pixel opaco), acima do crânio
    'ears_out': (['ear_l', 'ear_r', 'ear_in_l', 'ear_in_r'], None, (0, 32)),
}

def poly_mask(pts):
    m = Image.new('1', (fox.W, fox.H), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=1)
    return np.array(m, bool)

def perimeter(pts):
    p = np.array(pts + [pts[0]], float); return float(np.hypot(*np.diff(p, axis=0).T).sum())

def visible_union(v, names, override):
    """Máscara visível (no recorte) da união das peças 'names', descontando peças desenhadas depois."""
    plist = fox.parts(v)
    order = [n for n, _, _ in plist]
    masks = {n: np.array(m, bool) for n, _, m in plist}
    for n, pts in override.items(): masks[n] = poly_mask(pts)
    vis = np.zeros((fox.H, fox.W), bool)
    for i, n in enumerate(order):
        if n in names:
            m = masks[n].copy()
            for later in order[i + 1:]:
                if later not in names: m &= ~masks[later]
            vis |= m
    return vis

def main():
    ref, anc, pin, pout, *groups = sys.argv[1:]
    anchors = json.load(open(anc)); v = json.load(open(pin))
    rgb, alpha = ex.load(ref)
    mn, mat, _, _ = ex.segment(rgb, alpha, anchors)
    v.setdefault('poly', {})
    report = {}
    for g in groups:
        names, mname, yr, *xr = GROUPS[g]
        target = (alpha if mname is None else (mat == mn.index(mname)))[OY:OY + fox.H, OX:OX + fox.W]
        region = np.ones_like(target)
        if yr: region[:yr[0]] = False; region[yr[1]:] = False
        if xr: region[:, :xr[0][0]] = False; region[:, xr[0][1]:] = False
        cur = {n: [list(p) for p in v['poly'].get(n, fox.POLY_DEFAULT[n])] for n in names}
        h0 = None
        init = {n: [p[:] for p in cur[n]] for n in names}
        per0 = {n: perimeter(cur[n]) for n in names}
        def holes(c):
            from scipy import ndimage as ndi
            allm = np.zeros((fox.H, fox.W), bool)
            for n, _, m in fox.parts(v):
                allm |= poly_mask(c[n]) if n in c else np.array(m, bool)
            return int((ndi.binary_fill_holes(allm) & ~allm).sum())
        def score(c):
            vis = visible_union(v, names, c) & region; t = target & region
            # restrição: cada pixel de buraco na silhueta custa mais que qualquer ganho de IoU de 1 vértice
            return (vis & t).sum() / max((vis | t).sum(), 1) - 0.05 * holes(c)
        best = score(cur); start = best
        for it in range(6):
            improved = False
            for n in names:
                for i in range(len(cur[n])):
                    for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1)):
                        p = cur[n][i]; q = [p[0] + dx, p[1] + dy]
                        if abs(q[0] - init[n][i][0]) > MAX_DESLOC or abs(q[1] - init[n][i][1]) > MAX_DESLOC: continue
                        cur[n][i] = q
                        if perimeter(cur[n]) > 1.15 * per0[n]: cur[n][i] = p; continue
                        s = score(cur)
                        if s > best + 1e-4: best = s; improved = True
                        else: cur[n][i] = p
            if not improved: break
        for n in names: v['poly'][n] = cur[n]
        report[g] = {'iou_inicial': round(float(start), 3), 'iou_final': round(float(best), 3)}
    json.dump(v, open(pout, 'w'))
    print(json.dumps(report))

if __name__ == '__main__':
    main()
