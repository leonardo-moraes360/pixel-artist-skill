#!/usr/bin/env python3
"""g10 — cavaleiro sentado escorado na árvore, campo florido, caminho até a vila e castelo na colina.

Roteiro escolhido: variante 2 de `roteiro.py --seed 210` (diagonal forte, personagem de frente olhando para fora da cena,
entardecer quente em contraluz, paleta análoga fria, personagem grande, caminho entrando pela lateral; detalhe:
natureza tomando conta — trepadeira florida subindo pela espada fincada no chão).

Uso: python -I gerar.py   (escreve miniaturas.png, cena.png, cena_x4.png, ossos_x4.png, painel_x2.png, metricas.json)
"""
import json, math, os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(210)
yy, xx = np.mgrid[0:H, 0:W].astype(float)

# ----------------------------------------------------------------------------------------------------------------------
# Paleta mestre (rampas escuro -> claro). Cores compartilhadas entram uma vez só.
PAL, RAMP = [], {}
def ramp(name, cols):
    ids = []
    for c in cols:
        c = tuple(int(v) for v in c)
        if c not in PAL: PAL.append(c)
        ids.append(PAL.index(c))
    RAMP[name] = ids
    return ids

S = ramp('S', [(52, 42, 82), (76, 60, 106), (106, 80, 128), (148, 102, 142), (204, 132, 140), (240, 180, 146), (255, 224, 170)])
F = ramp('F', [(84, 78, 110), (102, 96, 126), (124, 114, 140), (150, 132, 152)])
V = ramp('V', [(132, 86, 110)])
G = ramp('G', [(12, 48, 50), (16, 74, 64), (22, 104, 76), (32, 136, 88), (52, 166, 98), (92, 198, 114), (150, 226, 136)])
FOG = np.array([160, 140, 156], float)
def mix(a, b, t): return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))
M = ramp('M', [mix(PAL[G[2]], FOG, .62), mix(PAL[G[3]], FOG, .45), mix(PAL[G[4]], FOG, .30)])
P = ramp('P', [(84, 74, 98), (122, 102, 116), (160, 136, 134), (204, 180, 156)])
T = ramp('T', [(30, 22, 40), (52, 38, 56), (78, 56, 70), (108, 80, 88)])
L = ramp('L', [(12, 36, 50), (18, 56, 64), (28, 80, 76), (44, 108, 86), PAL[G[4]], (210, 192, 112)])
A = ramp('A', [(26, 30, 52), (44, 52, 84), (70, 82, 118), (106, 122, 158), (158, 174, 206), (236, 236, 240)])
C = ramp('C', [(44, 26, 72), (70, 40, 108), (102, 60, 148), (140, 92, 186)])
K = ramp('K', [(92, 56, 62), (142, 90, 84), (188, 128, 106), (226, 170, 136)])
HR = ramp('HR', [(84, 40, 40), (132, 70, 50), (180, 110, 64)])
AU = ramp('AU', [(150, 108, 52), (214, 172, 84)])
O = ramp('O', [(18, 16, 34)])[0]
FL = ramp('FL', [(214, 46, 70), (240, 128, 170), (246, 206, 64), (236, 234, 244), (164, 98, 214), (82, 128, 232), (244, 140, 52)])
FL_ESCURAS = [FL[0], FL[4], FL[5], FL[1]]
RIM = S[5]
PALA = np.array(PAL, float)

RAMP_OF = {}
for nm, ids in RAMP.items():
    for k, i in enumerate(ids): RAMP_OF.setdefault(i, (nm, k))
def shift(i, k):
    nm, pos = RAMP_OF[i]; r = RAMP[nm]; return r[int(np.clip(pos + k, 0, len(r) - 1))]

img = np.full((H, W), S[0], int)          # índices na paleta
part = np.zeros((H, W), int)              # id de peça (cavaleiro e objetos), 0 = cenário

def nearest(cols, subset):
    sub = PALA[subset]
    d = ((cols[..., None, :] - sub) ** 2 * [0.3, 0.59, 0.11]).sum(-1)
    return np.array(subset)[d.argmin(-1)]

def levels(s, th):
    return np.searchsorted(np.array(th), s)

LUZ = np.array([-0.70, -0.45, -0.55]); LUZ /= np.linalg.norm(LUZ)       # contraluz: do fundo, à esquerda, baixa
FILL = np.array([0.25, -0.55, 0.80]); FILL /= np.linalg.norm(FILL)      # céu (preenchimento frio, frontal)

def normals(mask, R=None):
    d = ndi.distance_transform_edt(mask)
    if R is None: R = max(d.max(), 1.0)
    dd = np.minimum(d, R); h = np.sqrt(np.maximum(R * R - (R - dd) ** 2, 0))
    h = ndi.gaussian_filter(h, 0.6) * mask
    gy, gx = np.gradient(h)
    n = np.stack([-gx, -gy, np.ones_like(h)], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n

def shade(n, occl=None):
    s = 0.16 + 0.95 * np.maximum(0, n @ LUZ) + 0.42 * np.maximum(0, n @ FILL)
    if occl is not None: s = s - occl
    return s

def poly(pts):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
    return np.array(im, bool)

def ellipse(cx, cy, rx, ry, ang=0.0):
    c, s = math.cos(ang), math.sin(ang)
    u = ((xx - cx) * c + (yy - cy) * s) / rx; v = (-(xx - cx) * s + (yy - cy) * c) / ry
    return u * u + v * v <= 1.0

def capsule(a, b, ra, rb=None):
    rb = ra if rb is None else rb
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; ll = dx * dx + dy * dy + 1e-9
    t = np.clip(((xx - ax) * dx + (yy - ay) * dy) / ll, 0, 1)
    px, py = ax + t * dx, ay + t * dy
    return np.hypot(xx - px, yy - py) <= ra + (rb - ra) * t

def edge_in(m):
    er = ndi.binary_erosion(m, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]])
    return m & ~er

# ----------------------------------------------------------------------------------------------------------------------
# Miniaturas (48x27, só silhueta e 4 valores) dos 4 roteiros
def miniaturas():
    vals = [24, 92, 160, 228]
    def base(): return np.zeros((27, 48), int)
    my, mx = np.mgrid[0:27, 0:48]
    th = []
    # V1: horizonte alto, chão dominante, céu escuro antes da chuva, chão iluminado; cavaleiro médio virado à esquerda
    a = base(); a[:] = 2; a[:8] = 0; a[(my < 8) & (my > 5 - 3 * np.exp(-((mx - 12) / 7.0) ** 2))] = 1  # colina escura
    a[(my >= 8) & (np.abs(my - 8 - (mx - 30) * 0.3) < 1.2) & (mx > 30)] = 3                     # caminho claro
    a[(np.hypot(mx - 33, my - 9) < 6)] = 1; a[(mx >= 33) & (mx <= 34) & (my >= 9) & (my < 16)] = 0  # árvore
    a[(np.hypot(mx - 29, my - 15) < 2.5) | ((mx >= 27) & (mx <= 31) & (my >= 15) & (my <= 19))] = 0  # cavaleiro
    a[(my > 21) & ((mx * 7 + my * 3) % 5 == 0)] = 3; th.append(a)
    # V2: diagonal do caminho entrando pela direita, cavaleiro grande na árvore à direita, contraluz do fundo
    b = base(); b[:] = 3; b[my < 9] = 2
    b[(my >= 14) & (my >= 12 + 4 * np.exp(-((mx - 13) / 9.0) ** 2) * 0 + 0)] = 2
    b[(my >= 5 + 9 * ((mx - 14) / 10.0) ** 2) & (my < 15)] = 1                                   # colina + castelo
    b[(my >= 3) & (my < 6) & (mx >= 11) & (mx <= 17)] = 1
    b[my >= 15] = 2
    b[(my >= 15) & (np.abs(my - (15 + (mx - 18) * 0.3)) < 0.6 + (mx - 18) * 0.06) & (mx > 18)] = 3  # caminho em diagonal
    b[(np.hypot(mx - 40, my - 4) < 9) | (np.hypot(mx - 33, my - 2) < 6)] = 0                      # copa
    b[(mx >= 34) & (mx <= 40) & (my < 23)] = 0                                                    # tronco
    b[(np.hypot(mx - 37, my - 12) < 2.2) | ((mx >= 33) & (mx <= 41) & (my >= 14) & (my <= 21))] = 1  # cavaleiro (meio-escuro)
    b[(mx >= 43) & (mx <= 44) & (my >= 14) & (my <= 21)] = 3                                      # espada clara
    b[(my >= 23)] = 1; b[(my >= 23) & ((mx * 5 + my) % 4 == 0)] = 3; th.append(b)
    # V3: câmera alta, camadas de parallax, cavaleiro pequeno, árvore à direita, luz em manchas
    c = base(); c[:] = 2; c[:4] = 3; c[4:8] = 1; c[8:14] = 2; c[14:20] = 1; c[20:] = 2
    c[(np.hypot(mx - 40, my - 10) < 8)] = 0; c[(np.hypot(mx - 38, my - 10) < 2) | (np.hypot(mx - 43, my - 13) < 1.5)] = 3
    c[(my >= 17) & (my <= 18) & (mx >= 33) & (mx <= 34)] = 0; th.append(c)
    # V4: perfil puro, cavaleiro pequeno, diagonal, luz da direita, pétalas em movimento para o castelo
    d = base(); d[:] = 1; d[my < 10] = 0; d[(my >= 10)] = 2
    d[(np.hypot(mx - 6, my - 6) < 7)] = 1; d[(my >= 12) & (np.abs(my - 12 - (48 - mx) * 0.25) < 1)] = 3
    d[(mx >= 30) & (mx <= 31) & (my >= 16) & (my <= 20)] = 0; d[(np.hypot(mx - 30, my - 15) < 1.3)] = 0
    d[((mx * 3 + my * 7) % 11 == 0) & (my < 16) & (mx > 12) & (mx < 32)] = 3; th.append(d)
    sc, gap = 4, 8
    canvas = Image.new('RGB', (4 * 48 * sc + 5 * gap, 27 * sc + 2 * gap + 12), (40, 40, 48))
    dr = ImageDraw.Draw(canvas)
    for i, t in enumerate(th):
        g = np.array(vals)[t].astype(np.uint8)
        im = Image.fromarray(g, 'L').convert('RGB').resize((48 * sc, 27 * sc), Image.NEAREST)
        x0 = gap + i * (48 * sc + gap); canvas.paste(im, (x0, gap + 12))
        dr.text((x0, 2), f'V{i + 1}' + (' (escolhida)' if i == 1 else ''), fill=(230, 230, 230))
    canvas.save(os.path.join(OUT, 'miniaturas.png'))

