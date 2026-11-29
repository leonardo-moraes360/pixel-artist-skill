"""Cena: cavaleiro de armadura sentado, escorado numa árvore; campo florido esmeralda; caminho até a vila; castelo na colina.

Roteiro 1 (roteiro.py --seed 108): moldura de flores e hastes, cavaleiro de frente olhando para fora da cena, amanhecer
frio com neblina baixa, tons pastel de manhã, personagem médio; padrões quebrados: caminho entrando pela lateral esquerda,
árvore/massa principal do lado direito, luz vindo da direita (sol baixo atrás da cumeeira à direita).
Detalhe narrativo: uma flecha de penas claras cravada no tronco um palmo acima do elmo (a emboscada da noite passou rente).

Tudo é pintado com cores da PALETA mestre (índices), sem alfa; luz, sombra e textura são calculadas em float por peça e
quantizadas na rampa da peça. Saídas: cena.png (320x180), cena_x4.png, painel.png (cor | cinza | silhueta do foco).
Uso: python -I gerar_cena.py
"""
import os, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(108)
Y, X = np.mgrid[0:H, 0:W].astype(float)
LUZ = np.array([0.87, -0.5])             # luz vinda da direita, um pouco do alto (sol baixo à direita)

# ---------------------------------------------------------------- paleta mestre
PAL = {
    # céu pastel (5) + nuvem + sol + neblina
    'S0': (180, 192, 228), 'S1': (198, 204, 234), 'S2': (218, 210, 232), 'S3': (236, 220, 224), 'S4': (246, 232, 218),
    'NUV': (230, 206, 222), 'SOL': (252, 246, 226), 'NEB': (222, 220, 234),
    # planos distantes: cumeeira, colina (2), castelo (2), telhado (2), parede (2)
    'R0': (188, 194, 222), 'HL': (188, 200, 212), 'HS': (170, 180, 206),
    'CL': (220, 216, 230), 'CS': (192, 192, 214), 'TL': (206, 176, 188), 'TS': (188, 164, 182),
    'PL': (224, 220, 226), 'PS': (202, 200, 216),
    # prado distante (2), prado médio (3), esmeralda do primeiro plano (5)
    'GF1': (172, 204, 186), 'GF2': (138, 174, 162),
    'GM1': (92, 176, 128), 'GM2': (62, 152, 108), 'GM3': (42, 124, 94),
    'E1': (128, 218, 146), 'E2': (64, 198, 122), 'E3': (28, 166, 102), 'E4': (16, 128, 86), 'E5': (12, 88, 70),
    # caminho: perto (4), longe (2)
    'P1': (238, 218, 176), 'P2': (214, 190, 150), 'P3': (182, 156, 126), 'P4': (146, 122, 108),
    'PF1': (220, 210, 200), 'PF2': (200, 192, 194),
    # tronco (4) e copa (5)
    'B1': (156, 114, 94), 'B2': (104, 72, 70), 'B3': (82, 60, 64), 'B4': (62, 46, 56),
    'L1': (156, 210, 118), 'L2': (92, 172, 98), 'L3': (50, 132, 86), 'L4': (30, 96, 74), 'L5': (22, 64, 62),
    # armadura (aço: 5 tons + contorno)
    'A1': (72, 80, 108), 'A2': (110, 122, 148), 'A3': (152, 166, 188), 'A4': (198, 210, 224), 'A5': (244, 246, 250),
    'O': (36, 32, 56),
    # sobreveste vermelha (4), ouro (3)
    'R1': (232, 98, 92), 'R2': (196, 52, 64), 'R3': (148, 34, 58), 'R4': (100, 26, 52),
    'Y1': (252, 222, 118), 'Y2': (222, 170, 60), 'Y3': (162, 112, 48),
    # flores: 6 matizes x (luz, base)
    'FV1': (240, 84, 84), 'FV2': (186, 40, 62),        # vermelho (papoula)
    'FA1': (252, 226, 96), 'FA2': (226, 172, 44),      # amarelo
    'FB1': (250, 246, 238), 'FB2': (210, 212, 226),    # branco (margarida)
    'FR1': (176, 116, 226), 'FR2': (122, 74, 176),     # violeta
    'FP1': (248, 150, 192), 'FP2': (208, 96, 150),     # rosa
    'FZ1': (110, 164, 240), 'FZ2': (66, 110, 204),     # azul (centáurea)
    # flores do prado médio (pastel)
    'FM1': (234, 178, 200), 'FM2': (238, 228, 160), 'FM3': (196, 176, 228),
}
NOMES = list(PAL)
IDX = {k: i for i, k in enumerate(NOMES)}
RGB = np.array([PAL[k] for k in NOMES], np.uint8)
img = np.zeros((H, W), np.int16)           # índice na paleta
def put(mask, nome): img[mask] = IDX[nome]

