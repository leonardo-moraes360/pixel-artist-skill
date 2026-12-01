"""Cena: cavaleiro sentado escorado numa arvore, campo florido, caminho ate a vila e castelo na colina.

Gera por codigo, a resolucao nativa 320x180, so com cores da paleta mestre:
  cena.png, cena_x4.png, painel.png (cor / silhueta preta / cinza), ossos_x4.png, checks.json
Uso: python -I gerar_cena.py
"""
import json
import math
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(7)

# ------------------------------------------------------------------ paleta mestre
P = {
    "contorno": (26, 22, 37),
    # ceu (frio, recua)
    "ceu0": (92, 148, 214), "ceu1": (120, 176, 230), "ceu2": (160, 204, 238), "ceu3": (204, 228, 244),
    "nuvem": (240, 244, 250), "nuvem_s": (184, 206, 230),
    # morros distantes
    "longe0": (124, 156, 184), "longe1": (104, 136, 168),
    # colina principal (verde dessaturado, frio)
    "colina_l": (120, 164, 118), "colina": (86, 132, 100), "colina_s": (74, 118, 98), "colina_d": (56, 94, 88),
    # pedra do castelo
    "pedra_l": (170, 168, 182), "pedra": (140, 138, 158), "pedra_s": (100, 98, 124), "pedra_d": (72, 70, 96),
    "telhado_c": (84, 92, 136), "telhado_cs": (62, 68, 108),
    # vila
    "telha": (180, 94, 70), "telha_s": (138, 70, 62), "parede": (214, 200, 162), "parede_s": (170, 152, 124),
    # caminho
    "terra_l": (220, 198, 142), "terra": (196, 168, 112), "terra_s": (164, 134, 88), "terra_d": (130, 102, 70),
    # grama esmeralda
    "grama_l": (64, 200, 118), "grama": (30, 160, 96), "grama_s": (16, 122, 76), "grama_d": (10, 88, 62), "grama_dd": (8, 60, 50),
    # arvore
    "casca_l": (128, 92, 60), "casca": (98, 66, 46), "casca_s": (72, 48, 38), "casca_d": (48, 34, 32),
    "folha_l": (102, 178, 82), "folha": (58, 142, 74), "folha_s": (36, 108, 66), "folha_d": (22, 76, 58),
    # aco da armadura
    "aco_d": (60, 66, 92), "aco_s": (96, 110, 138), "aco": (146, 164, 186), "aco_l": (204, 214, 226), "brilho": (255, 255, 255),
    # tabardo e pluma (vermelho, ponto focal)
    "tab_d": (104, 24, 44), "tab_s": (150, 36, 50), "tab": (198, 56, 60), "tab_l": (232, 96, 84),
    # escudo
    "esc_d": (36, 50, 108), "esc_s": (50, 74, 146), "esc": (70, 104, 186), "esc_l": (110, 146, 216),
    # ouro
    "ouro_s": (176, 124, 46), "ouro": (232, 186, 74),
    # couro (cinto, cabo)
    "couro": (112, 72, 48),
    # flores
    "fl_verm": (232, 58, 72), "fl_amar": (250, 214, 72), "fl_roxa": (168, 92, 204), "fl_bran": (242, 240, 230),
    "fl_rosa": (242, 132, 172), "fl_lar": (246, 142, 52), "fl_azul": (84, 132, 232),
}
PAL = sorted(set(P.values()))
img = np.zeros((H, W, 3), np.uint8)
knight = np.zeros((H, W), bool)          # uniao das pecas do cavaleiro (+ espada e escudo)
material = np.full((H, W), "", object)    # material por pixel (para o check de valor)


def put(mask, name, mat=None):
    img[mask] = P[name]
    if mat:
        material[mask] = mat


def poly_mask(pts):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
    return np.array(im, bool)


def ellipse_mask(x0, y0, x1, y1):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).ellipse([x0, y0, x1, y1], fill=1)
    return np.array(im, bool)


def limb_mask(a, b, w):
    im = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(im)
    d.line([a, b], fill=1, width=w)
    r = (w - 1) / 2
    for (x, y) in (a, b):
        d.ellipse([x - r, y - r, x + r, y + r], fill=1)
    return np.array(im, bool)


LIGHT = np.array([-0.89, -0.45])  # luz alta a esquerda


