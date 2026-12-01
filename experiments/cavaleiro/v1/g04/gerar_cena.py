"""Gera cena.png: cavaleiro sentado escorado numa arvore, campo florido, vila e castelo.

Uso: python -I gerar_cena.py   (escreve na pasta do script)
Tudo e desenhado por codigo sobre uma imagem de indices de uma paleta mestre unica.
Luz unica: alto a esquerda.
"""
import os
import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 256, 160
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- paleta mestre
PAL = {
    'outline': '1b1f2e',
    # ceu (frio, pouco saturado perto do horizonte)
    'sky0': '4f82cc', 'sky1': '6e9ddc', 'sky2': '93bbe9', 'sky3': 'bcd6f2',
    'cloud0': 'eaf1fa', 'cloud1': 'cfdcee',
    # colinas distantes e colina do castelo (frias, dessaturadas)
    'far0': '9bb6c6', 'far1': '86a3b6',
    'hill0': '8bb39c', 'hill1': '72a08a', 'hill2': '5d8878', 'hill3': '4a6e68',
    # pedra do castelo
    'st0': 'c3c2d2', 'st1': 'a2a1b8', 'st2': '7f7d98', 'st3': '5d5a78',
    'roofb0': '6876a6', 'roofb1': '4c5784',
    # vila
    'wall0': 'e6d8ba', 'wall1': 'bfae90',
    'roof0': 'a85a40', 'roof1': '7e4236',
    # caminho de terra
    'dirt0': 'ead0a0', 'dirt1': 'd2ae78', 'dirt2': 'ab875a', 'dirt3': '81633f',
    # gramado (esmeralda)
    'g1': '125540', 'g2': '177553', 'g3': '1f9a65', 'g4': '2eb878', 'g5': '72d9a0',
    'gfar0': '9ccaa6', 'gfar1': '7fb894',
    # arvore
    'bk0': '2b1d1a', 'bk1': '4a3022', 'bk2': '6b4630', 'bk3': '8c6243', 'bk4': 'ad845c',
    'lf0': '0f3527', 'lf1': '1a553a', 'lf2': '2a7644', 'lf3': '43984f', 'lf4': '7cbf5f',
    # aco (metal: contraste alto)
    'm0': '2c3650', 'm1': '485878', 'm2': '6f84a4', 'm3': 'a3b4cb', 'm4': 'dce5f1', 'spec': 'ffffff',
    # tecido carmesim (foco quente)
    'c0': '561327', 'c1': '8c1d2f', 'c2': 'c2303b', 'c3': 'e5604c',
    # ouro / amarelo
    'au0': '8a5a1a', 'au1': 'd29a2c', 'au2': 'f5d35e',
    # flores (rampas curtas, 2 tons)
    'vio0': '6a3a9e', 'vio1': 'a466de',
    'pk0': 'c45a8a', 'pk1': 'f38fbd',
    'or1': 'f59a3a',
    'bl0': '3e64c4', 'bl1': '6c9cf2',
}
NAMES = list(PAL)
IDX = {n: i for i, n in enumerate(NAMES)}
RGB = np.array([[int(PAL[n][i:i + 2], 16) for i in (0, 2, 4)] for n in NAMES], np.uint8)

img = np.full((H, W), IDX['sky0'], np.int32)
YY, XX = np.mgrid[0:H, 0:W]


def I(n):
    return IDX[n]


# ---------------------------------------------------------------- primitivas
def poly(points):
    m = Image.new('L', (W, H), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in points], fill=1)
    return np.array(m, bool)


def circle(cx, cy, r):
    return (XX - cx) ** 2 + (YY - cy) ** 2 <= r * r


