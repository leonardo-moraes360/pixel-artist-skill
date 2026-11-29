"""Cena: cavaleiro sentado escorado numa arvore, campo florido, caminho ate a vila e castelo na colina.

Gera cena.png (nativa), cena_x4.png, painel_x4.png (cor | silhueta | cinza do cavaleiro)
e checks.json com os checks automaticos da skill pixel-artist.
Uso: python -I gerar_cena.py
"""
import json
import os

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 256, 160
rng = np.random.default_rng(7)

# ---------------------------------------------------------------- paleta mestre
PAL = {
    # ceu e nuvens
    "sky0": "#3f73b8", "sky1": "#5f93d2", "sky2": "#93bde6", "cloud": "#eaf1f8", "cloudsh": "#bfd1e6",
    # colinas distantes (frias, pouco saturadas)
    "hfar": "#8db4b0", "hill0": "#7fa892", "hill1": "#62907d", "hill2": "#4a7468",
    # castelo
    "cst0": "#c3c6d0", "cst1": "#9a9fb0", "cst2": "#71768c", "cst3": "#4a4d63", "croof": "#6c5470",
    # vila
    "wall0": "#e0d2b2", "wall1": "#b3a68e", "roof0": "#a8523e", "roof1": "#7f3f37",
    # caminho
    "path0": "#dcc391", "path1": "#bb9b6c", "path2": "#8c6e4e",
    # grama esmeralda
    "gfar": "#52a37e", "g0": "#7ee3a2", "g1": "#38c172", "g2": "#1f9a5a", "g3": "#127048", "g4": "#0b4a36",
    # arvore
    "bark0": "#9c6c45", "bark1": "#644330", "bark2": "#452d22",
    "leaf0": "#b3d662", "leaf1": "#76b043", "leaf2": "#4a8230", "leaf3": "#2d5628",
    # armadura (aco)
    "st0": "#f4f6fa", "st1": "#c6cdd9", "st2": "#919bad", "st3": "#5e667a", "st4": "#373c4e",
    # tabardo vermelho
    "red0": "#e25b4c", "red1": "#b2363b", "red2": "#76223a",
    # pele, couro
    "skin0": "#f0c29b", "skin1": "#c98b69", "lea0": "#8b5b3b", "lea1": "#5c392a",
    # flores
    "fred": "#ec4a5c", "fyel": "#f7d84b", "fwht": "#f5f2e4", "fpur": "#9b5bd2",
    "fpnk": "#f28cc2", "forg": "#f39b3b", "fblu": "#5a8cea",
    # contorno
    "out": "#241c2c",
}
NAMES = list(PAL)
IDX = {n: i for i, n in enumerate(NAMES)}
RGB = np.array([[int(PAL[n][i:i + 2], 16) for i in (1, 3, 5)] for n in NAMES], dtype=np.uint8)

img = np.zeros((H, W), dtype=np.int16)
yy, xx = np.mgrid[0:H, 0:W]


def put(mask, name):
    img[mask] = IDX[name]


def poly(pts):
    m = Image.new("1", (W, H), 0)
    ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=1)
    return np.array(m, dtype=bool)


def ell(cx, cy, rx, ry):
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0


def rect(x0, y0, x1, y1):
    return (xx >= x0) & (xx <= x1) & (yy >= y0) & (yy <= y1)