def light_t(mask, maxs=60):
    """0 = lado da luz, 1 = lado oposto, medido por raycast dentro da mascara."""
    ys, xs = np.nonzero(mask)
    res = []
    for d in (LIGHT, -LIGHT):
        cnt = np.zeros(len(xs))
        alive = np.ones(len(xs), bool)
        for k in range(1, maxs):
            px = np.round(xs + d[0] * k).astype(int)
            py = np.round(ys + d[1] * k).astype(int)
            ok = (px >= 0) & (px < W) & (py >= 0) & (py < H)
            inside = np.zeros(len(xs), bool)
            inside[ok] = mask[py[ok], px[ok]]
            alive &= inside
            cnt += alive
        res.append(cnt)
    a, b = res
    t = np.zeros(mask.shape)
    t[ys, xs] = (a + 0.5) / (a + b + 1.0)
    return t


def shade_part(mask, ramp, mat, shadow_at=0.72, hl_at=0.2, deep_at=None, outline=True, thin=False):
    """ramp = (escuro, sombra, base, luz). Sombra em volume no lado oposto a luz + contorno seletivo."""
    dark, sh, base, hl = ramp
    t = light_t(mask)
    put(mask, base, mat)
    put(mask & (t > shadow_at), sh)
    if not thin:
        put(mask & (t < hl_at), hl)
        if deep_at:
            put(mask & (t > deep_at), dark)
    if mat:
        knight_mask = mat in ("aco", "tabardo", "escudo", "pluma", "ouro", "couro")
        if knight_mask:
            knight[mask] = True
    if outline:
        m = mask
        right = m & ~np.roll(m, -1, 1)
        down = m & ~np.roll(m, -1, 0)
        left = m & ~np.roll(m, 1, 1)
        up = m & ~np.roll(m, 1, 0)
        put(left | up, dark)            # lado da luz: tom mais escuro da propria rampa
        put(right | down, "contorno")   # lado da sombra e base: cor de contorno


def outer_edges(m):
    return m & ~ndimage.binary_erosion(m, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]], border_value=0)


# ------------------------------------------------------------------ 1. ceu
HOR = 100
bands = [("ceu0", 0), ("ceu1", 26), ("ceu2", 54), ("ceu3", 80)]
for i, (name, y0) in enumerate(bands):
    y1 = bands[i + 1][1] if i + 1 < len(bands) else HOR
    img[y0:y1, :] = P[name]
    if i > 0:  # transicao em xadrez 2 linhas (gradiente de ceu)
        prev = bands[i - 1][0]
        for yy in (y0, y0 + 1):
            for x in range(W):
                if (x + yy) % 2 == 0 and (yy == y0 or x % 4 == 0):
                    img[yy, x] = P[prev]

for (cx, cy, s) in [(150, 18, 1.0), (205, 12, 0.7), (300, 26, 0.9), (128, 40, 0.55)]:
    cloud = np.zeros((H, W), bool)
    for dx, dy, r in [(-14, 2, 6), (-6, -2, 8), (4, -4, 9), (14, 0, 7), (22, 3, 5)]:
        cloud |= ellipse_mask(cx + dx * s - r * s, cy + dy * s - r * s * 0.8, cx + dx * s + r * s, cy + dy * s + r * s * 0.8)
    cloud &= np.arange(H)[:, None] <= cy + 4 * s
    put(cloud, "nuvem")
    t = light_t(cloud)
    put(cloud & (t > 0.7), "nuvem_s")

# ------------------------------------------------------------------ 2. morros distantes
xs = np.arange(W)
far = HOR - 6 - 4 * np.sin(xs / 23.0) - 3 * np.sin(xs / 9.0 + 1.3)
far2 = HOR - 2 - 2 * np.sin(xs / 15.0 + 2)
for x in range(W):
    img[int(far[x]):HOR, x] = P["longe0"]
    img[int(far2[x]):HOR, x] = P["longe1"]

# ------------------------------------------------------------------ 3. colina principal + castelo
PEAK_X, TOP_Y = 256, 58
hill_top = np.where(xs < PEAK_X, HOR + 4 - (HOR + 4 - TOP_Y) * np.exp(-((xs - PEAK_X) / 44.0) ** 2),
                    HOR + 4 - (HOR + 4 - TOP_Y) * np.exp(-((xs - PEAK_X) / 56.0) ** 2))
hill_top = np.where(np.abs(xs - PEAK_X) <= 26, np.maximum(TOP_Y, np.minimum(hill_top, TOP_Y + 0.5 * np.abs(xs - PEAK_X) ** 1.2 / 6)), hill_top)
hill = np.zeros((H, W), bool)
for x in range(W):
    hill[int(round(hill_top[x])):HOR + 6, x] = True
