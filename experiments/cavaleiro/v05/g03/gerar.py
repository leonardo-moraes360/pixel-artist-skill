"""Cena g03 (roteiro 3): cavaleiro de perfil, sentado e escorado numa árvore, contraluz de entardecer.

modo=realista · detalhe=alto · tipo=cena (4 planos) 320x180 · paleta mestre 64 cores · criatividade=alta
Saídas: cena.png (nativa, RGB opaco), cena_x4.png, ossos.png, ossos_x4.png, mascaras.npz (para verificar.py).
Uso: python -I gerar.py
"""
import math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from scipy.spatial import cKDTree

OUT = Path(__file__).resolve().parent
W, H = 320, 180
rng = np.random.default_rng(203)
YY, XX = np.mgrid[0:H, 0:W]

# ---------------------------------------------------------------- paleta mestre (64 cores)
def hx(s):
    s = s.lstrip('#'); return np.array([int(s[i:i + 2], 16) for i in (0, 2, 4)], float)

SKY = ['#262a55', '#353e77', '#4d5b96', '#7878ab', '#b18ba6', '#dd9a84', '#f0bb78', '#f8daa0']
SUN = '#fff1cf'
RIDGE = '#c4909c'
HIL = ['#716789', '#807598', '#9084a3', '#bd979b']
ROOF = ['#74506a', '#a6656a']
G = ['#0a3a30', '#10543f', '#157350', '#1c9460', '#36b574', '#9fd16a']   # grama esmeralda (escuro→claro)
HAZE = hx('#c6a890')
def mix(a, b, t): return np.round(hx(a) * (1 - t) + b * t)
M = [mix(G[1], HAZE, .35), mix(G[3], HAZE, .35), mix(G[4], HAZE, .35),
     mix(G[1], HAZE, .7), mix(G[3], HAZE, .7), mix(G[4], HAZE, .7)]
M = ['#%02x%02x%02x' % tuple(int(v) for v in c) for c in M]
DEEP = '#0b2626'
FLOR = {'vermelha': ('#e8503e', '#a83038'), 'amarela': ('#f7d44c', '#c79a30'), 'branca': ('#f2ece0', '#bcb4c4'),
        'violeta': ('#9a6ad8', '#6a44a8'), 'rosa': ('#f28cb4', '#c05a8a'), 'azul': ('#5c9ee8', '#3a66c0'),
        'laranja': ('#f59a3c', '#c0682c')}
BUT_L = '#b4dcfa'
TAB = ['#45131f', '#742030', FLOR['vermelha'][1], FLOR['vermelha'][0]]     # tabardo (reaproveita o vermelho das flores)
SKIN = ['#5e3430', '#94574a', '#c07e62', '#f0b486']
STEEL = ['#181b2c', '#2d3249', '#4a5170', '#747c9b', '#bcc3d6']
BARK = ['#22161c', '#382828', '#523d30', '#76573c', '#c98a52']
PATH = ['#57403a', '#7e5e4b', '#a37d5d', '#cba374']
CAN = [DEEP, G[0], G[1], G[2], G[3]]

ALL = SKY + [SUN, RIDGE] + HIL + ROOF + G + M + [DEEP] + [c for p in FLOR.values() for c in p] + [BUT_L] + TAB[:2] + \
      SKIN + STEEL + BARK + PATH
PALETA = sorted(set(ALL))

img = np.zeros((H, W, 3), float)
def put(mask, col):
    img[mask] = hx(col) if isinstance(col, str) else col

def paint_idx(mask, idx, ramp):
    cols = np.array([hx(c) for c in ramp])
    img[mask] = cols[np.clip(idx[mask], 0, len(ramp) - 1)]

def poly(pts):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
    return np.array(im, bool)

def ellipse(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1.0

def capsule(p0, p1, r0, r1=None):
    r1 = r0 if r1 is None else r1
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
    t = np.clip(((XX - x0) * dx + (YY - y0) * dy) / L2, 0, 1)
    px, py = x0 + t * dx, y0 + t * dy
    return np.hypot(XX - px, YY - py) <= r0 + (r1 - r0) * t

def borda(mask):
    """pixels da máscara com algum vizinho-4 fora dela"""
    e = ndi.binary_erosion(mask, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]], border_value=0)
    return mask & ~e

def normais(mask, sig=0.9):
    dt = ndi.distance_transform_edt(mask)
    gy, gx = np.gradient(ndi.gaussian_filter(dt, sig))
    n = np.hypot(gx, gy) + 1e-6
    return -gx / n, -gy / n, dt

