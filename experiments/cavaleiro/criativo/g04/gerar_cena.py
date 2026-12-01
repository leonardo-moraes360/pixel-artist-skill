"""Gerador da cena 'cavaleiro escorado na árvore' (g04), roteiro escolhido: variante 1 do roteiro.py --seed 104.

Gera:
  miniaturas.png  (4 miniaturas 48x27, 4 valores cada, ampliadas 4x lado a lado)
  cena.png        (320x180, opaca, só cores da paleta mestre)
  cena_x4.png     (4x nearest)
  checks.json     (checks de paleta, alfa, pixels isolados, sombras etc.)
Uso: python -I gerar_cena.py  (numpy, scipy, Pillow)
"""
import json, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
RNG = np.random.default_rng(104)

# ------------------------------------------------------------------ paleta mestre
RAMPAS = {
    # céu de tempestade (escuro -> fresta clara junto ao horizonte)
    'ceu':    [(30, 32, 58), (42, 46, 78), (58, 64, 100), (80, 90, 126), (118, 128, 158), (168, 176, 190), (222, 220, 202)],
    # plano distante: colina e castelo (2 tons cada)
    'colina': [(60, 78, 102), (78, 98, 116)],
    'castelo': [(50, 56, 88), (84, 96, 124)],
    # vila (plano intermediário-distante)
    'parede': [(98, 108, 128), (128, 136, 150)],
    'telhado': [(72, 64, 98), (96, 84, 120)],
    # campo distante (antes da vila)
    'campo_long': [(52, 98, 96), (66, 120, 104), (84, 142, 112)],
    # caminho de terra
    'caminho': [(98, 96, 108), (134, 128, 126), (168, 160, 146)],
    # grama esmeralda (primeiro e segundo plano)
    'esmeralda': [(8, 44, 42), (12, 72, 56), (20, 106, 70), (34, 142, 84), (62, 180, 100), (124, 212, 124)],
    # casca e copa
    'casca': [(32, 24, 38), (56, 40, 50), (86, 62, 62), (122, 90, 78)],
    'copa':  [(10, 32, 38), (18, 54, 50), (30, 82, 62), (56, 116, 76)],
    # cavaleiro
    'aco':   [(24, 28, 46), (48, 56, 80), (76, 88, 116), (128, 140, 162), (194, 204, 214), (250, 248, 236)],
    'tabardo': [(56, 34, 92), (86, 52, 132), (122, 78, 172), (160, 116, 206)],
    'pele':  [(112, 64, 66), (170, 106, 90), (218, 158, 126)],
    'cabelo': [(40, 28, 34), (70, 48, 46), (104, 72, 58)],
    'couro': [(50, 34, 38), (84, 58, 52), (118, 84, 66)],
    # flores (escuro, base, claro)
    'fl_verm': [(140, 26, 56), (212, 50, 72), (246, 112, 112)],
    'fl_amar': [(186, 130, 36), (240, 198, 64), (252, 236, 150)],
    'fl_bran': [(170, 176, 190), (236, 236, 226)],
    'fl_rosa': [(176, 76, 128), (240, 140, 180)],
    'fl_viol': [(92, 58, 150), (150, 98, 214)],
    'fl_azul': [(56, 92, 180), (96, 152, 234)],
    'fl_lara': [(190, 82, 34), (242, 136, 54)],
}
CONTORNO = (20, 22, 36)
PALETA = sorted({CONTORNO} | {c for r in RAMPAS.values() for c in r})


def R(nome, i):
    r = RAMPAS[nome]
    return r[int(np.clip(i, 0, len(r) - 1))]