put(hill, "colina", "colina")
th = light_t(hill)
put(hill & (th > 0.62), "colina_s")
put(hill & (th < 0.12), "colina_l")
# sebes / campos na encosta (linhas curvas, tom escuro)
for k, y0 in enumerate([72, 80, 88]):
    for x in range(170, 320):
        y = int(y0 + 0.12 * (x - PEAK_X) * (1 if k % 2 else -1) * 0.5 + 2 * math.sin(x / 11 + k))
        if 0 <= y < H and hill[y, x] and y > hill_top[x] + 2 and (x + k) % 3 != 0:
            img[y, x] = P["colina_d"]
# arvorezinhas na colina
for (tx, ty) in [(214, 84), (219, 86), (290, 78), (296, 80), (302, 84), (230, 92)]:
    if hill[ty, tx]:
        img[ty - 1:ty + 1, tx:tx + 2] = P["folha_s"]
        img[ty - 1, tx] = P["folha"]
        img[ty + 1, tx] = P["colina_d"]

# castelo fortificado (pedra fria, lado da luz a esquerda)
C = np.zeros((H, W), bool)
castle_parts = []


def stone_block(x0, y0, x1, y1, crenel=True, roof=None):
    m = np.zeros((H, W), bool)
    m[y0:y1 + 1, x0:x1 + 1] = True
    if crenel:
        for x in range(x0, x1 + 1):
            if (x - x0) % 2 == 1:
                m[y0, x] = False
    castle_parts.append((m, roof, (x0, y0, x1, y1)))


BASE = TOP_Y + 2
stone_block(234, 47, 280, BASE)          # muralha
stone_block(228, 38, 236, BASE)          # torre esquerda
stone_block(278, 38, 286, BASE)          # torre direita
stone_block(246, 28, 264, BASE - 6)      # torre de menagem
stone_block(250, 18, 257, 30, crenel=False, roof="cone")  # torreao
stone_block(240, 41, 244, 47, crenel=True)
stone_block(268, 41, 272, 47, crenel=True)
for m, roof, (x0, y0, x1, y1) in castle_parts:
    put(m, "pedra", "pedra")
    w = x1 - x0 + 1
    sh = max(1, round(w * 0.25))
    mm = m.copy()
    mm[:, : x1 + 1 - sh] = False
    put(mm, "pedra_s")
    ml = m.copy()
    ml[:, x0 + 1:] = False
    put(ml, "pedra_l")
    img[y1 if y1 < BASE else BASE, x0:x1 + 1] = P["pedra_s"]
    C |= m
# telhados conicos dos torreoes
for (x0, x1, ytop, h) in [(249, 258, 9, 9), (227, 237, 30, 8), (277, 287, 30, 8)]:
    cx = (x0 + x1) / 2
    roof = poly_mask([(x0, ytop + h), (x1, ytop + h), (cx, ytop)])
    put(roof, "telhado_c", "telhado")
    rr = roof & (np.arange(W)[None, :] > cx)
    put(rr, "telhado_cs")
    C |= roof
# bandeira vermelha
img[4:10, 253] = P["pedra_d"]
img[4:7, 254:258] = P["tab"]
img[6, 254:258] = P["tab_s"]
img[5, 258] = P["tab"]
# portao, janelas, ameias escuras
img[52:BASE + 1, 255:260] = P["contorno"]
img[51, 256:259] = P["contorno"]
for (x, y) in [(231, 43), (231, 50), (282, 43), (282, 50), (252, 34), (258, 34), (253, 22), (250, 41), (260, 41)]:
    img[y:y + 2, x] = P["pedra_d"]
img[BASE, 228:287] = P["pedra_d"]

# ------------------------------------------------------------------ 4. chao (planos)
ys = np.arange(H)[:, None]
ground = ((ys >= HOR) & ~hill) | ((ys >= HOR + 4) & hill)
put(ground & (ys < 108), "colina", "campo_longe")
put(ground & (ys >= 108) & (ys < 120), "grama_s", "grama")
put(ground & (ys >= 120), "grama", "grama")
# faixas de transicao em xadrez entre planos
for yy, top in [(108, "colina"), (120, "grama_s")]:
    for x in range(W):
        if (x + yy) % 2 == 0:
            img[yy, x] = P[top]
for x in range(0, W, 2):
    img[107, x] = P["grama_s"]
    img[119, x + 1 if x + 1 < W else x] = P["grama"]

# ------------------------------------------------------------------ 5. caminho
path = np.zeros((H, W), bool)
Y0, Y1 = 100, H
for y in range(Y0, Y1):
    t = (y - Y0) / (Y1 - Y0)
    cx = 210 - 30 * t + 22 * math.sin(t * math.pi * 1.3)
    hw = 1.0 + 26 * t ** 1.6
    path[y, int(round(cx - hw)):int(round(cx + hw)) + 1] = True