def lab(rgb):
    c = np.asarray(rgb, float) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    Mx = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    x = c @ Mx.T / [0.95047, 1, 1.08883]; f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def noise(scale, seed, sx=1.0, sy=1.0):
    r = np.random.default_rng(seed)
    n = r.random((H // scale + 3, W // scale + 3))
    z = ndi.zoom(n, scale, order=3)[:H, :W]
    return (z - z.min()) / (z.max() - z.min() + 1e-9)

SUNX, SUNY = 178, 108      # sol baixo, atrás da cena: contraluz
HORIZ = 126                # fim do campo do meio-plano (horizonte baixo)

# ---------------------------------------------------------------- 1. céu
def ceu():
    d = np.hypot((XX - SUNX) * 0.72, (YY - SUNY) * 1.35)
    vert = np.clip(YY / 122, 0, 1)
    c = np.clip(7.3 * (0.6 * vert ** 1.7 + 0.55 * np.exp(-d / 62)), 0, 7)
    lo = np.floor(c).astype(int); fr = c - lo
    idx = np.where(fr < 0.5, lo, lo + 1)
    band = np.abs(fr - 0.5) < 0.06
    idx = np.where(band, np.where((XX + YY) % 2 == 0, lo, lo + 1), idx)
    paint_idx(np.ones((H, W), bool), np.clip(idx, 0, 7), SKY)
    # nuvens finas: corpo um tom abaixo do céu local, base acesa pelo sol baixo
    for cx, cy, rx, ry in [(58, 34, 40, 2.6), (128, 54, 30, 2.1), (34, 74, 24, 1.8), (150, 22, 22, 1.6), (96, 88, 20, 1.5),
                           (22, 104, 28, 1.5), (60, 95, 22, 1.4), (226, 99, 22, 1.4), (146, 97, 16, 1.2), (205, 110, 18, 1.2), (8, 113, 14, 1.1)]:
        m = ellipse(cx, cy, rx, ry) & (np.abs(YY - cy) <= ry)
        loc = np.clip(idx - 1, 0, 7)
        paint_idx(m, loc, SKY)
        base = m & ~np.roll(m, -1, 0)
        paint_idx(base, np.clip(idx + 2, 0, 7), SKY)
    sol = np.hypot(XX - SUNX, YY - SUNY) <= 5.2
    put(np.hypot(XX - SUNX, YY - SUNY) <= 6.4, SKY[7]); put(sol, SUN)
    return idx

# ---------------------------------------------------------------- 2. cordilheira distante, colina, castelo, vila
def ridge_y(x):
    return 117 + 2.5 * np.sin(x / 21.0) + 1.6 * np.sin(x / 8.0 + 1.3) + 1.5 * np.sin(x / 47.0 + 2)

def hill_y(x):
    x = np.asarray(x, float)
    y = HORIZ - 41 * np.exp(-((x - 92) / 50) ** 2)
    top = np.abs(x - 92) < 26
    return np.where(top, np.minimum(y, 86.5 + 0.004 * (x - 92) ** 2), y)

def fundo():
    xs = np.arange(W)
    ry = ridge_y(xs); rm = YY >= ry[None, :]
    put(rm & (YY < HORIZ), RIDGE)
    rr = np.random.default_rng(61)
    for x in rr.choice(np.arange(150, 320), 26, replace=False):
        y = int(round(ry[x]))
        put((XX == x) & (YY == y), HIL[2])
    hy = hill_y(xs); hm = (YY >= np.round(hy)[None, :]) & (YY < HORIZ)
    slope = np.gradient(hy)
    s = np.tanh(slope[None, :].repeat(H, 0) * 2.2)
    depth = YY - hy[None, :]
    # volume de domo: lado do sol (direita, atrás) claro; flanco esquerdo com massa de sombra
    nx = (XX - 92) / 80.0; ny = (YY - 127) / 44.0
    z = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
    v = 0.47 + 0.34 * np.tanh(1.7 * nx) * (1 - 0.45 * z) - 0.1 * (1 - z) * (nx < 0)
    # glebas nas encostas: faixas de nível x divisas radiais, variação de meio tom
    gleba = ((np.floor(depth / 7) + np.floor(np.arctan2(YY - 140, XX - 92) * 7)) % 2 == 0)
    v = v + np.where(gleba, 0.06, -0.03) * (depth > 3)
    idx = np.where(v < 0.3, 0, np.where(v < 0.62, 1, 2))
    paint_idx(hm, idx, HIL)
    rim = hm & (depth < 1.5) & (s > 0.12)
    put(rim, HIL[3])
    # sebes seguindo as curvas de nível (1 tom, quebradas), arvoredos e estrada em zigue-zague
    for k, x0, x1 in [(9, 30, 80), (10, 104, 150), (19, 20, 70), (18, 110, 168), (29, 2, 60), (27, 126, 186)]:
        for x in range(x0, x1):
            y = int(round(hy[x] + k))
            if y < HORIZ - 1 and hm[y, x] and (x * 7 + k) % 11 != 0:
                put((YY == y) & (XX == x), HIL[0])
    for x, k in [(40, 13), (52, 22), (128, 14), (142, 22), (150, 30), (24, 30), (62, 31), (118, 6)]:
        y = int(round(hy[x] + k))
        m = ellipse(x, y, 1.6, 1.2) & hm
        put(m, HIL[0]); put(m & (XX == x + 1) & (YY == y - 1), HIL[2])
    # pomar e bosquetes no sopé (copas de 2-3 px, 2 tons, lado do sol aceso)
    rr = np.random.default_rng(71)
    for _ in range(60):
        x = int(rr.integers(4, 122)); y = int(rr.integers(112, 125))
        if not hm[y, x] or y < hy[x] + 4: continue
        put((XX >= x) & (XX <= x + 1) & (YY == y), HIL[0]); put((XX == x) & (YY == y - 1), HIL[0])
        put((XX == x + 1) & (YY == y - 1), HIL[2] if x > 60 else HIL[1])
    road = [(140, 125), (118, 116), (132, 108), (108, 100), (100, 91)]
    for (ax, ay), (bx, by) in zip(road, road[1:]):
        n = int(max(abs(bx - ax), abs(by - ay)))
        for i in range(n + 1):
            x = int(round(ax + (bx - ax) * i / n)); y = int(round(ay + (by - ay) * i / n))
            if hm[y, x]: put((YY == y) & (XX == x), RIDGE)
    return hm

def bloco(x0, y0, x1, y1, ameias=True):
    m = (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
    put(m, HIL[1])
    put(m & (XX == x0), HIL[0])
    if x1 - x0 > 8: put(m & (XX == x1 - 1), HIL[2])
    put(m & (XX == x1), HIL[3])                                   # face do lado do sol (direita)
    if ameias:
        for x in range(x0, x1 + 1, 2):
            put((XX == x) & (YY == y0 - 1), HIL[3] if x >= x1 - 1 else HIL[1])
    return m

def telhado(cx, ybase, half, h):
    m = poly([(cx - half, ybase), (cx + half, ybase), (cx, ybase - h)])
    put(m, ROOF[0]); put(m & (XX > cx), ROOF[1])

def castelo():
    ms = []
    ms.append(bloco(70, 76, 116, 89))                     # muralha
    ms.append(bloco(65, 64, 72, 89, ameias=False)); telhado(68.5, 64, 4.5, 7)
    ms.append(bloco(112, 66, 119, 89, ameias=False)); telhado(115.5, 66, 4.5, 7)
    ms.append(bloco(84, 55, 100, 80))                     # torre de menagem
    ms.append(bloco(96, 49, 100, 55, ameias=False)); telhado(98, 49, 3, 5)
    ms.append(bloco(88, 79, 96, 89))                      # portão
    put((XX >= 90) & (XX <= 93) & (YY >= 83) & (YY <= 89), HIL[0])
    for x, y in [(68, 70), (115, 72), (88, 60), (92, 66), (96, 60), (76, 80), (106, 81)]:
        put((XX == x) & (YY >= y) & (YY <= y + 1), HIL[0])
    for x, y in [(86, 70), (108, 80), (91, 60)]:
        put((XX == x) & (YY == y), SKY[6])                # janelas acesas
    put((XX == 98) & (YY >= 40) & (YY <= 44), HIL[0])     # mastro
    put((XX >= 99) & (XX <= 101) & (YY == 40), ROOF[1]); put((XX == 99) & (YY == 41), ROOF[1])
    return np.any(ms, 0)

def vila():
    casas = [(124, 121, 5, 3, 3), (131, 120, 6, 3, 3), (139, 121, 5, 3, 2), (147, 120, 6, 4, 3), (156, 121, 5, 3, 3),
             (163, 122, 6, 3, 3), (121, 125, 6, 3, 3), (128, 125, 5, 3, 2), (135, 126, 6, 4, 3), (144, 125, 5, 3, 3),
             (151, 126, 6, 3, 3), (159, 126, 5, 3, 2), (167, 126, 6, 3, 3)]
    vm = np.zeros((H, W), bool)
    for x, base, w, hw, hr in sorted(casas, key=lambda c: c[1]):
        wall = (XX >= x) & (XX < x + w) & (YY >= base - hw) & (YY < base)
        put(wall, HIL[2])
        lit_col = x + w - 1 if x + w / 2 < SUNX else x
        put(wall & (XX == lit_col), HIL[3])
        for r in range(hr):
            row = (YY == base - hw - 1 - r) & (XX >= x - 1 + r) & (XX <= x + w - r)
            put(row, ROOF[0]); put(row & (XX >= x + w / 2), ROOF[1])
        if (x * 3) % 5 < 3:
            put((XX == x + 1 + (x % 2)) & (YY == base - 2), SKY[6])
        vm |= wall
    # torre da igreja
    t = (XX >= 141) & (XX <= 143) & (YY >= 108) & (YY < 118)
    put(t, HIL[2]); put(t & (XX == 143), HIL[3])
    telhado(142, 108, 2, 5)
    put((XX == 142) & (YY == 112), SKY[6])
    return vm

# ---------------------------------------------------------------- 3. chão (meio-plano + primeiro plano), cor contínua com névoa
GSUB = G + M
GLAB = lab(np.array([hx(c) for c in GSUB]))
GRGB = np.array([hx(c) for c in GSUB])
G_PTS = np.array([0.0, 0.2, 0.4, 0.6, 0.8, 1.0])
G_RGB = np.array([hx(c) for c in G])

def ground_rgb(shade, h):
    shade = np.clip(np.asarray(shade, float), 0, 1); h = np.clip(np.asarray(h, float), 0, 1)
    base = np.stack([np.interp(shade, G_PTS, G_RGB[:, k]) for k in range(3)], -1)
    tgt = base * (1 - h[..., None]) + HAZE * h[..., None]
    L = lab(tgt)
    d = ((L[..., None, :] - GLAB) ** 2).sum(-1)
    return GRGB[np.argmin(d, -1)]

def haze(y):
    return 0.85 * np.clip((150 - np.asarray(y, float)) / 24, 0, 1) ** 0.9

BAYER = np.where((XX + YY) % 2 == 0, 0.5, -0.5)

def catmull(pts, n=60):
    P = np.array(pts, float); out = []
    P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]])
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    return np.array(out)