# ------------------------------------------------------------------ utilidades
def ruido(h, w, escala, rng, oct=3):
    """fBm suave por interpolação de grades aleatórias (valores ~0..1)."""
    acc = np.zeros((h, w)); amp = 1.0; tot = 0
    for o in range(oct):
        s = max(2, int(escala / (2 ** o)))
        g = rng.random((h // s + 3, w // s + 3))
        z = ndi.zoom(g, s, order=3)[:h, :w]
        acc += amp * z; tot += amp; amp *= 0.5
    return acc / tot


def capsula(a, b, r, shape=(H, W)):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    ax, ay = a; bx, by = b
    dx, dy = bx - ax, by - ay
    t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
    px, py = ax + t * dx, ay + t * dy
    return (xx - px) ** 2 + (yy - py) ** 2 <= r * r


def elipse(cx, cy, rx, ry, shape=(H, W)):
    yy, xx = np.mgrid[0:shape[0], 0:shape[1]]
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1


def poligono(pts, shape=(H, W)):
    im = Image.new('L', (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon(pts, fill=1)
    return np.array(im).astype(bool)


LUZ = np.array([-0.86, -0.51])  # aponta para a luz: esquerda, um pouco acima (sol baixo sob as nuvens)


def campo_luz(mask, sigma=None):
    """Campo de sombreamento por peça: normal aproximada da máscara borrada · luz, mais profundidade."""
    if not mask.any():
        return np.zeros(mask.shape)
    if sigma is None:
        ys, xs = np.nonzero(mask)
        sigma = max(1.0, min(np.ptp(xs) + 1, np.ptp(ys) + 1) / 3.5)
    b = ndi.gaussian_filter(mask.astype(float), sigma)
    gy, gx = np.gradient(b)
    nx, ny = -gx, -gy
    n = np.hypot(nx, ny) + 1e-6
    d = ndi.distance_transform_edt(mask)
    w = np.clip(n / (n[mask].max() + 1e-6) * 1.6, 0, 1)
    v = (nx / n * LUZ[0] + ny / n * LUZ[1]) * w
    return v + 0.05 * np.clip(d, 0, 4)


def quantizar(v, mask, limiares):
    """Converte campo float em índice de rampa: limiares crescentes."""
    idx = np.zeros(v.shape, int)
    for t in limiares:
        idx += (v > t)
    return np.where(mask, idx, -1)


class Tela:
    def __init__(self):
        self.rgb = np.zeros((H, W, 3), np.uint8)
        self.camada = np.full((H, W), '', object)

    def pinta(self, mask, cor, nome=''):
        self.rgb[mask] = cor
        if nome:
            self.camada[mask] = nome

    def pinta_rampa(self, idx, rampa, nome=''):
        r = np.array(RAMPAS[rampa], np.uint8)
        m = idx >= 0
        self.rgb[m] = r[np.clip(idx[m], 0, len(r) - 1)]
        if nome:
            self.camada[m] = nome


# ------------------------------------------------------------------ cena
HORIZ = 114


def colina_y(x):
    return HORIZ - 50 * np.exp(-np.abs((x - 82) / 56.0) ** 2.0) - 6 * np.exp(-((x - 150) / 40.0) ** 2)


def ceu(t):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    # nuvens de tempestade em bancos horizontais: ruído gerado estreito e esticado 5x na horizontal
    n0 = ruido(H, W // 5 + 2, 9, np.random.default_rng(7), 3)
    n = ndi.zoom(n0, (1, 5), order=1)[:, :W]
    # gradiente: escuro no alto, fresta clara junto ao horizonte, mais clara à esquerda (sol escondido atrás da colina)
    g = (yy / HORIZ) ** 2.2
    sol = np.exp(-(((xx - 40) / 80) ** 2 + ((yy - 106) / 20) ** 2))
    # brilho difuso atrás da colina e do castelo: o céu distante se aproxima do valor do plano mais distante
    halo = np.exp(-(((xx - 78) / 80) ** 2 + ((yy - 66) / 44) ** 2))
    v = 0.55 * g + 0.55 * sol + 0.30 * halo + 0.34 * (n - 0.5) * (1 - 0.4 * g) * (1 - 0.7 * halo)
    # base das nuvens mais clara (sol baixo ilumina por baixo): onde o ruído cai de cima para baixo
    dn = np.roll(n, -2, axis=0) - n
    v += 0.10 * (dn < -0.04) * (g < 0.8)
    idx = np.clip(np.digitize(v, [0.08, 0.20, 0.33, 0.48, 0.62, 0.80]), 0, 6)
    m = yy < HORIZ + 2
    t.pinta_rampa(np.where(m, idx, -1), 'ceu', 'ceu')


def colina_castelo(t):
    yy, xx = np.mgrid[0:H, 0:W]
    yc = colina_y(xx.astype(float))
    m = (yy >= np.round(yc)) & (yy < HORIZ + 2)
    idx = np.zeros((H, W), int)
    # aro de luz na crista esquerda (sol atrás, à esquerda)
    borda = m & ~np.roll(m, 1, axis=0)
    aro = borda | (np.roll(borda, 1, axis=0) & (xx < 80))
    idx[aro & (xx < 112)] = 1
    t.pinta_rampa(np.where(m, idx, -1), 'colina', 'fundo')
    # castelo no topo
    base = int(round(colina_y(82))) + 3
    c = np.zeros((H, W), bool)
    def ret(x0, y0, x1, y1):
        c[y0:y1, x0:x1] = True
    ret(56, base - 11, 110, base + 3)          # muralha
    for x0 in range(56, 110, 3):               # ameias da muralha
        ret(x0, base - 13, x0 + 2, base - 11)
    torres = [(52, 59, base - 20), (68, 74, base - 18), (97, 103, base - 19), (107, 113, base - 15)]
    for x0, x1, top in torres:
        ret(x0, top, x1, base + 3)
        for xx0 in range(x0, x1, 2):
            if (xx0 - x0) % 4 == 0:
                ret(xx0, top - 2, min(xx0 + 2, x1), top)
    ret(78, base - 30, 91, base - 8)           # torre de menagem
    for xx0 in range(78, 91, 3):
        ret(xx0, base - 32, xx0 + 2, base - 30)
    ret(84, base - 37, 85, base - 32)          # mastro
    ret(85, base - 37, 88, base - 35)          # bandeira
    # cada coluna do castelo desce até encostar na colina (nada flutua sobre o céu)
    for x in range(W):
        col = np.nonzero(c[:, x])[0]
        if len(col):
            c[col.min():int(round(colina_y(float(x)))) + 2, x] = True
    cidx = np.zeros((H, W), int)
    # face esquerda de cada torre recebe a luz de recorte (1 px)
    esq = c & ~np.roll(c, 1, axis=1)
    cidx[esq] = 1
    cidx[c & (yy == base - 31)] = 1
    t.pinta_rampa(np.where(c, cidx, -1), 'castelo', 'fundo')
    t.pinta(c & (xx >= 85) & (xx < 88) & (yy >= base - 37) & (yy < base - 35), RAMPAS['telhado'][1], 'fundo')
    return base


def campo_longe(t):
    """Faixa de campo distante e sopé onde fica a vila."""
    yy, xx = np.mgrid[0:H, 0:W]
    ond = 108 + 3 * np.sin(xx / 23.0) + 2 * np.sin(xx / 9.0 + 1)
    m = (yy >= ond) & (yy < HORIZ + 8)
    v = (yy - ond) / 10.0
    idx = np.clip(np.digitize(v, [0.35, 0.9]), 0, 2)
    t.pinta_rampa(np.where(m, idx, -1), 'campo_long', 'longe')


def vila(t):
    casas = [(118, 112, 7, 5), (127, 113, 6, 4), (135, 111, 8, 5), (145, 113, 6, 4), (153, 112, 7, 5),
             (163, 113, 6, 4), (171, 112, 8, 5), (181, 113, 6, 4), (140, 117, 7, 4), (159, 118, 8, 4), (176, 117, 6, 4)]
    for (x, yb, w, h) in casas:
        # parede: face esquerda iluminada
        t.pinta(np.pad(np.ones((h, 2), bool), ((yb - h, H - yb), (x, W - x - 2))), RAMPAS['parede'][1], 'vila')
        t.pinta(np.pad(np.ones((h, w - 2), bool), ((yb - h, H - yb), (x + 2, W - x - w))), RAMPAS['parede'][0], 'vila')
        # telhado triangular
        topo = yb - h
        rh = (w + 1) // 2
        for k in range(rh):
            y = topo - rh + k
            x0, x1 = x + (w // 2) - k - 1, x + (w // 2) + k + 1
            t.rgb[y, max(x0, x - 1):min(x1, x + w + 1)] = RAMPAS['telhado'][0]
            t.rgb[y, max(x0, x - 1):min(x0 + 1, x + w + 1)] = RAMPAS['telhado'][1]
            t.camada[y, max(x0, x - 1):min(x1, x + w + 1)] = 'vila'
        # porta/janela 1 px
        t.rgb[yb - 2, x + w - 3] = RAMPAS['telhado'][0]
    # igreja com torre
    x, yb = 148, 111
    t.rgb[yb - 13:yb - 5, x:x + 3] = RAMPAS['parede'][0]
    t.rgb[yb - 13:yb - 5, x] = RAMPAS['parede'][1]
    for k in range(4):
        t.rgb[yb - 17 + k, x + 1 - k // 2:x + 2 + k // 2] = RAMPAS['telhado'][0]
    t.rgb[yb - 17, x + 1] = RAMPAS['telhado'][1]


def bezier(p0, p1, p2, n=400):
    tt = np.linspace(0, 1, n)[:, None]
    return (1 - tt) ** 2 * np.array(p0) + 2 * (1 - tt) * tt * np.array(p1) + tt ** 2 * np.array(p2), tt[:, 0]


def caminho(t):
    pts, tt = bezier((236, 160), (150, 136), (162, 118))
    m = np.zeros((H, W), bool); lado = np.zeros((H, W))
    yy, xx = np.mgrid[0:H, 0:W]
    for (px, py), s in zip(pts, tt):
        r = 6.5 * (1 - s) + 0.8
        d = ((xx - px) / 1.0) ** 2 + ((yy - py) / 0.55) ** 2
        mm = d <= r * r
        m |= mm
        lado = np.where(mm, np.maximum(lado, (xx - px) / max(r, 1)), lado)
    longe = yy < 124
    idx = np.where(lado < -0.35, 2, 1)
    idx = np.where(lado > 0.55, 0, idx)
    idx = np.where(longe, np.where(lado < 0, 1, 0), idx)
    t.pinta_rampa(np.where(m, idx, -1), 'caminho', 'caminho')
    return m


def campo_meio(t, caminho_m):
    yy, xx = np.mgrid[0:H, 0:W]
    m = (yy >= HORIZ + 4) & ~caminho_m
    m &= ~((t.camada == 'longe') & (yy < HORIZ + 8))
    n = ruido(H, W, 18, np.random.default_rng(21), 3)
    prof = np.clip((yy - HORIZ) / (H - HORIZ), 0, 1)
    v = 0.32 + 0.5 * prof + 0.22 * (n - 0.5) + 0.12 * np.sin(xx / 30.0 + yy / 9.0) * (1 - prof)
    # tufos: textura em aglomerados, mais densa perto
    tufo = ruido(H, W, 3, np.random.default_rng(22), 1)
    v += (tufo - 0.5) * (0.25 + 0.45 * prof)
    idx = np.clip(np.digitize(v, [0.05, 0.28, 0.48, 0.72, 0.98]), 1, 5)
    idx = np.where(prof < 0.25, np.clip(idx, 2, 4), idx)
    t.pinta_rampa(np.where(m, idx, -1), 'esmeralda', 'meio')
    # transição suave entre campo distante (azulado) e esmeralda: 1 linha do tom 0 do campo longe
    borda = m & ((yy == HORIZ + 4) | (yy == HORIZ + 5)) & (t.camada != 'caminho')
    t.pinta(borda & (xx % 3 != 0), RAMPAS['campo_long'][2], 'meio')


def flores_meio(t):
    """Flores pequenas espalhadas no plano do meio (1 px longe, 1-2 px mais perto)."""
    cores = ['fl_verm', 'fl_amar', 'fl_bran', 'fl_rosa', 'fl_viol', 'fl_azul', 'fl_lara']
    rng = np.random.default_rng(31)
    for _ in range(190):
        y = int(HORIZ + 7 + (152 - HORIZ - 7) * rng.random() ** 0.6)
        x = int(rng.integers(0, W))
        if t.camada[y, x] != 'meio':
            continue
        c = cores[rng.integers(len(cores))]
        prof = (y - HORIZ) / (H - HORIZ)
        t.rgb[y, x] = RAMPAS[c][-1]
        if prof > 0.55 and rng.random() < 0.6 and x + 1 < W and t.camada[y, x + 1] == 'meio':
            t.rgb[y, x + 1] = RAMPAS[c][0]


def arvore(t):
    yy, xx = np.mgrid[0:H, 0:W]
    # tronco levemente inclinado com raízes
    esq = lambda y: 262 - 0.04 * (158 - y)
    dirx = lambda y: 285 + 0.03 * (158 - y)
    tronco = np.zeros((H, W), bool)
    for y in range(30, 160):
        a, b = esq(y), dirx(y)
        if y > 146:  # raízes
            f = (y - 146) / 12.0
            a -= 10 * f ** 1.6; b += 12 * f ** 1.6
        tronco[y, int(round(a)):int(round(b))] = True
    galho1 = capsula((266, 70), (236, 46), 3.2) | capsula((236, 46), (222, 40), 2)
    galho2 = capsula((280, 60), (306, 36), 3.5)
    madeira = tronco | galho1 | galho2
    v = campo_luz(madeira, sigma=4)
    # textura de casca: estrias verticais irregulares
    n = ruido(H, W, 2, np.random.default_rng(41), 1)
    estria = ((xx + (yy // 7) % 2 * 2) % 5 == 0) & (n > 0.45)
    idx = quantizar(v, madeira, [-0.35, 0.05, 0.45])
    idx = np.where(estria & madeira & (idx > 0), idx - 1, idx)
    t.pinta_rampa(idx, 'casca', 'arvore')
    # copa: aglomerados de círculos, cada um sombreado
    rng = np.random.default_rng(43)
    blobs = [(222, 36, 15), (246, 22, 19), (276, 18, 22), (305, 30, 20), (300, 6, 18), (258, 50, 13),
             (236, 52, 10), (290, 48, 14), (316, 52, 11), (212, 20, 11), (264, 0, 16), (318, 12, 12)]
    for _ in range(18):
        bx, by, br = blobs[rng.integers(len(blobs))]
        blobs.append((bx + int(rng.integers(-12, 13)), by + int(rng.integers(-8, 10)), int(rng.integers(5, 9))))
    copa = np.zeros((H, W), bool)
    cidx = np.full((H, W), -1)
    for (bx, by, br) in sorted(blobs, key=lambda b: -b[1]):
        mb = elipse(bx, by, br, br * 0.8)
        if not mb.any():
            continue
        vb = campo_luz(mb, sigma=br / 2.5)
        # a parte de cima do agrupamento é a mais escura; a borda esquerda/baixa recebe o sol baixo
        ib = quantizar(vb - 0.15 * (by < 20), mb, [-0.30, 0.10, 0.50])
        cidx = np.where(mb, ib, cidx)
        copa |= mb
    # recorte irregular da borda (folhas)
    bordas = copa & ~ndi.binary_erosion(copa)
    nb = ruido(H, W, 2, np.random.default_rng(44), 1)
    copa &= ~(bordas & (nb > 0.62))
    cidx[~copa] = -1
    # textura folhosa: pontos do tom vizinho em aglomerados
    nf = ruido(H, W, 2, np.random.default_rng(45), 1)
    cidx = np.where(copa & (nf > 0.70) & (cidx > 0), cidx - 1, cidx)
    cidx = np.where(copa & (nf < 0.22) & (cidx < 3) & (cidx >= 1), cidx + 1, cidx)
    t.pinta_rampa(cidx, 'copa', 'copa')
    return tronco | galho1 | galho2, copa


def sombra_chao(t, mask_obj, comprimento, rampa_chao='esmeralda'):
    """Sombra projetada para a direita (luz da esquerda) sobre o chão de grama: desce 1-2 tons."""
    ys, xs = np.nonzero(mask_obj)
    pe = ys.max()
    s = np.zeros((H, W), bool)
    for x, y in zip(xs, ys):
        h = pe - y
        dx = int(round(h * comprimento))
        yy = pe - int(round(h * 0.18))
        if 0 <= x + dx < W and 0 <= yy < H:
            s[yy, x + dx] = True
    s = ndi.binary_closing(s, iterations=1)
    return s


def aplica_sombra(t, s, passos=2):
    r = np.array(RAMPAS['esmeralda'])
    m = s & np.isin(t.camada, ['meio', 'frente'])
    for y, x in zip(*np.nonzero(m)):
        c = tuple(int(v) for v in t.rgb[y, x])
        k = [tuple(int(v) for v in z) for z in r].index(c) if c in [tuple(z) for z in r] else 3
        t.rgb[y, x] = r[max(0, k - passos)]


def cavaleiro(t):
    """Cavaleiro sentado, 3/4 virado para a esquerda (olhando o castelo), costas no tronco.
    Cabeça = 10 px (cânone 7,5 cabeças -> 75 px em pé); sentado ocupa ~40 px."""
    aco_l = [-0.50, -0.10, 0.30, 0.75]
    pecas = []   # (nome, máscara, rampa, limiares, viés) em ordem de profundidade (de trás para a frente)
    # braço de trás: mão apoiada no chão junto ao tronco
    pecas.append(('braco_tras', capsula((259, 137), (261, 154), 2.8), 'aco', aco_l, -0.45))
    # perna de trás estendida
    pecas.append(('coxa_tras', capsula((246, 155), (229, 156), 4.2), 'aco', aco_l, -0.30))
    pecas.append(('canela_tras', capsula((229, 156), (213, 157), 3.3), 'aco', aco_l, -0.30))
    pecas.append(('pe_tras', poligono([(206, 150), (210, 149), (214, 153), (214, 159), (205, 159), (205, 152)]), 'aco', aco_l, -0.20))
    # tronco
    pecas.append(('pelve', elipse(250, 154, 8.5, 5.5), 'aco', aco_l, -0.05))
    pecas.append(('couraca', capsula((251, 150), (255, 138), 7.6), 'aco', aco_l, 0.05))
    pecas.append(('tabardo', poligono([(246, 140), (251, 138), (256, 141), (257, 156), (251, 159), (240, 159), (243, 150)]), 'tabardo', [-0.35, 0.0, 0.40], 0.05))
    pecas.append(('aba', poligono([(244, 150), (250, 151), (247, 158), (238, 158)]), 'tabardo', [-0.35, 0.0, 0.40], -0.1))
    pecas.append(('cinto', poligono([(244, 148), (257, 149), (257, 151), (244, 150)]), 'couro', [0.35, 0.9], 0.0))
    pecas.append(('gorjal', elipse(256, 132, 4.5, 2.5), 'aco', aco_l, 0.0))
    # perna da frente, joelho erguido
    pecas.append(('coxa', capsula((249, 154), (236, 139), 4.6), 'aco', aco_l, 0.05))
    pecas.append(('canela', capsula((236, 140), (229, 156), 3.4), 'aco', aco_l, -0.15))
    pecas.append(('joelheira', elipse(236, 139, 3.6, 3.4), 'aco', aco_l, 0.20))
    pecas.append(('pe', poligono([(221, 154), (230, 153), (232, 156), (232, 159), (219, 159), (219, 157)]), 'aco', aco_l, 0.0))
    # braço da frente apoiado no joelho, mão pendendo além dele
    pecas.append(('braco', capsula((253, 139), (244, 141), 3.1), 'aco', aco_l, 0.0))
    pecas.append(('antebraco', capsula((244, 141), (233, 135), 2.8), 'aco', aco_l, 0.10))
    pecas.append(('ombreira', elipse(254, 136, 5.6, 4.4), 'aco', aco_l, 0.15))
    pecas.append(('manopla', capsula((231, 136), (229, 140), 2.4), 'aco', aco_l, 0.10))

    pid = np.full((H, W), -1)
    idxs = {}
    for i, (nome, m, rampa, lim, vies) in enumerate(pecas):
        idxs[nome] = quantizar(campo_luz(m) + vies, m, lim)
        pid[m] = i
    for i, (nome, m, rampa, lim, vies) in enumerate(pecas):
        vis = pid == i
        t.pinta_rampa(np.where(vis, idxs[nome], -1), rampa, 'cavaleiro')
    # contorno interno: borda de cada peça contra peça que está atrás dela -> tom escuro da rampa do aço
    for i, (nome, m, rampa, lim, vies) in enumerate(pecas):
        vis = pid == i
        atras = np.zeros((H, W), bool)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            viz = np.roll(pid, (dy, dx), axis=(0, 1))
            atras |= (viz >= 0) & (viz < i)
        atras &= vis
        if rampa == 'aco':
            t.pinta(atras, RAMPAS['aco'][1], 'cavaleiro')
        elif rampa == 'tabardo':
            t.pinta(atras, RAMPAS['tabardo'][0], 'cavaleiro')
    uniao = pid >= 0

    # cabeça desenhada à mão (11x11), virada para a esquerda: cabelo, pele, olho, barba curta
    cab = ["....HHHH...",
           "..HHHHHHHH.",
           ".HHHHHHHHHH",
           ".HHHHHHHHHH",
           ".HSSSHHHHHH",
           "SSESSSHHHHH",
           "SSSSSSSHHH.",
           ".SSSSSSSH..",
           "..MSSBBB...",
           "..BBBBBB...",
           "...BBBB...."]
    x0, y0 = 250, 120
    cabm = np.zeros((H, W), bool)
    for r, linha in enumerate(cab):
        for c, ch in enumerate(linha):
            if ch != '.':
                cabm[y0 + r, x0 + c] = True
    vcab = campo_luz(cabm, sigma=2.5)
    for r, linha in enumerate(cab):
        for c, ch in enumerate(linha):
            y, x = y0 + r, x0 + c
            if ch == 'H':
                k = 2 if vcab[y, x] > 0.30 else (1 if vcab[y, x] > -0.30 else 0)
                t.rgb[y, x] = RAMPAS['cabelo'][k]
            elif ch == 'B':
                t.rgb[y, x] = RAMPAS['cabelo'][1 if c < 5 else 0]
            elif ch == 'S':
                k = 2 if vcab[y, x] > 0.10 else (1 if vcab[y, x] > -0.40 else 0)
                t.rgb[y, x] = RAMPAS['pele'][k]
            elif ch == 'E':
                t.rgb[y, x] = CONTORNO
            elif ch == 'M':
                t.rgb[y, x] = RAMPAS['pele'][0]
            if ch != '.':
                t.camada[y, x] = 'cavaleiro'
    uniao |= cabm

    yy, xx = np.mgrid[0:H, 0:W]
    # espada fincada no chão, à esquerda do elmo
    lam = (xx >= 181) & (xx <= 182) & (yy >= 138) & (yy <= 159)
    t.pinta(lam, RAMPAS['aco'][3], 'cavaleiro'); t.pinta(lam & (xx == 182), RAMPAS['aco'][2], 'cavaleiro')
    t.rgb[140:143, 181] = RAMPAS['aco'][4]
    guarda = (xx >= 177) & (xx <= 186) & (yy >= 136) & (yy <= 137)
    t.pinta(guarda, RAMPAS['couro'][2], 'cavaleiro'); t.pinta(guarda & (yy == 137), RAMPAS['couro'][1], 'cavaleiro')
    cabo = (xx >= 181) & (xx <= 182) & (yy >= 131) & (yy <= 135)
    t.pinta(cabo, RAMPAS['couro'][1], 'cavaleiro'); t.pinta(cabo & (xx == 181), RAMPAS['couro'][2], 'cavaleiro')
    pomo = (xx >= 180) & (xx <= 183) & (yy >= 129) & (yy <= 130)
    t.pinta(pomo, RAMPAS['aco'][3], 'cavaleiro'); t.rgb[129, 180] = RAMPAS['aco'][4]
    espada = lam | guarda | cabo | pomo
    uniao |= espada

    # elmo (elmo de balde) pousado na grama, com penacho violeta caído
    elmo = poligono([(188, 147), (198, 147), (200, 150), (200, 159), (187, 159), (187, 150)])
    t.pinta_rampa(quantizar(campo_luz(elmo, sigma=3) + 0.1, elmo, aco_l), 'aco', 'cavaleiro')
    t.rgb[151, 188:199] = RAMPAS['aco'][0]            # viseira
    t.rgb[154, 191:196:2] = RAMPAS['aco'][1]          # respiros
    t.rgb[156, 191:196:2] = RAMPAS['aco'][1]
    t.rgb[148:159, 193] = np.where(np.arange(148, 159)[:, None] == 151, RAMPAS['aco'][0], RAMPAS['aco'][4])  # aresta frontal
    pen = capsula((196, 146), (203, 141), 1.8) | capsula((203, 141), (207, 144), 1.4)
    qp = quantizar(campo_luz(pen, 1.2), pen, [-0.2, 0.3])
    t.pinta_rampa(np.where(qp >= 0, qp + 1, -1), 'tabardo', 'cavaleiro')
    uniao |= elmo | pen

    # margarida na manopla (detalhe narrativo): miolo amarelo e as últimas pétalas
    t.rgb[144, 227] = RAMPAS['fl_amar'][1]
    t.rgb[143, 227] = RAMPAS['fl_bran'][1]
    t.rgb[144, 226] = RAMPAS['fl_bran'][1]
    t.rgb[145, 227] = RAMPAS['fl_bran'][0]
    t.rgb[142:144, 228] = RAMPAS['esmeralda'][2]   # caule saindo dos dedos
    flor = np.zeros((H, W), bool); flor[143:146, 226:228] = True; flor[142:144, 228] = True
    t.camada[flor] = 'cavaleiro'
    uniao |= flor

    # buracos de 1 px dentro da silhueta (entre mão e joelho) viram aço escuro; o vão maior sob o joelho é espaço negativo
    bur, nb = ndi.label(ndi.binary_fill_holes(uniao) & ~uniao)
    for k in range(1, nb + 1):
        if (bur == k).sum() <= 2:
            t.pinta(bur == k, RAMPAS['aco'][1], 'cavaleiro'); uniao |= bur == k
    # contorno seletivo da silhueta: lado da sombra e de baixo -> cor de contorno (fora da silhueta);
    # lado da luz -> tom mais escuro da rampa do próprio material (dentro da silhueta)
    dist_luz = np.zeros((H, W))
    fora = ndi.binary_dilation(uniao) & ~uniao
    dentro_borda = uniao & ~ndi.binary_erosion(uniao)
    bl = ndi.gaussian_filter(uniao.astype(float), 1.5)
    gy, gx = np.gradient(bl)
    nx, ny = -gx, -gy
    nn = np.hypot(nx, ny) + 1e-6
    luzdot = (nx * LUZ[0] + ny * LUZ[1]) / nn
    aco = [tuple(c) for c in RAMPAS['aco']]
    for y, x in zip(*np.nonzero(fora)):
        if luzdot[y, x] <= 0.2 or ny[y, x] / nn[y, x] > 0.6:
            if t.camada[y, x] == 'arvore':
                t.rgb[y, x] = RAMPAS['casca'][0]
            else:
                t.rgb[y, x] = CONTORNO
            t.camada[y, x] = 'contorno'
    for y, x in zip(*np.nonzero(dentro_borda & ~cabm & ~espada)):
        if luzdot[y, x] > 0.2:
            c = tuple(int(v) for v in t.rgb[y, x])
            if c in aco:
                # aro de luz do sol baixo: no aço polido a borda iluminada fica clara, não escura
                t.rgb[y, x] = RAMPAS['aco'][4] if (y + x) % 3 else RAMPAS['aco'][3]
            elif c in [tuple(z) for z in RAMPAS['tabardo']]:
                t.rgb[y, x] = RAMPAS['tabardo'][0]
    return uniao, cabm, espada


def luz_recorte(t, uniao):
    """Brilhos especulares pontuais no aço (ombreira, joelheira, manopla, elmo)."""
    aco = [tuple(c) for c in RAMPAS['aco']]
    for (y, x) in [(133, 251), (136, 234), (137, 234), (150, 189), (135, 230), (152, 247)]:
        c = tuple(int(v) for v in t.rgb[y, x])
        if c in aco:
            t.rgb[y, x] = RAMPAS['aco'][5]


def frente(t, protege):
    """Campo florido do primeiro plano: tufos de grama inclinados pelo vento (para a esquerda) e flores grandes."""
    yy, xx = np.mgrid[0:H, 0:W]
    rng = np.random.default_rng(51)
    base = (yy >= 158)
    n = ruido(H, W, 6, np.random.default_rng(52), 2)
    v = 0.35 + 0.4 * (n - 0.5) + 0.2 * ((yy - 158) / 22.0)
    idx = np.clip(np.digitize(v, [0.12, 0.30, 0.50]), 0, 5) + 1
    t.pinta_rampa(np.where(base, idx, -1), 'esmeralda', 'frente')
    # folhas de grama: linhas de 1 px inclinadas para a esquerda (vento), lado esquerdo iluminado
    for _ in range(950):
        x = int(rng.integers(-4, W + 4)); yb = int(rng.integers(154, H + 2))
        prof = (yb - 150) / 30.0
        h = int(rng.integers(3, 6 + int(9 * prof)))
        incl = rng.uniform(0.25, 0.6)
        tom = int(rng.choice([2, 3, 3, 4, 4, 5]))
        for k in range(h):
            y = yb - k; xk = int(round(x - incl * k))
            if 0 <= y < H and 0 <= xk < W and not protege[y, xk]:
                kk = tom if k < h - 1 else min(5, tom + 1)
                if k < 2:
                    kk = max(1, tom - 2)
                t.rgb[y, xk] = RAMPAS['esmeralda'][kk]
                t.camada[y, xk] = 'frente'
    # flores grandes: 5 px em cruz (perto) ou 3 px (mais longe), centro amarelo, tom escuro embaixo-direita
    cores = ['fl_verm', 'fl_rosa', 'fl_viol', 'fl_azul', 'fl_bran', 'fl_lara', 'fl_amar']
    pontos = []
    for _ in range(140):
        x = int(rng.integers(2, W - 2)); y = int(rng.integers(150, H - 1))
        if any(abs(x - a) < 4 and abs(y - b) < 3 for a, b in pontos):
            continue
        pontos.append((x, y))
        c = RAMPAS[cores[rng.integers(len(cores))]]
        grande = y > 164 and rng.random() < 0.7
        cel = [(0, 0, 'm')]
        if grande:
            cel += [(-1, 0, 'l'), (0, -1, 'l'), (1, 0, 'd'), (0, 1, 'd'), (-1, -1, 'l'), (1, 1, 'd'), (-1, 1, 'b'), (1, -1, 'b')]
            # caule
            for k in range(2, 5):
                if 0 <= y + k < H and not protege[y + k, x]:
                    t.rgb[y + k, x] = RAMPAS['esmeralda'][1]
        else:
            cel += [(-1, 0, 'l'), (1, 0, 'd'), (0, -1, 'b')]
        for dx, dy, tp in cel:
            X, Y = x + dx, y + dy
            if 0 <= X < W and 0 <= Y < H and not protege[Y, X]:
                if tp == 'm':
                    cor = RAMPAS['fl_amar'][1] if c is not RAMPAS['fl_amar'] else RAMPAS['fl_lara'][0]
                elif tp == 'l':
                    cor = c[-1]
                elif tp == 'd':
                    cor = c[0]
                else:
                    cor = c[-1] if len(c) == 2 else c[1]
                t.rgb[Y, X] = cor
                t.camada[Y, X] = 'frente'


def flores_grandes(t, protege):
    """Câmera rente ao chão: algumas flores muito perto da lente, grandes, na borda de baixo, com folhas escuras."""
    yy, xx = np.mgrid[0:H, 0:W]
    rng = np.random.default_rng(71)
    flores = [(10, 166, 'fl_verm', 6), (36, 177, 'fl_bran', 5), (84, 173, 'fl_amar', 5), (128, 179, 'fl_viol', 6),
              (168, 175, 'fl_rosa', 4), (284, 175, 'fl_lara', 6), (309, 163, 'fl_bran', 5)]
    for (cx, cy, nome, r) in flores:
        # caule e duas folhas escuras
        for k in range(r, H - cy + 1):
            y = cy + k
            if y < H:
                t.rgb[y, cx] = RAMPAS['esmeralda'][0]; t.rgb[y, cx + 1] = RAMPAS['esmeralda'][1]
        fol = capsula((cx, cy + r + 3), (cx - r - 3, cy + r), 1.3) | capsula((cx + 1, cy + r + 5), (cx + r + 4, cy + r + 2), 1.3)
        fol &= ~protege
        t.pinta(fol, RAMPAS['esmeralda'][1], 'frente')
        t.pinta(fol & np.roll(~fol, 1, axis=0), RAMPAS['esmeralda'][3], 'frente')
        cab = elipse(cx + 0.5, cy, r + 0.6, r * 0.8 + 0.5) & ~protege
        v = campo_luz(cab, sigma=r / 1.5)
        c = RAMPAS[nome]
        lim = [-0.25, 0.30] if len(c) == 3 else [0.05]
        idx = quantizar(v, cab, lim)
        t.pinta_rampa(idx, nome, 'frente')
        # contorno escuro de baixo/direita e divisões entre pétalas
        borda = cab & ~ndi.binary_erosion(cab)
        t.pinta(borda & (yy > cy) , c[0], 'frente')
        ang = np.arctan2(yy - cy, xx - cx - 0.5)
        div = cab & (np.abs(np.sin(ang * 2.5)) < 0.18) & (np.hypot(yy - cy, xx - cx - 0.5) > 1.2)
        t.pinta(div, c[0], 'frente')
        miolo = elipse(cx + 0.5, cy, 1.1, 0.9)
        t.pinta(miolo, RAMPAS['fl_amar'][1] if nome != 'fl_amar' else RAMPAS['fl_lara'][0], 'frente')
        t.rgb[cy - 1 if r > 3 else cy, cx] = RAMPAS['fl_amar'][2] if nome != 'fl_amar' else RAMPAS['fl_lara'][1]


def petalas(t, protege):
    """Detalhe narrativo: pétalas da margarida da manopla levadas pelo vento em fila até o castelo."""
    pts, tt = bezier((225, 141), (175, 72), (114, 50), n=600)
    rng = np.random.default_rng(61)
    s = 0.0; out = []
    while s < 0.93:
        passo = 0.018 + 0.05 * s          # cada vez mais espaçadas
        s += passo * rng.uniform(0.7, 1.3)
        i = min(int(s * 599), 599)
        px, py = pts[i]
        j = (2 + 6 * s) * rng.uniform(-1, 1)
        x, y = int(round(px + j * 0.5)), int(round(py + j))
        if 0 <= x < W and 0 <= y < H and not protege[y, x]:
            cor = RAMPAS['fl_bran'][1] if rng.random() < 0.75 else RAMPAS['fl_rosa'][1]
            t.rgb[y, x] = cor
            out.append((x, y))
            if s < 0.25 and rng.random() < 0.5 and x - 1 >= 0:   # as primeiras ainda com 2 px
                t.rgb[y, x - 1] = RAMPAS['fl_bran'][0]
    return out


def gerar_cena():
    t = Tela()
    ceu(t)
    base_cast = colina_castelo(t)
    campo_longe(t)
    vila(t)
    cm = caminho(t)
    campo_meio(t, cm)
    flores_meio(t)
    madeira, copa = arvore(t)
    uniao, cabm, espada = cavaleiro(t)
    luz_recorte(t, uniao & ~cabm)
    # sombras projetadas (luz da esquerda -> sombra para a direita) e oclusão de contato
    s_cav = sombra_chao(t, uniao, 1.1)
    s_arv = sombra_chao(t, madeira & (np.mgrid[0:H, 0:W][0] > 120), 1.4)
    yy, xx = np.mgrid[0:H, 0:W]
    contato = ndi.binary_dilation(uniao, iterations=2) & (yy >= 150) & (yy <= 159) & ~uniao
    contato |= ndi.binary_dilation(madeira, iterations=2) & (yy >= 152) & ~madeira
    aplica_sombra(t, (s_cav | s_arv) & ~uniao & ~madeira, 2)
    aplica_sombra(t, contato, 1)
    protege = uniao | ndi.binary_dilation(uniao, iterations=1) & (yy < 156)
    frente(t, protege | madeira & (yy < 158))
    flores_grandes(t, ndi.binary_dilation(uniao, iterations=2))
    pet = petalas(t, uniao | copa)
    return t, uniao, madeira, copa, s_cav, pet


# ------------------------------------------------------------------ miniaturas (4 valores cada)
def miniaturas():
    V = [(28, 28, 32), (88, 88, 92), (150, 150, 152), (220, 220, 214)]
    out = []
    w, h = 48, 27
    def base():
        return np.zeros((h, w), int)
    yy, xx = np.mgrid[0:h, 0:w]
    # V1: diagonal, câmera baixa, céu escuro / chão claro, árvore à direita, pétalas ao castelo
    a = base(); a[:] = 0
    a[(yy > 12) & (yy < 18)] = 1
    hill = yy >= 17 - 8 * np.exp(-((xx - 12) / 10.0) ** 2)
    a[hill & (yy < 18)] = 1
    a[(yy >= 7) & (yy <= 9) & (xx >= 10) & (xx <= 15)] = 1; a[(yy >= 5) & (yy <= 9) & (xx >= 12) & (xx <= 13)] = 1
    a[yy >= 18] = 3
    a[(yy >= 18) & (np.abs(xx - (38 - (yy - 18) * 1.8)) < 1 + (yy - 18) * 0.25)] = 2
    a[(yy >= 24)] = 2
    a[:10, 32:] = 0; a[(xx >= 41) & (xx <= 44) & (yy < 25)] = 0
    a[(yy >= 19) & (yy <= 24) & (xx >= 36) & (xx <= 40)] = 1
    for i, (px, py) in enumerate([(35, 18), (32, 16), (28, 14), (24, 12), (20, 10)]):
        a[py, px] = 3
    out.append(a)
    # V2: personagem minúsculo, horizonte alto-baixo fora do meio (40%), sol a pino, castelo à direita
    b = base(); b[:] = 3
    b[yy >= 11] = 2
    b[(yy >= 6) & (yy < 11) & (xx > 28)] = 1
    b[(yy >= 3) & (yy < 6) & (xx >= 36) & (xx <= 42)] = 1
    b[(yy >= 11) & (np.abs(xx - (34 - (yy - 11))) < 1 + (yy - 11) * 0.1)] = 3
    b[(xx >= 10) & (xx <= 11) & (yy >= 12) & (yy <= 18)] = 0
    b[(yy >= 7) & (yy <= 13) & (np.abs(xx - 11) < 5)] = 0
    b[(yy >= 18) & (yy <= 19) & (xx >= 12) & (xx <= 13)] = 1
    b[(yy == 19) & (xx >= 12) & (xx <= 16)] = 0
    out.append(b)
    # V3: cavaleiro grande de 3/4 por trás, horizonte alto, neblina
    c = base(); c[:] = 3
    c[yy >= 6] = 2
    c[(yy >= 3) & (yy < 6) & (xx > 30) & (xx < 44)] = 2
    c[(yy >= 1) & (yy < 4) & (xx >= 35) & (xx <= 38)] = 2
    c[(yy >= 6) & (np.abs(xx - (36 - (yy - 6) * 0.3)) < 0.5 + (yy - 6) * 0.08)] = 3
    c[(xx < 9)] = 0
    c[elipse(17, 13, 6, 9, (h, w))] = 1
    c[elipse(17, 4, 3, 3, (h, w))] = 1
    c[(yy >= 20) & (xx >= 8) & (xx <= 30)] = 1
    c[(yy >= 24)] = 1
    out.append(c)
    # V4: câmera alta, camadas paralelas, luz difusa
    d = base(); d[:] = 2
    d[:4] = 2; d[(yy < 4) & (xx > 26) & (xx < 40)] = 1
    d[(yy >= 4) & (yy < 8)] = 1
    d[(yy >= 6) & (yy < 8) & ((xx % 4) < 2)] = 2
    d[(yy >= 8) & (yy < 22)] = 3
    d[(yy >= 9) & (np.abs(xx - (20 + (yy - 9) * 0.6)) < 1)] = 2
    d[elipse(32, 13, 6, 4, (h, w))] = 0
    d[elipse(30, 17, 2, 1.5, (h, w))] = 1
    d[yy >= 22] = 1
    d[(yy >= 22) & ((xx * 7 + yy * 3) % 5 == 0)] = 3
    out.append(d)
    esc, gap = 4, 8
    larg = 4 * w * esc + 5 * gap
    alt = h * esc + 2 * gap + 12
    im = Image.new('RGB', (larg, alt), (240, 238, 230))
    dr = ImageDraw.Draw(im)
    for i, m in enumerate(out):
        rgb = np.array(V, np.uint8)[m]
        x0 = gap + i * (w * esc + gap)
        im.paste(Image.fromarray(rgb).resize((w * esc, h * esc), Image.NEAREST), (x0, gap + 12))
        dr.text((x0, 4), f'V{i + 1}', fill=(30, 30, 30))
    im.save(os.path.join(AQUI, 'miniaturas.png'))
    return out


# ------------------------------------------------------------------ checks
def checks(t, uniao, s_cav):
    rgb = t.rgb
    cores = {tuple(int(v) for v in c) for c in rgb.reshape(-1, 3)}
    fora = cores - set(PALETA)
    code = rgb[..., 0].astype(int) * 65536 + rgb[..., 1].astype(int) * 256 + rgb[..., 2]
    # pixel isolado: nenhum dos 8 vizinhos com a mesma cor
    iso = np.ones((H, W), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx:
                iso &= np.roll(code, (dy, dx), (0, 1)) != code
    iso[0] = iso[-1] = False; iso[:, 0] = iso[:, -1] = False
    por_camada = {}
    for nome in np.unique(t.camada):
        por_camada[str(nome) or 'sem'] = int((iso & (t.camada == nome)).sum())
    # chuvisco: isolado em área de céu/fundo (planos que devem ser massa)
    chuvisco_fundo = int((iso & np.isin(t.camada, ['fundo', 'longe'])).sum())
    _, cont = np.unique(code[uniao], return_counts=True)
    bur = ndi.binary_fill_holes(uniao) & ~uniao
    buracos = int(bur.sum())
    borda = uniao & ~ndi.binary_erosion(uniao)
    u = uniao.astype(int)
    tres = (u[:-1, :-1] + u[1:, :-1] + u[:-1, 1:] + u[1:, 1:]) == 3
    # canto em L redundante: bloco 2x2 com 3 pixels cujo pixel do canto oposto ao vazio também é borda (traço engrossado)
    cantos_L = int(tres.sum())
    lum = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    base = {'aco': RAMPAS['aco'][2], 'tabardo': RAMPAS['tabardo'][1], 'couro': RAMPAS['couro'][0],  # cinto: tom dominante 0
            'pele': RAMPAS['pele'][1], 'cabelo': RAMPAS['cabelo'][1], 'grama': RAMPAS['esmeralda'][3], 'casca': RAMPAS['casca'][2]}
    pares = [('aco', 'tabardo'), ('aco', 'couro'), ('pele', 'cabelo'), ('aco', 'grama'), ('aco', 'casca'), ('tabardo', 'couro'), ('pele', 'aco')]
    dif = {f'{a}-{b}': round(abs(lum(base[a]) - lum(base[b])), 1) for a, b in pares}
    return {
        'silhueta_buracos_px': buracos,
        'blocos_2x2_com_3px_na_silhueta': cantos_L,
        'blocos_2x2_com_3px_por_px_de_borda': round(cantos_L / max(int(borda.sum()), 1), 3),
        'dif_luminancia_base_materiais_adjacentes': dif,
        'tamanho': [W, H],
        'cores_distintas': len(cores),
        'cores_paleta_mestre': len(PALETA),
        'cores_fora_da_paleta': len(fora),
        'alfa': 'opaco (RGB, sem canal alfa)',
        'pixels_isolados_por_camada': por_camada,
        'isolados_no_fundo_e_campo_longe': chuvisco_fundo,
        'maior_cor_na_silhueta_do_cavaleiro_frac': round(float(cont.max() / cont.sum()), 3),
        'sombra_projetada_cavaleiro_px': int((s_cav & ~uniao).sum()),
    }


def main():
    miniaturas()
    t, uniao, madeira, copa, s_cav, pet = gerar_cena()
    im = Image.fromarray(t.rgb, 'RGB')
    im.save(os.path.join(AQUI, 'cena.png'))
    im.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(AQUI, 'cena_x4.png'))
    # painel cor / silhueta preta / cinza do recorte do cavaleiro
    ys, xs = np.nonzero(uniao)
    y0, y1, x0, x1 = ys.min() - 2, ys.max() + 3, xs.min() - 2, xs.max() + 3
    rec = t.rgb[y0:y1, x0:x1]
    sil = np.where(uniao[y0:y1, x0:x1, None], 0, 235).astype(np.uint8).repeat(3, 2)
    cinza = (0.299 * rec[..., 0] + 0.587 * rec[..., 1] + 0.114 * rec[..., 2]).astype(np.uint8)[..., None].repeat(3, 2)
    painel = np.concatenate([rec, sil, cinza], 1)
    Image.fromarray(painel).resize((painel.shape[1] * 6, painel.shape[0] * 6), Image.NEAREST).save(os.path.join(AQUI, 'painel_cavaleiro_x6.png'))
    g = (0.299 * t.rgb[..., 0] + 0.587 * t.rgb[..., 1] + 0.114 * t.rgb[..., 2]).astype(np.uint8)
    Image.fromarray(g).resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(AQUI, 'cena_cinza_x2.png'))
    ch = checks(t, uniao, s_cav)
    ch['caixa_cavaleiro'] = [int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)]
    ch['petalas'] = len(pet)
    with open(os.path.join(AQUI, 'checks.json'), 'w') as f:
        json.dump(ch, f, ensure_ascii=False, indent=1)
    print(json.dumps(ch, ensure_ascii=False))


if __name__ == '__main__':
    main()
