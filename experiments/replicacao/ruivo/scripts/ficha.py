"""Ficha de referência medida por código (skill §4) e mapa de material do ruivo.

Uso: python3 -I ficha.py ref_nativa.png saida_prefixo
Gera <prefixo>_mat.npy (rótulo por pixel, -1 = transparente), <prefixo>_mat.png e imprime a ficha em JSON.

A segmentação é por família de cor (matiz, saturação, luminância) + zonas do corpo (cabeça, pele, botas), porque
cabelo e faixa, ou sombra da camisa e pele, dividem cores. A mesma função (`segment`) roda na referência e em cada
versão gerada (o gerador também grava o próprio mapa de peças; este serve para comparar com o mesmo extrator).
"""
import sys, json, colorsys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

MATS = ['cabelo', 'pele', 'camisa', 'faixa', 'cinto', 'calca', 'bota', 'contorno']
MCOL = [(230, 60, 40), (250, 200, 170), (240, 240, 230), (150, 20, 40), (250, 160, 80), (40, 90, 95), (90, 50, 70), (10, 10, 20)]

def lum(c): return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

def family(c):
    h, l, s = colorsys.rgb_to_hls(*[v / 255 for v in c]); h *= 360; L = lum(c)
    if L < 24: return 'outline'
    if 165 <= h <= 240 and L < 175: return 'teal'
    if L > 235: return 'white'
    if 12 <= h <= 40 and s > 0.5 and L > 120 and c[2] < 120: return 'orange'
    if 18 <= h <= 40 and L > 195: return 'skin'
    if (h >= 330 or h <= 12) and s > 0.45 and L < 135: return 'red'
    if (h >= 330 or h <= 25) and L >= 135 and s > 0.4: return 'skinred'     # pele em sombra / bochecha / mão
    if (h >= 330 or h <= 25) and L >= 175: return 'skinred'
    return 'mauve'

def in_poly(pts, H, W):
    from PIL import ImageDraw
    m = Image.new('1', (W, H), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=1)
    return np.array(m, bool)

# zonas do corpo na referência nativa (72x128), medidas na grade ampliada
ZONES = {
    'cabeca': [(14, 0), (50, 0), (50, 27), (40, 27), (36, 24), (26, 25), (14, 22)],
    'rosto': [(25, 11), (40, 11), (40, 24), (35, 26), (27, 26), (25, 20)],
    'pele_braco': [(43, 46), (57, 45), (57, 52), (50, 56), (47, 62), (37, 62), (37, 55), (43, 50)],
    'pele_mao_e': [(16, 48), (25, 48), (25, 58), (16, 58)],
    'cinto': [(19, 50), (49, 50), (49, 56), (40, 56), (41, 85), (33, 85), (33, 56), (28, 56), (28, 84), (20, 84), (20, 56), (19, 56)],
}

def segment(rgb, alpha, zones=ZONES):
    H, W = alpha.shape
    Z = {k: in_poly(v, H, W) for k, v in zones.items()}
    mat = np.full((H, W), -1)
    fam_cache = {}
    for y, x in zip(*np.nonzero(alpha)):
        c = tuple(int(v) for v in rgb[y, x]); f = fam_cache.get(c) or fam_cache.setdefault(c, family(c))
        head, face = Z['cabeca'][y, x], Z['rosto'][y, x]
        skinz = face or Z['pele_braco'][y, x] or Z['pele_mao_e'][y, x]
        if f == 'outline': m = 'contorno'
        elif Z['cinto'][y, x] and f in ('orange', 'red', 'skinred') and not Z['pele_braco'][y, x] and not Z['pele_mao_e'][y, x]: m = 'cinto'
        elif f == 'teal': m = 'calca' if y >= 45 else ('cabelo' if head else 'camisa')
        elif f == 'orange': m = 'cabelo' if head and not face else ('cinto' if y >= 45 else 'faixa')
        elif f == 'red' and face and colorsys.rgb_to_hls(*[v / 255 for v in c])[2] > 0.58: m = 'cabelo'   # franja sobre o rosto
        elif f == 'red': m = 'cabelo' if (head and not face) else ('pele' if skinz and y < 62 and lum(c) > 60 else 'faixa')
        elif f in ('skin', 'skinred'): m = 'pele' if skinz else ('faixa' if f == 'skinred' and lum(c) < 160 else 'camisa')
        elif f == 'white': m = 'camisa'
        else:  # mauve / escuros dessaturados
            if head and not face and y < 24: m = 'cabelo'
            elif y >= 106: m = 'bota'
            elif y >= 52: m = 'calca' if lum(c) < 70 else ('faixa' if y > 98 else 'calca')
            else: m = 'camisa'
        mat[y, x] = MATS.index(m)
    # contorno escuro fora da borda da silhueta (dobras, divisas internas) herda o material por voto 5x5
    e = edge(alpha); k = MATS.index('contorno')
    for y, x in zip(*np.nonzero((mat == k) & ~e)):
        win = mat[max(0, y - 2):y + 3, max(0, x - 2):x + 3].ravel(); win = win[(win >= 0) & (win != k)]
        if len(win): mat[y, x] = np.bincount(win).argmax()
    return mat