put(path, "terra", "terra")
pe = outer_edges(path)
right_edge = path & ~np.roll(path, -1, 1)
left_edge = path & ~np.roll(path, 1, 1)
put(right_edge, "terra_d")
put(left_edge, "terra_s")
# sulcos e pedrinhas (textura: proximo tom distinto)
for _ in range(260):
    y = int(rng.integers(108, H))
    row = np.nonzero(path[y])[0]
    if len(row) < 6:
        continue
    x = int(rng.integers(row[0] + 2, row[-1] - 1))
    w = 1 + int((y - 100) / 30)
    img[y, x:x + w] = P["terra_s"] if rng.random() < 0.6 else P["terra_l"]
for x0, x1 in [(0.35, 0.40), (0.62, 0.67)]:
    for y in range(115, H):
        row = np.nonzero(path[y])[0]
        if len(row) < 10:
            continue
        a = int(row[0] + (row[-1] - row[0]) * x0)
        if (y % 5) != 0:
            img[y, a] = P["terra_s"]
# bordas do caminho com tufos
for y in range(104, H):
    row = np.nonzero(path[y])[0]
    if len(row) == 0:
        continue
    for x in (row[0], row[-1]):
        if rng.random() < 0.4:
            img[y, x] = P["grama_s"]

# ------------------------------------------------------------------ 6. vila no pe da colina
houses = [(184, 96, 7, 4), (193, 94, 8, 5), (203, 97, 6, 4), (212, 95, 8, 5), (222, 97, 7, 4),
          (232, 94, 7, 5), (241, 97, 6, 4), (176, 99, 6, 4), (198, 101, 7, 4), (217, 101, 6, 4), (228, 101, 7, 4)]
for (x, y, w, h) in sorted(houses, key=lambda a: a[1]):
    wall = np.zeros((H, W), bool)
    wall[y:y + h, x:x + w] = True
    put(wall, "parede", "parede")
    img[y:y + h, x + w - 2:x + w] = P["parede_s"]
    roof = poly_mask([(x - 1, y), (x + w, y), (x + w - 2, y - 3), (x + 1, y - 3)])
    put(roof, "telha", "telha")
    img[y - 1:y + 1, x - 1:x + w + 1][:, -3:] = P["telha_s"]
    img[y, x - 1:x + w + 1] = P["telha_s"]
    img[y + h - 2:y + h, x + 2] = P["contorno"]  # porta
    if w >= 7:
        img[y + 1, x + 4] = P["contorno"]
# igreja com campanario
img[86:97, 206:210] = P["parede"]
img[86:97, 209] = P["parede_s"]
roof = poly_mask([(205, 86), (210, 86), (207.5, 80)])
put(roof, "telha_s", "telha")
img[90, 207] = P["contorno"]

# ------------------------------------------------------------------ 7. arvore (segundo plano)
TREE_BASE = 142
trunk = poly_mask([(30, TREE_BASE + 1), (36, TREE_BASE - 4), (41, 110), (43, 70), (40, 40), (47, 36), (52, 60),
                   (56, 44), (63, 40), (59, 70), (60, 110), (62, TREE_BASE - 5), (69, TREE_BASE + 1)])
roots = poly_mask([(24, TREE_BASE + 2), (34, TREE_BASE - 3), (40, TREE_BASE + 1)]) | \
    poly_mask([(62, TREE_BASE - 2), (74, TREE_BASE + 2), (64, TREE_BASE + 2)])
trunk |= roots
# sombra da copa no chao
gs = ellipse_mask(8, TREE_BASE - 5, 120, TREE_BASE + 8) & ground & ~path
put(gs, "grama_s")
gs2 = ellipse_mask(26, TREE_BASE - 3, 108, TREE_BASE + 5) & ground & ~path
put(gs2, "grama_d")
shade_part(trunk, ("casca_d", "casca_s", "casca", "casca_l"), "casca", shadow_at=0.68, hl_at=0.18)
# textura da casca: fendas verticais no proximo tom escuro distinto
for x in range(36, 64, 4):
    for y in range(60, TREE_BASE - 2):
        if trunk[y, x] and trunk[y, x - 1] and trunk[y, x + 1] and (y * 7 + x) % 9 < 5:
            cur = tuple(img[y, x])
            img[y, x] = P["casca_s"] if cur != P["casca_s"] else P["casca_d"]

canopy = np.zeros((H, W), bool)
blobs = [(-6, -10, 36), (22, 4, 30), (52, -6, 30), (80, 10, 26), (104, 4, 18), (10, 34, 22), (40, 32, 24),
         (70, 36, 22), (96, 30, 16), (-4, 50, 14), (58, 56, 12), (30, 58, 12), (84, 52, 10)]