PATH_PTS = [(-4, 152), (26, 147), (62, 141), (94, 136), (114, 132), (128, 128.5), (138, 126)]

def caminho_geom():
    c = catmull(PATH_PTS)
    seg = np.r_[0, np.cumsum(np.hypot(*np.diff(c, axis=0).T))]; u = seg / seg[-1]
    tree = cKDTree(c)
    pts = np.stack([XX.ravel(), YY.ravel()], 1)
    d, i = tree.query(pts)
    d = d.reshape(H, W); uu = u[i].reshape(H, W)
    side = (YY - c[i, 1].reshape(H, W))          # >0: abaixo do eixo (borda de baixo)
    hw = 0.5 * (15 * (1 - uu) ** 1.5 + 1.3)
    m = (d <= hw) & (YY >= HORIZ - 1)
    return m, d, uu, hw, side, c, u

def sombras(tronco_base):
    """campo multiplicador de luz no chão: sombras projetadas a partir do pé do sol no horizonte + oclusão de contato"""
    sh = np.ones((H, W))
    arvore = poly([(246, 148), (271, 146), (320, 149), (320, 180), (296, 180), (262, 150)])
    sh[arvore] *= 0.42
    cav = ellipse(232, 149.5, 17, 1.8); sh[cav] *= 0.55            # contato do cavaleiro (assento e pés)
    cav2 = poly([(244, 147), (249, 147), (262, 150), (250, 151)]); sh[cav2] *= 0.5
    elmo = ellipse(214, 149.5, 4.5, 1.2); sh[elmo] *= 0.5
    raiz = ellipse(258, 147.5, 15, 1.6); sh[raiz] *= 0.6
    return sh, arvore

MID_TREES = [(34, 133, 8, 3.2), (190, 131, 7, 2.8), (205, 129, 6, 2.4), (60, 129, 6, 2.2), (162, 137, 4, 2.0)]

