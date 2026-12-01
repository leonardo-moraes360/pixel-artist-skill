"""Cena 320x180: cavaleiro veterano sentado contra a árvore ao entardecer em contraluz (roteiro 4, seed 208).
Gera cena.png (nativa, paleta mestre de 63 cores, opaca), cena_x4.png, ossos_x4.png (overlay da pose) e
ossos.json (juntas, ângulos e contatos para o check de pose). Rodar: python -I gerar_cena.py
"""
import json, math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from pathlib import Path

OUT = Path(__file__).resolve().parent
W, H = 320, 180
rng = np.random.default_rng(208)
yy, xx = np.mgrid[0:H, 0:W]

# ---------------------------------------------------------------- paleta mestre (63 cores)
PAL = {
    'OUT': '161a2a',
    'S0': '2e3570', 'S1': '4a4a8c', 'S2': '7a5f98', 'S3': 'b4708e', 'S4': 'e08a78', 'S5': 'f2a868', 'S6': 'f8cc84',
    'S7': 'fde8b0', 'S8': 'fff7dc',
    'F0': '5e5c78', 'F1': '716a82', 'F2': '857c8e', 'F3': '9c8e98', 'F4': 'b8a09a',
    'V0': '846a78', 'V1': '96747a',
    'G0': '4e6a78', 'G1': '5e7e7c', 'G2': '6f8e7c', 'G3': '86a080',
    'M0': '1c4e4a', 'M1': '22694f', 'M2': '2e8a58', 'M3': '47a862', 'M4': '8cc66a',
    'E0': '0b2a30', 'E1': '12403c', 'E5': 'c4dc7a',
    'P0': '7a5e6c', 'P1': 'a87a6c', 'P2': 'cc9a74', 'P3': 'e8bc88',
    'T0': '231c2a', 'T1': '3a2c38', 'T2': '56403e', 'T3': 'b8704a',
    'C0': '0d2a32', 'C1': '163f3e', 'C2': '1f5a46',
    'A0': '262a40', 'A1': '3f4762', 'A2': '616e8c', 'A3': '93a0b8', 'A4': 'cfd6e2',
    'B0': '1a2458', 'B1': '2a3c88', 'B2': '4462b8',
    'K0': '6a3a38', 'K1': 'a8644c', 'K2': 'd89470',
    'H0': '6e6c80', 'H1': 'b4b2be', 'H2': 'e4e0e0',
    'R0': 'e0383c', 'R1': '8e1e34', 'O0': 'f2802c', 'Y1': 'f8d440', 'W0': 'f4ecdc', 'V2': '9c58cc', 'PK': 'ee74a8',
    'BL': '4c7ce0', 'BL2': '8cb8f4',
}
NAMES = list(PAL)
IDX = {n: i for i, n in enumerate(NAMES)}
RGB = np.array([[int(PAL[n][i:i + 2], 16) for i in (0, 2, 4)] for n in NAMES], np.uint8)
img = np.full((H, W), IDX['S0'], np.int16)