blob_masks = []
for (cx, cy, r) in blobs:
    m = ellipse_mask(cx - r, cy - r * 0.85, cx + r, cy + r * 0.85)
    blob_masks.append(m)
    canopy |= m
put(canopy, "folha", "folha")
for m in blob_masks:  # cada aglomerado com sua massa de sombra
    t = light_t(m)
    put(m & (t > 0.66), "folha_s")
    put(m & (t < 0.16), "folha_l")
tc = light_t(canopy)
put(canopy & (tc > 0.88), "folha_d")
# textura de folhas: pontos espalhados para o proximo tom distinto
ramp_f = [P["folha_d"], P["folha_s"], P["folha"], P["folha_l"]]
cy_, cx_ = np.nonzero(canopy)
for i in rng.choice(len(cx_), 900, replace=False):
    y, x = cy_[i], cx_[i]
    cur = tuple(img[y, x])
    if cur in ramp_f:
        j = ramp_f.index(cur)
        img[y, x] = ramp_f[j - 1] if (j > 0 and (x + y) % 2) else ramp_f[min(j + 1, 3)] if j < 3 else ramp_f[2]
# borda inferior da copa com contorno escuro (lado da sombra)
put(canopy & ~np.roll(canopy, -1, 0), "folha_d")

# ------------------------------------------------------------------ 8. cavaleiro (sentado, de perfil para a direita)
G = 141                      # base da pelve = chao
HEAD = 8                     # 1 cabeca = 8 px (modo realista, 7 cabecas -> 56 px em pe)
J = {  # juntas (camada bones)
    "topo": (68, G - 4 * HEAD), "queixo": (69, G - 4 * HEAD + HEAD), "fossa": (68, G - 4 * HEAD + 11),
    "ombro": (69, 121), "cotovelo": (73, 132), "pulso": (83, 128),
    "quadril": (70, 137), "joelho": (84, 129), "tornozelo": (90, 140),
    "quadril2": (70, 139), "joelho2": (86, 139), "tornozelo2": (99, 138),
    "pelve": (68, G),
}
AÇO = ("aco_d", "aco_s", "aco", "aco_l")
AÇO_LONGE = ("aco_d", "aco_d", "aco_s", "aco")

bg_before_knight = img.copy()
# escudo apoiado no tronco (esquerda)
shield = poly_mask([(37, 124), (51, 124), (51, 133), (44, 142), (37, 133)])
shade_part(shield, ("esc_d", "esc_s", "esc", "esc_l"), "escudo")
img[126:139, 44] = P["ouro"]
img[129, 39:50] = P["ouro"]
img[127:139, 45] = P["ouro_s"]
# espada encostada no tronco
blade = np.zeros((H, W), bool)
blade[118:G, 57:59] = True
shade_part(blade, AÇO, "aco", thin=True)
img[118:G - 1, 57] = P["aco_l"]
img[G - 1, 57:59] = P["aco_s"]
img[117, 54:62] = P["ouro"]
img[117, 60:62] = P["ouro_s"]
img[113:117, 57:59] = P["couro"]
img[112, 57:59] = P["ouro"]
knight[112:G, 54:62] |= (img[112:G, 54:62] == P["ouro"]).all(-1) | (img[112:G, 54:62] == P["couro"]).all(-1)
material[113:117, 57:59] = "couro"

