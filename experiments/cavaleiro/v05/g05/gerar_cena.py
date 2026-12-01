"""Cena: cavaleiro escorado na árvore, campo de flores esmeralda, caminho até a vila e castelo na colina.

Roteiro escolhido: variante 2 (seed 205) — câmera baixa, camadas quase de parallax, luz filtrada pelas folhas,
paleta análoga fria, personagem grande virado para a esquerda, detalhe: trepadeira florida subindo pela espada
cravada no chão.

Uso: python -I gerar_cena.py   (gera cena.png, cena_x4.png, ossos_x4.png, painel_x3.png, camadas de checagem)
"""
import os, json, math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(205)

# ---------------------------------------------------------------- paleta mestre (escuro -> claro em cada rampa)
PAL = {
    'sky':    ['#4e6aac', '#6683c0', '#86a2d2', '#a9c2e2', '#cbdcec'],
    'cloud':  ['#bccde8', '#e6eef6'],
    'hill':   ['#4f7894', '#5f8ba2', '#729db0', '#88b0bc'],
    'castle': ['#617498', '#7589a6', '#93a7c0'],
    'roof':   ['#6e6290'],
    'mfar':   ['#4f8f86', '#68a592'],
    'mmid':   ['#2f6e5c', '#3d8667', '#529e72'],
    'grass':  ['#0e3a32', '#145440', '#1b6e4e', '#24895a', '#33a868', '#5ccb84'],
    'path':   ['#8f9090', '#b0aa9e', '#d2c9b6'],
    'bark':   ['#211c28', '#382d3a', '#52434e', '#726064'],
    'leaf':   ['#0f2f30', '#164538', '#1f6048', '#2e7c55', '#4c9c60'],
    'steel':  ['#151a28', '#2e3850', '#4e5c7c', '#7a8bad', '#b2c2dc', '#ffffff'],
    'crim':   ['#3e0c1c', '#6e1628', '#a42438', '#d84a52'],
    'skin':   ['#6a4244', '#a46c58', '#d69c7c'],
    'hair':   ['#3a2c38'],
    'flv':    ['#6a44b0', '#b898ec'],
    'flb':    ['#2c58c8', '#6a9af2'],
    'flm':    ['#b0347e', '#ee78b4'],
    'fly':    ['#dcb23a', '#fff0a0'],
    'out':    ['#0a1418'],
}
COLORS, IDX = [], {}
for k, v in PAL.items():
    IDX[k] = []
    for h in v:
        rgb = tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))
        if rgb not in COLORS:
            COLORS.append(rgb)
        IDX[k].append(COLORS.index(rgb))
COLORS = np.array(COLORS, np.uint8)


def c(name, i):
    r = IDX[name]
    return r[max(0, min(len(r) - 1, i))]


img = np.zeros((H, W), np.int32)
YY, XX = np.mgrid[0:H, 0:W]
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
BY = BAYER[YY % 4, XX % 4]
LIGHT = np.array([0.6, -0.62, 0.5]); LIGHT /= np.linalg.norm(LIGHT)   # alto à DIREITA (padrão quebrado)


def noise(scale, seed, shape=(H, W)):
    r = np.random.default_rng(seed).random(shape)
    n = ndi.gaussian_filter(r, scale)
    n = (n - n.min()) / (np.ptp(n) + 1e-9)
    return n


def ramp_by_quantiles(v, mask, fracs):
    """Atribui níveis 0..len(fracs)-1 por quantis acumulados de v dentro da máscara (frações escuro->claro)."""
    out = np.zeros(v.shape, np.int32)
    vals = v[mask]
    if vals.size == 0:
        return out
    cum = np.cumsum(fracs)[:-1] / np.sum(fracs)
    th = np.quantile(vals, cum)
    out[mask] = np.searchsorted(th, vals)
    return out


