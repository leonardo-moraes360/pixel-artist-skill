"""Cena: cavaleiro de armadura sentado, escorado numa árvore; campo florido esmeralda; caminho até a vila; castelo na colina.
Roteiro escolhido: variante 2 (roteiro.py --seed 105): nível do olhar, primeiro plano de flores emoldurando, pouco antes da
chuva (céu escuro, chão iluminado), complementar vermelho x verde com verde dominante, personagem médio, virado para a esquerda.
Detalhe narrativo: o escudo amassado encostado na árvore, com hera subindo e uma papoula brotando pela rachadura do golpe.

Tudo é desenhado em índices de uma paleta mestre única (sem float na imagem final, alfa 255 em tudo).
Uso: python -I gerar_cena.py  ->  cena.png, cena_x4.png, mascaras.npz
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(105)
yy, xx = np.mgrid[0:H, 0:W]
hx = np.arange(W)

# ---------------------------------------------------------------- paleta mestre
PAL, NAMES = [], {}


def cor(nome, rgb):
    NAMES[nome] = len(PAL); PAL.append(rgb); return NAMES[nome]


def ramp(prefixo, cores):
    return [cor(f'{prefixo}{i}', c) for i, c in enumerate(cores)]


OUTL = cor('contorno', (24, 22, 34))
SKY = ramp('ceu', [(50, 56, 78), (62, 70, 94), (74, 82, 106), (96, 104, 124), (150, 146, 136)])  # tempestade + fresta
HILL = ramp('colina', [(70, 88, 98), (84, 104, 106), (100, 118, 108)])
STONE = ramp('pedra', [(80, 86, 104), (98, 104, 116), (118, 120, 122)])
ROOF = ramp('telhado', [(96, 64, 70), (128, 82, 78)])
WALLV = ramp('casa', [(118, 116, 116), (158, 150, 134)])
FAR = ramp('campo_long', [(72, 106, 88), (90, 124, 94), (108, 138, 98)])
MID = ramp('prado', [(30, 88, 64), (44, 116, 76), (66, 142, 86), (100, 166, 96)])
EM = ramp('esmeralda', [(10, 42, 36), (14, 74, 54), (20, 108, 70), (36, 144, 86), (84, 186, 106)])
PATH = ramp('caminho', [(118, 98, 76), (156, 130, 92), (190, 164, 116)])
BARK = ramp('casca', [(30, 22, 26), (52, 38, 34), (78, 56, 42), (116, 88, 62)])
LEAF = ramp('folha', [(14, 40, 38), (24, 66, 48), (44, 104, 62), (66, 130, 68), (110, 166, 78)])
STEEL = ramp('aco', [(36, 40, 54), (72, 78, 96), (122, 130, 144), (168, 176, 184), (220, 224, 220)])
SPEC = cor('brilho', (250, 248, 236))
RED = ramp('tabardo', [(76, 18, 34), (120, 28, 40), (172, 44, 50), (218, 82, 68)])
LEATH = ramp('couro', [(56, 38, 32), (92, 62, 44)])
SHF = ramp('escudo', [(56, 68, 98), (88, 104, 136), (116, 132, 160)])
GOLD = ramp('ouro', [(150, 116, 48), (206, 170, 70)])
FL_Y = ramp('fl_amarela', [(210, 160, 40), (248, 220, 96)])
FL_W = ramp('fl_branca', [(196, 200, 196), (240, 238, 222)])
FL_V = ramp('fl_violeta', [(102, 58, 140), (154, 102, 196)])
FL_B = ramp('fl_azul', [(54, 86, 170), (96, 140, 224)])
FL_P = ramp('fl_rosa', [(196, 84, 128), (240, 140, 170)])
FL_R = ramp('fl_vermelha', [(176, 30, 38), (236, 72, 58)])

img = np.full((H, W), SKY[1], int)
layer = np.zeros((H, W), np.uint8)  # 1 céu, 2 fundo (colina/castelo/vila), 3 campos, 4 árvore, 5 cavaleiro, 6 escudo, 7 frente


def noise(sigma, seed, aniso=(1, 1)):
    r = np.random.default_rng(seed).standard_normal((H, W))
    n = ndi.gaussian_filter(r, (sigma * aniso[0], sigma * aniso[1]))
    return (n - n.mean()) / (n.std() + 1e-9)


def quant(field, rampa, cuts):
    """field -> índices da rampa por limiares crescentes (len(cuts) = len(rampa)-1)."""
    k = np.digitize(field, cuts)
    return np.array(rampa)[k]


def put(mask, val, lay):
    img[mask] = val[mask] if isinstance(val, np.ndarray) else val
    layer[mask] = lay


def cleanup(region, passes=2):
    """remove chuvisco: pixel diferente dos 4 vizinhos vira a cor da maioria dos vizinhos (só dentro de region)."""
    for _ in range(passes):
        p = np.pad(img, 1, mode='edge')
        nb = np.stack([p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]])
        lonely = (nb != img).all(0) & region
        for y, x in zip(*np.nonzero(lonely)):
            v, c = np.unique(nb[:, y, x], return_counts=True)
            img[y, x] = v[c.argmax()]


# luz: vem da direita, um pouco de cima e da frente (padrão quebrado: não é alto à esquerda)
L2 = np.array([0.82, -0.45]); L2 /= np.linalg.norm(L2)
L3 = np.array([0.70, -0.38, 0.60]); L3 /= np.linalg.norm(L3)

# ---------------------------------------------------------------- 1. céu de tempestade com fresta de luz à direita
nc = noise(9, 1, (0.45, 1.6)) * 0.55 + noise(4, 2, (0.6, 1.5)) * 0.25
sky_f = 0.10 + 0.55 * (yy / 100) ** 1.3 + 0.35 * np.clip((xx - 170) / 150, 0, 1) * (yy / 100) + 0.13 * nc
put(np.ones((H, W), bool), quant(sky_f, SKY, [0.22, 0.40, 0.60, 0.86]), 1)

# ---------------------------------------------------------------- 2. terra distante à direita (sob a copa)
far_top = 94 + 1.5 * np.sin(hx / 7.0) + 1.0 * np.sin(hx / 3.1)
far_r = (yy >= far_top[None, :]) & (xx > 150)
put(far_r, np.where(yy >= 98, HILL[1], HILL[0]), 2)  # linha de mata distante, 2 tons

# ---------------------------------------------------------------- 3. colina (massa simples, lado direito iluminado)
hx = np.arange(W)
top = 101 - 49 * np.exp(-((hx - 112) / 62.0) ** 4)
hill_m = yy >= top[None, :]
dtop = np.gradient(top)
hill_f = 0.5 + 0.42 * np.tanh((xx - 128) / 22.0) + 0.10 * noise(8, 3) - 0.10 * np.clip((yy - 80) / 20, 0, 1)
put(hill_m, quant(hill_f, HILL, [0.40, 0.66]), 2)
# matas na encosta (massas, sem textura)
mato = (noise(3, 4) > 1.15) & hill_m & (yy > top[None, :] + 8) & (yy < 99)
put(mato, HILL[0], 2)

# ---------------------------------------------------------------- 4. castelo fortificado no topo
cast = np.zeros((H, W), int) - 1  # índice de cor


def blk(x0, y0, x1, y1, merlons=True, lit_frac=0.45):
    m = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    split = x1 - max(1, round((x1 - x0) * lit_frac))
    v = np.where(xx >= split, STONE[2], STONE[1])
    v = np.where(xx == x0, STONE[0], v)
    cast[m] = v[m]
    if merlons:
        mm = (yy == y0 - 1) & (xx >= x0) & (xx < x1) & (((xx - x0) % 3) != 2)
        cast[mm] = np.where(xx >= split, STONE[2], STONE[1])[mm]


def roof(cx, base, half, h):
    m = (yy < base) & (yy >= base - h) & (np.abs(xx - cx) <= half * (yy - (base - h)) / h)
    v = np.where(xx > cx, ROOF[1], ROOF[0])
    cast[m] = v[m]


blk(76, 45, 150, 57, lit_frac=0.35)   # muralha
blk(72, 36, 80, 57)                   # torre oeste
blk(146, 38, 154, 57)                 # torre leste
blk(103, 30, 123, 57)                 # torre de menagem
blk(117, 22, 123, 31, merlons=False)  # torreão
roof(76, 36, 5, 7); roof(150, 38, 5, 7); roof(120, 22, 4, 8)
blk(88, 41, 94, 57); blk(132, 41, 138, 57)  # torres intermédias
# janelas e portão (sombra da pedra), sombra de contato na base
for (x, y) in [(107, 36), (112, 36), (118, 34), (75, 42), (149, 44), (91, 47), (135, 47)]:
    cast[y:y + 2, x] = STONE[0]
cast[52:57, 111:115] = STONE[0]
cast[56, 72:154] = np.where(cast[56, 72:154] >= 0, STONE[0], cast[56, 72:154])
# bandeira vermelha no torreão, tremulando para a esquerda (vento da tempestade)
cast[13:22, 120] = STONE[0]
cast[13, 116:120] = RED[2]; cast[14, 117:120] = RED[1]; cast[15, 118:120] = RED[1]
put(cast >= 0, cast, 2)
castle_m = cast >= 0

# estrada em zigue-zague da vila até o portão
road = np.zeros((H, W), bool)
for a, b in [((112, 57), (128, 70)), ((128, 70), (96, 84)), ((96, 84), (118, 99))]:
    for t in np.linspace(0, 1, 120):
        road[int(round(a[1] + (b[1] - a[1]) * t)), int(round(a[0] + (b[0] - a[0]) * t))] = True
put(road & hill_m & ~castle_m, PATH[0], 2)

# ---------------------------------------------------------------- 5. campos (longe, prado, chão perto)
b1 = 112 + 3 * np.sin(hx / 23.0 + 1)
b2 = 128 + 4 * np.sin(hx / 31.0) + 3 * np.sin(hx / 11.0 + 2)
ground = yy >= np.minimum(top, 101)[None, :] * 0 + 99 + (hill_m == 0) * 0
fields = (yy >= 100) & (yy < b1[None, :]) & ~(hill_m & (yy < 100))
# retalhos de lavoura: faixas inclinadas com cercas-vivas
patch = ((xx * 0.8 + yy * 2.2) // 26).astype(int) + ((xx - yy * 3) // 47).astype(int)
fv = np.choose(patch % 3, [FAR[0], FAR[1], FAR[2]])
put(fields, fv, 3)
cerca = fields & (((xx * 0.8 + yy * 2.2) % 26) < 1.0)
put(cerca, FAR[0], 3)

meadow = (yy >= b1[None, :]) & (yy < b2[None, :])
roll = np.sin(xx / 19.0 + yy / 7.0) + 0.6 * noise(7, 5, (0.5, 1.5))
put(meadow, quant(roll + 0.6 * (yy - 112) / 16, MID, [-0.4, 0.5, 1.4]), 3)

near = yy >= b2[None, :]
gtex = noise(1.3, 6) * 0.55 + noise(5, 7) * 0.6 + 0.5 * np.clip((xx - 120) / 150, 0, 1)
put(near, quant(gtex, EM[1:], [-0.9, 0.15, 1.1]), 3)

# ---------------------------------------------------------------- 6. caminho: entra pela lateral esquerda e vai à vila
pts = []
P0, P1, P2, P3 = np.array([-4, 141.]), np.array([70, 138.]), np.array([70, 112.]), np.array([116, 101.])
for t in np.linspace(0, 1, 900):
    p = (1 - t) ** 3 * P0 + 3 * (1 - t) ** 2 * t * P1 + 3 * (1 - t) * t ** 2 * P2 + t ** 3 * P3
    pts.append((p, 11 * (1 - t) ** 1.4 + 0.6))
pm = np.zeros((H, W), bool); pside = np.zeros((H, W))
for p, w in pts:
    d = np.hypot((xx - p[0]) / max(w / 2, 0.5), (yy - p[1]) / max(w / 3.2, 0.5))
    sel = d <= 1
    pm |= sel
    pside = np.where(sel, (xx - p[0]) / max(w / 2, 0.5), pside)
pm &= (yy >= 99)
pf = np.where(yy > 118, 0.5 + 0.5 * pside, 0.6) + 0.25 * noise(1.5, 8) * (yy > 125)
pv = quant(pf, PATH, [0.2, 0.85])
pv = np.where(yy < 116, np.where(pside > 0.2, PATH[2], PATH[1]), pv)  # longe: 2 tons, sem textura
put(pm, pv, 3)

# ---------------------------------------------------------------- 7. vila no pé da colina
village = np.zeros((H, W), int) - 1
houses = [(84, 101, 7, 4), (93, 99, 6, 4), (101, 102, 8, 4), (110, 98, 6, 4), (120, 101, 7, 4), (129, 99, 6, 4),
          (137, 102, 7, 4), (146, 100, 6, 3), (154, 102, 6, 3), (74, 103, 6, 3), (113, 104, 6, 3), (126, 105, 7, 3)]
houses.sort(key=lambda h: h[1])
for (x0, yb, w, h) in houses:
    wall = (xx >= x0) & (xx < x0 + w) & (yy > yb - h) & (yy <= yb)
    village[wall] = np.where(xx < x0 + 2, WALLV[0], WALLV[1])[wall]
    cx = x0 + (w - 1) / 2; rh = (w + 1) // 2
    rm = (yy <= yb - h) & (yy > yb - h - rh) & (np.abs(xx - cx) <= (w / 2 + 0.5) * (yy - (yb - h - rh)) / rh)
    village[rm] = np.where(xx > cx, ROOF[1], ROOF[0])[rm]
    village[yb - 1, x0 + w - 3] = WALLV[0]  # porta/janela
# campanário
sp = (xx >= 116) & (xx < 119) & (yy >= 89) & (yy <= 98)
village[sp] = np.where(xx == 116, WALLV[0], WALLV[1])[sp]
spr = (yy < 89) & (yy >= 84) & (np.abs(xx - 117) <= (yy - 84) / 3.5)
village[spr] = ROOF[0]
put(village >= 0, village, 2)

# ---------------------------------------------------------------- 8. árvore (tronco, galhos, copa) à direita
tx = np.where(yy < 150, 261 + 0.04 * (yy - 120), 261)
half = 8.5 + 6.0 * np.clip((yy - 128) / 20, 0, 1) ** 2 + 0.7 * np.sin(yy / 5.0)
trunk = (np.abs(xx - tx) <= half) & (yy >= 58) & (yy <= 148 + 2 * np.cos((xx - 261) / 5.0))
# raízes
for (sx, ex) in [(247, 238), (275, 287)]:
    for t in np.linspace(0, 1, 40):
        x = sx + (ex - sx) * t; y = 141 + 7 * t
        trunk |= (xx - x) ** 2 + (yy - y) ** 2 <= (3.2 * (1 - t) + 0.8) ** 2


def capsule(a, b, r0, r1=None):
    r1 = r0 if r1 is None else r1
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a; t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / (ab @ ab), 0, 1)
    d = np.hypot(xx - (a[0] + t * ab[0]), yy - (a[1] + t * ab[1]))
    return d <= r0 + (r1 - r0) * t


trunk |= capsule((256, 78), (226, 52), 4.0, 2.0) | capsule((266, 76), (296, 46), 3.6, 1.8) | capsule((261, 70), (262, 36), 5, 3)
nx = np.clip((xx - tx) / np.maximum(half, 1), -1, 1)
bf = 0.45 + 0.55 * (nx * 0.85 + np.sqrt(1 - nx ** 2) * 0.25) + 0.35 * noise(0.8, 9, (5, 0.6))
bf -= 0.45 * np.clip((96 - yy) / 30, 0, 1)            # sombra da copa no alto do tronco
bv = quant(bf, BARK, [0.15, 0.55, 0.95])
# contato: oclusão no pé do tronco
bv = np.where(yy >= 145, np.minimum(bv, BARK[1]), bv)
put(trunk, bv, 4)

# sombras projetadas no chão (luz da direita-frente -> sombras para a esquerda e para o fundo)
sh_tree = ((xx - 228) / 34) ** 2 + ((yy - 142) / 5.5) ** 2 <= 1
sh_canopy = (((xx - 196) / 58) ** 2 + ((yy - 124) / 7) ** 2 <= 1) & (noise(2.5, 10) > -0.6)
for m in (sh_canopy & (layer == 3), sh_tree & (layer == 3)):
    cur = img[m]
    for rmp in (EM, MID, PATH, FAR):
        for i in range(len(rmp) - 1, 0, -1):
            cur = np.where(cur == rmp[i], rmp[max(i - 2, 0)] if rmp is EM else rmp[i - 1], cur)
    img[m] = cur

# copa: aglomerados com volume (luz da direita/alto), borda recortada
clusters = [(300, 20, 26), (262, 14, 24), (226, 24, 20), (290, 50, 20), (250, 44, 20), (214, 52, 14), (318, 52, 16),
            (276, 66, 14), (240, 66, 12), (204, 38, 14), (232, 6, 18), (196, 18, 12)]
canopy_v = np.zeros((H, W)) - 9
ang_n = noise(1.0, 11)
for (cx, cy, r) in sorted(clusters, key=lambda c: c[1]):
    d = np.hypot(xx - cx, yy - cy)
    rr = r * (1 + 0.10 * ang_n)
    m = d <= rr
    n2 = np.stack([(xx - cx) / r, (yy - cy) / r])
    nz = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
    lit = n2[0] * L3[0] + n2[1] * L3[1] + nz * L3[2]
    v = 0.15 + 0.85 * lit - 0.012 * (cy - 10) - 0.35 * np.clip((yy - 55) / 25, 0, 1)
    canopy_v = np.where(m, v, canopy_v)
cm = canopy_v > -9
leaf_tex = noise(0.9, 12) * 0.18 + noise(2.2, 13) * 0.12
put(cm, quant(canopy_v + leaf_tex, LEAF, [0.02, 0.28, 0.55, 0.85]), 4)
# fresta de céu entre as folhas: nenhuma (copa densa); contorno da copa na sombra do lado oposto à luz
cb = cm & ~ndi.binary_erosion(cm)
cb_shadow = cb & (xx < 250) & (yy > 30)
img[cb_shadow & (img != LEAF[0])] = LEAF[0]

# ---------------------------------------------------------------- 9. escudo amassado + hera + papoula (detalhe narrativo)
def poly(points):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon(points, fill=1); return np.array(im).astype(bool)


def ell(cx, cy, rx, ry):
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1


shield = poly([(267, 122), (285, 120), (286, 131), (278, 146), (268, 133)])
sfield = 0.5 + 0.5 * (xx - 276) / 9 + 0.25 * (120 - yy) / 26
sv = quant(sfield, SHF, [0.25, 0.62])
bend = np.abs((xx - 268) - (yy - 121) * 0.85) < 1.6
sv = np.where(bend, np.where(xx > 276, GOLD[1], GOLD[0]), sv)
# amassado (côncavo): com luz da direita, a parede interna direita fica na sombra, a borda esquerda brilha
dent = ell(281, 126, 3.2, 2.6)
sv = np.where(dent & (xx >= 281), SHF[0], np.where(dent & (xx <= 279), SHF[2], sv))
rim = shield & ~ndi.binary_erosion(shield)
sv = np.where(rim, np.where(xx >= 277, STEEL[3], STEEL[1]), sv)
sv = np.where(rim & (yy > 134), STEEL[1], sv)
put(shield, sv, 6)
# rachadura saindo do amassado
for (x, y) in [(280, 129), (280, 130), (279, 131), (279, 132), (278, 133), (278, 134)]:
    img[y, x] = OUTL
# contato do escudo com o chão e com o tronco
for (x, y) in [(276, 147), (277, 147), (278, 147), (279, 147), (275, 146)]:
    if layer[y, x] in (3, 4): img[y, x] = EM[0] if layer[y, x] == 3 else BARK[0]
# hera subindo pela borda esquerda do escudo e pelo tronco
ivy_pts = [(268, 144), (267, 141), (268, 138), (267, 135), (268, 132), (269, 129), (270, 126), (272, 123), (266, 147),
           (270, 146), (273, 145), (287, 132), (288, 128), (286, 125), (289, 122), (287, 118), (289, 114)]
for i, (x, y) in enumerate(ivy_pts):
    img[y, x] = LEAF[3]; img[y, x + 1] = LEAF[4] if i % 2 else LEAF[3]
    img[y + 1, x] = LEAF[1]; layer[y, x] = layer[y, x + 1] = layer[y + 1, x] = 6
# papoula brotando da rachadura: caule pela fenda até acima da borda
for (x, y) in [(279, 130), (280, 128), (280, 127), (281, 125), (281, 124), (281, 123), (282, 122), (282, 121), (282, 120), (282, 119)]:
    img[y, x] = EM[3]; layer[y, x] = 6
img[118, 280] = LEAF[3]
for (x, y, c) in [(281, 116, FL_R[0]), (282, 116, FL_R[1]), (283, 116, FL_R[1]), (281, 117, FL_R[0]), (282, 117, OUTL),
                  (283, 117, FL_R[1]), (282, 118, FL_R[0]), (281, 115, FL_R[0]), (282, 115, FL_R[1])]:
    img[y, x] = c; layer[y, x] = 6

# ---------------------------------------------------------------- 10. cavaleiro (de trás para a frente)
# cabeça ~10 px (y 104-114); assento y~140 = 4 cabeças do topo; coxa ~2 cabeças; virado para a esquerda
pieces = []  # (nome, máscara, rampa, deslocamento de tom, largura<6?)


def pc(nome, m, rmp, shift=0):
    pieces.append((nome, m, rmp, shift))


pc('bainha', capsule((251, 133), (236, 146), 1.3), LEATH)
pc('coxa_tras', capsule((248, 137), (234, 139), 3.2, 3.0), STEEL, -1)
pc('canela_tras', capsule((234, 139), (219, 142), 2.7, 2.3), STEEL, -1)
pc('pe_tras', capsule((220, 142), (216, 137), 1.8), STEEL, -1)
pc('braco_tras', capsule((250, 120), (254, 136), 2.4), STEEL, -1)
pc('tronco', poly([(241, 115), (237, 121), (236, 129), (238, 133), (253, 133), (254, 126), (252, 115)]), RED)
pc('cinto', poly([(237, 130), (253, 130), (253, 132), (237, 132)]) & poly([(241, 115), (237, 121), (236, 129), (238, 133), (253, 133), (254, 126), (252, 115)]), LEATH)
pc('faldas', poly([(237, 133), (252, 133), (253, 139), (240, 140)]), STEEL)
pc('gorjal', ell(245.5, 115, 4, 2), STEEL)
pc('coxa', capsule((246, 135), (230, 124), 3.6, 3.0), STEEL)
pc('canela', capsule((230, 125), (221, 139), 2.8, 2.3), STEEL)
pc('joelheira', ell(230, 123.5, 2.6, 2.4), STEEL, 1)
pc('pe', capsule((223, 140), (215, 141), 2.0, 1.6), STEEL)
pc('ombreira', ell(246, 119, 4.5, 3.4), STEEL, 1)
pc('braco', capsule((245, 121), (238, 128), 2.5), STEEL)
pc('antebraco', capsule((238, 128), (228, 122), 2.4, 2.1), STEEL)
pc('manopla', capsule((228, 122), (226, 126), 1.9, 1.6), STEEL, -1)
pc('elmo', ell(245, 109, 4.8, 5.0) | poly([(242, 107), (238, 111), (240, 114), (245, 113)]), STEEL, 1)
pc('pluma', capsule((247, 104), (251, 103), 1.4) | capsule((251, 103), (254, 107), 1.2, 0.8), RED, 1)

label = np.zeros((H, W), int)
for i, (_, m, _, _) in enumerate(pieces):
    label[m] = i + 1
kmask = label > 0

# sombra projetada do cavaleiro e oclusão de contato no chão (antes de pintar o corpo)
ksh = ell(226, 142.5, 16, 2.2) & (layer == 3)
img[ksh] = EM[0]
img[(yy >= 140) & (yy <= 141) & (xx >= 234) & (xx <= 254) & (layer == 3)] = EM[0]
# oclusão de contato: costas no tronco
back = ndi.binary_dilation(kmask, iterations=1) & ~kmask & (layer == 4) & (xx > 248)
img[back] = BARK[0]


def shade(m, vis, rmp, shift, nome):
    dt = ndi.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1]
    g = ndi.gaussian_filter(dt, 0.8); gy, gx = np.gradient(g)
    nrm = np.hypot(gx, gy) + 1e-6; nx, ny = -gx / nrm, -gy / nrm
    R = max(dt[m].max(), 1); nz = np.clip(dt / R, 0, 1) ** 0.8
    nxy = np.sqrt(1 - nz ** 2)
    I = nxy * (nx * L3[0] + ny * L3[1]) + nz * L3[2]
    width = 2 * R
    vals = I[vis]
    if vals.size == 0:
        return
    if rmp is STEEL:
        tones = [1, 2, 3] if width < 6 else [0, 1, 2, 3]
        cotas = [0.30, 0.70] if width < 6 else [0.18, 0.40, 0.80]
    elif rmp is RED:
        tones = [0, 1, 2, 3] if width >= 6 else [1, 2]
        cotas = [0.15, 0.35, 0.85] if width >= 6 else [0.4]
    else:
        tones = [0, 1]; cotas = [0.45]
    if width < 6 and len(tones) > 2:  # peças finas: no máximo 2 tons
        tones = tones[1:3] if rmp is STEEL else tones[:2]; cotas = [0.4]
    tones = [int(np.clip(t + shift, 0, len(rmp) - 1)) for t in tones]
    cuts = np.quantile(vals, cotas)
    k = np.digitize(I, cuts)
    out = np.array(rmp)[np.array(tones)[np.clip(k, 0, len(tones) - 1)]]
    img[vis] = out[vis]
    if rmp is STEEL and width >= 5 and nome in ('elmo', 'ombreira', 'joelheira', 'coxa', 'faldas'):
        yv, xv = np.nonzero(vis)
        j = np.argmax(I[vis]); img[yv[j], xv[j]] = SPEC


for i, (nome, m, rmp, shift) in enumerate(pieces):
    shade(m, label == i + 1, rmp, shift, nome)
layer[kmask] = 5

# detalhes do elmo: fresta da viseira na linha dos olhos (metade da cabeça) e respiros
for x in range(239, 244):
    img[109, x] = OUTL
img[112, 241] = STEEL[0]; img[112, 243] = STEEL[0]
# ponta de aço da bainha
img[146, 236] = STEEL[2]; img[145, 237] = STEEL[1]

# contorno interno entre peças sobrepostas do mesmo material (peça de trás ganha o tom mais escuro da rampa)
mat = {i + 1: id(p[2]) for i, p in enumerate(pieces)}
for i, (nome, m, rmp, shift) in enumerate(pieces):
    me = label == i + 1
    front = np.zeros((H, W), bool)
    for j in range(i + 1, len(pieces)):
        if pieces[j][2] is rmp:
            front |= label == j + 1
    edge = me & ndi.binary_dilation(front, structure=ndi.generate_binary_structure(2, 1))
    img[edge] = rmp[0]

# contorno seletivo da silhueta: lado da luz = tom mais escuro da rampa da peça; sombra e base = cor de contorno
border = kmask & ~ndi.binary_erosion(kmask, structure=ndi.generate_binary_structure(2, 1))
dts = ndi.gaussian_filter(ndi.distance_transform_edt(kmask).astype(float), 1.2)
gy, gx = np.gradient(dts)
facing = (-gx * L2[0] - gy * L2[1]) / (np.hypot(gx, gy) + 1e-6)


def pixel_perfect(b):
    """remove cantos em L (doubles) de uma linha de 1 px."""
    b = b.copy()
    for _ in range(3):
        p = np.pad(b, 1)
        N, S, Wn, E = p[:-2, 1:-1], p[2:, 1:-1], p[1:-1, :-2], p[1:-1, 2:]
        NE, NW, SE, SW = p[:-2, 2:], p[:-2, :-2], p[2:, 2:], p[2:, :-2]
        cnt = N.astype(int) + S + Wn + E + NE + NW + SE + SW
        corner = b & (cnt == 2) & (((N & E) & ~NE) | ((N & Wn) & ~NW) | ((S & E) & ~SE) | ((S & Wn) & ~SW))
        if not corner.any():
            break
        b &= ~corner
    return b


line = pixel_perfect(border)
for i, (nome, m, rmp, shift) in enumerate(pieces):
    sel = line & (label == i + 1)
    img[sel & (facing > 0.25) & (yy < 139)] = rmp[0]
    img[sel & ~((facing > 0.25) & (yy < 139))] = OUTL
# a pluma não recebe contorno de sombra na ponta (fina), mantém leitura do vermelho
# contorno do escudo (segundo plano): lado da sombra
sb = shield & ~ndi.binary_erosion(shield, structure=ndi.generate_binary_structure(2, 1))
img[pixel_perfect(sb) & (xx < 272) & (layer == 6)] = OUTL

# ---------------------------------------------------------------- 11. flores esparsas no prado e no chão perto
fl_r = [FL_Y, FL_W, FL_V, FL_B, FL_P, FL_R]
for _ in range(70):
    x = int(rng.integers(0, W)); y = int(rng.integers(136, 150))
    if layer[y, x] == 3 and not kmask[y, x]:
        r = fl_r[rng.integers(0, 6)]
        img[y, x] = r[1] if y > 132 else r[0]
        if y > 138 and x + 1 < W and layer[y, x + 1] == 3:
            img[y, x + 1] = r[0]

# ---------------------------------------------------------------- 12. primeiro plano: campo florido esmeralda
fg_top = 150 + 2 * np.sin(hx / 13.0) + 1.5 * np.sin(hx / 5.0 + 1)
fgm = yy >= fg_top[None, :]
put(fgm, quant(noise(1.2, 20) * 0.6 + noise(4, 21) * 0.5, EM[0:3], [0.05, 0.75]), 7)


def line_pts(x0, y0, x1, y1, curve=0.0):
    n = int(max(abs(x1 - x0), abs(y1 - y0)) * 1.5) + 2
    out = []
    for t in np.linspace(0, 1, n):
        x = x0 + (x1 - x0) * t + curve * t * t; y = y0 + (y1 - y0) * t
        out.append((int(round(x)), int(round(y)), t))
    return out


blades = []
for _ in range(1250):
    y0 = 150 + 34 * rng.random() ** 0.75; x0 = rng.uniform(-6, W + 6)
    h = 2 + (y0 - 148) * rng.uniform(0.22, 0.5)
    dx = rng.uniform(-0.5, 0.12) * h
    blades.append((y0, x0, h, dx))
# moldura: capim alto nas bordas
for _ in range(90):
    side = rng.integers(0, 2)
    x0 = rng.uniform(-4, 26) if side == 0 else rng.uniform(296, W + 4)
    y0 = rng.uniform(165, 184); h = rng.uniform(20, 42); dx = rng.uniform(-0.35, 0.1) * h
    blades.append((y0, x0, h, dx))
blades.sort(key=lambda b: b[0])
for (y0, x0, h, dx) in blades:
    hi = rng.random() < 0.55
    for (x, y, t) in line_pts(x0, y0, x0 + dx * 0.4, y0 - h, dx * 0.6):
        if 0 <= x < W and 0 <= y < H and not (kmask[y, x] and y < 143) and layer[y, x] != 6:
            c = EM[1] if t < 0.35 else (EM[2] if t < 0.7 else (EM[4] if hi and t > 0.85 else EM[3]))
            img[y, x] = c; layer[y, x] = 7

# tremoços violetas emoldurando a esquerda
for (sx, topy) in [(5, 116), (12, 124), (20, 130), (308, 128)]:
    for y in range(topy + 6, 182):
        if y < H: img[y, sx] = EM[2] if y < topy + 22 else EM[1]; layer[y, sx] = 7
    for k, y in enumerate(range(topy, topy + 16)):
        w = 0 if k < 2 else 1
        r = FL_V if sx < 300 else FL_Y
        img[y, sx] = r[1] if k % 2 == 0 else r[0]
        if w and y % 2 == 0:
            img[y, sx + 1] = r[1]; img[y, sx - 1] = r[0]
        layer[y, sx - 1:sx + 2] = 7

# flores do primeiro plano: tamanho cresce com a proximidade, cores sem padrão regular
spec = [FL_Y, FL_W, FL_V, FL_B, FL_P, FL_R]
wts = np.array([0.24, 0.20, 0.14, 0.12, 0.14, 0.16])
fls = []
for _ in range(300):
    fls.append((150 + 32 * rng.random() ** 0.65, rng.uniform(0, W), rng.choice(6, p=wts)))
fls.sort()
for (y, x, s) in fls:
    y, x = int(y), int(x); r = spec[s]
    center = BARK[2] if r is FL_Y else FL_Y[0]
    if y >= 171:
        offs = [(0, -2, 1), (-1, -1, 0), (1, -1, 1), (-2, 0, 0), (2, 0, 1), (-1, 1, 0), (1, 1, 0), (0, 2, 0), (0, -1, 1), (-1, 0, 0), (1, 0, 1), (0, 1, 0)]
        stem = [(0, k) for k in range(3, 7)]
    elif y >= 160:
        offs = [(0, -1, 1), (-1, 0, 0), (1, 0, 1), (0, 1, 0)]
        stem = [(0, 2), (0, 3)]
    else:
        offs = [(1, 0, 0)]; stem = [(0, 1)]
    for (dx_, dy_) in stem:
        if 0 <= y + dy_ < H and 0 <= x + dx_ < W: img[y + dy_, x + dx_] = EM[2]
    for (dx_, dy_, li) in offs:
        if 0 <= y + dy_ < H and 0 <= x + dx_ < W:
            img[y + dy_, x + dx_] = r[li]
    if 0 <= x < W and y < H: img[y, x] = center if y >= 160 else r[1]

# ---------------------------------------------------------------- 13. limpeza de chuvisco nas áreas lisas
cleanup((layer == 1) | ((layer == 2) & hill_m & ~castle_m & ~(village >= 0) & ~road) | (layer == 4) & cm)

# ---------------------------------------------------------------- saída
pal = np.array(PAL, np.uint8)
rgb = pal[img]
Image.fromarray(rgb, 'RGB').save(os.path.join(OUT, 'cena.png'))
Image.fromarray(rgb, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, 'cena_x4.png'))
np.savez_compressed(os.path.join(OUT, 'mascaras.npz'), cavaleiro=kmask, layer=layer, castelo=castle_m, escudo=shield,
                    paleta=pal, nomes=np.array(list(NAMES.keys())))
print('cores na paleta mestre:', len(PAL), '| cores usadas:', len(np.unique(img)))
