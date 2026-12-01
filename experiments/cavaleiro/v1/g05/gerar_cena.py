"""Cena: cavaleiro sentado escorado numa arvore, campo florido, caminho ate a vila e castelo na colina.
Gera cena.png (nativa, indexada), cena_x4.png, painel.png e checks.json.
Uso: python -I gerar_cena.py
"""
import json
import os
import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 240, 160
rng = np.random.default_rng(5)

# ---------------- paleta mestre ----------------
PAL = []
IDX = {}


def c(name, hexv):
    IDX[name] = len(PAL)
    PAL.append((name, tuple(int(hexv[i:i + 2], 16) for i in (1, 3, 5))))


# contorno geral (azul-noite, nao preto)
c("outline", "#1c1a2b")
# ceu (claro no horizonte, mais fundo em cima)
c("sky0", "#5b8fd1"); c("sky1", "#77a8e0"); c("sky2", "#98c2ec"); c("sky3", "#bcdaf2")
c("cloud_hi", "#f4f7fb"); c("cloud_sh", "#c9d6e8")
# planos distantes (frios, dessaturados)
c("farhill", "#8fb2b4"); c("hill_hi", "#93b88f"); c("hill", "#76a07a"); c("hill_sh", "#5c8468")
c("stone_hi", "#c3c6cf"); c("stone", "#9a9eab"); c("stone_sh", "#6f7385"); c("slate", "#55607a")
c("banner", "#b8434a")
c("wall_hi", "#e6d8b8"); c("wall_sh", "#b9a98f"); c("roof", "#b0614a"); c("roof_sh", "#874838")
c("window", "#3b3a4e")
# caminho
c("path_hi", "#e3cc96"); c("path", "#c7a96f"); c("path_sh", "#9b7f50")
# grama esmeralda (rampa)
c("grass_far", "#4fb07e"); c("em_hi", "#5fd18f"); c("em", "#2fa866"); c("em_sh", "#1f7f52"); c("em_dk", "#145c40")
# arvore
c("bark_hi", "#9a7452"); c("bark", "#74533a"); c("bark_sh", "#523927"); c("bark_dk", "#38261d")
c("leaf_hi", "#8cc152"); c("leaf", "#5e9a3c"); c("leaf_sh", "#3f7432"); c("leaf_dk", "#2a5229")
# armadura (aco, hue-shift azulado na sombra)
c("steel_hl", "#f2f5fa"); c("steel_hi", "#c4ccd8"); c("steel", "#8f9aae"); c("steel_sh", "#5f6880"); c("steel_dk", "#3d4359")
# pele, cabelo
c("skin_hi", "#f0c39c"); c("skin", "#d39a72"); c("skin_sh", "#a86c50")
c("hair", "#5a3a26"); c("hair_sh", "#3a2519")
# tabardo carmesim + ouro + couro
c("cloth_hi", "#d8454c"); c("cloth", "#b02c3c"); c("cloth_sh", "#741d30")
c("gold_hi", "#f3d36b"); c("gold", "#c79a3a")
c("leather", "#7a4a2e")
# flores
c("fl_red", "#e8414f"); c("fl_yel", "#f6d743"); c("fl_wht", "#f7f3ea"); c("fl_vio", "#9a6ad8")
c("fl_pink", "#f08cc0"); c("fl_org", "#f39a3a"); c("fl_blue", "#5aa7f0")

P = IDX
C = np.full((H, W), P["sky0"], np.uint8)
yy, xx = np.mgrid[0:H, 0:W]


def poly(points):
    im = Image.new("L", (W, H), 0)
    ImageDraw.Draw(im).polygon(points, fill=1)
    return np.array(im, bool)


def ellipse(cx, cy, rx, ry):
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0


def capsule(p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    L2 = dx * dx + dy * dy or 1
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / L2, 0, 1)
    px, py = x0 + t * dx, y0 + t * dy
    return (xx - px) ** 2 + (yy - py) ** 2 <= r * r


