"""Gera a cena 'cavaleiro escorado na arvore' em pixel art (256x144).

Uso: python -I gerar_cena.py   (escreve cena.png, cena_x4.png, painel_x3.png, checks.json)
Tudo e desenhado por codigo sobre um canvas de indices da paleta mestre (sem AA, sem alpha).
Luz unica: alto a esquerda.
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 256, 144
rng = np.random.default_rng(6)

# ---------------------------------------------------------------- paleta mestre
PAL = {
    # ceu
    "sky0": "#4f86c9", "sky1": "#6c9fda", "sky2": "#8fbbe6", "sky3": "#b9d8ef",
    "cloud": "#eef4f8", "cloud_sh": "#c5d6e6",
    # montanhas distantes
    "mt": "#9fb5c9", "mt_sh": "#869db6",
    # colina (fria, dessaturada)
    "hill_hi": "#8cb39a", "hill": "#739d86", "hill_sh": "#5e8676",
    # pedra do castelo
    "st_hi": "#cfcbd0", "st": "#aaa6b4", "st_sh": "#86849c", "st_dk": "#5c5c78",
    "roof_c": "#7a4a68", "roof_c_sh": "#5a3652", "flag": "#d04040",
    # vila
    "wall": "#e0cfa8", "wall_sh": "#b49e86", "roof": "#b8604a", "roof_sh": "#8a4444",
    "win": "#463c58",
    # caminho
    "path_hi": "#e0c890", "path": "#c4a472", "path_sh": "#9c7e5c",
    # grama esmeralda
    "g_hi": "#5fe08c", "g": "#2fb86c", "g_mid": "#1f9a5c", "g_sh": "#167a4e", "g_dk": "#0e5a40",
    # grama distante
    "fg1": "#78b48c", "fg2": "#5f9c7c",
    # tronco
    "bark_hi": "#9c7048", "bark": "#704a34", "bark_sh": "#5a3a2a", "bark_dk": "#3e2820",
    # folhagem
    "lf_hi": "#74c45e", "lf": "#449c48", "lf_sh": "#2c7a44", "lf_dk": "#1c583a",
    # armadura (aco)
    "ar_w": "#f6f9ff", "ar_hi": "#c6d0de", "ar": "#94a0b6", "ar_sh": "#66748e", "ar_dk": "#444c66",
    # tabardo / escudo
    "cl_hi": "#6a8ce0", "cl": "#4468c4", "cl_sh": "#2a3c7c",
    "gold": "#e8b844", "gold_sh": "#a87a2c",
    "plume": "#d83c48", "plume_sh": "#982c40",
    "leather": "#6a4630",
    # contorno
    "ol": "#261e34",
    # flores
    "fl_red": "#e84848", "fl_yel": "#f8d848", "fl_wht": "#f4f2e6", "fl_pink": "#f282b4",
    "fl_pur": "#9a62d6", "fl_blu": "#5a8cec", "fl_org": "#f29438",
}
NAMES = list(PAL)
IDX = {n: i for i, n in enumerate(NAMES)}
RGB = np.array([[int(PAL[n][k:k + 2], 16) for k in (1, 3, 5)] for n in NAMES], np.uint8)

canvas = np.zeros((H, W), np.int16)
knight = np.zeros((H, W), bool)          # mascara do personagem (para os checks)
material = np.full((H, W), -1, np.int16)  # material do cavaleiro por pixel


def I(n):
    return IDX[n]


def mask_from(draw_fn):
    im = Image.new("L", (W, H), 0)
    draw_fn(ImageDraw.Draw(im))
    return np.array(im) > 0


def put(mask, name):
    canvas[mask] = I(name)


def shift(m, dx, dy):
    """m deslocada: out[y,x] = m[y-dy, x-dx]; fora = False."""
    out = np.zeros_like(m)
    ys = slice(max(dy, 0), H + min(dy, 0))
    yd = slice(max(-dy, 0), H + min(-dy, 0))
    xs = slice(max(dx, 0), W + min(dx, 0))
    xd = slice(max(-dx, 0), W + min(-dx, 0))
    out[ys, xs] = m[yd, xd]
    return out


def shade(mask, hi, base, sh, sw=None, hw=1, dk=None):
    """Sombra em volume do lado oposto a luz (baixo-direita) e highlight no lado da luz."""
    if not mask.any():
        return
    ys, xs = np.nonzero(mask)
    wid = min(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1)
    if sw is None:
        sw = max(1, round(0.25 * wid))
    canvas[mask] = I(base)
    if wid < 6:  # pecas finas: no maximo 2 tons
        canvas[mask & ~shift(mask, -1, -1)] = I(sh)
        return
    lit = mask.copy()
    for k in range(1, sw + 1):
        lit &= shift(mask, -k, -k)
    shadow = mask & ~lit
    canvas[shadow] = I(sh)
    if dk is not None:
        deep = mask & ~shift(mask, -1, -1)
        canvas[deep & shadow] = I(dk)
    if hi is not None:
        h = mask & ~shift(mask, hw, hw) & ~shadow
        canvas[h] = I(hi)


# ================================================================ CEU
sky_rows = [("sky0", 0), ("sky1", 22), ("sky2", 44), ("sky3", 62)]
for n, y0 in sky_rows:
    canvas[y0:, :] = I(n)
# transicao com dithering 2x2 (ceu e gradiente: dithering permitido em degrade)
for (a, ya), (b, yb) in zip(sky_rows, sky_rows[1:]):
    for y in range(yb - 3, yb):
        for x in range(W):
            if (x + y) % 2 == 0:
                canvas[y, x] = I(b)


def cloud(cx, cy, s):
    blobs = [(cx, cy, 6 * s), (cx + 7 * s, cy - 3 * s, 7 * s), (cx + 15 * s, cy, 6 * s), (cx + 7 * s, cy + 2 * s, 6 * s)]
    m = mask_from(lambda d: [d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=1) for x, y, r in blobs])
    m &= np.arange(H)[:, None] <= cy + 3 * s
    canvas[m] = I("cloud")
    canvas[m & ~shift(m, 0, -2)] = I("cloud_sh")


cloud(96, 14, 1.2)
cloud(150, 26, 0.9)
cloud(222, 10, 1.0)

# ================================================================ MONTANHAS DISTANTES
xs = np.arange(W)
ridge = 66 + 5 * np.sin(xs / 23.0) + 3 * np.sin(xs / 9.0 + 1)
for x in range(W):
    y0 = int(ridge[x])
    canvas[y0:, x] = I("mt")
    if np.cos(x / 23.0) < -0.2:  # encosta voltada para direita fica na sombra
        canvas[y0 + 1:, x] = I("mt_sh")

# ================================================================ CAMPOS DISTANTES
canvas[84:, :] = I("fg1")
for y in range(84, 96):
    for x in range(W):
        if (y >= 90 and (x + y) % 2 == 0) or y >= 93:
            canvas[y, x] = I("fg2")

# ================================================================ COLINA
hcx, hcy, hrx, hry = 188, 106, 92, 60
yy, xx = np.mgrid[0:H, 0:W]
hill = ((xx - hcx) / hrx) ** 2 + ((yy - hcy) / hry) ** 2 <= 1
hill &= yy < 100
canvas[hill] = I("hill")
hl = hill & (((xx - (hcx - 10)) / (hrx - 12)) ** 2 + ((yy - (hcy - 6)) / (hry - 6)) ** 2 > 1)
canvas[hl & (xx < hcx)] = I("hill_hi")
canvas[hill & (xx > hcx + 40)] = I("hill_sh")
# trilha de arbustos frios na colina
for i in range(26):
    bx, by = int(rng.integers(110, 250)), int(rng.integers(58, 92))
    if hill[by, bx] and hill[min(by + 2, H - 1), bx]:
        canvas[by:by + 2, bx:bx + 3] = I("hill_sh")
        canvas[by, bx] = I("hill_hi")
hill_top = 46

# ================================================================ CASTELO
def battlements(x0, x1, y, name):
    for x in range(x0, x1, 3):
        canvas[y - 2:y, x:x + 2] = I(name)


def tower(x0, x1, ytop, roof=True):
    canvas[ytop:hill_top + 6, x0:x1] = I("st")
    canvas[ytop:hill_top + 6, x0] = I("st_hi")
    w = x1 - x0
    canvas[ytop:hill_top + 6, x1 - max(1, round(w * 0.3)):x1] = I("st_sh")
    battlements(x0, x1, ytop, "st")
    canvas[ytop - 2:ytop, x1 - 2:x1] = I("st_sh")
    canvas[ytop + 4:ytop + 7, x0 + w // 2] = I("win")
    if roof:
        cx = (x0 + x1 - 1) / 2
        for k in range(0, 10):
            half = (w / 2 + 1) * (k / 9)
            a, b = int(round(cx - half)), int(round(cx + half)) + 1
            canvas[ytop - 12 + k, a:b] = I("roof_c")
            canvas[ytop - 12 + k, int(round(cx)) + 1:b] = I("roof_c_sh")
        canvas[ytop - 17:ytop - 12, int(round(cx))] = I("st_dk")
        canvas[ytop - 17:ytop - 15, int(round(cx)) + 1:int(round(cx)) + 4] = I("flag")


# muralha
canvas[hill_top - 10:hill_top + 6, 160:214] = I("st")
canvas[hill_top - 10:hill_top + 6, 200:214] = I("st_sh")
battlements(160, 214, hill_top - 10, "st")
for x in range(166, 200, 6):  # juntas de pedra
    canvas[hill_top - 4, x:x + 3] = I("st_sh")
canvas[hill_top - 1:hill_top + 6, 182:190] = I("st_dk")      # portao
canvas[hill_top - 2, 183:189] = I("st_dk")
canvas[hill_top - 3, 184:188] = I("st_dk")
# torre de menagem
tower(178, 194, hill_top - 26)
# torres laterais
tower(155, 164, hill_top - 18)
tower(210, 219, hill_top - 18)
tower(196, 203, hill_top - 15, roof=False)
# base de pedra escura onde encosta na colina
canvas[hill_top + 5, 155:219] = I("st_dk")
canvas[hill_top + 6:hill_top + 8, 153:221] = I("hill_sh")

# ================================================================ VILA (pe da colina)
def house(x, ybase, w, h, roofh, kind="roof"):
    canvas[ybase - h:ybase, x:x + w] = I("wall")
    canvas[ybase - h:ybase, x + w - max(1, w // 4):x + w] = I("wall_sh")
    for k in range(roofh):
        a = x - 1 + k
        b = x + w + 1 - k
        if b <= a:
            break
        y = ybase - h - roofh + (roofh - 1 - k) + 0
        y = ybase - h - 1 - k
        canvas[y, a:b] = I(kind)
        canvas[y, (a + b) // 2:b] = I(kind + "_sh")
    canvas[ybase - 3:ybase, x + 1:x + 2] = I("win")
    if w >= 7:
        canvas[ybase - h + 2, x + w - 3] = I("win")


houses = [(118, 92, 8, 5, 4), (128, 90, 9, 6, 5), (140, 93, 7, 5, 4), (158, 92, 9, 6, 5),
          (169, 90, 7, 5, 4), (178, 93, 8, 5, 4), (110, 95, 7, 4, 4)]
for h in sorted(houses, key=lambda t: t[1]):
    house(*h)
# capela com torre
canvas[78:91, 149:153] = I("wall")
canvas[78:91, 152] = I("wall_sh")
canvas[75:78, 149:153] = I("roof")
canvas[73:75, 150:152] = I("roof")
canvas[73:78, 151:153] = I("roof_sh")
canvas[81, 150] = I("win")
house(147, 93, 9, 4, 4)

# ================================================================ CAMPINA DO MEIO (grama esmeralda)
mid_top = 96
canvas[mid_top:, :] = I("g")
for y in range(mid_top, mid_top + 4):
    for x in range(W):
        if (x + y) % 2 == 0:
            canvas[y, x] = I("fg2")
# textura de grama: tracinhos horizontais aleatorios (2-3 px), mais escuros ao longe, claros perto
for i in range(900):
    y = int(rng.integers(mid_top + 4, H))
    x = int(rng.integers(0, W - 3))
    ln = 2 + int(rng.integers(0, 2))
    canvas[y, x:x + ln] = I("g_mid") if y < 112 else (I("g_hi") if rng.random() < 0.6 else I("g_mid"))

# ================================================================ CAMINHO
def bez(t, p0, p1, p2):
    return (1 - t) ** 2 * np.array(p0) + 2 * (1 - t) * t * np.array(p1) + t ** 2 * np.array(p2)


pm = np.zeros((H, W), bool)
for t in np.linspace(0, 1, 600):
    cx, cy = bez(t, (150, 92), (124, 112), (196, 146))
    half = 0.8 + 16 * t ** 1.6
    a, b = int(round(cx - half)), int(round(cx + half))
    yi = int(round(cy))
    if 0 <= yi < H:
        pm[yi, max(a, 0):min(b + 1, W)] = True
pm &= yy >= 88
canvas[pm] = I("path")
canvas[pm & ~shift(pm, -2, 0) & (yy > 100)] = I("path_sh")   # borda direita na sombra
canvas[pm & ~shift(pm, 1, 0)] = I("path_hi")
# pedrinhas
for i in range(40):
    y = int(rng.integers(104, H))
    row = np.nonzero(pm[y])[0]
    if len(row) > 6:
        x = int(rng.integers(row.min() + 2, row.max() - 2))
        canvas[y, x] = I("path_sh")
        canvas[y, x - 1] = I("path_hi")
# bordas de grama sobre o caminho
for y in range(100, H):
    row = np.nonzero(pm[y])[0]
    if len(row):
        for x in (row.min(), row.max()):
            if (y % 3) == 0:
                canvas[y, x] = I("g_mid")

# ================================================================ ARVORE
trunk_x0, trunk_x1 = 26, 44
ground_y = 123
tm = mask_from(lambda d: d.polygon([(trunk_x0 + 2, 30), (trunk_x1 - 2, 30), (trunk_x1, ground_y - 8),
                                    (trunk_x1 + 6, ground_y + 1), (trunk_x0 - 7, ground_y + 1),
                                    (trunk_x0, ground_y - 8)], fill=1))
shade(tm, "bark_hi", "bark", "bark_sh", sw=5, dk="bark_dk")
for x in range(trunk_x0 + 3, trunk_x1 - 1, 4):  # textura de casca (linhas verticais quebradas)
    for y in range(34, ground_y - 2):
        if (y // 5 + x) % 3 != 0 and tm[y, x]:
            canvas[y, x] = I("bark_sh") if canvas[y, x] != I("bark_sh") else I("bark_dk")
# galhos
gm = mask_from(lambda d: (d.line([(30, 44), (14, 30)], fill=1, width=4),
                          d.line([(40, 40), (58, 26)], fill=1, width=4)))
shade(gm & ~tm, "bark_hi", "bark", "bark_sh")
# copa: aglomerado de esferas, cada uma com sombra direcional e textura de folhas
blobs = [(36, 14, 22), (12, 22, 15), (62, 20, 16), (24, 2, 16), (52, 2, 15), (36, 34, 14),
         (74, 34, 11), (4, 38, 11), (60, 40, 10)]
for bx, by, r in sorted(blobs, key=lambda b: -b[1]):
    bm = ((xx - bx) ** 2 + ((yy - by) * 1.1) ** 2) <= r * r
    canvas[bm] = I("lf")
    sh_m = bm & (((xx - bx + r * 0.35) ** 2 + ((yy - by + r * 0.35) * 1.1) ** 2) > (r * 0.95) ** 2)
    canvas[sh_m] = I("lf_sh")
    hi_m = bm & (((xx - bx + r * 0.45) ** 2 + ((yy - by + r * 0.45) * 1.1) ** 2) < (r * 0.35) ** 2)
    canvas[hi_m] = I("lf_hi")
    deep = bm & ~shift(bm, -1, -1) & sh_m
    canvas[deep] = I("lf_dk")
crown = np.isin(canvas, [I("lf"), I("lf_sh"), I("lf_hi"), I("lf_dk")]) & (yy < 52)
# textura de folhas: cachos 2x1 deslocados para o proximo tom distinto
ramp_leaf = [I("lf_dk"), I("lf_sh"), I("lf"), I("lf_hi")]
for i in range(700):
    y, x = int(rng.integers(0, 52)), int(rng.integers(0, 90))
    if crown[y, x] and crown[min(y + 1, H - 1), x]:
        v = canvas[y, x]
        k = ramp_leaf.index(v) if v in ramp_leaf else 2
        nk = k - 1 if k > 0 else 1
        canvas[y, x] = ramp_leaf[nk]
        if x + 1 < W and crown[y, x + 1]:
            canvas[y, x + 1] = ramp_leaf[nk]
# sombra da copa no chao, ao redor da base
sh_ground = (((xx - 44) / 40.0) ** 2 + ((yy - 124) / 5.0) ** 2 <= 1) & ~tm
canvas[sh_ground & np.isin(canvas, [I("g"), I("g_hi"), I("g_mid")])] = I("g_sh")

# ================================================================ CAVALEIRO
# Cânone 7,5 cabeças, cabeça = 8 px (altura em pé ~60 px). Sentado de lado, olhando para a direita.
HEAD = 8
head_top = 89
pelvis_y = head_top + 4 * HEAD - 1  # 120: base da pelve
LAND = {"head_top": head_top, "chin": head_top + HEAD - 1, "eyes": head_top + HEAD // 2,
        "neck": head_top + round(HEAD * 4 / 3), "nipples": head_top + 2 * HEAD,
        "navel": head_top + 3 * HEAD, "pelvis": pelvis_y}

kn_layers = []  # (mask, material, hi, base, sh, dk)


def part(mask, mat, hi, base, sh, dk=None, sw=None):
    mask = mask & ~knight_drawn_mask[0] if False else mask
    shade(mask, hi, base, sh, sw=sw, dk=dk)
    knight[mask] = True
    material[mask] = mat


knight_drawn_mask = [None]
MAT = {"armor": 0, "cloth": 1, "gold": 2, "plume": 3, "leather": 4}
MAT_DK = {0: "ar_dk", 1: "cl_sh", 2: "gold_sh", 3: "plume_sh", 4: "bark_dk"}

bg_before_knight = canvas.copy()
ax = 46  # costas encostadas no tronco
# perna de tras (estendida, mais escura)
leg_far = mask_from(lambda d: (d.line([(ax + 6, pelvis_y - 2), (ax + 22, pelvis_y - 1)], fill=1, width=7),
                               d.line([(ax + 22, pelvis_y - 1), (ax + 38, pelvis_y + 1)], fill=1, width=6)))
part(leg_far, MAT["armor"], "ar", "ar_sh", "ar_dk")
boot_far = mask_from(lambda d: d.polygon([(ax + 36, pelvis_y - 2), (ax + 40, pelvis_y - 6), (ax + 42, pelvis_y - 5),
                                          (ax + 42, pelvis_y + 3), (ax + 35, pelvis_y + 3)], fill=1))
part(boot_far, MAT["armor"], "ar", "ar_sh", "ar_dk")
# braco de tras (apoiado no chao)
arm_far = mask_from(lambda d: (d.line([(ax + 6, 100), (ax + 2, 112)], fill=1, width=5),
                               d.line([(ax + 2, 112), (ax + 5, 120)], fill=1, width=4)))
part(arm_far, MAT["armor"], "ar", "ar_sh", "ar_dk")
# tronco (peitoral), levemente reclinado
torso = mask_from(lambda d: d.polygon([(ax + 1, 98), (ax + 11, 97), (ax + 14, 104), (ax + 13, 113),
                                       (ax + 12, pelvis_y), (ax, pelvis_y), (ax - 1, 110)], fill=1))
part(torso, MAT["armor"], "ar_hi", "ar", "ar_sh", dk="ar_dk", sw=3)
# tabardo azul por cima do peitoral (faixa central) com cinto
tab = torso & (xx >= ax + 4) & (xx <= ax + 12) & (yy >= 102)
part(tab, MAT["cloth"], "cl_hi", "cl", "cl_sh", sw=2)
for (y, x) in [(108, ax + 8), (107, ax + 8), (109, ax + 8), (108, ax + 7), (108, ax + 9)]:
    canvas[y, x] = I("gold")
belt = torso & (yy >= 114) & (yy <= 115)
canvas[belt] = I("leather")
material[belt] = MAT["leather"]
canvas[114, ax + 9:ax + 11] = I("gold")
# faldas (saia de placas) sobre o quadril
fald = mask_from(lambda d: d.polygon([(ax, 116), (ax + 13, 116), (ax + 16, 121), (ax, 121)], fill=1))
part(fald, MAT["armor"], "ar_hi", "ar", "ar_sh", sw=2)
canvas[118, ax + 1:ax + 15] = I("ar_sh")
# perna da frente (joelho dobrado para cima)
knee = (ax + 22, 106)
thigh = mask_from(lambda d: d.line([(ax + 8, 117), knee], fill=1, width=8))
part(thigh, MAT["armor"], "ar_hi", "ar", "ar_sh", dk="ar_dk", sw=2)
shin = mask_from(lambda d: d.line([knee, (ax + 30, 119)], fill=1, width=6))
part(shin & ~thigh, MAT["armor"], "ar_hi", "ar", "ar_sh", dk="ar_dk", sw=2)
kp = ((xx - knee[0]) ** 2 + (yy - knee[1]) ** 2) <= 9  # joelheira
part(kp, MAT["armor"], "ar_hi", "ar", "ar_sh", sw=1)
canvas[knee[1] - 2, knee[0] - 1] = I("ar_w")  # brilho especular
boot = mask_from(lambda d: d.polygon([(ax + 27, 118), (ax + 31, 114), (ax + 35, 117), (ax + 37, 120),
                                      (ax + 37, 123), (ax + 26, 123)], fill=1))
part(boot, MAT["armor"], "ar_hi", "ar", "ar_sh", dk="ar_dk", sw=2)
# ombreira
paul = mask_from(lambda d: d.ellipse([ax + 1, 96, ax + 11, 104], fill=1))
part(paul, MAT["armor"], "ar_hi", "ar", "ar_sh", dk="ar_dk", sw=2)
canvas[98, ax + 4] = I("ar_w")
# braco da frente: cotovelo para baixo, mao (manopla) apoiada no joelho
elbow = (ax + 10, 110)
upper = mask_from(lambda d: d.line([(ax + 6, 101), elbow], fill=1, width=5))
part(upper, MAT["armor"], "ar_hi", "ar", "ar_sh")
fore = mask_from(lambda d: d.line([elbow, (knee[0] - 2, knee[1] - 2)], fill=1, width=4))
part(fore & ~upper, MAT["armor"], "ar_hi", "ar", "ar_sh")
hand = mask_from(lambda d: d.rectangle([knee[0] - 3, knee[1] - 5, knee[0] + 1, knee[1] - 2], fill=1))
part(hand, MAT["armor"], "ar_hi", "ar", "ar_sh")
canvas[elbow[1] - 1, elbow[0]] = I("ar_w")
# gorjal / pescoço
neck = mask_from(lambda d: d.rectangle([ax + 3, LAND["chin"] - 1, ax + 8, 98], fill=1))
part(neck & ~paul, MAT["armor"], None, "ar_sh", "ar_dk")
# elmo (8 px de altura: topo 89 -> queixo 96)
helm = mask_from(lambda d: d.ellipse([ax + 1, head_top, ax + 9, head_top + HEAD + 1], fill=1))
helm &= yy <= LAND["chin"]
part(helm, MAT["armor"], "ar_hi", "ar", "ar_sh", dk="ar_dk", sw=2)
canvas[head_top + 2, ax + 3] = I("ar_w")
# viseira: fenda na linha dos olhos, lado direito (rosto voltado para a direita)
canvas[LAND["eyes"], ax + 6:ax + 10] = I("ol")
canvas[LAND["eyes"] + 2, ax + 8:ax + 10] = I("ar_dk")
# penacho vermelho caindo para tras
plume = np.zeros((H, W), bool)
for y_, x0_, x1_ in [(86, 1, 3), (87, -1, 3), (88, -3, 2), (89, -4, 0), (90, -5, -2), (91, -5, -3), (92, -5, -4)]:
    plume[y_, ax + x0_:ax + x1_ + 1] = True
plume &= ~helm
part(plume, MAT["plume"], None, "plume", "plume_sh")

arm = upper | fore | hand | paul
under = ndimage.binary_dilation(arm) & ~arm & knight & (shift(arm, 0, 1) | shift(arm, 1, 0))
canvas[under] = I("ar_dk")
# limpeza: buracos da silhueta viram sombra profunda; cantos em L convexos voltam ao fundo
holes = ndimage.binary_fill_holes(knight) & ~knight
canvas[holes] = I("ar_dk"); material[holes] = MAT["armor"]; knight |= holes
protect = helm | plume
for _ in range(1):
    up, dn = shift(knight, 0, 1), shift(knight, 0, -1)
    lf_, rt = shift(knight, 1, 0), shift(knight, -1, 0)
    nb = up.astype(int) + dn + lf_ + rt
    convex = knight & (nb == 2) & ((up & lf_) | (up & rt) | (dn & lf_) | (dn & rt))
    # so remove se o pixel diagonal entre os dois vizinhos nao fizer parte (canto de 1 px saliente)
    diag = (up & lf_ & ~shift(knight, 1, 1)) | (up & rt & ~shift(knight, -1, 1)) | \
           (dn & lf_ & ~shift(knight, 1, -1)) | (dn & rt & ~shift(knight, -1, -1))
    cut = (convex & ~diag | knight & (nb <= 1)) & ~protect
    canvas[cut] = bg_before_knight[cut]; knight &= ~cut; material[cut] = -1
# selective outline: borda da silhueta voltada para baixo/direita = contorno; cima/esquerda = tom escuro do material
edge_br = knight & (~shift(knight, -1, 0) | ~shift(knight, 0, -1))
edge_tl = knight & (~shift(knight, 1, 0) | ~shift(knight, 0, 1)) & ~edge_br
canvas[edge_br] = I("ol")
for m, dk in MAT_DK.items():
    canvas[edge_tl & (material == m)] = I(dk)

# ---------------- espada fincada no chao e escudo encostado na arvore
sword = np.zeros((H, W), bool)
sx = ax + 46
canvas[98:ground_y + 1, sx] = I("ar_hi"); sword[98:ground_y + 1, sx] = True
canvas[98:ground_y + 1, sx + 1] = I("ar_sh"); sword[98:ground_y + 1, sx + 1] = True
canvas[97, sx - 3:sx + 5] = I("gold"); canvas[97, sx + 2:sx + 5] = I("gold_sh"); sword[97, sx - 3:sx + 5] = True
canvas[91:97, sx:sx + 2] = I("leather"); sword[91:97, sx:sx + 2] = True
canvas[89:91, sx:sx + 2] = I("gold"); canvas[90, sx + 1] = I("gold_sh"); sword[89:91, sx:sx + 2] = True
canvas[100, sx] = I("ar_w")
ol_sw = ndimage.binary_dilation(sword) & ~sword
canvas[ol_sw & (shift(sword, 1, 0) | shift(sword, 0, 1))] = I("ol")

shield = mask_from(lambda d: d.polygon([(10, 104), (24, 102), (25, 112), (19, 122), (12, 119), (9, 112)], fill=1))
shade(shield, "cl_hi", "cl", "cl_sh", sw=3)
canvas[shield & (np.abs(xx - 17) <= 0) & (yy >= 104) & (yy <= 118)] = I("gold")
canvas[shield & (np.abs(yy - 109) <= 0) & (xx >= 11) & (xx <= 23)] = I("gold")
sh_edge = shield & ~ndimage.binary_erosion(shield)
canvas[sh_edge] = I("gold_sh")
canvas[shield & ~shift(shield, -1, 0) | shield & ~shift(shield, 0, -1)] = I("ol")

# sombra de contato do cavaleiro no chao
cast = (((xx - (ax + 22)) / 24.0) ** 2 + ((yy - 124) / 2.5) ** 2 <= 1) & ~knight & ~tm
canvas[cast & np.isin(canvas, [I("g"), I("g_hi"), I("g_mid"), I("g_sh")])] = I("g_dk")

# ================================================================ PRIMEIRO PLANO: CAMPO FLORIDO
FLOWERS = ["fl_red", "fl_yel", "fl_wht", "fl_pink", "fl_pur", "fl_blu", "fl_org"]
fg_top = 124
# tufos de grama (folhas verticais 1px) que se sobrepoem aos pes e a base do caminho
for x in range(W):
    for base in range(fg_top, H, 4):
        hgt = int(rng.integers(2, 5 + (base - fg_top) // 5))
        if (x + base // 4) % 2 == 0:
            for k in range(hgt):
                y = base - k
                if 0 <= y < H and not (pm[base, x] and pm[base, max(x - 2, 0)] and pm[base, min(x + 2, W - 1)]):
                    canvas[y, x] = I("g_hi") if k == hgt - 1 else I("g_mid") if k == 0 else I("g")
canvas[np.arange(H)[:, None].repeat(W, 1) >= H - 4] = I("g_sh")
for y in range(H - 8, H - 4):
    for x in range(W):
        if (x + y) % 2 == 0:
            canvas[y, x] = I("g_sh")
canvas[H - 2:, :] = I("g_dk")
# flores: maiores perto da borda inferior (perspectiva)
fl_count = 0
for i in range(420):
    y = int(rng.integers(fg_top - 2, H - 2))
    x = int(rng.integers(1, W - 2))
    if pm[y, x] and y < H - 6:
        continue
    if knight[max(y - 1, 0):y + 2, max(x - 1, 0):x + 2].any():
        continue
    col = FLOWERS[int(rng.integers(0, len(FLOWERS)))]
    near = (y - fg_top) / (H - fg_top)
    canvas[y + 1, x] = I("g_sh")  # caule
    if near > 0.45 and rng.random() < 0.8:
        for dx, dy in [(0, -1), (-1, 0), (1, 0), (0, 1)]:
            canvas[y + dy, x + dx] = I(col)
        canvas[y, x] = I("fl_yel") if col != "fl_yel" else I("fl_org")
        canvas[y + 2, x] = I("g_sh")
    else:
        canvas[y, x] = I(col)
        if near > 0.2:
            canvas[y, x + 1] = I(col)
    fl_count += 1
# flores pontuais na campina do meio (pequenas, 1 px)
for i in range(160):
    y = int(rng.integers(mid_top + 4, fg_top - 2))
    x = int(rng.integers(0, W))
    if pm[y, x] or knight[y, x] or tm[y, x] or sword[y, x] or shield[y, x]:
        continue
    if canvas[y, x] in (I("g"), I("g_mid"), I("g_hi")):
        canvas[y, x] = I(FLOWERS[int(rng.integers(0, len(FLOWERS)))])

# ================================================================ SAIDA
img = Image.fromarray(RGB[canvas], "RGB")
img.save(os.path.join(OUT, "cena.png"))
img.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, "cena_x4.png"))

# ================================================================ CHECKS
arr = np.array(Image.open(os.path.join(OUT, "cena.png")).convert("RGBA"))
checks = {}
checks["tamanho"] = [W, H]
uniq = np.unique(arr[..., :3].reshape(-1, 3), axis=0)
checks["cores_usadas"] = int(len(uniq))
checks["cores_paleta"] = len(PAL)
pal_set = {tuple(c) for c in RGB.tolist()}
checks["cores_fora_da_paleta"] = int(sum(tuple(c) not in pal_set for c in uniq.tolist()))
checks["pixels_semitransparentes"] = int(((arr[..., 3] > 0) & (arr[..., 3] < 255)).sum())
filled = ndimage.binary_fill_holes(knight)
checks["silhueta_buracos_px"] = int((filled & ~knight).sum())


def lum(n):
    r, g, b = RGB[I(n)].astype(float)
    return 0.299 * r + 0.587 * g + 0.114 * b


pairs = [("ar", "cl"), ("ar", "bark"), ("ar", "g"), ("ar", "lf"), ("cl", "bark"), ("plume", "ar"),
         ("gold", "cl"), ("path", "g"), ("st", "hill"), ("wall", "hill"), ("roof", "wall"), ("lf", "sky3"),
         ("bark", "g")]
checks["valor_pares_base"] = {f"{a}/{b}": round(abs(lum(a) - lum(b)), 1) for a, b in pairs}
checks["valor_pares_ok"] = all(v >= 12 for v in checks["valor_pares_base"].values())
ramps = {"armadura": ["ar_dk", "ar_sh", "ar", "ar_hi", "ar_w"], "tecido": ["cl_sh", "cl", "cl_hi"],
         "grama": ["g_dk", "g_sh", "g_mid", "g", "g_hi"], "folhas": ["lf_dk", "lf_sh", "lf", "lf_hi"],
         "tronco": ["bark_dk", "bark_sh", "bark", "bark_hi"], "pedra": ["st_dk", "st_sh", "st", "st_hi"]}
checks["menor_degrau_rampa"] = {k: round(min(lum(b) - lum(a) for a, b in zip(v, v[1:])), 1) for k, v in ramps.items()}

# cantos em L na borda da silhueta do cavaleiro
edge = knight & ~ndimage.binary_erosion(knight)
L = 0
for y in range(1, H - 1):
    for x in range(1, W - 1):
        if edge[y, x]:
            n = edge[y - 1, x] + edge[y + 1, x]
            e = edge[y, x - 1] + edge[y, x + 1]
            if (edge[y - 1, x] or edge[y + 1, x]) and (edge[y, x - 1] or edge[y, x + 1]) and n == 1 and e == 1:
                # L redundante: os dois vizinhos ortogonais tambem se tocam na diagonal
                dy = -1 if edge[y - 1, x] else 1
                dx = -1 if edge[y, x - 1] else 1
                if not edge[y + dy, x + dx]:
                    L += 1
checks["cantos_L_borda"] = L
checks["px_borda"] = int(edge.sum())
checks["taxa_L"] = round(L / max(1, edge.sum()), 4)

ys, xs_ = np.nonzero(knight)
checks["cavaleiro_bbox"] = [int(xs_.min()), int(ys.min()), int(xs_.max()), int(ys.max())]
checks["proporcao"] = {"cabeca_px": HEAD, "n_cabecas": 7.5, "altura_em_pe_px": int(HEAD * 7.5),
                       "topo_ate_pelve_px": pelvis_y - head_top + 1, "esperado": 4 * HEAD, "marcos_y": LAND,
                       "largura_ombreira_px(perfil)": int(paul.any(0).sum())}
# pillow shading: em cada peca, a sombra deve estar no lado baixo-direito
gray = (RGB[canvas] @ np.array([0.299, 0.587, 0.114]))
tl = gray[knight & (material == 0) & (xx < ax + 7) & (yy < 104)].mean()
br = gray[knight & (material == 0) & (xx > ax + 20) & (yy > 112)].mean()
checks["luz_media_armadura_alto_esq_vs_baixo_dir"] = [round(float(tl), 1), round(float(br), 1)]
with open(os.path.join(OUT, "checks.json"), "w") as f:
    json.dump(checks, f, indent=2, ensure_ascii=False)

# painel cor / silhueta preta / cinza (3x)
sil = np.full((H, W, 3), 235, np.uint8)
sil[knight] = 0
g3 = np.repeat(gray[..., None].astype(np.uint8), 3, axis=2)
panel = np.concatenate([RGB[canvas], sil, g3], axis=1)
Image.fromarray(panel).resize((panel.shape[1] * 3, H * 3), Image.NEAREST).save(os.path.join(OUT, "painel_x3.png"))
print(json.dumps(checks, indent=2, ensure_ascii=False))