def capsule(p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    return (xx - (x0 + t * dx)) ** 2 + (yy - (y0 + t * dy)) ** 2 <= r * r


def at(mask, dy, dx):
    """at(mask,dy,dx)[y,x] = mask[y+dy, x+dx] (fora da imagem = False)."""
    out = np.zeros_like(mask)
    ys = slice(max(0, -dy), H - max(0, dy))
    yd = slice(max(0, dy), H - max(0, -dy))
    xs = slice(max(0, -dx), W - max(0, dx))
    xd = slice(max(0, dx), W - max(0, -dx))
    out[ys, xs] = mask[yd, xd]
    return out


def shade(mask, ramp, wfrac=0.25, spec=None, wpx=None):
    """Sombreamento direcional, luz alto-esquerda. ramp = [hi, base, sombra, (sombra profunda)].
    Retorna mapa de indices (-1 fora da mascara)."""
    out = np.full((H, W), -1, dtype=np.int16)
    if not mask.any():
        return out
    xs = np.nonzero(mask)[1]
    bw = xs.max() - xs.min() + 1
    out[mask] = IDX[ramp[1]]
    w = wpx if wpx else max(1, int(round(bw * wfrac)))
    sh = mask & (~at(mask, 0, w) | ~at(mask, max(1, w // 2), 0))
    out[sh] = IDX[ramp[2]]
    if bw < 6:  # peca fina: 2 tons
        return out
    hi = mask & (~at(mask, -1, 0) | ~at(mask, 0, -1)) & ~sh
    out[hi] = IDX[ramp[0]]
    if len(ramp) > 3:
        deep = mask & (~at(mask, 0, 1) | ~at(mask, 1, 0)) & sh
        out[deep] = IDX[ramp[3]]
    if spec is not None:
        out[spec[1], spec[0]] = IDX["st0"]
    return out


# ---------------------------------------------------------------- objeto com contorno seletivo
class Obj:
    """Acumula pecas (back-to-front) e aplica contorno interno e externo seletivo."""

    def __init__(self):
        self.mask = np.zeros((H, W), bool)
        self.col = np.full((H, W), -1, np.int16)
        self.dark = np.full((H, W), -1, np.int16)  # tom mais escuro do material por pixel

    def add(self, mask, ramp, wfrac=0.25, spec=None, contour=True, wpx=None):
        sh = shade(mask, ramp, wfrac, spec, wpx)
        if contour:
            # borda da peca que toca peca ja desenhada: contorno interno no tom escuro da propria rampa
            edge = mask & (~at(mask, -1, 0) | ~at(mask, 1, 0) | ~at(mask, 0, -1) | ~at(mask, 0, 1))
            touch = edge & (at(self.mask & ~mask, -1, 0) | at(self.mask & ~mask, 1, 0)
                            | at(self.mask & ~mask, 0, -1) | at(self.mask & ~mask, 0, 1))
            sh[touch] = IDX[ramp[-1]]
        self.col[mask] = sh[mask]
        self.dark[mask] = IDX[ramp[-1]]
        self.mask |= mask

    def outline(self):
        ring = ndi.binary_dilation(self.mask, structure=ndi.generate_binary_structure(2, 1)) & ~self.mask
        lit = ring & (at(self.mask, 1, 0) | at(self.mask, 0, 1))  # objeto abaixo/direita -> borda do lado da luz
        lit &= ~(at(self.mask, -1, 0) | at(self.mask, 0, -1))
        ring_col = np.full((H, W), IDX["out"], np.int16)
        # tom escuro do material vizinho (abaixo ou a direita)
        dn, rt = at(self.dark, 1, 0), at(self.dark, 0, 1)
        nb = np.where(dn >= 0, dn, rt)
        ring_col[lit & (nb >= 0)] = nb[lit & (nb >= 0)]
        return ring, ring_col

    def paint(self, outline=True):
        img[self.mask] = self.col[self.mask]
        if outline:
            ring, rc = self.outline()
            img[ring] = rc[ring]
            return ring
        return None


# ================================================================ 1. ceu
put(yy >= 0, "sky0")
put(yy >= 30, "sky1")
put((yy == 29) & ((xx + yy) % 2 == 0), "sky1")
put((yy == 30) & ((xx + yy) % 2 == 0), "sky0")
put(yy >= 58, "sky2")
put((yy == 57) & ((xx + yy) % 2 == 0), "sky2")
put((yy == 58) & ((xx + yy) % 2 == 0), "sky1")


def cloud(cx, cy, s):
    m = ell(cx, cy, 9 * s, 3.2 * s) | ell(cx - 6 * s, cy + 1, 6 * s, 2.5 * s) | ell(cx + 4 * s, cy - 2 * s, 5 * s, 3 * s)
    put(m, "cloud")
    put(m & (yy >= cy + 1.2 * s), "cloudsh")


cloud(118, 16, 1.2)
cloud(228, 30, 1.0)
cloud(150, 50, 0.7)

# ================================================================ 2. colinas distantes e colina do castelo
far = yy >= (86 + 3 * np.sin(xx / 17.0) + 2 * np.sin(xx / 7.0 + 1))
put(far, "hfar")

hill_top = 100 - 58 * np.exp(-((xx - 186) / 42.0) ** 2)
hill_top = np.where(np.abs(xx - 186) < 22, np.maximum(hill_top, 44), hill_top)  # plato do castelo
hill = yy >= hill_top
put(hill, "hill1")
# luz da esquerda: encosta esquerda mais clara, direita mais escura
slope = np.gradient(hill_top, axis=1)
put(hill & (slope < -0.35) & (yy < hill_top + 4), "hill0")
put(hill & (slope > 0.35), "hill2")
put(hill & (slope > 0.15) & (slope <= 0.35) & ((xx + yy) % 2 == 0), "hill2")
# textura de moitas na colina
for _ in range(70):
    x = int(rng.integers(112, 255)); y = int(hill_top[0, x] + rng.integers(3, 40))
    if y < 100 and hill[y, x]:
        img[y, x] = IDX["hill2"]
        if x + 1 < W:
            img[y, x + 1] = IDX["hill2"]
        if y - 1 >= 0 and hill[y - 1, x]:
            img[y - 1, x] = IDX["hill0"]

# estrada em zigue-zague subindo ate o portao
road = np.zeros((H, W), bool)
for (a, b) in [((160, 99), (198, 78)), ((198, 78), (172, 60)), ((172, 60), (186, 46))]:
    road |= capsule(a, b, 0.6)
road &= hill
put(road, "path1")

# ================================================================ 3. castelo
cst = np.zeros((H, W), bool)


def block(x0, y0, x1, y1, crenel=True):
    """Bloco de pedra com ameias; face esquerda clara, direita escura."""
    global cst
    m = rect(x0, y0, x1, y1)
    if crenel:
        m |= rect(x0, y0 - 2, x1, y0 - 1) & ((xx - x0) % 2 == 0)
    put(m, "cst1")
    put(m & (xx == x0), "cst0")
    put(m & (xx >= x1 - max(0, (x1 - x0) // 4)), "cst2")
    cst |= m
    return m


block(163, 38, 209, 47)            # muralha
block(158, 27, 166, 47)            # torre esquerda
block(206, 27, 214, 47)            # torre direita
block(177, 22, 193, 47)            # torre de menagem
block(194, 15, 199, 38, crenel=False)  # torre alta
roof = poly([(193, 15), (196.5, 6), (200, 15)])
put(roof, "croof")
put(roof & (xx >= 197), "cst3")
cst |= roof
# janelas, seteiras e portao
for x, y in [(161, 31), (209, 31), (181, 26), (185, 26), (189, 26), (196, 19), (196, 26), (170, 41), (202, 41)]:
    put(rect(x, y, x, y + 1), "cst3")
put(rect(184, 41, 187, 47), "cst3")
put(rect(185, 40, 186, 40), "cst3")
# bandeira
put(rect(185, 13, 185, 19), "cst3")
put(rect(186, 13, 189, 15), "red1")
put(rect(186, 13, 189, 13), "red0")
# contorno do castelo (escuro frio, nao preto)
ring = ndi.binary_dilation(cst, ndi.generate_binary_structure(2, 1)) & ~cst & (yy < 47)
put(ring & ~at(cst, 1, 0) | ring & at(cst, 0, -1), "cst3")

# ================================================================ 4. vila ao pe da colina
village_y = 100
houses = [(126, 5, 4), (134, 6, 5), (143, 5, 4), (158, 7, 5), (167, 5, 4), (176, 6, 4), (185, 5, 5), (194, 6, 4), (203, 5, 4)]
for i, (x0, w, h) in enumerate(houses):
    base = village_y - (i % 2)
    wall = rect(x0, base - h, x0 + w - 1, base)
    put(wall, "wall0")
    put(wall & (xx >= x0 + w - 2), "wall1")
    rh = (w + 1) // 2
    rf = poly([(x0 - 1, base - h), (x0 + w / 2 - 0.5, base - h - rh - 0.5), (x0 + w, base - h)])
    put(rf, "roof0")
    put(rf & (xx >= x0 + w // 2), "roof1")
    put(rect(x0 + 1, base - h + 2, x0 + 1, base - h + 2), "roof1")  # janela
# igreja
put(rect(150, 88, 153, 100), "wall0")
put(rect(153, 88, 153, 100), "wall1")
sp = poly([(149.5, 88), (151.5, 81), (154, 88)])
put(sp, "roof0"); put(sp & (xx >= 152), "roof1")
put(rect(151, 91, 151, 92), "roof1")
# arvores da vila
for x in [131, 148, 163, 182, 199, 210]:
    m = ell(x, 96, 2, 2.4)
    put(m, "leaf2"); put(m & (xx > x), "leaf3")

# ================================================================ 5. campo (plano medio) e caminho
meadow = yy >= 100
put(meadow, "gfar")
put(meadow & (yy >= 106) & ((xx + yy) % 2 == 0), "g2")
put(meadow & (yy >= 108), "g2")
put(meadow & (yy >= 114) & ((xx + yy) % 2 == 0), "g1")
put(meadow & (yy >= 116), "g1")

# caminho: largo no primeiro plano, estreitando ate a vila
path = np.zeros((H, W), bool)
for y in range(100, H):
    s = (H - 1 - y) / (H - 1 - 100)        # 0 = base da imagem, 1 = vila
    cx = 166 - 14 * s + 10 * np.sin(s * np.pi * 1.15)
    hw = 22 * (1 - s) ** 1.5 + 1.2
    path[y, int(round(cx - hw)):int(round(cx + hw)) + 1] = True
put(path, "path0")
pe = path & ~(at(path, 0, -1) & at(path, 0, 1))
put(pe, "path2")
put(path & ~pe & (at(~path, 0, -1) | at(~path, 0, -2)) & (yy > 120), "path1")
# pedras/sulcos do caminho (escala com a distancia)
for _ in range(140):
    y = int(rng.integers(104, H)); row = np.nonzero(path[y] & ~pe[y])[0]
    if len(row) < 4:
        continue
    x = int(rng.choice(row))
    put(rect(x, y, x + (1 if y > 130 else 0), y), "path1")
    if y > 138 and x + 1 < W and path[y - 1, x]:
        img[y - 1, x] = IDX["path0"]

# textura de grama: tracos curtos, maiores perto
grass_area = meadow & ~path


def blades(y0, y1, n, hmax, cols):
    for _ in range(n):
        y = int(rng.integers(y0, y1)); x = int(rng.integers(0, W))
        h = int(rng.integers(1, hmax + 1))
        c = cols[int(rng.integers(0, len(cols)))]
        for k in range(h):
            if 0 <= y - k < H and grass_area[y - k, x]:
                img[y - k, x] = IDX[c]


blades(102, 108, 120, 1, ["g2"])
blades(108, 118, 260, 1, ["g1", "g3"])
blades(118, 134, 420, 2, ["g0", "g2", "g3"])

# sombra projetada da arvore/cavaleiro no chao (luz alto-esquerda -> sombra a direita)
shadow = ell(78, 131, 40, 4.5) & grass_area
put(shadow, "g2")
put(ell(72, 131, 26, 2.6) & grass_area, "g3")

# flores do plano medio (pontos)
FL = ["fred", "fyel", "fwht", "fpur", "fpnk", "forg", "fblu"]
for _ in range(260):
    y = int(rng.integers(103, 134)); x = int(rng.integers(0, W))
    if grass_area[y, x] and not shadow[y, x]:
        img[y, x] = IDX[FL[int(rng.integers(0, len(FL)))]]

# ================================================================ 6. arvore (segundo plano, atras do cavaleiro)
tree = Obj()
trunk = poly([(31, 131), (37, 126), (40, 100), (41, 70), (44, 56), (51, 56), (52, 70), (53, 100), (56, 126), (62, 131)])
branch1 = capsule((45, 66), (26, 46), 2.3)
branch2 = capsule((50, 64), (70, 44), 2.3)
tree.add(branch1 | branch2, ["bark0", "bark1", "bark2"], wpx=2, contour=False)
tree.add(trunk, ["bark0", "bark1", "bark2"], wpx=4, contour=False)
# casca: estrias verticais no tom seguinte da rampa
bark = trunk & (yy > 72) & (yy < 126)
for x in range(36, 58, 3):
    for y in range(74, 126):
        if bark[y, x] and ((y // 6 + x) % 4 != 0) and tree.col[y, x] == IDX["bark1"] and bark[y, x - 1] and bark[y, x + 1]:
            tree.col[y, x] = IDX["bark2"]
# raiz e buraco escuro no tronco
tree.col[(ell(46, 92, 1.4, 2.2) & trunk)] = IDX["bark2"]
tree.paint()

# copa: aglomerados com luz alto-esquerda
canopy = Obj()
clusters = [(18, 34, 20, 14), (48, 22, 26, 17), (80, 32, 20, 13), (34, 50, 20, 11), (66, 50, 18, 10),
            (4, 50, 12, 9), (96, 46, 10, 8), (50, 6, 20, 10), (22, 14, 14, 9), (82, 12, 14, 9)]
cmask = np.zeros((H, W), bool)
for cx, cy, rx, ry in clusters:
    m = ell(cx, cy, rx, ry)
    # borda irregular de folhas
    m |= ell(cx, cy, rx + 1.5, ry + 1.2) & (((xx * 3 + yy * 5) % 7) < 3)
    cmask |= m
cmask = ndi.binary_opening(cmask, np.ones((2, 2))) | ndi.binary_erosion(cmask)
canopy.mask = cmask
col = shade(cmask, ["leaf0", "leaf1", "leaf2", "leaf3"], wfrac=0.22)
# sombra interna por aglomerado (parte inferior-direita de cada bola)
for cx, cy, rx, ry in clusters:
    inner = ell(cx + rx * 0.35, cy + ry * 0.45, rx * 0.8, ry * 0.55) & ~ell(cx - rx * 0.1, cy - ry * 0.15, rx * 0.85, ry * 0.75)
    col[inner & cmask & (col == IDX["leaf1"])] = IDX["leaf2"]
    top = ell(cx - rx * 0.3, cy - ry * 0.4, rx * 0.45, ry * 0.3) & cmask & (col == IDX["leaf1"])
    col[top] = IDX["leaf0"]
# textura de folhas: grupinhos espalhados no tom vizinho distinto
for _ in range(500):
    y = int(rng.integers(0, 75)); x = int(rng.integers(0, 112))
    if cmask[y, x] and cmask[min(y + 1, H - 1), x]:
        c = col[y, x]
        nxt = {IDX["leaf1"]: IDX["leaf2"], IDX["leaf2"]: IDX["leaf3"], IDX["leaf0"]: IDX["leaf1"]}.get(int(c))
        if nxt is not None:
            col[y, x] = nxt
canopy.col = col
canopy.dark = np.where(cmask, IDX["leaf3"], -1).astype(np.int16)
canopy.paint()

# ================================================================ 7. cavaleiro (cabeca = 8 px; sentado, pelve no chao)
U = 8                 # altura da cabeca em px (realista 7 cabecas => 56 px em pe)
GROUND = 128          # base da pelve / chao do cavaleiro
TOP = GROUND - 4 * U  # topo da cabeca = 96 (cabeca->pelve = 4 cabecas)
STEEL = ["st1", "st2", "st3", "st4"]
knight = Obj()

# perna de tras, esticada
knight.add(capsule((63, 125.5), (78, 125.5), 2.4) | capsule((78, 126), (90, 126.2), 2.0), STEEL)
knight.add(poly([(88, 122), (91, 123), (94, 128), (87, 128)]), ["st2", "st2", "st3", "st4"])  # sabatao
# espada fincada no chao a direita
blade = rect(100, 111, 101, 129)
knight.add(blade, ["st1", "st1", "st3"])
knight.add(rect(97, 109, 104, 110), ["st2", "st2", "st4"])             # guarda
knight.add(rect(100, 105, 101, 108), ["lea0", "lea0", "lea1"])         # empunhadura
knight.add(rect(100, 103, 101, 104), ["st2", "st2", "st4"])            # pomo
# tronco: costas no tronco da arvore
torso = poly([(56, 106), (64, 106), (67, 111), (67, 117), (66, 128), (56, 128), (55, 117)])
knight.add(torso & (yy < 114), STEEL, spec=(62, 108))                  # peitoral
tabard = torso & (yy >= 113)
knight.add(tabard | poly([(57, 124), (68, 124), (70, 129), (56, 129)]), ["red0", "red1", "red2"])
knight.add(rect(56, 119, 66, 120) & torso, ["lea0", "lea1", "lea1"])  # cinto
# cabeca: elmo aberto
helm = ell(60.5, 99.5, 4.6, 4.2) & (yy >= TOP)
knight.add(helm, STEEL, spec=(58, 97))
face = rect(63, 99, 65, 102) & helm
knight.add(face | rect(64, 99, 65, 103), ["skin0", "skin0", "skin1"], contour=False)
knight.col[99, 63] = IDX["st4"]                                        # viseira levantada (borda)
knight.col[100, 64] = IDX["out"]                                       # olho (linha dos olhos = metade da cabeca)
knight.add(rect(57, 104, 64, 105), STEEL)                              # gorjal
knight.add(capsule((58, 95), (52, 98), 1.3), ["red0", "red1", "red2"])  # pluma
# perna da frente, joelho para cima
knight.add(capsule((62, 125), (75, 115), 3.0), STEEL, spec=(70, 116))  # coxa
knight.add(capsule((75, 115), (80, 126), 2.4), STEEL)                  # canela
knight.add(ell(75, 115, 2.2, 2.2), ["st1", "st2", "st3", "st4"])        # joelheira
knight.add(poly([(77, 124), (84, 126.5), (85, 128), (77, 128)]), ["st2", "st2", "st3", "st4"])
# braco da frente, antebraco apoiado no joelho
knight.add(capsule((61, 109), (63, 118), 2.0), STEEL)                  # braco
knight.add(ell(60.5, 108, 4.0, 3.0), STEEL, spec=(59, 106))            # ombreira
knight.add(capsule((63, 118), (74, 113), 1.9), STEEL)                  # antebraco
knight.add(ell(76, 113.5, 2.0, 1.8), ["st2", "st2", "st3", "st4"])     # manopla

def fill_concave(o, it=6):
    """Preenche pixels do anel em canto concavo (geram L duplo no contorno) com a cor do vizinho."""
    for _ in range(it):
        ring = ndi.binary_dilation(o.mask, ndi.generate_binary_structure(2, 1)) & ~o.mask
        changed = False
        for dy in (-1, 1):
            for dx in (-1, 1):
                p = ring & at(ring, dy, 0) & at(ring, 0, dx) & at(o.mask, -dy, 0) & at(o.mask, 0, -dx)
                for y, x in zip(*np.nonzero(p)):
                    o.mask[y, x] = True
                    o.col[y, x] = o.col[y - dy, x]
                    o.dark[y, x] = o.dark[y - dy, x]
                    changed = True
        holes = ndi.binary_fill_holes(o.mask) & ~o.mask
        if holes.any():
            o.mask |= holes
            o.col[holes] = IDX["out"]
            o.dark[holes] = IDX["out"]
            changed = True
        if not changed:
            break


fill_concave(knight)
kring = knight.paint()

# ================================================================ 8. primeiro plano: grama e flores
fg = (yy >= 133) & ~path
put(fg, "g1")
put(fg & (yy >= 146) & ((xx + yy) % 2 == 0), "g2")
put(fg & (yy >= 148), "g2")
grass_area = fg
blades(136, 160, 600, 4, ["g0", "g3", "g1", "g4"])
# tufos altos na borda superior do primeiro plano (sobrepoem o plano medio)
for _ in range(90):
    x = int(rng.integers(0, W)); h = int(rng.integers(2, 6))
    if path[134, x]:
        continue
    for k in range(h):
        img[134 - k, x + (k // 3 if x % 2 else -(k // 3))] = IDX["g3" if k == 0 else ("g0" if k == h - 1 else "g2")]


def flower(x, y, c, big):
    pts = [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)] if big else [(0, 0), (1, 0)]
    for dx, dy in pts:
        if 0 <= x + dx < W and 0 <= y + dy < H and not path[y + dy, x + dx]:
            img[y + dy, x + dx] = IDX[c]
    if big:
        img[y, x] = IDX["fyel" if c != "fyel" else "forg"]
        for k in range(2, 4):
            if y + k < H and not path[y + k, x]:
                img[y + k, x] = IDX["g3"]


for _ in range(150):
    y = int(rng.integers(137, H)); x = int(rng.integers(1, W - 1))
    if not path[y, x]:
        flower(x, y, FL[int(rng.integers(0, len(FL)))], big=y > 142 or rng.random() < 0.4)
for _ in range(120):
    y = int(rng.integers(134, H)); x = int(rng.integers(0, W))
    if not path[y, x]:
        img[y, x] = IDX[FL[int(rng.integers(0, len(FL)))]]

# ================================================================ saida
rgb = RGB[img]
Image.fromarray(rgb, "RGB").save(os.path.join(OUT, "cena.png"))
Image.fromarray(rgb, "RGB").resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, "cena_x4.png"))

# ================================================================ checks da skill
checks = {}
used = sorted(set(np.unique(img).tolist()))
checks["cores_usadas"] = len(used)
checks["paleta_mestre"] = len(NAMES)
im_back = np.array(Image.open(os.path.join(OUT, "cena.png")))
checks["modo_png"] = Image.open(os.path.join(OUT, "cena.png")).mode
pal_set = {tuple(c) for c in RGB.tolist()}
checks["pixels_fora_da_paleta"] = int(sum(tuple(p) not in pal_set for p in im_back.reshape(-1, 3).tolist()))
checks["pixels_semitransparentes"] = 0 if checks["modo_png"] == "RGB" else None

# silhueta do cavaleiro (pecas + contorno)
ksil = knight.mask | kring
holes = ndi.binary_fill_holes(ksil) & ~ksil
checks["silhueta_buracos_px"] = int(holes.sum())


# cantos em L na linha de contorno externo
def l_corners(line):
    c = 0
    for dy in (-1, 1):
        for dx in (-1, 1):
            c_mask = line & at(line, dy, 0) & at(line, 0, dx) & ~at(line, -dy, 0) & ~at(line, 0, -dx)
            c += int(c_mask.sum())
    return c


lc = l_corners(kring)
checks["contorno_px"] = int(kring.sum())
checks["cantos_L"] = lc
checks["cantos_L_pct"] = round(100 * lc / max(1, kring.sum()), 2)


def lum(n):
    r, g, b = RGB[IDX[n]].astype(float)
    return 0.299 * r + 0.587 * g + 0.114 * b


pairs = [("st2", "red1"), ("st2", "skin0"), ("st2", "lea0"), ("st2", "bark1"),
         ("red1", "bark1"), ("st2", "g2"), ("st2", "g3"), ("red1", "g3"), ("bark1", "leaf1"),
         ("bark1", "g2"), ("leaf1", "sky2"), ("cst1", "sky1"), ("hill1", "hfar"), ("path0", "g1"),
         ("wall0", "roof0"), ("roof0", "hill1"), ("g2", "gfar"), ("g1", "g2"), ("hfar", "gfar"), ("hfar", "sky2"), ("red1", "lea1"), ("red1", "bark2")]
checks["valor_pares_base"] = {f"{a}/{b}": round(abs(lum(a) - lum(b)), 1) for a, b in pairs}
checks["valor_pares_abaixo_12"] = [k for k, v in checks["valor_pares_base"].items() if v < 12]

ramps = {"aco": ["st0", "st1", "st2", "st3", "st4"], "tabardo": ["red0", "red1", "red2"],
         "casca": ["bark0", "bark1", "bark2"], "folhas": ["leaf0", "leaf1", "leaf2", "leaf3"],
         "grama": ["g0", "g1", "g2", "g3", "g4"], "castelo": ["cst0", "cst1", "cst2", "cst3"],
         "caminho": ["path0", "path1", "path2"], "pele": ["skin0", "skin1"]}
checks["rampa_menor_degrau"] = {}
for k, r in ramps.items():
    rr = [n for n in r if IDX[n] in used]
    ls = [lum(n) for n in rr]
    checks["rampa_menor_degrau"][k] = round(min(abs(a - b) for a, b in zip(ls, ls[1:])), 1) if len(ls) > 1 else None

# anatomia (medida no sprite): topo da cabeca, queixo, pelve, olho
kys = np.nonzero(knight.mask[:, 55:70].any(axis=1))[0]
helm_rows = np.nonzero(helm.any(axis=1))[0]
checks["anatomia"] = {
    "cabeca_px": int(helm_rows.max() - helm_rows.min() + 1),
    "topo_cabeca_y": int(helm_rows.min()),
    "linha_olhos_y": 100, "esperado_olhos_y": int(helm_rows.min() + U // 2),
    "base_pelve_y": GROUND, "cabeca_a_pelve_cabecas": round((GROUND - helm_rows.min()) / U, 2),
    "fossa_pescoco_y": 105, "esperado_fossa_y": round(helm_rows.min() + U * 4 / 3, 1),
    "coxa_px": round(float(np.hypot(75 - 62, 115 - 125)), 1), "esperado_coxa_px": 2 * U,
    "altura_sentado_px": int(kys.max() - kys.min() + 1),
}

# luminancia do cavaleiro e do fundo
with open(os.path.join(OUT, "checks.json"), "w") as f:
    json.dump(checks, f, indent=2, ensure_ascii=False)

# painel cor | silhueta | cinza (recorte do cavaleiro e da arvore)
x0, y0, x1, y1 = 24, 86, 110, 134
crop = rgb[y0:y1, x0:x1]
sil = np.where(ksil[y0:y1, x0:x1, None], 0, 255).astype(np.uint8).repeat(3, 2)
gray = (crop.astype(float) @ [0.299, 0.587, 0.114]).astype(np.uint8)[..., None].repeat(3, 2)
sep = np.full((y1 - y0, 2, 3), 255, np.uint8)
panel = np.concatenate([crop, sep, sil, sep, gray], axis=1)
Image.fromarray(panel).resize((panel.shape[1] * 4, panel.shape[0] * 4), Image.NEAREST).save(os.path.join(OUT, "painel_x4.png"))
gfull = (rgb.astype(float) @ [0.299, 0.587, 0.114]).astype(np.uint8)
Image.fromarray(gfull).resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, "cena_cinza_x2.png"))
print(json.dumps(checks, indent=1, ensure_ascii=False))