def chao(sh, pm, pd, pu, phw, pside):
    g = YY >= HORIZ
    hz = haze(YY)
    nz = noise(8, 11); nz2 = noise(3, 12)
    amp = 0.04 + 0.96 * np.clip((YY - 129) / 51, 0, 1) ** 1.2
    shade = 0.58 + amp * (0.17 * (nz - 0.5) + 0.1 * (nz2 - 0.5))
    # glebas perto do horizonte: divisas que convergem para o pé do sol
    ang = np.arctan2(YY - 118.0, XX - SUNX)
    parc = (np.floor(ang * 6) % 2 == 0)
    shade = shade + np.where(parc, 0.08, -0.05) * ((YY >= 128) & (YY < 141))
    shade = shade * sh
    put(g, ground_rgb(shade, hz)[g])
    # sebes do meio-plano (perspectiva: mais juntas perto do horizonte)
    for y0, x0, x1 in [(130, 0, 112), (132, 150, 320), (135, 0, 86), (139, 186, 320)]:
        for x in range(x0, x1):
            if pm[y0, x] or pm[y0 - 1, x]: continue
            if (x * 13 + y0) % 17 == 0: continue
            hh = 1 + int((x * 7 + y0 * 3) % 5 == 0) + (y0 >= 134)
            for k in range(hh):
                img[y0 - k, x] = ground_rgb(0.12 + 0.12 * (k == hh - 1) * ((x % 3) == 0), haze(y0))
    return shade

def caminho(pm, pd, pu, phw, pside, sh):
    put(pm, PATH[2])
    borda_baixo = pm & (pside > 0) & (pd > phw - 1.0) & (pu < 0.8)
    put(borda_baixo, PATH[1])
    sulco = pm & (pu < 0.45) & (np.abs(pd - phw * 0.5) < 0.5)
    put(sulco, PATH[1])
    brilho = pm & (pside < 0) & (pd < phw * 0.55) & (pu > 0.25) & (pu < 0.85)
    put(brilho, PATH[3])
    put(pm & (pu >= 0.85), PATH[3])
    put(pm & (sh < 0.8), PATH[1])
    # pedras na parte próxima
    for x, y in [(8, 151), (19, 148), (40, 146), (31, 152), (52, 143)]:
        if pm[y, x]:
            put((XX == x) & (YY == y), PATH[0]); put((XX == x) & (YY == y - 1), PATH[3])

def cerca(c, u):
    """mourões ao longo da borda de cima do caminho, diminuindo com a distância (continuidade)"""
    for uu in [0.04, 0.12, 0.2, 0.28, 0.36, 0.44, 0.52, 0.6, 0.68]:
        i = int(np.argmin(np.abs(u - uu))); x, y = c[i]
        hw = 0.5 * (15 * (1 - uu) ** 1.5 + 1.3)
        x = int(round(x)); yb = int(round(y - hw - 1))
        ph = max(1, int(round(7 * (1 - uu) ** 1.3)))
        col_d = BARK[1] if uu < 0.4 else HIL[0]
        col_l = BARK[4] if uu < 0.25 else (BARK[3] if uu < 0.4 else HIL[2])
        put((XX == x) & (YY <= yb) & (YY > yb - ph), col_d)
        if ph > 2: put((XX == x) & (YY == yb - ph + 1), col_l)
        if uu < 0.6:
            put((XX == x - 1) & (YY == yb), ground_rgb(0.15, haze(yb)))     # sombra do mourão (para longe do sol)

def arvores_meio():
    for x, yb, h, r in MID_TREES:
        hz = haze(yb)
        # sombra projetada, radial a partir do pé do sol
        dx = np.sign(x - SUNX)
        for k in range(1, int(h * 1.4)):
            xs = int(round(x + dx * k)); ys = int(round(yb + 0.15 * k))
            if 0 <= xs < W: img[ys, xs] = ground_rgb(0.18, hz)
        put((XX == x) & (YY <= yb) & (YY > yb - h + r), BARK[1] if hz < 0.5 else HIL[0])
        cm = ellipse(x, yb - h + r, r, r * 0.9)
        nx = (XX - x) / r; ny = (YY - (yb - h + r)) / r
        ldx, ldy = (SUNX - x), (SUNY - yb); n = math.hypot(ldx, ldy); ldx, ldy = ldx / n, ldy / n
        lit = nx * ldx + ny * ldy
        sh = np.where(lit > 0.45, 0.62, np.where(lit > -0.1, 0.32, 0.14))
        img[cm] = ground_rgb(sh, np.full((H, W), hz))[cm]

def laminas(sh, ymin, ymax, seed, skip=None):
    """tufos de grama em leque: altura, nº de folhas e densidade crescem continuamente com a proximidade
    (1 px junto ao horizonte, 2-3 px no meio-plano, 4-5 px na frente)"""
    r = np.random.default_rng(seed)
    for by in range(ymin, ymax):
        t = np.clip((by - 132) / 48, 0, 1)
        if t <= 0: continue
        hb = int(round(1 + 4 * t ** 1.1))
        dens = 0.02 + 0.11 * t ** 1.1
        xs = np.nonzero(r.random(W) < dens)[0]
        hz = haze(by)
        for x in xs:
            if skip is not None and skip[min(by, H - 1), x]: continue
            nbl = 1 if hb <= 1 else (2 if hb == 2 else int(r.integers(3, 6)))
            s0 = sh[min(by, H - 1), x]
            escuro = r.random() < 0.4
            offs = np.arange(nbl) - (nbl - 1) / 2
            for off in offs:
                hj = max(1, hb - int(abs(off)))
                for k in range(hj):
                    f = k / max(hj - 1, 1)
                    yy = by - k; xx = int(round(x + off + off * 0.6 * f))
                    if not (0 <= xx < W) or yy < HORIZ or yy >= H: continue
                    if escuro: v = 0.12 + 0.16 * f
                    else: v = 0.34 + 0.34 * f
                    tip = (k == hj - 1) and hj >= 2 and not escuro and abs(off) < 1
                    if tip: v = 0.95
                    img[yy, xx] = ground_rgb(v * (s0 if not tip else max(s0, 0.8)), hz)

