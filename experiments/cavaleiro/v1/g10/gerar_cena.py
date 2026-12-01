"""Gera a cena do cavaleiro sentado sob a árvore (pixel art, paleta indexada).

Uso: python -I gerar_cena.py   (escreve cena.png, cena_x4.png e paineis na pasta do script)
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 256, 160
rng = np.random.default_rng(10)

# ---------------------------------------------------------------- paleta mestre
PAL_HEX = {
    'ol': '1b1626',
    # céu
    's0': '3f6fb6', 's1': '5c8fd0', 's2': '86b2e2', 's3': 'b6d4ee',
    'c0': 'dfeaf6', 'c1': 'f4f8fc',
    # colina distante (fria, dessaturada)
    'hd': '345b60', 'h0': '4d7d78', 'h1': '6a9a86', 'h2': '8db69a',
    # castelo
    'kd': '3a3d55', 'k0': '5b6079', 'k1': '7f86a0', 'k2': 'a9b0c6',
    # vila
    'r0': '8a4a4e', 'r1': 'b0665c', 'w0': 'b9a88f', 'w1': 'd9ccb0',
    # campo intermediário
    'm0': '3f8a55', 'm1': '5aa860', 'm2': '86c46a',
    # grama esmeralda (primeiro plano)
    'e0': '0c3f34', 'e1': '116b4c', 'e2': '1a9563', 'e3': '35c07f', 'e4': '7fe3a8',
    # caminho
    'p0': '7a5a3e', 'p1': 'a37d55', 'p2': 'c8a477',
    # casca / couro
    'b0': '2e1e1f', 'b1': '4b3027', 'b2': '6e4a33', 'b3': '96693f',
    # folhas
    'l0': '143a2e', 'l1': '1f5a36', 'l2': '2f7d3a', 'l3': '57a043', 'l4': '93c75a',
    # aço
    'a0': '2a2f45', 'a1': '4a536f', 'a2': '74809c', 'a3': 'a8b5cb', 'a4': 'e6edf5',
    # tabardo
    't0': '5a1a2a', 't1': '8f2632', 't2': 'c23a3a', 't3': 'e0644a',
    # pele
    'k_s0': '8a5040', 'k_s1': 'c8845e', 'k_s2': 'eab38a',
    # ouro
    'g0': '9a6a1e', 'g1': 'd9a83a', 'g2': 'f5dc7a',
    # flores
    'v0': '6a4aa8', 'v1': '9a7ad8', 'fp': 'f08ab0',
}
NAMES = list(PAL_HEX)
IDX = {n: i for i, n in enumerate(NAMES)}
PAL = np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for h in PAL_HEX.values()], np.uint8)


def C(n):
    return IDX[n]


img = np.zeros((H, W), np.int16)
knight = np.zeros((H, W), bool)       # máscara do personagem (para os checks)
material = np.full((H, W), -1, np.int16)  # id do material por pixel do cavaleiro
MAT = {}

yy, xx = np.mgrid[0:H, 0:W]


# ---------------------------------------------------------------- primitivas
def poly(pts):
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
    return np.array(im, bool)


def circle(cx, cy, r):
    return (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r


def ellipse(cx, cy, rx, ry):
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1


def capsule(p0, p1, r):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0
    t = ((xx - p0[0]) * d[0] + (yy - p0[1]) * d[1]) / max(d @ d, 1e-9)
    t = np.clip(t, 0, 1)
    px, py = p0[0] + t * d[0], p0[1] + t * d[1]
    return (xx - px) ** 2 + (yy - py) ** 2 <= r * r


def sample(mask, dx, dy):
    """mask amostrada em (x+dx, y+dy); fora da tela = False."""
    out = np.zeros_like(mask)
    H_, W_ = mask.shape
    ys = slice(max(0, -dy), H_ - max(0, dy))
    xs = slice(max(0, -dx), W_ - max(0, dx))
    yd = slice(max(0, dy), H_ - max(0, -dy))
    xd = slice(max(0, dx), W_ - max(0, -dx))
    out[ys, xs] = mask[yd, xd]
    return out


def shade(mask, ramp, s=2, h=1, outline=True, spec=None, matname=None, is_knight=False):
    """Sombreamento direcional, luz no alto à esquerda.

    ramp = [tom mais escuro (contorno do lado da luz), sombra, base, luz]
    s = largura da massa de sombra (px), h = largura do highlight (px).
    """
    dark, shad, base, lite = [C(r) for r in ramp]
    m = mask
    out = np.full(m.shape, base)
    if h > 0:
        hl = m & ~sample(m, -h, -h)
        out[hl] = lite
    if s > 0:
        sh = m & ~sample(m, s, s)
        out[sh] = shad
    if outline:
        er = ndi.binary_erosion(m, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]], border_value=0)
        edge = m & ~er
        out_down = ~sample(m, 0, 1) | ~sample(m, 1, 0)
        out_up = ~sample(m, 0, -1) | ~sample(m, -1, 0)
        lit_edge = edge & out_up & ~out_down
        out[edge] = C('ol')
        out[lit_edge] = dark
    if spec is not None:
        for (x, y) in spec:
            if m[y, x]:
                out[y, x] = C('a4')
    img[m] = out[m]
    if is_knight:
        knight[m] = True
        if matname is not None:
            MAT.setdefault(matname, len(MAT))
            material[m] = MAT[matname]
    return out


def put(x, y, n):
    if 0 <= x < W and 0 <= y < H:
        img[y, x] = C(n)


# ---------------------------------------------------------------- céu
HORIZ = 96
bands = ['s0', 's1', 's2', 's3']
edges = [0, 22, 46, 70, HORIZ]
for i, n in enumerate(bands):
    img[edges[i]:edges[i + 1], :] = C(n)
# transição por dithering xadrez (2 linhas) entre faixas
for i in range(1, 4):
    y = edges[i]
    for dy in (-1,):
        row = y + dy
        img[row, (np.arange(W) + row) % 2 == 0] = C(bands[i])
    row = y
    img[row, (np.arange(W) + row) % 2 == 0] = C(bands[i - 1])


def cloud(cx, cy, parts):
    m = np.zeros((H, W), bool)
    for dx, dy, rx, ry in parts:
        m |= ellipse(cx + dx, cy + dy, rx, ry)
    m &= yy < cy + 3  # base achatada
    lo = m & ~sample(m, 0, -2) | (m & (yy >= cy + 1))
    img[m] = C('c0')
    top = m & ~sample(m, -1, -2)
    img[top] = C('c1')
    img[m & (yy >= cy + 1)] = C('s3')
    return lo


cloud(120, 18, [(0, 0, 14, 5), (-10, 2, 9, 3), (8, -3, 8, 5), (16, 1, 8, 3)])
cloud(224, 30, [(0, 0, 12, 4), (-8, 1, 7, 3), (7, -2, 7, 4)])
cloud(168, 10, [(0, 0, 8, 3), (6, -1, 5, 3)])

# ---------------------------------------------------------------- colinas distantes
# colina baixa à esquerda (mais distante, mais fria)
far = (yy > HORIZ - 10 + 4 * np.cos((xx - 70) / 30.0)) & (yy < HORIZ + 2)
img[far] = C('h1')
img[far & ~sample(far, 0, -1)] = C('h2')

# colina principal do castelo
hc, hp = 186, 50
d = np.abs(xx - hc).astype(float)
prof = (HORIZ + 4) - (HORIZ + 4 - hp) * np.exp(-(d / 54.0) ** 2.4)
hill = (yy >= np.round(prof)) & (yy < HORIZ + 4)
img[hill] = C('h0')
# luz pela esquerda: posição relativa dentro da largura da colina em cada linha (domo)
u = np.zeros((H, W))
for y in range(H):
    xsr = np.where(hill[y])[0]
    if len(xsr):
        u[y] = (xx[y] - hc) / max((xsr[-1] - xsr[0]) / 2, 1)
chk = (xx + yy) % 2 == 0
lit = hill & (u < -0.30)
img[lit] = C('h1')
img[hill & (u >= -0.30) & (u < -0.15) & chk] = C('h1')
img[lit & ~sample(hill, -1, -2)] = C('h2')
img[hill & (u > 0.45)] = C('hd')
img[hill & (u > 0.30) & (u <= 0.45) & chk] = C('hd')
# textura de bosques na colina (manchas de pontos frios)
for _ in range(140):
    x = rng.integers(110, 256)
    y = rng.integers(55, HORIZ)
    if hill[y, x] and y > prof[y, x] + 6:
        img[y, x] = C('hd')
        if x + 1 < W and hill[y, x + 1]:
            img[y, x + 1] = C('hd')
        if y - 1 >= 0 and hill[y - 1, x] and img[y - 1, x] != C('hd'):
            img[y - 1, x] = C('h0') if img[y - 1, x] != C('h0') else C('h1')

# linha de árvores no horizonte à esquerda/centro
for x in range(60, 150):
    hgt = 3 + int(2 * np.sin(x * 0.9) + 2 * np.sin(x * 0.37 + 1))
    for y in range(HORIZ - hgt, HORIZ + 1):
        img[y, x] = C('hd') if (x % 7 > 2 or y > HORIZ - hgt + 1) else C('h0')

# ---------------------------------------------------------------- castelo no topo
def rect(x0, y0, x1, y1, n):
    img[y0:y1 + 1, x0:x1 + 1] = C(n)


def stone_block(x0, y0, x1, y1, lit=True, crenel=True):
    """bloco de pedra com face clara à esquerda e sombra à direita."""
    rect(x0, y0, x1, y1, 'k1')
    w = x1 - x0 + 1
    rect(x0, y0, x0 + max(1, w // 4) - 1, y1, 'k2' if lit else 'k1')
    rect(x1 - max(1, w // 4) + 1, y0, x1, y1, 'k0')
    if crenel:
        for x in range(x0, x1 + 1):
            if (x - x0) % 2 == 1:
                img[y0, x] = img[y0 - 1, x] if y0 > 0 else img[y0, x]
        img[y0 + 1, x0:x1 + 1] = np.where(img[y0 + 1, x0:x1 + 1] == C('k2'), C('k2'), img[y0 + 1, x0:x1 + 1])
    # linhas de fiada (horizontais escuras a cada 4 px, desencontradas)
    for y in range(y0 + 4, y1, 4):
        for x in range(x0 + ((y // 4) % 2) * 2, x1, 4):
            if img[y, x] == C('k1'):
                img[y, x] = C('k0')


top = int(prof[0, hc])
# muralha
stone_block(168, top - 9, 206, top + 3)
# torres laterais
stone_block(164, top - 17, 171, top + 3)
stone_block(203, top - 17, 210, top + 3)
# torre de menagem
stone_block(181, top - 27, 193, top - 9)
# telhado cônico das torres (ardósia = aço escuro)
for (x0, x1, yb) in [(163, 172, top - 18), (202, 211, top - 18)]:
    cx = (x0 + x1) / 2
    for i in range(6):
        y = yb - i
        a = int(round(cx - (x1 - x0) / 2 * (1 - i / 6)))
        b = int(round(cx + (x1 - x0) / 2 * (1 - i / 6)))
        img[y, a:b + 1] = C('a1')
        img[y, a:int(cx)] = C('a2')
# bandeira no topo da menagem
rect(187, top - 34, 187, top - 28, 'kd')
rect(188, top - 34, 191, top - 33, 't2')
rect(188, top - 32, 190, top - 32, 't1')
# portão e janelas
rect(185, top - 3, 189, top + 3, 'kd')
img[top - 4, 186:189] = C('kd')
for (x, y) in [(167, top - 12), (206, top - 12), (186, top - 22), (188, top - 22), (186, top - 15), (188, top - 15),
               (175, top - 4), (199, top - 4)]:
    rect(x, y, x, y + 1, 'kd')
# base do castelo assentada na colina (rochas)
for x in range(162, 213):
    yb = int(round(prof[0, x]))
    for y in range(top + 4, max(yb, top + 4) + 1):
        img[y, x] = C('k0') if (x + y) % 5 else C('kd')
    img[max(yb, top + 4) + 1, x] = C('hd')

# ---------------------------------------------------------------- vila no pé da colina
houses = [  # x, y_base, largura, altura parede, altura telhado
    (128, 95, 7, 4, 4), (137, 94, 9, 5, 4), (148, 95, 6, 4, 3), (160, 93, 8, 5, 4),
    (171, 94, 7, 4, 4), (181, 92, 9, 5, 5), (194, 93, 7, 4, 3), (204, 94, 8, 4, 4),
    (215, 95, 6, 4, 3), (155, 97, 7, 4, 3), (189, 97, 8, 4, 4), (222, 97, 7, 4, 3),
]
# igreja com torre
houses_extra = (165, 98)
for (x, yb, w, hw, hr) in sorted(houses, key=lambda h: h[1]):
    rect(x, yb - hw + 1, x + w - 1, yb, 'w1')
    rect(x + w - 2, yb - hw + 1, x + w - 1, yb, 'w0')
    # telhado de duas águas
    for i in range(hr):
        y = yb - hw - i
        a, b = x - 1 + i, x + w - i
        if a > b:
            break
        img[y, a:b + 1] = C('r0')
        img[y, a:(a + b) // 2 + 1] = C('r1')
    img[yb - hw + 1, x - 1:x + w + 1] = C('r0')
    # porta / janela
    img[yb - 1:yb + 1, x + 2] = C('b1')
    if w >= 7:
        img[yb - 2, x + w - 3] = C('b1')
# torre da igreja
cx, cyb = houses_extra
rect(cx, cyb - 12, cx + 3, cyb, 'w1')
rect(cx + 3, cyb - 12, cx + 3, cyb, 'w0')
for i in range(5):
    img[cyb - 13 - i, cx + i // 2:cx + 4 - (i + 1) // 2] = C('r0')
    img[cyb - 13 - i, cx + i // 2] = C('r1')
img[cyb - 9, cx + 1] = C('kd')

# ---------------------------------------------------------------- campo intermediário
mid = yy >= HORIZ + 1
img[mid] = C('m1')
# faixas onduladas de relevo
wave = HORIZ + 8 + 3 * np.sin(xx / 23.0)
img[mid & (yy < wave)] = C('m2')
img[mid & (yy >= wave) & (yy < wave + 1)] = C('m2')
wave2 = HORIZ + 20 + 3 * np.sin(xx / 17.0 + 2)
img[mid & (yy >= wave2)] = C('m0')
# pontinhos de flores ao longe
for _ in range(220):
    x = rng.integers(0, W)
    y = rng.integers(HORIZ + 3, 128)
    img[y, x] = C(rng.choice(['g2', 'c0', 'fp', 'v1', 't3', 'm2']))

# ---------------------------------------------------------------- caminho até a vila
for y in range(HORIZ - 1, H):
    t = (y - (HORIZ - 1)) / (H - HORIZ)
    cxp = 150 + 34 * t + 14 * np.sin(t * np.pi * 1.4)
    w = 1.0 + 26 * t ** 1.6
    a, b = int(round(cxp - w)), int(round(cxp + w))
    a, b = max(a, 0), min(b, W - 1)
    img[y, a:b + 1] = C('p1')
    # borda direita na sombra, esquerda iluminada
    img[y, a] = C('p2') if t < .3 else C('p0')
    img[y, b] = C('p0')
    if b - a > 6:
        img[y, a + 1:a + 1 + max(1, (b - a) // 5)] = C('p2')
        img[y, b - max(1, (b - a) // 6):b] = C('p0')
        # sulcos de roda (pontos espalhados)
        for k in (0.35, 0.65):
            xr = int(a + k * (b - a))
            if (y + xr) % 3 == 0:
                img[y, xr] = C('p0')
path_mask = np.isin(img, [C('p0'), C('p1'), C('p2')]) & (yy >= HORIZ - 1)

# ---------------------------------------------------------------- árvore (plano do cavaleiro)
GROUND = 132
trunk = poly([(10, GROUND + 1), (16, GROUND - 4), (19, GROUND - 14), (21, 60), (22, 34), (26, 20),
              (32, 20), (35, 34), (37, 60), (38, 76), (41, 100), (42, 118), (45, GROUND - 4), (52, GROUND + 1)])
# galhos
trunk |= capsule((25, 40), (8, 22), 2.2)
trunk |= capsule((33, 44), (52, 26), 2.2)
trunk |= capsule((52, 26), (66, 18), 1.6)
trunk |= capsule((29, 30), (30, 6), 2.0)
tr = shade(trunk, ['b1', 'b0', 'b2', 'b3'], s=4, h=2)
# textura de casca: estrias verticais deslocando para o próximo tom distinto
bark_ramp = ['b0', 'b1', 'b2', 'b3']
for x in range(14, 46):
    for y in range(20, GROUND):
        if trunk[y, x] and ((x * 7 + (y // 5) * 3) % 6 == 0) and (y + x) % 9 < 5:
            cur = NAMES[img[y, x]]
            if cur in bark_ramp and cur != 'b0':
                img[y, x] = C(bark_ramp[bark_ramp.index(cur) - 1])
# buraco de nó
img[86:89, 26] = C('b0'); img[86:89, 27] = C('b0'); img[85, 27] = C('b1')

# copa: aglomerados de folhas
clusters = [(-4, 6, 16), (14, -4, 16), (36, 2, 15), (58, 8, 14), (72, 2, 11), (6, 26, 13), (28, 22, 13),
            (50, 26, 13), (70, 24, 10), (-6, 36, 10), (18, 42, 9), (42, 40, 9), (62, 38, 8), (84, 12, 8)]
canopy = np.zeros((H, W), bool)
for (cx_, cy_, r) in clusters:
    m = circle(cx_, cy_, r)
    # bordas recortadas em folhas
    m &= ~((rng.random((H, W)) < 0.35) & ~ndi.binary_erosion(m, iterations=1))
    canopy |= m
    shade(m, ['l1', 'l1', 'l2', 'l3'], s=int(r * 0.45), h=int(r * 0.3), outline=False)
    # contorno inferior da massa
    low = m & ~sample(m, 0, 1)
    img[low] = C('l0')
    # highlight pontual
    hl = m & ~sample(m, -2, -2) & (rng.random((H, W)) < 0.5)
    img[hl & ~sample(m, -1, -1)] = C('l4')
# textura de folhas: tufos de 2 px no próximo tom distinto
leaf_ramp = ['l0', 'l1', 'l2', 'l3', 'l4']
for _ in range(600):
    x, y = rng.integers(0, 95), rng.integers(0, 52)
    if canopy[y, x] and canopy[min(y + 1, H - 1), x]:
        cur = NAMES[img[y, x]]
        if cur in leaf_ramp and cur != 'l0':
            d = leaf_ramp[leaf_ramp.index(cur) - 1]
            img[y, x] = C(d)
            img[y + 1, x] = C(d)
img[canopy & ~sample(canopy, 0, 1)] = C('l0')

# ---------------------------------------------------------------- grama esmeralda em primeiro plano
FG = 129
fgm = yy >= FG + 2 * np.sin(xx / 13.0)
fgm &= ~(path_mask & (yy < 140))
img[fgm & ~path_mask] = C('e2')
img[fgm & ~path_mask & (yy > 146)] = C('e1')
# sombra projetada da árvore e do cavaleiro (para baixo-direita)
cast = ellipse(54, GROUND + 1, 44, 5) & (yy >= GROUND - 3)
img[cast & fgm & ~path_mask] = C('e1')
img[ellipse(52, GROUND + 1, 30, 3) & fgm & ~path_mask] = C('e0')
# borda do primeiro plano contra o campo
edge_fg = fgm & ~sample(fgm, 0, -1)
img[edge_fg & ~path_mask] = C('e3')

# ---------------------------------------------------------------- escudo (encostado no tronco)
shield = poly([(1, 113), (15, 113), (15, 123), (8, 133), (1, 123)])
shade(shield, ['t1', 't1', 't2', 't3'], s=3, h=1, is_knight=False)
# borda de ouro e cruz
er = ndi.binary_erosion(shield)
rim = er & ~ndi.binary_erosion(er)
img[rim] = C('g1')
img[rim & ~sample(er, 1, 1)] = C('g0')
img[115:129, 7:9] = C('g1'); img[115:129, 8] = C('g0')
img[118:120, 3:13] = C('g1'); img[119, 3:13] = C('g0')
img[118:120, 7:9] = C('g2')

# ---------------------------------------------------------------- cavaleiro
bg_before_knight = img.copy()
STEEL = ['a1', 'a1', 'a2', 'a3']
STEEL_D = ['a0', 'a0', 'a1', 'a2']   # peças mais distantes (perna de trás)
# perna de trás estendida
leg_b = capsule((55, 126), (69, 128), 3.2) | capsule((69, 128), (82, 129), 2.6)
shade(leg_b, STEEL_D, s=2, h=1, matname='aço_trás', is_knight=True)
foot_b = poly([(81, 125), (85, 124), (88, 129), (88, 131), (81, 131)])
shade(foot_b, STEEL_D, s=1, h=1, matname='aço_trás', is_knight=True)

# tronco (couraça)
torso = poly([(43, 106), (51, 104), (56, 107), (58, 113), (57, 120), (58, 127), (57, 131), (45, 131), (44, 124), (42, 114)])
shade(torso, STEEL, s=3, h=1, matname='aço', is_knight=True, spec=[(54, 108), (55, 109)])
# tabardo vermelho sobre o tronco, caindo sobre a coxa
tab = poly([(45, 112), (56, 111), (58, 118), (57, 124), (62, 126), (63, 131), (46, 131), (45, 124)])
shade(tab, ['t1', 't0', 't2', 't3'], s=3, h=1, matname='tabardo', is_knight=True)
# leão/cruz dourada no tabardo
img[116:122, 52] = C('g1'); img[118, 50:55] = C('g1'); img[116, 52] = C('g2')
# cinto
belt = poly([(45, 121), (57, 120), (57, 122), (45, 123)])
shade(belt, ['b2', 'b0', 'b1', 'b2'], s=0, h=0, outline=False, matname='couro', is_knight=True)
img[121, 55:57] = C('g2'); img[122, 55] = C('g0')

# perna da frente, joelho para cima
thigh = capsule((53, 125), (66, 114), 3.6)
shin = capsule((66, 114), (72, 127), 3.0)
shade(thigh, STEEL, s=2, h=1, matname='aço', is_knight=True)
shade(shin, STEEL, s=2, h=1, matname='aço', is_knight=True, spec=[(69, 117)])
foot_f = poly([(69, 126), (74, 126), (79, 129), (79, 131), (69, 131)])
shade(foot_f, STEEL, s=1, h=1, matname='aço', is_knight=True)
# joelheira (poleyn)
knee = circle(66, 114, 2.6)
shade(knee, STEEL, s=1, h=1, matname='aço', is_knight=True, spec=[(65, 113)])

# braço da frente apoiado no joelho
upper = capsule((49, 109), (54, 118), 2.6)
fore = capsule((54, 118), (64, 111), 2.4)
shade(upper, STEEL, s=1, h=1, matname='aço', is_knight=True)
shade(fore, STEEL, s=1, h=1, matname='aço', is_knight=True, spec=[(58, 115)])
hand = poly([(64, 109), (68, 110), (69, 114), (67, 116), (64, 114)])
shade(hand, ['b2', 'b0', 'b1', 'b2'], s=1, h=1, matname='luva', is_knight=True)
# ombreira
pauld = ellipse(48.5, 108.5, 4.6, 3.6)
shade(pauld, STEEL, s=2, h=1, matname='aço', is_knight=True, spec=[(46, 107)])

# gorjal de malha
gorget = poly([(45, 103), (52, 103), (53, 106), (45, 107)])
shade(gorget, ['a1', 'a0', 'a1', 'a2'], s=1, h=0, matname='malha', is_knight=True)
for x in range(45, 53):
    if gorget[105, x] and x % 2 == 0:
        img[105, x] = C('a0')

# elmo (bacinete aberto) — cabeça 8 px
helm = circle(48.5, 99.5, 4.4) | poly([(44, 100), (47, 104), (44, 104)])
shade(helm, STEEL, s=2, h=1, matname='aço', is_knight=True, spec=[(46, 97), (47, 96)])
face = poly([(50, 99), (53, 99), (53, 103), (50, 104)])
shade(face, ['k_s0', 'k_s0', 'k_s1', 'k_s2'], s=1, h=0, outline=False, matname='pele', is_knight=True)
img[100, 52] = C('ol')            # olho
img[99, 51:53] = C('k_s0')        # sobrancelha / sombra da viseira
img[102, 53] = C('k_s1')          # nariz
img[103, 51] = C('k_s0')          # boca
# viseira levantada
visor = poly([(47, 96), (53, 97), (54, 98), (48, 99)])
shade(visor, ['a1', 'a0', 'a2', 'a3'], s=0, h=0, outline=True, matname='aço', is_knight=True)
# penacho vermelho caindo para trás
plume = capsule((47, 95), (43, 94), 1.6) | capsule((43, 94), (39, 98), 1.4) | capsule((39, 98), (38, 101), 1.0)
shade(plume, ['t1', 't0', 't2', 't3'], s=1, h=1, matname='penacho', is_knight=True)

# espada fincada no chão
blade = np.zeros((H, W), bool)
blade[107:132, 92:94] = True
img[107:132, 92] = C('a3'); img[107:132, 93] = C('a1')
img[110:120, 92] = C('a4')
knight[blade] = True
MAT.setdefault('lâmina', len(MAT)); material[blade] = MAT['lâmina']
guard = np.zeros((H, W), bool); guard[105:107, 88:98] = True
img[105, 88:98] = C('g1'); img[106, 88:98] = C('g0'); img[105, 88] = C('g0'); img[105, 97] = C('g0')
grip = np.zeros((H, W), bool); grip[100:105, 92:94] = True
img[100:105, 92] = C('b2'); img[100:105, 93] = C('b1'); img[101, 92] = C('b1'); img[103, 92] = C('b1')
pom = np.zeros((H, W), bool); pom[98:100, 91:95] = True
img[98, 91:95] = C('g1'); img[99, 91:95] = C('g0'); img[98, 91] = C('g2'); img[98, 92] = C('g2')
for m, n in [(guard, 'ouro'), (grip, 'couro'), (pom, 'ouro')]:
    knight[m] = True; MAT.setdefault(n, len(MAT)); material[m] = MAT[n]

# ---------------------------------------------------------------- limpeza da silhueta do cavaleiro
def doubles(m):
    """pixels de borda redundantes em L (canto que pode sair sem quebrar o contorno 8-conexo)."""
    er = ndi.binary_erosion(m, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    e = m & ~er
    out = np.zeros_like(m)
    for dy in (-1, 1):
        for dx in (-1, 1):
            c = e & sample(e, 0, dy) & sample(e, dx, 0) & ~sample(m, 0, -dy) & ~sample(m, -dx, 0)
            out |= c
    return out


# buraco sob o joelho levantado: é a perna de trás na sombra (preenche com o tom mais escuro do aço)
hole = ndi.binary_fill_holes(knight) & ~knight
img[hole] = C('a0'); knight[hole] = True; material[hole] = MAT['aço_trás']
for _ in range(3):
    dbl = doubles(knight)
    if not dbl.any():
        break
    img[dbl] = bg_before_knight[dbl]
    knight[dbl] = False
    material[dbl] = -1

# ---------------------------------------------------------------- tufos de grama sobre a base (integração)
def blade_tuft(x, y, hgt, tones):
    for i in range(hgt):
        if 0 <= y - i < H and 0 <= x < W:
            img[y - i, x] = C(tones[min(i, len(tones) - 1)])


for x in range(0, 120):
    if rng.random() < 0.55:
        y = GROUND + rng.integers(-1, 2)
        if not path_mask[y, x]:
            blade_tuft(x, y, rng.integers(2, 4), ['e1', 'e2', 'e3'])

# ---------------------------------------------------------------- textura da grama e flores (primeiro plano)
grass_ramp = ['e0', 'e1', 'e2', 'e3', 'e4']
for _ in range(1800):
    x = rng.integers(0, W)
    y = rng.integers(FG + 3, H)
    if fgm[y, x] and not path_mask[y, x]:
        hgt = 2 + int((y - FG) / 9)
        cur = NAMES[img[y, x]]
        if cur not in grass_ramp:
            continue
        i = grass_ramp.index(cur)
        tones = [grass_ramp[max(i - 1, 0)], grass_ramp[min(i + 1, 3)]]
        for k in range(hgt):
            yk, xk = y - k, x + (1 if (k == hgt - 1 and x % 2) else 0)
            if 0 <= yk < H and xk < W and fgm[yk, xk] and not path_mask[yk, xk]:
                img[yk, xk] = C(tones[0] if k < hgt // 2 else tones[1])

FLOWERS = [  # pétala clara, pétala escura, miolo
    ('t3', 't2', 'g2'), ('g2', 'g1', 'g0'), ('c1', 'c0', 'g1'), ('v1', 'v0', 'g2'), ('fp', 't2', 'g2'), ('t3', 't1', 'g1'),
]
placed = []
for _ in range(900):
    x = int(rng.integers(2, W - 2))
    y = int(rng.integers(FG + 4, H - 1))
    if not fgm[y, x] or path_mask[max(y - 3, 0):y + 3, max(x - 3, 0):x + 4].any():
        continue
    if knight[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3].any() or trunk[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3].any():
        continue
    depth = (y - FG) / (H - FG)          # 0 = longe, 1 = perto
    big = depth > 0.45
    mind = 5 if big else 3
    if any(abs(x - px) < mind and abs(y - py) < mind for px, py in placed):
        continue
    placed.append((x, y))
    lt, dk, ct = FLOWERS[rng.integers(len(FLOWERS))]
    if big:
        # caule
        for k in range(1, 3 + int(depth * 3)):
            if y + k < H:
                img[y + k, x] = C('e1')
        img[y, x - 1] = C(lt); img[y - 1, x] = C(lt); img[y, x + 1] = C(dk); img[y + 1, x] = C(dk)
        img[y, x] = C(ct)
        if depth > 0.75:
            img[y - 1, x - 1] = C(lt); img[y + 1, x + 1] = C(dk)
            img[y + 1, x - 1] = C(dk) if x % 2 else C(lt)
            img[y - 1, x + 1] = C(lt)
    else:
        img[y, x] = C(lt)
        if rng.random() < 0.5:
            img[y, x + 1] = C(dk)
        if y + 1 < H:
            img[y + 1, x] = C('e1')

# ---------------------------------------------------------------- saída
rgb = PAL[img]
Image.fromarray(rgb, 'RGB').save(os.path.join(OUT, 'cena.png'))
Image.fromarray(rgb, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, 'cena_x4.png'))
np.save(os.path.join(OUT, '_knight_mask.npy'), knight)
np.save(os.path.join(OUT, '_material.npy'), material)
with open(os.path.join(OUT, '_materiais.txt'), 'w') as f:
    for k, v in MAT.items():
        f.write(f'{v}\t{k}\n')
with open(os.path.join(OUT, 'paleta.hex'), 'w') as f:
    f.write('\n'.join(PAL_HEX.values()) + '\n')
print('ok', W, H, 'cores usadas:', len(np.unique(img)), 'de', len(PAL))
