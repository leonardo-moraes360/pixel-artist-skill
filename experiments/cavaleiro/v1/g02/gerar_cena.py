"""Gera a cena do cavaleiro sentado sob a árvore (pixel art, 240x160).

Uso: python -I gerar_cena.py   (escreve cena.png, cena_x4.png, painel.png na pasta do script)
"""
import os
import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 240, 160
rng = np.random.default_rng(7)

# ---------------- paleta mestre ----------------
PAL = {
    # céu (frio, pouco saturado)
    "s0": (88, 136, 196), "s1": (118, 166, 214), "s2": (158, 198, 226), "s3": (198, 222, 232),
    "c0": (238, 242, 242), "c1": (206, 216, 228),
    # colina distante
    "h0": (126, 162, 140), "h1": (100, 138, 126), "h2": (78, 112, 112),
    # castelo (pedra fria) e telhados
    "k0": (196, 198, 206), "k1": (156, 160, 176), "k2": (116, 120, 142), "k3": (128, 86, 104),
    "fl": (204, 72, 64),
    # vila
    "v0": (222, 206, 180), "v1": (172, 152, 134), "r0": (184, 100, 76), "r1": (134, 72, 66),
    # gramado médio
    "m0": (104, 180, 116), "m1": (74, 148, 100), "m2": (54, 118, 88),
    # caminho
    "p0": (220, 192, 142), "p1": (184, 152, 110), "p2": (142, 112, 86),
    # grama esmeralda do primeiro plano
    "e0": (86, 214, 134), "e1": (40, 174, 104), "e2": (20, 134, 88), "e3": (14, 96, 72), "e4": (10, 64, 58),
    # casca da árvore
    "b0": (156, 116, 80), "b1": (116, 82, 58), "b2": (80, 56, 46), "b3": (52, 38, 38),
    # folhagem
    "l0": (128, 200, 92), "l1": (80, 162, 74), "l2": (48, 122, 66), "l3": (30, 86, 60),
    # armadura (aço)
    "a0": (240, 244, 250), "a1": (192, 202, 216), "a2": (140, 152, 174), "a3": (94, 102, 130), "a4": (58, 62, 88),
    # contorno
    "o": (34, 30, 44),
    # sobreveste azul e dourado
    "t0": (82, 124, 204), "t1": (54, 86, 162), "t2": (36, 56, 114),
    "g0": (238, 198, 92), "g1": (186, 138, 58),
    # pele (rosto com viseira aberta)
    "k_s0": (214, 150, 112), "k_s1": (168, 108, 84),
    # couro (cinto, botas de couro sob grevas)
    "w0": (140, 92, 62), "w1": (96, 62, 46),
    # flores
    "fr": (228, 66, 74), "fy": (250, 216, 82), "fw": (246, 242, 228), "fv": (170, 102, 204),
    "fp": (242, 142, 182), "fo": (246, 152, 62),
}
NAMES = list(PAL)
IDX = {n: i for i, n in enumerate(NAMES)}
RGB = np.array([PAL[n] for n in NAMES], dtype=np.uint8)

C = np.zeros((H, W), dtype=np.uint8)


def mask_poly(pts):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
    return np.array(im, dtype=bool)


def mask_ellipse(x0, y0, x1, y1):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).ellipse([x0, y0, x1, y1], fill=1)
    return np.array(im, dtype=bool)


def mask_rect(x0, y0, x1, y1):
    m = np.zeros((H, W), bool)
    m[max(y0, 0):y1 + 1, max(x0, 0):x1 + 1] = True
    return m


def mask_line(pts, width=1):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).line([tuple(p) for p in pts], fill=1, width=width)
    return np.array(im, dtype=bool)


def put(m, name):
    C[m] = IDX[name]


def shift(m, dx, dy):
    """valor de m no pixel (x+dx, y+dy); fora = False"""
    out = np.zeros_like(m)
    ys, ye = max(0, -dy), H - max(0, dy)
    xs, xe = max(0, -dx), W - max(0, dx)
    out[ys:ye, xs:xe] = m[ys + dy:ye + dy, xs + dx:xe + dx]
    return out