# perna de tras (estendida), tons mais escuros
leg2 = limb_mask(J["quadril2"], J["joelho2"], 6) | limb_mask(J["joelho2"], J["tornozelo2"], 5)
boot2 = poly_mask([(97, 134), (101, 132), (103, 133), (102, 140), (96, 140)])
shade_part(leg2 | boot2, AÇO_LONGE, "aco", shadow_at=0.65, hl_at=0.12)
# pluma (atras do elmo)
plume = poly_mask([(63, 108), (66, 104), (71, 104), (69, 108), (66, 113), (61, 116), (60, 112)])
shade_part(plume, ("tab_d", "tab_s", "tab", "tab_l"), "pluma")
# tronco (aco), encostado na arvore
torso = poly_mask([(64, 119), (72, 119), (75, 126), (75, 134), (74, G), (63, G), (62, 131)])
shade_part(torso, AÇO, "aco")
# tabardo vermelho por cima do peitoral
tab = poly_mask([(64, 124), (73, 124), (75, 134), (76, G), (63, G), (63, 130)])
shade_part(tab, ("tab_d", "tab_s", "tab", "tab_l"), "tabardo")
img[128:134, 69] = P["ouro"]            # cruz dourada no tabardo
img[130, 67:72] = P["ouro"]
material[128:134, 69] = "ouro"
# perna da frente (joelho levantado)
leg = limb_mask(J["quadril"], J["joelho"], 6) | limb_mask(J["joelho"], J["tornozelo"], 5)
boot = poly_mask([(87, 137), (93, 136), (97, 139), (97, G), (87, G)])
shade_part(leg | boot, AÇO, "aco", shadow_at=0.7)
# joelheira com brilho
img[127, 83] = P["brilho"]
# aba do tabardo sobre a coxa
flap = poly_mask([(71, 133), (79, 131), (80, 136), (72, 139)])
shade_part(flap, ("tab_d", "tab_s", "tab", "tab_l"), "tabardo", thin=True)
# cinto
img[133, 63:76][torso[133, 63:76]] = P["couro"]
img[133, 70] = P["ouro"]
# braco (ombro -> cotovelo -> pulso apoiado no joelho)
arm = limb_mask(J["ombro"], J["cotovelo"], 5) | limb_mask(J["cotovelo"], J["pulso"], 4)
shade_part(arm, AÇO, "aco", thin=True)
hand = ellipse_mask(82, 126, 86, 130)
shade_part(hand, ("aco_d", "aco_s", "aco_s", "aco"), "aco", thin=True)
# ombreira
paul = ellipse_mask(64, 118, 74, 125)
shade_part(paul, AÇO, "aco", shadow_at=0.66, hl_at=0.22)
img[119, 67] = P["brilho"]
# elmo (1 cabeca = 8 px de topo a queixo)
helm = poly_mask([(65, G - 32 + 1), (66, G - 32), (71, G - 32), (73, G - 31), (74, G - 27), (73, G - 25), (70, G - 25), (66, G - 25), (64, G - 27)])
neck = np.zeros((H, W), bool)
neck[G - 24:G - 21, 66:71] = True
shade_part(neck, AÇO_LONGE, "aco", thin=True)
shade_part(helm, AÇO, "aco", shadow_at=0.7, hl_at=0.22)
img[G - 28, 70:74] = P["contorno"]      # fenda da viseira (olhos na metade da cabeca)
img[G - 26, 72] = P["aco_d"]            # respiros
img[G - 25, 72] = P["aco_d"]
img[G - 31, 67] = P["brilho"]
material[(knight) & (material == "")] = "aco"
# limpeza: buracos da silhueta viram sombra interna; doubles da borda saem (volta o fundo)
_holes = ndimage.binary_fill_holes(knight) & ~knight
img[_holes] = P["aco_d"]
knight |= _holes
for _ in range(3):
    e = outer_edges(knight)
    rem = np.zeros_like(knight)
    for y, x in zip(*np.nonzero(e)):
        for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            if e[y, x + dx] and e[y + dy, x] and not e[y + dy, x + dx] and not knight[y + dy, x + dx]:
                rem[y, x] = True
                break
    if not rem.any():
        break
    img[rem] = bg_before_knight[rem]
    knight &= ~rem
    material[rem] = ""
    # nova borda do lado da sombra recebe contorno
    e2 = outer_edges(knight) & ~outer_edges(knight | rem)
    img[e2] = P["contorno"]

# sombra do cavaleiro no chao
ks = ellipse_mask(60, G - 1, 106, G + 3) & ~knight & ~trunk & ground
put(ks, "grama_dd")

# ------------------------------------------------------------------ 9. primeiro plano: campo florido
FG = 150
fg = (ys >= FG) & ~path
# grama com laminas (textura vertical, proximo tom distinto)
put(fg, "grama", "grama")
ramp_g = [P["grama_dd"], P["grama_d"], P["grama_s"], P["grama"], P["grama_l"]]
for y in range(FG - 2, H):
    for x in range(W):
        if path[y, x] or knight[y, x]:
            continue
        r = rng.random()
        dens = 0.06 + 0.10 * (y - FG) / (H - FG)
        if r < dens:
            L = 2 + int(3 * (y - FG) / (H - FG))
            tone = P["grama_l"] if rng.random() < 0.5 else P["grama_s"]
            for k in range(L):
                yy = y - k
                if 0 <= yy < H and not path[yy, x] and not knight[yy, x] and ground[yy, x]:
                    img[yy, x] = tone
# grama mais funda na base
for y in range(H - 6, H):
    for x in range(W):
        if not path[y, x] and (x * 3 + y) % 5 == 0:
            img[y, x] = P["grama_d"]
