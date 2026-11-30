"""Checks automáticos da skill (§8.4) no sprite gerado, relativos à referência quando a skill manda.
Uso: python3 -I checks.py gerado.png ref_nativa.png ref_mat.npy
Imprime JSON e grava <gerado>_checks.png (cor / silhueta preta / cinza, 3x).
"""
import sys, os, json, colorsys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha

def lcorners(alpha):
    """cantos em L na borda da silhueta: pixel de borda com vizinho de borda na horizontal e na vertical e a diagonal vazia"""
    e = ficha.edge(alpha); H, W = alpha.shape; n = 0
    for y, x in zip(*np.nonzero(e)):
        for dx in (-1, 1):
            for dy in (-1, 1):
                if 0 <= x + dx < W and 0 <= y + dy < H and e[y, x + dx] and e[y + dy, x] and not alpha[y + dy, x + dx]:
                    n += 1; break
            else: continue
            break
    return n / max(e.sum(), 1)

def hue(c): return colorsys.rgb_to_hls(*[v / 255 for v in c])[0] * 360

def material_stats(rgb, alpha, mat):
    st = {}
    inner = ndi.binary_erosion(alpha)
    for k, m in enumerate(ficha.MATS[:-1]):
        sel = (mat == k) & inner
        if sel.sum() < 6: continue
        cols, cnt = np.unique(rgb[sel].reshape(-1, 3), axis=0, return_counts=True)
        used = [(ficha.lum(c), int(n)) for c, n in zip(cols, cnt) if n >= 3]
        L = sorted({round(l) for l, _ in used}, reverse=True)
        base = cols[cnt.argmax()]
        st[m] = {'base_L': round(ficha.lum(base)), 'menor_degrau': min([L[i] - L[i + 1] for i in range(len(L) - 1)] or [0]), 'base': [int(v) for v in base]}
    return st

def main():
    gp, rp, rm = sys.argv[1], sys.argv[2], sys.argv[3]
    g = np.array(Image.open(gp).convert('RGBA')); r = np.array(Image.open(rp).convert('RGBA'))
    ga, ra = g[..., 3] > 0, r[..., 3] > 0
    grgb, rrgb = g[..., :3].astype(int), r[..., :3].astype(int)
    gmat = ficha.segment(grgb, ga); rmat = np.load(rm)
    res = {}
    res['buracos'] = int((ndi.binary_fill_holes(ga) & ~ga).sum())
    lc_g, lc_r = lcorners(ga), lcorners(ra)
    res['cantos_L'] = {'gerado': round(lc_g, 3), 'ref': round(lc_r, 3), 'razao': round(lc_g / max(lc_r, 1e-6), 2)}
    res['semi_alfa'] = int(((g[..., 3] > 0) & (g[..., 3] < 255)).sum())
    refpal = {tuple(c) for c in rrgb[ra]}
    res['fora_paleta'] = int(sum(1 for c in grgb[ga] if tuple(c) not in refpal))
    res['cores'] = int(len(np.unique(grgb[ga], axis=0)))
    iso_g, iso_r = int(ficha.isolated(grgb, ga).sum()), int(ficha.isolated(rrgb, ra).sum())
    res['isolados'] = {'gerado': iso_g, 'ref': iso_r, 'razao': round(iso_g / max(iso_r, 1), 2)}
    sg, sr = material_stats(grgb, ga, gmat), material_stats(rrgb, ra, rmat)
    res['degraus'] = {m: {'gerado': sg[m]['menor_degrau'], 'ref': sr.get(m, {}).get('menor_degrau')} for m in sg}
    res['degrau_menor_que_ref'] = [m for m in sg if m in sr and sg[m]['menor_degrau'] < sr[m]['menor_degrau']]
    # valor entre materiais adjacentes (base): diferença >= 12
    adj = set()
    for dy, dx in ((0, 1), (1, 0)):
        a = gmat[:gmat.shape[0] - dy, :gmat.shape[1] - dx]; b = gmat[dy:, dx:]
        for i, j in zip(a[(a >= 0) & (b >= 0) & (a != b)], b[(a >= 0) & (b >= 0) & (a != b)]):
            if i < 7 and j < 7: adj.add((min(i, j), max(i, j)))
    low = []
    for i, j in sorted(adj):
        mi, mj = ficha.MATS[i], ficha.MATS[j]
        if mi in sg and mj in sg and abs(sg[mi]['base_L'] - sg[mj]['base_L']) < 12: low.append(f'{mi}/{mj}')
    res['adjacentes_valor_<12'] = low
    # matiz: tom a mais de 25° da base do material (fora contorno)
    off = {}
    for k, m in enumerate(ficha.MATS[:-1]):
        if m not in sg: continue
        hb = hue(sg[m]['base']); sel = (gmat == k) & ndi.binary_erosion(ga)
        n = 0
        for c in np.unique(grgb[sel].reshape(-1, 3), axis=0):
            if ficha.lum(c) < 40 or max(c) - min(c) < 25: continue   # quase neutro/escuro não tem matiz útil
            d = abs(hue(c) - hb); d = min(d, 360 - d)
            if d > 25: n += 1
        off[m] = n
    res['tons_matiz_>25'] = off
    res['maior_cor_frac'] = round(float(np.unique(grgb[ga], axis=0, return_counts=True)[1].max() / ga.sum()), 3)
    print(json.dumps(res, ensure_ascii=False))
    # painel
    im = Image.fromarray(g); a = im.getchannel('A'); bb = a.getbbox()
    sil = Image.new('RGBA', im.size, (230, 230, 230, 255)); sil.paste((0, 0, 0, 255), mask=a)
    gr = im.convert('LA').convert('RGBA'); bg = Image.new('RGBA', im.size, (230, 230, 230, 255)); bg.alpha_composite(gr)
    w, h = bb[2] - bb[0], bb[3] - bb[1]; outp = Image.new('RGBA', (w * 3 + 20, h), (230, 230, 230, 255))
    for i, t in enumerate((im, sil, bg)):
        c = Image.new('RGBA', (w, h), (230, 230, 230, 255)); c.alpha_composite(t.crop(bb)); outp.paste(c, (i * (w + 10), 0))
    outp.resize((outp.width * 3, outp.height * 3), Image.NEAREST).save(gp.replace('.png', '_checks.png'))

if __name__ == '__main__':
    main()