def flores(sh, ymin, ymax, seed, skip=None, dens=1.0):
    """flores em manchas (derivas) irregulares, multicoloridas, sem padrão regular; tamanho cai com a distância"""
    r = np.random.default_rng(seed)
    nomes = list(FLOR)
    deriva = noise(15, seed + 1); matiz = noise(23, seed + 2)
    pts = []
    for _ in range(int(9000 * dens)):
        x = int(r.integers(0, W)); y = int(r.integers(ymin, ymax))
        t = np.clip((y - 132) / 48, 0, 1)
        if t <= 0: continue
        p = (0.55 if deriva[y, x] > 0.58 else 0.035) * t ** 1.6
        if r.random() > p: continue
        mind = 1.5 + 3.5 * t
        if any((x - px) ** 2 + (y - py) ** 2 < mind ** 2 for px, py in pts[-60:]): continue
        pts.append((x, y))
    pts.sort(key=lambda p: p[1])
    for x, y in pts:
        if skip is not None and skip[y, x]: continue
        k = int(matiz[y, x] * len(nomes) * 0.999)
        if r.random() < 0.45: k = int(r.integers(len(nomes)))
        lit_c, sh_c = FLOR[nomes[k]]
        dark = sh[y, x] < 0.7
        L, S = (sh_c, sh_c) if dark else (lit_c, sh_c)
        def px(xx, yy, c):
            if 0 <= xx < W and HORIZ <= yy < H: img[yy, xx] = hx(c)
        if y >= 168:
            px(x, y + 1, G[1]); px(x, y + 2, G[1])
            px(x, y - 1, L); px(x - 1, y, L); px(x + 1, y, S); px(x, y + 1, S)
            px(x, y, FLOR['amarela'][0] if lit_c != FLOR['amarela'][0] else FLOR['laranja'][1])
        elif y >= 157:
            px(x, y + 1, G[1]); px(x, y, L); px(x + 1, y, L if r.random() < 0.5 else S); px(x, y - 1, S if dark else L)
        elif y >= 146:
            px(x, y, L); px(x + 1, y, S)
        else:
            px(x, y, S)

# ---------------------------------------------------------------- 4. árvore
TRUNK_Y = [147, 140, 130, 120, 110, 100, 90, 80, 70]
TRUNK_L = [245, 248, 249, 250, 250, 249, 247, 245, 244]
TRUNK_R = [271, 265, 263, 262, 262, 263, 265, 268, 270]