def edge(alpha):
    return alpha & ~ndi.binary_erosion(alpha, structure=np.array([[0, 1, 0], [1, 1, 1], [0, 1, 0]]), border_value=0)

def ramp_of(rgb, mask):
    cols, cnt = np.unique(rgb[mask].reshape(-1, 3), axis=0, return_counts=True)
    order = np.argsort([-lum(c) for c in cols])
    return [{'cor': [int(v) for v in cols[i]], 'L': round(lum(cols[i])), 'n': int(cnt[i])} for i in order]

def light_dir(rgb, mask):
    """luz pelo lado: compara a luminância média da metade esquerda e da direita (e de cima × baixo) de cada
    componente do material, ponderado pela área. Medida simples e sem inferir normal pela borda."""
    L = np.array([[lum(c) for c in row] for row in rgb])
    lab, n = ndi.label(mask)
    dx = dy = wsum = 0.0
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        if len(xs) < 20: continue
        cx, cy = xs.mean(), ys.mean(); l = L[ys, xs]
        if np.ptp(xs) >= 3: dx += (l[xs > cx].mean() - l[xs < cx].mean()) * len(xs)
        if np.ptp(ys) >= 3: dy += (l[ys > cy].mean() - l[ys < cy].mean()) * len(xs)
        wsum += len(xs)
    return [round(dx / max(wsum, 1), 1), round(dy / max(wsum, 1), 1)]  # >0 = mais claro à direita / embaixo

def main():
    im = np.array(Image.open(sys.argv[1]).convert('RGBA')); rgb = im[..., :3].astype(int); alpha = im[..., 3] > 0
    mat = segment(rgb, alpha)
    np.save(sys.argv[2] + '_mat.npy', mat)
    seg = np.zeros(im.shape, np.uint8);
    for k, c in enumerate(MCOL): seg[mat == k] = (*c, 255)
    Image.fromarray(seg).resize((im.shape[1] * 4, im.shape[0] * 4), Image.NEAREST).save(sys.argv[2] + '_mat.png')
    e = edge(alpha)
    ys, xs = np.nonzero(alpha)
    ficha = {'tamanho_personagem': [int(np.ptp(xs) + 1), int(np.ptp(ys) + 1)], 'bbox': [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1],
             'n_cores': int(len(np.unique(rgb[alpha], axis=0))), 'materiais': {}}
    for k, m in enumerate(MATS):
        mk = mat == k
        if mk.sum() == 0: continue
        r = ramp_of(rgb, mk)
        d = {'area': int(mk.sum()), 'rampa': r, 'luz_dx_dy': light_dir(rgb, mk & ~e)}
        L = [t['L'] for t in r if t['n'] >= 3]
        d['menor_degrau'] = min([L[i] - L[i + 1] for i in range(len(L) - 1)] or [0])
        ficha['materiais'][m] = d
    # contorno: fração da borda da silhueta que é contorno escuro, por lado
    L = np.array([[lum(c) for c in row] for row in rgb])
    side = {}
    cx = xs.mean()
    for nome, sel in (('esq', e & (np.arange(alpha.shape[1])[None] < cx)), ('dir', e & (np.arange(alpha.shape[1])[None] >= cx))):
        side[nome] = round(float((L[sel] < 50).mean()), 3)
    # borda de baixo: pixel de borda sem vizinho opaco embaixo
    below = e & ~np.vstack([alpha[1:], np.zeros((1, alpha.shape[1]), bool)])
    above = e & ~np.vstack([np.zeros((1, alpha.shape[1]), bool), alpha[:-1]])
    side['baixo'] = round(float((L[below] < 50).mean()), 3); side['cima'] = round(float((L[above] < 50).mean()), 3)
    side['L_medio_borda'] = round(float(L[e].mean()), 1)
    ecols, ecnt = np.unique(rgb[e], axis=0, return_counts=True)
    side['cores_borda_top5'] = [[int(n), [int(v) for v in c]] for n, c in sorted(zip(ecnt, ecols.tolist()), reverse=True)[:5]]
    ficha['contorno'] = side
    # cantos em L na borda (doubles)
    ficha['isolados'] = int(isolated(rgb, alpha).sum())
    print(json.dumps(ficha, ensure_ascii=False))

def isolated(rgb, alpha):
    H, W = alpha.shape
    code = np.where(alpha, rgb[..., 0] * 65536 + rgb[..., 1] * 256 + rgb[..., 2], -1)
    Pd = np.pad(code, 1, constant_values=-2); same = np.zeros((H, W), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx: same |= Pd[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] == code
    return alpha & ~same

if __name__ == '__main__':
    main()