# ----------------------------------------------------------------------------------------------------------------------
# 1. Céu: gradiente quantizado com xadrez só nas transições; brilho do sol baixo atrás do vale
SUN = (176, 86)
def sky():
    t = np.clip(yy / 92, 0, 1)
    f = 0.25 + 4.1 * t ** 1.35
    ds = np.hypot((xx - SUN[0]) / 1.7, yy - SUN[1])
    f = f + 1.8 * np.exp(-ds / 26)
    f = np.clip(f, 0, 6)
    fl = np.floor(f); fr = f - fl
    chk = ((xx + yy) % 2 == 0)
    grad = np.abs(np.gradient(f, axis=0)) + np.abs(np.gradient(f, axis=1))
    win = np.clip(0.5 * grad, 0.02, 0.08)      # faixa de xadrez com ~1–2 linhas, larga só onde o gradiente é rápido
    lev = np.where(np.abs(fr - 0.5) < win, np.where(chk, fl + 1, fl), np.round(f)).astype(int)
    lev = np.clip(lev, 0, 6)
    out = np.array(S)[lev]
    # nuvens longas, iluminadas por baixo
    for (cx, cy, rx, ry) in [(60, 22, 40, 2.6), (128, 13, 30, 2.0), (36, 52, 26, 1.8), (150, 40, 34, 2.2), (110, 62, 22, 1.6), (22, 68, 26, 1.6), (302, 67, 26, 1.7), (160, 71, 16, 1.2)]:
        ny = cy + 1.2 * np.sin(xx / 7 + cx)
        m = ((xx - cx) / rx) ** 2 + ((yy - ny) / ry) ** 2 <= 1
        m &= (yy < 80)
        cl = np.clip(lev - 1, 0, 6)
        out = np.where(m, np.array(S)[cl], out)
        bot = m & ~np.roll(m, -1, 0)
        rimlev = np.clip(lev + 1, 0, 6)
        out = np.where(bot, np.array(S)[rimlev], out)
    sun = np.hypot(xx - SUN[0], yy - SUN[1])
    out = np.where(sun <= 7.5, S[6], out)
    return out, f

