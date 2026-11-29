"""Cena: cavaleiro de armadura sentado, escorado numa arvore; campo florido esmeralda; caminho ate a vila; castelo na colina.
Roteiro 2 (roteiro.py --seed 103): personagem grande no terco direito, nivel do olhar, amanhecer frio com neblina baixa,
paleta analoga fria, caminho entrando pela lateral esquerda; detalhe narrativo: ninho com chapim-azul na guarda da espada.

Saidas: cena.png (320x180 nativa, opaca), cena_x4.png, painel.png (cor / silhueta preta / cinza), mascaras.npz (para checks).
Uso: python -I gerar_cena.py
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(103)

# ----------------------------------------------------------------------------------------------------------------------
# Paleta mestre (rampas escuro -> claro). Toda cor da imagem final sai daqui.
R = {
    'contorno': [(26, 24, 44)],
    'ceu':      [(58, 66, 116), (76, 90, 142), (100, 118, 168), (130, 150, 192), (166, 182, 214), (200, 210, 230)],
    'brilho':   [(226, 224, 220), (244, 238, 214)],                    # clarao do sol nascendo (direita)
    'nuvem':    [(118, 122, 170), (150, 150, 192), (190, 186, 214)],
    'colina':   [(110, 122, 156), (130, 144, 174)],                    # plano mais distante: 2 tons
    'castelo':  [(102, 106, 140), (144, 150, 178)],
    'telhado':  [(96, 90, 124), (122, 112, 142)],
    'vila':     [(136, 142, 170), (166, 172, 196)],
    'telha':    [(120, 104, 132), (148, 126, 150)],
    'serra':    [(112, 136, 168), (134, 158, 184)],
    'campo':    [(54, 100, 114), (68, 122, 122), (90, 146, 134), (118, 170, 146)],
    'cerca':    [(48, 82, 104)],
    'caminho':  [(120, 116, 146), (150, 144, 164), (178, 170, 180)],
    'esmeralda': [(10, 46, 50), (12, 74, 64), (16, 104, 80), (28, 138, 96), (62, 174, 112), (124, 210, 140)],
    'casca':    [(34, 30, 48), (56, 46, 62), (82, 66, 74), (116, 94, 88), (156, 126, 106)],
    'copa':     [(12, 36, 52), (18, 56, 64), (26, 80, 78), (42, 108, 90), (78, 144, 108), (126, 184, 136)],
    'aco':      [(36, 40, 64), (60, 68, 98), (94, 106, 138), (136, 150, 180), (186, 198, 218), (240, 244, 248)],
    'tabardo':  [(30, 28, 72), (48, 46, 112), (74, 72, 154), (106, 108, 190)],
    'couro':    [(54, 36, 42), (88, 60, 54), (128, 90, 70)],
    'pele':     [(100, 62, 68), (152, 100, 90), (198, 142, 120), (228, 182, 154)],
    'cabelo':   [(46, 30, 38), (80, 50, 48), (116, 76, 60)],
    'ninho':    [(72, 54, 48), (112, 86, 64), (150, 120, 86)],
    'chapim':   [(46, 84, 156), (82, 132, 206), (226, 198, 78), (236, 238, 240)],
    'flor_v':   [(110, 62, 164), (166, 116, 220)],
    'flor_a':   [(56, 92, 196), (118, 158, 236)],
    'flor_am':  [(214, 168, 44), (248, 220, 110)],
    'flor_r':   [(196, 70, 110), (240, 136, 168)],
    'flor_b':   [(198, 210, 228), (238, 242, 248)],
}
PALETA = sorted({c for r in R.values() for c in r})

img = np.zeros((H, W, 3), np.uint8)
plano = np.zeros((H, W), np.uint8)   # 0 ceu, 1 fundo, 2 meio, 3 frente, 4 foco (cavaleiro), 5 arvore
yy, xx = np.mgrid[0:H, 0:W]
LUZ = np.array([0.80, -0.30, 0.52]); LUZ /= np.linalg.norm(LUZ)   # sol nascendo baixo, a DIREITA (padrao quebrado)


def put(mask, rampa, idx, pl=None):
    idx = np.broadcast_to(np.asarray(idx), mask.shape)
    cores = np.array(R[rampa], np.uint8)
    i = np.clip(idx, 0, len(cores) - 1)
    img[mask] = cores[i[mask]]
    if pl is not None:
        plano[mask] = pl


def poly(pts):
    from matplotlib.path import Path  # noqa (fallback abaixo se nao houver matplotlib)
    return Path(pts).contains_points(np.c_[xx.ravel() + .5, yy.ravel() + .5]).reshape(H, W)


def poly_np(pts):
    """ponto-no-poligono (par-impar) vetorizado, centro do pixel."""
    px, py = xx + .5, yy + .5
    inside = np.zeros((H, W), bool)
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]; x2, y2 = pts[(i + 1) % n]
        if y1 == y2:
            continue
        cond = ((y1 > py) != (y2 > py)) & (px < (x2 - x1) * (py - y1) / (y2 - y1) + x1)
        inside ^= cond
    return inside


def ell(cx, cy, rx, ry):
    return ((xx + .5 - cx) / rx) ** 2 + ((yy + .5 - cy) / ry) ** 2 <= 1


def capsula(p0, p1, r):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0; L2 = d @ d
    t = np.clip(((xx + .5 - p0[0]) * d[0] + (yy + .5 - p0[1]) * d[1]) / L2, 0, 1)
    qx, qy = p0[0] + t * d[0], p0[1] + t * d[1]
    rr = r[0] + (r[1] - r[0]) * t if isinstance(r, tuple) else r
    return (xx + .5 - qx) ** 2 + (yy + .5 - qy) ** 2 <= rr ** 2


def campo_luz(mask, raio=6.0, suave=1.0):
    """normal da forma pela distancia ate a borda (altura ~ sqrt) -> intensidade com a luz da cena."""
    d = ndi.distance_transform_edt(mask)
    h = np.sqrt(np.clip(d / raio, 0, 1)) * raio
    if suave:
        h = ndi.gaussian_filter(h, suave) * mask
    gy, gx = np.gradient(h)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n @ LUZ


def quant(I, cortes):
    return np.digitize(I, cortes)


def sombrear(mask, rampa, cortes, raio=6.0, desloc=0, pl=4, oclusao=None):
    I = campo_luz(mask, raio)
    if oclusao is not None:
        I = I - oclusao
    idx = quant(I, cortes) + desloc
    put(mask, rampa, idx, pl)
    return idx


# ----------------------------------------------------------------------------------------------------------------------
# 1. CEU: amanhecer frio; clarao na direita (onde o sol nasce, fora do quadro)
t = yy / 100.0
glow = np.exp(-(((xx - 330) / 120.0) ** 2 + ((yy - 96) / 46.0) ** 2))
v = t * 4.6 + glow * 1.6
ceu_idx = np.clip(np.floor(v), 0, 5).astype(int)
ceu = np.ones((H, W), bool)
put(ceu, 'ceu', ceu_idx, 0)
put(ceu & (glow > 0.62) & (yy > 70), 'brilho', 0, 0)
put(ceu & (glow > 0.86) & (yy > 80), 'brilho', 1, 0)
# estratos finos, iluminados por baixo/direita
for (cx, cy, rx, ry) in [(70, 22, 46, 2.2), (120, 30, 38, 1.6), (40, 40, 30, 1.4), (200, 14, 40, 2.0), (175, 44, 26, 1.3)]:
    m = ell(cx, cy, rx, ry)
    put(m, 'nuvem', 0, 0)
    put(m & ~ell(cx - 3, cy - 1, rx, ry), 'nuvem', 1, 0)
    put(m & ~ell(cx - 6, cy - 1.5, rx, ry) & (xx > cx), 'nuvem', 2, 0)

# ----------------------------------------------------------------------------------------------------------------------
# 2. FUNDO: serra a direita, colina com castelo a esquerda, vila no pe, neblina
HORIZ = 100
serra_top = 92 + 3 * np.sin(xx / 23.0) + 2 * np.sin(xx / 9.0 + 1)
serra = (yy >= serra_top) & (yy < HORIZ + 2) & (xx > 120)
put(serra, 'serra', 0, 1)
put(serra & (yy < serra_top + 2) & (np.gradient(serra_top, axis=1) < 0.05), 'serra', 1, 1)

CX, TOPO, SX = 78, 50, 46
col_top = HORIZ + 4 - (HORIZ + 4 - TOPO) * np.exp(-((xx - CX) / SX) ** 2)
col_top = col_top + 4 * np.exp(-((xx - 22) / 14.0) ** 2) * 0 - 6 * np.exp(-((xx - 128) / 16.0) ** 2)   # ombro a direita
col_top = np.where(np.abs(xx - CX) < 15, np.minimum(col_top, TOPO + 3 + 0 * xx), col_top)   # plato do castelo
colina = (yy >= col_top) & (yy < HORIZ + 6)
# luz pela normal da superficie (domo achatado): lado direito voltado para o sol
dcol = ndi.distance_transform_edt(colina)
hc = ndi.gaussian_filter(np.sqrt(np.clip(dcol / 30, 0, 1)) * 30, 3)
gyc, gxc = np.gradient(hc)
Ic = (-gxc * LUZ[0] - gyc * LUZ[1] + LUZ[2]) / np.sqrt(gxc ** 2 + gyc ** 2 + 1)
put(colina, 'colina', (Ic > 0.62).astype(int), 1)

# castelo fortificado (2 tons + telhado; sem contorno; luz da direita)
def bloco(x0, y0, x1, y1, ameias=True, rampa='castelo'):
    m = (xx >= x0) & (xx < x1) & (yy >= y0) & (yy < y1)
    if ameias:
        m |= (xx >= x0) & (xx < x1) & (yy >= y0 - 2) & (yy < y0) & (((xx - x0) % 3) < 2)
    put(m, rampa, 0, 1)
    put(m & (xx >= x0 + (x1 - x0) * 0.55), rampa, 1, 1)
    return m

def torre(cx, y0, y1, r, cone=True):
    bloco(cx - r, y0, cx + r + 1, y1, ameias=not cone)
    if cone:
        for k in range(0, r + 4):
            yk = y0 - 1 - k
            half = r + 1 - k * (r + 1) / (r + 4)
            m = (yy == yk) & (np.abs(xx + .5 - (cx + .5)) <= half + .01)
            put(m, 'telhado', 0, 1)
            put(m & (xx >= cx), 'telhado', 1, 1)

base_c = TOPO + 4
bloco(CX - 20, base_c - 9, CX + 21, base_c + 1)                        # muralha
torre(CX - 21, base_c - 16, base_c + 1, 3)
torre(CX + 21, base_c - 16, base_c + 1, 3)
torre(CX - 9, base_c - 13, base_c - 8, 2, cone=False)
bloco(CX - 4, base_c - 22, CX + 7, base_c - 8)                         # torre de menagem
torre(CX + 5, base_c - 30, base_c - 20, 2)
put((xx >= CX) & (xx < CX + 3) & (yy >= base_c - 5) & (yy < base_c + 1), 'castelo', 0, 1)   # portao
put((xx == CX + 5) & (yy >= base_c - 38) & (yy < base_c - 34), 'castelo', 0, 1)             # mastro
put((xx >= CX + 6) & (xx < CX + 9) & (yy >= base_c - 38) & (yy < base_c - 36), 'telha', 1, 1)  # flamula
# muralha descendo a encosta direita ate a vila
for x in range(CX + 22, CX + 40):
    y = int(col_top[0, x]) + 1
    put((xx == x) & (yy >= y - 3) & (yy < y), 'castelo', 1 if x % 3 else 0, 1)

# vila no pe da colina
casas = [(104, 96, 7, 4), (112, 98, 6, 4), (119, 95, 8, 5), (128, 97, 6, 4), (135, 94, 7, 5), (143, 97, 6, 4),
         (150, 95, 7, 4), (98, 99, 5, 3), (124, 100, 6, 3), (140, 100, 6, 3)]
for (x0, yb, w, h) in sorted(casas, key=lambda c: c[1]):
    parede = (xx >= x0) & (xx < x0 + w) & (yy >= yb - h) & (yy < yb)
    put(parede, 'vila', 0, 1); put(parede & (xx >= x0 + w // 2), 'vila', 1, 1)
    for k in range(w // 2 + 1):
        m = (yy == yb - h - 1 - k) & (xx >= x0 - 1 + k) & (xx < x0 + w + 1 - k)
        put(m, 'telha', 0, 1); put(m & (xx >= x0 + w // 2), 'telha', 1, 1)
# capela com torre
put((xx >= 130) & (xx < 133) & (yy >= 84) & (yy < 95), 'vila', 0, 1)
put((xx == 132) & (yy >= 84) & (yy < 95), 'vila', 1, 1)
for k in range(5):
    put((yy == 83 - k) & (xx >= 130 + k // 2) & (xx < 133 - (k + 1) // 2 + (1 if k < 1 else 0)), 'telha', 0, 1)

# neblina baixa (bordas irregulares) cobrindo a base da colina, da vila e da serra
nb_top = 98 + 1.5 * np.sin(xx / 7.0) + np.sin(xx / 3.1 + 2)
nevoa = (yy >= nb_top) & (yy < 104)
put(nevoa, 'ceu', 4, 1)
put(nevoa & (yy >= nb_top + 2), 'ceu', 5, 1)

# ----------------------------------------------------------------------------------------------------------------------
# 3. MEIO: campos frios -> grama esmeralda; caminho entrando pela lateral esquerda
z = np.clip((yy - 104) / (H - 104), 0, 1)                             # 0 horizonte, 1 base do quadro
chao = yy >= 104
parcela = ndi.gaussian_filter(rng.standard_normal((H, W)), (1.2, 9.0))
parcela /= parcela.std()
campo_idx = np.clip(np.round(z * 5.0 + parcela * 0.8), 0, 3).astype(int)
lim_g = 0.42 + 0.05 * ndi.gaussian_filter(rng.standard_normal((H, W)), (1, 4)) / 0.05
lim_g = 0.42 + np.clip(lim_g - 0.42, -0.06, 0.06)
put(chao & (z < lim_g), 'campo', campo_idx, 2)
# arvores isoladas no campo distante (massas, 1 tom, sem contorno)
for (ax, ay, ar) in [(20, 110, 3.5), (186, 106, 3), (205, 107, 2.5), (60, 106, 2.5)]:
    put(ell(ax, ay, ar, ar * 0.8) | ((xx == ax) & (yy >= ay) & (yy < ay + 3)), 'cerca', 0, 2)
# cercas vivas distantes (linhas finas escuras)
for (y0, a, f) in [(108, 1.2, 0.05), (114, 1.5, 0.035)]:
    sebe = np.abs(yy - (y0 + a * np.sin(xx * f + y0))) < 0.6
    put(sebe & chao & (xx < 215), 'cerca', 0, 2)

# caminho: bezier da borda esquerda ate a vila, largura cai com a distancia
P = np.array([(-8, 136), (80, 126), (36, 109), (116, 102)], float)
ts = np.linspace(0, 1, 400)
B = ((1 - ts) ** 3)[:, None] * P[0] + (3 * (1 - ts) ** 2 * ts)[:, None] * P[1] + (3 * (1 - ts) * ts ** 2)[:, None] * P[2] + (ts ** 3)[:, None] * P[3]
cam = np.zeros((H, W), bool); cam_t = np.zeros((H, W))
for (bx, by), tt in zip(B, ts):
    w = 0.8 + 13.0 * (1 - tt) ** 1.8
    m = (np.abs(xx + .5 - bx) <= w) & (np.abs(yy + .5 - by) <= max(0.6, w * 0.22))
    cam_t[m & ~cam] = tt
    cam |= m
cam &= yy >= 101
put(cam, 'caminho', 1, 2)
put(cam & (cam_t > 0.55), 'caminho', 2, 2)                            # longe: mais claro, puxado para a nevoa
borda_cam = cam & ~ndi.binary_erosion(cam)
put(borda_cam & (cam_t < 0.55) & (yy > 112), 'caminho', 0, 2)
# sulcos de roda no trecho perto
sulco = cam & (cam_t < 0.35) & ((xx + yy * 3) % 11 == 0) & ~borda_cam
put(sulco, 'caminho', 0, 2)

# ----------------------------------------------------------------------------------------------------------------------
# 4. ARVORE (segundo plano, a direita - padrao quebrado): tronco + copa em aglomerados
TX = 244
tronco = np.zeros((H, W), bool)
for y in range(20, 156):
    k = (y - 20) / 136
    half = 9 + 4 * k ** 3 + (7 * ((y - 140) / 16) ** 2 if y > 140 else 0)
    cx = TX + 3 * np.sin(y / 30.0)
    tronco |= (yy == y) & (np.abs(xx + .5 - cx) <= half)
galhos = capsula((TX - 2, 60), (196, 30), (5, 2)) | capsula((TX + 4, 50), (300, 18), (5, 2)) | capsula((TX, 40), (232, 4), (4, 2))
tronco |= galhos
I_t = campo_luz(tronco, 8)
casca_idx = quant(I_t, [-0.05, 0.25, 0.55, 0.78])
# textura de casca: estrias verticais deslocam para o proximo tom DISTINTO
estria = ((xx * 7 + (yy // 5) * 3) % 13 < 2) & tronco
casca_idx = np.where(estria, np.maximum(casca_idx - 1, 0), casca_idx)
put(tronco, 'casca', casca_idx, 5)

copa = np.zeros((H, W), bool); copa_I = np.full((H, W), -2.0)
blobs = []
for _ in range(110):
    cx = rng.uniform(160, 330); cy = rng.uniform(-14, 54 - max(0, 200 - cx) * 0.6)
    r = rng.uniform(5, 11)
    blobs.append((cx, cy, r))
blobs += [(186, 48, 8), (200, 56, 8), (214, 60, 7), (228, 62, 8), (262, 64, 8), (278, 62, 7), (296, 58, 9), (316, 56, 8), (172, 36, 8)]
for (cx, cy, r) in sorted(blobs, key=lambda b: b[1]):
    m = ell(cx, cy, r * (1 + 0.15 * rng.standard_normal()), r * 0.78)
    nx = (xx + .5 - cx) / r; ny = (yy + .5 - cy) / (r * 0.78)
    nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
    Ib = nx * LUZ[0] + ny * LUZ[1] + nz * LUZ[2] - 0.22 * np.clip((cy - 20) / 40, 0, 1)
    copa_I = np.where(m, Ib, copa_I)
    copa |= m
# borda recortada em folhas (aglomerados pequenos na silhueta)
borda = copa & ~ndi.binary_erosion(copa, iterations=2)
furos = borda & (rng.random((H, W)) < 0.35)
copa &= ~furos
folha = ndi.gaussian_filter(rng.random((H, W)), 0.8)
folha = (folha - folha.mean()) / folha.std()
copa_I = ndi.gaussian_filter(copa_I, 1.2)
copa_idx = quant(copa_I + folha * 0.16, [-0.30, 0.02, 0.30, 0.58, 0.84])
bur = (ndi.gaussian_filter(rng.random((H, W)), 1.5) > 0.58) & ndi.binary_erosion(copa, iterations=4) & (yy < 40)
copa &= ~bur
put(copa, 'copa', copa_idx, 5)
# folhas soltas na borda clara (lado do sol)
solta = ndi.binary_dilation(copa, iterations=1) & ~copa & (rng.random((H, W)) < 0.12) & (xx > 200) & (yy < 80)
put(solta, 'copa', 3, 5)

# ----------------------------------------------------------------------------------------------------------------------
# 5. GRAMA esmeralda (meio -> frente) em aglomerados + sombras projetadas
gram = chao & (z >= lim_g) & ~cam
base = 3 - (z < 0.62).astype(int)                                       # longe mais escuro/frio
aglo = ndi.gaussian_filter(rng.standard_normal((H, W)), 2.2)
aglo = aglo / aglo.std()
g_idx = base + np.digitize(aglo, [-0.9, 0.7]) - 1
# claridade do sol rasante: area aberta a esquerda mais clara
g_idx = g_idx + ((xx < 150) & (aglo > 0.2) & (z > 0.55)).astype(int)
# sombra da copa no chao (manchas sob a arvore, luz filtrada)
sombra_copa = (np.abs(xx - 236) < 70 - (180 - yy) * 0.2) & (yy > 120) & (yy < 170)
sombra_copa &= ndi.gaussian_filter(rng.random((H, W)), 2.0) < 0.53
SOMBRA = np.zeros((H, W), bool)
SOMBRA |= sombra_copa
g_idx = np.clip(g_idx, 1, 5)
put(gram, 'esmeralda', g_idx, 3)

# ----------------------------------------------------------------------------------------------------------------------
# 6. CAVALEIRO (ponto focal) - sentado, costas no tronco, virado para a esquerda (3/4), cabeca descoberta
# cabeca = 14 px; tronco ate a pelve ~ 4 cabecas (56 px), inclinado para tras contra o tronco
CORTES_ACO = [-0.15, 0.20, 0.50, 0.80]
pecas = {}   # nome -> mascara (para contorno e checks)

def peca(nome, mask, rampa, cortes, raio=5.0, desloc=0, por_cima=True, ocl=None):
    m = mask.copy()
    pecas[nome] = (m, rampa)
    I = campo_luz(m, raio)
    if ocl is not None:
        I = I - ocl * m
    idx = quant(I, cortes) + desloc
    put(m, rampa, idx, 4)
    return idx

GY = 152   # linha do chao onde ele senta
# sombra projetada (luz rasante da direita -> sombra longa para a esquerda), calculada depois das pecas

# perna esticada (de tras)
coxa2 = capsula((222, 146), (198, 148), (6, 5))
canela2 = capsula((198, 148), (170, 148), (4.5, 3.5))
peca('coxa2', coxa2, 'aco', CORTES_ACO, 4, -1)
peca('canela2', canela2, 'aco', CORTES_ACO, 3.5, -1)
pe2 = poly_np([(171, 143), (166, 139), (163, 140), (165, 147), (163, 151), (172, 152), (174, 145)])
peca('pe2', pe2, 'aco', CORTES_ACO, 3, -1)

# ombreira de tras
peca('ombro2', ell(241, 117, 6, 5), 'aco', CORTES_ACO, 4, -1)

# tronco (peitoral) inclinado
torso = poly_np([(216, 114), (240, 112), (245, 122), (244, 136), (240, 148), (218, 150), (213, 138), (213, 124)])
peca('peito', torso, 'aco', [-0.15, 0.20, 0.55, 0.88], 12)
# tabardo azul sobre o peito
tab = poly_np([(219, 118), (234, 116), (237, 128), (236, 148), (226, 152), (214, 152), (215, 136), (216, 124)])
peca('tabardo', tab, 'tabardo', [-0.1, 0.3, 0.62], 7)
# fraldao de placas (faulds) sobre a pelve, saindo dos lados do tabardo
dobra = tab & (np.abs(xx - (224 + (yy - 118) * 0.12)) < 0.6) & (yy > 124)
put(dobra, 'tabardo', 0, 4)
put(tab & (np.abs(xx - (225 + (yy - 118) * 0.12)) < 0.6) & (yy > 126) & (yy < 146), 'tabardo', 3, 4)
fauld = poly_np([(234, 140), (242, 140), (243, 149), (236, 151)])
peca('fauld', fauld, 'aco', CORTES_ACO, 3)
cinto = poly_np([(214, 136), (238, 134), (238, 137), (214, 139)])
peca('cinto', cinto, 'couro', [-0.1, 0.45], 2)
put((xx >= 225) & (xx < 228) & (yy >= 135) & (yy < 138), 'aco', 4, 4)            # fivela

# perna dobrada (da frente): coxa sobe ate o joelho, canela desce
coxa1 = capsula((222, 147), (199, 127), (6, 5))
peca('coxa1', coxa1, 'aco', CORTES_ACO, 5)
canela1 = capsula((199, 127), (188, 148), (4.5, 3.5))
peca('canela1', canela1, 'aco', CORTES_ACO, 4)
joelho = ell(199.5, 127, 4.5, 4.5)
peca('joelho', joelho, 'aco', [-0.05, 0.3, 0.55, 0.8], 3)
pe1 = poly_np([(192, 145), (190, 149), (178, 150), (176, 153), (192, 153), (194, 147)])
peca('pe1', pe1, 'aco', CORTES_ACO, 2.5)

# braco da frente: ombreira, braco, antebraco apoiado no joelho, manopla caida
braco = capsula((222, 121), (213, 133), (4.5, 4))
peca('braco', braco, 'aco', CORTES_ACO, 4)
antebraco = capsula((213, 133), (196, 125), (4, 3.2))
peca('antebraco', antebraco, 'aco', CORTES_ACO, 3.5)
manopla = poly_np([(199, 122), (194, 122), (191, 126), (190, 133), (192, 136), (195, 135), (196, 130), (199, 128)])
peca('manopla', manopla, 'aco', CORTES_ACO, 2.5, -1)
ombro1 = ell(222, 117.5, 7.5, 6)
peca('ombro1', ombro1, 'aco', [-0.05, 0.28, 0.52, 0.78], 5)

# gorjal + cabeca descoberta (virada para a esquerda, olhando o castelo)
gorjal = poly_np([(226, 108), (236, 107), (238, 114), (224, 116)])
peca('gorjal', gorjal, 'aco', CORTES_ACO, 3, -1)
cabeca = ell(232, 101, 6.2, 7.2) | poly_np([(226, 101), (225, 104), (227, 106), (229, 109), (233, 108)])
peca('cabeca', cabeca, 'pele', [-0.25, 0.25, 0.65], 5)
cabelo = cabeca & ((yy < 98) | (xx >= 235) | ((xx >= 233) & (yy < 101))) | ell(233.5, 97, 6.2, 4.3)
cabelo &= ~(ell(226, 104, 2, 4))
peca('cabelo', cabelo, 'cabelo', [-0.05, 0.5], 4)
barba = cabeca & (yy >= 105) & (xx >= 227) & (xx <= 235) & ~ell(228.2, 104.6, 2.2, 1.6)
peca('barba', barba, 'cabelo', [0.2, 0.7], 2)
put((xx == 228) & (yy == 101), 'contorno', 0, 4)                         # olho
put((xx == 228) & (yy == 99), 'cabelo', 0, 4)                            # sobrancelha
put((xx == 227) & (yy == 99), 'cabelo', 0, 4)
put((xx == 235) & (yy == 102), 'pele', 1, 4)                             # orelha (sombra interna)
put((xx == 228) & (yy == 105), 'pele', 1, 4)                             # boca

# ----------------------------------------------------------------------------------------------------------------------
# 7. ESPADA cravada no chao com ninho na guarda (DETALHE NARRATIVO: marca do tempo)
SX, SG = 156, 155
lamina = (xx >= SX - 1) & (xx <= SX + 1) & (yy >= 118) & (yy < SG)
pecas['lamina'] = (lamina, 'aco')
put(lamina, 'aco', 3, 4); put(lamina & (xx == SX + 1), 'aco', 4, 4); put(lamina & (xx == SX - 1), 'aco', 1, 4)
put((xx == SX) & (yy >= 120) & (yy < SG) & (yy % 9 == 0), 'aco', 5, 4)          # brilho pontual no fio
guarda = (yy >= 115) & (yy < 118) & (xx >= SX - 7) & (xx <= SX + 7)
pecas['guarda'] = (guarda, 'aco')
put(guarda, 'aco', 2, 4); put(guarda & (yy == 115), 'aco', 4, 4)
punho = (xx >= SX - 1) & (xx <= SX) & (yy >= 106) & (yy < 115)
pecas['punho'] = (punho, 'couro')
put(punho, 'couro', 1, 4); put(punho & (xx == SX), 'couro', 2, 4)
pomo = ell(SX, 105, 2, 1.7)
pecas['pomo'] = (pomo, 'aco'); put(pomo, 'aco', 3, 4); put(pomo & (xx >= SX), 'aco', 4, 4)
# ninho de gravetos sobre a guarda, com um chapim-azul na borda e um ovo visivel
ninho = ell(SX + 0.5, 114, 7.5, 3.2) & (yy >= 111)
pecas['ninho'] = (ninho, 'ninho')
n_idx = np.where(((xx * 3 + yy * 5) % 4 == 0), 0, 1) + (xx > SX + 2).astype(int)
put(ninho, 'ninho', np.clip(n_idx, 0, 2), 4)
put(ninho & (yy == 111) & (xx >= SX - 4) & (xx <= SX + 4), 'ninho', 0, 4)       # cavidade
put((xx >= SX + 1) & (xx <= SX + 2) & (yy == 111), 'flor_b', 0, 4)               # ovo
graveto = ((yy == 116) & ((xx == SX - 8) | (xx == SX + 8))) | ((yy == 115) & (xx == SX + 9))
put(graveto, 'ninho', 1, 4); pecas['graveto'] = (graveto, 'ninho')
passaro = ell(SX - 5, 108.5, 2.6, 2.1) | ((xx == SX - 8) & (yy == 108)) | ((xx == SX - 2) & (yy >= 109) & (yy <= 110))
pecas['passaro'] = (passaro, 'chapim')
put(passaro, 'chapim', 1, 4)
put(passaro & (yy >= 109) & (xx >= SX - 6), 'chapim', 2, 4)                      # peito amarelo
put((xx == SX - 6) & (yy == 107), 'chapim', 3, 4)                                 # face branca
put((xx == SX - 7) & (yy == 108), 'contorno', 0, 4)                               # olho/bico
put(passaro & (xx >= SX - 3) & (yy <= 108), 'chapim', 0, 4)                       # asa/cauda

# ----------------------------------------------------------------------------------------------------------------------
# 8. contorno seletivo do plano focal (cavaleiro + espada): lado da luz (direita/cima) = tom mais escuro da rampa do
#    material; lado da sombra e de baixo = cor de contorno. Costura interna entre pecas sobrepostas do mesmo material.
foco = np.zeros((H, W), bool)
for m, _ in pecas.values():
    foco |= m
dono = np.full((H, W), -1)
for k, (m, _) in enumerate(pecas.values()):
    dono[m] = k
rampas_peca = [r for _, r in pecas.values()]
fora = ~foco
viz_esq = np.zeros_like(fora); viz_esq[:, 1:] = fora[:, :-1]
viz_dir = np.zeros_like(fora); viz_dir[:, :-1] = fora[:, 1:]
viz_cima = np.zeros_like(fora); viz_cima[1:] = fora[:-1]
viz_baixo = np.zeros_like(fora); viz_baixo[:-1] = fora[1:]
borda_foco = foco & (viz_esq | viz_dir | viz_cima | viz_baixo)
lado_luz = borda_foco & (viz_dir | viz_cima) & ~viz_esq & ~viz_baixo
excluir = pecas['passaro'][0] | pecas['ninho'][0] | pecas['graveto'][0] | pecas['lamina'][0] | pecas['pomo'][0] | pecas['punho'][0]
for y, x in zip(*np.nonzero(borda_foco & ~excluir)):
    if lado_luz[y, x]:
        img[y, x] = R[rampas_peca[dono[y, x]]][0]
    else:
        img[y, x] = R['contorno'][0]
put(borda_foco & excluir & ~lado_luz & ~pecas['lamina'][0], 'contorno', 0, 4)
# costuras: pixel de uma peca de aco cujo vizinho de cima/esquerda e outra peca de aco desenhada depois (na frente)
ordem = list(pecas.keys())
for i, nome in enumerate(ordem):
    m, rp = pecas[nome]
    if rp != 'aco' or nome in ('lamina', 'guarda', 'pomo'):
        continue
    frente = np.zeros((H, W), bool)
    for nome2 in ordem[i + 1:]:
        m2, rp2 = pecas[nome2]
        if rp2 in ('aco', 'tabardo', 'couro') and nome2 not in ('lamina', 'guarda', 'pomo'):
            frente |= m2
    vis = m & ~frente
    seam = vis & ndi.binary_dilation(frente) & ~borda_foco
    put(seam, 'aco', 0, 4)
# contorno interno do braco da frente (separa braco/antebraco/manopla da coxa e do peito, mesmo material)
grupo_braco = pecas['braco'][0] | pecas['antebraco'][0] | pecas['manopla'][0] | pecas['ombro1'][0]
anel = grupo_braco & ~ndi.binary_erosion(grupo_braco) & ~lado_luz
put(anel & ~(viz_dir | viz_cima), 'contorno', 0, 4)
coxa_vis = (pecas['coxa1'][0] | pecas['joelho'][0] | pecas['canela1'][0] | pecas['peito'][0]) & ~grupo_braco
put(coxa_vis & ndi.binary_dilation(grupo_braco) & ~borda_foco, 'aco', 0, 4)
# oclusao de contato: costas contra o tronco
contato = tronco & ndi.binary_dilation(foco, iterations=2) & ~foco
put(contato, 'casca', 0, 5)

# ----------------------------------------------------------------------------------------------------------------------
# 9. SOMBRAS PROJETADAS no chao (luz baixa da direita): projecao da altura para a esquerda
def projetar(mask, chao_y, k=1.25, achat=0.10):
    s = np.zeros((H, W), bool)
    ys, xs = np.nonzero(mask)
    hgt = chao_y - ys
    ok = hgt >= 0
    sx = np.round(xs[ok] - hgt[ok] * k).astype(int); sy = np.round(chao_y + hgt[ok] * achat - 1).astype(int)
    v = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
    s[sy[v], sx[v]] = True
    return ndi.binary_closing(ndi.binary_dilation(s, iterations=1), iterations=2)

sombra_proj = projetar(foco & (yy < GY), GY) | projetar(tronco & (yy > 70), 156, k=1.0, achat=0.05)
sombra_proj |= ndi.binary_dilation(foco & (yy >= GY - 6), iterations=2)          # contato corpo/grama
sombra_proj &= ~foco & ~tronco & chao & (yy >= 140)
SOMBRA |= sombra_proj
area_s = SOMBRA & gram & ~foco & ~tronco
cur = np.zeros((H, W), int)
for i, c in enumerate(R['esmeralda']):
    cur[(img == c).all(-1)] = i
put(area_s, 'esmeralda', np.clip(cur - 2, 0, 5), 3)
put(sombra_proj & ~foco & ~tronco & (yy >= GY - 1) & (yy <= GY + 1) & (xx > 160) & (xx < 250), 'esmeralda', 0, 3)
put(cam & SOMBRA, 'caminho', 0, 2)

# ----------------------------------------------------------------------------------------------------------------------
# 10. LAMINAS DE GRAMA e FLORES (primeiro plano; algumas por cima dos pes do cavaleiro)
gram_zone = chao & (z >= lim_g)
n_lam = 1400
for _ in range(n_lam):
    x = int(rng.integers(0, W)); y = int(rng.integers(118, H))
    if not gram_zone[y, x] or tronco[y, x]:
        continue
    zz = z[y, x]
    if foco[y, x] and y < GY - 2:
        continue
    L = int(1 + zz * rng.integers(2, 7))
    lean = rng.choice([-1, 0, 0, 1])
    sombra = SOMBRA[y, x]
    base_i = int(np.clip(3 + (zz > 0.75) - 2 * sombra, 0, 5))
    for k in range(L):
        px = x + (lean if k >= L - 1 and L > 2 else 0); py = y - k
        if 0 <= px < W and 0 <= py < H and (not foco[py, px] or py >= GY - 2):
            tone = base_i + (1 if k == L - 1 else 0) - (1 if k == 0 else 0)
            img[py, px] = R['esmeralda'][int(np.clip(tone, 0, 5))]

cores_flor = ['flor_v', 'flor_a', 'flor_am', 'flor_r', 'flor_b']
for _ in range(520):
    x = int(rng.integers(0, W)); y = int(rng.integers(124, H))
    if not gram_zone[y, x] or tronco[y, x] or (foco[y, x] and y < GY):
        continue
    zz = z[y, x]
    if rng.random() > zz ** 1.4:
        continue
    cf = cores_flor[int(rng.integers(0, len(cores_flor)))]
    tone = 0 if SOMBRA[y, x] else 1
    if zz < 0.7:                                      # longe: 1 px
        img[y, x] = R[cf][tone]
    else:                                             # perto: cruz de 5 px com miolo e haste
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            px, py = x + dx, y + dy
            if 0 <= px < W and 0 <= py < H:
                img[py, px] = R[cf][tone if dx >= 0 else 0]
        img[y, x] = R['flor_am'][1] if cf != 'flor_am' else R['ninho'][2]
        for k in range(2, 2 + int(rng.integers(1, 4))):
            if y + k < H:
                img[y + k, x] = R['esmeralda'][2]
    plano[y, x] = 3

# ----------------------------------------------------------------------------------------------------------------------
# limpeza: pixel isolado (difere dos 8 vizinhos) no ceu, fundo, meio e copa vira a cor mais comum da vizinhanca.
# Na frente (flores, laminas) e no foco (olho, brilhos) o pixel solto e textura/detalhe intencional e fica.
def limpar(planos_alvo):
    code = img[..., 0].astype(int) * 65536 + img[..., 1].astype(int) * 256 + img[..., 2]
    pad = np.pad(code, 1, mode='edge')
    viz = [pad[1 + dy:H + 1 + dy, 1 + dx:W + 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
    iso = np.ones((H, W), bool)
    for v_ in viz:
        iso &= v_ != code
    iso &= np.isin(plano, planos_alvo)
    for y, x in zip(*np.nonzero(iso)):
        vals, cnt = np.unique([v_[y, x] for v_ in viz], return_counts=True)
        c = int(vals[cnt.argmax()])
        img[y, x] = (c >> 16, (c >> 8) & 255, c & 255)
    return int(iso.sum())

print('isolados limpos:', limpar([0, 1, 2, 5]), limpar([0, 1, 2, 5]))

# saida
assert all(tuple(c) in set(PALETA) for c in np.unique(img.reshape(-1, 3), axis=0)), 'cor fora da paleta'
Image.fromarray(img, 'RGB').save(os.path.join(OUT, 'cena.png'))
Image.fromarray(img, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, 'cena_x4.png'))
lum = (0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]).astype(np.uint8)
sil = np.where(foco | tronco | copa, 0, 255).astype(np.uint8)
painel = np.concatenate([img, np.repeat(sil[..., None], 3, -1), np.repeat(lum[..., None], 3, -1)], 1)
Image.fromarray(painel).resize((painel.shape[1] * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, 'painel.png'))
np.savez_compressed(os.path.join(OUT, 'mascaras.npz'), foco=foco, tronco=tronco, copa=copa, sombra=sombra_proj,
                    plano=plano, paleta=np.array(PALETA, np.uint8))
print('cores na paleta:', len(PALETA), '| cores usadas:', len(np.unique(img.reshape(-1, 3), axis=0)))