# tufos de grama alta invadindo a borda do caminho
for _ in range(40):
    y = int(rng.integers(FG, H))
    row = np.nonzero(path[y])[0]
    if len(row) == 0:
        continue
    x = row[0] if rng.random() < 0.5 else row[-1]
    for k in range(3):
        if 0 <= y - k < H:
            img[y - k, x] = P["grama_s"]

FLOWERS = ["fl_verm", "fl_amar", "fl_roxa", "fl_bran", "fl_rosa", "fl_lar", "fl_azul"]
occupied = np.zeros((H, W), bool)


def flower(x, y, size, color):
    pts = []
    if size == 1:
        pts = [(0, 0)]
        center = None
    elif size == 2:
        pts = [(0, -1), (-1, 0), (1, 0), (0, 1)]
        center = (0, 0)
    else:
        pts = [(0, -2), (-1, -1), (1, -1), (-2, 0), (2, 0), (-1, 1), (1, 1), (0, 2), (0, -1), (-1, 0), (1, 0), (0, 1)]
        center = (0, 0)
    cells = pts + ([center] if center else [])
    for dx, dy in cells:
        xx, yy = x + dx, y + dy
        if not (0 <= xx < W and 0 <= yy < H) or path[yy, xx] or occupied[yy, xx] or knight[yy, xx]:
            return
    # caule
    if size >= 2:
        for k in range(1, size + 2):
            yy = y + size - 1 + k
            if yy < H and not path[yy, x]:
                img[yy, x] = P["grama_d"]
    for dx, dy in pts:
        img[y + dy, x + dx] = P[color]
        occupied[y + dy, x + dx] = True
    if size >= 3:  # sombra da petala (lado direito/baixo)
        img[y + 1, x + 1] = P["contorno"] if color == "fl_bran" else img[y + 1, x + 1]
    if center:
        c = "fl_amar" if color not in ("fl_amar", "fl_lar") else "fl_lar"
        img[y, x] = P[c]
        occupied[y, x] = True


# flores pequenas no segundo plano (esparsas), maiores e densas no primeiro
for _ in range(220):
    y = int(rng.integers(112, FG))
    x = int(rng.integers(0, W))
    if gs2[y, x]:
        continue
    flower(x, y, 1, FLOWERS[int(rng.integers(len(FLOWERS)))])
for _ in range(520):
    y = int(rng.integers(FG, H - 1))
    x = int(rng.integers(2, W - 2))
    depth = (y - FG) / (H - FG)
    size = 1 if depth < 0.25 else (2 if depth < 0.7 or rng.random() < 0.5 else 3)
    flower(x, y, size, FLOWERS[int(rng.integers(len(FLOWERS)))])

# ------------------------------------------------------------------ checks
def lum(c):
    return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]


report = {}
flat = img.reshape(-1, 3)
uniq = {tuple(int(v) for v in c) for c in np.unique(flat, axis=0)}
off = sorted(uniq - set(PAL))
report["paleta"] = {"cores_usadas": len(uniq), "cores_paleta_mestre": len(PAL), "fora_da_paleta": off,
                    "semitransparencia": "nenhuma (PNG RGB, sem canal alfa)"}

filled = ndimage.binary_fill_holes(knight)
holes = filled & ~knight
report["silhueta"] = {"px_cavaleiro": int(knight.sum()), "buracos_px": int(holes.sum())}

edge = outer_edges(knight)
dbl = 0
for y in range(1, H - 1):
    for x in range(1, W - 1):
        if not edge[y, x]:
            continue
        for dx, dy in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            # canto em L redundante: os dois vizinhos ortogonais sao borda e a diagonal fica FORA da silhueta
            # (canto convexo de 90 graus, com a diagonal dentro, nao e double)
            if edge[y, x + dx] and edge[y + dy, x] and not knight[y + dy, x + dx]:
                dbl += 1
                break
report["linhas"] = {"px_borda": int(edge.sum()), "cantos_L": dbl, "taxa": round(dbl / edge.sum(), 4)}

pairs = [("aco", "tabardo"), ("aco", "casca"), ("aco", "grama"), ("tabardo", "grama"), ("tabardo", "casca"),
         ("escudo", "casca"), ("folha", "ceu"), ("terra", "grama"), ("pedra", "ceu"), ("telha", "parede"),
         ("pedra", "colina")]
base = {"aco": P["aco"], "tabardo": P["tab"], "casca": P["casca"], "grama": P["grama"], "escudo": P["esc"],
        "folha": P["folha"], "ceu": P["ceu1"], "terra": P["terra"], "pedra": P["pedra"], "telha": P["telha"],
        "parede": P["parede"], "colina": P["colina"]}