def shade(m, ramp, sw=2, hl=True):
    """luz alto-esquerda: base, faixa de sombra (sw px) no lado baixo-direita,
    highlight de 1 px na borda alto-esquerda. ramp = [hl, base, sombra, (sombra prof.)]"""
    put(m, ramp[1])
    sh = np.zeros_like(m)
    for k in range(1, sw + 1):
        sh |= m & ~shift(m, k, k // 2) | m & ~shift(m, k // 2 + 1, k)
    put(sh, ramp[2])
    if len(ramp) > 3:
        deep = m & (~shift(m, 1, 0) | ~shift(m, 0, 1))
        put(deep & sh, ramp[3])
    if hl:
        h = m & (~shift(m, -1, 0) | ~shift(m, 0, -1)) & ~sh
        put(h, ramp[0])


# ---------------- céu ----------------
sky_y = [0, 18, 38, 56]
for i, n in enumerate(["s0", "s1", "s2", "s3"]):
    put(mask_rect(0, sky_y[i], W - 1, H - 1), n)
# transições com dithering xadrez de 2 linhas (gradiente atmosférico)
yy, xx = np.mgrid[0:H, 0:W]
for i in range(1, 4):
    y = sky_y[i]
    band = (yy >= y - 2) & (yy < y) & ((xx + yy) % 2 == 0)
    put(band, ["s0", "s1", "s2", "s3"][i])

# nuvens
for (cx, cy, rw) in [(36, 16, 14), (118, 10, 10), (206, 22, 16)]:
    cl = mask_ellipse(cx - rw, cy - 3, cx + rw, cy + 3) | mask_ellipse(cx - rw // 2, cy - 6, cx + rw // 2, cy + 2)
    put(cl, "c0")
    put(cl & ~shift(cl, 0, 1) | cl & ~shift(cl, 0, 2), "c1")

# ---------------- colina com castelo ----------------
hill_pts = [(96, 88), (120, 66), (140, 52), (156, 44), (176, 42), (196, 46), (214, 56), (232, 70), (240, 76), (240, 90), (96, 90)]
hill = mask_poly(hill_pts)
put(hill, "h0")
# lado direito/baixo da colina em sombra (luz da esquerda)
hill_sh = hill & mask_poly([(186, 42), (214, 56), (240, 76), (240, 92), (200, 92)])
put(hill_sh, "h1")
put(hill & (yy >= 84), "h1")
put(hill & (yy >= 86) & ((xx + yy) % 2 == 0), "h2")
# colina mais próxima à esquerda (menor, para enquadrar a vila)
hill2 = mask_poly([(60, 92), (84, 76), (104, 72), (124, 78), (140, 92)])
put(hill2, "h0")
put(hill2 & mask_poly([(110, 72), (140, 92), (118, 92)]), "h1")

# castelo no topo (x 160..200, base y 44)
def castle():
    stone = np.zeros((H, W), bool)
    stone |= mask_rect(164, 34, 196, 45)          # muralha
    stone |= mask_rect(160, 26, 166, 45)          # torre esq
    stone |= mask_rect(194, 26, 200, 45)          # torre dir
    stone |= mask_rect(175, 20, 185, 45)          # torre de menagem
    # ameias
    for x in range(164, 196, 3):
        stone |= mask_rect(x, 32, x, 33)
    for x0 in (160, 194):
        for x in range(x0, x0 + 7, 2):
            stone |= mask_rect(x, 24, x, 25)
    put(stone, "k0")
    put(stone & (xx >= 197) | stone & (xx >= 163) & (xx <= 166) | stone & (xx >= 183) & (xx <= 185), "k1")
    put(stone & mask_rect(160, 42, 200, 45), "k1")
    put(stone & ~shift(stone, 1, 0) & ~mask_rect(0, 0, 160, H), "k2")
    # telhado cônico na menagem
    roof = mask_poly([(174, 20), (180, 12), (186, 20)])
    put(roof, "k3")
    put(mask_line([(180, 6), (180, 11)]), "k2")
    put(mask_rect(181, 6, 183, 7), "fl")
    # portão e janelas
    put(mask_rect(178, 38, 181, 45), "k2")
    put(mask_rect(179, 37, 180, 37), "k2")
    for (x, y) in [(162, 29), (196, 29), (179, 25)]:
        put(mask_rect(x, y, x, y + 1), "k2")


castle()

# ---------------- vila no pé da colina ----------------
houses = [(118, 82, 8), (128, 84, 7), (140, 80, 9), (152, 83, 8), (164, 81, 7), (175, 84, 8), (106, 85, 6), (186, 82, 7)]
for (x, y, w) in houses:
    wall = mask_rect(x, y, x + w - 1, y + 5)
    put(wall, "v0")
    put(wall & (xx >= x + w - 2), "v1")
    roof = mask_poly([(x - 1, y), (x + w // 2, y - 4), (x + w, y)])
    put(roof, "r0")
    put(roof & (xx > x + w // 2), "r1")
    put(mask_rect(x + 1, y + 3, x + 1, y + 4), "r1")  # porta
# torre da igreja
put(mask_rect(146, 72, 149, 80), "v0")
put(mask_rect(149, 72, 149, 80), "v1")
put(mask_poly([(145, 72), (147, 66), (150, 72)]), "r1")

# ---------------- campo médio ----------------
mid = mask_rect(0, 90, W - 1, H - 1)
put(mid, "m0")
put(mid & (yy >= 90) & (yy <= 91) & ((xx // 3 + yy) % 2 == 0), "h1")  # névoa na linha distante
put(mid & (yy >= 100), "m1")
put(mid & (yy >= 98) & (yy < 100) & ((xx + yy) % 2 == 0), "m1")

# ---------------- caminho até a vila ----------------
# borda esquerda e direita do caminho como funções de y (perspectiva + curva)
def path_mask():
    m = np.zeros((H, W), bool)
    for y in range(88, H):
        t = (y - 88) / (H - 88)              # 0 longe, 1 perto
        cx = 150 + 40 * t ** 1.6 - 26 * np.sin(t * np.pi) # curva em S
        half = 1 + 26 * t ** 1.8
        m[y, int(round(cx - half)):int(round(cx + half)) + 1] = True
    return m


path = path_mask()
put(path, "p0")
put(path & ~shift(path, 2, 0) | path & ~shift(path, 1, 0), "p1")   # borda direita em sombra
put(path & ~shift(path, -1, 0) & (yy > 110), "p1")
# pedrinhas/sulcos no caminho perto
for _ in range(60):
    y = int(rng.integers(112, H)); x = int(rng.integers(0, W))
    if path[y, x] and path[y, min(x + 1, W - 1)]:
        put(mask_rect(x, y, x + 1, y), "p1")
        if rng.random() < 0.5:
            put(mask_rect(x, y + 1, x + 1, y + 1) & path, "p2")

# ---------------- grama esmeralda do primeiro plano ----------------
fg_top = 118
fg = mask_rect(0, fg_top, W - 1, H - 1) & ~path
# borda ondulada
for x in range(W):
    top = fg_top - int(2 + 2 * np.sin(x / 7.0) + np.sin(x / 3.1))
    fg[top:fg_top, x] = True
fg &= ~path
put(fg, "e1")
put(fg & (yy >= 140), "e2")
put(fg & (yy >= 136) & (yy < 140) & ((xx + yy) % 2 == 0), "e2")

# folhas de grama (tufos verticais): claras ao sol, escuras na base
blades = np.zeros((H, W), bool)
for _ in range(900):
    x = int(rng.integers(0, W)); y = int(rng.integers(fg_top - 4, H))
    if not fg[y, x]:
        continue
    near = (y - fg_top) / (H - fg_top)
    hgt = 2 + int(near * 4)
    lean = int(rng.choice([-1, 0, 0, 1]))
    pts = [(x, y), (x + lean, y - hgt)]
    b = mask_line(pts)
    tone = "e0" if rng.random() < 0.55 else ("e3" if y >= 140 else "e2")
    put(b & ~path, tone)
# grama do campo médio (riscos curtos)
for _ in range(500):
    x = int(rng.integers(0, W)); y = int(rng.integers(92, fg_top))
    if mid[y, x] and not path[y, x]:
        put(mask_rect(x, y - 1, x, y), "m0" if y >= 100 else "m1")
        if y >= 104 and rng.random() < 0.4:
            put(mask_rect(x + 1, y, x + 1, y), "m2")

# ---------------- árvore (segundo plano / plano médio, à esquerda) ----------------
trunk = mask_poly([(36, 132), (40, 120), (44, 92), (46, 70), (56, 70), (58, 92), (62, 120), (68, 132)])
# raízes
trunk |= mask_poly([(30, 134), (40, 126), (44, 134)]) | mask_poly([(62, 126), (74, 134), (64, 134)])
# galhos
branch = mask_line([(50, 74), (34, 54)], 3) | mask_line([(54, 72), (72, 50)], 3) | mask_line([(50, 70), (52, 44)], 3)
tree = trunk | branch
shade(tree, ["b0", "b1", "b2", "b3"], sw=3)
# textura de casca: estrias verticais no próximo tom distinto
for x in range(38, 66, 3):
    for y in range(76, 130):
        if trunk[y, x] and (y + x * 5) % 9 < 5:
            C[y, x] = IDX["b2"] if C[y, x] in (IDX["b1"], IDX["b0"]) else IDX["b3"]
# sombra da árvore no chão (deslocada para a direita, oposto à luz)
ground_sh = mask_ellipse(30, 128, 112, 140) & ~tree
put(ground_sh & (C == IDX["e1"]), "e2")
put(ground_sh & (C == IDX["e0"]), "e1")
put(ground_sh & (C == IDX["e2"]), "e3")
put(ground_sh & (C == IDX["m1"]), "m2")

# copa: aglomerado de massas
canopy = np.zeros((H, W), bool)
for (cx, cy, r) in [(50, 34, 26), (28, 42, 18), (74, 40, 20), (46, 16, 18), (66, 22, 16), (22, 26, 14), (10, 44, 14), (88, 52, 12)]:
    canopy |= mask_ellipse(cx - r, cy - int(r * 0.8), cx + r, cy + int(r * 0.8))
put(canopy, "l1")
# massas de sombra: deslocamento baixo-direita
lit = canopy & shift(canopy, 6, 5) & shift(canopy, 3, 2)
put(canopy & ~shift(canopy, 4, 4) | canopy & (yy > 50), "l2")
put(canopy & ~shift(canopy, 2, 2) & (yy > 44), "l3")
put(canopy & (yy > 58), "l3")
# tufos de luz (cachos) no lado alto-esquerda de cada massa
for (cx, cy, r) in [(50, 34, 26), (28, 42, 18), (74, 40, 20), (46, 16, 18), (66, 22, 16), (22, 26, 14), (10, 44, 14), (88, 52, 12)]:
    tuft = mask_ellipse(cx - r + 2, cy - int(r * 0.8) + 1, cx + r // 3, cy - 1) & canopy
    tuft &= ~mask_ellipse(cx - r // 3, cy - r // 4, cx + r, cy + r)
    put(tuft, "l0")
# textura de folhas: pontos de folhas soltas (cluster 2x1) no próximo tom distinto
order = ["l0", "l1", "l2", "l3"]
for _ in range(500):
    x = int(rng.integers(0, 110)); y = int(rng.integers(0, 70))
    if canopy[y, x] and canopy[y, min(x + 1, W - 1)]:
        cur = NAMES[C[y, x]]
        if cur in order:
            i = order.index(cur)
            nxt = order[i + 1] if rng.random() < 0.6 and i < 3 else order[max(i - 1, 0)]
            put(mask_rect(x, y, x + 1, y), nxt)
# contorno inferior da copa
put(canopy & ~shift(canopy, 0, 1), "l3")

# ---------------- cavaleiro sentado, escorado no tronco ----------------
# cabeça = 8 px (cânone 7,5 cabeças => 60 px em pé). Sentado: topo 96, pelve 128 (4 cabeças).
K = {}  # máscaras por peça
# helmo (topo 96, queixo 104), visto 3/4 virado à direita
K["helm"] = mask_poly([(62, 99), (64, 96), (70, 95), (73, 97), (74, 101), (73, 104), (64, 104), (62, 102)])
K["face"] = mask_rect(68, 99, 72, 103) & K["helm"]
K["plume"] = mask_poly([(62, 97), (58, 94), (55, 96), (58, 99), (62, 100)])
# gorjal/pescoço (fossa ~107)
K["neck"] = mask_rect(64, 104, 71, 106)
# tronco: peitoral 3/4, encostado (inclinado para trás)
K["torso"] = mask_poly([(59, 107), (74, 107), (76, 112), (75, 120), (73, 126), (61, 127), (59, 118)])
# sobreveste (tabardo) sobre o tronco inferior e coxas
K["tabard"] = mask_poly([(63, 113), (73, 113), (74, 122), (76, 128), (62, 129), (61, 120)])
# ombreiras
K["pauldron"] = mask_ellipse(70, 106, 78, 112) | mask_ellipse(57, 106, 64, 111)
# braço direito (perto da câmera) apoiado no joelho levantado
K["arm_up"] = mask_poly([(73, 110), (77, 110), (80, 117), (77, 119)])
K["arm_lo"] = mask_poly([(77, 117), (80, 116), (87, 114), (88, 117), (80, 120)])
K["hand"] = mask_rect(87, 113, 90, 116)
# perna direita dobrada: coxa sobe até o joelho (16 px ~2 cabeças), canela desce
K["thigh_r"] = mask_poly([(66, 124), (74, 120), (86, 113), (89, 117), (78, 128), (68, 130)])
K["knee_r"] = mask_ellipse(85, 112, 91, 118)
K["shin_r"] = mask_poly([(85, 116), (90, 116), (94, 128), (89, 129)])
K["foot_r"] = mask_poly([(88, 128), (95, 127), (99, 129), (99, 131), (88, 131)])
# perna esquerda estendida no chão
K["thigh_l"] = mask_poly([(64, 127), (80, 127), (84, 129), (84, 132), (64, 132)])
K["shin_l"] = mask_poly([(82, 128), (100, 130), (100, 133), (82, 133)])
K["foot_l"] = mask_poly([(99, 128), (102, 125), (104, 126), (104, 133), (99, 133)])
# espada encostada no tronco ao lado esquerdo do cavaleiro (lâmina fina <6 px: 2 tons)
K["blade"] = mask_line([(47, 131), (50, 106)], 2)
K["guard"] = mask_line([(46, 105), (54, 106)], 1)
K["grip"] = mask_line([(50, 104), (51, 100)], 2)
K["pommel"] = mask_rect(50, 98, 51, 99)
# escudo (heater) encostado no tronco, atrás do quadril do cavaleiro
K["shield"] = mask_poly([(50, 114), (60, 114), (60, 123), (55, 131), (50, 123)])

knight = np.zeros((H, W), bool)
for k in K:
    knight |= K[k]

BG = C.copy()  # cena sem o cavaleiro (para limpeza da silhueta)
STEEL = ["a1", "a2", "a3", "a4"]

# ordem de profundidade: de trás para frente
shade(K["blade"], ["a1", "a2", "a2"], sw=0)
put(K["blade"] & ~shift(K["blade"], -1, 0), "a1")
put(K["guard"] | K["pommel"], "g1")
put(K["grip"], "w1")
shade(K["plume"], ["fr", "fr", "r1"], sw=1, hl=False)
shade(K["shield"], ["t0", "t1", "t2"], sw=2)
sh_rim = K["shield"] & (~shift(K["shield"], 1, 0) | ~shift(K["shield"], -1, 0) | ~shift(K["shield"], 0, -1) | ~shift(K["shield"], 0, 1))
put(sh_rim, "g1")
put(sh_rim & (xx <= 52) & (yy <= 120), "g0")
put(mask_rect(54, 117, 55, 126) & K["shield"] & ~sh_rim, "g0")
put(mask_rect(52, 119, 57, 120) & K["shield"] & ~sh_rim, "g0")
shade(K["thigh_l"], STEEL, sw=1)
put(K["thigh_l"] & (~shift(K["thigh_l"], 0, 1) | ~shift(K["thigh_l"], 1, 0)), "a4")
shade(K["shin_l"], STEEL, sw=1)
put(K["shin_l"] & (~shift(K["shin_l"], 0, 1) | ~shift(K["shin_l"], 1, 0)), "a4")
shade(K["foot_l"], ["a2", "a3", "a4"], sw=1)
shade(K["torso"], STEEL, sw=3)
shade(K["tabard"], ["t0", "t1", "t2"], sw=3)
put(K["tabard"] & mask_rect(0, 113, W, 114), "g0")       # cinto dourado
shade(K["pauldron"], ["a0", "a1", "a3", "a4"], sw=2)
shade(K["neck"], ["a2", "a2", "a3"], sw=1)
shade(K["helm"], ["a0", "a1", "a3", "a4"], sw=2)
shade(K["face"], ["k_s0", "k_s0", "k_s1"], sw=1, hl=False)
put(mask_rect(71, 100, 71, 100), "o")                     # olho
put(mask_rect(68, 98, 73, 98) & K["helm"], "a4")          # borda da viseira levantada
shade(K["thigh_r"], ["a0", "a1", "a3", "a4"], sw=2)
put(K["thigh_r"] & (~shift(K["thigh_r"], 0, 1) | ~shift(K["thigh_r"], 1, 0)), "a4")
shade(K["shin_r"], STEEL, sw=1)
put(K["shin_r"] & (~shift(K["shin_r"], 0, 1) | ~shift(K["shin_r"], 1, 0)), "a4")
shade(K["foot_r"], ["a2", "a3", "a4"], sw=1)
shade(K["knee_r"], ["a0", "a1", "a3"], sw=1)
put(K["knee_r"] & (~shift(K["knee_r"], 0, 1) | ~shift(K["knee_r"], 1, 0)), "a4")
shade(K["arm_up"], ["a1", "a2", "a3"], sw=1)
shade(K["arm_lo"], ["a1", "a2", "a3"], sw=1)
shade(K["hand"], ["a2", "a3", "a4"], sw=1)
# contorno interno: separa braço da coxa (peças do mesmo material sobrepostas)
arm = K["arm_up"] | K["arm_lo"] | K["hand"]
put(arm & (~shift(arm, 0, 1) | ~shift(arm, 1, 0)), "a4")
# brilho especular pontual no metal
for (x, y) in [(65, 97), (61, 110), (88, 113), (80, 128)]:
    if knight[y, x]:
        put(mask_rect(x, y, x, y), "a0")

# limpeza da silhueta: buracos acidentais (<4 px) e "doubles" (cantos em L) na borda
from scipy import ndimage as _nd
_holes = _nd.binary_fill_holes(knight) & ~knight
_lab, _n = _nd.label(_holes)
for _i in range(1, _n + 1):
    _m = _lab == _i
    if _m.sum() < 4:
        for (_y, _x) in zip(*np.nonzero(_m)):
            C[_y, _x] = C[_y, _x - 1]
        knight |= _m
for _it in range(6):
    _edge = knight & ~_nd.binary_erosion(knight)
    _changed = 0
    for y in range(H - 1):
        for x in range(W - 1):
            blk = _edge[y:y + 2, x:x + 2]
            kb = knight[y:y + 2, x:x + 2]
            if blk.sum() != 3 or kb.sum() != 3:
                continue
            # pixel externo do bloco e o canto oposto (o pixel redundante do L)
            oy, ox = [(y + j, x + i) for j in range(2) for i in range(2) if not knight[y + j, x + i]][0]
            cy, cx = 2 * y + 1 - oy, 2 * x + 1 - ox
            nb = int(knight[cy - 1, cx]) + int(knight[cy + 1, cx]) + int(knight[cy, cx - 1]) + int(knight[cy, cx + 1])
            if nb <= 2 and not (K["blade"][cy, cx] or K["helm"][cy, cx] and cy < 97):
                knight[cy, cx] = False
                C[cy, cx] = BG[cy, cx]
            else:
                knight[oy, ox] = True
                C[oy, ox] = C[cy, cx]
            _changed += 1
    if not _changed:
        break

# contorno seletivo da silhueta do cavaleiro:
# borda voltada para baixo/direita = cor de contorno; borda alto/esquerda = tom mais escuro do material
edge_dr = knight & (~shift(knight, 1, 0) | ~shift(knight, 0, 1))
edge_ul = knight & (~shift(knight, -1, 0) | ~shift(knight, 0, -1)) & ~edge_dr
put(edge_dr, "o")
dark_of = {}
for ramp in (["a0", "a1", "a2", "a3", "a4"], ["t0", "t1", "t2"], ["g0", "g1"], ["fr", "r1"], ["k_s0", "k_s1"], ["w0", "w1"]):
    for n in ramp:
        dark_of[IDX[n]] = IDX[ramp[-1]]
ys, xs = np.nonzero(edge_ul)
for y, x in zip(ys, xs):
    C[y, x] = dark_of.get(int(C[y, x]), IDX["o"])
# lâmina fina fica sem contorno escuro para não engrossar
put(K["blade"] & ~(K["guard"] | K["shield"] | K["thigh_l"]) & ~shift(K["blade"], -1, 0), "a1")

# sombra de contato no chão sob o cavaleiro
contact = mask_ellipse(62, 131, 108, 135) & ~knight & ~tree
put(contact & np.isin(C, [IDX["e1"], IDX["e0"], IDX["e2"]]), "e3")

# ---------------- flores do primeiro plano ----------------
FLOWER = ["fr", "fy", "fw", "fv", "fp", "fo"]
occupied = knight | tree | path
def flower(x, y, col, size):
    if size == 1:
        pts = [(x, y)]
        cen = None
    elif size == 2:
        pts = [(x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)]
        cen = (x, y)
    else:
        pts = [(x, y - 2), (x - 1, y - 1), (x + 1, y - 1), (x - 2, y), (x + 2, y), (x - 1, y + 1), (x + 1, y + 1), (x, y + 2),
               (x, y - 1), (x - 1, y), (x + 1, y), (x, y + 1)]
        cen = (x, y)
    for (px, py) in pts:
        if 0 <= px < W and 0 <= py < H and not occupied[py, px]:
            C[py, px] = IDX[col]
    if cen and not occupied[cen[1], cen[0]]:
        C[cen[1], cen[0]] = IDX["g1"] if col != "fy" else IDX["fo"]
    # caule
    if size >= 2:
        for k in range(size + 1, size + 3 + size):
            if y + k < H and not occupied[y + k, x]:
                C[y + k, x] = IDX["e3"]
    # sombra da flor (lado baixo-direito) com o tom escuro do próprio campo
    if size == 3 and y + 2 < H and x + 2 < W and not occupied[y + 2, x + 2]:
        C[y + 2, x + 2] = IDX["e3"]

placed = []
for _ in range(2000):
    y = int(rng.integers(112, H - 1)); x = int(rng.integers(1, W - 2))
    if occupied[y, x] or not fg[y, x]:
        continue
    near = (y - 112) / (H - 112)
    size = 1 if near < 0.35 else (2 if near < 0.75 else 3)
    mind = {1: 3, 2: 5, 3: 8}[size]
    if any(abs(x - px) < mind and abs(y - py) < mind for px, py in placed):
        continue
    # agrupamento: cores em manchas por região (parecem canteiros naturais)
    zone = int((x // 34 + y // 14) % len(FLOWER))
    col = FLOWER[zone] if rng.random() < 0.7 else FLOWER[int(rng.integers(0, len(FLOWER)))]
    flower(x, y, col, size)
    placed.append((x, y))
# flores pequenas no campo médio (pontos, menos saturados pela distância => só fw/fy/fp)
for _ in range(120):
    y = int(rng.integers(96, 116)); x = int(rng.integers(0, W))
    if mid[y, x] and not occupied[y, x] and not fg[y, x]:
        C[y, x] = IDX[["fw", "fy", "fp"][int(rng.integers(0, 3))]]

# ---------------- saída ----------------
img = Image.fromarray(RGB[C], "RGB")
img.save(os.path.join(OUT, "cena.png"))
img.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, "cena_x4.png"))
np.save(os.path.join(OUT, "_indices.npy"), C)
np.save(os.path.join(OUT, "_knight_mask.npy"), knight)
print("ok", W, H, "cores usadas:", len(np.unique(C)), "/", len(NAMES))