def arvore():
    ys = np.arange(H)
    L = np.interp(ys, TRUNK_Y[::-1], TRUNK_L[::-1]); R = np.interp(ys, TRUNK_Y[::-1], TRUNK_R[::-1])
    tm = (XX >= np.round(L)[:, None]) & (XX <= np.round(R)[:, None]) & (YY >= 70) & (YY <= 147)
    tm |= poly([(264, 139), (277, 148), (264, 148)])            # raiz da direita
    tm |= poly([(246, 142), (240, 148), (248, 148)])            # raiz da esquerda (atrás do assento)
    for p0, p1, r0, r1 in [((250, 92), (214, 74), 3.2, 1.4), ((262, 86), (296, 58), 3.4, 1.5), ((256, 84), (258, 50), 4.0, 2.0)]:
        tm |= capsule(p0, p1, r0, r1)
    a = (XX - L[:, None]) / np.maximum(R - L, 1)[:, None]
    streak = noise(3, 21)
    streak = ndi.zoom(np.random.default_rng(22).random((H // 7 + 2, W)), (7, 1), order=1)[:H, :W]
    v = 0.62 - 0.45 * a + 0.12 * (streak - 0.5)
    v = v - 0.18 * (YY < 96)                                       # sob a copa
    idx = np.where(v < 0.2, 0, np.where(v < 0.34, 1, np.where(v < 0.5, 2, 3)))
    paint_idx(tm, idx, BARK)
    # luz de recorte na borda virada para o sol (esquerda), abaixo da copa
    nx, ny, dt = normais(tm)
    ldx, ldy = SUNX - 255, SUNY - 120; n = math.hypot(ldx, ldy); ldx, ldy = ldx / n, ldy / n
    b = borda(tm)
    rim = b & (nx * ldx + ny * ldy > 0.35) & (YY > 95)
    put(rim, BARK[4])
    put(b & (nx * ldx + ny * ldy < -0.2), BARK[0])
    # nós e fissuras
    for x, y in [(255, 112), (258, 128), (253, 100)]:
        put((XX == x) & (YY >= y) & (YY <= y + 2), BARK[0]); put((XX == x - 1) & (YY == y), BARK[3])
    # oclusão de contato: costas do cavaleiro no tronco
    put(tm & (XX <= 250) & (YY >= 131) & (YY <= 148) & ~rim, BARK[0])
    return tm

def copa():
    big = [(196, 50, 14), (214, 30, 20), (236, 44, 24), (262, 22, 30), (296, 30, 30), (318, 58, 20), (214, 66, 14),
           (240, 70, 16), (270, 66, 19), (300, 64, 20), (228, 6, 22), (280, 2, 26), (182, 34, 9)]
    U = np.zeros((H, W), bool)
    for cx, cy, r in big: U |= ellipse(cx, cy, r, r * 0.92)
    r = np.random.default_rng(31)
    ys, xs = np.nonzero(ndi.binary_dilation(U, iterations=2))
    k = r.choice(len(xs), size=len(xs) // 11, replace=False)
    clumps = sorted(zip(xs[k], ys[k]), key=lambda p: p[1])
    ls = np.array([SUNX - 250.0, SUNY - 40.0]); ls /= np.linalg.norm(ls)
    cm = np.zeros((H, W), bool); val = np.zeros((H, W))
    BC = np.array(big, float)
    for (x, y) in clumps:
        dd = np.hypot(BC[:, 0] - x, BC[:, 1] - y) / BC[:, 2]
        j = int(np.argmin(dd))
        if dd[j] > 1.08: continue
        rx, ry = r.uniform(2.6, 4.6), r.uniform(2.2, 3.8)
        x0, x1 = int(max(0, x - rx - 1)), int(min(W, x + rx + 2)); y0, y1 = int(max(0, y - ry - 1)), int(min(H, y + ry + 2))
        sx, sy = XX[y0:y1, x0:x1], YY[y0:y1, x0:x1]
        m = ((sx - x) / rx) ** 2 + ((sy - y) / ry) ** 2 <= 1
        nbx, nby = (sx - BC[j, 0]) / BC[j, 2], (sy - BC[j, 1]) / BC[j, 2]
        rad = np.clip(np.hypot(nbx, nby), 0, 1)
        lit_big = nbx * ls[0] + nby * ls[1]
        nsx, nsy = (sx - x) / rx, (sy - y) / ry
        lit_s = nsx * ls[0] + nsy * ls[1]
        v = 0.36 + 0.24 * lit_big + 0.14 * lit_s - 0.14 * (1 - rad) + r.uniform(-0.03, 0.03)
        val[y0:y1, x0:x1][m] = v[m]; cm[y0:y1, x0:x1] |= m
    # buracos de céu
    for cx, cy, rr in [(222, 52, 1.4), (284, 46, 1.5), (306, 40, 1.3), (268, 76, 1.2)]:
        cm &= ~ellipse(cx, cy, rr, rr)
    idx = np.digitize(val, [0.2, 0.33, 0.46, 0.58])
    paint_idx(cm, idx, CAN)
    nx, ny, dt = normais(cm, 1.4)
    b = borda(cm)
    f = nx * ls[0] + ny * ls[1]
    quebra = noise(3, 33) > 0.35
    put(b & (f > 0.45) & quebra, G[4]); put(b & (f > 0.7) & quebra, G[5]); put(b & (f > 0.85) & (YY > 60) & quebra, SKY[6])
    put(b & (f < -0.3), DEEP)
    return cm

# ---------------------------------------------------------------- 5. cavaleiro (ossos -> peças)
BONES = {
    'topo_cabeca': (241, 121), 'queixo': (239, 128), 'fossa_pescoco': (243, 131), 'ombro': (243, 133),
    'cotovelo': (235, 139), 'pulso': (228, 133), 'mao': (225, 136),
    'ombro_tras': (241, 134), 'cotovelo_tras': (238, 144), 'pulso_tras': (230, 147),
    'pelve': (241, 146), 'base_pelve': (243, 149), 'coluna_meio': (245, 140),
    'joelho': (230, 137), 'tornozelo': (223, 147), 'dedos': (218, 149),
    'joelho_tras': (229, 140), 'tornozelo_tras': (220, 147), 'dedos_tras': (215, 149),
}
OSSOS = [('topo_cabeca', 'queixo'), ('queixo', 'fossa_pescoco'), ('fossa_pescoco', 'coluna_meio'), ('coluna_meio', 'base_pelve'),
         ('fossa_pescoco', 'ombro'), ('ombro', 'cotovelo'), ('cotovelo', 'pulso'), ('pulso', 'mao'),
         ('ombro_tras', 'cotovelo_tras'), ('cotovelo_tras', 'pulso_tras'),
         ('pelve', 'joelho'), ('joelho', 'tornozelo'), ('tornozelo', 'dedos'),
         ('pelve', 'joelho_tras'), ('joelho_tras', 'tornozelo_tras'), ('tornozelo_tras', 'dedos_tras')]
CABECA = 7    # px; 7,5 cabeças => 52 px em pé
LDK = np.array([SUNX - 236.0, SUNY - 136.0]); LDK /= np.linalg.norm(LDK)   # para o sol: esquerda e um pouco acima

HEAD = {  # perfil virado para a esquerda; x 237..244, y 121..128
    121: '..rrhhh.',
    122: '.rhhhhhh',
    123: '.tshhhhh',
    124: '.tesshhh',
    125: 'tssssEhh',
    126: '.tsssk h'.replace(' ', 'h'),
    127: '.tskkk..',
    128: '..tkk...',
}
HEAD_C = {'h': BARK[1], 'r': BARK[4], 't': SKIN[3], 's': SKIN[1], 'S': SKIN[2], 'k': SKIN[0], 'e': STEEL[0], 'E': SKIN[2]}

def tonalizar(mask, ramp, cuts, narrow=False):
    nx, ny, dt = normais(mask)
    edge = np.exp(-(dt - 1) / 1.7)
    edge2 = np.exp(-(dt - 1) / 3.0)
    lit = np.clip(nx * LDK[0] + ny * LDK[1], 0, 1)
    fill = np.clip(-ny, 0, 1)
    # posição na peça ao longo da direção oposta ao sol: massa de sombra no lado de trás da peça
    proj = -(XX * LDK[0] + YY * LDK[1])
    if mask.any():
        lo, hi = proj[mask].min(), proj[mask].max(); t = np.clip((proj - lo) / max(hi - lo, 1e-6), 0, 1)
    else:
        t = np.zeros((H, W))
    v = 0.44 + 0.5 * edge * lit ** 1.3 + 0.16 * edge2 * fill - 0.16 * t
    idx = np.digitize(v, cuts)
    if narrow: idx = np.clip(idx, 1, 2)
    return idx, nx, ny

class Cavaleiro:
    def __init__(self, dry=False, clip=None):
        self.union = np.zeros((H, W), bool)
        self.parts = []; self.dry = dry; self.clip = clip
    def peca(self, nome, mask, ramp, cuts, narrow=False, contorno_interno=True):
        if self.clip is not None: mask = mask & self.clip
        if self.dry:
            self.union |= mask; self.parts.append((nome, mask)); return
        idx, nx, ny = tonalizar(mask, ramp, cuts, narrow)
        prev = self.union.copy()
        paint_idx(mask, idx, ramp)
        if contorno_interno:
            b = borda(mask)
            touch = b & ndi.binary_dilation(prev & ~mask, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
            put(touch & (nx * LDK[0] + ny * LDK[1] < 0.25), STEEL[0])
        self.union |= mask
        self.parts.append((nome, mask))

def limpar_silhueta(U, proteger):
    """remove pontas de 1 px e cantos convexos em L da borda (doubles), sem tocar na cabeça desenhada à mão"""
    U = U.copy()
    for _ in range(2):
        p = np.pad(U, 1)
        n4 = [p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]]   # cima, baixo, esq, dir
        cnt = sum(n.astype(int) for n in n4)
        up, dn, lf, rt = n4
        canto = (cnt == 2) & ((up & lf) | (up & rt) | (dn & lf) | (dn & rt))
        ponta = cnt <= 1
        rm = U & (canto | ponta) & ~proteger
        rm &= ~(YY >= 148)          # mantém a base apoiada no chão
        U &= ~rm
    return U

def tirar_doubles(O):
    """remove o pixel de canto de cada L (A-B-C com B redundante) numa linha de 1 px"""
    O = O.copy(); ys, xs = np.nonzero(O)
    for y, x in zip(ys, xs):
        if not O[y, x]: continue
        g = lambda yy, xx: 0 <= yy < H and 0 <= xx < W and O[yy, xx]
        for dy, dx in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
            if g(y, x + dx) and g(y + dy, x) and not g(y + dy, x + dx):
                O[y, x] = False; break
    return O

def _montar(K):
    B = BONES
    sc = [0.27, 0.33, 0.72]                # aço (rampa K1..K4): K1 fundo de dobra, K2 massa de sombra, K3 base (reflete o céu), K4 recorte
    st = STEEL[1:]
    # braço de trás e perna de trás (quase todo coberto)
    K.peca('braco_tras', capsule(B['ombro_tras'], B['cotovelo_tras'], 2.0) | capsule(B['cotovelo_tras'], B['pulso_tras'], 1.8)
           | ellipse(*B['pulso_tras'], 1.8, 1.6), st, sc)
    K.peca('coxa_tras', capsule(B['pelve'], B['joelho_tras'], 3.0, 2.6), st, sc)
    K.peca('canela_tras', capsule(B['joelho_tras'], B['tornozelo_tras'], 2.4, 2.0), st, sc)
    K.peca('pe_tras', poly([(222, 145), (223, 149), (214, 149), (215, 147), (218, 146)]), st, sc)
    # tronco: tabardo vermelho
    torso = poly([(241, 130), (245, 130), (247, 134), (247, 140), (248, 146), (247, 149), (236, 149), (236, 146), (237, 141), (237, 136), (239, 132)])
    K.peca('tabardo', torso, TAB, [0.25, 0.35, 0.72])
    if not K.dry:
        cinto = torso & (YY == 142) & K.clip
        put(cinto, BARK[2]); put(cinto & (XX <= 238), BARK[3])
    K.peca('gorjal', poly([(240, 129), (244, 128), (245, 131), (240, 131)]), st, sc, narrow=True)
    # cabeça (desenhada pixel a pixel por cima do esqueleto)
    hm = np.zeros((H, W), bool)
    for y, row in HEAD.items():
        for i, ch in enumerate(row):
            if ch == '.': continue
            x = 237 + i; hm[y, x] = True
            if not K.dry: img[y, x] = hx(HEAD_C[ch])
    K.union |= hm; K.parts.append(('cabeca', hm))
    # perna da frente
    K.peca('coxa', capsule(B['pelve'], B['joelho'], 3.3, 2.8), st, sc)
    K.peca('aba_tabardo', poly([(241, 141), (237, 139), (234, 141), (237, 144), (241, 146)]), TAB, [0.25, 0.35, 0.72])
    K.peca('canela', capsule(B['joelho'], B['tornozelo'], 2.6, 2.1), st, sc)
    K.peca('joelheira', ellipse(B['joelho'][0] - 0.5, B['joelho'][1], 2.4, 2.4), st, [0.33, 0.52, 0.66])
    K.peca('pe', poly([(225, 145), (226, 149), (217, 149), (218, 147), (221, 146)]), st, sc)
    # braço da frente apoiado no joelho
    K.peca('ombreira', ellipse(243.5, 133, 3.6, 3.0), st, [0.33, 0.52, 0.66])
    K.peca('braco', capsule(B['ombro'], B['cotovelo'], 2.3, 2.0), st, sc)
    K.peca('cotoveleira', ellipse(*B['cotovelo'], 2.0, 2.0), st, sc)
    K.peca('antebraco', capsule(B['cotovelo'], B['pulso'], 2.0, 1.8), st, sc)
    K.peca('manopla', capsule(B['pulso'], B['mao'], 1.8, 1.5), st, sc, narrow=True)
    return hm

def cavaleiro():
    D = Cavaleiro(dry=True); hm = _montar(D)
    clip = limpar_silhueta(D.union, hm)
    K = Cavaleiro(clip=clip); hm = _montar(K)
    # contorno seletivo: borda do lado oposto ao sol e de baixo = cor de contorno; lado do sol = recorte
    U = K.union
    nx, ny, dt = normais(U, 1.2)
    b = borda(U)
    f = nx * LDK[0] + ny * LDK[1]
    hm_b = b & hm
    Oall = tirar_doubles((b & (f < 0.1) & ~hm) | (hm_b & (f < -0.2)))
    put(Oall & ~hm, STEEL[0]); put(Oall & hm, BARK[0])
    # brilhos especulares pontuais (reflexo quente do sol baixo)
    for x, y in [(241, 131), (228, 135)]:
        if U[y, x]: put((XX == x) & (YY == y), SKY[7])
    return K

def espada():
    m = np.zeros((H, W), bool)
    for i in range(0, 21):
        y = 147 - i; x = int(round(257 - 4 * i / 20))
        put((XX == x) & (YY == y), STEEL[3]); put((XX == x + 1) & (YY == y), STEEL[2])
        m[y, x] = m[y, x + 1] = True
    g = (XX >= 250) & (XX <= 257) & (YY == 126); put(g, STEEL[3]); put(g & (XX >= 255), STEEL[2]); m |= g
    put((XX >= 251) & (XX <= 256) & (YY == 127) & ~m, STEEL[0])
    gr = (XX >= 252) & (XX <= 253) & (YY >= 121) & (YY <= 125); put(gr, BARK[1]); put(gr & (XX == 252), BARK[3]); m |= gr
    po = (XX >= 252) & (XX <= 253) & (YY == 120); put(po, STEEL[3]); put((XX == 252) & (YY == 120), STEEL[4]); m |= po
    return m

def elmo():
    m = ellipse(209.5, 145.2, 4.6, 4.0) & (YY <= 149)
    idx, nx, ny = tonalizar(m, STEEL[1:], [0.35, 0.58, 0.75])
    paint_idx(m, idx, STEEL[1:])
    put(m & (YY == 145) & (XX >= 206) & (XX <= 211), STEEL[0])          # viseira
    put(m & (YY == 146) & (XX >= 207) & (XX <= 210) & ((XX % 2) == 0), STEEL[0])
    b = borda(m); put(b & (nx * LDK[0] + ny * LDK[1] < 0.1), STEEL[0])
    put((XX == 207) & (YY == 142), SKY[7])
    return m

def borboleta(U):
    # azul, pousada no dorso da manopla: chegou porque o cavaleiro está imóvel há muito tempo
    cx = 226
    top = int(np.nonzero(U[:, cx - 1:cx + 2].any(1))[0].min())     # dorso da mão/antebraço nessa coluna
    yb = top - 1
    for (dx, dy, c) in [(-1, -1, BUT_L), (1, -1, BUT_L), (-1, 0, FLOR['azul'][0]), (0, 0, STEEL[0]), (1, 0, FLOR['azul'][0])]:
        img[yb + dy, cx + dx] = hx(c)
    return (cx, yb)

def limpar_chuvisco(proteger):
    """pixel solto em área plana (os 8 vizinhos iguais entre si e diferentes dele) vira a cor da área, exceto o que é
    intencional: flores, janelas acesas, borboleta e peças do cavaleiro/espada"""
    c = np.round(img).astype(int); code = c[..., 0] * 65536 + c[..., 1] * 256 + c[..., 2]
    p = np.pad(code, 1, mode='edge')
    nb = [p[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
    flat = np.all([n == nb[0] for n in nb], 0) & (nb[0] != code)
    keep = proteger.copy()
    for cor in [x for pr in FLOR.values() for x in pr] + [SKY[6], BUT_L]:
        v = hx(cor).astype(int); keep |= (c == v).all(-1)
    alvo = flat & ~keep
    img[alvo] = img[np.clip(YY[alvo] - 1, 0, H - 1), XX[alvo]]
    return int(alvo.sum())

# ---------------------------------------------------------------- composição
def main():
    ceu()
    hill = fundo()
    cast = castelo()
    vil = vila()
    pm, pd, pu, phw, pside, pc, pucurve = caminho_geom()
    sh, sombra_arv = sombras(147)
    chao(sh, pm, pd, pu, phw, pside)
    caminho(pm, pd, pu, phw, pside, sh)
    arvores_meio()
    cerca(pc, pucurve)
    pin = pm & (pd < phw - 1.2)
    laminas(sh, HORIZ, 147, 41, skip=pin)
    flores(sh, HORIZ, 147, 51, skip=pm)
    tm = arvore()
    cm = copa()
    laminas(sh, 147, 149, 42, skip=pin)
    sw = espada()
    hel = elmo()
    K = cavaleiro()
    pos_borboleta = borboleta(K.union)
    print('borboleta em', pos_borboleta)
    laminas(sh, 149, H + 4, 43, skip=pin)
    flores(sh, 149, H, 52, skip=pm, dens=1.0)
    limpar_chuvisco(K.union | sw)
    out = np.clip(np.round(img), 0, 255).astype(np.uint8)
    Image.fromarray(out, 'RGB').save(OUT / 'cena.png')
    Image.fromarray(out, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(OUT / 'cena_x4.png')
    np.savez_compressed(OUT / 'mascaras.npz', **{'peca_' + n: m for n, m in K.parts}, cavaleiro=K.union, tronco=tm, copa=cm, colina=hill, castelo=cast, vila=vil,
                        caminho=pm, espada=sw, elmo=hel, sombra=sh)
    # camada de ossos (guia) sobre a cena
    ov = Image.fromarray(out, 'RGB').convert('RGB'); d = ImageDraw.Draw(ov)
    for a, b in OSSOS: d.line([BONES[a], BONES[b]], fill=(255, 0, 255))
    for p in BONES.values(): d.point(p, fill=(0, 255, 255))
    ov.save(OUT / 'ossos.png')
    crop = ov.crop((200, 112, 270, 154)).resize((70 * 8, 42 * 8), Image.NEAREST); crop.save(OUT / 'ossos_x8.png')
    bones_only = Image.new('RGB', (W, H), (0, 0, 0)); d2 = ImageDraw.Draw(bones_only)
    for a, b in OSSOS: d2.line([BONES[a], BONES[b]], fill=(255, 0, 255))
    bones_only.save(OUT / 'camada_bones.png')
    print('cores:', len(np.unique(out.reshape(-1, 3), axis=0)), 'paleta:', len(PALETA))

if __name__ == '__main__':
    main()