# ----------------------------------------------------------------------------------------------------------------------
def build():
    global img
    skyimg, skyf = sky(); img[:] = skyimg

    # 2. Serra distante (só silhueta, 1 tom + borda quente perto do sol)
    ridge_y = 84 + 2.5 * np.sin(xx[0] / 23.0) + 1.6 * np.sin(xx[0] / 8.5 + 1) + 1.5 * np.sin(xx[0] / 41 + 2)
    ridge = yy >= ridge_y[None, :]
    img[ridge] = F[3]
    top = edge_in(ridge) & (yy < ridge_y[None, :] + 1) & (np.hypot(xx - SUN[0], yy - SUN[1]) < 60)
    img[top] = S[4]

    # 3. Colina com castelo (2 tons + aresta quente, sem textura pixel a pixel)
    hx = xx[0]
    hill_y = 44 + 46 * ((hx - 88) / 60.0) ** 2 + 1.2 * np.sin(hx / 6.0) + 0.8 * np.sin(hx / 3.1)
    hill = yy >= hill_y[None, :]
    img[hill] = F[1]
    lit = hill & (xx > 88 + (yy - 44) * 0.15) & (yy < hill_y[None, :] + 6 + (xx - 88) * 0.08)
    img[lit] = F[2]
    for k, yb in enumerate([62, 74]):           # socalcos / divisas de campo na encosta
        cur = np.abs(yy - (yb + 0.08 * (xx - 88) + 3 * np.sin(xx / 13 + k))) < 0.5
        img[cur & hill & (yy > hill_y[None, :] + 2)] = F[2] if k == 0 else F[0]
    ridge_hill = edge_in(hill) & ~np.roll(hill, -1, 0) & (xx > 92)
    img[ridge_hill & (yy < 92)] = S[4]

    # castelo
    cast = np.zeros((H, W), int)  # 1 corpo, 2 lado de sombra, 3 lado de luz
    def block(x0, x1, y0, y1, merl=True):
        cast[y0:y1, x0:x1] = 1
        cast[y0:y1, x0:x0 + 1] = 2
        cast[y0:y1, x1 - 1:x1] = 3
        if merl:
            for x in range(x0, x1, 2): cast[y0 - 2:y0, x] = 1 if x < x1 - 1 else 3
    block(66, 110, 36, 47)
    block(63, 71, 26, 47); block(104, 112, 27, 47)
    block(80, 96, 17, 37); block(91, 96, 11, 17, merl=False)
    cast[8:11, 92:95] = 3; cast[11, 93] = 1                     # telhadinho do torreão
    cast[3:8, 93] = 2                                          # mastro
    img[cast == 1] = F[2]; img[cast == 2] = F[1]; img[cast == 3] = F[3]
    img[3:5, 94:97] = V[0]                                     # flâmula
    for (x, y) in [(67, 32), (108, 33), (84, 24), (90, 24), (87, 29), (75, 40), (99, 40)]:
        img[y:y + 2, x] = F[1]                                 # seteiras
    img[41:47, 86:90] = F[1]                                   # portão
    capb = (cast == 3) & ~np.roll(cast > 0, 1, 0)
    img[capb & (xx > 103)] = S[4]

    # 4. Vila no pé da colina (2 tons por telhado + paredes claras + janelas quentes)
    vila = [(96, 3, 92), (101, 5, 93), (108, 4, 91), (114, 6, 94), (122, 4, 92), (127, 5, 95), (134, 4, 93), (140, 5, 95),
            (88, 4, 94), (146, 4, 96), (118, 3, 97)]
    for (x0, w, yb) in vila:
        img[yb - 3:yb, x0:x0 + w] = F[3]
        img[yb - 3:yb, x0:x0 + 1] = F[2]
        rh = (w + 1) // 2
        for r in range(rh):
            xa, xb = x0 - 1 + r, x0 + w - r
            if xb <= xa: break
            mid = (xa + xb) / 2.0
            for x in range(xa, xb + 1):
                img[yb - 4 - r, x] = V[0] if x < mid else S[4]
        if w >= 4: img[yb - 2, x0 + w - 2] = S[6]
    # campanário
    img[84:93, 131:133] = F[3]; img[84:93, 131] = F[2]; img[81:84, 131:133] = V[0]; img[80, 132] = V[0]; img[88, 132] = S[6]

    # ------------------------------------------------------------------------------------------------------------------
    # 5. Chão: campo contínuo da linha do horizonte até a frente, em níveis de G calculados em float
    horizon = np.minimum(ridge_y, np.where(hill_y < 96, np.maximum(hill_y, 0), 999))
    g_top = np.full(W, 92.0)
    # base do chão: o que ainda é céu/serra/colina abaixo de y_chao vira chão
    y_chao = 91 + 1.2 * np.sin(hx / 17.0) + 0.8 * np.sin(hx / 5.3)
    ground = yy >= y_chao[None, :]
    # a vila fica por cima do chão: preserve as casas
    vila_m = np.zeros((H, W), bool)
    for (x0, w, yb) in vila: vila_m[yb - 4 - (w + 1) // 2:yb, x0 - 1:x0 + w + 1] = True
    vila_m[80:93, 131:133] = True
    ground &= ~vila_m | (yy >= 97)

    u = np.clip((yy - 90) / 90.0, 0, 1)                       # 0 no horizonte, 1 na borda de baixo
    fog = 0.62 * (1 - u) ** 2.0
    g = 2.7 + 0.9 * u                                         # perto mais claro (frente iluminada pela luz rasante)
    # retalhos de campo com divisas e sulcos convergindo para o fundo (só no meio-fundo)
    ang = (xx - 150) / np.maximum(yy - 80, 1)
    pid = (np.floor(ang / 4.5).astype(int) + 50) * 7 + np.floor(np.log(np.maximum(yy - 86, 1)) / 0.36).astype(int)
    offs = rng.choice([-0.9, -0.3, 0.3, 0.8], size=4000)
    patch_w = np.clip((124 - yy) / 20.0, 0, 1)
    g += offs[pid % 4000] * patch_w
    # sebes: 1 px nas divisas entre retalhos (horizontais por profundidade e diagonais convergindo)
    divisa = (pid != np.roll(pid, 1, 0)) | ((pid != np.roll(pid, 1, 1)) & (yy > 103))
    tracejado = ndi.gaussian_filter(rng.normal(size=(H, W)), (0.5, 4.0)) > -0.05
    sebe = divisa & (yy < 116) & (yy > 95) & tracejado
    g -= 1.8 * sebe
    # grupos de árvores sobre as sebes, 2–3 px, lado de luz à esquerda
    r_t = np.random.default_rng(2103)
    cand = np.argwhere(sebe & (yy < 112) & (xx < 205))
    tree_m = np.zeros((H, W), bool); tree_lit = np.zeros((H, W), bool)
    for (y, x) in cand[r_t.choice(len(cand), size=min(len(cand), 22), replace=False)]:
        rr = 1.0 + 1.4 * (y - 94) / 18.0
        m = ellipse(x, y - rr * 0.6, rr * 1.2, rr) 
        tree_m |= m; tree_lit |= m & (xx < x) & (yy < y - rr * 0.4)
    # textura de tufos: célula maior perto, densidade decrescendo com a distância
    nz1 = ndi.gaussian_filter(rng.normal(size=(H, W)), 1.0); nz1 /= nz1.std()
    nz2 = ndi.gaussian_filter(rng.normal(size=(H, W)), 2.2); nz2 /= nz2.std()
    amp = np.clip((u - 0.12) / 0.88, 0, 1)
    g += amp * (0.55 * nz1 * amp + 0.45 * nz2)

    # 6. Caminho: entra pela lateral direita e estreita em diagonal até a vila
    def bez(t):
        p0, p1, p2, p3 = np.array([336, 136.]), np.array([250, 118.]), np.array([175, 112.]), np.array([118, 97.])
        return ((1 - t) ** 3)[:, None] * p0 + (3 * (1 - t) ** 2 * t)[:, None] * p1 + (3 * (1 - t) * t * t)[:, None] * p2 + (t ** 3)[:, None] * p3
    ts = np.linspace(0, 1, 400); cp = bez(ts)
    wp = 22 * (1 - ts) ** 1.4 + 1.4
    path = np.zeros((H, W), bool); pdist = np.full((H, W), 9.0); pfar = np.zeros((H, W))
    for (px, py), w, t in zip(cp, wp, ts):
        e = ((xx - px) / (w / 2)) ** 2 + ((yy - py) / max(w / 5.5, 0.6)) ** 2
        new = (e <= 1) & ~path
        pdist = np.where(e <= 1, np.minimum(pdist, e), pdist)
        pfar = np.where(new, t, pfar)
        path |= e <= 1
    path &= ground

    # sombras projetadas no chão (contraluz baixo à esquerda: sombras longas para a frente e para a direita)
    sh_tree = poly([(220, 149), (262, 149), (330, 171), (330, 186), (296, 186)])
    sh_knight = poly([(214, 152), (254, 150), (292, 172), (262, 178), (226, 166)])
    sh_helm = ellipse(282, 162, 7, 2.5, 0.35)
    sh_sword = capsule((203, 158), (224, 171), 1.3)
    sombra = sh_tree | sh_knight | sh_helm | sh_sword
    # contato: grama sob o corpo e as raízes mais escura (aplicado depois dos objetos via máscara)
    sh_edge = sombra & ~ndi.binary_erosion(sombra)
    g -= 2.0 * (sombra & ~sh_edge) + 1.0 * sh_edge

    # arbustos e sebes do meio-campo (volume com lado de luz à esquerda, contraluz)
    bushes = [(30, 126, 7, 4.5), (44, 124, 5, 3.5), (150, 116, 6, 3.5), (10, 138, 8, 5.5), (176, 128, 6, 4), (190, 112, 4, 2.5),
              (64, 112, 4, 2.4), (20, 106, 3, 1.8), (160, 104, 3, 1.6), (52, 102, 2.5, 1.4)]
    bush_m = np.zeros((H, W), bool)
    for (bx, by, rx, ry) in bushes:
        m = ellipse(bx, by - ry * 0.4, rx, ry) & (yy <= by + 1)
        n = normals(m, R=min(rx, ry))
        s = shade(n)
        cl = np.clip(ndi.gaussian_filter(rng.normal(size=(H, W)), 0.8), -1, 1) * 0.25 * (rx > 4)
        lv = np.clip((s + cl - 0.08) * 7.0, 0, 5.5)
        g = np.where(m, lv, g); bush_m |= m
        # sombra do arbusto à frente-direita
        shb = ellipse(bx + rx * 0.7, by + 1.2, rx * 0.9, max(ry * 0.35, 0.8), 0.25) & ~m & (yy > by)
        g -= 1.3 * shb

    # cerca ao longo do caminho, diminuindo com a distância (continuidade entre planos)
    cerca = []
    for t in np.linspace(0.16, 0.70, 11):
        i = int(t * 399); px, py = cp[i]; w = wp[i]
        hp = 1 + int(round(9 * (1 - t) ** 1.6))
        cerca.append((int(round(px)), int(round(py - w / 5.5 - 1)), hp, t))

    # quantização do chão: G (perto) -> M e F (névoa crescendo continuamente com a distância)
    gcol_lo = np.array([PAL[i] for i in G], float)
    gg = np.clip(g, 0, 6); i0 = np.floor(gg).astype(int); i1 = np.minimum(i0 + 1, 6); tt = (gg - i0)[..., None]
    col = gcol_lo[i0] * (1 - tt) + gcol_lo[i1] * tt
    col = col * (1 - fog[..., None]) + FOG * fog[..., None]
    subset = G + M + [F[2], F[3]]
    q = nearest(col, subset)
    # campos distantes: tom de cada retalho escolhido na rampa de névoa (mais claro e frio quanto mais longe),
    # sebes 1 tom abaixo; mistura com o prado calculado numa faixa de transição (y 108–118) por limiar disperso
    far_ids = np.array([M[0], M[1], M[2], G[3], G[4]])
    ulab, inv = np.unique(pid, return_inverse=True); inv = inv.reshape(H, W)
    ycen = ndi.mean(yy, labels=inv, index=np.arange(len(ulab)))[inv]          # profundidade do retalho (constante nele)
    basei = 0.5 + 1.6 * np.clip((ycen - 92) / 22.0, 0, 1)
    pk = 0.55 * np.sign(offs[pid % 4000])
    fi = basei + pk - 1.0 * sebe
    fi = np.where(tree_m, np.where(tree_lit, basei, basei - 1.2), fi)
    fi = np.clip(np.round(fi), 0, 3).astype(int)
    use_far = (ycen < 111) & (yy < 118) & ~bush_m
    q = np.where(use_far, far_ids[fi], q)
    img[ground] = q[ground]

    # caminho em float: sulcos de roda e pedras perto, liso adiante, névoa contínua
    pl = 2.0 + 0.6 * (1 - pdist) - 1.2 * ((np.abs(pdist - 0.30) < 0.06) & (pfar < 0.55)) \
         + 0.3 * ndi.gaussian_filter(rng.normal(size=(H, W)), 0.7) * (pfar < 0.45)
    pl -= 1.7 * (sombra & path)
    pc = np.array([PAL[i] for i in P], float)
    pp = np.clip(pl, 0, 3); j0 = np.floor(pp).astype(int); j1 = np.minimum(j0 + 1, 3); tj = (pp - j0)[..., None]
    pcol = pc[j0] * (1 - tj) + pc[j1] * tj
    pfog = 0.75 * (1 - np.clip((yy - 90) / 50.0, 0, 1)) ** 1.5
    pcol = pcol * (1 - pfog[..., None]) + np.array([196, 160, 160.]) * pfog[..., None]
    qp = nearest(pcol, P + [F[3], S[4]])
    img[path] = qp[path]
    stones = path & (rng.random((H, W)) < 0.025) & (pfar < 0.35) & (pdist < 0.8)
    img[stones] = P[3]

    # cerca (postes e travessas), contorno só onde ainda é segundo plano
    for k, (px, py, hp, t) in enumerate(cerca):
        near = t < 0.45
        cb, cl_ = (T[1], T[3]) if near else ((F[0], F[3]) if t > 0.7 else (M[0], P[2]))
        img[py - hp + 1:py + 1, px] = cl_
        if hp >= 5: img[py - hp + 1:py + 1, px + 1] = cb
        if k + 1 < len(cerca):
            qx, qy, qh, _ = cerca[k + 1]
            for frac in ([0.35, 0.8] if hp >= 4 else [0.6]):
                ya, yb2 = py - (hp - 1) * frac, qy - (qh - 1) * frac
                for x in range(min(px, qx) + 1, max(px, qx)):
                    tt2 = (x - px) / (qx - px) if qx != px else 0
                    img[int(round(ya + (yb2 - ya) * tt2)), x] = cb if near else cl_

    # lâminas de grama por cima (tamanho e densidade decrescentes com a distância), pontas com luz de recorte
    def blades(ymin, ymax, dens, mask_ok=None, bright_only=False):
        out = []
        for _ in range(int(dens)):
            x = int(rng.integers(0, W)); y = int(rng.integers(ymin, ymax))
            uu = (y - 90) / 90.0
            if rng.random() > uu ** 0.9: continue
            hb = 1 + int(round(4.4 * max(uu - 0.15, 0) ** 1.4 + rng.random() * 1.2 * uu))
            out.append((x, y, hb, uu))
        return out
    bl = blades(103, 180, 5200)
    for (x, y, hb, uu) in bl:
        if not ground[y, x] or path[y, x] and uu < 0.5: continue
        if part[y, x]: continue
        lean = rng.choice([-1, 0, 0, 1])
        base_i = img[y, x]
        if base_i not in RAMP['G'] and base_i not in RAMP['M']: base_i = G[3]
        insh = sombra[y, x]
        for k in range(hb):
            yk = y - k; xk = x + (lean if k >= hb - 1 and hb >= 3 else 0)
            if yk < 0 or not (0 <= xk < W): break
            if k == hb - 1 and hb >= 2:
                c = shift(base_i, 1 if insh else 2)
            elif k == 0 and hb >= 3:
                c = shift(base_i, -1)
            else:
                c = shift(base_i, 1)
            img[yk, xk] = c

    # flores do meio-campo: 1 px adiante, 2 px no meio (mesmo motivo da frente, menor com a distância)
    for _ in range(900):
        x = int(rng.integers(0, W)); y = int(rng.integers(104, 152))
        if not ground[y, x] or path[y, x] or bush_m[y, x]: continue
        if 192 <= x <= 213 and 108 <= y <= 160: continue      # deixa a trepadeira da espada ler
        uu = (y - 90) / 90.0
        if rng.random() > (uu - 0.1) * 1.4: continue
        c = int(rng.choice(FL if not sombra[y, x] else FL_ESCURAS))
        if y < 118:
            c = nearest(np.array([[*(np.array(PAL[c]) * 0.55 + FOG * 0.45)]]), FL + M + [F[3], P[3]])[0]
            img[y, x] = c
        elif y < 136:
            img[y, x] = c
            if rng.random() < 0.5: img[y, x + 1 if x + 1 < W else x] = c
        else:
            img[y, x] = c; img[y - 1, x] = c if rng.random() < 0.5 else img[y - 1, x]
            if x + 1 < W: img[y, x + 1] = c
    return ground, path, sombra, cerca, bush_m

# ----------------------------------------------------------------------------------------------------------------------
# 7. Árvore (segundo plano): tronco cilíndrico com casca, raízes, galhos e copa em aglomerados
def tree():
    trunk = poly([(204, 153), (214, 150), (221, 141), (224, 118), (225, 92), (227, 70), (221, 52), (214, 40), (222, 38),
                  (232, 56), (240, 52), (250, 30), (258, 32), (252, 56), (256, 76), (257, 104), (258, 132), (264, 145),
                  (276, 150), (286, 154), (270, 155), (250, 154), (230, 155)])
    # galhos
    trunk |= capsule((236, 60), (206, 30), 3.2, 2.2) | capsule((250, 50), (282, 20), 3.5, 2.4) | capsule((242, 58), (244, 18), 3.0, 2.0)
    trunk |= capsule((282, 20), (300, 10), 2.4, 1.6) | capsule((206, 30), (196, 22), 2.2, 1.5)
    # normal cilíndrica por linha
    tn = np.zeros((H, W, 3)); tn[..., 2] = 1
    for y in range(H):
        xs = np.where(trunk[y])[0]
        if len(xs) == 0: continue
        segs = np.split(xs, np.where(np.diff(xs) > 1)[0] + 1)
        for sg in segs:
            a, b = sg[0], sg[-1]; c = (a + b) / 2; hw = max((b - a) / 2, 0.5)
            nx = np.clip((sg - c) / (hw + 0.5), -0.97, 0.97)
            tn[y, sg, 0] = nx; tn[y, sg, 1] = -0.15; tn[y, sg, 2] = np.sqrt(1 - nx ** 2)
    tn /= np.linalg.norm(tn, axis=-1, keepdims=True)
    s = shade(tn)
    # oclusão pela copa no alto do tronco
    s -= 0.18 * np.clip((78 - yy) / 20.0, 0, 1)
    bark = ndi.gaussian_filter(rng.normal(size=(H, W)), (3.0, 0.5))
    s += 0.10 * np.sign(bark) * (np.abs(bark) > 0.25)
    lv = levels(s, [0.26, 0.40, 0.62])
    out = np.array(T)[np.clip(lv, 0, 3)]
    out = np.where(s > 0.80, RIM, out)
    # sulcos verticais da casca (T[0]) quebrados
    sulcos = (np.abs(np.sin(xx * 1.3 + 2.0 * np.sin(yy / 9.0))) > 0.93) & (rng.random((H, W)) > 0.25) & (yy > 62)
    out = np.where(sulcos & (s < 0.62), T[0], out)
    for (kx, ky) in [(240, 92), (232, 128)]:           # nós
        kn = ellipse(kx, ky, 2.2, 3)
        out = np.where(kn & trunk, T[0], out); out = np.where(ellipse(kx - 1, ky - 1, 1, 1.2) & trunk, T[2], out)
    return trunk, out

def canopy():
    blobs = []
    r2 = np.random.default_rng(2101)
    for _ in range(26):
        cx = r2.uniform(196, 330); cy = r2.uniform(-12, 52 - (cx < 215) * 10)
        r = r2.uniform(9, 17)
        blobs.append((cx, cy, r))
    blobs += [(214, 34, 10), (205, 22, 9), (300, 52, 12), (270, 58, 10), (246, 52, 10), (226, 46, 8)]
    mac = np.zeros((H, W), bool)
    for (cx, cy, r) in blobs: mac |= ellipse(cx, cy, r, r * 0.8)
    mac &= ~ellipse(232, 4, 4, 3) & ~ellipse(268, 30, 3, 2.5) & ~ellipse(300, 20, 3, 2)   # buracos de céu
    nmac = normals(mac, R=14)
    smac = shade(nmac)
    # aglomerados de folhas (3–5 px) com normal própria
    cl = np.zeros((H, W)); have = np.zeros((H, W), bool)
    pts = np.argwhere(mac)
    pick = pts[r2.choice(len(pts), size=len(pts) // 16, replace=False)]
    for (y, x) in pick:
        rr = r2.uniform(2.2, 3.4)
        y0, y1, x0, x1 = max(0, int(y - 4)), min(H, int(y + 5)), max(0, int(x - 4)), min(W, int(x + 5))
        sy, sx = np.mgrid[y0:y1, x0:x1]
        d2 = ((sx - x) ** 2 + (sy - y) ** 2) / rr ** 2
        m = d2 <= 1
        nz = np.sqrt(np.clip(1 - d2, 0, 1))
        nxv = (sx - x) / rr; nyv = (sy - y) / rr
        n = np.stack([nxv, nyv, nz + 0.3], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
        v = 0.16 + 0.95 * np.maximum(0, n @ LUZ) + 0.42 * np.maximum(0, n @ FILL)
        sub = cl[y0:y1, x0:x1]; hv = have[y0:y1, x0:x1]
        sub[m] = v[m]; hv[m] = True
    s = np.where(have, 0.55 * smac + 0.45 * cl, smac - 0.05)
    s -= 0.12 * np.clip((yy - 40) / 30.0, 0, 1)     # base da copa mais fechada
    lv = levels(s, [0.30, 0.40, 0.52, 0.66])
    out = np.array(L[:5])[np.clip(lv, 0, 4)]
    # aresta de luz dourada só na borda voltada para o sol (esquerda/alto)
    e = edge_in(mac)
    lado_luz = e & (nmac @ LUZ > 0.15)
    out = np.where(lado_luz, L[5], out)
    out = np.where(e & (nmac @ LUZ <= -0.2) & (yy > 30), L[0], out)
    # folhas penduradas sob a copa
    hang = np.zeros((H, W), bool)
    for _ in range(22):
        x = int(r2.uniform(200, 320)); col = np.where(mac[:, x])[0]
        if len(col) == 0: continue
        yb = col.max(); ln = int(r2.integers(1, 3))
        hang[yb + 1:yb + 1 + ln, x] = True
    out = np.where(hang & ~mac, L[1], out)
    return mac | hang, out

# ----------------------------------------------------------------------------------------------------------------------
# 8. Cavaleiro: esqueleto em 3D (x, y, z para a câmera), projetado com câmera levemente acima
HEAD = 14  # px por cabeça; cânone de 7,5 cabeças -> 105 px em pé
def proj(p): return (p[0], p[1] + 0.4 * p[2])
J = {
    'topo': (236, 95, -1), 'cabeca': (236, 102, -1), 'queixo': (237, 109, -1), 'fossa': (234, 113, -2),
    'peito': (233, 125, 0), 'pelve': (232, 146, 4),
    'ombro_d': (219, 117, 0), 'ombro_e': (247, 118, -1),
    'cotovelo_d': (227, 122, 18), 'pulso_d': (214, 124, 24), 'mao_d': (212, 134, 25),
    'cotovelo_e': (257, 136, -1), 'pulso_e': (260, 142, 12), 'mao_e': (263, 146, 20),
    'quadril_d': (225, 146, 4), 'joelho_d': (219, 124, 20), 'tornozelo_d': (217, 145, 29.2), 'pe_d': (216, 147, 41),
    'quadril_e': (239, 146, 4), 'joelho_e': (263, 147, 19), 'tornozelo_e': (245, 147, 33), 'pe_e': (251, 149, 44),
}
BONES = [('topo', 'cabeca'), ('cabeca', 'queixo'), ('queixo', 'fossa'), ('fossa', 'peito'), ('peito', 'pelve'),
         ('fossa', 'ombro_d'), ('fossa', 'ombro_e'), ('ombro_d', 'cotovelo_d'), ('cotovelo_d', 'pulso_d'), ('pulso_d', 'mao_d'),
         ('ombro_e', 'cotovelo_e'), ('cotovelo_e', 'pulso_e'), ('pulso_e', 'mao_e'), ('pelve', 'quadril_d'), ('pelve', 'quadril_e'),
         ('quadril_d', 'joelho_d'), ('joelho_d', 'tornozelo_d'), ('tornozelo_d', 'pe_d'),
         ('quadril_e', 'joelho_e'), ('joelho_e', 'tornozelo_e'), ('tornozelo_e', 'pe_e')]
P2 = {k: proj(v) for k, v in J.items()}

def draw_part(pid, mask, ramp_ids, th, occl=None, R=None, extra=None):
    """Sombreia a área visível da peça pelo campo de normais e quantiza na rampa da peça."""
    m = mask.copy()
    n = normals(m, R=R)
    s = shade(n, occl)
    if extra is not None: s = s + extra
    lv = np.clip(levels(s, th), 0, len(ramp_ids) - 1)
    col = np.array(ramp_ids)[lv]
    # contorno interno contra peças já desenhadas (separação entre peças do mesmo material)
    behind = (part > 0) & (part != pid)
    e = edge_in(m) & ndi.binary_dilation(behind, structure=[[0, 1, 0], [1, 1, 1], [0, 1, 0]]) & ~edge_in(np.ones_like(m))
    col = np.where(e, ramp_ids[0] if len(ramp_ids) < 5 else ramp_ids[1], col)
    img[m] = col[m]; part[m] = pid
    return m, s

TH_A = [0.20, 0.30, 0.42, 0.56, 0.92]
TH_C = [0.30, 0.44, 0.66]
TH_K = [0.30, 0.45, 0.68]
TH_T = [0.28, 0.44, 0.66]

def knight():
    p = P2; pid = iter(range(10, 99))
    reg = {}
    # tronco (couraça)
    torso = poly([(219, 115), (248, 116), (251, 124), (245, 139), (244, 148), (221, 148), (220, 139), (216, 124)])
    reg['couraca'] = draw_part(next(pid), torso, A, TH_A, R=9)
    # sobreveste violeta com emblema dourado
    tab = poly([(227, 114), (241, 114), (242, 147), (226, 147)])
    reg['sobreveste'] = draw_part(next(pid), tab, C, TH_C, R=6)
    for x in (230, 237):
        img[121:139, x] = np.where(part[121:139, x] > 0, C[0], img[121:139, x])
        img[121:137, x - 1] = np.where(part[121:137, x - 1] > 0, C[3], img[121:137, x - 1])
    img[141:147, 227] = C[3]
    img[123:126, 233] = AU[1]; img[124, 232:235] = AU[1]; img[126, 233] = AU[0]   # sol dourado no peito
    # cinto
    belt = (yy >= 139) & (yy <= 140) & torso
    img[belt] = T[2]; img[belt & (yy == 140)] = T[1]; img[139:141, 233:235] = AU[1]
    # braço esquerdo (lado direito da imagem), atrás da perna esquerda
    ua_e = capsule(p['ombro_e'], p['cotovelo_e'], 4.0, 3.4)
    reg['braco_e'] = draw_part(next(pid), ua_e, A, TH_A)
    pa_e = ellipse(p['ombro_e'][0] + 2, p['ombro_e'][1] + 1, 7, 5, 0.25)
    reg['ombreira_e'] = draw_part(next(pid), pa_e, A, TH_A, R=4)
    for k in range(2):
        lame = edge_in(ellipse(p['ombro_e'][0] + 2, p['ombro_e'][1] + 3 + 2 * k, 6.5, 4, 0.25)) & pa_e & (yy > p['ombro_e'][1] + 2 + 2 * k)
        img[lame] = A[1]
    # gorjal e cabeça
    gor = ellipse(235, 112, 6, 3.2)
    reg['gorjal'] = draw_part(next(pid), gor, A, TH_A, R=3)
    head = ellipse(236.5, 102, 5.6, 7.2, 0.12)
    reg['cabeca'] = draw_part(next(pid), head, K, TH_K, R=5)
    hair = head & ((yy < 98.9 + 0.3 * (xx - 236)) | ((xx < 234) & (yy < 104.5)))
    nh = normals(head, R=5); sh_ = shade(nh)
    img[hair] = np.array(HR)[np.clip(levels(sh_, [0.34, 0.55]), 0, 2)][hair]
    img[hair & edge_in(head) & (sh_ > 0.62)] = RIM
    beard = head & (yy >= 106.5) & ~((yy <= 107.5) & (xx >= 238) & (xx <= 240))
    img[beard] = np.where(sh_[beard] > 0.5, HR[1], HR[0])
    # rosto em 3/4 virado para a direita (olha para fora da cena), olhos na metade da cabeça
    img[102, 237] = O; img[102, 240] = O
    img[100, 236:238] = HR[0]; img[100, 240:242] = HR[0]          # sobrancelhas
    img[103, 241] = K[3]; img[104:106, 242] = K[1]; img[105, 241] = K[1]   # nariz: dorso claro, sombra embaixo
    img[107, 238:240] = K[0]                                      # boca
    img[102:105, 232] = K[1]; img[103, 233] = K[2]                # orelha
    # saia da sobreveste caída entre as pernas
    skirt = poly([(225, 145), (241, 145), (245, 158), (238, 160), (229, 160), (222, 158)])
    reg['saia'] = draw_part(next(pid), skirt, C, TH_C, R=5)
    for x0 in (229, 235, 240):
        fold = capsule((x0, 147), (x0 + (x0 - 233) * 0.3, 159), 0.5) & skirt
        img[fold] = C[0]
    # perna esquerda (deitada para fora)
    th_e = capsule(p['quadril_e'], p['joelho_e'], 5.0, 4.4)
    reg['coxa_e'] = draw_part(next(pid), th_e, A, TH_A)
    sh_e = capsule(p['joelho_e'], p['tornozelo_e'], 3.8, 3.0)
    reg['canela_e'] = draw_part(next(pid), sh_e, A, TH_A)
    kn_e = ellipse(*p['joelho_e'], 4.2, 3.8)
    reg['joelheira_e'] = draw_part(next(pid), kn_e, A, TH_A, R=3.5)
    ft_e = capsule(p['tornozelo_e'], p['pe_e'], 3.0, 2.4)
    reg['pe_e'] = draw_part(next(pid), ft_e, A, TH_A)
    # antebraço e mão esquerdos sobre o joelho
    fa_e = capsule(p['cotovelo_e'], p['pulso_e'], 3.3, 3.0)
    reg['antebraco_e'] = draw_part(next(pid), fa_e, A, TH_A)
    hd_e = capsule(p['pulso_e'], p['mao_e'], 2.8, 2.4)
    reg['mao_e'] = draw_part(next(pid), hd_e, T, TH_T)
    # perna direita (joelho erguido, escorço da coxa)
    th_d = capsule(p['quadril_d'], p['joelho_d'], 5.8, 4.8)
    reg['coxa_d'] = draw_part(next(pid), th_d, A, TH_A)
    sh_d = capsule(p['joelho_d'], p['tornozelo_d'], 4.0, 3.2)
    reg['canela_d'] = draw_part(next(pid), sh_d, A, TH_A)
    kn_d = ellipse(*p['joelho_d'], 4.4, 4.0)
    reg['joelheira_d'] = draw_part(next(pid), kn_d, A, TH_A, R=3.5)
    img[int(p['joelho_d'][1]) - 2, int(p['joelho_d'][0]) - 2] = A[5]     # brilho especular pontual
    ft_d = capsule(p['tornozelo_d'], p['pe_d'], 3.2, 2.6)
    reg['pe_d'] = draw_part(next(pid), ft_d, A, TH_A)
    # braço direito: cotovelo apoiado no joelho, antebraço sobre ele, mão caída
    ua_d = capsule(p['ombro_d'], p['cotovelo_d'], 4.0, 3.4)
    reg['braco_d'] = draw_part(next(pid), ua_d, A, TH_A)
    pa_d = ellipse(p['ombro_d'][0] - 2, p['ombro_d'][1] + 1, 7, 5, -0.25)
    reg['ombreira_d'] = draw_part(next(pid), pa_d, A, TH_A, R=4)
    img[int(p['ombro_d'][1]) - 2, int(p['ombro_d'][0]) - 4] = A[5]
    for k in range(2):
        lame = edge_in(ellipse(p['ombro_d'][0] - 2, p['ombro_d'][1] + 3 + 2 * k, 6.5, 4, -0.25)) & pa_d & (yy > p['ombro_d'][1] + 2 + 2 * k)
        img[lame] = A[1]
    fa_d = capsule(p['cotovelo_d'], p['pulso_d'], 3.4, 3.0)
    reg['antebraco_d'] = draw_part(next(pid), fa_d, A, TH_A)
    hd_d = capsule(p['pulso_d'], p['mao_d'], 2.8, 2.2)
    reg['mao_d'] = draw_part(next(pid), hd_d, T, TH_T)
    return reg

def sword_and_helm():
    # espada fincada no chão, levemente inclinada; trepadeira florida subindo pela lâmina
    base = np.array([202.0, 158.0]); up = np.array([-0.08, -1.0]); up /= np.linalg.norm(up)
    guard = base + up * 34; pomo = base + up * 43
    blade = capsule(tuple(base), tuple(guard), 1.7, 2.0)
    side = (xx - (base[0] + (yy - base[1]) * (up[0] / up[1]))) < 0
    img[blade & side] = A[4]; img[blade & ~side] = A[3]
    img[edge_in(blade) & ~side] = A[1]
    part[blade] = 90
    gd = capsule((guard[0] - 5, guard[1] + 0.6), (guard[0] + 5, guard[1] - 0.6), 1.1)
    img[gd] = AU[0]; img[gd & (yy < guard[1])] = AU[1]; part[gd] = 90
    grip = capsule(tuple(guard), tuple(pomo - up * 2), 1.1)
    img[grip] = T[1]; img[grip & ((yy.astype(int) % 2) == 0)] = T[2]; part[grip] = 90
    pm = ellipse(pomo[0], pomo[1], 1.8, 1.8)
    img[pm] = AU[0]; img[pm & (xx < pomo[0]) & (yy < pomo[1] + 0.5)] = AU[1]; part[pm] = 90
    # trepadeira
    vine_px = []
    for i in range(0, 120):
        t = i / 120.0
        q = base + up * (t * 33) + np.array([1.6 * math.sin(t * 12.0), 0])
        vine_px.append((int(round(q[0])), int(round(q[1]))))
    for (x, y) in vine_px: img[y, x] = G[2]
    for (k, (x, y)) in enumerate(vine_px[::9]):
        lx = x + (2 if k % 2 else -2)
        img[y, min(lx, x):max(lx, x) + 1] = G[3]; img[y - 1, lx] = G[5]
    for (x, y, c) in [(vine_px[14][0], vine_px[14][1], FL[1]), (vine_px[40][0], vine_px[40][1], FL[2]), (vine_px[62][0], vine_px[62][1], FL[0]),
                      (vine_px[84][0], vine_px[84][1], FL[5]), (vine_px[104][0], vine_px[104][1], FL[1])]:
        img[y, x] = c; img[y - 1, x] = c; img[y, x + 1] = c
    gx, gy = int(round(guard[0])) + 3, int(round(guard[1])) - 1      # flor aberta na guarda
    img[gy - 1, gx] = FL[3]; img[gy + 1, gx] = FL[3]; img[gy, gx - 1] = FL[3]; img[gy, gx + 1] = FL[3]; img[gy, gx] = FL[2]
    part[int(guard[1]) - 3:int(base[1]) + 1, int(base[0]) - 4:int(base[0]) + 9][
        np.isin(img[int(guard[1]) - 3:int(base[1]) + 1, int(base[0]) - 4:int(base[0]) + 9], [G[3], G[4], G[5]] + FL)] = 91
    # elmo deitado na grama, ao lado do pé direito
    hm = ellipse(277, 156, 6.5, 5, 0.35) & (yy < 160.5)
    n = normals(hm, R=4.5); s = shade(n)
    lv = np.clip(levels(s, TH_A), 0, 5); col = np.array(A)[lv]
    img[hm] = col[hm]; part[hm] = 92
    slit = capsule((273, 152.5), (281, 155), 0.5) & hm
    img[slit] = O
    img[148:151, 283] = FL[0]; img[147, 279:282] = FL[0]; img[148, 278:282] = FL[0]   # penacho vermelho
    part[147:151, 278:284] = 92
    img[edge_in(hm) & (yy > 157)] = O
    img[152, 274] = A[5]
    return blade | gd | grip | pm, hm, base, guard, pomo

# ----------------------------------------------------------------------------------------------------------------------
def outline(mask, light_dark_of):
    """Contorno seletivo: borda virada para a luz (esquerda/alto) no tom mais escuro da rampa; sombra e base na cor de contorno."""
    e = edge_in(mask)
    out_l = np.roll(~mask, 1, 1); out_t = np.roll(~mask, 1, 0)     # vizinho de fora à esquerda / acima
    out_r = np.roll(~mask, -1, 1); out_b = np.roll(~mask, -1, 0)
    facing_light = e & (out_l | out_t) & ~(out_r | out_b)
    shadow_side = e & ~facing_light
    for (y, x) in np.argwhere(facing_light):
        img[y, x] = light_dark_of(img[y, x])
    img[shadow_side] = O

def darkest(i):
    nm, pos = RAMP_OF[i]
    if nm in ('A', 'C', 'K', 'T', 'AU', 'HR'): return RAMP[nm][0]
    return i

def foreground(ground, sombra):
    """Frente: tufos grandes de 3–5 px e flores de 3 px, multicoloridas, sem padrão regular; cobrem a base dos pés."""
    r3 = np.random.default_rng(2102)
    for _ in range(1500):
        x = int(r3.integers(0, W)); y = int(r3.integers(150, 181))
        if y >= H: continue
        insh = sombra[min(y, H - 1), x]
        if part[min(y, H - 1), x] in (10, 11, 12, 13, 14, 15, 16, 17) or (part[min(y, H - 1), x] >= 10 and y < 162): continue
        hb = int(r3.integers(3, 6)) if y > 160 else int(r3.integers(2, 4))
        nb = int(r3.integers(2, 4))
        base_lv = 2 if insh else 3
        for b in range(nb):
            dx = b - nb // 2; lean = int(np.sign(dx)) if hb >= 4 else 0
            for k in range(hb):
                yk = y - k; xk = x + dx + (lean if k >= hb - 2 else 0)
                if not (0 <= yk < H and 0 <= xk < W): continue
                if part[yk, xk] >= 10 and yk < 166: continue
                lvk = base_lv - 1 if k == 0 else (base_lv + (2 if k == hb - 1 else 1))
                if insh: lvk = min(lvk, 4)
                img[yk, xk] = G[int(np.clip(lvk, 0, 6))]
    for _ in range(170):
        x = int(r3.integers(1, W - 1)); y = int(r3.integers(152, 179))
        if part[y - 1:y + 2, x - 1:x + 2].max() >= 10 and y < 168: continue
        if 192 <= x <= 213 and y <= 160: continue
        c = int(r3.choice(FL_ESCURAS if sombra[y, x] else FL))
        if r3.random() < 0.6:     # flor em cruz de 3 px com miolo
            img[y - 1, x] = c; img[y + 1, x] = c; img[y, x - 1] = c; img[y, x + 1] = c
            img[y, x] = S[6] if c != FL[2] else FL[6]
            img[min(y + 2, H - 1), x] = G[1]
        else:                     # botão 2x2
            img[y:y + 2, x:x + 2] = c; img[y, x] = shift(c, 1) if RAMP_OF[c][1] < 6 else c
            img[min(y + 2, H - 1), x] = G[1]

# ----------------------------------------------------------------------------------------------------------------------
def main():
    miniaturas()
    ground, path, sombra, cerca, bush_m = build()
    trunk, tcol = tree()
    img[trunk] = tcol[trunk]
    # contato das raízes com a grama
    contact = ndi.binary_dilation(trunk, iterations=1) & ~trunk & (yy > 146)
    img[contact] = G[0]
    outline(trunk & (yy > 60), lambda i: T[0])
    cmask, ccol = canopy()
    img[cmask] = ccol[cmask]
    part[trunk] = 0
    # cavaleiro
    reg = knight()
    kmask = part >= 10
    # oclusão de contato do corpo na grama (pelve, perna deitada, pés)
    ring = ndi.binary_dilation(kmask, iterations=1) & ~kmask & (yy > 146) & ~trunk
    img[ring] = G[0]
    smask, hm, base, guard, pomo = sword_and_helm()
    ring2 = ndi.binary_dilation(hm, iterations=1) & ~hm & (yy > 152)
    img[ring2 & (part == 0)] = G[0]
    outline(kmask, darkest)
    foreground(ground, sombra)

    rgb = PALA[img].astype(np.uint8)
    Image.fromarray(rgb, 'RGB').save(os.path.join(OUT, 'cena.png'))
    Image.fromarray(rgb).resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(OUT, 'cena_x4.png'))

    # painel: cor | silhueta preta do ponto focal | escala de cinza
    gray = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.uint8)
    sil = np.full((H, W, 3), 235, np.uint8); sil[kmask | smask | hm | trunk | cmask] = 20; sil[kmask] = 0
    sil[(kmask | smask | hm) == 0 & (trunk | cmask)] = sil[(kmask | smask | hm) == 0 & (trunk | cmask)]
    sil2 = np.full((H, W, 3), 235, np.uint8); sil2[kmask | smask | hm] = 0
    pan = np.concatenate([rgb, np.full((H, 4, 3), 255, np.uint8), sil2, np.full((H, 4, 3), 255, np.uint8),
                          np.repeat(gray[..., None], 3, -1)], 1)
    Image.fromarray(pan).resize((pan.shape[1] * 2, H * 2), Image.NEAREST).save(os.path.join(OUT, 'painel_x2.png'))

    # overlay dos ossos (camada bones) na resolução nativa, ampliado 4x
    dim = (rgb.astype(float) * 0.45 + 255 * 0.15).astype(np.uint8)
    bo = Image.fromarray(dim).resize((W * 4, H * 4), Image.NEAREST); dr = ImageDraw.Draw(bo)
    for a, b in BONES:
        pa, pb = P2[a], P2[b]
        dr.line([(pa[0] * 4 + 2, pa[1] * 4 + 2), (pb[0] * 4 + 2, pb[1] * 4 + 2)], fill=(255, 80, 200), width=3)
    for k, q in P2.items():
        dr.rectangle([q[0] * 4, q[1] * 4, q[0] * 4 + 4, q[1] * 4 + 4], fill=(80, 255, 255))
    la = [P2['pelve'], P2['peito'], P2['fossa'], P2['cabeca']]
    dr.line([(q[0] * 4 + 2, q[1] * 4 + 2) for q in la], fill=(255, 230, 60), width=2)
    bo = bo.crop((170 * 4, 80 * 4, 300 * 4, 175 * 4)); bo.save(os.path.join(OUT, 'ossos_x4.png'))

    # ---------------------------------------------- métricas ----------------------------------------------
    met = {}
    met['tamanho'] = [W, H]
    met['cores_distintas'] = int(len(np.unique(rgb.reshape(-1, 3), axis=0)))
    met['cores_paleta_mestre'] = len(PAL)
    met['fora_da_paleta'] = int(len(set(map(tuple, np.unique(rgb.reshape(-1, 3), axis=0))) - set(PAL)))
    # pose pelos ossos (3D)
    def v(a, b): return np.array(J[b], float) - np.array(J[a], float)
    def ang(j, a, b):
        p1, p2 = v(j, a), v(j, b); return round(math.degrees(math.acos(np.dot(p1, p2) / np.linalg.norm(p1) / np.linalg.norm(p2))), 1)
    def ln(a, b): return round(float(np.linalg.norm(v(a, b))), 1)
    def ln2(a, b): return round(float(np.hypot(P2[b][0] - P2[a][0], P2[b][1] - P2[a][1])), 1)
    canon = {'coxa (quadril→joelho) = 2 cab': (28, [ln('quadril_d', 'joelho_d'), ln('quadril_e', 'joelho_e')]),
             'canela (joelho→tornozelo) ≈ 1,67 cab': (23.3, [ln('joelho_d', 'tornozelo_d'), ln('joelho_e', 'tornozelo_e')]),
             'braço (ombro→cotovelo) = 1,5 cab': (21, [ln('ombro_d', 'cotovelo_d'), ln('ombro_e', 'cotovelo_e')]),
             'antebraço (cotovelo→pulso) = 1 cab': (14, [ln('cotovelo_d', 'pulso_d'), ln('cotovelo_e', 'pulso_e')]),
             'mão ≈ 0,7 cab': (10, [ln('pulso_d', 'mao_d'), ln('pulso_e', 'mao_e')]),
             'ombros = 2 cab': (28, [ln('ombro_d', 'ombro_e')]),
             'cabeça (topo→queixo) = 1 cab': (14, [ln('topo', 'queixo')]),
             'topo→base da pelve ≈ 4 cab (com escorço do tronco inclinado)': (56, [round(150 - J['topo'][1], 1)])}
    met['pose'] = {
        'cabeca_px': HEAD,
        'segmentos_3d_vs_canone': {k: {'alvo': a, 'medido': m, 'ok_±1px': all(abs(x - a) <= 1.0 for x in m)} for k, (a, m) in canon.items()},
        'escorco_2d': {'coxa_d': ln2('quadril_d', 'joelho_d'), 'coxa_e': ln2('quadril_e', 'joelho_e'),
                       'antebraco_d': ln2('cotovelo_d', 'pulso_d'), 'canela_d': ln2('joelho_d', 'tornozelo_d')},
        'angulos_3d': {'joelho_d': ang('joelho_d', 'quadril_d', 'tornozelo_d'), 'joelho_e': ang('joelho_e', 'quadril_e', 'tornozelo_e'),
                       'cotovelo_d': ang('cotovelo_d', 'ombro_d', 'pulso_d'), 'cotovelo_e': ang('cotovelo_e', 'ombro_e', 'pulso_e')},
    }
    # linha de ação: desvio da curva pelve→peito→fossa→cabeça (graus de giro acumulado, mesmo sentido)
    pts = [np.array(P2[k]) for k in ('pelve', 'peito', 'fossa', 'cabeca')]
    turns = []
    for i in range(1, 3):
        a1 = math.atan2(*(pts[i] - pts[i - 1])[::-1]); a2 = math.atan2(*(pts[i + 1] - pts[i])[::-1])
        turns.append(round(math.degrees(a2 - a1), 1))
    met['pose']['linha_de_acao_giros_graus'] = turns
    # contatos
    def segdist(p, a, b):
        p, a, b = map(lambda q: np.array(q, float), (p, a, b)); d = b - a; t = np.clip(np.dot(p - a, d) / np.dot(d, d), 0, 1)
        return round(float(np.linalg.norm(p - (a + t * d))), 1)
    met['pose']['contatos'] = {
        'pelve_no_chao (base da pelve y=150, chão do assento y=150)': J['pelve'][1] + 4 >= 149,
        'costas_no_tronco (px da couraça vizinhos do tronco)': int((ndi.binary_dilation(reg['couraca'][0], iterations=1) & trunk & ~kmask).sum()),
        'cotovelo_d_no_joelho_d (dist 3D, raios somados 9,2)': segdist(J['cotovelo_d'], J['quadril_d'], J['joelho_d']),
        'mao_e_no_joelho_e (dist 3D, raio 4,4)': segdist(J['mao_e'], J['quadril_e'], J['joelho_e']),
        'pes_no_chao (y tornozelo + raio do pé ≈ 150)': [J['tornozelo_d'][1] + 3.2, J['tornozelo_e'][1] + 3.0],
        'joelho_e_no_chao (y + raio)': J['joelho_e'][1] + 4.4,
    }
    # sombra em volume por peça: fração em tons abaixo da base
    vol = {}
    for k, (m, s) in reg.items():
        ids = img[m]
        nm = RAMP_OF[int(np.bincount(ids).argmax())][0]
        r = RAMP[nm]; pos = np.array([RAMP_OF[i][1] if RAMP_OF[i][0] == nm else -1 for i in ids])
        pos = pos[pos >= 0]
        if len(pos) == 0: continue
        basev = int(np.bincount(pos).argmax())
        vol[k] = {'px': int(m.sum()), 'tons': int(len(np.unique(pos))), 'frac_sombra': round(float((pos < basev).mean()), 2),
                  'frac_luz': round(float((pos > basev).mean()), 2)}
    met['volume_por_peca'] = vol
    # área chapada: maior cor dentro da silhueta do cavaleiro
    kc = np.bincount(img[kmask]); met['maior_cor_na_silhueta_frac'] = round(float(kc.max() / kmask.sum()), 3)
    # buracos na silhueta do cavaleiro
    met['buracos_silhueta'] = int((ndi.binary_fill_holes(kmask) & ~kmask).sum())
    # cantos em L na borda da silhueta do cavaleiro
    e = edge_in(kmask); Lc = 0
    for (y, x) in np.argwhere(e):
        if 0 < y < H - 1 and 0 < x < W - 1:
            nb = e[y - 1, x] + e[y + 1, x] + e[y, x - 1] + e[y, x + 1]
            dg = e[y - 1, x - 1] + e[y - 1, x + 1] + e[y + 1, x - 1] + e[y + 1, x + 1]
            if (e[y - 1, x] and e[y, x - 1] and not e[y - 1, x - 1] and nb == 2) or (e[y - 1, x] and e[y, x + 1] and nb == 2 and not e[y - 1, x + 1]) \
               or (e[y + 1, x] and e[y, x - 1] and nb == 2 and not e[y + 1, x - 1]) or (e[y + 1, x] and e[y, x + 1] and nb == 2 and not e[y + 1, x + 1]):
                Lc += 1
    met['cantos_L_borda_frac'] = round(Lc / max(e.sum(), 1), 3)
    # pixels isolados (sem vizinho-4 da mesma cor), no céu e no total
    same = np.zeros((H, W), bool)
    for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        same |= np.roll(img, (dy, dx), (0, 1)) == img
    iso = ~same; iso[0] = iso[-1] = iso[:, 0] = iso[:, -1] = False
    met['isolados_total'] = int(iso.sum())
    sky_region = (yy < 80) & ~cmask & (img != F[3]) & (xx < 190) & (yy < 20)
    met['isolados_ceu_alto_y<20'] = int((iso & sky_region).sum())
    # luminância das bases de materiais adjacentes
    def Lum(c): return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]
    def moda(m): return int(np.bincount(img[m]).argmax())
    hair_m = reg['cabeca'][0] & np.isin(img, HR); skin_m = reg['cabeca'][0] & np.isin(img, K)
    fr_m = ndi.binary_dilation(kmask, iterations=2) & ~kmask & (part == 0) & np.isin(img, G) & (yy > 140)   # grama vizinha das pernas
    tr_m = trunk & (part == 0) & np.isin(img, T)
    bases = {'aço (couraça)': moda(reg['couraca'][0] & np.isin(img, A)), 'sobreveste': moda(reg['sobreveste'][0] & np.isin(img, C)),
             'pele': moda(skin_m), 'cabelo': moda(hair_m), 'tronco': moda(tr_m), 'grama vizinha das pernas': moda(fr_m), 'grama da frente (y>168)': moda((yy > 168) & (part == 0) & np.isin(img, G)),
             'aço (coxa_d)': moda(reg['coxa_d'][0] & np.isin(img, A))}
    met['bases_usadas'] = {k: PAL[v] for k, v in bases.items()}
    pairs = [('aço (couraça)', 'sobreveste'), ('aço (couraça)', 'tronco'), ('pele', 'cabelo'), ('pele', 'tronco'),
             ('aço (coxa_d)', 'grama vizinha das pernas'), ('aço (coxa_d)', 'grama da frente (y>168)'), ('sobreveste', 'tronco')]
    met['valor_bases'] = {f'{a} × {b}': round(abs(Lum(PAL[bases[a]]) - Lum(PAL[bases[b]])), 1) for a, b in pairs}
    met['semitransparencia'] = 0
    json.dump(met, open(os.path.join(OUT, 'metricas.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({k: met[k] for k in ('cores_distintas', 'cores_paleta_mestre', 'fora_da_paleta', 'buracos_silhueta',
                                          'cantos_L_borda_frac', 'maior_cor_na_silhueta_frac', 'isolados_total')}, ensure_ascii=False))

if __name__ == '__main__':
    main()