def quant(mask, field, rampa, cortes):
    """rampa: nomes do mais claro ao mais escuro; cortes: limiares decrescentes (len = len(rampa)-1)."""
    out = np.full(field.shape, len(rampa) - 1)
    for i in reversed(range(len(cortes))):
        out[field > cortes[i]] = i
    for i, n in enumerate(rampa):
        img[mask & (out == i)] = IDX[n]

def noise(sigma, sy=None, seed=None):
    r = (np.random.default_rng(seed) if seed is not None else rng).standard_normal((H, W))
    n = ndi.gaussian_filter(r, (sy if sy else sigma, sigma))
    return n / (n.std() + 1e-9)

def poly(pts):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1, outline=1)
    return np.array(im) > 0
def disk(cx, cy, r): return (X - cx) ** 2 + (Y - cy) ** 2 <= r * r
def ell(cx, cy, rx, ry): return ((X - cx) / rx) ** 2 + ((Y - cy) / ry) ** 2 <= 1

def capsula(p0, p1, w0, w1):
    """máscara de membro (cápsula de largura variável) e campo de luz cilíndrico (normal 2D · LUZ)."""
    p0, p1 = np.array(p0, float), np.array(p1, float); d = p1 - p0
    t = np.clip(((X - p0[0]) * d[0] + (Y - p0[1]) * d[1]) / (d @ d), 0, 1)
    cx, cy = p0[0] + t * d[0], p0[1] + t * d[1]; w = w0 + (w1 - w0) * t
    dist = np.hypot(X - cx, Y - cy); m = dist <= w
    f = ((X - cx) * LUZ[0] + (Y - cy) * LUZ[1]) / np.maximum(w, 1e-6)
    return m, f

def campo_radial(cx, cy, rx, ry):
    return ((X - cx) / rx) * LUZ[0] + ((Y - cy) / ry) * LUZ[1]

# ---------------------------------------------------------------- 1. céu (bandas pastel, mais quente perto do sol)
SOLX, SOLY = 304, 86
f = Y / 96 + 0.22 * np.exp(-((X - SOLX) ** 2 + (Y - SOLY) ** 2) / (2 * 70 ** 2)) + 0.025 * np.sin(X / 11 + Y / 4)
quant(np.ones((H, W), bool), f, ['S4', 'S3', 'S2', 'S1', 'S0'], [0.86, 0.7, 0.48, 0.24])   # campo alto (horizonte) = S4
for cx, cy, rx in [(40, 30, 26), (150, 22, 34), (96, 58, 22), (205, 50, 20)]:   # nuvens em faixas finas
    put(ell(cx, cy, rx, 1.6) | ell(cx + rx * 0.35, cy - 1.5, rx * 0.45, 1.4), 'NUV')
put(disk(SOLX, SOLY, 5.2), 'SOL')

# ---------------------------------------------------------------- 2. cumeeira distante (1 tom)
yR = 85 + 3.5 * np.sin(X / 37) + 2.5 * np.sin(X / 15 + 1)
put(Y >= yR, 'R0')

# ---------------------------------------------------------------- 3. colina do castelo (2 tons: flanco direito iluminado)
def yH_of(x): return 101 - 53 * np.exp(-(np.abs(x - 108) / 58) ** 3) + 1.0 * np.sin(x / 6.5)
yH = yH_of(X)
colina = Y >= yH
dydx = yH_of(X + 1) - yH_of(X - 1)
lit = (dydx > 0.35) | ((np.abs(X - 108) < 26) & (Y < yH + 6))
put(colina & lit, 'HL'); put(colina & ~lit, 'HS')
for cx, cy, r in [(152, 74, 5), (163, 82, 4), (141, 66, 3.5), (60, 80, 5), (48, 88, 4)]:   # bosques em massa
    b = colina & ell(cx, cy, r * 1.4, r)
    put(b, 'HS'); put(b & (X > cx + r * 0.5) & (Y < cy), 'HL')
# estrada de terra subindo até o portão (1 px, tom claro do plano)
for x0, y0, x1, y1 in [(132, 98, 150, 84), (150, 84, 124, 70), (124, 70, 140, 60), (140, 60, 109, 53)]:
    n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
    for t in np.linspace(0, 1, n):
        xx, yy = int(round(x0 + (x1 - x0) * t)), int(round(y0 + (y1 - y0) * t))
        if colina[yy, xx]: img[yy, xx] = IDX['HL'] if img[yy, xx] == IDX['HS'] else IDX['CL']