B4 = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
BAY = np.tile(B4, (H // 4 + 1, W // 4 + 1))[:H, :W]

def put(mask, name):
    img[mask] = IDX[name]

def qramp(field, ramp, mask, dither=0.0):
    """quantiza um campo contínuo [0,1] nos tons da rampa (só dentro da máscara); dither só na transição."""
    n = len(ramp)
    v = np.clip(field, 0, 1) * (n - 1)
    if dither:
        v = v + (BAY - 0.5) * dither
    k = np.clip(np.rint(v), 0, n - 1).astype(int)
    lut = np.array([IDX[r] for r in ramp])
    img[mask] = lut[k[mask]]

def disc(cx, cy, rx, ry=None):
    ry = rx if ry is None else ry
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1

def cap_field(p0, p1, r0, r1):
    """distância normalizada ao eixo de uma cápsula; devolve (máscara, nx, ny, nz)."""
    p = np.stack([xx - p0[0], yy - p0[1]], -1).astype(float); d = np.array([p1[0] - p0[0], p1[1] - p0[1]], float)
    t = np.clip((p @ d) / max(d @ d, 1e-6), 0, 1)
    q = p - t[..., None] * d
    r = r0 + (r1 - r0) * t
    dist = np.hypot(q[..., 0], q[..., 1]) / r
    m = dist <= 1
    nx = q[..., 0] / r; ny = q[..., 1] / r; nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
    return m, nx, ny, nz

def smooth_noise(cell, seed):
    r = np.random.default_rng(seed)
    g = r.random((H // cell + 3, W // cell + 3))
    z = ndi.zoom(g, cell, order=1)[:H, :W]
    return z

# luz: sol baixo atrás e um pouco à esquerda (contraluz). x esquerda<0, y cima<0, z para o observador>0.
L = np.array([-0.62, -0.42, -0.38]); L /= np.linalg.norm(L)
SUN = (150, 50)
YH = 62  # horizonte alto (34% da altura): quebra "horizonte no meio"

# ---------------------------------------------------------------- céu (gradiente com dither só nas transições)
sky = yy < YH + 4
dsun = np.hypot((xx - SUN[0]) * 0.55, (yy - SUN[1]) * 1.2)
t = (yy / YH) ** 1.15
glow = np.clip(1 - dsun / 70, 0, 1) ** 1.6
fsky = np.clip(0.06 + 0.72 * t + 0.32 * glow, 0, 1)
qramp(fsky, ['S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6', 'S7'], sky, dither=0.9)
sky_d = sky.copy()   # dither de gradiente do céu: intencional
put(disc(*SUN, 7.5) & sky, 'S7'); put(disc(*SUN, 5.5), 'S8')
# nuvens finas, iluminadas por baixo (contraluz)
for (cx, cy, rx, ry) in [(40, 22, 30, 2.2), (95, 14, 26, 1.8), (205, 30, 34, 2.0), (285, 18, 30, 1.6), (170, 40, 22, 1.4)]:
    c = disc(cx, cy, rx, ry) & sky
    under = c & ~np.roll(c, -1, 0)
    base = 'S2' if cy < 25 else 'S3'
    put(c, base); put(under, 'S5' if cy > 25 else 'S4')
    put(c & (xx < cx - rx * 0.6) & ~under, 'S1' if cy < 25 else 'S2')

# ---------------------------------------------------------------- colina (plano mais distante) + castelo
def hill_top(x):
    return 60 - 30 * np.exp(-((x - 56) / 38.0) ** 2) - 3 * np.exp(-((x - 18) / 10.0) ** 2) + 2 * np.sin(x / 7.0) * np.exp(-((x - 56) / 60.0) ** 2) * 0.5
ht = hill_top(np.arange(W))
plat = np.exp(-((np.arange(W) - 58) / 24.0) ** 4)
ht = ht * (1 - plat) + 33.5 * plat
hill = (yy >= ht[None, :]) & (yy < 70) & (xx < 150)
slope = np.gradient(ht)
# lado da luz (esquerda, encosta subindo) mais claro; névoa cresce perto da base (mistura contínua com o céu)
fog = np.clip((yy - 40) / 26.0, 0, 1)
lit = np.clip(-slope[None, :] * 0.9, -0.4, 0.6)
fh = np.clip(0.42 + 0.35 * lit + 0.45 * fog, 0, 1)
qramp(fh, ['F1', 'F2', 'F3'], hill, dither=0.2)
put(hill & (yy <= ht[None, :] + 1) & (slope[None, :] < -0.15), 'F3')       # crista iluminada pela esquerda
# divisas de campo e sulcos na encosta (1 tom, sem textura pixel a pixel)
for k, y0 in enumerate([48, 56]):
    ln = hill & (np.abs(yy - (y0 + (xx - 56) * 0.08 * (k - 1))) < 0.5) & (yy > ht[None, :] + 3)
    put(ln, 'F1')
for (cx, cy) in [(20, 52), (27, 49), (88, 50), (96, 54), (103, 52), (40, 56)]:   # árvores isoladas simplificadas
    put(disc(cx, cy, 2.2, 1.7), 'F1'); put(disc(cx - 0.7, cy - 0.7, 1.1, 0.8), 'F2')
# trilha subindo ao castelo
for i in range(60):
    tt = i / 59.0
    x = int(round(70 + 14 * math.sin(tt * 6.0) * (1 - tt) - 10 * tt)); y = int(round(58 - 24 * tt))
    if 0 <= y < H: img[y, x] = IDX['F4']

# castelo fortificado no topo
cs = np.zeros((H, W), bool)
def rect(x0, y0, x1, y1):
    return (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
wall = rect(36, 26, 80, 34)
cren = rect(36, 24, 80, 26) & ((xx % 3) != 0)
towers = [(34, 15, 40), (52, 9, 61), (75, 17, 81), (44, 19, 49), (66, 19, 71)]
cs |= wall | cren
tw_masks = []
for (x0, y0, x1) in towers:
    tm = rect(x0, y0, x1, 34) | (rect(x0 - 1, y0 - 2, x1 + 1, y0) & (((xx - x0) % 2) == 0))
    cs |= tm; tw_masks.append((tm, x0, x1, y0))
cs &= yy < ht[None, :] + 5
put(cs, 'F2')
for (tm, x0, x1, y0) in tw_masks:
    put(tm & (xx == x0), 'F3'); put(tm & (xx >= x1 - 2), 'F1')               # luz pela esquerda, sombra à direita
put(wall & (yy == 26), 'F3'); put(wall & (yy >= 32), 'F1')
for (x, y) in [(56, 13), (56, 18), (37, 20), (78, 22), (46, 23), (68, 23), (58, 28), (50, 29), (63, 29)]:
    img[y, x] = IDX['F1']
img[5, 56] = IDX['F0']; img[6, 56] = IDX['F0']; img[5, 57] = IDX['R1']; img[5, 58] = IDX['R1']   # estandarte

# ---------------------------------------------------------------- campos distantes (névoa em gradiente contínuo)
fields = (yy >= 58) & (yy < 96) & ~hill & ~cs
fields |= (yy >= 64) & (yy < 96)
dist_f = np.clip((96 - yy) / 38.0, 0, 1)                    # 1 = horizonte, 0 = perto
pn = smooth_noise(9, 3)
patch = (np.floor((xx + 23 * np.floor(yy / 7.0)) / 23.0) % 3)
ff = np.clip(0.30 + 0.16 * patch / 2 + 0.15 * (pn - 0.5) + 0.55 * dist_f, 0, 1)
qramp(ff, ['G0', 'G1', 'G2', 'G3', 'F3'], fields & (yy < 90), dither=0.4)
# divisas, sebes e árvores com copa (estrutura em escala menor, 1–2 tons)
for k, y0 in enumerate([67, 72, 78, 85]):
    hedge = fields & (np.abs(yy - (y0 + np.sin(xx / (17.0 + 4 * k)) * 1.2)) < 0.5 + 0.15 * k) & (yy < 90)
    put(hedge, 'G0' if y0 > 70 else 'G1')
for (cx, cy, r) in [(160, 66, 2), (178, 64, 1.6), (12, 74, 2.6), (150, 77, 3), (196, 71, 2.4), (300, 68, 2), (35, 82, 3.3), (120, 86, 3.6), (270, 80, 3)]:
    put(disc(cx, cy, r * 1.2, r), 'G0'); put(disc(cx - r * 0.35, cy - r * 0.35, r * 0.6, r * 0.5), 'G2')

# vila no pé da colina: casas com lado de luz/sombra, telhados variados, janelas acesas ao entardecer
houses = [(64, 56, 6, 4), (72, 58, 7, 4), (82, 55, 6, 5), (90, 58, 8, 4), (100, 56, 6, 4), (108, 59, 7, 4), (117, 57, 6, 4),
          (126, 60, 7, 4), (78, 62, 6, 3), (96, 63, 7, 3), (112, 64, 6, 3)]
for i, (x0, y0, w, h) in enumerate(houses):
    body = rect(x0, y0, x0 + w, y0 + h)
    put(body, 'F3'); put(body & (xx == x0), 'F4'); put(body & (xx >= x0 + w - 2), 'F2')
    roof = (yy < y0) & (yy >= y0 - 3) & (np.abs(xx - (x0 + w / 2.0 - 0.5)) <= (w / 2.0 + 0.5) - (y0 - 1 - yy) * 1.0)
    put(roof, 'V1' if i % 2 else 'V0'); put(roof & (xx > x0 + w / 2.0), 'F1')
    put(body & (yy == y0 + h - 1), 'F2')
    if i % 3 != 1:
        img[y0 + 1, x0 + 2] = IDX['S6']
spire = rect(87, 46, 89, 55); put(spire, 'F2'); put(spire & (xx == 87), 'F4'); img[45, 87] = IDX['F1']; img[44, 87] = IDX['F1']

# ---------------------------------------------------------------- meio-campo (prado esmeralda em densidade média)
mid = (yy >= 88) & (yy < 140)
dist_m = np.clip((140 - yy) / 52.0, 0, 1)
cellm = np.where(yy < 104, 2, 3)
n2 = smooth_noise(2, 11); n3 = smooth_noise(3, 12)
tex = np.where(cellm == 2, n2, n3)
fm = np.clip(0.40 + 0.42 * (tex - 0.5) + 0.25 * dist_m - 0.08 * (1 - dist_m), 0, 1)
qramp(fm, ['M0', 'M1', 'M2', 'M3', 'G3'], mid, dither=0.15)
# transição campos -> prado: faixa de dither entre G2 e M2 (só na linha de encontro)
tz = (yy >= 88) & (yy < 94)
put(tz & (BAY < (yy - 87) / 7.0) & (img == IDX['G3']), 'M3')
put(tz & (BAY >= (yy - 87) / 7.0), 'G2')
# tufos: célula cresce com a proximidade (1 px longe, 2 px no meio, 3 px perto)
for _ in range(900):
    y = int(rng.integers(90, 140)); x = int(rng.integers(0, W))
    near = (y - 90) / 50.0
    h = 1 + int(near * 2.5); col = 'M3' if rng.random() < 0.6 else 'M4'
    for k in range(h):
        if 0 <= y - k < H: img[y - k, x] = IDX[col if k == h - 1 else 'M2']
# arbustos e sebe do meio-campo (volume com luz pela esquerda)
for (cx, cy, rx, ry) in [(18, 100, 14, 6), (52, 104, 9, 4), (290, 104, 20, 7), (120, 98, 8, 3), (170, 96, 7, 3)]:
    b = disc(cx, cy, rx, ry)
    nb = np.clip(0.55 - 0.45 * (xx - cx) / rx - 0.35 * (yy - cy) / ry + 0.25 * (smooth_noise(2, int(cx)) - 0.5), 0, 1)
    qramp(nb, ['M0', 'M1', 'M2', 'M3'], b, dither=0.2)
    put(b & ~np.roll(b, 1, 0) & (xx < cx), 'M4')
    put(b & ~np.roll(b, -1, 0), 'M0')
# flores do meio-campo: 1 px, densidade crescente para a frente (o motivo que se repete em escala menor)
FLW = ['R0', 'O0', 'Y1', 'W0', 'V2', 'PK', 'BL2']
for _ in range(520):
    y = int(rng.integers(92, 140)); x = int(rng.integers(0, W))
    if rng.random() < (y - 88) / 52.0:
        img[y, x] = IDX[FLW[int(rng.integers(len(FLW)))]]
for _ in range(90):                                          # pontinhos claros nos campos distantes (mesmo motivo, menor)
    y = int(rng.integers(74, 90)); x = int(rng.integers(0, W))
    if img[y, x] in (IDX['G2'], IDX['G3']): img[y, x] = IDX['F4']

# ---------------------------------------------------------------- caminho: da vila até a beira da árvore, estreitando
ctrl = np.array([(122, 64), (134, 70), (128, 78), (138, 88), (160, 102), (188, 118), (204, 134), (208, 142)], float)
pts = []
for i in range(len(ctrl) - 1):
    for s in np.linspace(0, 1, 40, endpoint=False):
        pts.append(ctrl[i] * (1 - s) + ctrl[i + 1] * s)
pts = np.array(pts)
pts = ndi.gaussian_filter1d(pts, 6, axis=0, mode='nearest')
pmask = np.zeros((H, W), bool); pside = np.zeros((H, W)); ptexy = np.zeros((H, W))
for (px, py) in pts:
    w = 0.6 + ((py - 64) / 78.0) ** 1.3 * 11
    m = (np.abs(yy - py) <= 0.6) & (np.abs(xx - px) <= w)
    pmask |= m; pside[m] = ((xx - px) / max(w, 0.6))[m]
far_p = pmask & (yy < 90)
put(far_p, 'F4'); put(far_p & (pside > 0.4) & (yy > 76), 'F3')
nearp = pmask & (yy >= 90)
fp = np.clip(0.62 - 0.45 * pside + 0.18 * (smooth_noise(2, 21) - 0.5), 0, 1)
qramp(fp, ['P0', 'P1', 'P2', 'P3'], nearp, dither=0.2)
for off in (-0.45, 0.4):                                     # sulcos de carroça
    for (px, py) in pts:
        if py < 96: continue
        w = 0.6 + ((py - 64) / 78.0) ** 1.3 * 11
        x = int(round(px + off * w)); y = int(round(py))
        if 0 <= y < H and pmask[y, x]: img[y, x] = IDX['P1']
# a ponta do caminho some no prado em dither (não chega à borda de baixo)
endz = pmask & (yy >= 136)
put(endz & (BAY < (yy - 135) / 8.0), 'M2')

# ---------------------------------------------------------------- árvore (segundo plano, lado direito)
TX0, TX1, GY = 236, 258, 134                     # tronco e linha de chão do cavaleiro
# sombra projetada da árvore: para a frente e à direita (oposta ao sol), em tons do chão
sh_tree = np.zeros((H, W), bool)
for y in range(GY - 2, H):
    k = (y - GY + 2)
    x0 = TX0 + 4 + k * 0.55; x1 = TX1 + 6 + k * 0.95
    sh_tree[y, int(x0):int(x1)] = True
canopy_sh = disc(292, 150, 40, 14) | disc(250, 146, 30, 8)
gshade = (sh_tree | canopy_sh) & (yy >= GY - 4) & (yy < 140)
lut_dark = {IDX['M3']: 'M1', IDX['M4']: 'M2', IDX['M2']: 'M1', IDX['M1']: 'M0', IDX['G3']: 'M1', IDX['P2']: 'P0', IDX['P3']: 'P1', IDX['P1']: 'P0'}
def darken(mask):
    cur = img.copy()
    for src, dst in lut_dark.items():
        img[mask & (cur == src)] = IDX[dst]
darken(gshade)

trunk = np.zeros((H, W), bool); tn = np.zeros((H, W))
for y in range(40, GY + 2):
    f = (y - 40) / (GY - 40)
    cx = 248 + 3 * math.sin(f * 2.2) - 2 * f
    hw = 7 + 4 * f ** 3
    if y > GY - 6:
        hw += (y - (GY - 6)) * 1.6                # raízes se abrindo
    row = np.abs(xx[y] - cx) <= hw
    trunk[y] = row; tn[y] = (xx[y] - cx) / hw
branch_m, bnx, bny, bnz = cap_field((242, 76), (212, 56), 3.2, 1.5)
branch2, _, _, _ = cap_field((254, 70), (284, 50), 3.0, 1.4)
trunk_all = trunk | branch_m | branch2
ftr = np.clip(0.55 - 0.6 * tn + 0.1 * (smooth_noise(2, 31) - 0.5), 0, 1)
ftr = np.where(branch_m | branch2, np.clip(0.45 - 0.5 * bny, 0, 1), ftr)
qramp(ftr, ['T0', 'T1', 'T2', 'T3'], trunk_all, dither=0.3)
# casca: linhas verticais quebradas no meio do tronco
bark = trunk & (np.abs(np.sin((xx + 2 * np.sin(yy / 5.0)) * 1.1)) > 0.93) & (tn > -0.5) & (tn < 0.7) & (smooth_noise(3, 33) > 0.35)
put(bark, 'T0')
put(trunk & (tn < -0.86), 'T3'); put(trunk & (tn > 0.9), 'OUT')
# oclusão de contato na base
put(trunk & (yy >= GY), 'T0')

# copa: aglomerados com volume, contraluz -> massa escura com recorte quente no alto à esquerda
blobs = [(250, 42, 30, 24), (214, 50, 18, 14), (286, 36, 26, 22), (305, 62, 18, 16), (232, 22, 20, 14), (268, 16, 22, 14),
         (198, 66, 12, 9), (276, 70, 20, 12), (240, 72, 16, 10), (312, 20, 14, 14), (222, 36, 14, 12)]
canopy = np.zeros((H, W), bool); cfield = np.zeros((H, W))
for (cx, cy, rx, ry) in blobs:
    b = disc(cx, cy, rx, ry)
    nx = (xx - cx) / rx; ny = (yy - cy) / ry; nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    val = 0.18 + 0.85 * lam + 0.12 * nz - 0.12 * np.clip(ny, 0, 1)
    cfield[b] = val[b]; canopy |= b
cl = smooth_noise(3, 41) - 0.5                                       # aglomerados de folhas, célula de 3 px
cfield = np.clip(cfield + 0.08 + 0.22 * cl, 0, 1)
qramp(cfield, ['C0', 'C1', 'C2', 'M1', 'M3', 'M4'], canopy, dither=0.2)
edge_c = canopy & ~ndi.binary_erosion(canopy)
put(edge_c & ((xx - 250) * L[0] + (yy - 40) * L[1] > 8) & (smooth_noise(2, 43) > 0.45), 'S6')   # recorte do sol
put(edge_c & ((xx - 250) > 10) & (yy > 50), 'C0')
# frestas de céu na copa
for (cx, cy) in []:
    hole = disc(cx, cy, 1.6, 1.2)
    put(hole, 'S4' if cy > 35 else 'S3')
# galhos no fim da copa
put(trunk_all & (yy < 70) & ~canopy & (yy > 50), 'T1')

# ---------------------------------------------------------------- cavaleiro (camada bones -> peças -> sombreamento)
P = np.array([226.0, 130.0])                  # pelve (base) — chão em y=134
def J(dx, dy):
    return (P[0] + dx, P[1] + dy)
JT = {
    'pelve': J(0, 0), 'fossa': J(4, -19), 'cabeca': J(1.5, -24.5),
    'ombro_f': J(0, -17), 'ombro_t': J(8, -18),
    'cotovelo_f': J(-3, -7), 'pulso_f': J(-11, -10), 'mao_f': J(-13.5, -8.5),
    'cotovelo_t': J(14, -10), 'pulso_t': J(10, -3),
    'quadril': J(0, 0), 'joelho_f': J(-10, -8), 'tornozelo_f': J(-13.3, 3.3),
    'joelho_t': J(-12, -5), 'tornozelo_t': J(-17.5, 4.5),
}
u = 7  # cabeça = 7 px; altura em pé = 7,5 cabeças ≈ 53 px (modo realista, >= 48 px)

pieces = []   # (nome, máscara, nx, ny, nz, rampa, larga)
def add(nome, p0, p1, r0, r1, rampa):
    m, nx, ny, nz = cap_field(p0, p1, r0, r1)
    pieces.append([nome, m, nx, ny, nz, rampa])

STEEL = ['A0', 'A1', 'A2', 'A3', 'A4']
# ordem de profundidade: de trás para a frente
add('braco_sup_t', JT['ombro_t'], JT['cotovelo_t'], 2.3, 1.9, STEEL)
add('antebraco_t', JT['cotovelo_t'], JT['pulso_t'], 1.9, 1.6, STEEL)
add('coxa_t', JT['quadril'], JT['joelho_t'], 3.2, 2.6, STEEL)
add('canela_t', JT['joelho_t'], JT['tornozelo_t'], 2.4, 1.9, STEEL)
add('pe_t', JT['tornozelo_t'], (JT['tornozelo_t'][0] - 4.5, JT['tornozelo_t'][1] + 0.5), 1.9, 1.5, STEEL)
add('tronco', (P[0] + 1, P[1] - 3), (P[0] + 4, P[1] - 15), 5.4, 6.0, STEEL)
add('tabardo', (P[0] - 0.5, P[1] - 2), (P[0] + 2.5, P[1] - 13), 4.6, 4.4, ['B0', 'B1', 'B2'])
add('saia', (P[0] - 1, P[1] - 1), (P[0] - 6, P[1] - 4), 3.4, 2.4, ['B0', 'B1', 'B2'])
add('coxa_f', JT['quadril'], JT['joelho_f'], 3.3, 2.7, STEEL)
add('joelheira_f', JT['joelho_f'], JT['joelho_f'], 2.7, 2.7, STEEL)
add('canela_f', JT['joelho_f'], JT['tornozelo_f'], 2.4, 2.0, STEEL)
add('pe_f', JT['tornozelo_f'], (JT['tornozelo_f'][0] - 5, JT['tornozelo_f'][1] + 1.2), 2.0, 1.6, STEEL)
add('ombreira_t', JT['ombro_t'], JT['ombro_t'], 3.0, 3.0, STEEL)
add('gorjal', JT['fossa'], (JT['fossa'][0] - 1, JT['fossa'][1] - 2.5), 2.2, 1.8, STEEL)
add('braco_sup_f', JT['ombro_f'], JT['cotovelo_f'], 2.4, 2.0, STEEL)
add('ombreira_f', (JT['ombro_f'][0] + 0.5, JT['ombro_f'][1] - 0.5), JT['ombro_f'], 3.4, 3.4, STEEL)
add('cotoveleira_f', JT['cotovelo_f'], JT['cotovelo_f'], 2.2, 2.2, STEEL)
add('antebraco_f', JT['cotovelo_f'], JT['pulso_f'], 2.0, 1.7, STEEL)
add('manopla_f', JT['pulso_f'], JT['mao_f'], 1.8, 1.6, STEEL)
add('cabeca', (JT['cabeca'][0], JT['cabeca'][1] - 0.4), (JT['cabeca'][0], JT['cabeca'][1] + 0.4), 3.3, 3.3, ['K0', 'K1', 'K2', 'S6'])

label = np.full((H, W), -1, int)
for i, pc in enumerate(pieces):
    label[pc[1]] = i

def l_corners(m):
    e = m & ~ndi.binary_erosion(m)
    out = np.zeros_like(m)
    for (dy1, dx1), (dy2, dx2) in [((0, 1), (1, 0)), ((0, 1), (-1, 0)), ((0, -1), (1, 0)), ((0, -1), (-1, 0))]:
        n1 = np.roll(np.roll(e, -dy1, 0), -dx1, 1); n2 = np.roll(np.roll(e, -dy2, 0), -dx2, 1)
        dg = np.roll(np.roll(e, -(dy1 + dy2), 0), -(dx1 + dx2), 1)
        out |= e & n1 & n2 & ~dg
    return out
for _ in range(3):                       # limpeza de doubles na borda da silhueta antes de sombrear e contornar
    lc = l_corners(label >= 0)
    label[lc] = -1
kmask = label >= 0

# capacete caído ao lado do quadril (detalhe narrativo), mão de trás apoiada nele
HC = (P[0] + 11.5, P[1] + 1.2)
helm_m, hnx, hny, hnz = cap_field((HC[0] - 1, HC[1]), (HC[0] + 1, HC[1]), 3.8, 3.8)
helm_m &= yy <= GY + 1
# espada encostada no tronco
sword_blade = np.zeros((H, W), bool)
for k in range(24):
    x = int(round(247 - k * 0.18)); y = GY - 1 - k
    sword_blade[y, x] = True
    if k < 20: sword_blade[y, x + 1] = True
sword_x = int(round(247 - 24 * 0.18))

# sombra projetada do cavaleiro e do capacete: para a frente e à direita, no tom do chão
ksh = np.zeros((H, W), bool)
for y in range(GY - 3, GY + 7):
    k = y - (GY - 3)
    ksh[y, int(P[0] - 18 + k * 0.8):int(P[0] + 18 + k * 1.2)] = True
darken(ksh & ~trunk)
darken(ksh & (yy >= GY) & ~trunk)

# espada (atrás do cavaleiro, na frente do tronco); peça fina: 2 tons
put(sword_blade, 'A3'); put(sword_blade & (xx == np.roll(xx, 0, 1)) & (np.roll(sword_blade, 1, 1) & sword_blade), 'A2')
img[GY - 25, sword_x - 2:sword_x + 3] = IDX['Y1']
img[GY - 28:GY - 25, sword_x] = IDX['T2']; img[GY - 29, sword_x] = IDX['Y1']

# capacete (aço, volume com luz pela esquerda) + viseira
lamh = np.clip(hnx * L[0] + hny * L[1] + hnz * L[2], 0, 1)
fhelm = np.clip(0.35 + 0.8 * lamh + 0.3 * hnz + 0.2 * np.clip(-hny, 0, 1), 0, 1)
qramp(fhelm, STEEL, helm_m)
helm_edge = helm_m & ~ndi.binary_erosion(helm_m)
put(helm_edge & (hnx * L[0] + hny * L[1] <= 0.1), 'OUT'); put(helm_edge & (hnx * L[0] + hny * L[1] > 0.1), 'A0')
visor = (yy == int(HC[1])) & (xx >= int(HC[0]) - 3) & (xx <= int(HC[0]))
put(visor & helm_m, 'OUT')
img[int(HC[1]) - 2, int(HC[0]) - 3] = IDX['A4']                                   # brilho especular

# sombreamento das peças do cavaleiro: campo contínuo por peça, quantizado na rampa da peça
for i, (nome, m, nx, ny, nz, rampa) in enumerate(pieces):
    vis = label == i
    if not vis.any():
        continue
    lam = np.clip(nx * L[0] + ny * L[1] + nz * L[2], 0, 1)
    f = 0.26 + 0.85 * lam + 0.30 * nz + 0.18 * np.clip(-ny, 0, 1) - 0.22 * np.clip(ny, 0, 1)   # sol de recorte + céu refletido
    if nome.endswith('_t'):
        f = f - 0.2                                        # membro de trás: um degrau abaixo (separa da frente)
    larg = min(np.ptp(np.where(vis)[1]) + 1, np.ptp(np.where(vis)[0]) + 1)
    if rampa is STEEL:
        if larg < 6:                                      # peça fina: no máximo 2 tons (base + recorte)
            base, luz = ('A1', 'A3') if nome.endswith('_t') else ('A2', 'A4')
            qramp(np.where(lam > 0.3, 1.0, 0.0), [base, luz], vis)
        else:
            qramp(np.clip(f, 0, 1), ['A0', 'A1', 'A2', 'A3', 'A4'], vis, dither=0)
    elif nome == 'cabeca':
        pass
    else:
        qramp(np.clip(f * 0.9, 0, 1), rampa, vis)

# tabardo: brasão (cruz dourada) e barra
tb = pieces[[p[0] for p in pieces].index('tabardo')]
tbv = label == [p[0] for p in pieces].index('tabardo')
tcx, tcy = int(P[0] + 1), int(P[1] - 8)
for (x, y) in [(tcx, tcy - 1), (tcx, tcy), (tcx, tcy + 1), (tcx - 1, tcy), (tcx + 1, tcy)]:
    if tbv[y, x]: img[y, x] = IDX['Y1']
# cinto de couro
belt = (label >= 0) & (np.abs(yy - (P[1] - 3)) < 0.6) & np.isin(label, [[p[0] for p in pieces].index(n) for n in ('tronco', 'tabardo')])
put(belt, 'T2'); img[int(P[1] - 3), int(P[0])] = IDX['Y1']

# cabeça em perfil virada para a esquerda (olhando o castelo): cabelo e barba grisalhos, olho, nariz
hi = [p[0] for p in pieces].index('cabeca')
HEAD = ["..ooooo.",
        ".oHHhhdo",
        "oHhhhhdo",
        "Kskkhhdo",
        "Kekkhddo",
        "skkkKdo.",
        "KbbkKdo.",
        ".KbbBo..",
        "..KBo..."]
HMAP = {'o': 'OUT', 'H': 'H2', 'h': 'H1', 'd': 'H0', 's': 'K2', 'k': 'K1', 'K': 'K0', 'e': 'OUT', 'b': 'H1', 'B': 'H0'}
hcx, hcy = JT['cabeca']
label[label == hi] = -1; kmask = label >= 0
hx0, hy0 = int(round(hcx - 4)), int(round(hcy - 4))
for r, row in enumerate(HEAD):
    for c, ch in enumerate(row):
        if ch != '.':
            img[hy0 + r, hx0 + c] = IDX[HMAP[ch]]; label[hy0 + r, hx0 + c] = hi
head_px = label == hi
kmask = label >= 0

# contorno seletivo: borda voltada para a luz = tom mais escuro da própria rampa; sombra/baixo = cor de contorno
sil = kmask.copy()
edge = sil & ~ndi.binary_erosion(sil)
gy_, gx_ = np.gradient(ndi.gaussian_filter(sil.astype(float), 1.0))
facing = (-gx_) * L[0] + (-gy_) * L[1]        # normal de saída = -gradiente
for i, pc in enumerate(pieces):
    if i == hi:
        continue
    e = edge & (label == i)
    put(e & (facing > 0.02), pc[5][0])
    put(e & (facing <= 0.02), 'OUT')
# separação entre peças sobrepostas de grupos diferentes (braço sobre perna, perna sobre perna): linha interna
GRUPO = {'braco_sup_f': 'bf', 'ombreira_f': 'bf', 'cotoveleira_f': 'bf', 'antebraco_f': 'bf', 'manopla_f': 'bf',
         'coxa_f': 'pf', 'joelheira_f': 'pf', 'canela_f': 'pf', 'pe_f': 'pf',
         'coxa_t': 'pt', 'canela_t': 'pt', 'pe_t': 'pt', 'braco_sup_t': 'bt', 'antebraco_t': 'bt',
         'tronco': 'tr', 'gorjal': 'tr', 'ombreira_t': 'tr', 'tabardo': 'tb', 'saia': 'tb', 'cabeca': 'hd'}
grp = np.full((H, W), '', object)
for i, pc in enumerate(pieces):
    grp[label == i] = GRUPO[pc[0]]
lab0 = label.copy()
for i, pc in enumerate(pieces):
    if pc[5] is not STEEL:
        continue
    mine = (lab0 == i) & ~edge
    g = GRUPO[pc[0]]
    sep = np.zeros_like(mine)
    for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        nl = np.roll(np.roll(lab0, dy, 0), dx, 1); ng = np.roll(np.roll(grp, dy, 0), dx, 1)
        sep |= (nl >= 0) & (nl < i) & (ng != g)
    put(mine & sep, 'A0')
# brilhos especulares pontuais no aço (recorte do sol nos pontos mais curvos voltados à luz)
for nome in ('ombreira_f', 'joelheira_f', 'tronco', 'cotoveleira_f'):
    i = [p[0] for p in pieces].index(nome); vis = (label == i) & ~edge
    if vis.any():
        lam = pieces[i][2] * L[0] + pieces[i][3] * L[1] + pieces[i][4] * L[2]
        lam = np.where(vis, lam, -9)
        y, x = np.unravel_index(np.argmax(lam), lam.shape)
        img[y, x] = IDX['S8']

# helmet flowers: o capacete virou vaso — capim e flores do campo saindo pela viseira e pela nuca
hx, hy = int(HC[0]), int(HC[1])
for (x, y, c) in [(hx - 4, hy - 1, 'M3'), (hx - 5, hy - 2, 'M3'), (hx - 5, hy - 3, 'PK'), (hx - 6, hy - 3, 'PK'), (hx - 5, hy - 4, 'Y1'),
                  (hx - 3, hy - 4, 'M4'), (hx - 3, hy - 5, 'W0'), (hx + 3, hy - 3, 'M3'), (hx + 4, hy - 4, 'M3'), (hx + 4, hy - 5, 'BL2'),
                  (hx - 4, hy, 'M2'), (hx - 6, hy - 1, 'M2'), (hx - 4, hy - 2, 'M3'), (hx - 4, hy - 3, 'M3'), (hx - 4, hy - 5, 'R0'),
                  (hx - 3, hy - 6, 'R0'), (hx - 5, hy - 5, 'R0'), (hx - 4, hy - 6, 'Y1'), (hx - 6, hy - 4, 'PK'), (hx - 2, hy - 5, 'M4')]:
    img[y, x] = IDX[c]
# mão de trás apoiada no capacete (desenhada por cima)
put(disc(JT['pulso_t'][0], JT['pulso_t'][1] - 0.3, 1.7, 1.4), 'A1'); img[int(JT['pulso_t'][1]) - 1, int(JT['pulso_t'][0]) - 1] = IDX['A3']

# grama na frente da pelve e dos pés (o peso afunda o capim) + oclusão de contato
for x in range(int(P[0]) - 22, int(P[0]) + 18):
    if rng.random() < 0.55:
        h = int(rng.integers(1, 3))
        for k in range(h):
            yb = GY + 1 - k
            img[yb, x] = IDX['M3' if k == h - 1 and rng.random() < 0.5 else 'M1']
put((yy == GY + 1) & (xx > P[0] - 6) & (xx < P[0] + 15), 'E1')

# ---------------------------------------------------------------- primeiro plano: campo florido, grama esmeralda
fg = yy >= 138
dist_g = np.clip((yy - 138) / 42.0, 0, 1)                     # 0 = começo do primeiro plano, 1 = borda de baixo
n3b = smooth_noise(3, 51)
fgf = np.clip(0.74 + 0.5 * (n3b - 0.5) - 0.45 * dist_g, 0, 1)
qramp(fgf, ['E0', 'E1', 'M1', 'M2', 'M3'], fg, dither=0.15)
# sombra projetada da árvore e do cavaleiro entra no primeiro plano
fsh = (sh_tree | canopy_sh) & fg
cur = img.copy()
for src, dst in {IDX['M3']: 'M1', IDX['M2']: 'M1', IDX['M1']: 'E1', IDX['E1']: 'E0'}.items():
    img[fsh & (cur == src)] = IDX[dst]
# folhas de capim: maiores perto, pontas acesas pelo contraluz
for _ in range(2600):
    y = int(rng.integers(139, H)); x = int(rng.integers(0, W))
    near = (y - 138) / 42.0
    h = 2 + int(near * 6 + rng.integers(0, 2)); lean = rng.choice([-1, 0, 0, 1])
    shade = fsh[y, x]
    for k in range(h):
        yk = y - k; xk = x + (lean if k > h * 0.6 else 0)
        if 0 <= yk < H and 0 <= xk < W:
            if k == h - 1:
                c = 'M2' if shade else ('E5' if rng.random() < 0.35 else 'M4')
            elif k >= h - 2:
                c = 'M1' if shade else 'M3'
            else:
                c = 'E1' if shade else 'M1'
            img[yk, xk] = IDX[c]
# flores: cruz de 3x3 perto, 2x2 no meio, 1 px no começo do plano; cores misturadas sem padrão
FL = [('R0', 'Y1'), ('O0', 'R1'), ('Y1', 'O0'), ('W0', 'Y1'), ('V2', 'Y1'), ('PK', 'W0'), ('BL', 'W0'), ('BL2', 'Y1'), ('R0', 'R1')]
for _ in range(420):
    y = int(rng.integers(140, H)); x = int(rng.integers(2, W - 2))
    if rng.random() > 0.35 + 0.65 * (y - 138) / 42.0:
        continue
    pet, cen = FL[int(rng.integers(len(FL)))]
    near = (y - 138) / 42.0
    if near > 0.55:
        for (dx, dy) in [(0, -1), (-1, 0), (1, 0), (0, 1)]:
            img[y + dy if y + dy < H else y, x + dx] = IDX[pet]
        img[y, x] = IDX[cen]
        if y + 2 < H: img[y + 2, x] = IDX['M1']
    elif near > 0.22:
        img[y, x] = IDX[pet]; img[y, x + 1] = IDX[pet]; img[y - 1, x] = IDX[pet]; img[y - 1, x + 1] = IDX[cen]
    else:
        img[y, x] = IDX[pet]
# pétalas levadas pelo vento? não: um único detalhe narrativo (o capacete-vaso). Vinheta escura na borda de baixo
put((yy >= H - 2) & (BAY < 0.5), 'E0')

# ---------------------------------------------------------------- limpeza: pixels órfãos em área plana (fora do cavaleiro)
def orphans(a):
    c = a
    same = np.zeros(a.shape, int)
    for dy, dx in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
        same += np.roll(np.roll(c, dy, 0), dx, 1) == c
    nb = np.roll(c, 1, 0)
    flat = (np.roll(c, -1, 0) == nb) & (np.roll(c, 1, 1) == nb) & (np.roll(c, -1, 1) == nb)
    o = (same == 0) & flat
    o[0] = o[-1] = False; o[:, 0] = o[:, -1] = False
    return o, nb
o, nb = orphans(img)
KEEP = [IDX[k] for k in ('R0', 'R1', 'O0', 'Y1', 'W0', 'V2', 'PK', 'BL', 'BL2', 'M4', 'E5', 'S6', 'S8', 'F4')]
protect = kmask | ndi.binary_dilation(helm_m, iterations=3) | ndi.binary_dilation(sword_blade, iterations=2) | np.isin(img, KEEP)
protect |= ndi.binary_dilation(kmask, iterations=1)
o &= ~protect
img[o] = nb[o]

# ---------------------------------------------------------------- saída
rgb = RGB[img]
Image.fromarray(rgb).save(OUT / 'cena.png')
Image.fromarray(rgb).resize((W * 4, H * 4), Image.NEAREST).save(OUT / 'cena_x4.png')

# ---------------------------------------------------------------- camada bones: overlay + medidas da pose
def ang(a, b, c):
    v1 = np.subtract(a, b); v2 = np.subtract(c, b)
    return round(math.degrees(math.acos(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)))), 1)
def ln(a, b):
    return round(float(np.linalg.norm(np.subtract(a, b))), 1)
bones = [('pelve', 'fossa'), ('fossa', 'cabeca'), ('ombro_f', 'cotovelo_f'), ('cotovelo_f', 'pulso_f'), ('ombro_t', 'cotovelo_t'),
         ('cotovelo_t', 'pulso_t'), ('quadril', 'joelho_f'), ('joelho_f', 'tornozelo_f'), ('quadril', 'joelho_t'), ('joelho_t', 'tornozelo_t'),
         ('ombro_f', 'ombro_t')]
x0, y0, x1, y1 = 196, 92, 256, 140
S = 6
crop = Image.fromarray(rgb[y0:y1, x0:x1]).resize(((x1 - x0) * S, (y1 - y0) * S), Image.NEAREST).convert('RGB')
from PIL import ImageDraw
dr = ImageDraw.Draw(crop)
def sc(p):
    return ((p[0] - x0 + 0.5) * S, (p[1] - y0 + 0.5) * S)
# linha de ação (pelve -> fossa -> cabeça) em amarelo, ossos em magenta, juntas em ciano
dr.line([sc(JT['pelve']), sc(J(2.5, -10)), sc(JT['fossa']), sc(JT['cabeca'])], fill=(255, 230, 0), width=3)
for a, b in bones:
    dr.line([sc(JT[a]), sc(JT[b])], fill=(255, 0, 200), width=2)
for k, p in JT.items():
    q = sc(p); dr.ellipse([q[0] - 4, q[1] - 4, q[0] + 4, q[1] + 4], outline=(0, 255, 255), width=2)
dr.line([sc((x0, GY + 0.5)), sc((x1, GY + 0.5))], fill=(0, 255, 0), width=1)
dr.line([sc((TX0 - 0.5, y0)), sc((TX0 - 0.5, GY))], fill=(0, 255, 0), width=1)
crop.save(OUT / 'ossos_x4.png')

# contatos: medidos nas máscaras
torso_i = [p[0] for p in pieces].index('tronco')
tm = label == torso_i
trunk_left_at = {y: int(np.where(trunk[y])[0].min()) for y in range(int(P[1] - 18), int(P[1] - 6))}
gap_costas = min(trunk_left_at[y] - (np.where(kmask[y])[0].max() if kmask[y].any() else -99) for y in trunk_left_at)
pe_f = label == [p[0] for p in pieces].index('pe_f')
pe_t = label == [p[0] for p in pieces].index('pe_t')
pelv_low = int(np.where(kmask[:, int(P[0])])[0].max())
forearm_knee = ln(JT['pulso_f'], JT['joelho_f'])
info = {
    'cabeca_px': u, 'altura_em_pe_px': round(7.5 * u, 1),
    'angulos': {'joelho_f': ang(JT['quadril'], JT['joelho_f'], JT['tornozelo_f']), 'joelho_t': ang(JT['quadril'], JT['joelho_t'], JT['tornozelo_t']),
                'cotovelo_f': ang(JT['ombro_f'], JT['cotovelo_f'], JT['pulso_f']), 'cotovelo_t': ang(JT['ombro_t'], JT['cotovelo_t'], JT['pulso_t']),
                'quadril_f (tronco x coxa)': ang(JT['fossa'], JT['pelve'], JT['joelho_f']),
                'inclinacao_coluna_graus': round(math.degrees(math.atan2(JT['fossa'][0] - P[0], P[1] - JT['fossa'][1])), 1)},
    'segmentos_px': {'pelve-fossa': ln(JT['pelve'], JT['fossa']), 'coxa_f': ln(JT['quadril'], JT['joelho_f']), 'canela_f': ln(JT['joelho_f'], JT['tornozelo_f']),
                     'coxa_t': ln(JT['quadril'], JT['joelho_t']), 'canela_t': ln(JT['joelho_t'], JT['tornozelo_t']),
                     'braco_f': ln(JT['ombro_f'], JT['cotovelo_f']), 'antebraco_f': ln(JT['cotovelo_f'], JT['pulso_f']),
                     'braco_t': ln(JT['ombro_t'], JT['cotovelo_t']), 'antebraco_t': ln(JT['cotovelo_t'], JT['pulso_t']),
                     'largura_ombros_aparente': ln(JT['ombro_f'], JT['ombro_t'])},
    'canon_px': {'pelve-fossa (4u - 1,33u)': round((4 - 1.333) * u, 1), 'coxa (2u)': 2 * u, 'canela ate tornozelo (~1,7u)': round(1.7 * u, 1),
                 'braco (~1,5u)': round(1.5 * u, 1), 'antebraco (~1,25u)': round(1.25 * u, 1), 'ombros (2u, 3/4 encurta)': 2 * u},
    'contatos': {'pelve_y_mais_baixo': pelv_low, 'chao_y': GY, 'folga_costas_tronco_px': int(gap_costas),
                 'pe_f_y_max': int(np.where(pe_f)[0].max()), 'pe_t_y_max': int(np.where(pe_t)[0].max()),
                 'pulso_f_ate_joelho_f_px': forearm_knee,
                 'mao_t_no_capacete_px': round(float(JT['pulso_t'][1] - (HC[1] - 3.8)), 1)},
}
(OUT / 'ossos.json').write_text(json.dumps(info, ensure_ascii=False, indent=1))
print(json.dumps(info, ensure_ascii=False))
print('cores distintas:', len(np.unique(img)), 'de', len(PAL), 'na paleta')