def shift(m, dx, dy):
    """valor de m em (x+dx, y+dy); fora da tela = False"""
    out = np.zeros_like(m)
    ys = slice(max(0, -dy), H - max(0, dy))
    yd = slice(max(0, dy), H - max(0, -dy) if dy < 0 else H)
    xs = slice(max(0, -dx), W - max(0, dx))
    xd = slice(max(0, dx), W - max(0, -dx) if dx < 0 else W)
    out[ys, xs] = m[yd, xd]
    return out


def shade(mask, ramp, sw=None, hl=True):
    """luz no alto a esquerda: rim claro no lado da luz, massa de sombra no lado oposto.
    ramp = (hi, base, sh[, dk])"""
    if sw is None:
        w = mask.sum(1).max() if mask.any() else 1
        sw = max(1, int(round(0.25 * w)))
    hi, base, sh = ramp[0], ramp[1], ramp[2]
    reg = np.full(mask.shape, P[base], np.uint8)
    sh_m = np.zeros_like(mask)
    for s in range(1, sw + 1):
        sh_m |= ~shift(mask, s, s) & ~shift(mask, s, 0) | ~shift(mask, s, s)
    sh_m &= mask
    reg[sh_m] = P[sh]
    if hl:
        hi_m = mask & (~shift(mask, -1, -1) | ~shift(mask, 0, -1)) & ~sh_m
        reg[hi_m] = P[hi]
    C[mask] = reg[mask]
    return mask


# ---------------- ceu ----------------
bands = [(0, "sky0"), (18, "sky1"), (38, "sky2"), (56, "sky3")]
for i, (y0, name) in enumerate(bands):
    C[y0:, :] = P[name]
    if i > 0:  # transicao com xadrez 2 linhas
        prev = P[bands[i - 1][1]]
        for y in (y0, y0 + 1):
            row = C[y]
            sel = ((np.arange(W) + y) % 2 == 0) if y == y0 else ((np.arange(W) + y) % 4 == 0)
            row[sel] = prev


def cloud(cx, cy, s):
    m = ellipse(cx, cy, 9 * s, 3.5 * s) | ellipse(cx - 6 * s, cy + 1, 6 * s, 2.6 * s) | ellipse(cx + 3 * s, cy - 2.5 * s, 5 * s, 3.5 * s)
    m &= yy <= cy + 2.5 * s
    C[m] = P["cloud_hi"]
    bot = m & (yy >= cy + 0.6 * s)
    C[bot] = P["cloud_sh"]
    C[m & ~shift(m, 1, 0) & (yy > cy - 1)] = P["cloud_sh"]


cloud(118, 14, 1.0)
cloud(214, 9, 0.8)
cloud(92, 32, 0.6)

# ---------------- colinas distantes ----------------
far = yy >= (66 + 3 * np.sin(xx / 17.0) + 2 * np.sin(xx / 7.0 + 1))
C[far] = P["farhill"]