# ---------------------------------------------------------------- 4. castelo fortificado (2 tons; contraluz: face direita clara)
def bloco(x0, x1, y0, y1, cren=None, luz=2):
    m = (X >= x0) & (X < x1) & (Y >= y0) & (Y < y1)
    put(m, 'CS'); put(m & (X >= x1 - luz), 'CL')
    if cren is not None:
        c = (X >= x0) & (X < x1) & (Y >= cren) & (Y < y0) & (((X - x0) // 2) % 2 == 0)
        put(c, 'CS'); put(c & (X >= x1 - luz), 'CL')
bloco(86, 131, 40, 54, cren=38, luz=1)
bloco(100, 116, 18, 42, cren=16, luz=3)
bloco(82, 91, 28, 54, cren=26, luz=2)
bloco(126, 136, 28, 54, cren=26, luz=3)
bloco(105, 111, 10, 16, luz=2)
put(poly([(104, 10), (108, 3), (111, 10)]), 'TS'); put(poly([(108, 3), (111, 10), (108, 10)]), 'TL')
put((X == 108) & (Y >= 0) & (Y < 3), 'CS'); put((X >= 109) & (X < 111) & (Y >= 0) & (Y < 2), 'TL')   # flâmula
put((X >= 106) & (X < 110) & (Y >= 48) & (Y < 54), 'HS')                                         # portão
put((X == 107) & (Y == 47), 'HS'); put((X == 108) & (Y == 47), 'HS')
for x, y in [(103, 24), (103, 32), (110, 24), (85, 34), (129, 34), (129, 42), (95, 45), (120, 45)]:
    put((X == x) & (Y >= y) & (Y < y + 2), 'HS')                                                 # seteiras

# ---------------------------------------------------------------- 5. vila no pé da colina
def casa(x0, larg, base, alt, telhado, torre=False):
    x1 = x0 + larg
    p = (X >= x0) & (X < x1) & (Y >= base - alt) & (Y < base)
    put(p, 'PL'); put(p & (X < x0 + max(1, larg // 3)), 'PS')
    topo = base - alt; meio = x0 + (larg - 1) / 2
    t = poly([(x0 - 1, topo), (meio, topo - telhado), (x1, topo)]) & (Y < topo + 1) & (Y >= topo - telhado)
    put(t, 'TS'); put(t & (X >= meio), 'TL')
    put((X >= x0) & (X < x1) & (Y == base - 1), 'PS')                         # oclusão de contato na base
    if larg >= 6: put((X == x0 + larg - 2) & (Y == base - alt + 1), 'PS')     # janela
for x0, l, b, a, t in [(84, 7, 95, 4, 3), (96, 8, 94, 5, 3), (118, 7, 95, 4, 3), (140, 8, 95, 4, 3), (152, 6, 96, 4, 3)]:
    casa(x0, l, b, a, t)
put((X >= 128) & (X < 133) & (Y >= 82) & (Y < 101), 'PS'); put((X >= 131) & (X < 133) & (Y >= 82) & (Y < 101), 'PL')  # igreja
put(poly([(127, 82), (130, 74), (133, 82)]) & (Y < 82), 'TS'); put(poly([(130, 74), (133, 82), (130, 82)]) & (Y < 82), 'TL')
for x0, l, b, a, t in [(68, 8, 101, 5, 3), (78, 9, 102, 5, 4), (90, 7, 101, 4, 3), (104, 9, 102, 6, 4), (134, 8, 102, 5, 3),
                       (145, 7, 101, 4, 3), (156, 9, 102, 5, 4), (168, 6, 101, 4, 3)]:
    casa(x0, l, b, a, t)

# ---------------------------------------------------------------- 6. prado (3 profundidades)
yG = 101 + 1.2 * np.sin(X / 23) + 0.8 * np.sin(X / 9 + 2)
prado = Y >= yG
yG_l = 101 + 1.2 * np.sin(np.arange(W) / 23) + 0.8 * np.sin(np.arange(W) / 9 + 2)
zn = noise(1.0, seed=5) * 2.5
far = prado & (Y < 113 + zn)
mid = prado & ~far & (Y < 139 + zn)
front = prado & ~far & ~mid
put(far, 'GF2'); put(far & (noise(4, sy=1.2, seed=6) > 0.2), 'GF1')
nm = noise(2.2, sy=1.2, seed=7) + (X - 160) / 400
quant(mid, nm, ['GM1', 'GM2', 'GM3'], [0.55, -0.45])
nf = noise(1.6, sy=1.4, seed=8) + 0.15 * np.sin(X / 7)
quant(front, nf, ['E2', 'E3', 'E4'], [0.6, -0.6])

# ---------------------------------------------------------------- 7. caminho: entra pela borda esquerda, vai até a vila
def catmull(pts, n=60):
    P = np.array(pts, float); out = []
    P = np.vstack([P[0], P, P[-1]])
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for t in np.linspace(0, 1, n, endpoint=False):
            t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(P[-2]); return np.array(out)
curva = catmull([(-14, 163, 13), (40, 157, 10.5), (100, 146, 8), (150, 131, 5.5), (172, 119, 3.6), (158, 110, 2.4),
                 (134, 105, 1.6), (116, 101, 0.9)])
caminho = np.zeros((H, W), bool); dn = np.full((H, W), 9.0)    # dn: distância normalizada até o eixo (0 eixo, 1 borda)
for cx, cy, w in curva:
    x0, x1 = int(max(0, cx - w - 1)), int(min(W, cx + w + 2)); y0, y1 = int(max(0, cy - w - 1)), int(min(H, cy + w + 2))
    if x0 >= x1 or y0 >= y1: continue
    sub = np.hypot(X[y0:y1, x0:x1] - cx, Y[y0:y1, x0:x1] - cy) / max(w, 0.6)
    dn[y0:y1, x0:x1] = np.minimum(dn[y0:y1, x0:x1], sub)
caminho = (dn <= 1.0) & prado
pf = caminho & (Y < 113)
pm = caminho & ~pf
put(pf, 'PF1'); put(pf & (dn > 0.6), 'PF2')
put(pm, 'P2')
put(pm & (dn > 0.78) & (Y < 140), 'P3')
put(pm & (dn > 0.82) & (Y >= 140), 'P3')
# trilhos de carroça (sulcos) e pedrinhas na parte de perto
sulco = pm & (np.abs(dn - 0.45) < 0.07) & (Y >= 126)
put(sulco, 'P3')
claro = pm & (noise(1.3, sy=0.8, seed=9) > 1.0) & (dn < 0.75)
put(claro, 'P1')
for _ in range(26):
    x, y = rng.integers(0, 150), rng.integers(140, 178)
    if pm[y, x] and pm[y, min(x + 1, W - 1)] and dn[y, x] < 0.7:
        img[y, x] = IDX['P4']; img[y, x + 1] = IDX['P3']
        if y - 1 >= 0: img[y - 1, x + 1] = IDX['P1']

# ---------------------------------------------------------------- 8. neblina baixa no pé da colina (1 tom, borda ondulada)
for cx, cy, rx, ry in [(40, 101, 34, 1.6), (112, 100, 46, 1.8), (160, 103, 30, 1.5), (70, 105, 22, 1.2),
                      (196, 101, 22, 1.3), (128, 106, 18, 1.0), (16, 106, 16, 1.0)]:   # fiapos de neblina baixa
    borda = 1 + 0.25 * np.sin((X - cx) / 3.0)
    put(((X - cx) / rx) ** 2 + ((Y - cy) / (ry * borda)) ** 2 <= 1, 'NEB')

# ---------------------------------------------------------------- 9. flores do prado médio (pontos pastel, esparsos)
for _ in range(170):
    x, y = rng.integers(0, W), rng.integers(108, 140)
    if mid[y, x] and not caminho[y, x]:
        img[y, x] = IDX[rng.choice(['FM1', 'FM2', 'FM3', 'FB2'])]

# ---------------------------------------------------------------- 10. tufos e flores do primeiro plano
def lamina(x, y, comp, inc, cor_ponta, cor_base):
    for k in range(comp):
        xx, yy = int(round(x + inc * k / 2.0)), y - k
        if 0 <= xx < W and 0 <= yy < H:
            img[yy, xx] = IDX[cor_ponta if k >= comp - 1 - comp // 3 else cor_base]
for _ in range(520):                       # tufos (aglomerados de 3-5 lâminas)
    x, y = rng.integers(-4, W + 4), rng.integers(140, 182)
    if 0 <= x < W and y < H and caminho[y, x]: continue
    d = (y - 140) / 40
    n = rng.integers(3, 6); lado = rng.random() < 0.55
    for j in range(n):
        comp = int(2 + d * 4 + rng.integers(0, 2)); inc = (j - n // 2) * 0.6
        if lado: lamina(x + j - n // 2, y, comp, inc, 'E1' if rng.random() < 0.5 else 'E2', 'E3')
        else: lamina(x + j - n // 2, y, comp, inc, 'E3', 'E4')

FLORES = [('FV1', 'FV2', 'FA1'), ('FA1', 'FA2', 'FV2'), ('FB1', 'FB2', 'FA1'), ('FR1', 'FR2', 'FA1'),
          ('FP1', 'FP2', 'FA1'), ('FZ1', 'FZ2', 'FB1')]
proibido = caminho.copy()
proibido |= ell(258, 128, 38, 30)              # espaço do cavaleiro e da base da árvore
def flor(x, y, tam, cores):
    cl, cb, cc = cores
    if tam == 1:
        for dx in (0, 1):
            if 0 <= x + dx < W: img[y, x + dx] = IDX[cb if dx == 0 else cl]
        return
    if tam == 2:                                 # cruz 3x3
        for dx, dy in [(-1, 0), (0, -1), (0, 1), (1, 0)]:
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and 0 <= yy < H: img[yy, xx] = IDX[cl if (dx, dy) in [(1, 0), (0, -1)] else cb]
        img[y, x] = IDX[cc]; return
    for dx in range(-2, 3):                      # flor grande 5x5 arredondada
        for dy in range(-2, 3):
            if abs(dx) + abs(dy) > 3 or (abs(dx) == 2 and abs(dy) == 2): continue
            xx, yy = x + dx, y + dy
            if 0 <= xx < W and 0 <= yy < H:
                img[yy, xx] = IDX[cl if (dx - dy) > 0 else cb]
    img[y, x] = IDX[cc]
    if 0 <= x + 1 < W and y - 1 >= 0: img[y - 1, x + 1] = IDX[cc]
for _ in range(400):
    y = int(140 + 40 * rng.random() ** 0.7); x = int(rng.integers(0, W))
    if y >= H or proibido[y, x]: continue
    d = (y - 140) / 40
    tam = 3 if d > 0.72 and rng.random() < 0.5 else (2 if d > 0.3 else 1)
    if tam >= 2:                                 # haste
        for k in range(1, 3 + tam):
            if y + k < H: img[y + k, x] = IDX['E4']
    flor(x, y, tam, FLORES[rng.integers(0, len(FLORES))])

# ---------------------------------------------------------------- 11. sombra projetada (cavaleiro + árvore) e oclusão de contato
SOMBRA = {'E1': 'E3', 'E2': 'E4', 'E3': 'E5', 'E4': 'E5', 'E5': 'E5', 'GM1': 'GM3', 'GM2': 'GM3', 'GM3': 'E5',
          'FV1': 'FV2', 'FA1': 'FA2', 'FB1': 'FB2', 'FR1': 'FR2', 'FP1': 'FP2', 'FZ1': 'FZ2',
          'FM1': 'GM3', 'FM2': 'GM3', 'FM3': 'GM3', 'FB2': 'GM3', 'P1': 'P3', 'P2': 'P3', 'P3': 'P4'}
LUT = np.arange(len(NOMES))
for a, b in SOMBRA.items(): LUT[IDX[a]] = IDX[b]
sombra = poly([(296, 140), (292, 145), (270, 151), (246, 156), (214, 158), (196, 155), (206, 149), (224, 142), (236, 139)])
sombra &= prado & (noise(0.8, seed=11) > -1.6)
img[sombra] = LUT[img[sombra]]

# ---------------------------------------------------------------- 12. árvore: tronco (luz pela direita), galhos, copa
TX = lambda y: 264 + 3 * np.sin(y / 20)
def tw(y): return 8 + 0.05 * (y - 60) + 12 * np.exp(-(141 - y) / 3.2)
tronco = (Y >= 40) & (Y <= 141) & (np.abs(X - TX(Y)) <= tw(Y))
u = (X - TX(Y)) / tw(Y)
estria = noise(0.6, sy=5, seed=12)
ft = u * 0.9 + 0.22 * estria - 0.5 * np.clip((Y - 128) / 13, 0, 1)
galhos = np.zeros((H, W), bool); fg = np.zeros((H, W))
for p0, p1, w0, w1 in [((262, 70), (226, 34), 4.5, 2), ((266, 66), (300, 30), 4.5, 2), ((248, 52), (214, 44), 2.5, 1.2),
                       ((290, 40), (312, 50), 2.5, 1.2)]:
    m, ff = capsula(p0, p1, w0, w1); galhos |= m; fg = np.where(m, ff, fg)
quant(galhos & ~tronco, fg, ['B1', 'B2', 'B3', 'B4'], [0.55, 0.0, -0.5])
quant(tronco, ft, ['B1', 'B2', 'B3', 'B4'], [0.58, 0.05, -0.5])
# cascas: sulcos verticais escuros (desloca para o próximo tom distinto)
sulcos = tronco & (np.abs(estria) > 1.3) & (np.abs(u) < 0.85)
img[sulcos & (img == IDX['B1'])] = IDX['B2']
img[sulcos & (img == IDX['B2'])] = IDX['B3']
img[sulcos & (img == IDX['B3'])] = IDX['B4']
arvore = tronco | galhos

blobs = [(230, -6, 24), (270, -10, 27), (192, 22, 17), (225, 20, 26), (258, 12, 29), (292, 14, 29), (318, 8, 22),
         (200, 42, 21), (316, 36, 24), (240, 48, 21), (276, 44, 24), (214, 62, 14), (305, 62, 18), (250, 66, 15),
         (286, 70, 14), (232, 72, 9), (270, 76, 9), (320, 78, 10)]
copa = np.zeros((H, W), bool); fc = np.zeros((H, W))
for cx, cy, r in sorted(blobs, key=lambda b: b[1]):
    borda = r + 1.8 * noise(1.0, seed=int(cx * 7 + cy))   # contorno irregular de folhagem
    m = np.hypot(X - cx, Y - cy) <= borda
    ff = ((X - cx) * LUZ[0] + (Y - cy) * LUZ[1]) / r - 0.55 * np.clip((Y - 40) / 40, 0, 1) + 0.15
    copa |= m; fc = np.where(m, ff, fc)
fc += 0.28 * noise(0.9, seed=13)
lab_c, n_c = ndi.label(copa)                                  # remove fiapos soltos da folhagem (< 8 px)
tam_c = ndi.sum(copa, lab_c, range(1, n_c + 1))
copa = copa & np.isin(lab_c, 1 + np.flatnonzero(tam_c >= 8))
copa = ndi.binary_fill_holes(copa) | copa
quant(copa, fc, ['L1', 'L2', 'L3', 'L4', 'L5'], [0.62, 0.2, -0.22, -0.62])

# ---------------------------------------------------------------- 13. contorno seletivo da árvore (lado da luz: tom mais escuro da rampa)
def contorno(mask, escuro_luz, cor_sombra, fora=None):
    fora = ~mask if fora is None else fora
    viz_dir = np.zeros_like(mask); viz_dir[:, :-1] = fora[:, 1:]
    viz_cima = np.zeros_like(mask); viz_cima[1:] = fora[:-1]
    viz_esq = np.zeros_like(mask); viz_esq[:, 1:] = fora[:, :-1]
    viz_baixo = np.zeros_like(mask); viz_baixo[:-1] = fora[1:]
    sombra_lado = mask & (viz_esq | viz_baixo)
    luz_lado = mask & (viz_dir | viz_cima) & ~sombra_lado
    put(luz_lado, escuro_luz); put(sombra_lado, cor_sombra)
arv_total = arvore | copa
contorno(copa, 'L5', 'O')
contorno(tronco & ~copa, 'B4', 'O', fora=~arv_total)

# ---------------------------------------------------------------- 14. detalhe narrativo: flecha cravada no tronco acima do elmo
for x, y in [(259, 93), (260, 92), (261, 92), (262, 91), (263, 91), (264, 90), (265, 90), (266, 89), (267, 89)]:
    img[y, x] = IDX['P1']                                      # haste
img[93, 258] = IDX['O']; img[94, 258] = IDX['B4']              # fenda na casca onde a ponta entrou
for x, y in [(268, 88), (269, 88), (268, 87), (270, 87)]:
    img[y, x] = IDX['FB1']                                     # penas claras sobre a casca escura
for x, y in [(268, 90), (269, 89), (270, 88)]:
    img[y, x] = IDX['FB2']

# ---------------------------------------------------------------- 15. cavaleiro (peças em ordem de profundidade)
ACO = ['A5', 'A4', 'A3', 'A2', 'A1']; CORTE_ACO = [0.86, 0.5, 0.02, -0.45]
PANO = ['R1', 'R2', 'R3', 'R4']; CORTE_PANO = [0.6, -0.05, -0.6]
OURO = ['Y1', 'Y2', 'Y3']; CORTE_OURO = [0.4, -0.3]
pecas = []   # (nome, máscara, campo, rampa, cortes)
def peca(nome, m, f, rampa=ACO, cortes=CORTE_ACO): pecas.append((nome, m, f, rampa, cortes))

m, f = poly([(255, 101), (251, 96), (246, 94), (242, 96), (240, 100), (242, 104), (244, 101), (248, 99), (253, 102)]), None
peca('pluma', m, campo_radial(247, 98, 7, 5) + 0.1, PANO, CORTE_PANO)
# perna erguida (esquerda da imagem): coxa, canela, joelheira, pé
m, f = capsula((249, 136), (242, 124), 4.2, 3.6); peca('coxa_e', m, f - 0.15)
m, f = capsula((241, 125), (238, 139), 3.4, 3.0); peca('canela_e', m, f - 0.1)
peca('pe_e', poly([(234, 139), (242, 138), (243, 143), (233, 143)]), campo_radial(238, 140, 5, 3) - 0.1)
peca('joelho_e', disk(242, 124, 3.6), campo_radial(242, 124, 3.6, 3.6))
# perna estendida (direita da imagem), vindo na direção de quem olha
m, f = capsula((259, 137), (268, 143), 4.4, 3.9); peca('coxa_d', m, f + 0.05)
m, f = capsula((268, 143), (276, 148), 3.6, 3.2); peca('canela_d', m, f + 0.05)
peca('joelho_d', disk(268, 142, 3.5), campo_radial(268, 142, 3.5, 3.5))
peca('pe_d', poly([(274, 145), (280, 143), (283, 148), (281, 153), (274, 152)]), campo_radial(278, 148, 5, 4))
# tronco: peitoral e sobreveste
peca('peito', poly([(245, 112), (265, 112), (263, 131), (247, 131)]), (X - 255) / 10 * 0.9 - (Y - 112) / 40)
fd = (X - 255) / 9 * 0.75 + 0.35 * np.sin((X - 250) * 0.9) * (Y > 132) - 0.2 * (Y > 136)
peca('sobreveste', poly([(248, 116), (262, 116), (263, 130), (266, 142), (244, 142), (247, 130)]), fd, PANO, CORTE_PANO)
peca('cinto', (X >= 247) & (X <= 263) & (Y >= 130) & (Y <= 131), (X - 255) / 8, ['B1', 'B2', 'B3'], [0.3, -0.3])
peca('fivela', (X >= 254) & (X <= 256) & (Y >= 130) & (Y <= 131), (X - 255) / 2, OURO, CORTE_OURO)
peca('brasao', (((X == 255) & (Y >= 119) & (Y <= 125)) | ((Y == 121) & (X >= 253) & (X <= 257))), (X - 255) / 2, OURO, CORTE_OURO)
# gorjal e elmo (grande elmo com fenda em cruz)
peca('gorjal', ell(255, 112, 5.5, 2.2), campo_radial(255, 112, 5.5, 2.2))
elmo = (((X - 255) / 5.2) ** 2 + ((Y - 104) / 6.2) ** 2 <= 1) | ((X >= 250) & (X <= 260) & (Y >= 104) & (Y <= 110))
peca('elmo', elmo, campo_radial(255, 103, 5.2, 7))
# ombreiras
peca('ombro_e', ell(246, 114, 4.3, 3.6), campo_radial(246, 113, 4.3, 3.6))
peca('ombro_d', ell(264, 114, 4.3, 3.6), campo_radial(264, 113, 4.3, 3.6))
# braço esquerdo da imagem pousado no joelho, mão pendente
m, f = capsula((245, 117), (240, 121), 2.8, 2.6); peca('braco_e', m, f)
m, f = capsula((240, 121), (233, 127), 3.0, 2.8); peca('antebraco_e', m, f)
peca('mao_e', ell(232, 129, 2.2, 2.6), campo_radial(232, 129, 2.2, 2.6) - 0.1)
# braço direito da imagem segurando a espada cravada no chão
m, f = capsula((265, 117), (271, 126), 2.9, 2.6); peca('braco_d', m, f)
m, f = capsula((271, 126), (281, 120), 3.0, 2.8); peca('antebraco_d', m, f)
lamina_m = (X >= 284) & (X <= 286) & (Y >= 125) & (Y <= 149)
peca('lamina', lamina_m, np.where(X >= 286, 1.0, np.where(X == 285, 0.3, -1.0)), ['A4', 'A3', 'A1'], [0.6, -0.2])
peca('guarda', (X >= 280) & (X <= 290) & (Y >= 123) & (Y <= 124), (X - 285) / 5 - (Y - 123), OURO, CORTE_OURO)
peca('punho', (X >= 284) & (X <= 286) & (Y >= 117) & (Y <= 122), (X - 285.0), ['B1', 'B2', 'B3'], [0.5, -0.5])
peca('pomo', ell(285, 115.5, 1.6, 1.4), campo_radial(285, 115.5, 1.6, 1.4), OURO, CORTE_OURO)
peca('mao_d', ell(282.5, 120, 2.6, 2.3), campo_radial(282.5, 120, 2.6, 2.3))

ids = np.full((H, W), -1)
for k, (nome, m, f, rampa, cortes) in enumerate(pecas):
    ids[m] = k
# limpeza de 'doubles' na borda da silhueta: pixel com exatamente 2 vizinhos perpendiculares cujo diagonal também é
# da silhueta é um degrau em L redundante; sai da silhueta (o fundo já pintado aparece)
for _ in range(3):
    cav0 = ids >= 0; P = np.pad(cav0, 1)
    n_, s_, w_, e_ = P[:-2, 1:-1], P[2:, 1:-1], P[1:-1, :-2], P[1:-1, 2:]
    ne, nw, se, sw = P[:-2, 2:], P[:-2, :-2], P[2:, 2:], P[2:, :-2]
    viz4 = n_.astype(int) + s_ + w_ + e_
    dbl = cav0 & (viz4 == 2) & ((n_ & e_ & ne) | (n_ & w_ & nw) | (s_ & e_ & se) | (s_ & w_ & sw))
    dbl &= ~lamina_m
    if not dbl.any(): break
    ids[dbl] = -1
# limpeza da silhueta: tira esporões (<=1 vizinho) e preenche entalhes de 1 px (>=3 vizinhos), para não gerar cantos em L
for _ in range(3):
    c = ids >= 0; pc = np.pad(c, 1); n4 = pc[:-2, 1:-1].astype(int) + pc[2:, 1:-1] + pc[1:-1, :-2] + pc[1:-1, 2:]
    ids[c & (n4 <= 1)] = -1
    pi = np.pad(ids, 1, constant_values=-1)
    viz_max = np.maximum.reduce([pi[:-2, 1:-1], pi[2:, 1:-1], pi[1:-1, :-2], pi[1:-1, 2:]])
    ent = (~c) & (n4 >= 3)
    ids[ent] = viz_max[ent]
for k, (nome, m, f, rampa, cortes) in enumerate(pecas):
    vis = ids == k
    if vis.any(): quant(vis, f, rampa, cortes)
# brilho especular pontual (A5) só no máximo do elmo, ombreira e joelheira da direita
for nome in ['elmo', 'ombro_d', 'joelho_d']:
    k = [p[0] for p in pecas].index(nome); vis = ids == k
    f = np.where(vis, pecas[k][2], -9); yy, xx = np.unravel_index(np.argmax(f), f.shape)
    img[ids == k] = np.where(img[ids == k] == IDX['A5'], IDX['A4'], img[ids == k]); img[yy, xx] = IDX['A5']
# fenda do visor (cruz) e respiros
put((Y == 105) & (X >= 251) & (X <= 259), 'O'); put((X == 255) & (Y >= 106) & (Y <= 109), 'O')
put((X == 258) & (Y == 108), 'A1'); put((X == 258) & (Y == 107), 'A1')
put((X >= 249) & (X <= 261) & (Y == 141) & (ids == [p[0] for p in pecas].index('sobreveste')), 'Y3')  # barra dourada da sobreveste
# contorno: borda externa seletiva (luz -> tom mais escuro da rampa; sombra/baixo -> O); bordas internas -> tom escuro
cav = ids >= 0
viz = [(0, 1, 'esq'), (0, -1, 'dir'), (1, 0, 'cima'), (-1, 0, 'baixo')]
nova = img.copy()
for k, (nome, m, f, rampa, cortes) in enumerate(pecas):
    if nome in ('brasao', 'fivela'): continue
    vis = ids == k
    for dy, dx, lado in viz:
        # vizinho na direção 'lado' do pixel
        q = np.full((H, W), -2)
        if lado == 'esq': q[:, 1:] = ids[:, :-1]
        if lado == 'dir': q[:, :-1] = ids[:, 1:]
        if lado == 'cima': q[1:] = ids[:-1]
        if lado == 'baixo': q[:-1] = ids[1:]
        fora = vis & (q == -1)
        atras = vis & (q >= 0) & (q < k) & ~np.isin(q, [i for i, p in enumerate(pecas) if p[0] in ('brasao', 'fivela')])
        if lado in ('dir', 'cima'): nova[fora] = IDX[rampa[-1]]
        else: nova[fora] = IDX['O']
        if nome not in ('lamina',): nova[atras] = IDX[rampa[-1]]
img = nova
# oclusão de contato: corpo na grama e costas no tronco
contato = (~cav) & ~arv_total & (np.roll(cav, -1, axis=0) | np.roll(cav, -2, axis=0)) & (Y >= 138)
img[contato] = IDX['E5']
costas = tronco & ~cav & (ndi.binary_dilation(cav, iterations=1)) & (Y < 140)
img[costas] = IDX['B4']

# ---------------------------------------------------------------- 16. moldura do primeiro plano (hastes altas e flores grandes nas bordas)
for x0, y0, alt, inc in [(1, 179, 58, 0.25), (4, 179, 44, -0.2), (7, 179, 50, 0.45), (11, 179, 34, 0.1), (15, 179, 26, -0.3),
                         (3, 179, 66, 0.05), (309, 179, 30, -0.35), (313, 179, 42, -0.15), (317, 179, 36, 0.2)]:
    for k in range(alt):
        xx = int(round(x0 + inc * k * 0.5 * (1 + k / alt))); yy = y0 - k
        if 0 <= xx < W: img[yy, xx] = IDX['E5' if k < alt * 0.7 else 'E4']
        if 0 <= xx + 1 < W and k < alt * 0.6: img[yy, xx + 1] = IDX['E4']
def flor_grande(cx, cy, cl, cb, cc, r=3.2):
    m = disk(cx, cy, r) & ~disk(cx, cy, 0.9)
    put(m, cb); put(m & ((X - cx) - (Y - cy) > 0.5), cl); put(disk(cx, cy, 1.0), cc)
    contorno(disk(cx, cy, r), cb, 'E5')
    put(disk(cx, cy, 1.0), cc)
flor_grande(4, 112, 'FV1', 'FV2', 'O')
flor_grande(14, 128, 'FV1', 'FV2', 'O', r=2.6)
flor_grande(312, 148, 'FB1', 'FB2', 'FA1', r=2.8)
flor_grande(318, 136, 'FB1', 'FB2', 'FA1', r=2.6)

out = RGB[img]
Image.fromarray(out).save(os.path.join(AQUI, 'cena.png'))
Image.fromarray(out).resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(AQUI, 'cena_x4.png'))
# painel cor | cinza | silhueta do ponto focal
cinza = (out.astype(float) @ [0.299, 0.587, 0.114]).astype(np.uint8)
sil = np.where(cav | lamina_m, 0, 235).astype(np.uint8)
pan = np.concatenate([out, np.stack([cinza] * 3, -1), np.stack([sil] * 3, -1)], 1)
Image.fromarray(pan).resize((pan.shape[1] * 2, pan.shape[0] * 2), Image.NEAREST).save(os.path.join(AQUI, 'painel.png'))
np.save(os.path.join(AQUI, 'mascara_foco.npy'), cav)
json.dump({'paleta': {k: list(v) for k, v in PAL.items()}}, open(os.path.join(AQUI, 'paleta.json'), 'w'), indent=0)
print('cores na paleta mestre:', len(PAL), '| cores usadas:', len(np.unique(img)))