def ellipse(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1


def capsule(p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    t = ((XX - x0) * dx + (YY - y0) * dy) / float(dx * dx + dy * dy)
    t = np.clip(t, 0, 1)
    return (XX - (x0 + t * dx)) ** 2 + (YY - (y0 + t * dy)) ** 2 <= r * r


def rect(x0, y0, x1, y1):
    return (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)


def at(m, dy, dx):
    """m deslocada: out[y,x] = m[y+dy, x+dx] (fora da imagem = False)."""
    out = np.zeros_like(m)
    ys = slice(max(0, -dy), H - max(0, dy))
    yd = slice(max(0, dy), H - max(0, -dy))
    xs = slice(max(0, -dx), W - max(0, dx))
    xd = slice(max(0, dx), W - max(0, -dx))
    out[ys, xs] = m[yd, xd]
    return out


def shade(mask, ramp, k=3, hl=True, outline=True, deep=True):
    """Sombreamento por direcao de luz (alto-esquerda).

    ramp: lista do mais escuro ao mais claro, ex. [deep, sombra, base, luz].
    - massa de sombra: pixels cujo vizinho a (k,k) para baixo-direita esta fora da peca;
    - highlight: borda alto-esquerda (2 px para dentro);
    - contorno seletivo: borda de baixo/direita = cor de contorno, borda de cima/esquerda = tom mais escuro do material.
    """
    n = len(ramp)
    base = ramp[-2] if n >= 3 else ramp[-1]
    img[mask] = I(base)
    sh = mask & ~at(mask, k, k)
    img[sh] = I(ramp[-3] if n >= 3 else ramp[0])
    if deep and n >= 4:
        d = mask & ~at(mask, 1, 1) & ~at(mask, 2, 2)
        img[mask & ~at(mask, max(1, k // 3), max(1, k // 3)) & sh] = I(ramp[-4])
    if hl:
        h = mask & ~at(mask, -2, -2) & at(mask, k, k)
        img[h] = I(ramp[-1])
    if outline:
        dn = mask & (~at(mask, 1, 0) | ~at(mask, 0, 1))
        up = mask & (~at(mask, -1, 0) | ~at(mask, 0, -1)) & ~dn
        img[up] = I(ramp[0])
        img[dn] = I('outline')
    return mask


def put(x, y, n):
    if 0 <= x < W and 0 <= y < H:
        img[y, x] = I(n)


# ---------------------------------------------------------------- 1. ceu
for y in range(H):
    # faixas com transicao em xadrez de 2 linhas
    bands = [(0, 'sky0'), (22, 'sky1'), (44, 'sky2'), (64, 'sky3')]
    name = bands[0][1]
    for y0, nm in bands:
        if y >= y0:
            name = nm
    img[y, :] = I(name)
    for y0, nm in bands[1:]:
        if y0 - 2 <= y < y0:
            prev = bands[[b[0] for b in bands].index(y0) - 1][1]
            row = np.full(W, I(prev))
            row[(np.arange(W) + y) % 2 == 0] = I(nm)
            img[y, :] = row

# nuvens: elipses empilhadas, base sombreada
for cx, cy, s in [(120, 16, 1.0), (222, 10, 0.8), (150, 34, 0.6)]:
    m = (ellipse(cx, cy, 16 * s, 4 * s) | ellipse(cx - 7 * s, cy - 3 * s, 7 * s, 4 * s)
         | ellipse(cx + 6 * s, cy - 4 * s, 9 * s, 5 * s))
    img[m] = I('cloud0')
    img[m & ~at(m, 2, 0)] = I('cloud1')

# ---------------------------------------------------------------- 2. colinas distantes
xs = np.arange(W)
ridge = 74 + 3 * np.sin(xs / 17.0) + 2 * np.sin(xs / 7.3 + 1)
far = YY >= ridge[None, :]
img[far] = I('far0')
ridge2 = 80 + 2.5 * np.sin(xs / 11.0 + 2) + 1.5 * np.sin(xs / 5.1)
img[YY >= ridge2[None, :]] = I('far1')

# ---------------------------------------------------------------- 3. colina do castelo
HX, HTOP = 192, 50
hill_y = HTOP + 0.0060 * (xs - HX) ** 2 + 1.2 * np.sin(xs / 6.0)
hill_y = np.minimum(hill_y, 96)
hill = (YY >= hill_y[None, :]) & (XX >= 96)
img[hill] = I('hill1')
# encosta da direita (lado oposto a luz) em sombra, crista iluminada
slope = np.gradient(hill_y)
lit = hill & (YY < hill_y[None, :] + 3) & (slope[None, :] < 0)
img[lit] = I('hill0')
img[hill & (XX > HX + 6) & (YY > hill_y[None, :] + 1)] = I('hill2')
img[hill & (XX > HX + 36) & (YY > hill_y[None, :] + 4)] = I('hill3')
# arbustos/textura na colina
for _ in range(90):
    x = rng.integers(100, W)
    y = int(hill_y[x] + rng.integers(2, 30))
    if y < 96 and hill[y, x]:
        c = 'hill3' if x > HX + 6 else 'hill2'
        put(x, y, c); put(x + 1, y, c)

# ---------------------------------------------------------------- 4. castelo fortificado
cy_base = int(hill_y[HX]) + 3  # pe das muralhas
def stone_block(x0, y0, x1, y1, crenel=True, roof=None):
    m = rect(x0, y0, x1, y1)
    if crenel:
        for x in range(x0, x1 + 1):
            if (x - x0) % 3 == 1:
                m &= ~((XX == x) & (YY == y0))
    img[m] = I('st1')
    # lado direito em sombra (~30%)
    wdt = x1 - x0 + 1
    img[m & (XX > x1 - max(1, wdt * 3 // 10))] = I('st2')
    img[m & (XX == x0)] = I('st0')
    img[m & (YY == y1)] = I('st3')
    if roof:
        top = y0 - 1
        rh = (x1 - x0 + 2) // 2 + 3
        cxr = (x0 + x1) / 2
        r = poly([(x0 - 1, top + 1), (x1 + 1, top + 1), (cxr + 0.5, top - rh)])
        img[r] = I('roofb0')
        img[r & (XX > cxr)] = I('roofb1')
        return m | r
    return m

# muralha frontal e torres
stone_block(170, cy_base - 12, 214, cy_base)            # muralha
stone_block(166, cy_base - 20, 173, cy_base, roof=True)  # torre esq
stone_block(211, cy_base - 20, 218, cy_base, roof=True)  # torre dir
stone_block(186, cy_base - 30, 198, cy_base - 11)          # torre de menagem
stone_block(188, cy_base - 32, 196, cy_base - 30, crenel=True)
# bandeira
img[rect(192, cy_base - 42, 192, cy_base - 32)] = I('st3')
img[rect(193, cy_base - 42, 197, cy_base - 39)] = I('c2')
img[rect(193, cy_base - 39, 196, cy_base - 39)] = I('c1')
# portao e janelas
gate = rect(190, cy_base - 6, 194, cy_base) & ~((YY == cy_base - 6) & ((XX == 190) | (XX == 194)))
img[gate] = I('outline')
for x, y in [(169, cy_base - 14), (214, cy_base - 14), (191, cy_base - 22), (194, cy_base - 22),
             (178, cy_base - 7), (206, cy_base - 7)]:
    img[rect(x, y, x, y + 1)] = I('outline')
# estrada da colina ate o portao (zigue-zague)
for (x0, y0), (x1, y1) in [((192, cy_base + 1), (178, cy_base + 10)), ((178, cy_base + 10), (166, cy_base + 22)),
                           ((166, cy_base + 22), (150, cy_base + 34))]:
    for t in np.linspace(0, 1, 40):
        x = int(round(x0 + t * (x1 - x0))); y = int(round(y0 + t * (y1 - y0)))
        if hill[y, x]:
            put(x, y, 'dirt1')

# ---------------------------------------------------------------- 5. campo (chao) do meio
GROUND = 92
ground = YY >= GROUND + (2 * np.sin(XX / 13.0)).astype(int)
gy = YY - GROUND
img[ground] = I('gfar0')
img[ground & (gy > 4)] = I('gfar1')
img[ground & (gy > 10)] = I('g4')
img[ground & (gy > 22)] = I('g3')
img[ground & (gy > 44)] = I('g3')
# transicoes em xadrez entre faixas
for y0, a, b in [(GROUND + 4, 'gfar0', 'gfar1'), (GROUND + 10, 'gfar1', 'g4'), (GROUND + 22, 'g4', 'g3')]:
    for y in range(y0 - 1, y0 + 1):
        row = ground[y] & ((xs + y) % 2 == 0)
        img[y, row] = I(a if y >= y0 else b)

# ---------------------------------------------------------------- 6. vila no pe da colina
houses = [(122, 92, 7, 5), (131, 90, 8, 6), (141, 92, 6, 4), (149, 89, 9, 6), (160, 91, 7, 5),
          (170, 93, 8, 5), (181, 92, 6, 4), (112, 94, 6, 4), (190, 94, 7, 4)]
for i, (x0, yb, w, h) in enumerate(houses):
    wall = rect(x0, yb - h, x0 + w - 1, yb)
    img[wall] = I('wall0')
    img[wall & (XX >= x0 + w - 2)] = I('wall1')
    rh = (w + 1) // 2 + 1
    roof = poly([(x0 - 1, yb - h), (x0 + w, yb - h), (x0 + (w - 1) / 2 + 0.5, yb - h - rh)])
    img[roof] = I('roof0')
    img[roof & (XX > x0 + (w - 1) / 2)] = I('roof1')
    put(x0 + 1, yb - 1, 'outline'); put(x0 + 1, yb - 2, 'outline')  # porta
    if w >= 7:
        put(x0 + w - 3, yb - h + 2, 'st3')  # janela
# igreja com torre
img[rect(152, 76, 154, 84)] = I('wall0'); img[rect(154, 76, 154, 84)] = I('wall1')
spire = poly([(151, 76), (156, 76), (153.5, 69)])
img[spire] = I('roof0'); img[spire & (XX > 153)] = I('roof1')
put(153, 79, 'st3')

# ---------------------------------------------------------------- 7. caminho ate a vila
path = np.zeros((H, W), bool)
for y in range(GROUND - 1, H):
    t = (y - (GROUND - 1)) / (H - GROUND)  # 0 na vila, 1 na borda de baixo
    cx = 152 + 40 * t + 14 * np.sin(t * np.pi * 1.3)
    half = 1.5 + 22 * t ** 1.6
    path[y, int(round(cx - half)):int(round(cx + half)) + 1] = True
path &= ground
img[path] = I('dirt1')
img[path & ~at(path, 0, -2)] = I('dirt0')        # borda esquerda iluminada
img[path & ~at(path, 0, 3)] = I('dirt2')         # borda direita em sombra
img[path & ~at(path, 0, 1) & (YY > 115)] = I('dirt3')
for _ in range(80):  # pedrinhas e marcas de roda
    y = int(rng.integers(GROUND + 6, H)); xr = np.where(path[y])[0]
    if len(xr) > 4:
        x = int(rng.choice(xr[2:-2])); put(x, y, 'dirt2')
        if y > 125: put(x + 1, y, 'dirt3') if rng.random() < .3 else None

# ---------------------------------------------------------------- 8. textura do gramado do meio
for _ in range(900):
    x = int(rng.integers(0, W)); y = int(rng.integers(GROUND + 6, 132))
    if ground[y, x] and not path[y, x]:
        cur = NAMES[img[y, x]]
        nxt = {'gfar1': 'gfar0', 'g4': 'g3', 'g3': 'g2'}.get(cur)
        if nxt:
            put(x, y, nxt)
            if cur != 'gfar1' and y > 104:
                put(x, y - 1, 'g5' if cur == 'g4' else 'g4')

# ---------------------------------------------------------------- 9. arvore (segundo plano)
TX, TB = 52, 126  # centro do tronco e base
trunk = poly([(TX - 5, 40), (TX + 4, 40), (TX + 6, 96), (TX + 8, 118), (TX + 13, TB), (TX + 2, TB - 1),
              (TX - 3, TB), (TX - 13, TB), (TX - 8, 118), (TX - 6, 96)])
branchL = capsule((TX - 3, 62), (TX - 22, 44), 2.5)
branchR = capsule((TX + 3, 56), (TX + 24, 38), 2.5)
wood = trunk | branchL | branchR
# sombra projetada da arvore no chao (luz alto-esquerda => sombra para baixo-direita)
cast = ellipse(TX + 22, TB + 1, 40, 5) & ground & ~path
for c_from, c_to in [('g4', 'g2'), ('g3', 'g2'), ('g2', 'g1'), ('g5', 'g3')]:
    sel = cast & (img == I(c_from))
    img[sel] = I(c_to)
shade(wood, ['bk0', 'bk1', 'bk2', 'bk3', 'bk4'], k=5)
# casca: veios verticais, deslocando para o proximo tom distinto
for x in range(TX - 7, TX + 8, 3):
    for y in range(44, TB - 2):
        if trunk[y, x] and (y * 7 + x * 3) % 11 < 6 and img[y, x] not in (I('outline'), I('bk0')):
            img[y, x] = max(I('bk1'), img[y, x] - 1)
# copa: tufos com borda irregular, do fundo para a frente
clumps = [(52, 30, 22, 'back'), (24, 40, 13, 'back'), (82, 34, 15, 'back'),
          (36, 22, 15, 'f'), (66, 18, 16, 'f'), (50, 10, 13, 'f'), (20, 44, 10, 'f'),
          (86, 42, 11, 'f'), (52, 46, 13, 'f'), (72, 50, 10, 'f'), (30, 54, 9, 'f')]
ang = np.arctan2(YY, XX)
for cx, cy, r, layer in clumps:
    a = np.arctan2(YY - cy, XX - cx)
    rr = r + 1.6 * np.sin(a * 7 + cx) + 0.9 * np.sin(a * 13 + cy)
    m = (XX - cx) ** 2 + (YY - cy) ** 2 <= rr ** 2
    ramp = ['lf0', 'lf0', 'lf1', 'lf2'] if layer == 'back' else ['lf0', 'lf1', 'lf2', 'lf3', 'lf4']
    shade(m, ramp, k=max(3, r // 3), outline=True)
    # textura de folhas: cachos em "v" no tom distinto seguinte
    for _ in range(int(r * r * 0.35)):
        x = int(cx + rng.integers(-r, r)); y = int(cy + rng.integers(-r, r))
        if 0 <= x < W - 1 and 0 <= y < H - 1 and m[y, x] and img[y, x] != I('outline'):
            v = img[y, x]
            darker = v - 1 if v - 1 >= I('lf0') else v
            if v != darker:
                img[y, x] = darker
                if m[y + 1, x + 1]: img[y + 1, x + 1] = darker
# folhas soltas na base da copa
for x, y in [(28, 66), (70, 64), (92, 58), (12, 54)]:
    put(x, y, 'lf2'); put(x + 1, y + 1, 'lf1')

# escudo encostado no tronco (lado esquerdo)
shield = poly([(31, 108), (44, 108), (44, 118), (40, 125), (37.5, 127), (35, 125), (31, 118)])
shade(shield, ['c0', 'c1', 'c2', 'c3'], k=3)
img[shield & ((XX == 37) | (XX == 38)) & (YY >= 110) & (YY <= 124)] = I('au1')
img[shield & (YY >= 114) & (YY <= 115) & (XX >= 33) & (XX <= 42)] = I('au1')
img[shield & (XX == 37) & (YY >= 110) & (YY <= 113)] = I('au2')
img[shield & (YY == 108)] = I('m3')
img[shield & (YY == 108) & (XX >= 41)] = I('m1')

# ---------------------------------------------------------------- 10. cavaleiro sentado
knight = np.zeros((H, W), bool)
bg_before_knight = img.copy()
GY = TB - 1  # chao sob o cavaleiro
STEEL = ['m0', 'm1', 'm2', 'm3']

def kshade(m, ramp=STEEL, k=3, **kw):
    global knight
    knight |= m
    return shade(m, ramp, k=k, **kw)

# sombra do cavaleiro no chao
ks = ellipse(90, GY + 1, 22, 2.5) & ~path
img[ks & ((img == I('g3')) | (img == I('g4')) | (img == I('g2')))] = I('g1')

# perna de tras, estendida
kshade(capsule((68, GY - 4), (86, GY - 3), 4.0), k=3)
kshade(capsule((86, GY - 3), (101, GY - 3), 3.2), k=3)
kshade(poly([(100, GY - 8), (103, GY - 8), (106, GY - 1), (105, GY), (100, GY)]), k=2)   # sabaton

# tronco (couraca), costas no tronco da arvore
torso = poly([(61, 99), (71, 98), (75, 103), (75, 110), (73, 114), (76, 119), (76, GY), (62, GY), (60, 112)])
kshade(torso, k=4)
# brilho especular na couraca
put(72, 103, 'spec'); put(71, 104, 'm4'); put(72, 104, 'm4')
# faixa (cinturao) de couro
belt = torso & (YY >= 113) & (YY <= 114) & (XX >= 64)
img[belt] = I('bk2'); img[belt & (XX >= 72)] = I('bk1'); put(73, 113, 'au2')
# saia carmesim (tabardo) sobre o quadril
skirt = poly([(62, 115), (74, 115), (79, 121), (78, GY), (63, GY)])
kshade(skirt, ['c0', 'c1', 'c2', 'c3'], k=3)
for x in (67, 71, 75):  # pregas
    img[skirt & (XX == x) & (YY > 117)] = I('c1')

# perna da frente, joelho dobrado
kshade(capsule((72, GY - 4), (86, 107), 4.2), k=3)                 # coxa (coxote)
kshade(capsule((86, 107), (95, GY - 3), 3.3), k=3)                 # canela (greva)
kshade(poly([(92, GY - 5), (97, GY - 6), (102, GY - 1), (101, GY), (92, GY)]), k=2)  # sabaton
kshade(circle(86, 106, 3.2), k=2)                                   # joelheira
put(85, 105, 'spec')

# elmo, gorjal e pluma
plume = poly([(64, 87), (68, 86), (66, 89), (62, 93), (58, 98), (57, 95), (60, 90)])
kshade(plume, ['c0', 'c1', 'c2', 'c3'], k=2)
kshade(rect(65, 97, 70, 99), k=2)                                   # gorjal
helm = circle(68, 92.5, 4.6) | rect(66, 92, 73, 96)
helm &= ~((XX >= 72) & (YY >= 96))
kshade(helm, k=3)
img[rect(69, 93, 72, 93)] = I('outline')                            # fenda da viseira
img[rect(67, 89, 67, 96) & helm] = I('m1')                         # aresta central
put(66, 89, 'spec')
# respiros
put(71, 95, 'm1'); put(72, 95, 'm1')

# braco da frente apoiado no joelho
kshade(capsule((68, 102), (72, 111), 2.6), k=2)                     # braco
kshade(capsule((72, 111), (83, 104), 2.4), k=2)                     # antebraco
kshade(circle(84.5, 103.5, 2.4), ['m0', 'm0', 'm1', 'm2'], k=2)    # manopla
kshade(circle(67.5, 101, 4.0) & (YY <= 103), k=2)                   # ombreira
put(66, 98, 'spec')

# espacos fechados entre membros (braco/coxa/tronco): preenchidos com o braco de tras em sombra
from scipy import ndimage
gap = ndimage.binary_fill_holes(knight) & ~knight
img[gap] = I('m1'); knight |= gap

# espada fincada no chao, a direita
sword = np.zeros((H, W), bool)
blade = rect(111, 104, 113, GY + 1) & ~((YY == GY + 1) & (XX != 112))
img[blade] = I('m3'); img[blade & (XX == 113)] = I('m1'); img[blade & (XX == 111)] = I('m4')
cross = rect(106, 102, 118, 103)
img[cross] = I('au1'); img[cross & (YY == 103)] = I('au0'); img[rect(106, 102, 107, 102)] = I('au2')
grip = rect(111, 96, 113, 101)
img[grip] = I('bk2'); img[grip & (XX == 113)] = I('bk1')
for y in (97, 99, 101): img[y, 111:114] = I('bk1')
img[rect(111, 93, 113, 95)] = I('au1'); put(111, 93, 'au2'); img[rect(113, 94, 113, 95)] = I('au0')
sword = blade | cross | grip | rect(111, 93, 113, 95)
# contorno da espada em baixo/direita
edge = sword & (~at(sword, 1, 0) | ~at(sword, 0, 1))
img[edge & ~blade] = I('outline')
img[blade & (XX == 113)] = I('m0')

# limpeza de doubles na borda da silhueta do cavaleiro (a espada e reta e fica de fora): remove o pixel de canto em L
# quando ele so engrossa um degrau diagonal, e devolve o fundo que estava ali
fig = knight.copy()
for _ in range(6):
    edge = fig & ~ndimage.binary_erosion(fig)
    e = np.pad(edge, 1)
    up, dn, lf, rt = e[:-2, 1:-1], e[2:, 1:-1], e[1:-1, :-2], e[1:-1, 2:]
    ul, ur, dl, dr = e[:-2, :-2], e[:-2, 2:], e[2:, :-2], e[2:, 2:]
    n8 = up.astype(int) + dn + lf + rt + ul + ur + dl + dr
    lshape = (up | dn) & (lf | rt) & ~((up & dn) | (lf & rt))
    dbl = edge & lshape & (ul | ur | dl | dr) & (n8 <= 3)
    if not dbl.any():
        break
    img[dbl] = bg_before_knight[dbl]
    fig &= ~dbl
    # pixels expostos pela remocao recebem contorno (baixo/direita) ou tom escuro (alto/esquerda)
    exp_dr = fig & (at(dbl, 1, 0) | at(dbl, 0, 1))
    exp_ul = fig & (at(dbl, -1, 0) | at(dbl, 0, -1)) & ~exp_dr
    img[exp_dr] = I('outline'); img[exp_ul & knight] = I('m0')
knight &= fig

# ---------------------------------------------------------------- 11. primeiro plano: campo florido
FG = 130
fg = YY >= FG + (2 * np.sin(XX / 9.0) + np.sin(XX / 4.0)).astype(int)
fg &= ~path
img[fg] = I('g3')
img[fg & (YY > 140)] = I('g2')
img[fg & (YY > 152)] = I('g1')
for y0, a, b in [(141, 'g3', 'g2'), (153, 'g2', 'g1')]:
    row_sel = fg & ((YY == y0) | (YY == y0 - 1)) & ((XX + YY) % 2 == 0)
    img[row_sel & (YY == y0)] = I(a)
    img[row_sel & (YY == y0 - 1)] = I(b)
# folhas de grama (tufos verticais)
for _ in range(700):
    x = int(rng.integers(0, W)); y = int(rng.integers(FG - 4, H))
    if y < 0 or y >= H: continue
    cur = img[y, x]
    hgt = int(1 + (y - FG + 6) / 9)
    tone = 'g4' if y < 145 else 'g3'
    lean = int(rng.integers(-1, 2))
    for k in range(hgt):
        yy = y - k; xx = x + (lean if k == hgt - 1 else 0)
        if 0 <= yy < H and 0 <= xx < W and not knight[yy, xx] and not sword[yy, xx] and not path[yy, xx]:
            img[yy, xx] = I('g5') if (k == hgt - 1 and y < 146) else I(tone)
    if y + 1 < H and fg[y, x]:
        put(x + 1, y, 'g1' if y > 140 else 'g2')

# flores: maiores e mais saturadas perto da borda de baixo
FLOWERS = [('c2', 'c1'), ('au2', 'au1'), ('cloud0', 'cloud1'), ('vio1', 'vio0'), ('pk1', 'pk0'),
           ('or1', 'au0'), ('bl1', 'bl0')]
def flower(x, y, size, pet, dark):
    if size == 1:
        put(x, y, pet)
    elif size == 2:
        put(x, y, pet); put(x + 1, y, pet); put(x, y + 1, dark if pet != 'au2' else 'au1'); put(x + 1, y + 1, dark)
    else:
        for dx, dy in [(0, -1), (-1, 0), (1, 0), (0, 1)]:
            put(x + dx, y + dy, pet)
        put(x + 1, y + 1, dark); put(x, y + 2, 'g2'); put(x, y + 3, 'g2')
        put(x, y, 'au1' if pet != 'au2' else 'or1')
        put(x - 1, y - 1, pet if size == 4 else 'g4'); put(x + 1, y - 1, pet if size == 4 else 'g4')
spots = []
for _ in range(260):
    y = int(rng.integers(FG - 2, H - 1)); x = int(rng.integers(1, W - 2))
    if path[min(y, H - 1), x] and y < 140: continue
    spots.append((y, x))
for y, x in sorted(spots):
    if path[y, x]:
        continue
    t = (y - FG) / (H - FG)
    size = 1 if t < 0.2 else (2 if t < 0.5 else (3 if t < 0.85 else 4))
    pet, dark = FLOWERS[int(rng.integers(0, len(FLOWERS)))]
    flower(x, y, size, pet, dark)
# flores pequenas espalhadas no campo do meio (1 px, menos saturadas no fundo)
for _ in range(160):
    x = int(rng.integers(0, W)); y = int(rng.integers(GROUND + 8, FG))
    if ground[y, x] and not path[y, x] and not knight[y, x] and not wood[y, x] and not sword[y, x] and not shield[y, x]:
        put(x, y, ['au2', 'cloud0', 'pk1', 'vio1', 'c3'][int(rng.integers(0, 5))])

# ---------------------------------------------------------------- saida
rgb = RGB[img]
Image.fromarray(rgb, 'RGB').save(os.path.join(OUT, 'cena.png'))
Image.fromarray(rgb, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, 'cena_x4.png'))
np.save(os.path.join(OUT, '_mask_cavaleiro.npy'), knight | sword)
np.save(os.path.join(OUT, '_mask_so_cavaleiro.npy'), knight)
np.save(os.path.join(OUT, '_indices.npy'), img)
print('ok', W, H, 'paleta', len(NAMES), 'cores usadas', len(np.unique(img)))