# colina principal (direita) com castelo no topo
hx = 178
top = 40 + ((xx - hx) / 58.0) ** 2 * 34 + 1.2 * np.sin(xx / 5.0)
hill = (yy >= top) & (xx > 92)
C[hill] = P["hill"]
# lado iluminado (esquerda) e lado de sombra (direita)
C[hill & (xx < hx - 12) & (yy < top + 3)] = P["hill_hi"]
C[hill & (xx > hx + 14) & (yy < top + 10)] = P["hill_sh"]
C[hill & (xx > hx + 30)] = P["hill_sh"]
# cercas vivas / campos em degraus (linhas tracejadas)
for k, yl in enumerate([54, 61, 68]):
    for x in range(96, 240):
        y = int(yl + 3 * np.sin((x + 20 * k) / 19.0))
        if 0 <= y < H and hill[y, x] and (x // 3 + k) % 4 != 0:
            C[y, x] = P["hill_sh"]
# arvorezinhas na encosta
for (tx, ty) in [(132, 62), (136, 63), (205, 58), (210, 60), (222, 63), (146, 55), (196, 50)]:
    if hill[ty, tx]:
        C[ty - 1:ty + 1, tx - 1:tx + 1] = P["hill_sh"]
        C[ty - 1, tx - 1] = P["hill"]

# ---------------- castelo ----------------
def block(x0, y0, x1, y1, crenel=True):
    C[y0:y1, x0:x1] = P["stone"]
    C[y0:y1, x0] = P["stone_hi"]
    C[y0:y1, x1 - 2:x1] = P["stone_sh"]
    if crenel:
        for x in range(x0, x1):
            if (x - x0) % 3 == 2:
                C[y0 - 1, x] = C[y0 - 1, x]  # vao
            else:
                C[y0 - 2:y0, x] = P["stone_sh"] if x >= x1 - 2 else (P["stone_hi"] if x == x0 else P["stone"])


# muralha
block(152, 34, 206, 46)
C[45:47, 152:206] = P["stone_sh"]
# torres laterais
block(148, 26, 156, 47)
block(202, 26, 210, 47)
# torre de menagem com telhado conico
block(171, 16, 185, 36, crenel=False)
roof = poly([(169, 16), (187, 16), (178, 5)])
C[roof] = P["slate"]
C[roof & (xx < 176)] = P["stone_sh"]
C[2:5, 178] = P["stone_sh"]
C[2:4, 179:182] = P["banner"]
C[3, 181] = P["banner"]
# torres intermediarias
block(162, 28, 168, 36)
block(188, 28, 194, 36)
# portao e janelas
gate = poly([(175, 46), (175, 40), (178, 38), (181, 40), (181, 46)])
C[gate] = P["window"]
for (wx, wy) in [(151, 31), (205, 31), (151, 38), (205, 38), (176, 22), (180, 22), (165, 31), (191, 31), (176, 28), (180, 28)]:
    C[wy:wy + 2, wx] = P["window"]

# ---------------- vila no pe da colina ----------------
houses = [(118, 80, 8, 5), (128, 78, 9, 6), (139, 81, 7, 5), (150, 79, 9, 5), (161, 82, 8, 5), (172, 80, 7, 5), (110, 83, 7, 4)]
for (hx0, gy, w, h) in sorted(houses, key=lambda t: t[1]):
    wy0 = gy - h
    C[wy0:gy, hx0:hx0 + w] = P["wall_hi"]
    C[wy0:gy, hx0 + w - 2:hx0 + w] = P["wall_sh"]
    r = poly([(hx0 - 1, wy0), (hx0 + w, wy0), (hx0 + w // 2, wy0 - (w // 2 + 1))])
    C[r] = P["roof"]
    C[r & (xx >= hx0 + w // 2 + 1)] = P["roof_sh"]
    C[gy - 2:gy, hx0 + 2] = P["window"]
    if w >= 8:
        C[wy0 + 1, hx0 + 5] = P["window"]
# igreja com torre
C[64:79, 143:147] = P["wall_hi"]
C[64:79, 146] = P["wall_sh"]
sp = poly([(142, 64), (147, 64), (144, 57)])
C[sp] = P["roof"]
C[sp & (xx >= 145)] = P["roof_sh"]
C[67:69, 144] = P["window"]

# ---------------- campo (grama esmeralda) ----------------
meadow_top = 84 + 2 * np.sin(xx / 23.0) + (xx < 110) * ((110 - xx) * 0.08)
meadow = yy >= meadow_top
C[meadow] = P["em"]
C[meadow & (yy < meadow_top + 4)] = P["grass_far"]
# faixas de profundidade
C[meadow & (yy >= 128)] = P["em"]
# tufos: textura cujo tamanho cresce com a proximidade
for _ in range(900):
    x = int(rng.integers(0, W)); y = int(rng.integers(86, H))
    if not meadow[y, x]:
        continue
    near = (y - 86) / (H - 86)
    blade = 1 + int(near * 3)
    tone = P["em_hi"] if rng.random() < 0.45 else P["em_sh"]
    for k in range(blade):
        if y - k >= 0 and meadow[y - k, x]:
            C[y - k, x] = tone

# ---------------- caminho ----------------
pm = np.zeros((H, W), bool)
for y in range(86, H):
    t = (y - 86) / (H - 86)
    cx = 150 - 28 * t + 14 * np.sin(t * 3.4)
    half = 1 + t * t * 16
    x0, x1 = int(round(cx - half)), int(round(cx + half))
    pm[y, max(0, x0):min(W, x1 + 1)] = True
# o caminho entra na vila: trecho estreito ate o portao da vila
for y in range(82, 86):
    pm[y, 149:152] = True
C[pm] = P["path"]
C[pm & ~shift(pm, 1, 0)] = P["path_sh"]
C[pm & ~shift(pm, 0, 1) & ~shift(pm, 1, 0)] = P["path_sh"]
C[pm & ~shift(pm, -1, 0)] = P["path_hi"]
for _ in range(120):  # pedrinhas
    x = int(rng.integers(90, W)); y = int(rng.integers(100, H))
    if pm[y, x] and pm[y, x - 1] and pm[y, x + 1]:
        C[y, x] = P["path_sh"] if rng.random() < 0.5 else P["path_hi"]

# ---------------- arvore (segundo plano) ----------------
# sombra da copa no chao
gsh = ellipse(48, 121, 46, 6) & meadow
C[gsh & np.isin(C, [P["em"], P["em_hi"], P["grass_far"]])] = P["em_sh"]
C[gsh & (C == P["em_sh"]) & ellipse(48, 121, 30, 3.5)] = P["em_dk"]

trunk = poly([(27, 30), (43, 30), (44, 60), (46, 100), (51, 121), (40, 119), (34, 122), (17, 121), (25, 100), (27, 60)])
shade(trunk, ("bark_hi", "bark", "bark_sh"), sw=5)
# veios da casca (deslocam para o tom distinto vizinho)
for _ in range(55):
    x = int(rng.integers(20, 48)); y0 = int(rng.integers(32, 116)); ln = int(rng.integers(3, 11))
    for y in range(y0, min(y0 + ln, 120)):
        xx_ = x + (y - y0) // 7
        if trunk[y, xx_] and trunk[y, xx_ - 1] and trunk[y, xx_ + 1]:
            C[y, xx_] = P["bark_dk"] if C[y, xx_] == P["bark_sh"] else P["bark_sh"]
C[trunk & (~shift(trunk, 1, 0) | ~shift(trunk, 0, 1))] = P["bark_dk"]
# raiz da frente
root = capsule((44, 118), (52, 121), 1.5)
shade(root, ("bark_hi", "bark", "bark_sh"), sw=1)

# espada encostada no tronco (lado esquerdo)
for i, y in enumerate(range(97, 122)):
    x = 14 + (122 - y) // 6
    C[y, x] = P["steel_hi"] if y < 100 else P["steel_hi"]
    C[y, x + 1] = P["steel_sh"]
gx = 14 + (122 - 97) // 6
C[96, gx - 2:gx + 4] = P["gold"]; C[96, gx - 2] = P["gold_hi"]
C[92:96, gx] = P["leather"]; C[92:96, gx + 1] = P["leather"]
C[91, gx:gx + 2] = P["gold_hi"]

# ---------------- cavaleiro ----------------
BG = C.copy()
# cabeca 8 px (topo y=84, queixo y=92); fossa do pescoco y=95 (~1,4 cab.); base da pelve y=116 (4 cab.)
K = np.zeros((H, W), bool)
mat = {}


def part(m, ramp, sw=None):
    global K
    shade(m, ramp, sw)
    K |= m
    return m


steel = ("steel_hi", "steel", "steel_sh")
steel_far = ("steel", "steel_sh", "steel_dk")
cloth = ("cloth_hi", "cloth", "cloth_sh")

# perna de tras (estendida) - um degrau mais escura
part(capsule((55, 115), (70, 115), 2.6), steel_far, 2)
part(capsule((70, 115), (83, 116), 2.1), steel_far, 2)
boot_far = poly([(82, 113), (86, 112), (89, 116), (89, 118), (82, 118)])
part(boot_far, steel_far, 1)

# tronco: couraca + tabardo
torso = poly([(46, 95), (53, 95), (56, 99), (56, 105), (55, 110), (57, 116), (47, 117), (46, 108), (45, 100)])
part(torso, steel, 3)
tab = torso & (yy >= 102)
shade(tab, cloth, 3)
C[torso & (yy == 108)] = P["leather"]
C[108, 52] = P["gold_hi"]
# aba do tabardo caindo sobre a coxa
flap = poly([(48, 110), (57, 111), (60, 117), (50, 118)])
part(flap, cloth, 2)
C[flap & (yy == 117)] = P["gold"]
# gorjal / pescoco
neck = poly([(47, 92), (51, 92), (52, 95), (47, 96)])
part(neck, steel, 1)

# perna da frente (joelho levantado)
thigh = part(capsule((53, 113), (64, 104), 3.0), steel, 2)
shin = part(capsule((65, 104), (70, 114), 2.5), steel, 2)
knee = part(ellipse(65, 103, 2.6, 2.4), steel, 1)
C[102, 64] = P["steel_hl"]
boot = poly([(67, 113), (72, 113), (77, 116), (77, 118), (67, 118)])
part(boot, steel, 1)

# cabeca (sem elmo, de perfil olhando para a direita)
head = ellipse(50.5, 88, 3.6, 4.2) | ellipse(52.5, 89.5, 2.2, 2.8)
head &= (yy >= 84) & (yy <= 92)
part(head, ("skin_hi", "skin", "skin_sh"), 1)
hair = head & ((xx <= 48) | (yy <= 85) | ((xx <= 49) & (yy <= 88)))
C[hair] = P["hair"]
C[hair & ((xx <= 47) | (yy >= 90))] = P["hair_sh"]
C[86, 51:54] = P["hair"]          # franja
C[88, 53] = P["outline"]           # olho
C[87, 53] = P["hair_sh"]           # sobrancelha
C[90, 55] = P["skin"]; K[90, 55] = True  # nariz
C[91, 54] = P["skin_sh"]           # boca
C[89, 50] = P["skin_sh"]           # orelha

# braco da frente apoiado no joelho
pauld = part(ellipse(50, 97.5, 4.2, 3.2), steel, 2)
C[96, 48] = P["steel_hl"]
part(capsule((51, 99), (55, 106), 2.0), steel, 1)
part(ellipse(55.5, 106, 2.0, 1.8), steel, 1)
part(capsule((56, 105), (62, 101), 1.8), steel, 1)
glove = part(ellipse(64, 100.5, 2.2, 2.0), ("steel_hi", "steel_sh", "steel_dk"), 1)

# vao fechado entre braco, coxa e tronco: ve-se o tabardo na sombra
from scipy import ndimage as _nd
gap = _nd.binary_fill_holes(K) & ~K
C[gap] = P["cloth_sh"]
K |= gap
# limpeza de doubles: remove o pixel-cotovelo saliente em degraus em L da borda
for _ in range(3):
    edge0 = K & ~_nd.binary_erosion(K)
    nb = _nd.convolve(K.astype(int), np.ones((3, 3), int), mode="constant") - K
    rem = np.zeros_like(K)
    for y, x in zip(*np.nonzero(edge0)):
        if y + 1 < H and x + 1 < W:
            for (ey, ex) in [(y, x), (y, x + 1), (y + 1, x), (y + 1, x + 1)]:
                blk = edge0[y:y + 2, x:x + 2]
                if blk.sum() == 3 and edge0[ey, ex] and nb[ey, ex] <= 3:
                    rem[ey, ex] = True
    if not rem.any():
        break
    K &= ~rem
    C[rem] = BG[rem]
# contorno seletivo: borda voltada para a luz = tom mais escuro do proprio material; sombra/baixo = outline
darkest = {}
for ramp_names, dk in [(("steel_hl", "steel_hi", "steel", "steel_sh"), "steel_dk"),
                       (("cloth_hi", "cloth", "cloth_sh", "gold", "gold_hi", "leather"), "cloth_sh"),
                       (("skin_hi", "skin", "skin_sh"), "skin_sh"),
                       (("hair", "hair_sh"), "hair_sh")]:
    for n in ramp_names:
        darkest[P[n]] = P[dk]
darkest[P["steel_dk"]] = P["steel_dk"]
border_lit = K & (~shift(K, -1, 0) | ~shift(K, 0, -1))
border_dark = K & (~shift(K, 1, 0) | ~shift(K, 0, 1))
for y, x in zip(*np.nonzero(border_lit & ~border_dark)):
    C[y, x] = darkest.get(int(C[y, x]), C[y, x])
C[border_dark] = P["outline"]
# junta interna entre perna da frente e tronco/aba (contraste entre pecas do mesmo material)
C[(thigh | shin) & shift(flap, 1, 0) & ~flap] = P["steel_sh"]

# elmo no chao, ao lado
helm = (ellipse(96, 114, 4.0, 4.0) & (yy <= 117)) | poly([(92, 115), (100, 115), (100, 118), (92, 118)])
shade(helm, steel, 2)
C[113, 97:101] = P["outline"]  # viseira
C[111, 94] = P["steel_hl"]
C[helm & ~shift(helm, 1, 0) | helm & ~shift(helm, 0, 1)] = P["outline"]
plume = capsule((93, 109), (89, 106), 1.2)
C[plume] = P["cloth"]
C[plume & (yy <= 107)] = P["cloth_hi"]
HELM = helm | plume

# ---------------- copa da arvore ----------------
blobs = [(35, 4, 22), (12, 14, 16), (60, 10, 18), (78, 24, 12), (22, 34, 16), (48, 34, 17), (68, 40, 11), (4, 38, 11), (36, 50, 10), (56, 52, 8)]
canopy = np.zeros((H, W), bool)
for (bx, by, r) in sorted(blobs, key=lambda b: b[1]):
    m = ellipse(bx, by, r, r * 0.85)
    canopy |= m
    shade(m, ("leaf_hi", "leaf", "leaf_sh"), sw=max(2, r // 3))
    C[m & ~shift(m, 1, 1) & ~shift(m, 0, 1)] = P["leaf_dk"]
# folhagem: pontos que deslocam para o tom distinto vizinho
nxt = {P["leaf_hi"]: P["leaf"], P["leaf"]: P["leaf_sh"], P["leaf_sh"]: P["leaf_dk"], P["leaf_dk"]: P["leaf_sh"]}
up = {P["leaf"]: P["leaf_hi"], P["leaf_sh"]: P["leaf"]}
ys, xs = np.nonzero(canopy)
for i in rng.choice(len(ys), size=len(ys) // 7, replace=False):
    y, x = ys[i], xs[i]
    v = int(C[y, x])
    if (x + 2 * y) % 2 == 0 and v in nxt:
        C[y, x] = nxt[v]
    elif v in up and (x < 40):
        C[y, x] = up[v]
# folhas soltas na borda inferior
for (lx, ly) in [(14, 50), (62, 61), (80, 36), (3, 49), (45, 60)]:
    C[ly, lx] = P["leaf_sh"]; C[ly, lx + 1] = P["leaf"]

# ---------------- primeiro plano: campo florido ----------------
fg_top = 134 + 3 * np.sin(xx / 11.0)
fg = yy >= fg_top
C[fg] = P["em"]
C[fg & (yy < fg_top + 2)] = P["em_hi"]
# laminas altas de grama
for x in range(0, W):
    for _ in range(2):
        y = int(rng.integers(int(fg_top[0, x]) + 1, H))
        hgt = int(rng.integers(3, 7))
        lean = 1 if rng.random() < 0.5 else -1
        for k in range(hgt):
            xk = x + (lean if k >= hgt - 1 else 0)
            if 0 <= xk < W and y - k >= 0:
                C[y - k, xk] = P["em_hi"] if k >= hgt - 2 else P["em_sh"]
# sombra na base
for y in range(H - 6, H):
    sel = (np.arange(W) + y) % 2 == 0 if y < H - 3 else np.ones(W, bool)
    row = C[y]
    row[sel & np.isin(row, [P["em"], P["em_hi"]])] = P["em_sh"]

flowers = ["fl_red", "fl_yel", "fl_wht", "fl_vio", "fl_pink", "fl_org", "fl_blue"]
centers = {"fl_red": "fl_yel", "fl_yel": "fl_org", "fl_wht": "fl_yel", "fl_vio": "fl_yel", "fl_pink": "fl_wht", "fl_org": "fl_red", "fl_blue": "fl_wht"}


def flower(x, y, col, big):
    if big:  # cruz 3x3 com miolo + caule
        C[y + 2:y + 4, x] = P["em_dk"]
        for dx, dy in [(0, -1), (-1, 0), (1, 0), (0, 1)]:
            if 0 <= x + dx < W and 0 <= y + dy < H:
                C[y + dy, x + dx] = P[col]
        C[y, x] = P[centers[col]]
    else:
        C[y, x] = P[col]
        if y + 1 < H:
            C[y + 1, x] = P["em_dk"]


placed = []
for _ in range(400):
    x = int(rng.integers(2, W - 2)); y = int(rng.integers(int(fg_top[0, x]) + 2, H - 3))
    if any(abs(x - px) < 4 and abs(y - py) < 4 for px, py in placed):
        continue
    placed.append((x, y))
    flower(x, y, flowers[int(rng.integers(0, len(flowers)))], big=y > 142)
# flores pequenas espalhadas no campo do meio
for _ in range(140):
    x = int(rng.integers(0, W)); y = int(rng.integers(100, 134))
    if meadow[y, x] and not pm[y, x] and not K[y, x] and not trunk[y, x] and not HELM[y, x] and not gsh[y, x]:
        C[y, x] = P[flowers[int(rng.integers(0, len(flowers)))]]

# ---------------- saida ----------------
pal_flat = [v for _, rgb in PAL for v in rgb]
img = Image.fromarray(C, "P")
img.putpalette(pal_flat + [0] * (768 - len(pal_flat)))
img.save(os.path.join(OUT, "cena.png"))
img.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, "cena_x4.png"))
rgb = np.array([PAL[i][1] for i in range(len(PAL))], np.uint8)[C]

# ---------------- checks ----------------
from scipy import ndimage

lum = lambda t: 0.299 * t[0] + 0.587 * t[1] + 0.114 * t[2]
res = {}
# paleta / transparencia (a partir do PNG salvo)
chk = Image.open(os.path.join(OUT, "cena.png"))
arr = np.array(chk.convert("RGBA"))
res["modo_png"] = chk.mode
res["semitransparentes"] = int(((arr[..., 3] > 0) & (arr[..., 3] < 255)).sum())
pal_set = {rgb_ for _, rgb_ in PAL}
used = {tuple(p) for p in arr[..., :3].reshape(-1, 3)}
res["cores_usadas"] = len(used)
res["cores_paleta"] = len(PAL)
res["cores_fora_da_paleta"] = len(used - pal_set)
# silhueta do cavaleiro: buracos
filled = ndimage.binary_fill_holes(K)
res["buracos_silhueta_cavaleiro"] = int((filled & ~K).sum())
# cantos em L na borda da silhueta
edge = K & ~ndimage.binary_erosion(K)
Lc = 0
for y, x in zip(*np.nonzero(edge)):
    for dy, dx in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
        if 0 <= y + dy < H and 0 <= x + dx < W and edge[y + dy, x] and edge[y, x + dx] and not edge[y + dy, x + dx]:
            pass
    # double: pixel de borda com vizinhos de borda horizontal e vertical formando L 2x2
    if y + 1 < H and x + 1 < W:
        blk = edge[y:y + 2, x:x + 2]
        if blk.sum() == 3:
            Lc += 1
res["cantos_L_borda"] = Lc
res["pixels_borda"] = int(edge.sum())
res["taxa_cantos_L_%"] = round(100 * Lc / max(1, edge.sum()), 2)
# valor entre materiais adjacentes (luminancia das bases)
pairs = [("steel", "em"), ("steel", "bark"), ("steel", "cloth"), ("skin", "steel"), ("skin", "hair"), ("steel", "em_sh"),
         ("bark", "em_sh"), ("leaf", "sky2"), ("stone", "hill"), ("path", "em"), ("cloth", "em_sh"), ("wall_hi", "hill")]
res["dif_luminancia_bases"] = {f"{a}/{b}": round(abs(lum(PAL[P[a]][1]) - lum(PAL[P[b]][1])), 1) for a, b in pairs}
# degraus de rampa (tons usados)
ramps = {"aco": ["steel_hl", "steel_hi", "steel", "steel_sh", "steel_dk"], "esmeralda": ["em_hi", "em", "em_sh", "em_dk"],
         "casca": ["bark_hi", "bark", "bark_sh", "bark_dk"], "folha": ["leaf_hi", "leaf", "leaf_sh", "leaf_dk"],
         "tabardo": ["cloth_hi", "cloth", "cloth_sh"], "pele": ["skin_hi", "skin", "skin_sh"]}
res["menor_degrau_rampa"] = {k: round(min(abs(lum(PAL[P[a]][1]) - lum(PAL[P[b]][1])) for a, b in zip(v, v[1:])), 1) for k, v in ramps.items()}
# anatomia (medida no codigo)
ky = np.nonzero(K.any(1))[0]
res["cavaleiro_bbox"] = [int(np.nonzero(K.any(0))[0].min()), int(ky.min()), int(np.nonzero(K.any(0))[0].max()), int(ky.max())]
res["anatomia"] = {"cabeca_px": 92 - 84 + 1, "topo_cabeca": 84, "olhos": 88, "fossa_pescoco": 95, "base_pelve": 116,
                   "cabecas_topo_pelve": round((116 - 84) / 8, 2), "coxa_px": round(float(np.hypot(64 - 53, 104 - 113)), 1),
                   "canela_px": round(float(np.hypot(70 - 65, 114 - 104)), 1)}
with open(os.path.join(OUT, "checks.json"), "w") as f:
    json.dump(res, f, indent=1, ensure_ascii=False)

# painel cor / silhueta preta / cinza (recorte do cavaleiro e cena inteira em cinza)
x0, y0, x1, y1 = 10, 80, 104, 124
crop = rgb[y0:y1, x0:x1]
sil = np.where(K[y0:y1, x0:x1, None], 0, 255).astype(np.uint8).repeat(3, 2)
gray = (lum(crop.transpose(2, 0, 1).astype(float))).clip(0, 255).astype(np.uint8)
gray = np.stack([gray] * 3, 2)
panel = np.concatenate([crop, np.full((crop.shape[0], 2, 3), 255, np.uint8), sil, np.full((crop.shape[0], 2, 3), 255, np.uint8), gray], 1)
Image.fromarray(panel).resize((panel.shape[1] * 6, panel.shape[0] * 6), Image.NEAREST).save(os.path.join(OUT, "painel_cavaleiro_x6.png"))
g = lum(rgb.transpose(2, 0, 1).astype(float)).clip(0, 255).astype(np.uint8)
Image.fromarray(g).resize((W * 3, H * 3), Image.NEAREST).save(os.path.join(OUT, "cena_cinza_x3.png"))
print(json.dumps(res, indent=1, ensure_ascii=False))
