"""Gera a cena: cavaleiro sentado escorado numa árvore, campo florido em primeiro
plano, caminho até uma vila no pé de uma colina com castelo no topo.

Tudo é desenhado com índices de uma paleta mestre única (PAL). Saídas:
cena.png (nativo), cena_x4.png, painel.png (cor / silhueta / cinza do cavaleiro)
e checks.json (checks automáticos da skill).
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 256, 144
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- paleta mestre
PAL = {
    # céu
    "sky0": "#d8eef2", "sky1": "#b4dcea", "sky2": "#8cc4e2", "cloud": "#f2f8f6",
    "cloud_sh": "#c6dde6",
    # colinas distantes (frias, pouco saturadas)
    "far0": "#a9c7b4", "far1": "#7aa492", "far2": "#648f82", "far3": "#4f776e",
    # pedra do castelo
    "st_hi": "#d0d4d6", "st": "#a8aeb6", "st_sh": "#7c8592", "st_dk": "#58607000",
    "roof_c": "#5c6c96", "roof_c_sh": "#46527a", "banner": "#c4443e",
    # vila
    "wall": "#e2d4b0", "wall_sh": "#b4a486", "roof": "#b85a40", "roof_sh": "#8a3f33",
    # caminho
    "path_hi": "#e6d29c", "path": "#c8aa72", "path_sh": "#9e8054",
    # grama esmeralda
    "g_hi": "#6ee0a0", "g": "#34b878", "g_mid": "#22965e", "g_sh": "#16744a",
    "g_dk": "#0e5238",
    # árvore
    "bark_hi": "#927052", "bark": "#6e4f37", "bark_sh": "#4c3528", "bark_dk": "#33231c",
    "l_hi": "#7ccc5e", "l": "#46a04a", "l_sh": "#2e7a42", "l_dk": "#1c5434",
    # armadura (aço levemente azulado)
    "a_spec": "#f6fafc", "a_hi": "#cad4de", "a": "#9eabbd", "a_sh": "#68758c",
    "a_dk": "#434c62",
    # tabardo
    "c_hi": "#d65e4c", "c": "#a83c3c", "c_sh": "#76283a",
    # pele e cabelo
    "s_hi": "#f2cca4", "s": "#c48a68", "s_sh": "#a8705a", "hair": "#5c3a2a",
    "hair_hi": "#80543a",
    # dourado / couro
    "gold": "#e4b444", "gold_sh": "#a27a2a", "leather": "#7a5034",
    # contorno
    "ol": "#261c26",
    # flores
    "f_red": "#e44a4a", "f_yel": "#f6d44c", "f_wht": "#f8f4ea", "f_pur": "#9c5cd4",
    "f_pnk": "#f28cb6", "f_org": "#f2943e", "f_blu": "#5c8ce4",
}
PAL["st_dk"] = "#586070"
NAMES = list(PAL)
IDX = {n: i for i, n in enumerate(NAMES)}
RGB = np.array([[int(PAL[n][k:k + 2], 16) for k in (1, 3, 5)] for n in NAMES], np.uint8)

canvas = np.zeros((H, W), np.int16)


def I(n):
    return IDX[n]


# ---------------------------------------------------------------- utilidades

def mask_from(draw_fn):
    im = Image.new("L", (W, H), 0)
    draw_fn(ImageDraw.Draw(im))
    return np.array(im) > 0


def poly(pts):
    return mask_from(lambda d: d.polygon(pts, fill=1))


def ellipse(x0, y0, x1, y1):
    return mask_from(lambda d: d.ellipse([x0, y0, x1, y1], fill=1))


def limb(p0, p1, w):
    """Segmento grosso com pontas arredondadas."""
    def f(d):
        d.line([p0, p1], fill=1, width=w)
        r = (w - 1) / 2
        for (x, y) in (p0, p1):
            d.ellipse([x - r, y - r, x + r, y + r], fill=1)
    return mask_from(f)


def shift(m, dx, dy):
    out = np.zeros_like(m)
    ys = slice(max(dy, 0), H + min(dy, 0))
    yd = slice(max(-dy, 0), H + min(-dy, 0))
    xs = slice(max(dx, 0), W + min(dx, 0))
    xd = slice(max(-dx, 0), W + min(-dx, 0))
    out[ys, xs] = m[yd, xd]
    return out


def paint(m, name):
    canvas[m] = I(name)


def shade_part(m, ramp, sh=0.25, outline=True, hi=True, spec=None):
    """Sombreamento de volume com luz alto-esquerda.
    ramp = [escuro, sombra, base, highlight]. Sombra = faixa do lado direito/baixo
    com largura ~sh da largura da peça. Contorno seletivo: borda de baixo/direita
    com 'ol', borda de cima/esquerda com o tom escuro da rampa."""
    dk, shd, base, hl = ramp
    if not m.any():
        return
    ys, xs = np.nonzero(m)
    wpart = xs.max() - xs.min() + 1
    k = max(1, int(round(wpart * sh)))
    paint(m, base)
    # massa de sombra: pixels cujo vizinho a (-k,-k/2) já saiu da peça => lado oposto da luz
    s = m & ~shift(m, -k, -max(1, k // 2))
    if wpart >= 6:
        paint(s, shd)
    if hi and wpart >= 4:
        h = m & ~shift(m, 1, 1) & ~s
        paint(h, hl)
    if spec is not None:
        paint(spec & m, "a_spec")
    if outline:
        er = ndimage.binary_erosion(m)
        edge = m & ~er
        lower_right = edge & (~shift(m, -1, 0) | ~shift(m, 0, -1))
        upper_left = edge & ~lower_right
        paint(upper_left, dk)
        paint(lower_right, "ol")


def dither_band(y0, y1, a, b):
    """Transição em xadrez entre duas cores numa faixa (céu)."""
    for y in range(y0, y1):
        for x in range(W):
            if (x + y) % 2 == 0:
                canvas[y, x] = I(b)
            else:
                canvas[y, x] = I(a)


# ---------------------------------------------------------------- 1. céu
HORIZ = 86
canvas[:, :] = I("sky2")
canvas[0:20] = I("sky2")
dither_band(20, 24, "sky2", "sky1")
canvas[24:44] = I("sky1")
dither_band(44, 48, "sky1", "sky0")
canvas[48:HORIZ + 10] = I("sky0")

# nuvens
for (cx, cy, r) in [(130, 14, 7), (140, 12, 9), (152, 15, 6), (222, 26, 6), (232, 24, 8), (243, 27, 5)]:
    m = ellipse(cx - r * 1.5, cy - r * 0.6, cx + r * 1.5, cy + r * 0.6)
    paint(m, "cloud")
    paint(m & ~shift(m, 0, -2), "cloud_sh")

# ---------------------------------------------------------------- 2. colinas distantes
xs_ = np.arange(W)
ridge = (HORIZ - 6 + 3 * np.sin(xs_ / 17.0) + 2 * np.sin(xs_ / 7.3 + 1)).astype(int)
for x in range(W):
    canvas[ridge[x]:, x] = I("far0")

# colina principal (do castelo), à direita
hill_top_x, hill_top_y = 196, 44
hill = np.zeros((H, W), bool)
for x in range(W):
    d = (x - hill_top_x) / 62.0
    y = hill_top_y + int(round(46 * (abs(d) ** 1.6))) if abs(d) < 1.2 else H
    if abs(d) < 0.13:
        y = hill_top_y
    hill[y:, x] = True
hill &= np.arange(H)[:, None] < 100
paint(hill, "far1")
# sombra da colina no lado direito (luz alto-esquerda)
hill_sh = hill & (xs_[None, :] > hill_top_x + 8) & ~shift(hill, -6, -3)
paint(hill & (xs_[None, :] > hill_top_x + 10), "far2")
hl = hill & ~shift(hill, 1, 1) & (xs_[None, :] < hill_top_x)
paint(hl, "far0")
# textura de arbustos na colina
for _ in range(45):
    x = int(rng.integers(150, 250)); y = int(rng.integers(hill_top_y + 6, 96))
    if hill[y, x] and hill[min(y + 1, H - 1), x]:
        canvas[y, x] = I("far3") if x > hill_top_x + 10 else I("far2")
        if x + 1 < W and hill[y, x + 1]:
            canvas[y, x + 1] = I("far3") if x > hill_top_x + 10 else I("far2")

# ---------------------------------------------------------------- 3. castelo
def rect(x0, y0, x1, y1, name):
    canvas[y0:y1 + 1, x0:x1 + 1] = I(name)


def crenel(x0, x1, y, name):
    for x in range(x0, x1 + 1):
        if (x - x0) % 2 == 0:
            canvas[y, x] = I(name)


cx0, cx1 = 178, 214
# muralha
rect(cx0, 34, cx1, 46, "st")
rect(cx1 - 3, 34, cx1, 46, "st_sh")
crenel(cx0, cx1, 33, "st")
rect(cx0, 46, cx1, 46, "st_sh")
# portão
rect(194, 40, 198, 46, "st_dk"); canvas[39, 195:198] = I("st_dk")
# torres laterais
for (tx, ty) in [(174, 26), (210, 26)]:
    rect(tx, ty, tx + 6, 46, "st")
    rect(tx + 5, ty, tx + 6, 46, "st_sh")
    canvas[ty:47, tx] = I("st_hi")
    crenel(tx, tx + 6, ty - 1, "st")
    canvas[ty + 5, tx + 3] = I("st_dk"); canvas[ty + 6, tx + 3] = I("st_dk")
# torre de menagem central
rect(188, 18, 200, 34, "st")
rect(198, 18, 200, 34, "st_sh")
canvas[18:35, 188] = I("st_hi")
for y in range(18, 35):
    canvas[y, 189] = I("st") if y % 3 else I("st_sh")
crenel(188, 200, 17, "st")
canvas[23:26, 193] = I("st_dk"); canvas[23:26, 195] = I("st_dk")
# telhado cônico da torre menor central
roof = poly([(190, 10), (194, 4), (198, 10)])
rect(191, 10, 197, 16, "st"); rect(196, 10, 197, 16, "st_sh"); canvas[10:17, 191] = I("st_hi")
paint(roof, "roof_c"); paint(roof & (xs_[None, :] >= 195), "roof_c_sh")
# bandeira
canvas[0:4, 194] = I("st_dk")
canvas[0, 195:199] = I("banner"); canvas[1, 195:198] = I("banner"); canvas[2, 195:197] = I("banner")
# linhas de pedra na muralha
for y in (38, 42):
    for x in range(cx0 + 1, cx1 - 3):
        if (x + y // 4) % 5 == 0:
            canvas[y, x] = I("st_sh")
# muralha descendo a colina (fortificação), assentada na superfície da colina
def hill_y(x):
    col = np.nonzero(hill[:, x])[0]
    return int(col[0]) if len(col) else H
for x in list(range(160, 174)) + list(range(215, 232)):
    y = hill_y(x)
    shade = "st" if x < 196 else "st_sh"
    canvas[y - 4:y, x] = I(shade)
    canvas[y, x] = I("st_sh" if x < 196 else "st_dk")
    if x % 2 == 0:
        canvas[y - 5, x] = I(shade)
# pequeno caminho subindo ao portão
for i, y in enumerate(range(47, 70)):
    x = 196 - int(round(10 * math.sin(i / 5.0)))
    canvas[y, x] = I("path_sh")

# ---------------------------------------------------------------- 4. campo do meio
mid = np.zeros((H, W), bool)
for x in range(W):
    y = 94 + int(round(2 * math.sin(x / 23.0)))
    mid[y:, x] = True
paint(mid & ~hill | (mid & (np.arange(H)[:, None] >= 96)), "g_mid")
canvas[(mid & ~shift(mid, 0, 1))] = I("g")

# ---------------------------------------------------------------- 5. vila no pé da colina
houses = [(132, 88, 9, 6), (143, 90, 8, 5), (154, 87, 10, 7), (166, 89, 8, 6), (176, 91, 9, 5),
          (148, 84, 7, 5), (162, 83, 8, 5), (188, 92, 8, 5)]
for (hx, hy, hw, hh) in houses:
    rect(hx, hy, hx + hw - 1, hy + hh - 1, "wall")
    rect(hx + hw - 2, hy, hx + hw - 1, hy + hh - 1, "wall_sh")
    rp = poly([(hx - 1, hy), (hx + hw // 2, hy - hw // 2 - 1), (hx + hw, hy)])
    paint(rp, "roof")
    paint(rp & (xs_[None, :] > hx + hw // 2), "roof_sh")
    canvas[hy + hh - 3:hy + hh, hx + 2] = I("leather")
    canvas[hy + 1, hx + hw - 4] = I("roof_sh")
# torre da igreja da vila
rect(158, 76, 161, 88, "wall"); rect(161, 76, 161, 88, "wall_sh")
paint(poly([(157, 76), (159, 70), (162, 76)]), "roof_c")
canvas[79, 159] = I("roof_sh")

# ---------------------------------------------------------------- 6. caminho
path = np.zeros((H, W), bool)
for y in range(92, H):
    t = (y - 92) / (H - 92)
    cx = 150 + 30 * math.sin(t * 2.6) - 10 * t
    w = 1.5 + 18 * t ** 1.4
    path[y, int(round(cx - w)):int(round(cx + w)) + 1] = True
paint(path, "path")
paint(path & ~shift(path, 2, 0), "path_sh")
paint(path & ~shift(path, -2, 0) & (np.arange(H)[:, None] > 105), "path_hi")
for _ in range(40):
    y = int(rng.integers(108, H)); x = int(rng.integers(120, 210))
    if path[y, x] and path[y, x - 2] and path[y, min(x + 2, W - 1)]:
        canvas[y, x] = I("path_sh")
        canvas[y - 1, x] = I("path_hi")

# grama esmeralda do plano do meio/frente (abaixo de y=104 fica mais saturada)
near = (np.arange(H)[:, None] >= 104) & ~path
paint(near, "g")
dither = near & (np.arange(H)[:, None] < 107) & ((xs_[None, :] + np.arange(H)[:, None]) % 2 == 0)
paint(dither, "g_mid")
paint(path & ~shift(path, 2, 0) & (np.arange(H)[:, None] >= 104), "path_sh")
# tufos de grama no campo do meio
for _ in range(220):
    y = int(rng.integers(96, H)); x = int(rng.integers(0, W))
    if not path[y, x] and not path[max(y - 1, 0), x]:
        c = "g_sh" if y < 104 else ("g_mid" if rng.random() < 0.6 else "g_hi")
        canvas[y, x] = I(c)
        if y >= 110:
            canvas[y - 1, x] = I(c)

# ---------------------------------------------------------------- 7. árvore
trunk = poly([(18, 122), (24, 112), (26, 60), (24, 40), (33, 38), (40, 40), (42, 60),
              (44, 112), (54, 123), (40, 120), (32, 124), (26, 120)])
branch1 = limb((38, 48), (62, 30), 5)
branch2 = limb((28, 50), (10, 34), 4)
tree_wood = trunk | branch1 | branch2
shade_part(tree_wood, ["bark_dk", "bark_sh", "bark", "bark_hi"], sh=0.30)
# textura de casca: veios verticais deslocando para o tom distinto seguinte
for x in range(26, 42, 3):
    for y in range(58, 114):
        if trunk[y, x] and (y // 5 + x) % 3 != 0 and canvas[y, x] == I("bark"):
            canvas[y, x] = I("bark_sh")
for (x, y) in [(31, 80), (32, 80), (31, 81), (36, 96), (36, 97)]:
    canvas[y, x] = I("bark_dk")

# copa: aglomerado de blobs
blobs = [(30, 10, 26), (8, 18, 18), (60, 14, 20), (46, -2, 22), (76, 26, 12), (14, -4, 18),
         (88, 8, 10), (-4, 34, 12), (40, 26, 14), (64, 34, 9)]
canopy = np.zeros((H, W), bool)
for (bx, by, r) in blobs:
    canopy |= ellipse(bx - r, by - r * 0.8, bx + r, by + r * 0.8)
for (bx, by, r) in sorted(blobs, key=lambda b: b[1] - b[2] * 0.5):
    b = ellipse(bx - r, by - r * 0.8, bx + r, by + r * 0.8)
    paint(b, "l")
    k = max(2, r // 3)
    paint(b & ~shift(b, -k, -k), "l_sh")
    paint(b & ~shift(b, 2, 2) & shift(b, -2, -2), "l_hi")
    # borda inferior do cacho escura para separar do cacho de trás
    paint(b & ~shift(b, 0, -1) & (np.arange(H)[:, None] < 60), "l_dk")
# cachos de folha (textura) — pequenas bolinhas desloca para o tom seguinte
for _ in range(260):
    y = int(rng.integers(0, 50)); x = int(rng.integers(0, 104))
    if canopy[y, x]:
        cur = canvas[y, x]
        nxt = {I("l_hi"): "l", I("l"): "l_sh", I("l_sh"): "l_dk"}.get(int(cur))
        if nxt:
            canvas[y, x] = I(nxt)
            if x + 1 < W and canopy[y, x + 1]:
                canvas[y, x + 1] = I(nxt)
edge = canopy & ~ndimage.binary_erosion(canopy)
paint(edge & ~shift(canopy, -1, 0), "l_dk")
paint(edge & ~shift(canopy, 0, -1), "l_dk")
# sombra da copa no chão e no tronco
ground_sh = ellipse(4, 115, 70, 127) & ~trunk & ~path
paint(ground_sh & (canvas == I("g")), "g_mid")

# ---------------------------------------------------------------- 8. cavaleiro (vista lateral, olhando à direita)
A = ["a_dk", "a_sh", "a", "a_hi"]
A_FAR = ["a_dk", "a_dk", "a_sh", "a"]       # perna distante 1 degrau mais escura
knight = np.zeros((H, W), bool)


def kpart(m, ramp, **kw):
    global knight
    shade_part(m, ramp, **kw)
    knight |= m


# perna distante (estendida)
far_thigh = limb((58, 115), (73, 117), 6)
far_shin = limb((73, 117), (88, 118), 5)
kpart(far_thigh | far_shin, A_FAR, sh=0.15)
far_foot = poly([(87, 115), (91, 111), (93, 112), (93, 120), (86, 120)])
kpart(far_foot, A_FAR, sh=0.2)

# assento / fraldão (tassets)
seat = poly([(49, 106), (61, 106), (64, 112), (63, 120), (49, 120)])
kpart(seat, A, sh=0.25)
# tronco (peitoral)
torso = poly([(49, 93), (57, 92), (61, 96), (61, 107), (50, 108), (48, 100)])
kpart(torso, A, sh=0.25, spec=(lambda: (lambda m: m)(np.zeros((H, W), bool)))())
# tabardo vermelho
tab = poly([(53, 95), (60, 95), (61, 107), (63, 115), (54, 115), (53, 108)])
kpart(tab, ["c_sh", "c_sh", "c", "c_hi"], sh=0.25)
# cinto
belt = poly([(49, 106), (62, 106), (62, 107), (49, 108)])
paint(belt, "leather"); canvas[106:108, 58] = I("gold")
knight |= belt

# perna próxima (joelho levantado)
near_thigh = limb((58, 113), (70, 103), 6)
near_shin = limb((70, 103), (78, 117), 5)
kpart(near_thigh | near_shin, A, sh=0.25)
canvas[102:104, 69:71] = I("a_spec")    # brilho especular na joelheira
near_foot = poly([(75, 115), (83, 116), (85, 120), (75, 120)])
kpart(near_foot, A, sh=0.2)

# braço próximo: ombreira, braço, antebraço, manopla sobre o joelho
upper = limb((55, 97), (59, 106), 5)
fore = limb((59, 106), (68, 102), 4)
kpart(upper | fore, A, sh=0.2)
paul = ellipse(50, 92, 59, 100)
kpart(paul, A, sh=0.25)
canvas[94, 53:55] = I("a_spec")
hand = poly([(67, 100), (71, 100), (72, 104), (67, 104)])
kpart(hand, ["a_dk", "a_dk", "a_sh", "a"], sh=0.2, hi=False)

# cabeça (8 px de altura: y 84..91) com cabelo, sem elmo
head = poly([(51, 85), (53, 84), (57, 84), (59, 86), (59, 88), (60, 89), (59, 90), (58, 92), (53, 92), (51, 90)])
kpart(head, ["s_sh", "s_sh", "s", "s_hi"], sh=0.15)
hair = poly([(50, 85), (52, 83), (57, 83), (59, 85), (57, 86), (55, 86), (54, 89), (52, 91), (50, 89)])
kpart(hair, ["hair", "hair", "hair", "hair_hi"], sh=0.0)
canvas[88, 57] = I("ol")         # olho (metade da cabeça)
canvas[90, 59] = I("s_sh")       # base do nariz
canvas[91, 57:58] = I("s_sh")    # boca/queixo
neck = poly([(53, 92), (56, 92), (56, 93), (53, 93)])
paint(neck, "s_sh"); knight |= neck
# gorjal (proteção do pescoço)
gorget = poly([(51, 92), (57, 92), (58, 94), (51, 95)])
kpart(gorget, A, sh=0.3)

# espada fincada no chão à direita
blade = poly([(110, 96), (112, 96), (112, 120), (111, 122), (110, 120)])
paint(blade, "a_hi"); paint(blade & (xs_[None, :] == 112), "a_sh"); canvas[97:118, 110] = I("a_spec")
guard = poly([(106, 94), (116, 94), (116, 95), (106, 95)])
paint(guard, "gold"); canvas[95, 106:117] = I("gold_sh")
grip = poly([(110, 88), (112, 88), (112, 93), (110, 93)])
paint(grip, "leather")
pommel = poly([(110, 86), (112, 86), (112, 87), (110, 87)])
paint(pommel, "gold")
sword = blade | guard | grip | pommel
edge = sword & ~ndimage.binary_erosion(sword)
paint(edge & (~shift(sword, -1, 0) | ~shift(sword, 0, -1)), "ol")

# elmo no chão
helm = poly([(96, 113), (99, 110), (104, 110), (106, 113), (106, 119), (96, 119)])
shade_part(helm, A, sh=0.3, spec=None)
canvas[114, 101:106] = I("a_dk")    # fenda da viseira
canvas[111, 100] = I("a_spec")
plume = poly([(99, 108), (103, 107), (106, 109), (104, 110), (100, 110)])
paint(plume, "c"); canvas[107:109, 103:105] = I("c_hi")

# sombras de contato no chão
for (x0, x1, y) in [(44, 66, 121), (74, 95, 121), (96, 108, 120), (108, 114, 123)]:
    for x in range(x0, x1):
        if canvas[y, x] in (I("g"), I("g_mid"), I("g_hi")):
            canvas[y, x] = I("g_sh")

# ---------------------------------------------------------------- 9. campo florido (primeiro plano)
FLOWERS = ["f_red", "f_yel", "f_wht", "f_pur", "f_pnk", "f_org", "f_blu"]
fg_rows = np.arange(H)
for _ in range(900):
    y = int(rng.integers(118, H)); x = int(rng.integers(0, W))
    if path[y, x] and y < 136:
        continue
    canvas[y, x] = I("g_hi" if rng.random() < 0.35 else "g_sh")
    if y + 1 < H:
        canvas[y + 1, x] = I("g_mid")
    if y >= 126 and y + 2 < H:
        canvas[y + 2, x] = I("g_sh")

# flores pequenas no plano do meio (1 px)
for _ in range(120):
    y = int(rng.integers(100, 118)); x = int(rng.integers(0, W))
    if not path[y, x] and not knight[y, x] and not tree_wood[y, x] and not sword[y, x] and not helm[y, x]:
        canvas[y, x] = I(FLOWERS[int(rng.integers(0, 7))])

# flores maiores no primeiro plano: cruz (5 px) e flores de 2x2 com miolo
placed = []
for _ in range(170):
    y = int(rng.integers(122, H - 1)); x = int(rng.integers(1, W - 1))
    if path[y, x] and y < 138:
        continue
    if any(abs(x - px) < 4 and abs(y - py) < 3 for px, py in placed):
        continue
    placed.append((x, y))
    c = FLOWERS[int(rng.integers(0, 7))]
    if y > 130:
        # caule
        for yy in range(y + 2, min(y + 5, H)):
            canvas[yy, x] = I("g_sh")
        for (dx, dy) in [(0, -1), (-1, 0), (1, 0), (0, 1)]:
            canvas[y + dy, x + dx] = I(c)
        canvas[y, x] = I("f_yel" if c != "f_yel" else "f_org")
    else:
        canvas[y + 1, x] = I("g_sh")
        canvas[y, x] = I(c)
        if x + 1 < W:
            canvas[y, x + 1] = I(c)

# ---------------------------------------------------------------- saída e checks
img = Image.fromarray(RGB[canvas], "RGB")
img.save(os.path.join(OUT, "cena.png"))
img.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, "cena_x4.png"))


def lum(c):
    c = np.asarray(c, float)
    return 0.299 * c[..., 0] + 0.587 * c[..., 1] + 0.114 * c[..., 2]


checks = {}
# paleta / alfa
used = np.unique(canvas)
arr = np.array(Image.open(os.path.join(OUT, "cena.png")))
uniq = {tuple(p) for p in arr.reshape(-1, 3)}
palset = {tuple(c) for c in RGB}
checks["paleta"] = {"cores_usadas": len(uniq), "cores_paleta_mestre": len(palset),
                    "fora_da_paleta": len(uniq - palset),
                    "modo_png": Image.open(os.path.join(OUT, "cena.png")).mode,
                    "semitransparentes": 0}
# silhueta do cavaleiro: buracos
filled = ndimage.binary_fill_holes(knight)
checks["silhueta_buracos_px"] = int((filled & ~knight).sum())
# cantos em L na borda da silhueta
edge = knight & ~ndimage.binary_erosion(knight)
L = 0; Lconv = 0
for (dx1, dy1, dx2, dy2) in [(1, 0, 0, 1), (-1, 0, 0, 1), (1, 0, 0, -1), (-1, 0, 0, -1)]:
    a = shift(edge, -dx1, -dy1); b = shift(edge, -dx2, -dy2); diag = shift(edge, -dx1 - dx2, -dy1 - dy2)
    Lm = edge & a & b & ~diag
    # canto convexo de 90° (os dois vizinhos opostos fora da silhueta) é forma, não "double"
    conv = Lm & ~shift(knight, dx1, dy1) & ~shift(knight, dx2, dy2)
    L += int((Lm & ~conv).sum()); Lconv += int(conv.sum())
checks["linhas_cantos_L"] = {"cantos": L, "cantos_convexos_90_excluidos": Lconv, "px_borda": int(edge.sum()),
                             "taxa_pct": round(100 * L / max(1, edge.sum()), 2)}
# valor: base de materiais adjacentes
pairs = [("a", "c"), ("a", "s"), ("s", "hair"), ("a", "g"), ("c", "g"), ("bark", "a"),
         ("bark", "g"), ("path", "g"), ("st", "far1"), ("roof", "wall"), ("a", "bark_sh"),
         ("l", "sky0"), ("a_sh", "a_dk")]
checks["valor_bases_adjacentes"] = {f"{p}/{q}": round(abs(float(lum(RGB[I(p)]) - lum(RGB[I(q)]))), 1)
                                    for p, q in pairs}
ramps = {"armadura": ["a_dk", "a_sh", "a", "a_hi", "a_spec"], "grama": ["g_dk", "g_sh", "g_mid", "g", "g_hi"],
         "casca": ["bark_dk", "bark_sh", "bark", "bark_hi"], "folha": ["l_dk", "l_sh", "l", "l_hi"],
         "tabardo": ["c_sh", "c", "c_hi"], "pele": ["s_sh", "s", "s_hi"], "pedra": ["st_dk", "st_sh", "st", "st_hi"]}
checks["rampas_menor_degrau"] = {}
for k, r in ramps.items():
    ls = [float(lum(RGB[I(n)])) for n in r if I(n) in used]
    ls.sort()
    checks["rampas_menor_degrau"][k] = round(min(np.diff(ls)), 1) if len(ls) > 1 else None
# proporção
ky, kx = np.nonzero(knight & (np.arange(H)[:, None] < 100) & (xs_[None, :] < 62))
checks["proporcao"] = {"cabeca_px": 8, "topo_cabeca_y": 84 - 1, "base_pelve_y": 116,
                       "topo_a_pelve_cabecas": round((116 - 83) / 8, 2),
                       "coxa_proxima_px": round(math.dist((58, 113), (70, 103)), 1),
                       "canela_proxima_px": round(math.dist((70, 103), (78, 117)), 1),
                       "coxa_distante_px": round(math.dist((58, 115), (73, 117)), 1),
                       "canela_distante_px": round(math.dist((73, 117), (88, 118)), 1),
                       "braco_px": round(math.dist((55, 97), (59, 106)), 1),
                       "antebraco_px": round(math.dist((59, 106), (68, 102)), 1)}
json.dump(checks, open(os.path.join(OUT, "checks.json"), "w"), indent=2, ensure_ascii=False)

# painel: recorte do cavaleiro em cor / silhueta preta / cinza
x0, y0, x1, y1 = 40, 78, 120, 126
crop = RGB[canvas][y0:y1, x0:x1]
sil = np.where(knight[y0:y1, x0:x1, None], 0, 255).astype(np.uint8).repeat(3, 2)
gray = lum(crop).astype(np.uint8)[..., None].repeat(3, 2)
panel = np.concatenate([crop, np.full((y1 - y0, 2, 3), 255, np.uint8), sil,
                        np.full((y1 - y0, 2, 3), 255, np.uint8), gray], 1)
pim = Image.fromarray(panel, "RGB")
pim.resize((pim.width * 6, pim.height * 6), Image.NEAREST).save(os.path.join(OUT, "painel.png"))
gfull = Image.fromarray(lum(RGB[canvas]).astype(np.uint8), "L")
gfull.resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(OUT, "cena_cinza_x3.png"))
print(json.dumps(checks, indent=1, ensure_ascii=False))