report["valor"] = {f"{a}/{b}": round(abs(lum(base[a]) - lum(base[b])), 1) for a, b in pairs}
report["valor_min"] = min(report["valor"].values())

# rampas: menor degrau de luminancia entre tons usados
ramps = {"aco": ["aco_d", "aco_s", "aco", "aco_l"], "tabardo": ["tab_d", "tab_s", "tab", "tab_l"],
         "grama": ["grama_dd", "grama_d", "grama_s", "grama", "grama_l"], "casca": ["casca_d", "casca_s", "casca", "casca_l"],
         "folha": ["folha_d", "folha_s", "folha", "folha_l"], "terra": ["terra_d", "terra_s", "terra", "terra_l"],
         "escudo": ["esc_d", "esc_s", "esc", "esc_l"], "pedra": ["pedra_d", "pedra_s", "pedra", "pedra_l"]}
report["degrau_min_rampa"] = {k: round(min(abs(lum(P[v[i + 1]]) - lum(P[v[i]])) for i in range(len(v) - 1)), 1)
                              for k, v in ramps.items()}

# proporcao (camada bones)
def dist(a, b):
    return math.hypot(J[a][0] - J[b][0], J[a][1] - J[b][1])


hrows = np.nonzero(helm.any(1))[0]
report["proporcao"] = {
    "cabeca_px (elmo topo->queixo)": int(hrows[-1] - hrows[0] + 1),
    "topo->base_pelve (alvo 4 cab = 32)": J["pelve"][1] - J["topo"][1],
    "coxa (alvo 2 cab = 16)": round(dist("quadril", "joelho"), 1),
    "coxa_tras (alvo 16)": round(dist("quadril2", "joelho2"), 1),
    "canela joelho->tornozelo (alvo ~13)": round(dist("joelho", "tornozelo"), 1),
    "braco ombro->cotovelo (alvo ~12)": round(dist("ombro", "cotovelo"), 1),
    "antebraco (alvo ~10)": round(dist("cotovelo", "pulso"), 1),
    "olhos na metade da cabeca (linha)": G - 28 - (G - 32),
}
# saturacao por plano (fundo menos saturado que primeiro plano)
hsv = np.array(Image.fromarray(img).convert("HSV")).astype(float)
report["saturacao_media"] = {"fundo (y<100)": round(hsv[:100, :, 1].mean(), 1),
                             "segundo plano (100-150)": round(hsv[100:150, :, 1].mean(), 1),
                             "primeiro plano (>=150)": round(hsv[150:, :, 1].mean(), 1)}

with open(os.path.join(OUT, "checks.json"), "w") as f:
    json.dump(report, f, ensure_ascii=False, indent=2)

# ------------------------------------------------------------------ saidas
im = Image.fromarray(img, "RGB")
im.save(os.path.join(OUT, "cena.png"))
im.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, "cena_x4.png"))
sil = np.full((H, W, 3), 255, np.uint8)
sil[knight] = 0
gray = np.array(im.convert("L"))
panel = np.concatenate([img, sil, np.stack([gray] * 3, -1)], axis=1)
Image.fromarray(panel).resize((W * 3 * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, "painel.png"))
# overlay de ossos no recorte do cavaleiro
crop = img[100:146, 30:110].copy()
ov = Image.fromarray(crop).resize((80 * 6, 46 * 6), Image.NEAREST)
d = ImageDraw.Draw(ov)
chain = [("topo", "queixo"), ("queixo", "fossa"), ("fossa", "pelve"), ("ombro", "cotovelo"), ("cotovelo", "pulso"),
         ("quadril", "joelho"), ("joelho", "tornozelo"), ("quadril2", "joelho2"), ("joelho2", "tornozelo2")]
for a, b in chain:
    pa = ((J[a][0] - 30) * 6 + 3, (J[a][1] - 100) * 6 + 3)
    pb = ((J[b][0] - 30) * 6 + 3, (J[b][1] - 100) * 6 + 3)
    d.line([pa, pb], fill=(0, 255, 255), width=2)
for k, (x, y) in J.items():
    px, py = (x - 30) * 6 + 3, (y - 100) * 6 + 3
    d.ellipse([px - 4, py - 4, px + 4, py + 4], outline=(255, 0, 255), width=2)
for i in range(5):  # marcas de cabeca (8 px)
    y = (J["topo"][1] + i * HEAD - 100) * 6
    d.line([(0, y), (30, y)], fill=(255, 255, 0), width=1)
ov.save(os.path.join(OUT, "ossos_x6.png"))
print(json.dumps(report, ensure_ascii=False, indent=2))
