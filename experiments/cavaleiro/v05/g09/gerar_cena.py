"""Cavaleiro escorado na árvore — g09 (skill pixel-artist 0.5.0, criatividade alta, roteiro.py --seed 209, variante 3).

Gera: miniaturas.png (4 roteiros, 48x27 cada, silhueta + 4 valores), cena.png (320x180 nativa), cena_x4.png,
ossos_x4.png (overlay dos ossos sobre o cavaleiro), painel_x2.png (cor / silhueta preta / cinza) e ossos.json.
Uso: python -I gerar_cena.py
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(209)

# ---------------------------------------------------------------- paleta mestre (62 cores)
def hx(s): return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))
PAL = {
    # céu de tempestade (escuro em cima) e a brecha de sol à direita
    'S0': '#1e2233', 'S1': '#2c3247', 'S2': '#3f475e', 'S3': '#5a6478', 'S4': '#7f8b98', 'S5': '#c9c3a6',
    'F0': '#56637a',                                   # serra mais distante
    'H0': '#4f6270', 'H1': '#5f767a', 'H2': '#46566a',  # colina: sombra, luz, tufos de copa
    'C0': '#4a5266', 'C1': '#646e80', 'C2': '#808a92',  # castelo: vão, sombra, luz
    'V0': '#717a84', 'V1': '#939690', 'R0': '#6e4e58', 'R1': '#96605c',   # vila: paredes e telhados
    'D0': '#8c9670', 'D1': '#a8a678',                  # lavouras distantes
    'Fa0': '#5d8574', 'Fa1': '#79a184',                # prado distante
    'M0': '#2f6f5a', 'M1': '#3f8f63', 'M2': '#62ab73',  # prado do meio
    'E0': '#0d3b35', 'E1': '#146448', 'E2': '#1d8c57', 'E3': '#34b56a', 'E4': '#7ad67e',  # grama esmeralda
    'T1': '#1f5a44', 'T2': '#2f7a4c', 'T3': '#4f9e52', 'T4': '#8cc35a',  # copa (T0 = E0)
    'B0': '#2a2228', 'B1': '#4a3a36', 'B2': '#6e5640', 'B3': '#98805a',  # casca, couro, cabelo
    'P0': '#8a6f4f', 'P1': '#b6976a', 'P2': '#dcc28c', 'Pf': '#b9ae8e',  # caminho
    'A0': '#1c2030', 'A1': '#3c4458', 'A2': '#68748a', 'A3': '#a4aebc', 'A4': '#e8eef0',  # aço + contorno
    'Rd0': '#4a1424', 'Rd1': '#8a1f2c', 'Rd2': '#c8323a', 'Rd3': '#ef6a4a',  # tabardo, pluma, papoulas
    'K0': '#8a4a3a', 'K1': '#c07a5a', 'K2': '#e8b08a',  # pele
    'G1': '#d6c6a6', 'G2': '#f0e6cc',                  # cabrito
    'Y0': '#c88a28', 'Y1': '#f2c53a', 'Wf': '#f4f0e0', 'Vi0': '#6a3a8a', 'Vi1': '#a46ad0', 'Bl': '#5a8ae0', 'Pk': '#f08ab0',
}
PAL = {k: hx(v) for k, v in PAL.items()}
RAMP = {  # escuro -> claro
    'sky': ['S0', 'S1', 'S2', 'S3', 'S4'], 'hill': ['H2', 'H0', 'H1'], 'castle': ['C0', 'C1', 'C2'],
    'far': ['Fa0', 'Fa1'], 'mid': ['M0', 'M1', 'M2'], 'near': ['E0', 'E1', 'E2', 'E3', 'E4'],
    'canopy': ['E0', 'T1', 'T2', 'T3', 'T4'], 'bark': ['B0', 'B1', 'B2', 'B3'], 'path': ['P0', 'P1', 'P2'],
    'steel': ['A1', 'A2', 'A3', 'A4'], 'red': ['Rd0', 'Rd1', 'Rd2', 'Rd3'], 'skin': ['K0', 'K1', 'K2'],
    'hair': ['B0', 'B1', 'B2'], 'leather': ['B0', 'B1', 'B2'], 'goat': ['B2', 'G1', 'G2'],
}
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
YY, XX = np.mgrid[0:H, 0:W]
BY = BAYER[YY % 4, XX % 4]

img = np.zeros((H, W), dtype=object)  # nome da cor por pixel
img[:] = 'S0'

def put(mask, name): img[mask] = name

def noise(scale, seed, shape=(H, W)):
    r = np.random.default_rng(seed).normal(size=shape)
    n = ndi.gaussian_filter(r, scale, mode='wrap'); return (n - n.mean()) / (n.std() + 1e-9)

def ramp_pick(ramp, v):
    """v em [0,1] -> nome do tom da rampa (quantização por limiares iguais)."""
    r = RAMP[ramp]; i = np.clip((np.asarray(v) * len(r)).astype(int), 0, len(r) - 1)
    return np.array(r, dtype=object)[i]

LIGHT = np.array([0.72, -0.42, 0.55]); LIGHT = LIGHT / np.linalg.norm(LIGHT)   # luz baixa vindo da DIREITA

# ================================================================ 1. céu de tempestade com brecha de luz à direita
sky_h = 80
n1, n2 = noise(6, 1), noise(2.5, 2)
t = YY / 62.0
glow = np.exp(-(((XX - 200) / 55.0) ** 2 + ((YY - 46) / 16.0) ** 2))
v = 0.26 + 0.6 * np.sqrt(np.clip(t, 0, None)) + (0.13 * n1 + 0.05 * n2) * np.clip(1 - 0.9 * t, 0.15, 1) + 0.22 * glow
v = v + (BY - 0.5) * 0.06 * (np.abs(((v * 5) % 1) - 0.5) > 0.40)   # dithering só na divisa entre tons
sky = ramp_pick('sky', np.clip(v, 0, 0.999))
put(YY < sky_h, sky[YY < sky_h])
put((glow > 0.55) & (v > 0.9) & (YY < sky_h), 'S5')      # ventre das nuvens tocado pela brecha de sol            # bordas iluminadas das nuvens na brecha

# ================================================================ 2. serra distante (1 tom) e colina com castelo
ridge = 57 + 3 * np.sin(XX[0] / 23.0) + 2 * np.sin(XX[0] / 9.0 + 1)
put(YY >= ridge[None, :], 'F0')

def hill_y(x):
    x = np.asarray(x, float)
    left = 36 + 22 * (np.clip(72 - x, 0, None) / 72.0) ** 1.6
    right = 36 + 34 * (np.clip(x - 72, 0, None) / 120.0) ** 1.4
    return np.where(x < 72, left, np.where(x < 192, right, 99))
hy = hill_y(XX[0]) + 0.8 * noise(1.5, 3, (1, W))[0]
hill = (YY >= hy[None, :]) & (XX < 200)
slope = np.gradient(ndi.gaussian_filter1d(hill_y(XX[0].astype(float)), 4))
# encosta da direita (voltada para a luz) clara, a da esquerda em sombra; faixa de meio-tom com dithering
lit = np.clip(0.5 + slope[None, :] * 1.6 + 0.12 * noise(3, 4), 0, 1)
hill_c = np.where(lit + (BY - 0.5) * 0.25 > 0.5, 'H1', 'H0')
put(hill, hill_c[hill])
# grupos de copas e sebes na colina (estrutura própria, 1 tom, sem textura pixel a pixel)
for (cx, cy, rx) in [(20, 52, 4), (31, 49, 3), (110, 55, 4), (126, 58, 3), (145, 61, 5), (163, 64, 3), (10, 56, 3), (40, 46, 2)]:
    m = (((XX - cx) / rx) ** 2 + ((YY - cy) / (rx * 0.6)) ** 2 <= 1) & hill
    put(m, 'H2')
for x0, x1, yy in [(0, 30, 3), (100, 170, 6)]:   # sebes seguindo a encosta
    for x in range(x0, x1):
        y = int(hill_y(x) + yy + 2 * math.sin(x / 7))
        if 0 <= y < H: img[y, x] = 'H2'

def rect(x0, y0, x1, y1, name):
    img[max(y0, 0):y1, max(x0, 0):x1] = name

def block(x0, y0, x1, y1, lit_frac=0.55, merlons=True):
    """bloco de muralha/torre: lado da luz (direita) claro, esquerda em sombra; ameias no topo."""
    w = x1 - x0; xs = x0 + int(round(w * (1 - lit_frac)))
    rect(x0, y0, xs, y1, 'C1'); rect(xs, y0, x1, y1, 'C2')
    if merlons:
        for x in range(x0, x1):
            if (x - x0) % 2 == 1: img[y0, x] = 'S2' if img[y0, x].startswith('S') else img[y0 - 1, x]
            else: img[y0 - 1, x] = 'C1' if x < xs else 'C2'
        img[y0, x0:x1] = np.where(np.arange(x0, x1) % 2 == (x0 + 1) % 2, img[y0 - 1, x0:x1], img[y0, x0:x1])

# castelo fortificado no topo (muralha seguindo a colina, torres, torre de menagem, portão)
base = int(hill_y(72)) + 3
block(46, 29, 100, base + 2, 0.5)                  # muralha
block(44, 21, 51, base + 2, 0.45)                  # torre esquerda
block(95, 22, 102, base + 2, 0.45)                 # torre direita
block(63, 12, 77, 30, 0.45)                        # menagem
block(79, 18, 85, 30, 0.5)                         # torre de flanco
for (x, y) in [(47, 24), (98, 25), (66, 16), (70, 16), (74, 16), (82, 21), (67, 22), (73, 22), (56, 31), (89, 31)]:
    img[y, x] = 'C0'                               # seteiras
rect(71, base - 3, 75, base + 2, 'C0'); img[base - 4, 72:74] = 'C0'   # portão em arco
rect(70, 8, 71, 12, 'C1'); rect(71, 8, 74, 10, 'R1'); img[9, 73] = 'R0'   # mastro e bandeira
# sombra de contato da muralha na colina
for x in range(43, 104):
    y = base + 2
    if img[y, x] in ('H1', 'H0'): img[y, x] = 'H0' if img[y, x] == 'H1' else 'H2'

# ================================================================ 3. chão (lavouras -> prado -> grama esmeralda)
ground_top = np.maximum(ridge + 9, 66).astype(int)       # linha onde começa o chão plano (atrás da vila)
gtop = np.where(XX[0] < 196, np.maximum(hill_y(XX[0]) + 0, 0), ground_top)
y_h = 66.0
d = np.clip((YY - y_h) / (H - y_h), 0, 1)                # profundidade 0 (horizonte) -> 1 (frente)
ground = (YY >= np.maximum(ground_top, 66)[None, :]) & ~(hill & (YY < 70))
ground = ground & (YY >= 68) | ((YY >= 66) & ~hill & (YY >= ridge[None, :] + 8))

gn = noise(2.0, 5) * 0.12 + noise(7, 6) * 0.14
gv = 0.55 + gn
# lavouras em perspectiva (faixas e divisas) no plano distante
fields = np.zeros((H, W), int)
bands = [66, 70, 75, 81, 88]
for i in range(len(bands) - 1):
    m = (YY >= bands[i]) & (YY < bands[i + 1])
    cuts = np.sort(rng.integers(0, W, 7))
    idx = np.searchsorted(cuts, XX + (YY - bands[i]) * (XX - 160) // 40)
    fields[m] = (idx[m] + i) % 3
far_zone = YY < 92
c_far = np.where(fields == 0, np.where(gv > 0.55, 'D1', 'D0'), np.where(fields == 1, np.where(gv > 0.5, 'Fa1', 'Fa0'), 'Fa1'))
# sulcos nas lavouras: linhas a cada 2 px
c_far = np.where((fields == 0) & (YY % 2 == 0), 'D0', c_far)
for b in bands[1:-1]:                                   # sebes entre as faixas
    c_far[b, :] = 'M0'
# prado do meio e grama esmeralda: rampa escolhida pela profundidade, com dithering ordenado só na transição
use_mid = d + (BY - 0.5) * 0.10 > (92 - y_h) / (H - y_h)
use_near = d + (BY - 0.5) * 0.10 > (128 - y_h) / (H - y_h)
fog_m = np.clip((128 - YY) / 36.0, 0, 1)
c_mid = ramp_pick('mid', np.clip(gv + 0.38 * fog_m, 0, 0.999))
fog_n = np.clip((150 - YY) / 22.0, 0, 1)
c_near = ramp_pick('near', np.clip(0.48 + gn * 1.4 + 0.22 * fog_n, 0.2, 0.999))
gc = np.where(use_near, c_near, np.where(use_mid, c_mid, c_far))
put(ground, gc[ground])

# ================================================================ 4. caminho que sai pela lateral direita até a vila
def bez(tt, p0, p1, p2):
    return ((1 - tt) ** 2)[:, None] * p0 + (2 * (1 - tt) * tt)[:, None] * p1 + (tt ** 2)[:, None] * p2
pts = bez(np.linspace(0, 1, 900), np.array([330., 116.]), np.array([205., 100.]), np.array([176., 72.]))
path = np.zeros((H, W), bool); path_edge = np.zeros((H, W), bool)
for k, (px, py) in enumerate(pts):
    dd = np.clip((py - y_h) / (H - y_h), 0, 1)
    half = 0.6 + 16 * dd ** 1.6
    x0, x1 = int(px - half), int(math.ceil(px + half))
    yi = int(round(py))
    if 0 <= yi < H:
        path[yi, max(x0, 0):min(x1, W)] = True
        if half > 2: path[min(yi + 1, H - 1), max(x0 + 1, 0):min(x1 - 1, W)] = True
# continua da vila até o portão do castelo, subindo a colina (bem fino)
for k, (px, py) in enumerate(bez(np.linspace(0, 1, 200), np.array([176., 72.]), np.array([120., 60.]), np.array([73., 40.]))):
    if k % 1 == 0: path[int(round(py)), int(round(px))] = True
path_d = d
pn = noise(1.0, 8)
edge = path & ~ndi.binary_erosion(path)
pc = np.where(path_d < 0.22, np.where(edge, 'P1', 'Pf'),
     np.where(pn > 0.9, 'P2', np.where(pn < -1.0, 'P0', 'P1')))
# sulcos de roda (2 linhas mais escuras) no trecho do meio
for (px, py) in pts[::2]:
    dd = (py - y_h) / (H - y_h)
    if dd > 0.25:
        half = 0.6 + 16 * dd ** 1.6
        for off in (-0.35, 0.35):
            x = int(round(px + off * half)); y = int(round(py))
            if 0 <= x < W and path[y, x]: pc[y, x] = 'P0'
pc = np.where(edge & (path_d >= 0.22) & (YY > 0), np.where(XX % 3 == 0, 'P0', pc), pc)
put(path, pc[path])

# ================================================================ 5. vila no pé da colina
houses = [(104, 6, 3), (112, 5, 3), (120, 7, 4), (129, 5, 3), (137, 6, 3), (146, 8, 4), (156, 5, 3), (163, 6, 3), (171, 7, 4), (180, 5, 3), (187, 6, 3)]
for (x0, w, wh) in houses:
    gy = int(min(hill_y(x0 + w / 2) + 4, 72)) if x0 < 192 else 72
    gy = max(gy, 63)
    y_wall = gy - wh
    xs = x0 + max(1, w // 3)
    rect(x0, y_wall, xs, gy, 'V0'); rect(xs, y_wall, x0 + w, gy, 'V1')
    rh = (w + 1) // 2
    for r in range(rh):                                # telhado de duas águas: água direita na luz
        a, b = x0 + r - 1 + 1, x0 + w - r
        if a >= b: break
        mid = (a + b) // 2
        img[y_wall - 1 - r, a:mid] = 'R0'; img[y_wall - 1 - r, mid:b] = 'R1'
    img[gy - 1, x0 + w // 2] = 'C0'                    # porta
    img[gy, x0 - 1:x0 + w + 1] = 'H2' if gy < 72 else 'M0'   # sombra de contato
# igreja com torre e flecha
rect(150, 52, 152, 60, 'V0'); rect(152, 52, 154, 60, 'V1'); img[51, 151:153] = 'R0'; img[50, 152] = 'R1'; img[49, 152] = 'R1'
img[55, 152] = 'C0'

# ================================================================ 6. motivos de profundidade: arbustos, árvores isoladas, flores
def blob(cx, cy, rx, ry, ramp, seed):
    """arbusto/copa pequena com lado da luz à direita (2–3 tons)."""
    m = ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1 + 0.25 * noise(0.8, seed)
    nx = (XX - cx) / rx; ny = (YY - cy) / ry
    s = 0.5 + 0.45 * nx - 0.3 * ny
    put(m, ramp_pick(ramp, np.clip(s, 0, 0.999))[m])
    return m
# árvores isoladas que diminuem com a distância (fileira acompanhando o caminho)
for (cx, cy, r) in [(196, 77, 2), (212, 84, 3), (300, 92, 4), (140, 82, 2), (60, 90, 3), (28, 98, 4)]:
    blob(cx, cy - r, r + 1, r, 'mid', cx)
    img[cy - 1:cy + max(1, r // 2), cx] = 'B1'
    img[cy + max(1, r // 2), cx - r:cx + r] = 'M0'   # sombra no chão (luz da direita -> sombra à esquerda)
# arbustos e sebes do meio-campo
for (cx, cy, rx, ry) in [(30, 112, 7, 3), (52, 110, 5, 2), (100, 104, 6, 3), (150, 100, 5, 2), (180, 108, 4, 2), (120, 118, 8, 3)]:
    blob(cx, cy, rx, ry, 'mid', cx + cy)
    for x in range(cx - rx - 3, cx - 1):            # sombra projetada à esquerda
        y = cy + ry
        if 0 <= x < W and img[y, x] in RAMP['mid']: img[y, x] = 'M0'

# tufos de grama com célula crescente (1 px longe, 2 no meio, 3 perto, 4 na borda de baixo)
def tufts():
    for y in range(92, H):
        dd = (y - y_h) / (H - y_h)
        size = 1 if y < 104 else 2 if y < 132 else 3 if y < 166 else 4
        dens = 0.05 + 0.18 * dd
        xs = np.nonzero(rng.random(W) < dens)[0]
        for x in xs:
            base = img[y, x]
            for rp in ('mid', 'near'):
                if base in RAMP[rp]:
                    r = RAMP[rp]; i = r.index(base)
                    up = r[min(i + 1, len(r) - 1)] if i + 1 < len(r) else r[i - 1]
                    dn = r[max(i - 1, 0)] if i > 0 else r[1]
                    for k in range(size):
                        yy = y - k
                        if yy >= 0 and img[yy, x] in r: img[yy, x] = up
                    if x - 1 >= 0 and img[y, x - 1] in r: img[y, x - 1] = dn       # lado da sombra à esquerda
                    if size >= 3 and x + 1 < W and img[y - size + 1, x + 1] in r:
                        img[y - size + 1, x + 1] = up                                 # folha curvando para a direita
                    break
tufts()

# ================================================================ 7. árvore (segundo plano, à direita): tronco e copa
trunk = np.zeros((H, W), bool)
for y in range(40, 150):
    tt = (y - 40) / 110
    cx = 262 + 4 * math.sin(tt * 2.2) - 3 * tt
    half = 6 + 3 * tt + (7 * max(0, tt - 0.85) / 0.15) ** 1.2   # raízes alargando na base
    trunk[y, int(cx - half):int(cx + half)] = True
# galhos para a copa
for (a, b, r) in [((262, 60), (236, 34), 3), ((264, 56), (300, 30), 3), ((258, 50), (250, 18), 2.5), ((268, 70), (312, 58), 2)]:
    a, b = np.array(a, float), np.array(b, float)
    ab = b - a; tt = np.clip(((XX - a[0]) * ab[0] + (YY - a[1]) * ab[1]) / (ab @ ab), 0, 1)
    dist = np.hypot(XX - (a[0] + tt * ab[0]), YY - (a[1] + tt * ab[1]))
    trunk |= dist <= r * (1 - 0.4 * tt)
# sombreamento cilíndrico do tronco (luz da direita), oclusão da copa no alto, textura de casca (sulcos verticais)
cols = np.where(trunk.any(0))[0]
tv = np.zeros((H, W))
for y in range(H):
    xs = np.nonzero(trunk[y])[0]
    if len(xs) == 0: continue
    x0, x1 = xs.min(), xs.max()
    u = (np.arange(x0, x1 + 1) - x0) / max(x1 - x0, 1)
    tv[y, x0:x1 + 1] = np.sqrt(np.clip(1 - (2 * u - 1) ** 2, 0, 1)) * 0.35 + u * 0.55
tv -= np.clip((90 - YY) / 60, 0, 0.35)                   # oclusão pela copa
groove = (noise((0.4, 0.0001), 9) > 1.1) | (noise((3.0, 0.3), 10) > 1.6)
tv = np.where(groove & trunk, tv - 0.28, tv)
put(trunk, ramp_pick('bark', np.clip(tv + 0.05, 0, 0.999))[trunk])

# copa: união de lóbulos com normal de esfera, aglomerados de folhas de 2–3 px
canopy = np.zeros((H, W), bool); cv = np.full((H, W), -9.0)
lobes = [(232, 30, 22), (262, 16, 26), (298, 26, 26), (318, 50, 18), (244, 54, 16), (280, 52, 18), (214, 48, 12), (305, 4, 20), (250, -4, 20)]
leaf = noise(1.0, 11) * 0.5 + noise(2.2, 12) * 0.35
for (cx, cy, r) in lobes:
    dx, dy = (XX - cx) / r, (YY - cy) / r
    rr = dx ** 2 + dy ** 2
    m = rr <= 1 + 0.35 * leaf
    nz = np.sqrt(np.clip(1 - rr, 0, 1))
    lam = dx * LIGHT[0] + dy * LIGHT[1] + nz * LIGHT[2]
    cv = np.where(m, np.maximum(cv, lam), cv)
    canopy |= m
holes = (noise(1.6, 13) > 1.9) & canopy & ~ndi.binary_erosion(canopy, iterations=6)
canopy &= ~holes
cvv = 0.42 + 0.45 * cv + 0.22 * leaf
cvv -= 0.25 * np.clip((YY - 60) / 30, 0, 1) * (XX < 290)  # lado de baixo mais escuro (oclusão)
put(canopy, ramp_pick('canopy', np.clip(cvv, 0, 0.999))[canopy])
# folhas soltas penduradas na borda de baixo
for x in range(206, 320, 3):
    ys = np.nonzero(canopy[:, x])[0]
    if len(ys) and rng.random() < 0.5:
        y = ys.max() + 1
        if y < H: img[y, x] = 'T1'; img[min(y + 1, H - 1), x - 1] = 'E0' if rng.random() < 0.4 else img[min(y + 1, H - 1), x - 1]

# ================================================================ 8. sombras projetadas e oclusão de contato no chão
def darken(mask, steps):
    for rp in ('near', 'mid', 'far', 'path'):
        r = RAMP[rp]
        for i, nm in enumerate(r):
            m = mask & (img == nm)
            img[m] = r[max(i - steps, 0)]
    m = mask & np.isin(img, ['P1', 'P2', 'Pf']); img[m] = 'P0'
# sombra longa do tronco à esquerda (sol baixo da direita)
ts = (YY >= 145 + (262 - XX) * 0.06) & (YY <= 152 + (262 - XX) * 0.05) & (XX < 256) & (XX > 120)
ts &= ~((XX < 150) & (BY > (XX - 120) / 30))             # a sombra se desfaz em dithering na ponta
darken(ts, 2)
# sombra da copa: manchas recortadas no primeiro plano esquerdo (moldura escura)
cs = (noise(4, 14) + (XX - 150) / -60.0 + (YY - 175) / 25.0 > 1.3) & (YY > 140) & (XX < 170)
darken(cs, 3)
# oclusão de contato na base do tronco
tb = ndi.binary_dilation(trunk, iterations=2) & ~trunk & (YY > 140)
darken(tb, 3)

# ================================================================ 9. flores (mesmo motivo, tamanho decrescente com a distância)
FLOW = [('Rd2', 'Rd1', 'Rd3'), ('Y1', 'Y0', 'Y1'), ('Wf', 'G1', 'Wf'), ('Vi1', 'Vi0', 'Vi1'), ('Bl', 'Vi0', 'Bl'), ('Pk', 'Rd2', 'Pk'), ('Rd3', 'Rd2', 'Rd3')]
def flowers(occupied):
    for y in range(98, H):
        dd = (y - y_h) / (H - y_h)
        dens = 0.004 + 0.05 * max(0, dd - 0.3) ** 1.3
        for x in np.nonzero(rng.random(W) < dens)[0]:
            if occupied[y, x] or img[y, x] not in RAMP['mid'] + RAMP['near']: continue
            main, sh, hi = FLOW[rng.integers(len(FLOW))]
            if y < 128:                                    # longe: 1 px
                img[y, x] = main
            elif y < 150:                                  # meio: 2 px + caule
                img[y, x] = main; img[y, min(x + 1, W - 1)] = hi
                if y + 1 < H: img[y + 1, x] = 'E1'
            else:                                          # perto: flor em cruz com miolo, sombra à esquerda
                big = y > 166
                for (ox, oy, c) in [(0, -1, main), (-1, 0, sh), (1, 0, hi), (0, 1, main)] + ([(0, -2, main), (-2, 0, sh), (2, 0, main)] if big else []):
                    xx, yy = x + ox, y + oy
                    if 0 <= xx < W and 0 <= yy < H and not occupied[yy, xx]: img[yy, xx] = c
                img[y, x] = 'Y1' if main not in ('Y1', 'Wf') else 'Y0'
                for k in range(2, 4 + 2 * big):
                    if y + k < H and not occupied[y + k, x]: img[y + k, x] = 'E1' if k % 2 else 'E2'

# ================================================================ 10. cavaleiro (camada bones + peças com campo de normal)
J = {  # juntas (x, y) na resolução nativa; ponto de vista: 3/4 de frente, virado para a esquerda (para o castelo)
    'cabeca_topo': (244, 113), 'queixo': (243, 121), 'fossa': (245, 124), 'meio_coluna': (247, 134), 'pelve': (245, 144),
    'ombro_e': (238, 127), 'cotovelo_e': (235, 136), 'pulso_e': (227, 132), 'mao_e': (224, 135),
    'ombro_d': (252, 126), 'cotovelo_d': (256, 135), 'pulso_d': (253, 143), 'mao_d': (252, 146),
    'quadril_e': (241, 144), 'joelho_e': (232, 131), 'tornozelo_e': (223, 144), 'pe_e': (217, 145),
    'quadril_d': (248, 146), 'joelho_d': (238, 155), 'tornozelo_d': (226, 151), 'pe_d': (222, 149),
}
pieces = []  # (nome, material, máscara, z)
S_K = 1.3                       # escala do cavaleiro (projeto em coordenadas de desenho, ancorado na pelve)
def T(p): return (245 + (p[0] - 245) * S_K, 146 + (p[1] - 144) * S_K)
JT = {k: T(v) for k, v in J.items()}
def capsule(a, b, r0, r1=None):
    r1 = r0 if r1 is None else r1
    a, b = np.array(T(a), float), np.array(T(b), float); ab = b - a; r0, r1 = r0 * S_K, r1 * S_K
    tt = np.clip(((XX - a[0]) * ab[0] + (YY - a[1]) * ab[1]) / max(ab @ ab, 1e-6), 0, 1)
    dist = np.hypot(XX - (a[0] + tt * ab[0]), YY - (a[1] + tt * ab[1]))
    return dist <= r0 + (r1 - r0) * tt
def ell(c, rx, ry):
    c = T(c); return ((XX - c[0]) / (rx * S_K)) ** 2 + ((YY - c[1]) / (ry * S_K)) ** 2 <= 1
def poly(pts_):
    im = Image.new('L', (W, H)); ImageDraw.Draw(im).polygon([T(p) for p in pts_], fill=1); return np.array(im, bool)
def add(name, mat, mask, z): pieces.append((name, mat, mask, z))
def R(p): q = T(p); return int(round(q[0])), int(round(q[1]))

# perna de trás (dobrada, joelho para cima), braço de trás, tronco, braço da frente, perna da frente deitada
add('coxa_e', 'steel', capsule(J['quadril_e'], J['joelho_e'], 3.3, 2.6), 1)
add('canela_e', 'steel', capsule(J['joelho_e'], J['tornozelo_e'], 2.2, 1.8), 1)
add('joelheira_e', 'steel', ell(J['joelho_e'], 2.5, 2.3), 2)
add('pe_e', 'steel', capsule(J['tornozelo_e'], J['pe_e'], 2.0, 1.4) & (YY <= T((0, 146))[1]), 1)
add('braco_d', 'steel', capsule(J['ombro_d'], J['cotovelo_d'], 2.2, 1.9), 2)
add('antebraco_d', 'steel', capsule(J['cotovelo_d'], J['pulso_d'], 1.9, 1.7), 2)
add('manopla_d', 'steel', ell(J['mao_d'], 2.0, 1.5), 2)
add('peitoral', 'steel', poly([(238, 125), (252, 124), (254, 131), (251, 138), (240, 138), (237, 131)]), 3)
add('tabardo', 'red', poly([(240, 131), (251, 131), (253, 140), (255, 147), (246, 149), (238, 147), (239, 139)]), 4)
add('cinto', 'leather', poly([(239, 138), (252, 137), (252, 139), (239, 140)]), 5)
add('ombreira_d', 'steel', ell((252, 126), 3.2, 2.4), 5)
add('coxa_d', 'steel', capsule(J['quadril_d'], J['joelho_d'], 3.3, 2.7), 6)
add('canela_d', 'steel', capsule(J['joelho_d'], J['tornozelo_d'], 2.3, 1.9), 6)
add('joelheira_d', 'steel', ell(J['joelho_d'], 2.5, 2.3), 7)
add('pe_d', 'steel', capsule(J['tornozelo_d'], J['pe_d'], 1.9, 1.5), 7)
add('braco_e', 'steel', capsule(J['ombro_e'], J['cotovelo_e'], 2.2, 1.9), 8)
add('antebraco_e', 'steel', capsule(J['cotovelo_e'], J['pulso_e'], 1.9, 1.7), 9)
add('manopla_e', 'steel', ell(J['mao_e'], 1.9, 1.7), 9)
add('ombreira_e', 'steel', ell((238, 127), 3.2, 2.4), 9)
add('pescoco', 'steel', capsule((243.8, 119.8), (245, 123.5), 1.9, 2.4), 3)       # gorjal (une queixo e peitoral)
HC = T((243.5, 117.5))
add('cabeca', 'skin', ell((243.5, 117.5), 3.3, 4.1), 10)
add('cabelo', 'hair', (ell((245.0, 115.8), 3.6, 3.3) & ~((XX <= HC[0] + 1.4) & (YY >= HC[1] - 2.4))) | ell((246.6, 118), 2.0, 2.8), 11)
# espada embainhada encostada no tronco, à direita do corpo
sx = R((261, 0))[0]; sy0, sy1 = R((0, 124))[1], R((0, 147))[1]
add('bainha', 'leather', (XX >= sx) & (XX <= sx + 1) & (YY >= sy0) & (YY <= sy1), 0)          # linha vertical limpa, 2 px
add('guarda', 'steel', (YY == sy0 - 1) & (XX >= sx - 2) & (XX <= sx + 3), 0)
add('punho', 'leather', (XX >= sx) & (XX <= sx + 1) & (YY >= sy0 - 4) & (YY <= sy0 - 2), 0)
add('pomo', 'steel', (XX >= sx) & (XX <= sx + 1) & (YY == sy0 - 5), 0)
# elmo deitado na grama com a pluma vermelha, e o cabrito mordiscando a pluma
add('elmo', 'steel', ell((209, 145), 3.9, 3.1), 2)
add('pluma', 'red', capsule((205.5, 142.5), (200, 139.5), 1.5, 1.0) | capsule((200, 139.5), (196.5, 141), 1.0, 0.7), 2)
add('cabrito_corpo', 'goat', ell((188, 141.2), 4.6, 2.5), 3)
add('cabrito_pescoco', 'goat', capsule((191.5, 140.5), (194, 139.3), 1.1), 3)
add('cabrito_cabeca', 'goat', ell((195, 139.6), 1.8, 1.4), 4)
add('cabrito_pernas', 'goat', (capsule((184.5, 143), (184.5, 146.3), 0.45) | capsule((191, 143), (191.5, 146.3), 0.45) |
                               capsule((186.5, 143), (186, 145.6), 0.45) | capsule((189.5, 143), (189, 145.6), 0.45)), 2)

order = sorted(range(len(pieces)), key=lambda i: pieces[i][3])
pid = np.full((H, W), -1)
for i in order: pid[pieces[i][2]] = i
fig = pid >= 0
# limpeza da silhueta: buracos de 1–3 px viram a peça vizinha da frente; cantos salientes de 1 px (doubles) saem
lab_h, nh = ndi.label(ndi.binary_fill_holes(fig) & ~fig)
for k in range(1, nh + 1):
    hm = lab_h == k
    if hm.sum() <= 3:
        nb = pid[ndi.binary_dilation(hm) & ~hm]; nb = nb[nb >= 0]
        pid[hm] = max(nb, key=lambda i: pieces[i][3])
fig = pid >= 0
for _ in range(3):
    e = fig & ~ndi.binary_erosion(fig); rm = []
    for y, x in zip(*np.nonzero(e)):
        for dy, dx in ((-1, -1), (-1, 1), (1, -1), (1, 1)):
            if e[y, x + dx] and e[y + dy, x] and not e[y + dy, x + dx]:
                if not fig[y - dy, x] and not fig[y, x - dx]: rm.append((y, x, -1)); break        # canto saliente: sai
                if not fig[y + dy, x + dx]: rm.append((y + dy, x + dx, pid[y, x])); break        # canto côncavo: preenche
    for y, x, v in rm: pid[y, x] = v
    fig = pid >= 0

# sombra projetada do cavaleiro, do elmo e do cabrito (à esquerda, no tom da rampa do chão) + contato
def ellT(c, rx, ry):
    c = T(c); return ((XX - c[0]) / (rx * S_K)) ** 2 + ((YY - c[1]) / (ry * S_K)) ** 2 <= 1
sh_k = ellT((222, 150.5), 19, 3.2) | ellT((201, 148.3), 6, 1.6) | ellT((183, 147.2), 6, 1.2)
darken(sh_k & ~fig, 2)
contact = ndi.binary_dilation(fig, iterations=1) & ~fig & (YY >= 144)
darken(contact, 3)
flowers(ndi.binary_dilation(fig | trunk, iterations=2))

# grama alta do primeiro plano invadindo a frente das pernas (sobreposição de planos) — só alguns fios
blades = np.zeros((H, W), bool)
ybot = int(np.nonzero(fig.any(1))[0].max())
for x in range(224, 258, 4):
    h = rng.integers(3, 6)
    for k in range(h):
        y = ybot + 2 - k; xx = x + (k // 2)
        if 0 <= xx < W and 0 <= y < H: blades[y, xx] = True

# sombreamento por peça: campo contínuo (profundidade até a borda -> normal), quantizado pela distribuição de tons
DIST = {'steel': [0.14, 0.28, 0.48, 0.10], 'red': [0.14, 0.30, 0.42, 0.14], 'skin': [0.15, 0.55, 0.30],
        'hair': [0.25, 0.45, 0.30], 'leather': [0.3, 0.5, 0.2], 'goat': [0.25, 0.45, 0.30]}
shade = {}
for i in order:
    name, mat, m, z = pieces[i]
    vis = pid == i
    if vis.sum() == 0: continue
    dist_in = ndi.distance_transform_edt(m)
    h = np.sqrt(dist_in / max(dist_in.max(), 1)); h = ndi.gaussian_filter(h, 0.7)
    gy, gx = np.gradient(h)
    n = np.stack([-gx * 3, -gy * 3, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    lam = n @ LIGHT
    vals = lam[vis]
    r = RAMP[mat]
    width = np.ptp(np.nonzero(m.any(0))[0]) + 1
    if width < 6 or vis.sum() < 14:                   # peças finas: 2 tons, sem sombra volumétrica
        q = np.quantile(vals, 0.4)
        lv = np.where(vals > q, r[-2] if mat == 'steel' else r[-1], r[1] if mat != 'steel' else r[1])
    else:
        cum = np.cumsum(DIST[mat])[:-1]
        qs = np.quantile(vals, cum)
        lv = np.array(r, dtype=object)[np.searchsorted(qs, vals)]
    img[vis] = lv

# limpeza de órfãos no sombreamento: pixel diferente dos 8 vizinhos dentro da mesma peça vira o tom vizinho mais comum
def limpar(mask):
    for y, x in zip(*np.nonzero(mask)):
        if y in (0, H - 1) or x in (0, W - 1): continue
        nb = [img[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx)]
        if img[y, x] not in nb:
            vals, cts = np.unique(np.array(nb, dtype=str), return_counts=True); img[y, x] = vals[np.argmax(cts)]
limpar(fig & ndi.binary_erosion(fig))
# contorno seletivo: borda voltada para a luz (direita/cima) no tom mais escuro do material; sombra e baixo em A0
edge_out = fig & ~ndi.binary_erosion(fig)
for y, x in zip(*np.nonzero(edge_out)):
    mat = pieces[pid[y, x]][1]
    out_r = x + 1 < W and not fig[y, x + 1]; out_u = y - 1 >= 0 and not fig[y - 1, x]
    out_l = x - 1 >= 0 and not fig[y, x - 1]; out_d = y + 1 < H and not fig[y + 1, x]
    if (out_l or out_d) and not (out_r and not out_d):
        img[y, x] = 'A0'
    else:
        img[y, x] = RAMP[mat][0]
# contorno interno entre peças sobrepostas do mesmo material: a de trás recebe o tom mais escuro
for y, x in zip(*np.nonzero(fig & ~edge_out)):
    i = pid[y, x]
    for (dy, dx) in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        j = pid[y + dy, x + dx]
        if j >= 0 and j != i and pieces[j][3] > pieces[i][3] and pieces[j][1] == pieces[i][1] \
                and not pieces[i][0].startswith('cabrito') and pieces[i][0] not in ('coxa_e', 'canela_e') + ('coxa_d', 'canela_d'):
            img[y, x] = RAMP[pieces[i][1]][0]; break
# rosto (virado para a esquerda, olhando o castelo): olhos, sobrancelha, nariz, boca
cx, cy = int(round(HC[0])), int(round(HC[1]))
img[cy, cx - 2] = 'B0'; img[cy, cx + 1] = 'B0'; img[cy - 1, cx - 2:cx] = 'B1'; img[cy - 1, cx + 1] = 'B1'
img[cy + 1, cx - 4] = 'K1'; img[cy + 2, cx - 4] = 'K0'; img[cy + 3, cx - 2:cx] = 'K0'
# brasão no tabardo (cruz clara) e brilho especular pontual no aço
bx, by = R((245.5, 135.5)); img[by - 2:by + 3, bx] = 'Rd3'; img[by - 1, bx - 1:bx + 2] = 'Rd3'
for p in [(253, 125), (239, 128), (232.5, 130.5), (238, 154.5), (211, 143.5), (256.5, 133), (243, 127)]:
    x, y = R(p)
    if fig[y, x] and pieces[pid[y, x]][1] == 'steel': img[y, x] = 'A4'
# elmo: fenda da viseira e respiros
ex, ey = R((209, 145)); img[ey, ex - 4:ex + 1] = 'A0'; img[ey + 2, ex - 2] = 'A1'; img[ey + 2, ex] = 'A1'
# cabrito: olho, chifrinhos, orelha caída, barbicha, rabo
gx_, gy_ = R((195, 139.6)); img[gy_ - 1, gx_ + 1] = 'A0'; img[gy_ - 3, gx_ - 1] = 'B1'; img[gy_ - 3, gx_ + 1] = 'B1'
img[gy_, gx_ - 2] = 'B1'; img[gy_ + 2, gx_ + 1] = 'G1'
tx, ty = R((183.5, 140)); img[ty, tx] = 'B1'; img[ty - 1, tx] = 'G1'
# fios de grama na frente das pernas
img[blades] = 'E3'

# ================================================================ 11. bordas de silhueta da copa e do tronco contra o fundo (contorno na sombra)
tree = (trunk | canopy) & ~fig
te = tree & ~ndi.binary_erosion(tree)
for y, x in zip(*np.nonzero(te)):
    if x - 1 >= 0 and not tree[y, x - 1] or y + 1 < H and not tree[y + 1, x]:
        img[y, x] = 'B0' if trunk[y, x] else 'E0'

# limpeza de chuvisco nas áreas lisas do fundo (céu, serra, colina, lavouras): nada de pixel solto em área plana
flat_tones = set(RAMP['sky'] + ['S5', 'F0', 'H0', 'H1', 'H2', 'Fa0', 'Fa1', 'D0', 'D1'])
limpar(np.isin(img, list(flat_tones)) & (YY < 92))

# ================================================================ saída
rgb = np.zeros((H, W, 3), np.uint8)
for k, c in PAL.items(): rgb[img == k] = c
Image.fromarray(rgb).save(os.path.join(OUT, 'cena.png'))
Image.fromarray(rgb).resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, 'cena_x4.png'))

# overlay dos ossos (camada bones) sobre o recorte do cavaleiro
x0, y0, x1, y1 = 162, 100, 272, 166
S = 8
crop = Image.fromarray(rgb[y0:y1, x0:x1]).resize(((x1 - x0) * S, (y1 - y0) * S), Image.NEAREST).convert('RGB')
dr = ImageDraw.Draw(crop)
P = lambda k: ((JT[k][0] - x0 + 0.5) * S, (JT[k][1] - y0 + 0.5) * S)
bones = [('cabeca_topo', 'queixo'), ('queixo', 'fossa'), ('fossa', 'meio_coluna'), ('meio_coluna', 'pelve'), ('ombro_e', 'fossa'), ('fossa', 'ombro_d'),
         ('ombro_e', 'cotovelo_e'), ('cotovelo_e', 'pulso_e'), ('pulso_e', 'mao_e'), ('ombro_d', 'cotovelo_d'), ('cotovelo_d', 'pulso_d'), ('pulso_d', 'mao_d'),
         ('pelve', 'quadril_e'), ('pelve', 'quadril_d'), ('quadril_e', 'joelho_e'), ('joelho_e', 'tornozelo_e'), ('tornozelo_e', 'pe_e'),
         ('quadril_d', 'joelho_d'), ('joelho_d', 'tornozelo_d'), ('tornozelo_d', 'pe_d')]
for a, b in bones: dr.line([P(a), P(b)], fill=(0, 255, 255), width=3)
for k in J: c = P(k); dr.ellipse([c[0] - 5, c[1] - 5, c[0] + 5, c[1] + 5], outline=(255, 0, 255), width=2)
for c in [(245, 144), (217, 145), (226, 151), (252, 146), (253, 126)]:      # apoios: pelve, pés, mão, costas no tronco
    c = T(c); q = ((c[0] - x0 + 0.5) * S, (c[1] - y0 + 0.5) * S); dr.rectangle([q[0] - 7, q[1] - 7, q[0] + 7, q[1] + 7], outline=(255, 255, 0), width=2)
crop.save(os.path.join(OUT, 'ossos_x4.png'))

def ang(a, b, c):
    v1 = np.subtract(JT[a], JT[b]); v2 = np.subtract(JT[c], JT[b])
    return round(math.degrees(math.acos(np.dot(v1, v2) / np.linalg.norm(v1) / np.linalg.norm(v2))), 1)
def ln(a, b): return round(float(np.linalg.norm(np.subtract(JT[a], JT[b]))), 1)
cab = round(JT['queixo'][1] - JT['cabeca_topo'][1], 1)
def toca_chao(k):
    x, y = R(J[k]); ys = np.nonzero(fig[:, x])[0]; yb = ys[ys >= y - 3].max() if len(ys[ys >= y - 3]) else y
    return {'junta': (x, y), 'base_da_silhueta_y': int(yb), 'pixel_abaixo': str(img[yb + 1, x]), 'no_chao': str(img[yb + 1, x])[0] in 'EMPS' or str(img[yb + 1, x]) in RAMP['near']}
def costas():
    out = []
    for y in range(R(J['fossa'])[1], R(J['pelve'])[1]):
        xs = np.nonzero(fig[y] & (XX[0] < 275))[0]
        if len(xs): out.append(int(np.nonzero(trunk[y, xs.max() + 1:xs.max() + 3])[0].size > 0))
    return {'linhas_costas_tocando_tronco': f'{sum(out)}/{len(out)}'}
apoios = {'pelve': toca_chao('pelve'), 'pe_e': toca_chao('pe_e'), 'pe_d': toca_chao('pe_d'), 'mao_d': toca_chao('mao_d'), 'costas_no_tronco': costas()}
ossos = {'cabeca_px': cab, 'altura_em_pe_equivalente_px (7 cab)': round(7 * cab, 1),
         'angulos': {'joelho_e (dobrado, para cima)': ang('quadril_e', 'joelho_e', 'tornozelo_e'), 'joelho_d (deitado)': ang('quadril_d', 'joelho_d', 'tornozelo_d'),
                     'cotovelo_e (no joelho)': ang('ombro_e', 'cotovelo_e', 'pulso_e'), 'cotovelo_d (apoio no chão)': ang('ombro_d', 'cotovelo_d', 'pulso_d'),
                     'quadril_e (tronco x coxa)': ang('fossa', 'pelve', 'joelho_e'), 'quadril_d (tronco x coxa)': ang('fossa', 'pelve', 'joelho_d')},
         'segmentos_px': {'topo->pelve (alvo 4 cab = %d)' % (4 * cab): round(JT['pelve'][1] - JT['cabeca_topo'][1], 1), 'topo->fossa (alvo 1,33 cab = %.1f)' % (1.33 * cab): round(JT['fossa'][1] - JT['cabeca_topo'][1], 1),
                          'ombros (alvo 2 cab = %d, 3/4 -> ~0,8x)' % (2 * cab): ln('ombro_e', 'ombro_d'),
                          'coxa_e (alvo 2 cab, escorço)': ln('quadril_e', 'joelho_e'), 'canela_e (alvo 2 cab)': ln('joelho_e', 'tornozelo_e'),
                          'coxa_d (aponta p/ câmera, escorço)': ln('quadril_d', 'joelho_d'), 'canela_d (escorço)': ln('joelho_d', 'tornozelo_d'),
                          'braco_e (alvo 1,5 cab)': ln('ombro_e', 'cotovelo_e'), 'antebraco_e': ln('cotovelo_e', 'pulso_e'),
                          'braco_d': ln('ombro_d', 'cotovelo_d'), 'antebraco_d': ln('cotovelo_d', 'pulso_d')},
         'linha_de_acao': ' -> '.join('%s(%d,%d)' % (k, round(JT[k][0]), round(JT[k][1])) for k in ('pelve', 'meio_coluna', 'fossa', 'cabeca_topo')),
         'apoios': apoios}
json.dump(ossos, open(os.path.join(OUT, 'ossos.json'), 'w'), ensure_ascii=False, indent=1)

# painel cor / silhueta preta / cinza (recorte do cavaleiro, 4x)
c = rgb[y0:y1, x0:x1]
sil = np.where(fig[y0:y1, x0:x1, None], 0, 255).astype(np.uint8).repeat(3, -1)
gray = (c @ [0.299, 0.587, 0.114]).astype(np.uint8)[..., None].repeat(3, -1)
pan = np.concatenate([c, np.full((y1 - y0, 2, 3), 255, np.uint8), sil, np.full((y1 - y0, 2, 3), 255, np.uint8), gray], 1)
Image.fromarray(pan).resize((pan.shape[1] * 4, pan.shape[0] * 4), Image.NEAREST).save(os.path.join(OUT, 'painel_x4.png'))
gfull = (rgb @ [0.299, 0.587, 0.114]).astype(np.uint8)
Image.fromarray(gfull).resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, 'cena_cinza_x2.png'))
np.save(os.path.join(OUT, '_fig_mask.npy'), fig)
print('cores distintas:', len(np.unique(rgb.reshape(-1, 3), axis=0)), '| paleta mestre:', len(PAL))

# ================================================================ miniaturas dos 4 roteiros (48x27, silhueta + 4 valores)
def miniaturas():
    V = [28, 92, 156, 224]
    def base(sky, ground, hz):
        im = Image.new('L', (48, 27), V[sky]); d_ = ImageDraw.Draw(im); d_.rectangle([0, hz, 47, 26], fill=V[ground]); return im, d_
    ims = []
    # 1: amanhecer frio com neblina, personagem pequeno, árvore à direita, de frente, descentrado
    im, d_ = base(3, 2, 15)
    d_.polygon([(0, 15), (8, 9), (16, 15)], fill=V[2]); d_.rectangle([6, 6, 10, 9], fill=V[2])        # colina+castelo na névoa
    d_.rectangle([0, 14, 47, 15], fill=V[3])                                                           # neblina baixa
    d_.ellipse([30, 0, 47, 12], fill=V[0]); d_.rectangle([38, 8, 40, 20], fill=V[0])                   # árvore à direita
    d_.rectangle([35, 18, 36, 20], fill=V[0])                                                          # cavaleiro pequeno
    d_.line([(16, 26), (24, 18), (14, 15)], fill=V[3]); d_.point([(4, 23), (9, 25), (20, 24)], fill=V[1])
    ims.append(im)
    # 2: horizonte alto, 3/4 por trás, contraluz quente, personagem grande virado para a esquerda
    im, d_ = base(3, 2, 7)
    d_.polygon([(4, 7), (12, 3), (20, 7)], fill=V[1]); d_.rectangle([10, 1, 14, 3], fill=V[1])
    d_.rectangle([40, 0, 47, 26], fill=V[0])                                                           # tronco na borda direita
    d_.ellipse([26, 9, 33, 16], fill=V[0]); d_.polygon([(24, 16), (38, 15), (40, 26), (22, 26)], fill=V[0])   # costas do cavaleiro
    d_.line([(20, 7), (24, 12), (16, 26)], fill=V[3])
    ims.append(im)
    # 3: diagonal forte, câmera alta, céu escuro x chão iluminado, caminho entrando pela lateral direita (ESCOLHIDA)
    im, d_ = base(0, 3, 12)
    d_.ellipse([22, 5, 33, 10], fill=V[2])                                                             # brecha de luz nas nuvens
    d_.polygon([(0, 13), (9, 7), (22, 13)], fill=V[1]); d_.rectangle([7, 4, 12, 7], fill=V[2])          # colina e castelo
    d_.point([(16, 12), (18, 12), (20, 13)], fill=V[2])                                                # vila
    d_.line([(47, 19), (32, 16), (21, 13)], fill=V[2], width=1)                                        # caminho da lateral
    d_.ellipse([31, -4, 47, 12], fill=V[0]); d_.rectangle([39, 8, 42, 23], fill=V[0])                  # árvore à direita
    d_.rectangle([35, 18, 38, 23], fill=V[1]); d_.point([(36, 17)], fill=V[1])                          # cavaleiro sentado
    d_.rectangle([0, 23, 20, 26], fill=V[2])                                                           # sombra da copa na frente
    ims.append(im)
    # 4: perfil puro, luz filtrada em manchas, luz da direita, personagem no terço
    im, d_ = base(2, 1, 14)
    d_.polygon([(26, 14), (36, 8), (47, 14)], fill=V[1]); d_.rectangle([33, 5, 37, 8], fill=V[1])
    d_.ellipse([-6, -6, 18, 12], fill=V[0]); d_.rectangle([6, 8, 9, 22], fill=V[0])                     # árvore à esquerda (luz vem da direita)
    d_.polygon([(10, 22), (12, 15), (15, 15), (20, 22)], fill=V[0])                                   # cavaleiro de perfil
    for (x, y) in [(22, 19), (28, 22), (14, 24), (34, 18), (40, 23)]: d_.ellipse([x, y, x + 3, y + 1], fill=V[3])
    ims.append(im)
    S = 6; gap = 4
    sheet = Image.new('L', (4 * 48 * S + 5 * gap, 27 * S + 2 * gap + 14), 255)
    dr_ = ImageDraw.Draw(sheet)
    for i, im in enumerate(ims):
        x = gap + i * (48 * S + gap)
        sheet.paste(im.resize((48 * S, 27 * S), Image.NEAREST), (x, gap))
        dr_.text((x + 2, 27 * S + gap + 2), f'roteiro {i + 1}' + (' (escolhido)' if i == 2 else ''), fill=0)
    sheet.save(os.path.join(OUT, 'miniaturas.png'))
miniaturas()