def normals(mask, round_r=4.0, extra=None):
    d = ndi.distance_transform_edt(mask)
    h = np.sqrt(np.clip(d / round_r, 0, 1)) * round_r
    if extra is not None:
        h = h + extra
    h = ndi.gaussian_filter(h, 0.8)
    gy, gx = np.gradient(h)
    n = np.stack([-gx, -gy, np.full_like(gx, 0.55)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n


def lit(mask, round_r=4.0, extra=None):
    return normals(mask, round_r, extra) @ LIGHT


def capsule(p0, p1, r0, r1):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0; L2 = max(d @ d, 1e-9)
    t = np.clip(((XX - p0[0]) * d[0] + (YY - p0[1]) * d[1]) / L2, 0, 1)
    px, py = p0[0] + t * d[0], p0[1] + t * d[1]
    r = r0 + (r1 - r0) * t
    return (XX - px) ** 2 + (YY - py) ** 2 <= r ** 2


def ellipse(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1


def poly(pts):
    from PIL import ImageDraw
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=1)
    return np.array(m, bool)


def line_mask(pts, width=1):
    from PIL import ImageDraw
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).line([tuple(p) for p in pts], fill=1, width=width)
    return np.array(m, bool)


def edge(mask):
    return mask & ~ndi.binary_erosion(mask)


# ================================================================ 1. céu (gradiente com dithering ordenado)
HORIZ = 104
t = np.clip(YY / HORIZ, 0, 1) ** 0.9 * (len(PAL['sky']) - 1)
lo = np.floor(t).astype(int); fr = t - lo
chk = ((XX + YY) % 2 == 0)
dith = (fr > 0.3) & (fr < 0.7)                         # xadrez 50% só na faixa de transição entre tons
sky_lvl = np.where(dith, np.where(chk, lo + 1, lo), np.where(fr >= 0.5, lo + 1, lo))
img[:] = np.array(IDX['sky'])[np.clip(sky_lvl, 0, 4)]

# nuvens: massas com lado de luz à direita/alto, sombra embaixo
cloud = np.zeros((H, W), bool)
for cx, cy, rx, ry in [(40, 22, 26, 6), (62, 18, 16, 6), (24, 26, 14, 4), (140, 34, 30, 5), (160, 30, 14, 5),
                       (118, 36, 12, 3), (205, 16, 18, 4), (90, 52, 22, 3), (105, 50, 10, 3),
                       (20, 50, 18, 2.5), (128, 22, 16, 3), (150, 19, 9, 2.5), (8, 16, 14, 3), (40, 54, 12, 2), (160, 52, 20, 2.5), (185, 56, 14, 2), (130, 57, 10, 2)]:
    cloud |= ellipse(cx, cy, rx, ry)
cloud &= noise(2.0, 7) + (1 - np.abs(YY - 30) / 60) * 0.3 > 0.38
cloud = ndi.binary_opening(cloud, iterations=1)
vcl = lit(cloud, 3.0)
lvl = ramp_by_quantiles(vcl, cloud, [0.3, 0.45, 0.25])
img[cloud & (lvl == 0)] = c('sky', 3)
img[cloud & (lvl == 1)] = c('cloud', 0)
img[cloud & (lvl == 2)] = c('cloud', 1)

# bando de pássaros ao longe (1-2 px, cor de sombra da nuvem)
for (bx, by) in [(150, 30), (156, 27), (161, 31), (145, 26), (166, 28), (120, 14), (126, 16)]:
    img[by, bx - 1] = c('sky', 0); img[by, bx + 1] = c('sky', 0); img[by + 1, bx] = c('sky', 0)

# ================================================================ 2. colina + castelo (plano mais distante)
hx = np.arange(W)
ridge = 104 - 64 * np.exp(-((hx - 92) / 62.0) ** 2) - 6 * np.exp(-((hx - 190) / 30) ** 2)
ridge += (noise(3, 11, (1, W))[0] - 0.5) * 3
hill = YY >= ridge[None, :]
hill &= YY < HORIZ + 4
vh = lit(hill, 14.0)
lvh = ramp_by_quantiles(vh, hill, [0.22, 0.33, 0.30, 0.15])
img[hill] = np.array(IDX['hill'])[lvh[hill]]
# estrutura própria: divisas de campos e sebes na encosta (1 tom), bosques em tufos de 2 px
# parcelas de lavoura alternando 1 tom (massas, sem textura pixel a pixel)
parc = hill & (YY > ridge[None, :] + 8)
rv = np.random.default_rng(13)
seeds = np.stack([rv.uniform(0, 220, 46), rv.uniform(40, 106, 46)], 1)
dd = (XX[..., None] - seeds[:, 0]) ** 2 + (2.2 * (YY[..., None] - seeds[:, 1])) ** 2   # parcelas achatadas pela perspectiva
pid_ = np.argmin(dd, -1) % 4
img[parc & (pid_ == 0) & (lvh > 0)] = np.array(IDX['hill'])[np.clip(lvh - 1, 0, 3)][parc & (pid_ == 0) & (lvh > 0)]
img[parc & (pid_ == 2) & (lvh < 3)] = np.array(IDX['hill'])[np.clip(lvh + 1, 0, 3)][parc & (pid_ == 2) & (lvh < 3)]
for k, (x0, x1, y) in enumerate([(30, 70, 84), (110, 160, 80), (20, 60, 94), (120, 175, 92), (70, 120, 99), (150, 200, 98),
                                 (60, 90, 66), (100, 128, 64), (40, 80, 74), (115, 150, 71), (5, 40, 100), (170, 215, 102), (8, 50, 82), (140, 185, 84), (55, 100, 87), (95, 140, 77)]):
    xs = np.arange(x0, x1)
    ys = (y + 2 * np.sin(xs / 9 + k)).astype(int)
    ok = hill[ys, xs]
    img[ys[ok], xs[ok]] = np.array(IDX['hill'])[np.clip(lvh[ys[ok], xs[ok]] - 1, 0, 3)]   # sebe: 1 degrau abaixo do local
for (bx, by) in [(44, 78), (48, 79), (135, 74), (140, 75), (66, 90), (155, 86), (28, 88), (172, 94), (100, 92),
                 (58, 70), (125, 68), (82, 82), (110, 86), (36, 96), (190, 99), (14, 98), (160, 96), (75, 96), (205, 101), (20, 84), (92, 78), (148, 80), (120, 82), (176, 88)]:
    m = ellipse(bx, by, 2.2, 1.6) & hill
    img[m] = c('hill', 0)
    img[m & (XX >= bx) & (YY <= by)] = c('hill', 1)

# castelo no topo: muralha com ameias, torres, torre de menagem
top = int(ridge[92])
castle = np.zeros((H, W), bool)
shade_c = np.zeros((H, W), bool)
wall_y = top - 3
castle |= (XX >= 68) & (XX <= 118) & (YY >= wall_y) & (YY <= top + 4)
merl = (XX >= 68) & (XX <= 118) & (YY == wall_y - 1) & (XX % 2 == 0)
castle |= merl
towers = [(66, 72, wall_y - 9), (87, 99, wall_y - 20), (114, 120, wall_y - 8), (78, 83, wall_y - 5), (104, 109, wall_y - 6)]
for x0, x1, ytop in towers:
    castle |= (XX >= x0) & (XX <= x1) & (YY >= ytop) & (YY <= top + 4)
    castle |= (XX >= x0 - 1) & (XX <= x1 + 1) & (YY == ytop) | ((XX >= x0 - 1) & (XX <= x1 + 1) & (YY == ytop - 1) & ((XX - x0) % 2 == 0))
    w = x1 - x0
    shade_c |= (XX >= x0) & (XX <= x0 + w // 2) & (YY >= ytop) & (YY <= top + 4)
castle &= YY <= ridge[None, :] + 4
img[castle] = c('castle', 2)
img[castle & shade_c] = c('castle', 1)
img[castle & (YY >= wall_y) & (YY <= top + 4) & ~shade_c & (XX < 87)] = c('castle', 1)
# telhados cônicos das torres grandes e janelas
for x0, x1, ytop in towers[:3]:
    cx = (x0 + x1) / 2; hgt = 5 if x1 - x0 < 8 else 7
    roofm = poly([(x0 - 1, ytop - 1), (x1 + 1, ytop - 1), (cx, ytop - 1 - hgt)])
    img[roofm] = c('roof', 0)
    img[roofm & (XX < cx)] = c('castle', 0)
for (wx, wy) in [(69, wall_y - 5), (92, wall_y - 14), (95, wall_y - 9), (117, wall_y - 4), (93, wall_y - 3)]:
    img[wy, wx] = c('castle', 0)
img[top + 1, 98:101] = c('castle', 0)      # portão

# ================================================================ 3. chão: três rampas com névoa contínua (dithering)
ground = YY >= HORIZ
z = np.clip((YY - HORIZ) / (H - HORIZ), 0, 1)            # 0 = horizonte, 1 = frente
lev = z ** 0.8 * 2.0
lo = np.floor(lev).astype(int); fr = lev - lo
gd = (fr > 0.3) & (fr < 0.7)                            # névoa: dithering só na faixa de encontro
rsel = np.clip(np.where(gd, np.where(fr > BY, lo + 1, lo), np.where(fr >= 0.5, lo + 1, lo)), 0, 2)       # 0 mfar, 1 mmid, 2 grass
# textura em células que crescem com a distância (1 px longe, 2 meio, 3+ perto)
tex = np.zeros((H, W))
for y in range(HORIZ, H):
    s = 0.4 + 2.2 * z[y, 0] ** 1.3
    tex[y] = 0
tex_far = ndi.gaussian_filter(np.random.default_rng(21).random((H, W)), (0.9, 4.0)); tex_far = (tex_far - tex_far.min()) / np.ptp(tex_far); tex_mid = noise(0.75, 22); tex_near = noise(2.0, 23)
wz = z
tex = np.where(wz < 0.35, tex_far, np.where(wz < 0.65, tex_mid, tex_near))
# luz geral do campo: ondulação suave, mais clara para a direita/alto (luz) e escura sob a copa
undul = noise(10, 24)
for name, k in [('mfar', 0), ('mmid', 1), ('grass', 2)]:
    m = ground & (rsel == k)
    n = len(PAL[name])
    v = 0.55 * tex + 0.45 * undul
    lv = ramp_by_quantiles(v, m, {0: [0.78, 0.22], 1: [0.3, 0.4, 0.3]}.get(k, [0.08, 0.17, 0.27, 0.27, 0.16, 0.05]))
    if k == 2:
        lv = np.clip(lv + 1, 0, n - 1)
    img[m] = np.array(IDX[name])[lv[m]]

# sebes e árvores isoladas no meio-campo (estrutura, diminuindo com a distância)
for (x0, x1, y, hh) in [(0, 60, 108, 1), (40, 110, 113, 2), (175, 240, 110, 1), (0, 45, 120, 2), (250, 320, 116, 2)]:
    xs = np.arange(x0, x1)
    bump = (noise(1.5, x0 + y, (1, x1 - x0))[0] > 0.45).astype(int)
    for i, xx in enumerate(xs):
        for d in range(hh + bump[i]):
            img[y - d, xx] = c('mmid', 0) if d == 0 else c('mfar', 0)
        img[y - hh - bump[i] + 1, xx] = c('mmid', 1) if xx > (x0 + x1) / 2 else img[y - hh - bump[i] + 1, xx]
def small_tree(x, y, r, near):
    tr = 'mmid'
    canopy = ellipse(x, y - r - 1, r, r * 0.9)
    trunk = (XX == x) & (YY >= y - r) & (YY <= y)
    img[trunk] = c('bark', 2)
    vv = lit(canopy, r)
    lv = ramp_by_quantiles(vv, canopy, [0.35, 0.4, 0.25])
    img[canopy] = np.array(IDX[tr])[lv[canopy]]
    sh = ellipse(x - r * 0.8, y + 0.5, r * 1.1, 0.8) & ~canopy & ~trunk   # sombra projetada à esquerda
    img[sh] = c('mmid', 0) if near else c('mfar', 0)
for (x, y, r) in [(30, 112, 2), (60, 110, 1.6), (190, 112, 2), (215, 109, 1.5), (12, 122, 3), (296, 118, 3)]:
    small_tree(x, y, r, y > 115)

# ================================================================ 4. vila no pé da colina
village_base = HORIZ + 1
houses = [(108, 6, 4), (116, 5, 3), (123, 7, 5), (132, 5, 3), (139, 6, 4), (147, 5, 4), (155, 7, 3), (164, 5, 3), (171, 6, 4), (128, 4, 2)]
for (x, w, hgt) in houses:
    yb = village_base + (1 if x % 3 == 0 else 0)
    wall = (XX >= x) & (XX < x + w) & (YY > yb - hgt) & (YY <= yb)
    img[wall] = c('castle', 2)
    img[wall & (XX < x + w // 2)] = c('castle', 1)       # lado de sombra (esquerda)
    cx = x + (w - 1) / 2
    roofm = poly([(x - 1, yb - hgt + 1), (x + w, yb - hgt + 1), (cx, yb - hgt - 2 - w // 4)])
    img[roofm] = c('roof', 0)
    img[roofm & (XX < cx)] = c('castle', 0)
    img[yb, x + w // 2] = c('castle', 0)               # porta
    img[yb + 1, x - 1:x + w] = c('mfar', 0)            # oclusão de contato na base
# campanário
img[(XX >= 150) & (XX <= 152) & (YY >= village_base - 12) & (YY <= village_base - 3)] = c('castle', 2)
img[(XX == 150) & (YY >= village_base - 12) & (YY <= village_base - 3)] = c('castle', 1)
img[poly([(149, village_base - 12), (153, village_base - 12), (151, village_base - 18)])] = c('roof', 0)

# ================================================================ 5. caminho: estreita até a vila (continuidade)
path = np.zeros((H, W), bool)
pc = []
for y in range(village_base + 1, 162):
    tt = (y - village_base) / (162 - village_base)
    cx = 152 + 52 * tt ** 1.4 - 14 * math.sin(tt * math.pi * 1.2)
    w = 0.8 + 15 * tt ** 1.6
    pc.append((y, cx, w))
    xs = np.arange(int(cx - w), int(cx + w) + 1)
    xs = xs[(xs >= 0) & (xs < W)]
    path[y, xs] = True
# borda irregular perto, lisa longe
jag = noise(0.8, 31) > 0.62
path &= ~(edge(path) & jag & (YY > 130))
vp = noise(1.0, 32) * 0.5 + (XX / W) * 0.5
lp = ramp_by_quantiles(vp, path, [0.25, 0.5, 0.25])
# longe: só o tom do meio (névoa), perto: 3 tons
lp = np.where(YY < 118, 1, lp)
img[path] = np.array(IDX['path'])[lp[path]]
# sulcos de roda perto
for (y, cx, w) in pc:
    if y > 125 and w > 6:
        for off in (-0.45, 0.45):
            xx = int(round(cx + off * w))
            if path[y, xx] and (y % 3):
                img[y, xx] = c('path', 0)
# cerca ao longo do caminho, diminuindo com a distância (segundo elemento de continuidade)
for (y, cx, w) in pc[::1]:
    tt = (y - village_base) / (162 - village_base)
    if y % max(2, int(2 + 7 * tt)) == 0 and 108 < y < 150:
        px = int(cx - w - 3 - 3 * tt)
        hgt = max(1, int(1 + 6 * tt))
        img[y - hgt:y + 1, px] = c('bark', 2) if tt > 0.4 else c('castle', 1)
        if tt > 0.4:
            img[y - hgt, px] = c('bark', 3)
rails = []
for i in range(len(pc) - 1):
    y, cx, w = pc[i]
    tt = (y - village_base) / (162 - village_base)
    if 108 < y < 150:
        px = int(cx - w - 3 - 3 * tt)
        hgt = max(1, int(1 + 6 * tt))
        rails.append((px, y - int(hgt * 0.6)))
for (a, b) in zip(rails[:-1], rails[1:]):
    if abs(a[0] - b[0]) <= 2:
        ys = sorted([a[1], b[1]])
        tt = (a[1] - village_base) / 60
        img[a[1], min(a[0], b[0]):max(a[0], b[0]) + 1] = c('bark', 1) if tt > 0.45 else c('castle', 1)

# ================================================================ 6. árvore (segundo plano, à DIREITA)
trunk = poly([(250, 162), (255, 152), (257, 135), (256, 118), (259, 95), (263, 70), (262, 50), (266, 30), (264, 12),
              (280, 12), (283, 34), (285, 60), (284, 85), (287, 110), (289, 135), (292, 150), (302, 162)])
branch1 = capsule((268, 46), (232, 22), 4, 2.2) | capsule((232, 22), (205, 14), 2.2, 1.4)
branch2 = capsule((282, 40), (306, 18), 3.5, 2)
roots = capsule((254, 158), (244, 163), 3, 1.5) | capsule((294, 158), (306, 163), 3, 1.5)
treem = trunk | branch1 | branch2 | roots
ridges = (noise(0.7, 41) > 0.6) & treem
vt = lit(treem, 8.0) + 0.25 * noise(1.0, 42)
lt = ramp_by_quantiles(vt, treem, [0.22, 0.38, 0.28, 0.12])
img[treem] = np.array(IDX['bark'])[lt[treem]]
# fissuras verticais da casca (1 tom abaixo)
for x in range(252, 300, 4):
    ys = np.arange(40, 158)
    xs = (x + 1.5 * np.sin(ys / 7 + x)).astype(int) + ((ys - 40) * (x - 270) / 500).astype(int)
    ok = trunk[ys, xs] & ~edge(trunk)[ys, xs] & (rng.random(ys.size) > 0.25)
    img[ys[ok], xs[ok]] = np.array(IDX['bark'])[np.clip(lt[ys[ok], xs[ok]] - 1, 0, 3)]
# contorno do tronco: lado da luz com o tom mais escuro do material, sombra com a cor de contorno
te = edge(treem)
nt = normals(treem, 8.0)
img[te & ((nt @ LIGHT) > 0.35)] = c('bark', 0)
img[te & ((nt @ LIGHT) <= 0.35)] = c('out', 0)

# copa: aglomerados de folhas, buracos de céu, lado de luz à direita/alto
canopy = np.zeros((H, W), bool)
rc = np.random.default_rng(51)
blobs = []
for _ in range(70):
    bx = rc.uniform(170, 330); by = rc.uniform(-8, 46 - 0.18 * (330 - bx) * 0.2)
    r = rc.uniform(5, 11)
    blobs.append((bx, by, r))
blobs += [(272, 30, 10), (288, 38, 9), (256, 36, 9), (300, 30, 10), (266, 16, 10), (284, 14, 10), (244, 26, 9)]
for (bx, by, r) in blobs:
    canopy |= ellipse(bx, by, r, r * 0.8)
canopy &= (noise(1.2, 52) > 0.28) | (ellipse(274, 26, 22, 18))
canopy = ndi.binary_closing(canopy, iterations=1)
holes = ndi.binary_erosion(canopy, iterations=3) & (noise(1.6, 53) > 0.82)
canopy &= ~holes
# volume por aglomerado: cada blob sombreado como esfera
vcan = np.full((H, W), -1.0)
for (bx, by, r) in blobs:
    m = ellipse(bx, by, r, r * 0.8) & canopy
    nx, ny = (XX - bx) / r, (YY - by) / (r * 0.8)
    nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
    v = (nx * LIGHT[0] + ny * LIGHT[1] + nz * LIGHT[2]) - 0.25 * (by / 50)
    vcan = np.where(m & (v > vcan), v, vcan)
vcan += 0.35 * noise(0.7, 54)
lc = ramp_by_quantiles(vcan, canopy, [0.14, 0.26, 0.28, 0.22, 0.10])
img[canopy] = np.array(IDX['leaf'])[lc[canopy]]
ce = edge(canopy) & (YY > 2)
img[ce & (lc <= 1)] = c('out', 0)
# folhas soltas penduradas na borda de baixo da copa (célula 2 px)
for _ in range(140):
    x = int(rc.uniform(172, 320)); ys = np.where(canopy[:, x])[0]
    if ys.size:
        y = ys.max() + 1
        if y < H - 2:
            img[y, x] = c('leaf', 2); img[y + 1, x] = c('leaf', 1)

# ================================================================ 7. sombra da copa no chão + manchas de luz
shade_g = ellipse(262, 168, 82, 24) & ground
dapple_g = noise(1.6, 61) > 0.70
gm = shade_g & ~dapple_g & (rsel == 2)
# sombra: desce 2 tons dentro da rampa do chão
inv = {v: i for i, v in enumerate(IDX['grass'])}
cur = img.copy()
for y, x in zip(*np.where(gm)):
    if cur[y, x] in inv:
        img[y, x] = IDX['grass'][max(0, inv[cur[y, x]] - 2)]
pm = shade_g & ~dapple_g & path
invp = {v: i for i, v in enumerate(IDX['path'])}
for y, x in zip(*np.where(pm)):
    if cur[y, x] in invp:
        img[y, x] = IDX['path'][max(0, invp[cur[y, x]] - 1)] if invp[cur[y, x]] > 0 else IDX['grass'][2]

# ================================================================ 8. cavaleiro (ossos -> peças -> sombreamento)
J = {  # juntas (camada bones), coordenadas da cena
    'topo': (243, 96), 'cabeca': (243, 103), 'queixo': (240, 110), 'pescoco': (246, 114),
    'ombro_p': (243, 118), 'cotovelo_p': (230, 135), 'pulso_p': (215, 127), 'mao_p': (210, 130),
    'ombro_l': (248, 117), 'cotovelo_l': (255, 135), 'pulso_l': (249, 150),
    'cintura': (240, 139), 'pelve': (237, 150),
    'quadril_p': (235, 150), 'joelho_p': (214, 131), 'tornozelo_p': (205, 153), 'dedos_p': (196, 156),
    'quadril_l': (239, 153), 'joelho_l': (213, 141), 'tornozelo_l': (197, 157), 'dedos_l': (189, 159),
}
BONES = [('topo', 'queixo'), ('pescoco', 'cintura'), ('cintura', 'pelve'),
         ('ombro_p', 'cotovelo_p'), ('cotovelo_p', 'pulso_p'), ('pulso_p', 'mao_p'),
         ('ombro_l', 'cotovelo_l'), ('cotovelo_l', 'pulso_l'),
         ('quadril_p', 'joelho_p'), ('joelho_p', 'tornozelo_p'), ('tornozelo_p', 'dedos_p'),
         ('quadril_l', 'joelho_l'), ('joelho_l', 'tornozelo_l'), ('tornozelo_l', 'dedos_l'),
         ('pescoco', 'ombro_p'), ('pescoco', 'topo')]
dapple_k = noise(1.3, 71) > 0.62          # manchas de luz entre as folhas sobre o cavaleiro
knight = np.zeros((H, W), bool)
piece_id = np.zeros((H, W), np.int32)
pieces = []                                  # (nome, máscara, rampa)


def add_piece(name, mask, ramp, fracs, round_r=3.0, outline_inner=True, bias=None):
    global knight
    vis = mask.copy()
    v = lit(mask, round_r)
    v = v + 0.55 * dapple_k                  # luz filtrada
    if bias is not None:
        v = v + bias
    lv = ramp_by_quantiles(v, vis, fracs)
    img[vis] = np.array(IDX[ramp])[lv[vis]]
    if outline_inner:   # contorno interno sobre peças de trás: tom mais escuro do próprio material
        ov = edge(vis) & knight
        img[ov] = c(ramp, 0)
    knight |= vis
    pieces.append((name, vis, ramp))
    piece_id[vis] = len(pieces)


S6 = [0.20, 0.30, 0.22, 0.13, 0.12, 0.03]
# braço de trás (quase todo oculto) e perna de trás
add_piece('braco_tras', capsule(J['ombro_l'], J['cotovelo_l'], 4, 3.5) | capsule(J['cotovelo_l'], J['pulso_l'], 3.5, 3), 'steel', [0.3, 0.35, 0.25, 0.1, 0, 0], bias=-0.4)
add_piece('coxa_tras', capsule(J['quadril_l'], J['joelho_l'], 6, 4.5), 'steel', [0.25, 0.3, 0.25, 0.15, 0.05, 0], bias=-0.3)
add_piece('canela_tras', capsule(J['joelho_l'], J['tornozelo_l'], 4, 3.2), 'steel', [0.25, 0.3, 0.25, 0.15, 0.05, 0], bias=-0.3)
add_piece('pe_tras', capsule(J['tornozelo_l'], J['dedos_l'], 3.2, 2.2), 'steel', [0.3, 0.35, 0.25, 0.1, 0, 0], bias=-0.3)
# tronco (couraça) com peito projetado para a frente (esquerda)
torso = capsule(J['pescoco'], J['cintura'], 9.5, 7.5) | ellipse(240, 125, 8, 9)
add_piece('couraca', torso, 'steel', S6, round_r=5)
# faixa carmesim na cintura com a ponta caindo
sash = capsule((232, 139), (249, 141), 2.2, 2.2) | capsule((234, 141), (229, 150), 1.6, 1.0)
add_piece('faixa', sash, 'crim', [0.2, 0.35, 0.35, 0.1], round_r=2)
# fauld / tassets sobre a pelve
add_piece('fraldao', capsule((240, 143), J['pelve'], 7.5, 7) & (YY >= 142), 'steel', S6, round_r=4)
# perna da frente
add_piece('coxa_frente', capsule(J['quadril_p'], J['joelho_p'], 6.5, 5), 'steel', S6, round_r=4)
add_piece('canela_frente', capsule(J['joelho_p'], J['tornozelo_p'], 4.5, 3.5), 'steel', S6, round_r=3)
add_piece('joelheira', ellipse(J['joelho_p'][0] - 1, J['joelho_p'][1], 4.5, 4), 'steel', S6, round_r=3)
add_piece('pe_frente', capsule(J['tornozelo_p'], J['dedos_p'], 3.5, 2.3), 'steel', S6, round_r=2)
# gorjal, cabeça, cabelo
add_piece('gorjal', capsule((245, 110), J['pescoco'], 4, 5), 'steel', S6, round_r=3)
# cabeça: sprite desenhado à mão mais abaixo (depois do contorno); aqui só reservo a máscara
# braço da frente: ombreira, braço, cotoveleira, antebraço, manopla caída sobre o joelho
add_piece('braco_frente', capsule(J['ombro_p'], J['cotovelo_p'], 4.5, 4), 'steel', S6, round_r=3)
add_piece('antebraco', capsule(J['cotovelo_p'], J['pulso_p'], 4, 3.4), 'steel', S6, round_r=3)
add_piece('cotoveleira', ellipse(J['cotovelo_p'][0], J['cotovelo_p'][1], 3.5, 3.5), 'steel', S6, round_r=2)
add_piece('manopla', capsule(J['pulso_p'], J['mao_p'], 3.2, 2.6) | capsule(J['mao_p'], (209, 134), 2.2, 1.6), 'steel', S6, round_r=2)
add_piece('ombreira', ellipse(244, 117, 7, 5.5) & (YY <= 122) | (ellipse(243, 121, 6.5, 3) & (YY > 120)), 'steel', S6, round_r=4)

# lames (frisos) das peças articuladas: tom mais escuro da peça, recortado pela máscara da peça
for name, m, ramp in pieces:
    if name == 'ombreira':
        for yy in (119, 121):
            l = m & (YY == yy) & ~edge(m)
            img[l] = c('steel', 1)
    if name == 'fraldao':
        l = m & (YY == 147) & ~edge(m)
        img[l] = c('steel', 1)
    if name == 'coxa_frente':
        a = np.array(J['quadril_p']); b = np.array(J['joelho_p'])
        for tt in (0.35, 0.65):
            p = a + (b - a) * tt
            l = m & (np.abs((XX - p[0]) * (b - a)[0] + (YY - p[1]) * (b - a)[1]) < 9) & ~edge(m)
            img[l] = c('steel', 1)

# buracos pequenos entre peças (folgas de 1-10 px) viram junta escura da armadura
gaps = ndi.binary_fill_holes(knight) & ~knight
lab_, ng_ = ndi.label(gaps)
for i_ in range(1, ng_ + 1):
    g_ = lab_ == i_
    if g_.sum() <= 12:
        img[g_] = c('steel', 0); knight |= g_; piece_id[g_] = piece_id[ndi.binary_dilation(g_) & knight & ~g_].max()
# contorno seletivo da silhueta do cavaleiro
ke = edge(knight)
nk = normals(knight, 5.0)
lit_side = (nk @ LIGHT) > 0.3
for y, x in zip(*np.where(ke)):
    pid = piece_id[y, x]
    if lit_side[y, x] and pid:
        img[y, x] = c(pieces[pid - 1][2], 0) if pieces[pid - 1][2] != 'steel' else c('steel', 1)
    else:
        img[y, x] = c('out', 0)
# luz de recorte (rim) no topo do ombro/elmo do lado da luz dentro das manchas
rim = ndi.binary_erosion(knight) & ~ndi.binary_erosion(knight, iterations=2) & lit_side & dapple_k & (piece_id > 0)
for y, x in zip(*np.where(rim)):
    if pieces[piece_id[y, x] - 1][2] == 'steel':
        img[y, x] = c('steel', 4)
# brilhos especulares pontuais (branco só aqui)
for (x, y) in [(238, 122), (219, 130), (226, 132), (214, 131), (241, 145)]:
    if knight[y, x]:
        img[y, x] = c('steel', 5)

# cabeça de perfil virada para a esquerda, desenhada à mão (14 px: topo 96, olho 103, nariz 105-106, boca 108, queixo 109)
# luz do alto à direita: topo/direita do cabelo claros, frente do rosto e mandíbula na sombra
HEAD = [
    "....oooooo....",
    "...oHHHHHHoo..",
    "..oHHHHHHHhho.",
    "..oHHHHHHHHhho",
    "..odssHHHHHHho",
    "..odSSHHHHHHho",
    "..oHHSsHHHHHho",
    "..odeSsSHHHHHo",
    ".odsSSsSsHHHo.",
    "odssSSSsdsHHo.",
    "odsssSssdsHo..",
    ".oodsssssdo...",
    "..oddsssdo....",
    "..odsssddo....",
    "...ooodddo....",
]
HMAP = {'o': c('out', 0), 'H': c('hair', 0), 'h': c('bark', 3), 'S': c('skin', 2), 's': c('skin', 1), 'd': c('skin', 0), 'e': c('out', 0)}
head = np.zeros((H, W), bool)
for r, row in enumerate(HEAD):
    for q, ch in enumerate(row):
        if ch != '.':
            img[96 + r, 235 + q] = HMAP[ch]
            head[96 + r, 235 + q] = True
knight |= head

# ================================================================ 9. espada cravada com trepadeira florida + elmo
sword_x = 183
blade = (XX >= sword_x) & (XX <= sword_x + 1) & (YY >= 122) & (YY <= 158)
img[blade & (XX == sword_x)] = c('steel', 2)
img[blade & (XX == sword_x + 1)] = c('steel', 4)
img[121, sword_x - 4:sword_x + 6] = c('steel', 3); img[120, sword_x - 4:sword_x + 6] = c('steel', 2)
img[121, sword_x - 4] = c('out', 0); img[121, sword_x + 5] = c('steel', 1)
img[113:120, sword_x:sword_x + 2] = c('bark', 1); img[113:120, sword_x + 1] = c('bark', 2)   # punho de couro
img[111:113, sword_x - 1:sword_x + 3] = c('steel', 3); img[111, sword_x + 2] = c('steel', 4)  # pomo
img[110, sword_x:sword_x + 2] = c('out', 0)
for y in range(111, 159):
    for xx in (sword_x - 1, sword_x + 2):
        if img[y, xx] not in IDX['steel'] and y < 158 and not (113 <= y < 120):
            img[y, xx] = c('out', 0)
# trepadeira: espiral verde subindo pela lâmina, com flores rosa e azuis (detalhe narrativo)
vine = []
for y in range(158, 112, -1):
    xx = sword_x + (1 if math.sin(y / 2.2) > 0 else 0) + (-1 if math.sin(y / 2.2) < -0.7 else 0) + (2 if math.sin(y / 2.2) > 0.7 else 0)
    vine.append((xx, y))
for (xx, y) in vine:
    if y > 118:
        img[y, xx] = c('grass', 3) if math.sin(y / 2.2) > 0 else c('grass', 2)
for (xx, y, col) in [(sword_x - 1, 150, 'flm'), (sword_x + 2, 143, 'flb'), (sword_x - 1, 136, 'flm'), (sword_x + 2, 129, 'flv'),
                     (sword_x - 1, 124, 'flm'), (sword_x + 3, 117, 'flb'), (sword_x - 2, 119, 'fly')]:
    img[y, xx] = c(col, 1); img[y + 1, xx] = c(col, 0)
    img[y, xx + (1 if xx > sword_x else -1)] = c('grass', 3)
# folhas na guarda (aglomerado)
img[119, sword_x + 4] = c('grass', 4); img[119, sword_x - 3] = c('grass', 3); img[118, sword_x - 3] = c('grass', 4)
# elmo no chão junto à raiz, com pluma carmesim
helm = ellipse(268, 156, 7, 6) & (YY <= 160)
vh2 = lit(helm, 3) + 0.4 * dapple_k
lh = ramp_by_quantiles(vh2, helm, [0.12, 0.22, 0.28, 0.24, 0.12, 0.02])
img[helm] = np.array(IDX['steel'])[lh[helm]]
img[156, 262:268] = c('out', 0)          # fresta da viseira
img[158, 263:267] = c('steel', 0); img[152:156, 268] = c('steel', 4)  # crista com brilho
img[edge(helm) & ((normals(helm, 3) @ LIGHT) <= 0.3)] = c('out', 0)
img[edge(helm) & ((normals(helm, 3) @ LIGHT) > 0.3)] = c('steel', 1)
plume = capsule((269, 150), (276, 144), 2.2, 1.4) | capsule((276, 144), (283, 147), 1.4, 0.8)
vpl = lit(plume, 2) + 0.4 * dapple_k
lpl = ramp_by_quantiles(vpl, plume, [0.2, 0.35, 0.35, 0.1])
img[plume] = np.array(IDX['crim'])[lpl[plume]]
img[160, 263:274] = c('grass', 0)        # oclusão de contato

# ================================================================ 10. sombras projetadas e oclusão de contato no chão
# luz do alto à direita: sombra vai para a esquerda; no chão sombreado vira o tom mais escuro
contact = np.zeros((H, W), bool)
contact |= ellipse(236, 158, 13, 1.6)
contact |= ellipse(200, 158, 7, 1.2) | ellipse(191, 161, 6, 1.2)
contact |= capsule((182, 159), (172, 162), 1, 1)            # sombra da espada para a esquerda
contact |= ellipse(275, 163, 26, 1.5)                        # base do tronco
contact &= ~knight & ~treem & ~helm & ground
img[contact & ~path] = c('grass', 0)
img[contact & path] = c('path', 0)

# ================================================================ 11. primeiro plano: tufos 3 px, flores grandes multicoloridas
# tufos de grama: célula cresce com a proximidade; desenhados de trás para a frente
rt = np.random.default_rng(81)
flowers_cols = ['flv', 'flb', 'flm', 'fly', 'flv', 'flm', 'flb']
pts = []
for _ in range(2600):
    y = int(rt.uniform(HORIZ + 4, H + 3)); x = int(rt.uniform(-2, W + 2))
    pts.append((y, x))
pts.sort()
for (y, x) in pts:
    zz = np.clip((y - HORIZ) / (H - HORIZ), 0, 1)
    if rt.random() > 0.04 + 0.96 * zz ** 1.05:
        continue
    if 0 <= y < H and 0 <= x < W and (path[y, x] and zz < 0.8):
        continue
    if 0 <= y < H and 0 <= x < W and (knight[min(y, H - 1), x] or treem[y, x]) and y < 158:
        continue
    s = 1 + int(zz * 3.2)                        # 1..4 px
    in_shade = 0 <= y < H and 0 <= x < W and shade_g[y, x] and not dapple_g[y, x]
    if zz < 0.35:
        ramp = 'mfar'
    elif zz < 0.6:
        ramp = 'mmid'
    else:
        ramp = 'grass'
    nr = len(PAL[ramp])
    for k in range(s):
        for dx in (-1, 0, 1) if s >= 3 else (0,):
            yy = y - k - (1 if dx == 0 else 0) * (k > 0) * 0
            xx = x + dx * (k // 2 + (1 if s >= 3 and k == s - 1 else 0))
            if 0 <= yy < H and 0 <= xx < W and not knight[yy, xx] and not (treem[yy, xx] and yy < 160):
                lvl = min(nr - 1, (k * nr) // max(s, 1) + (1 if ramp == 'grass' else 0))
                if in_shade:
                    lvl = max(0, lvl - 2)
                img[yy, xx] = c(ramp, lvl)
    # flor: probabilidade e tamanho crescem com a proximidade
    if rt.random() < 0.10 + 0.25 * zz and not in_shade or (in_shade and rt.random() < 0.06):
        col = flowers_cols[rt.integers(len(flowers_cols))]
        fy = y - s
        if zz < 0.35:
            if 0 <= fy < H and 0 <= x < W and not knight[fy, x]:
                img[fy, x] = c('fly', 1) if rt.random() < 0.3 else c('cloud', 0)
                if fy + 1 < H: img[fy + 1, x] = c('mfar', 0)     # haste
        elif zz < 0.65:
            if 0 <= fy < H and 0 <= x < W and not knight[fy, x]:
                img[fy, x] = c(col, 1)
                if fy + 1 < H:
                    img[fy + 1, x] = c(col, 0)
        else:
            # flor em cruz de 3-5 px: pétalas (tom claro, lado da luz) + miolo amarelo
            r = 1 if zz < 0.85 else 2
            for (dx, dy) in [(0, -1), (-1, 0), (1, 0), (0, 1)] + ([(-1, -1), (1, -1), (1, 1), (-1, 1)] if r == 2 else []):
                for m in range(1, r + 1 if (dx == 0 or dy == 0) else 2):
                    xx, yy = x + dx * m, fy + dy * m
                    if 0 <= yy < H and 0 <= xx < W and not knight[yy, xx]:
                        img[yy, xx] = c(col, 1) if (dx >= 0 and dy <= 0) else c(col, 0)
            if 0 <= fy < H and 0 <= x < W and not knight[fy, x]:
                img[fy, x] = c('fly', 0) if col != 'fly' else c('crim', 3)
            if fy + r + 1 < H and 0 <= x < W:
                img[min(H - 1, fy + r + 1), x] = c('grass', 2)

# capim alto da frente cruzando a borda de baixo (moldura viva, sobreposição com o plano do cavaleiro)
for x0 in list(range(4, 320, 9)):
    x = x0 + int(rt.integers(-3, 4)); hgt = int(rt.integers(8, 16)); lean = rt.uniform(-0.35, 0.35)
    for k in range(hgt):
        yy = H - 1 - k; xx = int(round(x + lean * k * k / hgt))
        if 0 <= xx < W:
            sh = shade_g[min(yy, H - 1), xx] and not dapple_g[min(yy, H - 1), xx]
            lvl = 2 + (3 * k) // hgt
            img[yy, xx] = c('grass', max(0, lvl - (2 if sh else 0)))

# pétalas levadas pelo vento perto do cavaleiro (2 tons, sem alfa)
for (x, y, col) in [(222, 112, 'flm'), (214, 106, 'flv'), (205, 114, 'flm'), (199, 104, 'flb')]:
    img[y, x] = c(col, 1)

# ================================================================ limpeza: órfãos em área plana (chuvisco) viram a cor vizinha
# (preserva janelas do castelo e o rosto, que são pixels únicos intencionais)
keep = np.zeros((H, W), bool); keep[10:50, 60:126] = True; keep |= knight
pad = np.pad(img, 1, mode='edge')
nb = [pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
orf = np.all([n != img for n in nb], 0) & np.all([n == nb[0] for n in nb], 0) & ~keep
img[orf] = nb[0][orf]
print('órfãos removidos:', int(orf.sum()))

# ================================================================ saída
rgb = COLORS[img]
Image.fromarray(rgb, 'RGB').save(os.path.join(OUT, 'cena.png'))
Image.fromarray(rgb, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, 'cena_x4.png'))

# camada bones e overlay
bones = Image.fromarray(rgb, 'RGB').convert('RGBA').resize((W * 4, H * 4), Image.NEAREST)
from PIL import ImageDraw
d = ImageDraw.Draw(bones)
for a, b in BONES:
    pa, pb = np.array(J[a]) * 4 + 2, np.array(J[b]) * 4 + 2
    d.line([tuple(pa), tuple(pb)], fill=(255, 40, 200, 255), width=2)
for k, p in J.items():
    q = np.array(p) * 4 + 2
    d.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], outline=(255, 255, 0, 255), width=2)
# linha de ação: cabeça -> pescoço -> pelve
d.line([tuple(np.array(J['cabeca']) * 4), tuple(np.array(J['pescoco']) * 4), tuple(np.array(J['cintura']) * 4), tuple(np.array(J['pelve']) * 4)],
       fill=(0, 255, 255, 255), width=3)
bones.crop((170 * 4, 88 * 4, 300 * 4, 170 * 4)).save(os.path.join(OUT, 'ossos_x4.png'))
bmask = np.zeros((H, W), np.uint8)
bl = Image.fromarray(bmask); bd = ImageDraw.Draw(bl)
for a, b in BONES:
    bd.line([J[a], J[b]], fill=255, width=1)
Image.fromarray(np.dstack([np.array(bl)] * 3 + [np.array(bl)]).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'bones_layer.png'))
json.dump({'juntas': J, 'ossos': BONES}, open(os.path.join(OUT, 'ossos.json'), 'w'), ensure_ascii=False, indent=1)
np.save(os.path.join(OUT, '_mascara_cavaleiro.npy'), knight)
print('cores na paleta mestre:', len(COLORS))
