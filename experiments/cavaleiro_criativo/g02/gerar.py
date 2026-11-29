"""Cavaleiro escorado na árvore — g02 (criatividade alta, roteiro escolhido: Variante 1).

Gera miniaturas.png (4 roteiros, silhueta + 4 valores), cena.png (320x180, paleta mestre, opaca) e cena_x4.png.
Uso: pixely/.venv/bin/python -I gerar.py
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(102)

# ---------------------------------------------------------------- paleta mestre (64 cores)
PAL = [
    ('OUT', (28, 24, 44)),
    # céu e nuvens
    ('S0', (82, 128, 190)), ('S1', (104, 150, 206)), ('S2', (146, 184, 220)), ('S3', (184, 202, 214)),
    ('C0', (236, 222, 200)), ('C1', (176, 184, 208)),
    # plano distante: serra, colina, castelo, vila, campos
    ('R0', (150, 176, 196)),
    ('H0', (130, 162, 166)), ('H1', (152, 180, 170)),
    ('V0', (156, 166, 184)), ('V1', (188, 190, 190)), ('V2', (160, 120, 112)), ('V3', (190, 144, 120)),
    ('K3', (130, 142, 168)),
    ('P0', (132, 170, 140)), ('P1', (150, 184, 146)),
    # caminho perto
    ('D2', (112, 82, 64)), ('D3', (158, 118, 84)), ('D4', (196, 158, 110)), ('D5', (226, 196, 144)),
    # grama esmeralda (rampa com hue-shift: sombra puxa ao azul, luz ao amarelo)
    ('G0', (14, 50, 52)), ('G1', (16, 84, 70)), ('G2', (24, 122, 84)), ('G3', (46, 160, 96)),
    ('G4', (80, 198, 116)), ('G5', (152, 224, 122)),
    # flores
    ('FR0', (150, 30, 52)), ('FR1', (228, 58, 64)),
    ('FO0', (190, 92, 30)), ('FO1', (248, 152, 48)),
    ('FY0', (200, 160, 32)), ('FY1', (252, 222, 82)),
    ('FW0', (178, 188, 210)), ('FW1', (244, 240, 228)),
    ('FV0', (92, 52, 142)), ('FV1', (160, 100, 210)),
    ('FB0', (40, 70, 160)), ('FB1', (84, 134, 232)),
    # copa
    ('L0', (14, 40, 46)), ('L1', (22, 72, 60)), ('L2', (36, 108, 64)), ('L3', (82, 148, 64)), ('L4', (164, 190, 84)),
    # casca / couro / cabelo
    ('B0', (36, 26, 36)), ('B1', (66, 44, 48)), ('B2', (100, 68, 58)), ('B3', (142, 100, 72)), ('B4', (188, 142, 92)),
    # aço
    ('M0', (32, 38, 60)), ('M1', (62, 74, 102)), ('M2', (100, 116, 144)), ('M3', (150, 168, 190)),
    ('M4', (208, 220, 230)), ('M5', (255, 250, 236)),
    # tabardo laranja
    ('T0', (112, 40, 32)), ('T1', (166, 66, 34)), ('T2', (212, 106, 42)), ('T3', (242, 154, 72)),
    # pele
    ('SK0', (124, 68, 60)), ('SK1', (180, 112, 86)), ('SK2', (224, 162, 122)),
    # carta
    ('PA0', (194, 184, 170)), ('PA1', (242, 234, 214)),
]
NOMES = [n for n, _ in PAL]
I = {n: i for i, n in enumerate(NOMES)}
RGB = np.array([c for _, c in PAL], np.uint8)
assert len(set(map(tuple, RGB.tolist()))) == len(PAL)

yy, xx = np.mgrid[0:H, 0:W].astype(float)
img = np.full((H, W), I['S0'], int)
LUZ = np.array([0.55, -0.62, 0.56]); LUZ /= np.linalg.norm(LUZ)   # alto à DIREITA (padrão quebrado)
L2 = LUZ[:2] / np.linalg.norm(LUZ[:2])


# ---------------------------------------------------------------- primitivas
def capsula(p0, p1, r):
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0
    t = np.clip(((xx - x0) * dx + (yy - y0) * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
    return (xx - (x0 + t * dx)) ** 2 + (yy - (y0 + t * dy)) ** 2 <= r * r


def elipse(cx, cy, rx, ry):
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1.0


def poligono(pts):
    im = Image.new('L', (W, H), 0)
    ImageDraw.Draw(im).polygon([(float(x), float(y)) for x, y in pts], fill=1)
    return np.array(im, bool)


def campo_volume(mask, suave=1.0):
    """Normal de uma forma inflada a partir da borda (campo contínuo), luz de LUZ."""
    d = ndi.distance_transform_edt(mask)
    h = np.sqrt(d)
    h = ndi.gaussian_filter(h, suave) * mask
    gy, gx = np.gradient(h)
    n = np.stack([-gx, -gy, np.full_like(gx, 0.55)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n @ LUZ


def lin_luz(mask):
    ys, xs = np.nonzero(mask)
    cx, cy = xs.mean(), ys.mean(); tam = max(np.ptp(xs), np.ptp(ys), 1)
    return ((xx - cx) * L2[0] + (yy - cy) * L2[1]) / tam


def quant_rank(v, mask, rampa, fracs):
    """Quantiza o campo v nos tons da rampa com a distribuição de tons fracs (escuro -> claro)."""
    out = np.zeros(mask.shape, int)
    vals = v[mask]
    if vals.size == 0:
        return out
    cortes = np.quantile(vals, np.cumsum(fracs)[:-1])
    k = np.searchsorted(cortes, vals, side='right')
    out[mask] = np.array([I[r] for r in rampa])[k]
    return out


def pintar(mask, idx):
    img[mask] = idx[mask] if isinstance(idx, np.ndarray) else idx


# ---------------------------------------------------------------- luz em manchas (sol entre as folhas)
sombra_copa = elipse(238, 162, 88, 20) | elipse(292, 138, 46, 28) | elipse(258, 112, 36, 46)
manchas = np.zeros((H, W), bool)
for _ in range(46):
    cx, cy = rng.uniform(150, 320), rng.uniform(80, 182)
    manchas |= elipse(cx, cy, rng.uniform(2, 6.5), rng.uniform(1.2, 3.2))
for (cx, cy, rx, ry) in [(268, 120, 8, 5), (247, 140, 7, 4.5), (256, 99, 4, 3), (291, 121, 3, 2.5),
                         (198, 156, 4, 3), (276, 136, 3, 2.5), (282, 150, 5, 2.5)]:
    manchas |= elipse(cx, cy, rx, ry)
sol = (~sombra_copa) | manchas            # 1 = sol direto


# ---------------------------------------------------------------- céu
ceu = (yy / 108.0) + 0.18 * (xx / W) + 0.035 * np.sin(xx / 17.0 + yy / 9.0)
img[:] = np.array([I['S0'], I['S1'], I['S2'], I['S3']])[np.digitize(ceu, [0.32, 0.6, 0.83])]
# nuvens: massas, luz da direita
for (cx, cy, s) in [(40, 22, 1.0), (128, 14, 0.8), (178, 34, 0.6)]:
    nuvem = np.zeros((H, W), bool)
    for (dx, dy, r) in [(-14, 3, 6), (-6, -1, 8), (4, -3, 9), (13, 1, 7), (21, 4, 5), (-20, 5, 4)]:
        nuvem |= elipse(cx + dx * s * 1.2, cy + dy * s, r * s * 1.3, r * s * 0.8)
    nuvem &= yy <= cy + 5 * s
    lado = ((xx - cx) * 0.6 - (yy - cy) * 1.4) > -2 * s
    img[nuvem] = I['C1']; img[nuvem & lado] = I['C0']

# ---------------------------------------------------------------- serra distante e colina
serra = yy >= 94 + 3 * np.sin(xx / 23.0) + 2 * np.sin(xx / 7.3 + 1)
img[serra & (xx > 140)] = I['R0']
y_col = 104 - 46 * np.exp(-(np.abs(xx - 92) / 60.0) ** 3)
colina = yy >= y_col
img[colina] = I['H0']
lado_luz = (xx - 92) * 0.9 + (y_col - yy) * 0.0 + 6 * np.sin(yy / 6.0) > -18
img[colina & lado_luz] = I['H1']
# bosques na encosta (massas de 2 tons, sem textura)
for (cx, cy, rx, ry) in [(40, 92, 7, 4), (150, 90, 9, 4), (128, 80, 5, 3), (24, 98, 6, 3)]:
    b = elipse(cx, cy, rx, ry) & colina
    img[b] = I['H0']
    img[b & ((xx - cx) * 0.7 - (yy - cy) > 1)] = I['H1']

# ---------------------------------------------------------------- castelo fortificado no topo
def ret(x0, y0, x1, y1):
    return (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)

def bloco(x0, y0, x1, y1, ameias=True, frac_sombra=0.4):
    m = ret(x0, y0, x1, y1)
    if ameias:
        m |= ret(x0, y0 - 2, x1, y0) & (((xx - x0) // 2) % 2 == 0)
    img[m] = I['V1']
    xs = x0 + (x1 - x0) * frac_sombra
    img[m & (xx < xs)] = I['V0']
    return m

base = 61
bloco(66, 51, 120, base + 2, frac_sombra=0.3)            # muralha
bloco(62, 42, 70, base + 2)                              # torre esquerda
bloco(114, 42, 122, base + 2)                            # torre direita
bloco(84, 32, 102, base)                                 # torre de menagem
bloco(97, 24, 103, 33, ameias=False)                     # torre alta
# telhados cônicos
for (x0, x1, yb, hgt) in [(61, 71, 42, 7), (113, 123, 42, 7), (96, 104, 24, 8)]:
    tri = poligono([(x0, yb), (x1, yb), ((x0 + x1) / 2, yb - hgt)])
    img[tri] = I['V2']; img[tri & (xx >= (x0 + x1) / 2)] = I['V3']
# portão, janelas e bandeira
img[ret(91, 55, 96, base + 2)] = I['K3']
img[ret(92, 54, 95, 55)] = I['K3']
for (x, y) in [(65, 47), (117, 47), (88, 38), (92, 38), (96, 38), (99, 28)]:
    img[ret(x, y, x + 1, y + 2)] = I['K3']
img[ret(100, 13, 101, 17)] = I['K3']
img[ret(101, 13, 104, 15)] = I['V3']

# ---------------------------------------------------------------- campos ao pé da colina
y_campo = 103 + 1.5 * np.sin(xx / 13.0)
campo = yy >= y_campo
faixa = ((yy + 0.22 * xx + 2 * np.sin(xx / 21.0)) // 5).astype(int) % 3
img[campo] = np.where(faixa == 1, I['P1'], I['P0'])[campo]
img[campo & (faixa == 2)] = I['H1']

# ---------------------------------------------------------------- vila ao pé da colina
casas = [(34, 104, 6, 4), (42, 103, 7, 5), (51, 105, 5, 3), (58, 102, 8, 5), (68, 104, 6, 4), (76, 103, 7, 4),
         (86, 105, 6, 3), (104, 104, 7, 4), (113, 102, 6, 5), (122, 104, 7, 4), (131, 103, 5, 3), (139, 105, 6, 4)]
for (cx, yb, w, h) in casas:
    x0 = cx; x1 = cx + w
    parede = ret(x0, yb - h, x1, yb)
    img[parede] = I['V1']; img[parede & (xx < x0 + max(2, w // 3))] = I['V0']
    th = 2 + (w > 6)
    telh = poligono([(x0 - 0.5, yb - h), (x1 - 0.5, yb - h), (x0 + w / 2 - 0.5, yb - h - th - 0.5)])
    img[telh] = I['V2']; img[telh & (xx >= x0 + w / 2 - 0.5)] = I['V3']
    img[ret(x0 + w - 3, yb - 2, x0 + w - 2, yb)] = I['V0']       # porta
# igreja com campanário
img[ret(94, 93, 99, 104)] = I['V1']; img[ret(94, 93, 96, 104)] = I['V0']
tri = poligono([(93.5, 93), (98.5, 93), (96, 86)]); img[tri] = I['V2']; img[tri & (xx >= 96)] = I['V3']
for (cx, cy, rx, ry) in [(49, 101, 3, 2.5), (84, 101, 3, 2.5), (101, 103, 2.5, 2), (128, 101, 3, 2.5), (146, 103, 3, 2)]:
    b = elipse(cx, cy, rx, ry); img[b] = I['H0']; img[b & (xx >= cx)] = I['H1']

# ---------------------------------------------------------------- prado do plano médio
y_prado = 116 + 2.5 * np.sin(xx / 31.0) + 1.5 * np.sin(xx / 11.0)
prado = yy >= y_prado
img[prado] = I['G3']
dist = np.clip((yy - 116) / 50.0, 0, 1)        # 0 longe, 1 perto
img[prado & (yy < y_prado + 3)] = I['G4']       # borda do prado iluminada
# tufos (aglomerados de 3–5 px)
for _ in range(420):
    x, y = int(rng.uniform(0, W)), int(rng.uniform(118, 166))
    if not prado[y, x]:
        continue
    d = (y - 116) / 50.0
    if rng.random() > 0.35 + 0.65 * d:
        continue
    img[y, x] = I['G4']
    if y - 1 >= 0: img[y - 1, x] = I['G4']
    if x + 1 < W: img[y, x + 1] = I['G4']
    if y + 1 < H: img[y + 1, x] = I['G2']
    if y + 1 < H and x - 1 >= 0: img[y + 1, x - 1] = I['G2']

# ---------------------------------------------------------------- caminho até a vila (entra pela lateral, não pela base)
P = np.array([(206, 163), (150, 146), (176, 121), (121, 106)], float)
ts = np.linspace(0, 1, 400)
B = ((1 - ts) ** 3)[:, None] * P[0] + (3 * (1 - ts) ** 2 * ts)[:, None] * P[1] + \
    (3 * (1 - ts) * ts ** 2)[:, None] * P[2] + (ts ** 3)[:, None] * P[3]
larg = 15 * (1 - ts) ** 1.6 + 1.2
caminho = np.zeros((H, W), bool); borda_c = np.zeros((H, W), bool); sulco = np.zeros((H, W), bool)
for (cx, cy), w, t in zip(B, larg, ts):
    caminho |= elipse(cx, cy, w / 2 + 0.3, max(w / 5, 0.7))
for (cx, cy), w, t in zip(B, larg, ts):
    if w > 6:
        sulco |= elipse(cx - w * 0.18, cy, 0.6, 0.5) | elipse(cx + w * 0.2, cy, 0.6, 0.5)
longe = yy < 112
img[caminho & longe] = I['V1']
img[caminho & ~longe] = I['D4']
borda_c = caminho & ~ndi.binary_erosion(caminho)
img[borda_c & ~longe] = I['D3']
img[borda_c & longe & (yy > 108)] = I['V0']
img[sulco & ~longe & ~borda_c] = I['D3']
pedras = caminho & ~longe & (rng.random((H, W)) < 0.025) & ~borda_c
img[pedras] = I['D5']

# ---------------------------------------------------------------- sombra da copa no chão (com manchas de sol)
chao = prado
sc = chao & sombra_copa
img[sc & ~manchas] = np.where(np.isin(img, [I['G4'], I['G5']]), I['G2'], I['G1'])[sc & ~manchas]
img[sc & manchas & np.isin(img, [I['G3'], I['G4']])] = I['G3']
img[sc & caminho] = np.where(manchas, I['D4'], I['D3'])[sc & caminho]
img[sc & caminho & borda_c & ~manchas] = I['D2']

# ---------------------------------------------------------------- tronco, galhos e raízes (2º plano, direita)
tronco = poligono([(236, 52), (276, 52), (279, 120), (283, 150), (298, 163), (284, 161), (262, 164),
                   (240, 162), (214, 165), (229, 151), (233, 120)])
for (p0, p1, r) in [((268, 64), (300, 30), 5), ((242, 70), (206, 46), 4.5), ((250, 58), (240, 20), 5),
                    ((228, 160), (210, 166), 3), ((290, 159), (306, 166), 2.5)]:
    tronco |= capsula(p0, p1, r)
v = campo_volume(tronco, 2.0) + 0.6 * lin_luz(tronco) + 0.55 * sol
ramp_b = ['B0', 'B1', 'B2', 'B3', 'B4']
tb = quant_rank(v, tronco, ramp_b, [0.14, 0.34, 0.26, 0.16, 0.10])
# textura de casca: estrias verticais que deslocam para o próximo tom DISTINTO mais escuro
estria = (np.sin(xx * 1.9 + 3 * np.sin(yy / 9.0)) > 0.86) & (rng.random((H, W)) < 0.85)
escuro = {I['B4']: I['B3'], I['B3']: I['B2'], I['B2']: I['B1'], I['B1']: I['B0'], I['B0']: I['B0']}
tb2 = tb.copy()
m = tronco & estria
tb2[m] = np.vectorize(lambda i: escuro.get(i, i))(tb[m])
pintar(tronco, tb2)
# contorno do tronco: lado da luz no tom mais escuro da rampa, sombra e base em OUT
borda_t = tronco & ~ndi.binary_erosion(tronco)
img[borda_t] = I['OUT']
gyt, gxt = np.gradient(ndi.gaussian_filter(tronco.astype(float), 1.0))
voltado = (-gxt * L2[0] - gyt * L2[1]) > 0.02
img[borda_t & voltado] = I['B1']

# ---------------------------------------------------------------- cavaleiro (ponto focal)
OX, OY, S = 252.0, 149.0, 1.4      # origem no assento; cabeça = 10 un = 14 px


def P_(u, v):
    return (OX + S * u, OY + S * v)


pecas = []   # (nome, mask, rampa, fracs, material)


def peca(nome, mask, rampa, fracs, mat):
    pecas.append((nome, mask, rampa, fracs, mat))


def cap(a, b, r):
    return capsula(P_(*a), P_(*b), r * S)


def eli(c, rx, ry):
    cx, cy = P_(*c); return elipse(cx, cy, rx * S, ry * S)


def pol(pts):
    return poligono([P_(*p) for p in pts])


AC6 = ['M0', 'M1', 'M2', 'M3', 'M4']
FR_A = [0.08, 0.24, 0.30, 0.24, 0.14]
AC2 = ['M2', 'M3']
torso = pol([(-10, -27), (10, -27), (8.5, -18), (7, -10), (8, -1), (-8, -1), (-7, -10), (-8.5, -18)])
peca('torso', torso, AC6, FR_A, 'aco')
peca('tabardo', pol([(-6, -25), (6, -25), (6.5, -1), (4, 4), (-4, 4), (-6.5, -1)]), ['T0', 'T1', 'T2', 'T3'],
     [0.12, 0.26, 0.42, 0.20], 'tabardo')
peca('cinto', pol([(-7.2, -11.2), (7.2, -11.2), (7.2, -9.2), (-7.2, -9.2)]), ['B1', 'B2'], [0.5, 0.5], 'couro')
peca('braco_e', cap((-11, -23), (-12.5, -13), 3.0), AC6, FR_A, 'aco')
peca('braco_d', cap((11, -23), (13, -14), 3.0), AC6, FR_A, 'aco')
peca('coxa_d', cap((4, -2), (14, -11), 4.2), AC6, FR_A, 'aco')
peca('canela_d', cap((14, -11), (16.5, 6), 3.3), AC6, FR_A, 'aco')
peca('pe_d', cap((16.5, 7), (21.5, 8), 2.4), AC2, [0.5, 0.5], 'aco')
peca('coxa_e', cap((-4, -1), (-15, 5), 4.2), AC6, FR_A, 'aco')
peca('canela_e', cap((-15, 5), (-27, 9), 3.3), AC6, FR_A, 'aco')
peca('pe_e', cap((-28.5, 10), (-31, 4.5), 2.4), AC2, [0.5, 0.5], 'aco')
peca('ombreira_e', eli((-10.5, -24), 4.4, 3.9), AC6, FR_A, 'aco')
peca('ombreira_d', eli((10.5, -24), 4.4, 3.9), AC6, FR_A, 'aco')
peca('carta', pol([(-5.5, -7.5), (4.5, -8.6), (5.6, -1.8), (-4.4, -0.8)]), ['PA0', 'PA1'], [0.3, 0.7], 'papel')
peca('antebraco_e', cap((-12.5, -13), (-5, -5.5), 2.4), AC2, [0.45, 0.55], 'aco')
peca('manopla_e', eli((-4, -4.5), 2.8, 2.4), AC2, [0.5, 0.5], 'aco')
peca('antebraco_d', cap((13, -14), (19.5, -8.5), 2.4), AC2, [0.45, 0.55], 'aco')
peca('manopla_d', eli((20.5, -7.5), 2.6, 2.6), AC2, [0.5, 0.5], 'aco')
peca('gorjal', pol([(-3, -31), (3, -31), (4, -26.5), (-4, -26.5)]), AC2, [0.5, 0.5], 'aco')
cabeca = eli((0.3, -35), 4.6, 5.2)
peca('cabelo', cabeca, ['B0', 'B1', 'B2'], [0.25, 0.45, 0.30], 'cabelo')
rosto = eli((-0.9, -33.8), 3.6, 4.4) & cabeca & ~(eli((0.3, -39.6), 5.5, 2.6))
peca('rosto', rosto, ['SK0', 'SK1', 'SK2'], [0.12, 0.48, 0.40], 'pele')

# espada encostada no tronco e elmo na grama (objetos do 2º plano)
espada = {
    'lamina': capsula((290.0, 126.0), (293.6, 160.0), 1.45),
    'guarda': capsula((284.0, 124.6), (296.5, 123.8), 1.1),
    'empunhadura': capsula((289.4, 117.0), (290.0, 123.6), 1.0),
    'pomo': elipse(289.3, 115.6, 1.8, 1.6),
}
elmo = elipse(184, 155.5, 5.8, 5.6) & (yy <= 160)
pluma = capsula((187, 150.5), (192, 146.5), 1.7) | capsula((192, 146.5), (196.5, 148), 1.3)

# sombra projetada e oclusão de contato (luz da direita -> sombra à esquerda e abaixo)
silh_cav = np.zeros((H, W), bool)
for _, m, *_r in pecas:
    silh_cav |= m
base_cav = silh_cav & (yy > OY - 6)
sombra_cav = ndi.shift(base_cav.astype(float), (3, -6), order=0) > 0.5
sombra_cav = ndi.binary_dilation(sombra_cav, iterations=1) & chao & ~silh_cav
img[sombra_cav & ~tronco] = I['G0']
sombra_obj = (ndi.shift((elmo | espada['lamina']).astype(float), (2, -5), order=0) > 0.5) & ~elmo
sombra_obj = ndi.binary_dilation(sombra_obj) & chao & ~tronco
img[sombra_obj] = I['G0']
contato = ndi.binary_dilation(silh_cav, iterations=2) & tronco & ~silh_cav
img[contato] = I['B0']                                  # costas no tronco
img[ndi.binary_dilation(tronco & (yy > 155), iterations=2) & chao & ~tronco] = I['G0']   # base do tronco

# sombreamento por peça
mat_px = np.full((H, W), '', object)
for nome, m, rampa, fracs, mat in pecas:
    vis = m.copy()
    v = campo_volume(m, 1.0) + 0.5 * lin_luz(m) + 0.55 * sol
    q = quant_rank(v, vis, rampa, fracs)
    if mat == 'aco' and len(rampa) > 2:
        brilho = vis & sol & (v >= np.quantile(v[vis], 0.97))
        q[brilho] = I['M5']                       # especular pontual só onde o sol bate
    if len(rampa) == 2 and mat == 'aco':          # peças finas: 2 tons, sobem 1 degrau no sol
        q[vis & sol & (q == I['M3'])] = I['M4']
        q[vis & ~sol & (q == I['M3'])] = I['M3']
    img[vis] = q[vis]
    mat_px[vis] = mat

# contornos internos entre peças do mesmo material (a peça da frente ganha a linha)
ordem = np.full((H, W), -1, int)
for k, (nome, m, rampa, fracs, mat) in enumerate(pecas):
    ordem[m] = k
for k, (nome, m, rampa, fracs, mat) in enumerate(pecas):
    tras = np.zeros((H, W), bool)
    for j in range(k):
        if pecas[j][4] == mat:
            tras |= pecas[j][1]
    vis = ordem == k
    borda = vis & ndi.binary_dilation(tras & (ordem != k) & (ordem >= 0)) & ~ndi.binary_erosion(m)
    if mat in ('aco',):
        img[borda] = I['M0'] if len(rampa) > 2 else I['M1']
    elif mat == 'cabelo':
        pass

# tabardo: duas dobras verticais (meio-tom) e o brasão do castelo em tom escuro, discreto
it = [p[0] for p in pecas].index('tabardo')
tab = pecas[it][1] & (ordem == it)
for u in (-3.0, 3.2):
    fx, _ = P_(u, 0)
    dobra = tab & (np.abs(xx - fx - (yy - OY) * 0.03) < 0.5) & (yy > OY - S * 20) & np.isin(img, [I['T2'], I['T3']])
    img[dobra] = I['T1']
bx, by = (int(round(c)) for c in P_(0.3, -20))
for (dx, dy) in [(-1, -2), (1, -2), (-1, -1), (0, -1), (1, -1), (-1, 0), (0, 0), (1, 0), (-1, 1), (1, 1)]:
    if tab[by + dy, bx + dx]:
        img[by + dy, bx + dx] = I['T0']
# detalhes do rosto (olhar para a esquerda, rumo ao castelo)
ex, ey = P_(-2.7, -34.6); img[int(round(ey)), int(round(ex))] = I['B0']
ex, ey = P_(0.4, -34.6); img[int(round(ey)), int(round(ex))] = I['B0']
nx, ny = P_(-1.6, -32.6); img[int(round(ny)), int(round(nx))] = I['SK0']
# lacre vermelho do castelo e linhas escritas da carta
carta = pecas[[p[0] for p in pecas].index('carta')][1] & (ordem == [p[0] for p in pecas].index('carta'))
cx, cy = P_(1.4, -5.2)
lacre = elipse(cx, cy, 1.6, 1.4)
img[lacre & carta] = I['FR1']; img[lacre & carta & (xx < cx) & (yy > cy)] = I['FR0']
for dv in (-6.2, -3.6):
    a, b = P_(-3.6, dv), P_(-0.4, dv - 0.3)
    linha = capsula(a, b, 0.45) & carta & ~lacre
    img[linha] = I['PA0']

# limpeza: pixel órfão no aço/tabardo vira a cor dominante dos 8 vizinhos (olhos, nariz e lacre preservados)
protegidos = set()
for (u, v_) in [(-2.7, -34.6), (0.4, -34.6), (-1.6, -32.6)]:
    ex, ey = P_(u, v_); protegidos.add((int(round(ey)), int(round(ex))))
for _ in range(2):
    ys_, xs_ = np.nonzero(silh_cav)
    for y, x in zip(ys_, xs_):
        if (y, x) in protegidos or lacre[y, x]:
            continue
        viz = [img[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx)]
        if img[y, x] not in viz:
            vals, cnt = np.unique(viz, return_counts=True); img[y, x] = vals[cnt.argmax()]
# contorno seletivo da silhueta do cavaleiro
borda_k = silh_cav & ~ndi.binary_erosion(silh_cav)
gyk, gxk = np.gradient(ndi.gaussian_filter(silh_cav.astype(float), 1.0))
volt = (-gxk * L2[0] - gyk * L2[1]) > 0.03
escuro_mat = {'aco': 'M0', 'tabardo': 'T0', 'couro': 'B0', 'papel': 'PA0', 'cabelo': 'B0', 'pele': 'SK0'}
for mat, ton in escuro_mat.items():
    sel = borda_k & (mat_px == mat)
    img[sel & volt] = I[ton]
    img[sel & ~volt] = I['OUT']

# espada (peças finas: 2 tons + 1 brilho)
for nome, m in espada.items():
    if nome == 'lamina':
        img[m] = I['M3']; img[m & (xx < 291.4 + (yy - 126) * 0.106)] = I['M2']
        img[m & sol & (xx >= 291.4 + (yy - 126) * 0.106)] = I['M4']
    elif nome == 'empunhadura':
        img[m] = I['B1']; img[m & (xx >= 289.8)] = I['B2']
    else:
        img[m] = I['M2']; img[m & ((xx - 289) * L2[0] + (yy - 120) * L2[1] > 0)] = I['M3']
img[int(124), 291] = I['M5']   # brilho na guarda, no sol
silh_esp = np.zeros((H, W), bool)
for m in espada.values():
    silh_esp |= m
be = silh_esp & ~ndi.binary_erosion(silh_esp)
img[be & ~(espada['lamina'] & ~espada['guarda'])] = I['OUT']
img[be & espada['lamina'] & ~espada['guarda'] & (xx < 291.4 + (yy - 126) * 0.106)] = I['OUT']

# elmo na grama, ao lado do caminho
v = campo_volume(elmo, 1.0) + 0.5 * lin_luz(elmo) + 0.55 * sol
img[elmo] = quant_rank(v, elmo, AC6, FR_A)[elmo]
img[elmo & sol & (v >= np.quantile(v[elmo], 0.96))] = I['M5']
img[ret(178, 154, 188, 155) & elmo] = I['M0']             # fenda da viseira
img[ret(182, 155, 183, 158) & elmo] = I['M0']
v = campo_volume(pluma, 0.8) + 0.5 * lin_luz(pluma) + 0.55 * sol
img[pluma] = quant_rank(v, pluma, ['T1', 'T2', 'T3'], [0.3, 0.45, 0.25])[pluma]
obj = elmo | pluma
bo = obj & ~ndi.binary_erosion(obj)
gyo, gxo = np.gradient(ndi.gaussian_filter(obj.astype(float), 1.0))
vo = (-gxo * L2[0] - gyo * L2[1]) > 0.03
img[bo & ~vo] = I['OUT']
img[bo & vo & elmo] = I['M0']; img[bo & vo & pluma & ~elmo] = I['T0']

# ---------------------------------------------------------------- copa (emoldura o alto à direita)
copa = np.zeros((H, W), bool); vcopa = np.full((H, W), -9.0)
aglos = [(250, 8, 34), (300, 14, 30), (205, 18, 24), (180, 4, 18), (232, 40, 22), (276, 44, 24), (312, 58, 18),
         (210, 46, 16), (318, 92, 14), (300, 80, 15), (190, 34, 14), (258, 60, 14)]
for (cx, cy, r) in aglos:
    for _ in range(int(r * 1.3)):
        a = rng.uniform(0, 2 * np.pi); rr = rng.uniform(0, r * 0.85)
        px, py, pr = cx + rr * np.cos(a), cy + rr * np.sin(a) * 0.8, rng.uniform(3.5, 7.5)
        m = elipse(px, py, pr, pr * 0.85)
        dx, dy = (xx - px) / pr, (yy - py) / (pr * 0.85)
        nz = np.sqrt(np.clip(1 - dx * dx - dy * dy, 0, 1))
        n = np.stack([dx, dy, nz], -1)
        lam = n @ LUZ + 0.35 * ((xx - 250) * L2[0] + (yy - 40) * L2[1]) / 80
        vcopa = np.where(m, lam, vcopa)       # tufo de cima sobrescreve: aglomerados
        copa |= m
img[copa] = quant_rank(vcopa, copa, ['L0', 'L1', 'L2', 'L3', 'L4'], [0.14, 0.30, 0.28, 0.18, 0.10])[copa]
bcp = copa & ~ndi.binary_erosion(copa) & (yy > 4)
gyc, gxc = np.gradient(ndi.gaussian_filter(copa.astype(float), 1.5))
vc = (-gxc * L2[0] - gyc * L2[1]) > 0.02
img[bcp & ~vc] = I['L0']
# folhas soltas penduradas na borda inferior (tufos de 2x2/3x2, não pixels soltos)
for _ in range(26):
    x = int(rng.uniform(178, 318)); col = np.nonzero(copa[:, x])[0]
    if col.size == 0:
        continue
    y = col.max() + int(rng.integers(1, 4))
    if y + 2 >= H:
        continue
    img[y:y + 2, x:x + 2] = I['L1']; img[y, x + 1] = I['L2']

# ---------------------------------------------------------------- primeiro plano: campo florido e grama esmeralda
y_fg = 163 + 2.5 * np.sin(xx / 19.0) + 1.5 * np.sin(xx / 7.0)
y_fg = np.where(xx < 40, y_fg - (40 - xx) * 0.45, y_fg)        # canto esquerdo sobe e emoldura
fg = yy >= y_fg
sombra_fg = sombra_copa & ~manchas
img[fg] = np.where(sombra_fg, I['G1'], I['G2'])[fg]
# vãos escuros entre touceiras (aglomerados, não pixels soltos)
vaos = ndi.gaussian_filter(rng.random((H, W)), 1.6) > 0.51
img[fg & vaos & ~sombra_fg] = I['G1']; img[fg & vaos & sombra_fg] = I['G0']
# lâminas de grama (traços de 1 px, inclinação variada)
cav_zona = ndi.binary_dilation(silh_cav | silh_esp | obj, iterations=1)
for _ in range(2100):
    x0 = rng.uniform(-3, W + 3); yb = rng.uniform(150, H + 4)
    if yb < y_fg[0, int(np.clip(x0, 0, W - 1))] + 1:
        continue
    hgt = rng.uniform(3, 7) + 9 * (yb - 160) / 20 * rng.random()
    lean = rng.uniform(-0.45, 0.45)
    for t in range(int(hgt)):
        x = int(round(x0 + lean * t)); y = int(round(yb - t))
        if not (0 <= x < W and 0 <= y < H) or cav_zona[y, x] and y < 162:
            continue
        sh = sombra_fg[y, x]
        if t < hgt * 0.35:
            c = 'G1' if sh else 'G2'
        elif t < hgt * 0.8:
            c = 'G2' if sh else 'G3'
        else:
            c = 'G3' if sh else ('G5' if rng.random() < 0.35 else 'G4')
        img[y, x] = I[c]
# flores: corolas de 3–5 px (perto) com sombra embaixo à esquerda e miolo
cores = [('FR0', 'FR1'), ('FO0', 'FO1'), ('FY0', 'FY1'), ('FW0', 'FW1'), ('FV0', 'FV1'), ('FB0', 'FB1')]
ocup = np.zeros((H, W), bool)
for _ in range(260):
    x = int(rng.uniform(1, W - 2)); y = int(rng.uniform(140, H - 1))
    if not fg[y, x] or cav_zona[max(0, y - 3):y + 3, max(0, x - 3):x + 3].any() or ocup[y - 2:y + 3, x - 2:x + 3].any():
        continue
    c0, c1 = cores[int(rng.integers(len(cores)))]
    if sombra_fg[y, x]:
        c1, c0 = c0, ('FV0' if c0 != 'FV0' else 'FB0')     # na sombra, um degrau abaixo
    grande = y > 168 and rng.random() < 0.6
    for t in range(1, int(rng.integers(2, 6))):
        if y + t < H: img[y + t, x] = I['G1']
    pts = [(0, -1), (-1, 0), (1, 0), (0, 1)] + ([(-1, -1), (1, -1), (-1, 1), (1, 1)] if grande else [])
    for dx, dy in pts:
        if 0 <= y + dy < H and 0 <= x + dx < W:
            img[y + dy, x + dx] = I[c1]
    sx, sy = (-1, 1) if grande else (-1, 0)
    img[y + sy, x + sx] = I[c0]; img[y + 1, x] = I[c0]
    img[y, x] = I['FO1'] if c1 in ('FY1', 'FY0') else I['FY1']
    ocup[y - 2:y + 3, x - 2:x + 3] = True
# flores do plano médio: pares de 2 px, menores e mais raras com a distância
for _ in range(240):
    x = int(rng.uniform(0, W - 1)); y = int(rng.uniform(120, 163))
    if not prado[y, x] or fg[y, x] or caminho[y, x] or tronco[y, x] or cav_zona[y, x] or obj[y, x]:
        continue
    if rng.random() > (y - 116) / 47:
        continue
    c0, c1 = cores[int(rng.integers(len(cores)))]
    if sombra_copa[y, x] and not manchas[y, x]:
        c1 = c0
    img[y, x] = I[c1]; img[y, x + 1] = I[c0 if y > 145 else c1]

# ---------------------------------------------------------------- saída
assert img.min() >= 0 and img.max() < len(PAL)
out = RGB[img]
Image.fromarray(out, 'RGB').save(os.path.join(AQUI, 'cena.png'))
Image.fromarray(out, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(AQUI, 'cena_x4.png'))
np.save(os.path.join(AQUI, 'mascaras.npy'), {'cavaleiro': silh_cav, 'espada': silh_esp, 'elmo': obj, 'tronco': tronco,
                                             'copa': copa, 'sombra_cav': sombra_cav, 'sombra_obj': sombra_obj},
        allow_pickle=True)
# paleta como faixa (referência)
sw = np.repeat(np.repeat(RGB[None, :, :], 12, 0), 12, 1)
Image.fromarray(sw, 'RGB').save(os.path.join(AQUI, 'paleta.png'))
print('cores na paleta:', len(PAL), '| cores usadas:', len(np.unique(img)))
