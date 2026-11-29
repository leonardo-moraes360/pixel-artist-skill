"""Cena: cavaleiro sentado escorado numa arvore, campo florido, caminho ate a vila, castelo na colina.

Gera cena.png (256x144 nativo), cena_x4.png, painel.png (cor | silhueta | cinza) e checks.json.
Uso: pixely/.venv/bin/python -I gerar_cena.py
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 256, 144
rng = np.random.default_rng(8)

# ---------------------------------------------------------------- paleta mestre
PAL = {
    # ceu
    "sky0": (112, 168, 222), "sky1": (142, 192, 234), "sky2": (178, 214, 240), "sky3": (210, 228, 238),
    "cloud": (240, 244, 248), "cloud_sh": (198, 214, 232),
    # serras distantes
    "mtn_hi": (168, 192, 206), "mtn": (146, 172, 192),
    # colina
    "hill_hi": (150, 192, 150), "hill": (116, 162, 132), "hill_sh": (88, 130, 120),
    # castelo (pedra fria, distante)
    "cs_hi": (200, 202, 210), "cs": (162, 166, 182), "cs_sh": (122, 126, 150), "cs_dk": (86, 90, 116),
    "croof": (132, 88, 108), "croof_sh": (98, 66, 92), "flag": (190, 72, 72),
    # vila
    "vw": (228, 214, 182), "vw_sh": (186, 170, 148), "vr": (178, 98, 74), "vr_sh": (134, 72, 66),
    # campo medio
    "mg_hi": (122, 190, 120), "mg": (84, 160, 106), "mg_sh": (60, 126, 98),
    # caminho
    "p_hi": (228, 202, 152), "p": (202, 170, 120), "p_sh": (162, 130, 94), "p_dk": (122, 96, 74),
    # grama esmeralda (primeiro plano)
    "em_hi": (96, 214, 140), "em": (38, 170, 104), "em_sh": (20, 122, 86), "em_dk": (12, 78, 68),
    # arvore
    "b_hi": (142, 104, 70), "b": (100, 70, 50), "b_sh": (72, 50, 42), "b_dk": (48, 34, 36),
    "l_hi": (138, 202, 82), "l": (80, 152, 64), "l_sh": (44, 108, 60), "l_dk": (24, 68, 54),
    # armadura
    "st_w": (238, 242, 248), "st_hi": (194, 204, 218), "st": (144, 156, 176), "st_sh": (96, 106, 132),
    "st_dk": (62, 68, 94), "ol": (34, 30, 46),
    # tecido vermelho (capa, pluma, escudo)
    "r_hi": (232, 102, 84), "r": (196, 54, 62), "r_sh": (134, 34, 56),
    # ouro
    "g_hi": (250, 222, 112), "g": (214, 166, 66), "g_sh": (150, 104, 52),
    # flores
    "fl_y": (252, 226, 84), "fl_m": (234, 94, 170), "fl_v": (152, 134, 242), "fl_w": (246, 240, 230),
    "fl_o": (246, 142, 62), "fl_m_sh": (170, 58, 132), "fl_v_sh": (104, 88, 196),
}
NAMES = list(PAL)
IDX = {n: i for i, n in enumerate(NAMES)}
img = np.zeros((H, W), np.int16)  # indices da paleta
YY, XX = np.mgrid[0:H, 0:W]


def put(mask, name):
    img[mask] = IDX[name]


def poly(points):
    m = Image.new("L", (W, H), 0)
    ImageDraw.Draw(m).polygon(points, fill=1)
    return np.array(m, bool)


def ellipse(cx, cy, rx, ry):
    return ((XX - cx) / (rx + 0.5)) ** 2 + ((YY - cy) / (ry + 0.5)) ** 2 <= 1.0


def shade(mask, ramp, wu=0.62, wv=0.38, t_hi=0.18, t_sh=0.72, t_dk=None):
    """Sombra volumetrica com luz alta a esquerda: posicao relativa dentro da peca."""
    if not mask.any():
        return
    ys, xs = np.nonzero(mask)
    u = np.zeros(mask.shape)
    v = np.zeros(mask.shape)
    for y in np.unique(ys):
        row = xs[ys == y]
        a, b = row.min(), row.max()
        u[y, a:b + 1] = (np.arange(a, b + 1) - a) / max(1, b - a)
    for x in np.unique(xs):
        col = ys[xs == x]
        a, b = col.min(), col.max()
        v[a:b + 1, x] = (np.arange(a, b + 1) - a) / max(1, b - a)
    s = wu * u + wv * v
    out = np.full(mask.shape, ramp[1], object)
    out[s < t_hi] = ramp[0]
    out[s >= t_sh] = ramp[2]
    if t_dk is not None and len(ramp) > 3:
        out[s >= t_dk] = ramp[3]
    for n in set(ramp):
        put(mask & (out == n), n)


# ---------------------------------------------------------------- ceu (ultimo plano)
HOR = 86
bands = [(0, 18, "sky0"), (18, 40, "sky1"), (40, 62, "sky2"), (62, HOR, "sky3")]
for a, b, n in bands:
    img[a:b] = IDX[n]
# transicao entre faixas com xadrez 2 linhas (gradiente)
for a, _, n in bands[1:]:
    prev = bands[[x[2] for x in bands].index(n) - 1][2]
    for dy in (-1, 0):
        y = a + dy
        img[y, ((np.arange(W) + y) % 2) == 0] = IDX[n if dy == -1 else prev]

# nuvens
for cx, cy, s in [(112, 16, 1.0), (232, 12, 0.8), (140, 50, 0.6)]:
    c = np.zeros((H, W), bool)
    for dx, dy, rx, ry in [(-10, 2, 7, 3), (-2, 0, 8, 4), (8, 2, 7, 3), (2, 3, 12, 2)]:
        c |= ellipse(cx + dx * s, cy + dy * s, rx * s, ry * s)
    put(c, "cloud")
    lower = c & ~np.roll(c, -2, axis=0)
    put(lower, "cloud_sh")

# serras distantes a esquerda
xs = np.arange(W)
ridge = (74 + 5 * np.sin(xs / 13.0) + 3 * np.sin(xs / 5.3 + 1)).astype(int)
mtn = (YY >= ridge[None, :]) & (YY < HOR + 2) & (XX < 150)
put(mtn, "mtn")
put(mtn & (YY <= ridge[None, :] + 1) & (np.sin(xs / 13.0)[None, :] < 0.2), "mtn_hi")

# ---------------------------------------------------------------- colina + castelo
hill_pts = [(104, 92)]
for x in range(104, 257, 2):
    t = (x - 184) / 58.0
    y = 40 + 46 * (t * t) if x < 184 else 40 + 34 * (((x - 184) / 72.0) ** 2) * 1.0
    hill_pts.append((x, min(92, y)))
hill_pts += [(256, 92)]
hill = poly(hill_pts) & (YY >= 38)
put(hill, "hill")
# face iluminada a esquerda do pico, sombra a direita
put(hill & (XX < 184) & (YY < 38 + (184 - XX) * 0.55), "hill_hi")
put(hill & (XX > 196) & (YY < 46 + (XX - 196) * 0.5), "hill_sh")
# textura de mato na colina (pontos espalhados)
dots = hill & (rng.random((H, W)) < 0.05)
put(dots & (img == IDX["hill"]), "hill_sh")
put(dots & (img == IDX["hill_hi"]), "hill")

# castelo
def rect(x0, y0, x1, y1):
    return (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)

wall = rect(170, 30, 204, 44)
keep = rect(181, 16, 193, 36)
t_l = rect(166, 22, 173, 44)
t_r = rect(201, 22, 208, 44)
for part in (wall, keep, t_l, t_r):
    shade(part, ["cs_hi", "cs", "cs_sh"], wu=0.9, wv=0.1, t_hi=0.22, t_sh=0.7)
# ameias (merloes de 2 px com vao de 1 px)
for x0, x1, y in [(170, 204, 29), (181, 193, 15)]:
    for x in range(x0, x1 + 1):
        if (x - x0) % 3 != 2:
            img[y - 1:y + 1, x] = IDX["cs" if x < (x0 + x1) / 2 + 6 else "cs_sh"]
# telhados conicos nas torres
for cx in (169.5, 204.5):
    roof = poly([(cx - 5, 22), (cx + 5, 22), (cx, 12)])
    put(roof, "croof")
    put(roof & (XX > cx), "croof_sh")
# bandeira no torreao
img[8:16, 187] = IDX["cs_dk"]
put(rect(188, 8, 192, 9), "flag")
put(rect(188, 10, 190, 10), "flag")
# janelas, portao e juntas
for x, y in [(169, 27), (205, 27), (184, 21), (189, 21), (184, 27), (189, 27), (177, 34), (198, 34)]:
    img[y:y + 2, x] = IDX["cs_dk"]
put(rect(185, 38, 189, 44) & ~((XX == 185) & (YY == 38)) & ~((XX == 189) & (YY == 38)), "cs_dk")
img[44, 166:209] = IDX["cs_dk"]
# muralha descendo a colina (fortificacao externa)
for x in range(150, 166):
    y = int(round(44 + (166 - x) * 0.78))
    img[y - 2:y + 1, x] = IDX["cs_sh"]
    img[y - 2, x] = IDX["cs"]
    if x % 3 == 0:
        img[y - 3, x] = IDX["cs"]
for x in range(209, 226):
    y = int(round(44 + (x - 209) * 0.45))
    img[y - 2:y + 1, x] = IDX["cs_sh"]
    if x % 3 == 0:
        img[y - 3, x] = IDX["cs_sh"]

# ---------------------------------------------------------------- vila no pe da colina
houses = [(138, 84, 7, 4), (147, 82, 8, 5), (157, 85, 6, 4), (166, 81, 9, 5), (178, 84, 7, 4),
          (188, 82, 8, 5), (199, 85, 6, 4), (208, 83, 8, 4), (153, 88, 7, 4), (184, 88, 8, 4),
          (196, 89, 6, 3), (171, 88, 6, 3)]
# arvorezinhas atras das casas
for tx, ty in [(144, 80), (162, 79), (186, 79), (204, 80), (216, 82), (134, 83)]:
    t = ellipse(tx, ty, 3, 3)
    put(t, "mg_sh")
    put(t & (XX < tx) & (YY < ty), "mg")
for hx, hy, hw, hh in houses:
    body = rect(hx, hy, hx + hw - 1, hy + hh - 1)
    put(body, "vw")
    put(body & (XX >= hx + hw - 2), "vw_sh")
    roof = poly([(hx - 1, hy), (hx + hw, hy), (hx + hw // 2, hy - hw // 2 - 1)])
    put(roof, "vr")
    put(roof & (XX > hx + hw // 2), "vr_sh")
    img[hy + hh - 2:hy + hh, hx + 1] = IDX["b_sh"]  # porta
# torre da igreja
ch = rect(174, 72, 177, 84)
put(ch, "vw")
put(ch & (XX == 177), "vw_sh")
put(poly([(173, 72), (178, 72), (175.5, 65)]), "vr_sh")

# ---------------------------------------------------------------- campo medio
field = YY >= 90
field |= (YY >= HOR) & (XX < 110)
field &= ~((YY < 92) & hill & (XX >= 110))
field |= (YY >= HOR + 1) & (XX < 132) & ~hill
# a borda superior do campo ondula um pouco
edge = (HOR + 2 + 2 * np.sin(xs / 9.0)).astype(int)
field &= (YY >= edge[None, :]) | (XX >= 104)
field &= ~((YY < 92) & (XX >= 132) & (XX <= 222))
put(field & (YY < 104), "mg")
put(field & (YY < 104) & (YY >= 99) & ((XX + YY) % 2 == 0), "em")
put(field & (YY >= 104), "em")
put(field & (YY < 92), "mg_hi")

# caminho: da beira inferior ate a vila, afinando com a distancia
path = np.zeros((H, W), bool)
ctrl_y = np.array([90, 100, 112, 126, 144])
ctrl_x = np.array([170, 160, 146, 150, 172])
for y in range(89, H):
    cx = np.interp(y, ctrl_y, ctrl_x)
    hw = 1.5 + (y - 89) * 0.30
    path[y, int(round(cx - hw)):int(round(cx + hw)) + 1] = True
put(path, "p")
pe = path & ~ndimage.binary_erosion(path)
put(pe & (XX > np.interp(YY, ctrl_y, ctrl_x)), "p_sh")
put(pe & (XX <= np.interp(YY, ctrl_y, ctrl_x)) & (YY > 100), "p_dk")
pt = path & ~pe & (rng.random((H, W)) < 0.10) & (YY > 98)
put(pt & (rng.random((H, W)) < 0.5), "p_hi")
put(pt & (img == IDX["p"]), "p_sh")
# sulcos de roda
for off in (-0.35, 0.35):
    for y in range(104, H):
        cx = np.interp(y, ctrl_y, ctrl_x)
        hw = 1.5 + (y - 89) * 0.30
        x = int(round(cx + off * hw))
        if (y // 3) % 2 == 0:
            img[y, x] = IDX["p_sh"]

# ---------------------------------------------------------------- arvore (segundo plano)
TRUNK_R = 56
trunk = poly([(38, 120), (41, 112), (42, 60), (40, 48), (44, 46), (47, 58), (52, 56), (55, 50),
              (58, 52), (54, 62), (54, 110), (58, 120)])
shade(trunk, ["b_hi", "b", "b_sh", "b_dk"], wu=0.92, wv=0.08, t_hi=0.22, t_sh=0.62, t_dk=0.86)
# raizes
roots = np.zeros((H, W), bool)
for pts in [[(30, 121), (40, 114), (42, 121)], [(52, 114), (62, 121), (52, 121)], [(43, 116), (47, 123), (40, 123)]]:
    r = poly(pts)
    roots |= r
    put(r, "b")
    put(r & (YY >= r.nonzero()[0].max() - 1), "b_sh")
# textura de casca: estrias verticais no tom seguinte distinto
for x in range(42, 55, 3):
    y0 = int(rng.integers(60, 75))
    for y in range(y0, int(rng.integers(95, 115))):
        if trunk[y, x] and y % 7 != 0:
            cur = NAMES[img[y, x]]
            nxt = {"b_hi": "b", "b": "b_sh", "b_sh": "b_dk", "b_dk": "b_dk"}[cur]
            img[y, x] = IDX[nxt]
# no de galho
put(ellipse(47, 82, 1, 2), "b_dk")
put(ellipse(46, 81, 0, 0), "b_sh")

# copa: aglomerados de folhas, de tras para frente
clusters = [
    (26, 40, 15, 0.9), (70, 36, 14, 0.9), (48, 22, 17, 0.7), (16, 54, 10, 1.0), (80, 54, 10, 1.0),
    (34, 54, 13, 0.8), (60, 54, 13, 0.8), (36, 30, 12, 0.6), (60, 26, 12, 0.6), (48, 44, 12, 0.7),
]
canopy = np.zeros((H, W), bool)
for cx, cy, r, dark in clusters:
    blob = ellipse(cx, cy, r, r * 0.8)
    # borda recortada em folhas: sub-circulos ao redor
    for a in np.linspace(0, 2 * np.pi, 10, endpoint=False):
        blob |= ellipse(cx + np.cos(a) * r * 0.9, cy + np.sin(a) * r * 0.72, 3, 2)
    d = ((XX - cx) + (YY - cy)) / (r * 1.3)
    tone = np.where(d < -0.55, 0, np.where(d < 0.2, 1, np.where(d < 0.75, 2, 3)))
    tone = np.clip(tone + (1 if dark >= 1.0 else 0), 0, 3)
    # textura: pontos que deslocam para o proximo tom distinto (dither esparso so na folhagem)
    noise = rng.random((H, W))
    tone = np.where((noise < 0.12) & (tone < 3), tone + 1, tone)
    tone = np.where((noise > 0.93) & (tone > 0), tone - 1, tone)
    ramp = ["l_hi", "l", "l_sh", "l_dk"]
    for k in range(4):
        put(blob & (tone == k), ramp[k])
    canopy |= blob
# galhos visiveis entre a folhagem
for x0, y0, x1, y1 in [(46, 58, 40, 53), (53, 56, 59, 51)]:
    n = max(abs(x1 - x0), abs(y1 - y0))
    for i in range(n + 1):
        x = int(round(x0 + (x1 - x0) * i / n))
        y = int(round(y0 + (y1 - y0) * i / n))
        if i % 4 != 3:
            img[y, x] = IDX["b_sh"]
# contorno inferior da copa escuro (oclusao)
under = canopy & ~np.roll(canopy, -1, axis=0)
put(under, "l_dk")

# sombra projetada da arvore no chao (luz alta a esquerda -> sombra a direita/baixo)
shadow = ellipse(66, 121, 34, 4) & ~trunk
put(shadow & (img == IDX["em"]), "em_sh")
put(shadow & ellipse(60, 121, 22, 2) & (img == IDX["em_sh"]), "em_dk")

# ---------------------------------------------------------------- cavaleiro sentado
# Cabeca = 7 px. Em pe: 7,5 cabecas = 52 px. Topo do elmo y=88, pelve 4 cabecas abaixo (y=116).
HEAD = 7
TOP = 88
K = {}   # nome -> (mascara, material, profundidade)

def part(name, mask, mat, depth):
    K[name] = (mask, mat, depth)

RAMPS = {
    "steel": ["st_hi", "st", "st_sh", "st_dk"],
    "steel_far": ["st", "st_sh", "st_dk", "st_dk"],
    "red": ["r_hi", "r", "r_sh", "r_sh"],
    "leather": ["b_hi", "b", "b_sh", "b_dk"],
    "gold": ["g_hi", "g", "g_sh", "g_sh"],
}

# capa atras das costas, caindo no chao a esquerda (entre tronco e costas)
part("capa", poly([(55, 97), (59, 96), (60, 112), (58, 120), (46, 121), (49, 116), (53, 108)]), "red", 0)
# perna de tras (estendida)
part("coxa_tras", poly([(58, 112), (67, 111), (78, 114), (78, 119), (58, 119)]), "steel_far", 1)
part("canela_tras", poly([(78, 114), (89, 115), (89, 119), (78, 119)]), "steel_far", 1)
part("pe_tras", poly([(88, 112), (91, 111), (93, 119), (88, 119)]), "steel_far", 1)
# tronco (peitoral), recostado no tronco da arvore
part("tronco", poly([(57, 97), (66, 96), (69, 99), (70, 104), (68, 110), (67, 116), (57, 117), (56, 104)]), "steel", 2)
part("cinto", rect(57, 110, 68, 111), "leather", 3)
part("fralda", poly([(57, 112), (67, 112), (68, 117), (57, 118)]), "red", 3)
# perna da frente (joelho levantado)
part("coxa_frente", poly([(59, 113), (66, 108), (74, 101), (78, 104), (70, 115), (61, 118)]), "steel", 4)
part("joelheira", ellipse(76, 103, 2, 2), "steel", 5)
part("canela_frente", poly([(74, 104), (78, 104), (81, 117), (76, 118)]), "steel", 4)
part("pe_frente", poly([(75, 116), (83, 116), (85, 120), (75, 120)]), "steel", 5)
# cabeca: elmo
part("elmo", poly([(60, 89), (62, TOP), (66, TOP), (68, 90), (68, 95), (60, 95), (59, 92)]), "steel", 6)
part("gorjal", rect(61, 95, 66, 97), "steel", 5)
part("pluma", poly([(61, TOP), (57, 85), (54, 86), (52, 90), (55, 88), (58, 89)]), "red", 7)
# braco da frente apoiado sobre o joelho
part("braco", poly([(61, 99), (65, 98), (71, 102), (69, 106), (61, 103)]), "steel", 8)
part("antebraco", poly([(69, 102), (76, 99), (78, 102), (70, 106)]), "steel", 9)
part("manopla", poly([(77, 99), (80, 99), (81, 103), (78, 104)]), "steel", 10)
part("ombreira", ellipse(63, 99, 3, 2), "steel", 11)

# espada cravada no chao, ao alcance
sword = {}
sword["lamina"] = rect(100, 104, 101, 121)
sword["guarda"] = rect(97, 103, 104, 103)
sword["punho"] = rect(100, 99, 101, 102)
sword["pomo"] = rect(100, 98, 101, 98)
# escudo encostado no tronco, a esquerda
shield = poly([(27, 104), (37, 104), (37, 112), (32, 121), (27, 112)])

knight_lab = np.full((H, W), -1, int)
order = sorted(K, key=lambda n: K[n][2])
for n in order:
    knight_lab[K[n][0]] = order.index(n)
knight = knight_lab >= 0
# fecha buracos internos da silhueta (vaos de 1 px entre pecas)
holes = ndimage.binary_fill_holes(knight) & ~knight
for y, x in zip(*np.nonzero(holes)):
    nb = knight_lab[max(0, y - 1):y + 2, max(0, x - 1):x + 2]
    knight_lab[y, x] = nb.max()
knight = knight_lab >= 0
# limpeza de doubles: remove pixel de canto em L na borda (2 vizinhos ortogonais e diagonal interna)
for _ in range(2):
    rem = []
    for y, x in zip(*np.nonzero(knight)):
        n = [knight[y - 1, x], knight[y, x + 1], knight[y + 1, x], knight[y, x - 1]]
        if sum(n) != 2:
            continue
        for a, b, dy, dx in [(0, 1, -1, 1), (1, 2, 1, 1), (2, 3, 1, -1), (3, 0, -1, -1)]:
            if n[a] and n[b] and knight[y + dy, x + dx]:
                # mantem pontas estruturais (pluma, pe, manopla)
                rem.append((y, x))
    for y, x in rem:
        knight_lab[y, x] = -1
    knight = knight_lab >= 0

for i, n in enumerate(order):
    m = knight_lab == i
    mat = K[n][1]
    ramp = RAMPS[mat]
    small = (np.ptp(np.nonzero(m)[1]) + 1 if m.any() else 0) < 6
    if small:
        put(m, ramp[1])
        put(m & ~np.roll(m, -1, 1), ramp[2])
    else:
        shade(m, ramp, t_hi=0.2, t_sh=0.72)
# oclusao: peca de tras do mesmo material encostada numa peca da frente escurece
mat_of = np.array([K[n][1].split("_")[0] for n in order])
for y, x in zip(*np.nonzero(knight)):
    L = knight_lab[y, x]
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        M = knight_lab[y + dy, x + dx]
        if M >= 0 and M != L and K[order[M]][2] > K[order[L]][2] and mat_of[M] == mat_of[L]:
            img[y, x] = IDX["st_dk"] if mat_of[L] == "steel" else IDX["r_sh"]
            break
# detalhes: viseira, brilho especular, rebites
img[91, 64:68] = IDX["ol"]
img[93, 66] = IDX["st_dk"]
img[89, 62] = IDX["st_w"]
img[100, 61] = IDX["st_w"]
img[102, 59] = IDX["st_w"]
img[106, 61:67] = IDX["st_sh"]   # placa do abdome
img[103, 75] = IDX["st_w"]
img[111, 62] = IDX["g"]          # fivela

# contorno seletivo: lado da luz (cima/esquerda) = tom mais escuro do material; sombra/baixo = cor de contorno
border = knight & ~ndimage.binary_erosion(knight)
for y, x in zip(*np.nonzero(border)):
    mat = K[order[knight_lab[y, x]]][1]
    out_r = not knight[y, x + 1]
    out_d = not knight[y + 1, x]
    if out_r or out_d:
        img[y, x] = IDX["ol"]
    else:
        img[y, x] = IDX[RAMPS[mat][3]]

# espada e escudo (props, < 6 px de largura na lamina: 2 tons)
put(sword["lamina"] & (XX == 100), "st_hi")
put(sword["lamina"] & (XX == 101), "st_sh")
img[121, 100:102] = IDX["em_dk"]  # ponta enterrada
put(sword["guarda"], "g")
img[103, 104] = IDX["g_sh"]
img[103, 97] = IDX["g_hi"]
put(sword["punho"], "b")
put(sword["punho"] & (XX == 101), "b_sh")
put(sword["pomo"], "g")
img[98, 101] = IDX["g_sh"]
img[122, 100:103] = IDX["em_sh"]  # sombra da espada
shade(shield, ["r_hi", "r", "r_sh"], wu=0.8, wv=0.2, t_hi=0.22, t_sh=0.72)
put(shield & ~ndimage.binary_erosion(shield), "st")
put(shield & ~ndimage.binary_erosion(shield) & (XX >= 33), "st_sh")
put(rect(31, 106, 32, 116), "g")
put(rect(28, 109, 35, 110), "g")
img[109:111, 32] = IDX["g_sh"]
img[116, 32] = IDX["g_sh"]
img[105, 28] = IDX["st_w"]

# ---------------------------------------------------------------- primeiro plano: campo florido esmeralda
fg_top = (124 + 2 * np.sin(xs / 11.0)).astype(int)
fg = YY >= fg_top[None, :]
put(fg & ~path, "em")
put(fg & ~path & (YY >= 138), "em_sh")
put(fg & ~path & (YY >= 134) & (YY < 138) & ((XX + YY) % 2 == 0), "em_sh")
protect = knight | trunk | roots | shield | ndimage.binary_dilation(sword["lamina"] | sword["guarda"])
# tufos de grama (laminas de 1 px; altura cresce com a proximidade)
for _ in range(520):
    x = int(rng.integers(0, W))
    y = int(rng.integers(100, H))
    if path[y, x] and y < 130:
        continue
    if protect[max(0, y - 4):y + 1, x].any():
        continue
    h = 1 + int((y - 100) / 14)
    col = "em_hi" if rng.random() < 0.55 else "em_dk"
    if y < 112:
        col = "em" if col == "em_hi" else "em_sh"
    for k in range(h):
        if 0 <= y - k < H:
            img[y - k, x] = IDX[col]
    if h >= 3 and x + 1 < W:
        img[y - h + 1, x + 1] = IDX[col]
# bordas do caminho invadidas pela grama no primeiro plano
for y in range(126, H):
    cx = np.interp(y, ctrl_y, ctrl_x)
    hw = 1.5 + (y - 89) * 0.30
    for side in (-1, 1):
        x = int(round(cx + side * hw))
        if rng.random() < 0.6 and 0 <= x < W:
            img[y - 1:y + 1, x] = IDX["em"]

# flores: perto = cruz de 5 px com miolo; meio = 2 px; longe = 1 px
FLOW = [("fl_y", "g_sh", "g"), ("fl_m", "fl_y", "fl_m_sh"), ("fl_v", "fl_y", "fl_v_sh"),
        ("fl_w", "fl_y", "cloud_sh"), ("fl_o", "fl_y", "r")]
occupied = np.zeros((H, W), bool)
def place(n, ymin, ymax, kind):
    c = 0
    tries = 0
    while c < n and tries < n * 30:
        tries += 1
        x = int(rng.integers(2, W - 2))
        y = int(rng.integers(ymin, ymax))
        if path[y, x] or knight[max(0, y - 2):y + 3, max(0, x - 2):x + 3].any():
            continue
        if protect[y, x] or (98 <= x <= 104 and y < 123):
            continue
        if occupied[y - 2:y + 3, x - 2:x + 3].any():
            continue
        # cores em manchas: escolhe pela posicao (campo em faixas de cor)
        k = int((np.sin(x / 17.0 + y / 9.0) + 1) * 2.49 + rng.integers(0, 2)) % 5
        petal, core, sh = FLOW[k]
        if kind == "near":
            for dy, dx in ((-1, 0), (0, -1), (0, 1), (1, 0)):
                img[y + dy, x + dx] = IDX[petal]
            img[y + 1, x + 1 if x + 1 < W else x] = IDX[sh]
            img[y, x] = IDX[core]
            img[y + 2, x] = IDX["em_dk"]
        elif kind == "mid":
            img[y, x] = IDX[petal]
            img[y, x + 1] = IDX[sh]
            img[y + 1, x] = IDX["em_dk"]
        else:
            img[y, x] = IDX[petal]
        occupied[y, x] = True
        c += 1

place(120, 132, H - 2, "near")
place(170, 120, 134, "mid")
place(160, 98, 122, "far")

# ---------------------------------------------------------------- saida
rgb = np.array([PAL[n] for n in NAMES], np.uint8)[img]
Image.fromarray(rgb, "RGB").save(os.path.join(OUT, "cena.png"))
Image.fromarray(rgb, "RGB").resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, "cena_x4.png"))

# ---------------------------------------------------------------- checks
def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

res = {}
used = {tuple(c) for c in rgb.reshape(-1, 3)}
res["cores_usadas"] = len(used)
res["cores_paleta"] = len(PAL)
res["fora_da_paleta"] = len(used - set(PAL.values()))
res["semitransparentes"] = 0  # PNG RGB sem canal alfa
km = knight
res["buracos_silhueta_cavaleiro"] = int((ndimage.binary_fill_holes(km) & ~km).sum())
B = km & ~ndimage.binary_erosion(km)
Ls = 0
for y, x in zip(*np.nonzero(B)):
    n = [B[y - 1, x], B[y, x + 1], B[y + 1, x], B[y, x - 1]]
    if sum(n) == 2 and not (n[0] and n[2]) and not (n[1] and n[3]):
        Ls += 1
res["cantos_L_borda_cavaleiro"] = f"{Ls}/{int(B.sum())} = {100 * Ls / B.sum():.1f}%"
pairs = [("st", "r"), ("st", "b"), ("st", "em"), ("st", "b_sh"), ("r", "b"), ("em", "p"), ("mg", "p"),
         ("cs", "sky1"), ("cs", "hill"), ("l", "sky2"), ("vw", "hill"), ("vr", "hill"), ("em", "fl_y"),
         ("em", "fl_m"), ("em", "fl_v"), ("em", "fl_w"), ("em", "fl_o"), ("b", "em"), ("l", "em")]
res["contraste_luminancia"] = {f"{a}/{b}": round(abs(lum(PAL[a]) - lum(PAL[b])), 1) for a, b in pairs}
ramps = {"aco": ["st_w", "st_hi", "st", "st_sh", "st_dk"], "vermelho": ["r_hi", "r", "r_sh"],
         "casca": ["b_hi", "b", "b_sh", "b_dk"], "folha": ["l_hi", "l", "l_sh", "l_dk"],
         "esmeralda": ["em_hi", "em", "em_sh", "em_dk"], "caminho": ["p_hi", "p", "p_sh", "p_dk"],
         "pedra_castelo": ["cs_hi", "cs", "cs_sh", "cs_dk"]}
res["menor_degrau_rampa"] = {k: round(min(abs(lum(PAL[a]) - lum(PAL[b])) for a, b in zip(v, v[1:])), 1)
                             for k, v in ramps.items()}
# saturacao media por plano (fundo deve ser menos saturado)
hsv = np.array(Image.fromarray(rgb).convert("HSV")).astype(float)
res["saturacao_media"] = {
    "ceu+fundo (y<86)": round(hsv[:86, :, 1].mean(), 1),
    "castelo": round(hsv[14:45, 166:209, 1].mean(), 1),
    "primeiro plano (y>=124)": round(hsv[124:, :, 1].mean(), 1),
}
res["tamanho"] = f"{W}x{H}"
res["cavaleiro_bbox"] = [int(np.nonzero(km)[1].min()), int(np.nonzero(km)[0].min()),
                         int(np.nonzero(km)[1].max()), int(np.nonzero(km)[0].max())]
json.dump(res, open(os.path.join(OUT, "checks.json"), "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))

# painel: cor | silhueta preta do cavaleiro | escala de cinza
sil = np.where(km[..., None], 0, 255).astype(np.uint8).repeat(3, 2)
gray = np.array(Image.fromarray(rgb).convert("L").convert("RGB"))
panel = np.concatenate([rgb, np.full((H, 2, 3), 255, np.uint8), sil,
                        np.full((H, 2, 3), 255, np.uint8), gray], 1)
Image.fromarray(panel).resize((panel.shape[1] * 3, H * 3), Image.NEAREST).save(os.path.join(OUT, "painel.png"))
# recorte ampliado do cavaleiro (6x) para conferencia
crop = rgb[80:126, 20:110]
Image.fromarray(crop).resize((crop.shape[1] * 6, crop.shape[0] * 6), Image.NEAREST).save(
    os.path.join(OUT, "cavaleiro_x6.png"))
