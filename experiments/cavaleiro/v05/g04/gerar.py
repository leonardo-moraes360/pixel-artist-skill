"""Cena g04 — "A raposa no elmo" (roteiro 1 de roteiro.py --seed 204).

Cavaleiro de armadura sentado, escorado no tronco de uma árvore (segundo plano, à direita), campo florido com grama
esmeralda na frente, caminho que entra pela lateral esquerda e sobe até a vila no pé da colina, castelo fortificado no topo.
Luz do sol alto à direita filtrada pela copa (manchas). Horizonte alto (~26% da altura).

Saídas (nesta pasta): cena.png (320x180, opaca, só cores da paleta mestre), cena_x4.png, bones.png / bones_x4.png
(camada de ossos sobre a cena), painel_x4.png (cor / silhueta preta / cinza do cavaleiro), paleta.png, checks.json.
Uso: python -I gerar.py
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = Path(__file__).resolve().parent
W, H = 320, 180
RNG = np.random.default_rng(204)


def hx(s):
    return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))


# ---------------------------------------------------------------- paleta mestre (rampas escuro -> claro)
RAMPAS = {
    'contorno': ['#141a2b'],
    'ceu': ['#7aa6db', '#97bce7', '#b6d3f0', '#d6e7f5'],
    'colina': ['#7f9fb4', '#94b4be', '#abc8c8'],
    'pedra_longe': ['#8995b0', '#a6b2c7', '#c3cede'],
    'telhado': ['#6c7894', '#8e7488'],
    'campo_longe': ['#8ab8a2'],
    'grama_meio': ['#3d8a6c', '#4f9e78', '#68b388', '#86c69a'],
    'esmeralda': ['#0e4a39', '#15624a', '#1d7c57', '#279766', '#3db27a', '#6cd29a'],
    'terra': ['#6f6152', '#8e7e68', '#ad9c80', '#cbbb9b'],
    'casca': ['#2c2530', '#3f3440', '#56464f', '#6e5b5f', '#8a7470'],
    'folha': ['#123a3c', '#1b5250', '#286b60', '#3a8670', '#5aa384'],
    'aco': ['#2a3148', '#3e4864', '#5a6888', '#7f8fae', '#a8b8d2', '#dde8f5'],
    'tabardo': ['#241d4a', '#352c6e', '#4a3f92'],
    'ouro': ['#c8962e', '#f0d060'],
    'pele': ['#7a4a44', '#a8685a', '#cf8f74', '#e8b394'],
    'raposa': ['#8a3420', '#c4561f', '#e8843a', '#f6b468'],
    'branco': ['#f2efe6'],
    'vermelho': ['#a8283c', '#e0505a'],
    'violeta': ['#6a44b0', '#a07ee0'],
    'azul_flor': ['#4f7fe0'],
}
R = {k: [hx(c) for c in v] for k, v in RAMPAS.items()}
PALETA = sorted({c for v in R.values() for c in v})
# rampas derivadas (só reusam cores da paleta)
R['cabelo'] = R['casca'][:3]
R['couro'] = R['casca'][1:4]
R['madeira'] = R['casca'][2:5]
R['ceu_nuvem'] = [R['ceu'][2], R['ceu'][3]]
OUTC = R['contorno'][0]

LUZ = np.array([0.62, -0.58, 0.53]); LUZ = LUZ / np.linalg.norm(LUZ)   # x direita, y para baixo: sol alto à direita

img = np.zeros((H, W, 3), np.uint8)
YY, XX = np.mgrid[0:H, 0:W].astype(float)


# ---------------------------------------------------------------- utilidades
def ruido(sigma, seed, shape=(H, W)):
    r = np.random.default_rng(seed).random(shape)
    r = ndi.gaussian_filter(r, sigma, mode='wrap')
    r -= r.min(); r /= max(r.max(), 1e-9)
    return r


def quant(mask, ramp, val):
    n = len(ramp)
    idx = np.clip((np.clip(val, 0, 0.9999) * n).astype(int), 0, n - 1)
    pal = np.array(ramp, np.uint8)
    img[mask] = pal[idx[mask]]


def put(mask, cor):
    img[mask] = cor


def poligono(pts):
    m = Image.new('1', (W, H), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=1)
    return np.array(m, bool)


def elipse(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1.0


def capsula(p0, p1, r0, r1=None):
    r1 = r0 if r1 is None else r1
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy
    t = np.clip(((XX - x0) * dx + (YY - y0) * dy) / max(L2, 1e-9), 0, 1)
    d = np.hypot(XX - (x0 + t * dx), YY - (y0 + t * dy))
    return d <= r0 + (r1 - r0) * t


def linha(p0, p1):
    m = Image.new('1', (W, H), 0); ImageDraw.Draw(m).line([tuple(p0), tuple(p1)], fill=1, width=1)
    return np.array(m, bool)


def normais(mask, achatar=1.0):
    d = ndi.distance_transform_edt(mask)
    Rm = max(d.max(), 1.0)
    z = np.sqrt(np.clip(d * (2 * Rm - d), 0, None))
    gy, gx = np.gradient(z)
    n = np.stack([-gx, -gy, np.full_like(z, achatar)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)


def lambert(mask, achatar=1.0):
    return np.clip(normais(mask, achatar) @ LUZ, 0, 1)


def borda(mask):
    return mask & ~ndi.binary_erosion(mask, structure=ndi.generate_binary_structure(2, 1), border_value=1)


# ---------------------------------------------------------------- campos globais
HORIZ = 47                                  # linha do horizonte (horizonte alto)
DAPPLE = ruido(2.4, 11) > 0.6              # manchas de luz filtrada pela copa (chão e tronco)
DAPPLE_K = ruido(1.4, 12) > 0.66           # o mesmo campo em célula menor sobre cavaleiro, escudo e elmo (mais perto da copa)
SOMBRA_ARV = elipse(205, 152, 78, 17) | elipse(232, 138, 40, 14)   # sombra da copa no chão, deslocada para a esquerda


def nevoa(y):
    """mistura contínua com a cor do céu: 1 no horizonte, 0 a partir do meio-campo próximo"""
    return np.clip((132 - y) / (132 - HORIZ), 0, 1) ** 1.3


# ---------------------------------------------------------------- 1. céu e nuvens
def ceu():
    m = YY < 70
    v = 1 - YY / 52.0
    bay = (np.indices((H, W)).sum(0) % 2) * 0.06 - 0.03      # xadrez só na faixa de transição entre tons
    val = np.clip(1 - v, 0, 1)
    idx = np.clip((val * 4).astype(int), 0, 3)
    trans = np.zeros((H, W), bool); trans[:-1] = idx[1:] != idx[:-1]    # última linha antes da troca de tom
    val = np.where(trans & ((XX.astype(int) + YY.astype(int)) % 2 == 0), val + 0.12, val)
    quant(m, R['ceu'], val)
    for cx, cy, rx, ry in [(30, 12, 18, 4), (46, 9, 10, 4), (70, 22, 14, 3), (160, 8, 16, 3), (176, 12, 9, 3)]:
        c = elipse(cx, cy, rx, ry) & (YY <= cy + 1)
        lam = np.clip((XX - cx) / rx * 0.5 + (cy - YY) / ry * 0.5 + 0.5, 0, 1)
        quant(c, R['ceu_nuvem'], 0.25 + 0.7 * lam)


# ---------------------------------------------------------------- 2. último plano: serra, colina, castelo, vila
HX = 112                                    # centro da colina


def topo_colina(x):
    u = np.clip(1 - ((x - HX) / 84.0) ** 2, 0, 1)
    return 63 - 44 * u ** 0.75 + 1.0 * np.sin(x / 7.0) * u


def serra():
    t = HORIZ - 2 - 3 * np.sin(XX / 23.0 + 1) - 2 * np.sin(XX / 9.0)
    m = (YY >= t) & (YY < 66)
    put(m, R['colina'][2])
    # sombra da serra no lado esquerdo das ondulações (1 tom, sem textura)
    dt = np.gradient(t[0])[None, :].repeat(H, 0)
    put(m & (dt > 0.35) & (YY < t + 3), R['ceu'][2])


def colina():
    top = topo_colina(XX[0])
    m = (YY >= top[None, :]) & (YY < 68)
    # normal da encosta: horizontal pela derivada do topo, mais o arredondamento do volume
    dtop = ndi.gaussian_filter1d(np.gradient(top), 4)
    nx = np.clip(dtop * 0.9, -1, 1)[None, :].repeat(H, 0)
    prof = np.clip((YY - top[None, :]) / 30, 0, 1)            # base da colina mais escura e mais enevoada
    val = 0.5 + 0.55 * nx - 0.12 * prof + 0.08 * (ruido(6, 3) - 0.5)
    quant(m, R['colina'], val)
    # divisas dos campos na encosta seguindo o volume
    for k, off in enumerate([16, 24, 31]):
        yc = top + off * (0.6 + 0.4 * np.clip(1 - ((XX[0] - HX) / 84.0) ** 2, 0, 1))
        ln = (np.abs(YY - yc[None, :]) < 0.5) & m & (np.abs(XX - HX) < 70)
        put(ln, R['colina'][0] if k != 1 else R['colina'][1])
    # bosques na encosta (massas de 1 tom)
    for cx, cy, rx, ry in [(70, 52, 6, 2), (82, 46, 4, 2), (150, 50, 5, 2), (60, 58, 5, 1.6), (164, 55, 4, 1.6),
                           (44, 59, 3, 1.2), (92, 57, 2.5, 1.1), (104, 60, 3, 1.1), (186, 56, 3, 1.3), (36, 55, 3, 1.2),
                           (120, 54, 3, 1.3), (198, 52, 3, 1.2), (78, 60, 3, 1.2)]:
        put(elipse(cx, cy, rx, ry) & m, R['colina'][0])
        put(elipse(cx + 1, cy - 1, rx * 0.5, ry * 0.5) & m, R['colina'][1])
    # estrada em zigue-zague da vila ao castelo (continuação do caminho)
    pts = [(160, 60), (140, 52), (128, 46), (110, 40), (124, 33), (113, 27), (116, 22)]
    for a, b in zip(pts, pts[1:]):
        put(linha(a, b) & m, R['pedra_longe'][2])
    return m


def castelo():
    """castelo fortificado no topo: muralha com ameias, torres de canto com telhado cônico, torre de menagem.
    Plano mais distante: 2-3 tons, face direita iluminada, sem contorno (só a sombra do próprio plano)."""
    P = R['pedra_longe']
    base = 21

    def bloco(x0, x1, y0, y1, ameias=True, telhado=False):
        b = (XX >= x0) & (XX <= x1) & (YY >= y0) & (YY <= y1)
        luz = XX >= x1 - max(1, (x1 - x0) // 3)
        put(b & ~luz, P[1]); put(b & luz, P[2])
        put(b & (XX == x0), P[0])
        if ameias:
            for x in range(x0, x1 + 1):
                if (x - x0) % 2 == 0:
                    img[y0 - 1, x] = P[2] if x >= x1 - max(1, (x1 - x0) // 3) else P[1]
            img[y0, x0:x1 + 1] = P[0]                          # sombra sob o parapeito
        if telhado:
            cx = (x0 + x1) / 2; hgt = (x1 - x0) // 2 + 3
            for i in range(hgt):
                y = y0 - 1 - i; half = (x1 - x0 + 2) / 2 * (1 - i / hgt)
                for x in range(int(round(cx - half)), int(round(cx + half)) + 1):
                    img[y, x] = R['telhado'][0] if x < cx else R['telhado'][1]

    bloco(90, 132, 13, base)                                  # muralha cortina
    bloco(98, 104, 8, 13, ameias=True)                        # torre do portão (esq.)
    bloco(106, 117, 3, 13, ameias=True)                       # torre de menagem
    bloco(119, 124, 7, 13, ameias=True)
    bloco(86, 91, 9, base, ameias=False, telhado=True)        # torres de canto com telhado cônico
    bloco(131, 136, 10, base, ameias=False, telhado=True)
    for x, y in [(88, 13), (88, 17), (133, 14), (133, 18), (110, 6), (113, 6), (111, 10), (101, 11), (121, 10)]:
        img[y, x] = P[0]                                      # seteiras e janelas
    img[18:21, 110:112] = P[0]                                # portão
    img[0, 112] = P[0]; img[1, 112] = P[0]                    # mastro
    img[0, 113:115] = R['violeta'][0]                         # bandeira
    # sombra de contato da muralha na colina
    put((YY == base + 1) & (XX >= 86) & (XX <= 136), R['colina'][0])


def vila():
    casas = [(140, 61, 6, 3, 0), (147, 62, 5, 3, 1), (153, 60, 7, 4, 0), (161, 62, 5, 3, 1), (167, 61, 6, 3, 0),
             (174, 63, 5, 3, 1), (181, 61, 6, 3, 0), (188, 63, 5, 3, 1), (157, 65, 6, 3, 1), (170, 66, 6, 3, 0),
             (145, 66, 5, 3, 0), (194, 65, 5, 3, 0), (178, 67, 5, 3, 1)]
    P = R['pedra_longe']
    casas = [(x, yb - 3, w, h, t) for x, yb, w, h, t in casas]
    for x, yb, w, h, t in casas:
        parede = (XX >= x) & (XX < x + w) & (YY > yb - h) & (YY <= yb)
        put(parede & (XX < x + w // 2), P[1]); put(parede & (XX >= x + w // 2), P[2])
        rh = 2 if w <= 5 else 3
        for i in range(rh):
            y = yb - h - i
            for xx in range(x - 1 + i, x + w - i + 1):
                lit = xx >= (x + w / 2)
                img[y, xx] = R['telhado'][1] if (lit and t == 1) else (R['telhado'][0] if t == 1 else (P[2] if lit else P[0]))
        img[yb, x + 1] = R['colina'][0]                       # porta
        img[yb + 1, x:x + w] = R['colina'][1]                  # contato
    torre = (XX >= 163) & (XX <= 165) & (YY >= 47) & (YY <= 56)
    put(torre & (XX < 165), P[1]); put(torre & (XX == 165), P[2])
    for y in range(42, 47): img[y, 164] = R['telhado'][0]
    img[45:47, 163] = R['telhado'][0]; img[45:47, 165] = R['telhado'][1]
    img[49, 164] = P[0]
    for cx, cy, r in [(137, 58, 2), (196, 57, 2.5), (178, 55, 1.5), (132, 61, 2), (203, 61, 2), (125, 60, 1.5), (209, 59, 2)]:
        c = elipse(cx, cy, r + 0.5, r)
        put(c & (XX < cx), R['grama_meio'][0]); put(c & (XX >= cx), R['grama_meio'][1])


# ---------------------------------------------------------------- 3. campos e meio-campo
VP = (150.0, float(HORIZ))


def campos():
    """retalhos de lavoura em perspectiva: divisas horizontais que se espaçam com a proximidade e divisas que convergem
    para o ponto de fuga; sebes escuras em parte delas; sem textura pixel a pixel"""
    m = (YY >= 61) & (YY < 86)
    ylin = [61, 63.5, 66.5, 70, 74.5, 80, 86]
    linha_i = np.digitize(YY, ylin)
    ang = np.arctan2(XX - VP[0], np.maximum(YY - VP[1], 1))
    col_i = np.floor(ang / 0.22).astype(int)
    cel = (linha_i * 7 + col_i * 3) % 4
    tons = [R['grama_meio'][2], R['campo_longe'][0], R['grama_meio'][3], R['campo_longe'][0]]
    pal = np.array(tons, np.uint8)
    img[m] = pal[cel[m]]
    # sebes (linhas horizontais) e divisas convergentes
    for y in ylin[2:-1:2]:
        ln = (np.abs(YY - y) < 0.5) & m
        put(ln & (np.sin(XX / 11.0 + y) > 0.0), R['grama_meio'][0])
    for k in range(-8, 9, 3):
        a = k * 0.22 + 0.11
        xl = VP[0] + np.tan(a) * (YY - VP[1])
        ln = (np.abs(XX - xl) < 0.5 + 0.02 * (YY - 61)) & m & (YY > 62)
        put(ln & (np.sin(YY * 1.7 + k) > -0.3), R['grama_meio'][1])


def meio_campo():
    m = (YY >= 80) & (YY < 160)
    nv = nevoa(YY)
    # textura de tufos com célula que encolhe com a distância (3 px perto, 2 px no meio, 1 px adiante)
    t3 = ruido(1.1, 21); t2 = ruido(0.8, 22); t1 = ruido(0.5, 23)
    w3 = np.clip((YY - 118) / 20, 0, 1); w1 = np.clip((104 - YY) / 20, 0, 1); w2 = 1 - w3 - w1
    tex = t3 * w3 + t2 * np.clip(w2, 0, 1) + t1 * w1
    amp = 0.18 + 0.32 * (1 - nv)                       # menos contraste com a distância
    val = 0.55 + (tex - 0.5) * 2 * amp + nv * 0.35
    val += 0.06 * (ruido(6, 24) - 0.5)
    quant(m, R['grama_meio'], val)
    # encontro campos/meio-campo: dithering leve só na linha de transição
    tr = (YY >= 80) & (YY < 84) & ((XX.astype(int) + YY.astype(int)) % 2 == 0)
    put(tr & (ruido(1, 25) > 0.5), R['grama_meio'][3])


def caminho():
    ys = np.array([58, 64, 70, 78, 88, 100, 112, 124, 136])
    xs = np.array([160, 152, 140, 122, 98, 70, 40, 12, -18])
    cx = np.interp(YY, ys, xs)
    hw = 0.6 + 0.2 * (YY - 58)
    ondul = 0.8 * np.sin(YY / 3.0) * (YY > 90)
    m = (np.abs(XX - cx) <= hw + ondul) & (YY >= 58) & (YY < 140)
    m &= ~((YY < 66) & (XX > 170))
    nv = nevoa(YY)
    rel = (XX - cx) / np.maximum(hw, 1)
    lam = 0.55 + 0.25 * rel                                # borda direita mais clara (luz da direita)
    sulco = (np.abs(np.abs(rel) - 0.45) < 0.08) & (YY > 96)
    val = lam - 0.35 * sulco + 0.12 * (ruido(0.7, 31) - 0.5) * (1 - nv)
    val = val * (1 - nv * 0.5) + nv * 0.75
    rampa_perto = R['terra']
    rampa_longe = [R['terra'][2], R['terra'][3], R['pedra_longe'][2]]
    longe = YY < 74
    quant(m & ~longe, rampa_perto, val)
    quant(m & longe, rampa_longe, val)
    # bordas: grama invadindo em degraus (tom do meio-campo)
    b = borda(m) & (YY > 90) & (ruido(0.6, 32) > 0.55)
    put(b, R['grama_meio'][1])
    return m, cx, hw


def cerca(cx_fn):
    """cerca ao longo da margem direita do caminho, diminuindo com a distância (elemento de continuidade)"""
    ys = np.array([58, 64, 70, 78, 88, 100, 112, 124, 136])
    xs = np.array([160, 152, 140, 122, 98, 70, 40, 12, -18])
    postes = []
    y = 64.0
    while y < 134:
        x = np.interp(y, ys, xs) + (0.6 + 0.2 * (y - 58)) + 3 + 0.05 * (y - 58)
        h = max(1, int(round(0.11 * (y - HORIZ))))
        postes.append((int(round(x)), int(round(y)), h))
        y += max(2.0, 0.09 * (y - HORIZ) * 2.2)
    longe = lambda yy: yy < 84
    for (x0, y0, h0), (x1, y1, h1) in zip(postes, postes[1:]):
        for frac in (0.45, 0.85):
            a = (x0, y0 - int(round(h0 * frac))); b = (x1, y1 - int(round(h1 * frac)))
            ln = linha(a, b)
            put(ln, R['pedra_longe'][1] if longe(y0) else R['madeira'][1])
    for x, y, h in postes:
        if 0 <= x < W:
            cor_l = R['pedra_longe'][0] if longe(y) else R['madeira'][0]
            cor_c = R['pedra_longe'][2] if longe(y) else R['madeira'][2]
            img[y - h:y + 1, x] = cor_l
            if h >= 4 and x + 1 < W:
                img[y - h:y + 1, x + 1] = cor_c                    # face direita iluminada
            if h >= 3: img[y + 1, x - 1:x + 2] = R['grama_meio'][0]  # contato
    return postes


def arbustos():
    """arbustos e árvores isoladas no meio-campo, maiores perto (motivo repetido em escala decrescente)"""
    itens = [(30, 70, 3), (58, 66, 2), (196, 70, 3.5), (214, 74, 3), (12, 86, 5), (150, 92, 6), (176, 100, 6),
             (128, 86, 4), (84, 80, 3.5), (6, 104, 7), (160, 114, 7.5)]
    for cx, cy, r in itens:
        nv = float(nevoa(np.array(cy)))
        c = elipse(cx, cy - r * 0.6, r * 1.2, r) | elipse(cx - r * 0.6, cy - r * 0.3, r * 0.8, r * 0.7)
        lam = lambert(c, 1.5)
        ntons = 2 if nv > 0.55 else 3
        ramp = R['folha'][2:2 + ntons] if nv <= 0.55 else [R['grama_meio'][0], R['grama_meio'][1]]
        tex = 0 if nv > 0.55 else 0.2 * (ruido(0.8, int(cx * 7 + cy)) - 0.5)
        quant(c, ramp, 0.15 + 0.85 * lam + tex)
        sh = elipse(cx - r * 0.7, cy + 0.5, r * 1.3, max(1, r * 0.25)) & ~c
        put(sh, R['grama_meio'][0])
        if nv < 0.6 and r >= 4:   # tronco curto
            img[int(cy - 1):int(cy + 1), int(cx)] = R['casca'][1]




# ---------------------------------------------------------------- 4. árvore (segundo plano, direita)
def arvore():
    tr = poligono([(224, 152), (228, 128), (230, 96), (232, 70), (236, 50), (250, 50), (252, 74), (254, 100),
                   (256, 130), (262, 152), (268, 158), (218, 158)])
    raizes = capsula((222, 156), (210, 160), 2.5, 1) | capsula((260, 154), (274, 160), 2.6, 1) | capsula((247, 156), (251, 162), 2.5, 1.2)
    galho = capsula((236, 72), (204, 44), 4, 2.2) | capsula((250, 66), (288, 38), 4, 2.4)
    tronco = tr | raizes | galho
    lam = lambert(tronco, 2.0)
    sulcos = (np.sin(XX * 1.3 + 2 * np.sin(YY / 9.0)) > 0.75) & tr
    val = 0.1 + 0.75 * lam - 0.22 * sulcos + 0.06 * (ruido(0.7, 41) - 0.5)
    val = np.where(DAPPLE & (YY > 60), val + 0.25, val)
    quant(tronco, R['casca'], val)
    bd = borda(tronco)
    nrm = normais(tronco)
    lado_sombra = (nrm[..., 0] < 0) | (nrm[..., 1] > 0.3)
    put(bd & lado_sombra, OUTC)
    put(bd & ~lado_sombra, R['casca'][0])
    # copa: aglomerados com volume próprio + volume global (lado direito/alto iluminado) + cachos de folhas
    copa = np.zeros((H, W), bool); val = np.zeros((H, W))
    rng = np.random.default_rng(7)
    blobs = []
    for _ in range(110):
        cx = rng.uniform(176, 330); cy = rng.uniform(-14, 72)
        if ((cx - 262) / 92) ** 2 + ((cy - 22) / 52) ** 2 > 1: continue
        r = rng.uniform(5, 11)
        blobs.append((cy, cx, r))
    blobs.sort()
    for cy, cx, r in blobs:
        dx = (XX - cx) / r; dy = (YY - cy) / (r * 0.8)
        d2 = dx * dx + dy * dy
        ang = np.arctan2(dy, dx)
        b = d2 <= (1 + 0.16 * np.sin(ang * 9 + cx) + 0.1 * np.sin(ang * 4 + cy))
        nz = np.sqrt(np.clip(1 - d2, 0, 1))
        l = np.clip(dx * LUZ[0] + dy * LUZ[1] + nz * LUZ[2], 0, 1)
        glob = np.clip(0.55 + (cx - 255) / 150 - (cy - 18) / 110, 0, 1)
        val = np.where(b, 0.05 + 0.45 * l + 0.45 * glob, val)
        copa |= b
    cachos = ruido(0.9, 43)
    val = val + 0.14 * (cachos - 0.5)
    quant(copa, R['folha'], val)
    # borda: lado da sombra (baixo/esquerda) com o tom mais escuro; folhas soltas quebram o contorno
    bd = borda(copa)
    nrm = normais(copa)
    put(bd & ((nrm[..., 0] < 0.1) | (nrm[..., 1] > 0.2)), R['folha'][0])
    soltas = ndi.binary_dilation(copa) & ~copa & (ruido(0.5, 44) > 0.72) & (YY < 86)
    put(soltas, R['folha'][1])
    for cx, cy in [(214, 30), (266, 12), (300, 42), (238, 8), (280, 56)]:
        put(elipse(cx, cy, 2.5, 1.5) & copa, R['ceu'][2])
    return tronco, copa


# ---------------------------------------------------------------- 5. chão sob a árvore e primeiro plano
def chao_proximo():
    m = YY >= 140
    # transição meio-campo -> esmeralda com dithering só na faixa de encontro
    lim = 146 + 4 * (ruido(1.2, 51) - 0.5) * 2
    front = m & (YY >= lim)
    tex = ruido(1.4, 52)
    val = 0.45 + 0.45 * (tex - 0.5) * 2 * 0.6 + (YY - 150) / 200
    sombra = SOMBRA_ARV & ~DAPPLE
    val = np.where(sombra, val - 0.33, val)
    quant(front, R['esmeralda'], val)
    # sombra da copa também no meio-campo próximo (tom mais baixo da rampa do chão)
    mm = SOMBRA_ARV & (YY < lim) & (YY >= 120) & ~DAPPLE
    t = ruido(1.0, 53) > 0.62                                 # tufos ainda visíveis dentro da sombra (2 tons)
    put(mm & ~t, R['grama_meio'][0]); put(mm & t, R['esmeralda'][2])
    return front


def laminas(y0, y1, n, seed, sobre=None, rampa=None, evitar=None):
    """lâminas de grama: base escura, corpo e ponta clara; comprimento cresce com a proximidade"""
    rng = np.random.default_rng(seed)
    rampa = rampa or R['esmeralda']
    for _ in range(n):
        x = int(rng.integers(0, W)); y = int(rng.integers(y0, y1))
        L = int(1 + (y - 140) / 12 + rng.integers(0, 2))
        incl = rng.choice([-1, 0, 0, 1])
        sh = bool(SOMBRA_ARV[min(y, H - 1), x] and not DAPPLE[min(y, H - 1), x])
        for k in range(L):
            xx = x + (incl if k >= L // 2 + 1 else 0); yy = y - k
            if not (0 <= xx < W and 0 <= yy < H): continue
            if sobre is not None and not sobre[yy, xx] and k > 0: continue
            if evitar is not None and evitar[yy, xx]: break
            if k == L - 1: i = 3 if sh else 5
            elif k == 0: i = 1 if sh else 2
            else: i = 2 if sh else 4
            img[yy, xx] = rampa[i]


def flores(y0, y1, n, seed, tam):
    rng = np.random.default_rng(seed)
    tipos = [('vermelho', 'ouro'), ('ouro', 'raposa'), ('branco', 'ouro'), ('violeta', 'ouro'), ('raposa', 'vermelho'),
             ('azul_flor', 'branco'), ('vermelho', 'branco'), ('violeta', 'branco')]
    pos = []
    tentativas = 0
    while len(pos) < n and tentativas < n * 40:
        tentativas += 1
        x = int(rng.integers(2, W - 3)); y = int(rng.integers(y0, min(y1, H - 4)))
        s = tam(y)
        if any(abs(x - a) < s + 2 and abs(y - b) < s + 1 for a, b in pos): continue
        if 158 <= x <= 248 and y < 172: continue           # não cobre o cavaleiro
        pos.append((x, y))
        p, c = tipos[int(rng.integers(0, len(tipos)))]
        rp = R[p]; luz = rp[-1]; somb = rp[0]
        if s <= 1:
            img[y, x] = luz
        elif s == 2:
            img[y, x] = somb; img[y, x + 1] = luz; img[y - 1, x] = luz; img[y - 1, x + 1] = luz
            img[y + 1, x] = R['esmeralda'][1]
        else:
            for dx, dy in [(0, -1), (-1, 0), (1, 0), (0, 1), (-1, -1), (1, -1)]:
                img[y + dy, x + dx] = somb if dx < 0 or dy > 0 else luz
            img[y, x] = R[c][-1]
            img[y + 2, x] = R['esmeralda'][1]
            if s >= 4:
                img[y - 2, x] = luz; img[y, x + 2] = luz; img[y + 3, x] = R['esmeralda'][2]
    return pos




# ---------------------------------------------------------------- 6. cavaleiro (ossos -> peças)
CABECA = 14                                  # px; realista 7,5 cabeças -> 105 px em pé
OSSOS = {
    'cabeca_topo': (210, 96), 'queixo': (208, 110), 'centro_cabeca': (210, 103), 'fossa': (215, 112),
    'peito': (217, 128), 'pelve': (214, 149),
    'ombro_p': (205, 119), 'cotovelo_p': (195, 134), 'pulso_p': (205, 148),     # p = perto da câmera (esquerdo dele)
    'ombro_l': (223, 117), 'cotovelo_l': (203, 123), 'pulso_l': (200, 137),     # l = longe
    'quadril_l': (209, 147), 'joelho_l': (200, 126), 'tornozelo_l': (181, 146),
    'quadril_p': (214, 152), 'joelho_p': (188, 150), 'tornozelo_p': (176, 168),
}
OSSOS_LIGACOES = [('cabeca_topo', 'centro_cabeca'), ('centro_cabeca', 'queixo'), ('queixo', 'fossa'), ('fossa', 'peito'),
                  ('peito', 'pelve'), ('fossa', 'ombro_p'), ('fossa', 'ombro_l'),
                  ('ombro_p', 'cotovelo_p'), ('cotovelo_p', 'pulso_p'), ('ombro_l', 'cotovelo_l'), ('cotovelo_l', 'pulso_l'),
                  ('pelve', 'quadril_l'), ('quadril_l', 'joelho_l'), ('joelho_l', 'tornozelo_l'),
                  ('pelve', 'quadril_p'), ('quadril_p', 'joelho_p'), ('joelho_p', 'tornozelo_p')]

# cabeça 3/4 virada para a esquerda, sem elmo (14 px do topo ao queixo; olho na metade, nariz e boca por bissecção)
CABECA_MAPA = [
    "...oooooo....",
    "..ohHHLLHo...",
    ".ohHHLLHHho..",
    ".ohhHHHHhhho.",
    ".osmhhHhhhho.",
    "osmkkmhhHhho.",
    "omHHkkmhklho.",
    "omekklkmklho.",
    "skkkllkmskho.",
    "mkkklkkkmsho.",
    "sskkkklkmho..",
    ".obsBbbbbho..",
    ".obbbbLbho...",
    "..obbbbho....",
    "...ooooo.....",
]
CABECA_ORIGEM = (204, 96)

RAPOSA_MAPA = [            # filhote enrolado, cabeça à esquerda apoiada na cauda, olhos fechados
    ".O.O............",
    "OrOrO...OOOO....",
    "ORRRRO.ORRRRO...",
    "OReRRrORRLLRRO..",
    "WWRRRrRRLLLRRrO.",
    "OWWrrRRRRRRRrrO.",
    ".OOWWWrrrrrrrTTO",
    "...OOOOOOOOOTTWO",
    "............OWWO",
]
RAPOSA_ORIGEM = (227, 151)


def mapa(m, origem, cores, dapple=True):
    x0, y0 = origem
    msk = np.zeros((H, W), bool)
    for j, row in enumerate(m):
        for i, ch in enumerate(row):
            if ch == '.': continue
            x, y = x0 + i, y0 + j
            c = cores[ch]
            if dapple and not DAPPLE_K[y, x] and ch in 'lL':     # fora das manchas de luz o tom mais claro cai um degrau
                c = cores.get(ch.lower() + '_', c)
            img[y, x] = c; msk[y, x] = True
    return msk


def lames(mask, p0, p1, ts, cor):
    """linhas de junção das placas, perpendiculares ao eixo do segmento, recortadas pela peça"""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0; L = math.hypot(dx, dy)
    for t in ts:
        cx, cy = x0 + dx * t, y0 + dy * t
        d = ((XX - cx) * dx + (YY - cy) * dy) / L
        put((np.abs(d) < 0.5) & mask & ~borda(mask), cor)


def cavaleiro():
    O = OSSOS
    pecas = []

    def peca(nome, mask, rampa, achatar=1.0, amb=0.12, spec=True):
        lam = lambert(mask, achatar)
        v = (amb + 0.86 * lam) * 0.78 + np.where(DAPPLE_K, 0.2, 0.0)    # sombra da copa + luz filtrada em manchas
        pecas.append((nome, mask, rampa, v, spec))
        return mask

    # ordem de trás para a frente
    peca('braco_l', capsula(O['ombro_l'], O['cotovelo_l'], 3.8, 3.4), R['aco'])
    peca('ombreira_l', elipse(223, 116, 5, 4), R['aco'])
    peca('gola_malha', capsula((209, 109), (219, 112), 3.6, 3.2), R['aco'][:4], achatar=2.0, spec=False)
    cour = poligono([(207, 114), (219, 112), (225, 114), (229, 120), (229, 131), (227, 141), (206, 142), (203, 136),
                     (201, 127), (202, 120)])
    peca('couraca', cour, R['aco'], achatar=1.6)
    fral = poligono([(206, 141), (227, 140), (228, 150), (224, 153), (205, 153), (204, 147)])
    peca('fraldao', fral, R['aco'], achatar=1.4)
    saia = poligono([(206, 142), (219, 142), (222, 157), (202, 158)])
    peca('tabardo_saia', saia, R['tabardo'], achatar=2.5)
    painel = poligono([(205, 115), (212, 114), (214, 140), (205, 141), (203, 128)])
    peca('tabardo_peito', painel, R['tabardo'], achatar=2.5)
    peca('gorjal', elipse(214, 112.5, 5.5, 2.5), R['aco'])
    peca('coxa_l', capsula(O['quadril_l'], O['joelho_l'], 5.6, 4.6), R['aco'])
    peca('canela_l', capsula(O['joelho_l'], O['tornozelo_l'], 4.0, 3.2), R['aco'])
    peca('joelheira_l', elipse(200, 126, 4.2, 4.2), R['aco'])
    peca('pe_l', capsula((183, 149), (172, 152), 2.8, 2.4), R['aco'])
    peca('antebraco_l', capsula(O['cotovelo_l'], O['pulso_l'], 3.3, 3.0), R['aco'])
    peca('manopla_l', elipse(199, 141, 3.0, 3.2), R['couro'], spec=False)
    peca('coxa_p', capsula(O['quadril_p'], O['joelho_p'], 6.0, 5.0), R['aco'])
    peca('canela_p', capsula(O['joelho_p'], O['tornozelo_p'], 4.2, 3.4), R['aco'])
    peca('joelheira_p', elipse(188, 150, 4.4, 4.2), R['aco'])
    peca('pe_p', capsula((178, 171), (170, 164), 3.0, 2.6), R['aco'])
    peca('braco_p', capsula(O['ombro_p'], O['cotovelo_p'], 4.0, 3.6), R['aco'])
    peca('antebraco_p', capsula(O['cotovelo_p'], O['pulso_p'], 3.5, 3.1), R['aco'])
    peca('cotoveleira_p', elipse(195, 134, 3.6, 3.6), R['aco'])
    peca('manopla_p', elipse(207, 151, 3.8, 3.0), R['couro'], spec=False)
    peca('ombreira_p', elipse(204, 119, 6.5, 5.0) & (YY <= 123), R['aco'])

    K = np.zeros((H, W), bool); mat = np.full((H, W), -1)
    for i, (nome, mask, rampa, v, spec) in enumerate(pecas):
        quant(mask, rampa, v)
        if spec and rampa is R['aco']:      # brilho especular pontual: o pixel mais de frente para a luz, se iluminado
            lm = np.where(mask & ~borda(mask), lambert(mask), -1)
            j = np.unravel_index(np.argmax(lm), lm.shape)
            if lm[j] > 0.9 and v[j] > 0.8: img[j] = R['aco'][-1]
        interna = borda(mask) & ndi.binary_dilation(K & ~mask, structure=np.ones((3, 3)))
        put(interna, rampa[0])
        K |= mask; mat[mask] = i
    # furos de 1-2 px entre peças viram sombra de oclusão (espaço negativo maior é intencional e fica)
    lab, n = ndi.label(ndi.binary_fill_holes(K) & ~K)
    for j in range(1, n + 1):
        f = lab == j
        if f.sum() <= 2: put(f, OUTC); K |= f
    # junções das placas (detalhes recortados pela peça dona)
    lames(pecas[[p[0] for p in pecas].index('coxa_p')][1] & (mat == [p[0] for p in pecas].index('coxa_p')),
          O['quadril_p'], O['joelho_p'], [0.35, 0.65], R['aco'][1])
    lames(pecas[[p[0] for p in pecas].index('canela_p')][1] & (mat == [p[0] for p in pecas].index('canela_p')),
          O['joelho_p'], O['tornozelo_p'], [0.5], R['aco'][1])
    lames(pecas[[p[0] for p in pecas].index('coxa_l')][1] & (mat == [p[0] for p in pecas].index('coxa_l')),
          O['quadril_l'], O['joelho_l'], [0.45], R['aco'][1])
    co = mat == [p[0] for p in pecas].index('couraca')
    costura = np.abs(XX - (221 + 0.0012 * (YY - 127) ** 2 * 6)) < 0.5
    put(co & costura & (YY > 114) & (YY < 139) & ~borda(co), R['aco'][2])
    om = mat == [p[0] for p in pecas].index('ombreira_p')
    put(om & ((YY == 120) | (YY == 122)) & ~borda(K), R['aco'][1])
    pe = mat == [p[0] for p in pecas].index('pe_p')
    lames(pe, (178, 171), (170, 164), [0.4, 0.7], R['aco'][1])
    # cinto de couro e emblema dourado no peito
    cinto = (YY >= 140) & (YY <= 141) & (cour | fral) & (XX >= 203) & (XX <= 228)
    put(cinto & K, R['couro'][0]); img[140, 210] = R['ouro'][0]; img[141, 210] = R['ouro'][0]
    for (x, y, c) in [(209, 122, 1), (208, 123, 0), (209, 123, 1), (210, 123, 1), (209, 124, 0), (209, 125, 0), (209, 126, 0)]:
        img[y, x] = R['ouro'][c]
    # cabeça desenhada em mapa (detalhe pertence à peça cabeça)
    cores = {'o': OUTC, 'h': R['cabelo'][0], 'H': R['cabelo'][1], 'L': R['cabelo'][2], 'L_': R['cabelo'][1],
             's': R['pele'][0], 'm': R['pele'][1], 'k': R['pele'][2], 'l': R['pele'][3], 'l_': R['pele'][2],
             'e': OUTC, 'b': R['cabelo'][1], 'B': R['cabelo'][0]}
    cab = mapa(CABECA_MAPA, CABECA_ORIGEM, cores)
    K |= cab
    # contorno seletivo da silhueta: lado da luz = tom mais escuro do material; sombra e base = cor de contorno
    bd = borda(K)
    nrm = normais(ndi.binary_fill_holes(K))
    lado_luz = (nrm[..., 0] * LUZ[0] + nrm[..., 1] * LUZ[1]) > 0.15
    for i, (nome, mask, rampa, v, spec) in enumerate(pecas):
        put(bd & (mat == i) & lado_luz & ~cab, rampa[0])
    put(bd & ~lado_luz & ~cab, OUTC)
    # luz de recorte: segundo pixel do lado da luz nas peças de aço, para separar o cavaleiro do tronco escuro
    rim = borda(ndi.binary_erosion(K, structure=ndi.generate_binary_structure(2, 1))) & lado_luz & ~cab
    aco_ids = [i for i, p in enumerate(pecas) if p[2] is R['aco']]
    put(rim & np.isin(mat, aco_ids) & (YY < 150), R['aco'][4])
    return K, pecas, mat, cour | fral


def escudo_e_elmo():
    """escudo encostado no tronco e o elmo emborcado com a raposa dormindo (detalhe narrativo)"""
    esc = poligono([(231, 125), (247, 124), (248, 138), (240, 152), (232, 139)])
    lam = lambert(esc, 2.5)
    v = (0.15 + 0.8 * lam) * 0.78 + np.where(DAPPLE_K, 0.2, 0)
    quant(esc, R['tabardo'], v)
    for y in range(129, 146):                                      # chevron dourado
        for x in (240 + (y - 129) // 2, 240 - (y - 129) // 2):
            if esc[y, x] and not borda(esc)[y, x]:
                img[y, x] = R['ouro'][1] if x > 240 and DAPPLE_K[y, x] else R['ouro'][0]
    bd = borda(esc)
    put(bd & (XX >= 240), R['aco'][4]); put(bd & (XX < 240), R['aco'][3])
    put(bd & (YY > 146) & (XX < 240), OUTC)
    # elmo de lado (abertura voltada para cima e para a esquerda)
    elmo = elipse(238, 162, 8.2, 5.6)
    lam = lambert(elmo, 1.6)
    v = (0.1 + 0.88 * lam) * 0.78 + np.where(DAPPLE_K, 0.2, 0)
    quant(elmo, R['aco'], v)
    abert = elipse(234.5, 159, 5.5, 3.0) & elmo
    put(abert, R['aco'][0])
    put((np.abs(XX - 243) < 0.6) & (YY >= 158) & (YY <= 166) & elmo & ~abert, R['aco'][1])   # nervura da viseira
    for y in (161, 163): img[y, 245] = R['aco'][0]; img[y, 246] = R['aco'][0]               # respiros
    bd = borda(elmo)
    put(bd & ((XX < 238) | (YY > 163)), OUTC)
    put(bd & ~((XX < 238) | (YY > 163)), R['aco'][1])
    cores = {'O': R['raposa'][0], 'r': R['raposa'][1], 'R': R['raposa'][2], 'L': R['raposa'][3], 'L_': R['raposa'][2],
             'e': R['raposa'][0], 'W': R['branco'][0], 'w': R['pele'][3], 'T': R['raposa'][2]}
    rap = mapa(RAPOSA_MAPA, RAPOSA_ORIGEM, cores)
    return esc, elmo | rap


def oclusao_tronco(tronco, frente):
    """oclusão de contato: o tronco escurece onde o cavaleiro e o escudo encostam nele"""
    perto = ndi.binary_dilation(frente, iterations=2) & tronco & ~frente
    put(perto, R['casca'][0])


def sombras_projetadas(K, elmo):
    """sombras do cavaleiro e do elmo para a esquerda (luz da direita) e oclusão de contato"""
    sk = elipse(190, 160, 30, 5) & ~K
    sk |= elipse(176, 171, 8, 2.2) & ~K
    se = elipse(228, 166, 10, 2.2) & ~elmo & ~K
    for m in (sk, se):
        m &= YY >= 150
        g = img[m]
        # desce um degrau na rampa do chão em que o pixel estiver
        for rampa in (R['esmeralda'], R['grama_meio']):
            pal = np.array(rampa)
            for j in range(1, len(pal)):
                sel = m & np.all(img == pal[j], -1)
                img[sel] = pal[max(0, j - 2)]
    # contato: tom mais escuro sob pelve, pés e elmo
    for x0, x1, y in [(203, 228, 155), (169, 178, 172), (230, 246, 167), (177, 184, 152)]:
        for x in range(x0, x1):
            if not K[y, x] and not elmo[y, x]: img[y, x] = R['esmeralda'][0]




# ---------------------------------------------------------------- checks
def angulo(a, b, c):
    """ângulo em b (graus) entre b->a e b->c"""
    v1 = np.subtract(a, b); v2 = np.subtract(c, b)
    return float(np.degrees(np.arccos(np.clip(np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2)), -1, 1))))


def check_pose(K, tronco, chao_y):
    O = OSSOS; h = CABECA
    d = lambda a, b: round(float(math.dist(O[a], O[b])), 1)
    canon = {  # comprimento canônico (px) e se o segmento aponta para a câmera (escorço admitido: só encurta)
        'cabeca (topo-queixo)': (d('cabeca_topo', 'queixo'), h, False),
        'fossa-pelve': (d('fossa', 'pelve'), round(h * (4 - 4 / 3)), False),
        'ombros (3/4)': (d('ombro_p', 'ombro_l'), 2 * h, True),
        'braco_p': (d('ombro_p', 'cotovelo_p'), round(1.5 * h), True),
        'antebraco_p': (d('cotovelo_p', 'pulso_p'), round(1.25 * h), False),
        'braco_l': (d('ombro_l', 'cotovelo_l'), round(1.5 * h), False),
        'antebraco_l': (d('cotovelo_l', 'pulso_l'), round(1.25 * h), True),
        'coxa_l': (d('quadril_l', 'joelho_l'), 2 * h, True),
        'canela_l': (d('joelho_l', 'tornozelo_l'), 2 * h, False),
        'coxa_p': (d('quadril_p', 'joelho_p'), 2 * h, True),
        'canela_p': (d('joelho_p', 'tornozelo_p'), 2 * h, True),
    }
    seg = {}
    for k, (med, can, escorco) in canon.items():
        ok = abs(med - can) <= 1 or (escorco and med < can)
        seg[k] = {'medido': med, 'canon': can, 'escorco': escorco, 'ok': bool(ok)}
    ang = {
        'joelho_l': round(angulo(O['quadril_l'], O['joelho_l'], O['tornozelo_l']), 1),
        'joelho_p': round(angulo(O['quadril_p'], O['joelho_p'], O['tornozelo_p']), 1),
        'cotovelo_p': round(angulo(O['ombro_p'], O['cotovelo_p'], O['pulso_p']), 1),
        'cotovelo_l': round(angulo(O['ombro_l'], O['cotovelo_l'], O['pulso_l']), 1),
    }
    ang_ok = {k: 60 <= v <= 120 for k, v in ang.items()}
    # linha de ação: pelve -> peito -> fossa -> cabeça; curva = desvio do peito à reta pelve-cabeça
    p0, p1, p2 = np.array(O['pelve']), np.array(O['peito']), np.array(O['centro_cabeca'])
    t = p2 - p0; n = np.array([-t[1], t[0]]) / np.linalg.norm(t)
    curva = float(np.dot(p1 - p0, n))
    # apoios: costas no tronco, pelve e pés no chão
    costas = int((ndi.binary_dilation(K) & tronco & (YY >= 112) & (YY <= 150)).sum())
    def toca_chao(x, y):
        return bool(any(K[y + dy, x] for dy in range(0, 2)) and not K[min(y + 3, H - 1), x])
    apoios = {
        'costas_no_tronco_px': costas,
        'pelve_no_chao': bool(K[153:156, 205:225].any() and not K[158:160, 223:226].any()),
        'pe_l_no_chao': bool(K[150:154, 172:184].any()),
        'pe_p_no_chao': bool(K[170:174, 170:180].any()),
    }
    return {'segmentos': seg, 'angulos_graus': ang, 'angulos_ok_60_120': ang_ok,
            'linha_de_acao_curva_px': round(curva, 1), 'apoios': apoios,
            'tudo_ok': all(s['ok'] for s in seg.values()) and all(ang_ok.values()) and abs(curva) >= 1.5
                       and costas > 0 and all(v for k, v in apoios.items() if k != 'costas_no_tronco_px')}


def check_sprite(K):
    rgb = img
    lab, n = ndi.label(ndi.binary_fill_holes(K) & ~K)
    tam = ndi.sum(np.ones_like(lab), lab, range(1, n + 1)) if n else []
    buracos = {'componentes': int(n), 'px_total': int(sum(tam)), 'furos_ate_2px': int(sum(1 for t in tam if t <= 2)),
               'tamanhos': sorted(int(t) for t in tam)}
    # cantos em L na borda da silhueta
    bd = borda(K)
    cnt = 0
    for dy, dx in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
        a = np.roll(bd, (dy, 0), (0, 1)); b = np.roll(bd, (0, dx), (0, 1)); c = np.roll(bd, (dy, dx), (0, 1))
        cnt += int((bd & a & b & ~c).sum())
    cantos = cnt / max(int(bd.sum()), 1)
    # maior cor dentro da silhueta
    cod = rgb[..., 0].astype(int) * 65536 + rgb[..., 1].astype(int) * 256 + rgb[..., 2]
    vals, cs = np.unique(cod[K], return_counts=True)
    maior = float(cs.max() / K.sum())
    # pixels isolados na cena inteira (cor diferente dos 8 vizinhos)
    iso = np.ones((H, W), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy == 0 and dx == 0: continue
            iso &= cod != np.roll(cod, (dy, dx), (0, 1))
    iso[0, :] = iso[-1, :] = iso[:, 0] = iso[:, -1] = False
    iso_k = int((iso & K).sum())
    return {'buracos_silhueta': buracos, 'cantos_L_borda': round(cantos, 4), 'maior_cor_fracao_silhueta': round(maior, 3),
            'isolados_cena': int(iso.sum()), 'isolados_no_cavaleiro': iso_k}


def lum(c):
    c = np.asarray(c, float) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    y = c @ np.array([0.2126, 0.7152, 0.0722])
    return np.where(y > 0.008856, 116 * np.cbrt(y) - 16, 903.3 * y)


def check_valor():
    """materiais adjacentes: diferença de L* da base >= 12"""
    base = lambda r: lum(r[len(r) // 2])
    pares = [('aco', 'tabardo'), ('aco', 'casca'), ('pele', 'cabelo'), ('aco', 'esmeralda'), ('raposa', 'aco'),
             ('tabardo', 'casca'), ('folha', 'ceu'), ('colina', 'ceu')]
    return {f'{a}/{b}': round(float(abs(base(R[a]) - base(R[b]))), 1) for a, b in pares}


def valor_real(a, b):
    """L* médio dos dois lados da fronteira entre as máscaras a (frente) e b (vizinho), numa faixa de 2 px"""
    L = lum(img.reshape(-1, 3)).reshape(H, W)
    fa = a & ndi.binary_dilation(b & ~a, iterations=2)
    fb = b & ~a & ndi.binary_dilation(a, iterations=2)
    return {'frente_L': round(float(L[fa].mean()), 1), 'vizinho_L': round(float(L[fb].mean()), 1),
            'diferenca': round(float(abs(L[fa].mean() - L[fb].mean())), 1)}


def salvar_bones(K):
    base = (img.astype(float) * 0.45 + 255 * 0.55 * 0.25).astype(np.uint8)
    b = Image.fromarray(base, 'RGB'); d = ImageDraw.Draw(b)
    for a, c in OSSOS_LIGACOES:
        d.line([OSSOS[a], OSSOS[c]], fill=(255, 60, 200), width=1)
    for k, (x, y) in OSSOS.items():
        b.putpixel((x, y), (255, 255, 0))
    b.save(OUT / 'bones.png')
    x0, y0, x1, y1 = 160, 90, 260, 176
    b.crop((x0, y0, x1, y1)).resize(((x1 - x0) * 6, (y1 - y0) * 6), Image.NEAREST).save(OUT / 'bones_x6.png')


def salvar_painel(K):
    x0, y0, x1, y1 = 160, 90, 260, 176
    cor = img[y0:y1, x0:x1]
    sil = np.where(K[y0:y1, x0:x1, None], 0, 255).astype(np.uint8).repeat(3, -1)
    g = lum(cor.reshape(-1, 3)).reshape(cor.shape[:2]) * 2.55
    cinza = np.clip(g, 0, 255).astype(np.uint8)[..., None].repeat(3, -1)
    p = np.concatenate([cor, np.full((y1 - y0, 2, 3), 255, np.uint8), sil, np.full((y1 - y0, 2, 3), 255, np.uint8), cinza], 1)
    Image.fromarray(p, 'RGB').resize((p.shape[1] * 4, p.shape[0] * 4), Image.NEAREST).save(OUT / 'painel_x4.png')


# ---------------------------------------------------------------- montagem
def main():
    ceu(); serra(); colina(); castelo(); vila(); campos(); meio_campo()
    caminho(); cerca(None); arbustos()
    flores(98, 142, 80, 61, lambda y: 1)                 # flores-ponto no meio-campo (motivo em escala menor)
    flores(120, 142, 70, 63, lambda y: 2 if y > 130 else 1)
    tronco, copa = arvore()
    chao_proximo()
    laminas(140, 180, 900, 71)
    flores(142, 180, 260, 62, lambda y: 2 if y < 158 else (3 if y < 170 else 4))
    esc, elmo = escudo_e_elmo()
    K, pecas, mat, torso = cavaleiro()
    oclusao_tronco(tronco, K | esc)
    sombras_projetadas(K, elmo)
    laminas(157, 180, 240, 72, evitar=elmo | elipse(238, 162, 9, 6.5))   # grama por cima do contato (o peso afunda a grama)
    cod = img.reshape(-1, 3)
    cores = {tuple(c) for c in cod}
    fora = cores - set(PALETA)
    assert not fora, f'cores fora da paleta: {fora}'
    Image.fromarray(img, 'RGB').save(OUT / 'cena.png')
    Image.fromarray(img, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(OUT / 'cena_x4.png')
    pal = Image.new('RGB', (len(PALETA) * 8, 8))
    for i, c in enumerate(PALETA): pal.paste(c, (i * 8, 0, i * 8 + 8, 8))
    pal.resize((len(PALETA) * 24, 24), Image.NEAREST).save(OUT / 'paleta.png')
    Kv = K.copy()
    salvar_bones(Kv); salvar_painel(Kv)
    out = {'tamanho': [W, H], 'cores_distintas': len(cores), 'paleta_mestre': len(PALETA),
           'alfa': 'opaca (RGB, sem canal alfa)', 'pose': check_pose(Kv, tronco, 155), 'sprite': check_sprite(Kv),
           'valor_L_base': check_valor(),
           'valor_real_fronteiras': {'cavaleiro/chao': valor_real(Kv, (YY >= 150) & ~Kv & ~elmo & ~esc & ~tronco),
                                     'cavaleiro/tronco': valor_real(Kv, tronco & ~Kv),
                                     'cavaleiro/grama_meio': valor_real(Kv, (YY < 150) & ~Kv & ~tronco & ~esc),
                                     'raposa/elmo': valor_real(elmo & (YY < 160) & (XX < 244) & ~elipse(238, 162, 8.2, 5.6), elipse(238, 162, 8.2, 5.6)),
                                     'escudo/tronco': valor_real(esc, tronco & ~esc)}}
    json.dump(out, open(OUT / 'checks.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(out, ensure_ascii=False))


if __name__ == '__main__':
    main()
