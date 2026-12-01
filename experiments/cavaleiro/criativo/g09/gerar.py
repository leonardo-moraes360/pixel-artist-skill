"""Cena: cavaleiro descansando sob a árvore, campo florido, vila e castelo (roteiro V4, seed 109).

Uso: python -I gerar.py  (gera miniaturas.png, cena.png, cena_x4.png na pasta deste script)
Tudo é calculado em float por peça e quantizado nas rampas da paleta mestre (PAL); nenhuma cor fora dela.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt as edt, gaussian_filter, binary_dilation

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(109)


def hx(s):
    s = s.lstrip('#'); return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))


# ---------------------------------------------------------------- paleta mestre (rampas: escuro -> claro)
R = {
    'sky':    ['#a3a7d0', '#b8acd6', '#d0b4d2', '#e6bfc8', '#f3cdbd', '#f9dcb8'],
    'sun':    ['#fce6c4', '#fff1d2'],
    'cloud':  ['#c6a7c6', '#e9c2c6', '#fbe0cc'],
    'hill':   ['#a397bb', '#b0a1c1', '#c4aec6'],
    'castle': ['#978db4', '#a99bbf', '#c9b2c6'],
    'win':    ['#f0c89c'],
    'plain':  ['#93a39c', '#a3b2a0', '#b8c0a6'],
    'wall':   ['#a493ab', '#c1aab4', '#dcc2c0'],
    'roof':   ['#8e7090', '#a8808f', '#cf9c9c'],
    'path':   ['#a7868a', '#c09e94', '#d8b9a4', '#ead0b4'],
    'meadow': ['#2d5e57', '#367563', '#43896a', '#5aa077', '#86bf8a'],
    'grass':  ['#0d3631', '#125147', '#17705a', '#22906a', '#3fb578', '#7fd98f', '#c8eaa0'],
    'bark':   ['#231a26', '#352530', '#4c3436', '#6b4a40', '#c98f66'],
    'leaf':   ['#142f2d', '#1b4239', '#25583f', '#357048', '#5f9150', '#b9c97c'],
    'steel':  ['#1a1b2a', '#2b3045', '#434a63', '#646d89', '#929bb6', '#f6e2c8'],
    'skin':   ['#4a2f33', '#764a45', '#a26a58', '#e1a585'],
    'hair':   ['#2a1d1f', '#4a3329', '#a87450'],
    'cloth':  ['#3c1828', '#5c2234', '#7f3040', '#d9705e'],
    'leather': ['#2c1e1e', '#4a3028', '#6e4a36'],
    'out':    ['#17121f'],
    'f_red':  ['#8e2a45', '#d8455a', '#f58a86'],
    'f_yel':  ['#b98030', '#f2c04a', '#fbe58a'],
    'f_vio':  ['#5c3690', '#9160c8', '#c39ae6'],
    'f_wht':  ['#b9aac6', '#efe6ee'],
    'f_pnk':  ['#c8507e', '#f39abb'],
    'f_blu':  ['#3f63b8', '#6f9ee8'],
}
RC = {k: np.array([hx(c) for c in v], np.uint8) for k, v in R.items()}
PAL = {tuple(c) for v in RC.values() for c in v}

img = np.zeros((H, W, 3), np.uint8)
YY, XX = np.mgrid[0:H, 0:W]
SUN = (190.0, 90.0)


def put(mask, ramp, idx):
    """Pinta mask com o tom idx (escalar ou array) da rampa."""
    r = RC[ramp]
    if np.isscalar(idx):
        img[mask] = r[int(np.clip(idx, 0, len(r) - 1))]
    else:
        i = np.clip(np.asarray(idx).astype(int), 0, len(r) - 1)
        img[mask] = r[i[mask]]


def quant(v, n):
    return np.clip(np.floor(v * n), 0, n - 1).astype(int)


def poly(pts):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=1)
    return np.array(m, bool)


def ellipse(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1.0


def capsule(a, b, r0, r1=None):
    r1 = r0 if r1 is None else r1
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = np.clip(((XX - ax) * dx + (YY - ay) * dy) / L2, 0, 1)
    px, py = ax + t * dx, ay + t * dy
    return np.hypot(XX - px, YY - py) <= r0 + (r1 - r0) * t


def normal_field(mask, Rr=4.0, s=1.0):
    d = edt(mask); h = np.minimum(d, Rr) / Rr
    hs = gaussian_filter(h, s); gy, gx = np.gradient(hs)
    nx, ny = -gx, -gy; nn = np.hypot(nx, ny) + 1e-6
    return d, h, nx / nn, ny / nn, np.clip(nn * 6, 0, 1)


def light_dir(cx, cy):
    v = np.array([SUN[0] - cx, SUN[1] - cy]); return v / np.linalg.norm(v)


def shade(mask, ramp, base=0.35, k=0.45, rim=True, Rr=4.0, L=None, rim_thr=0.45, pos=0.0):
    """Campo contínuo por peça (contraluz): frente no meio-tom escuro, lado da luz sobe, lado oposto desce,
    borda voltada ao sol recebe o tom de recorte (último da rampa)."""
    if not mask.any():
        return np.zeros(mask.shape, int)
    ys, xs = np.nonzero(mask)
    if L is None:
        L = light_dir(xs.mean(), ys.mean())
    d, h, nx, ny, edge = normal_field(mask, Rr)
    lam = nx * L[0] + ny * L[1]
    v = base + k * lam * (1 - h) ** 0.7
    if pos:
        rad = max(np.sqrt(mask.sum() / np.pi), 1.0)
        v = v + pos * np.clip(((XX - xs.mean()) * L[0] + (YY - ys.mean()) * L[1]) / rad, -1, 1)
    n = len(R[ramp]) - (1 if rim else 0)
    idx = quant(np.clip(v, 0, 0.999), n)
    if rim:
        idx[(d <= 1.0) & (lam > rim_thr) & mask] = len(R[ramp]) - 1
    return idx


# ================================================================= miniaturas (silhueta + 4 valores)
def miniaturas():
    V = [30, 85, 150, 225]  # 4 valores

    def base(w=48, h=27):
        return np.zeros((h, w), np.uint8)

    def e(a, cx, cy, rx, ry, v):
        y, x = np.mgrid[0:a.shape[0], 0:a.shape[1]]; a[((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1] = v

    def r(a, x0, y0, x1, y1, v):
        a[max(y0, 0):y1, max(x0, 0):x1] = v
    th = []
    # V1: horizonte baixo, céu enorme, cavaleiro minúsculo, luz da direita, nublado
    a = base(); a[:] = V[3]; r(a, 0, 0, 48, 10, V[2]); r(a, 0, 21, 48, 27, V[1])
    e(a, 20, 21, 12, 3, V[2]); r(a, 17, 15, 23, 20, V[2]); r(a, 19, 13, 21, 15, V[2])
    r(a, 37, 13, 39, 22, V[0]); e(a, 38, 11, 4, 4, V[0]); r(a, 36, 20, 37, 22, V[0])
    th.append(a)
    # V2: 3/4 por trás, moldura de galhos e flores, caminho pela lateral, manchas de luz
    a = base(); a[:] = V[2]; r(a, 0, 0, 48, 8, V[3]); e(a, 30, 14, 10, 5, V[1]); r(a, 27, 6, 33, 10, V[1])
    r(a, 0, 15, 48, 27, V[1]); r(a, 0, 0, 6, 27, V[0]); r(a, 0, 0, 48, 3, V[0]); r(a, 42, 0, 48, 27, V[0])
    r(a, 6, 18, 30, 20, V[3]); e(a, 18, 19, 4, 5, V[0]); e(a, 18, 13, 2, 2, V[0])
    for x in range(6, 42, 5): a[25, x] = V[3]
    th.append(a)
    # V3: diagonal forte, cavaleiro grande à esquerda, elmo-ninho, meio-dia
    a = base(); a[:] = V[3]; r(a, 0, 12, 48, 27, V[2])
    p = np.mgrid[0:27, 0:48]; a[(p[0] > 12) & (abs(p[1] - (48 - (p[0] - 12) * 3)) < 2)] = V[3]
    e(a, 40, 9, 5, 3, V[1]); r(a, 38, 4, 41, 7, V[1]); r(a, 2, 0, 7, 27, V[0]); e(a, 6, 3, 8, 5, V[0])
    r(a, 8, 8, 18, 24, V[0]); e(a, 13, 6, 3, 3, V[0]); e(a, 22, 23, 2, 2, V[1])
    th.append(a)
    # V4 (escolhida): horizonte abaixo do meio, contraluz de entardecer, árvore e cavaleiro à direita, corvo no elmo
    a = base(); a[:] = V[3]; r(a, 0, 17, 48, 27, V[1]); e(a, 19, 17, 10, 7, V[2]); r(a, 15, 6, 23, 11, V[2])
    r(a, 0, 23, 48, 27, V[0]); e(a, 29, 13, 2, 2, V[3])
    e(a, 42, 4, 11, 6, V[0]); r(a, 40, 6, 44, 23, V[0]); r(a, 33, 15, 39, 22, V[0]); e(a, 36, 14, 1.6, 1.6, V[0])
    r(a, 29, 20, 31, 22, V[0])
    th.append(a)
    S = 4; gap = 8
    out = np.full((27 * S + 2 * gap + 14, 4 * 48 * S + 5 * gap), 255, np.uint8)
    for i, t in enumerate(th):
        out[gap:gap + 27 * S, gap + i * (48 * S + gap):gap + i * (48 * S + gap) + 48 * S] = np.kron(t, np.ones((S, S), np.uint8))
    im = Image.fromarray(out).convert('RGB'); d = ImageDraw.Draw(im)
    for i, nm in enumerate(['V1 paisagem enorme', 'V2 por tras / moldura', 'V3 diagonal / elmo-ninho', 'V4 contraluz / corvo (escolhida)']):
        d.text((gap + i * (48 * S + gap), 27 * S + gap + 2), nm, fill=(0, 0, 0))
    im.save(os.path.join(AQUI, 'miniaturas.png'))


# ================================================================= cena
def hill_top(x):
    x = np.asarray(x, float)
    return (112 - 44 * np.exp(-((x - 118) / 24) ** 2) - 11 * np.exp(-((x - 148) / 34) ** 2)
            - 7 * np.exp(-((x - 84) / 26) ** 2) - 4 * np.exp(-((x - 130) / 90) ** 2))


HORIZ = 113


def ceu():
    t = np.clip(YY / HORIZ, 0, 1) ** 0.9
    # bandas levemente onduladas (sem dithering: céu liso)
    t = t + 0.03 * np.sin(XX / 23.0 + YY / 9.0)
    d = np.hypot(XX - SUN[0], (YY - SUN[1]) * 1.5)
    t = np.maximum(t, 1 - d / 140)
    put(np.ones((H, W), bool), 'sky', quant(np.clip(t, 0, 0.999), 6))
    # halo e disco do sol (opacos)
    dd = np.hypot(XX - SUN[0], YY - SUN[1])
    put(dd <= 11, 'sun', 0); put(dd <= 6.5, 'sun', 1)
    # nuvens finas em faixa, sombra embaixo, borda iluminada voltada ao sol
    for cx, cy, rx, ry in [(70, 30, 34, 3), (40, 36, 20, 2), (150, 22, 28, 2.5), (120, 48, 30, 2.5), (205, 60, 22, 2), (60, 70, 26, 2)]:
        m = ellipse(cx, cy, rx, ry) | ellipse(cx + rx * 0.4, cy - ry * 0.8, rx * 0.5, ry)
        put(m, 'cloud', 1)
        sh = m & ~np.roll(m, -1, 0)
        put(sh, 'cloud', 0)
        lit = m & ~np.roll(m, 1, 0) & (XX > cx - rx * 0.2) if cx < SUN[0] else m & ~np.roll(m, 1, 0)
        put(lit, 'cloud', 2)


def colina_castelo():
    ht = hill_top(XX[0])
    hill = YY >= ht[None, :]
    hill &= YY < HORIZ + 2
    # colina em contraluz: base, sombra no lado oposto ao sol (esquerda) e recorte claro na crista do lado do sol
    # divisa luz/sombra segue a crista (curva), não uma linha vertical
    seam = 118 + (YY - 60) * 0.35 + 3 * np.sin(YY / 6.0)
    v = np.where(XX < seam, 0, 1)
    put(hill, 'hill', v)
    crest = hill & (YY - ht[None, :] < 1.5) & (XX > 118)
    put(crest, 'hill', 2)
    # castelo fortificado no topo
    c = np.zeros((H, W), bool)
    def rect(x0, y0, x1, y1):
        m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True; return m
    parts = []
    parts.append(rect(97, 56, 141, 68))                         # muralha
    for x0, w, top in [(94, 7, 47), (110, 6, 50), (127, 6, 50), (139, 7, 45)]:
        parts.append(rect(x0, top, x0 + w, 68))                 # torres
        for xx in range(x0, x0 + w, 2):
            parts.append(rect(xx, top - 2, xx + 1, top))        # ameias
    parts.append(rect(114, 36, 125, 56))                        # torre de menagem
    for xx in range(114, 125, 2):
        parts.append(rect(xx, 34, xx + 1, 36))
    parts.append(rect(119, 27, 120, 34))                        # mastro
    for xx in range(97, 141, 2):
        parts.append(rect(xx, 54, xx + 1, 56))
    for p in parts:
        c |= p
    c &= YY < hill_top(XX)[:] + 8
    put(c, 'castle', 0)
    # face voltada ao sol (direita de cada volume) mais clara: 1 px de recorte
    lit = c & ~np.roll(c, -1, 1)
    put(lit, 'castle', 1)
    put(rect(120, 27, 124, 30), 'castle', 2)                    # estandarte
    for (x, y) in [(116, 42), (122, 42), (119, 48), (96, 52), (141, 51), (113, 61), (129, 61)]:
        put(rect(x, y, x + 1, y + 2), 'win', 0)
    put(rect(117, 63, 121, 68), 'castle', 2)                    # portão aceso pela luz do céu
    put(rect(118, 64, 120, 68), 'castle', 0)
    # estrada em ziguezague subindo ao castelo
    for i, (a, b) in enumerate([((119, 68), (132, 78)), ((132, 78), (112, 90)), ((112, 90), (140, 102))]):
        put(capsule(a, b, 0.5) & hill, 'hill', 2)


def planicie_vila():
    m = (YY >= HORIZ) & (YY < 126)
    put(m, 'plain', 1)
    # sebes horizontais em massa (sem textura pixel a pixel)
    for y, x0, x1 in [(117, 0, 60), (120, 200, 320), (122, 20, 140)]:
        put((YY == y) & (XX >= x0) & (XX < x1), 'plain', 0)
    put((YY == HORIZ) & (XX > 150), 'plain', 2)
    # vila ao pé da colina, casas em contraluz: parede sombra, telhado com recorte no lado do sol
    houses = [(146, 110, 8, 5), (155, 108, 9, 6), (166, 111, 7, 4), (174, 109, 9, 6), (185, 112, 7, 4), (194, 110, 8, 5),
              (160, 114, 7, 4), (178, 115, 8, 4), (204, 113, 7, 4), (138, 113, 6, 4)]
    for x, y, w, h in houses:
        wall = (XX >= x) & (XX < x + w) & (YY >= y) & (YY < y + h)
        put(wall, 'wall', 0)
        put(wall & (XX == x + w - 1), 'wall', 1)
        roof = poly([(x - 1, y), (x + w, y), (x + w // 2, y - (w // 2) - 1)])
        put(roof, 'roof', 0)
        put(roof & ~np.roll(roof, 1, 1) & (XX > x + w // 2 - 1), 'roof', 2)
        put(roof & ~np.roll(roof, -1, 1) & (XX > x + w // 2), 'roof', 2)
        if w >= 8:
            put((XX == x + 2) & (YY == y + 2), 'win', 0)
    # torre da igreja
    put((XX >= 168) & (XX < 171) & (YY >= 98) & (YY < 111), 'wall', 0)
    put(poly([(167, 98), (171, 98), (169, 93)]), 'roof', 0)
    put((XX == 170) & (YY >= 98) & (YY < 111), 'wall', 1)
    # fumaça de chaminé (massa clara, sem alfa)
    for i in range(7):
        put(ellipse(158 - i * 1.5, 104 - i * 2.4, 1.2 + i * 0.25, 1.0), 'cloud', 1)


def caminho():
    t = np.linspace(0, 1, 400)
    P = np.array([(-8, 150), (70, 132), (120, 124), (150, 114)], float)
    B = ((1 - t) ** 3)[:, None] * P[0] + (3 * (1 - t) ** 2 * t)[:, None] * P[1] + (3 * (1 - t) * t ** 2)[:, None] * P[2] + (t ** 3)[:, None] * P[3]
    wv = 9 * (1 - t) + 1 * t
    m = np.zeros((H, W), bool); tt = np.full((H, W), 2.0)
    for (x, y), w, ti in zip(B, wv, t):
        dm = np.hypot(XX - x, (YY - y) * 1.8) <= w
        tt = np.where(dm & ~m, ti, tt); m |= dm
    m &= YY >= HORIZ
    near = tt < 0.6
    # contraluz: o caminho reflete o céu claro no centro; bordas e sulcos mais escuros; longe: só 2 tons
    d = edt(m)
    v = np.where(near, np.clip(d / 4.0, 0, 1) * 3, np.clip(d / 2.0, 0, 1) * 1 + 1)
    put(m, 'path', np.round(v).astype(int))
    for off in (-3, 3):
        rut = np.zeros((H, W), bool)
        for (x, y), w, ti in zip(B, wv, t):
            if ti < 0.55:
                rut |= (np.hypot(XX - x, YY - (y + off * (1 - ti) * 0.4)) < 0.6)
        put(rut & m & near & (d > 1), 'path', 1)
    return m, tt


def campo_medio(path_m):
    m = (YY >= 124) & (YY < 156) & ~path_m
    yy = (YY - 124) / 32.0
    n = gaussian_filter(rng.standard_normal((H, W)), 1.4)
    n = n / n.std()
    v = 1 + yy * 2.2 + 0.55 * n * yy
    put(m, 'meadow', np.clip(np.round(v), 0, 3))
    # brilho de contraluz nas pontas: faixas finas claras na parte de cima de cada aglomerado
    lit = m & (n > 0.9) & (np.roll(n, 1, 0) < 0.9) & (yy > 0.25)
    put(lit, 'meadow', 4)
    # transição para a planície
    put((YY == 124) & ~path_m, 'meadow', 0)
    # flores pequenas espalhadas (1 px), densidade crescendo para a frente
    keys = ['f_red', 'f_yel', 'f_vio', 'f_wht', 'f_pnk', 'f_blu']
    for _ in range(140):
        x = rng.integers(0, W); y = int(126 + 30 * rng.random() ** 0.6)
        if m[y, x] and rng.random() < (y - 124) / 32:
            k = keys[rng.integers(len(keys))]; img[y, x] = RC[k][-1]


def arvore():
    # tronco inclinado, raízes abrindo na base
    trunk = poly([(266, 150), (269, 120), (271, 88), (274, 60), (278, 30), (292, 30), (291, 62), (289, 92), (290, 122), (296, 152),
                  (302, 156), (284, 155), (262, 156)])
    roots = capsule((268, 152), (258, 157), 2.2, 1) | capsule((292, 152), (306, 157), 2.5, 1)
    tm = trunk | roots
    # copa: aglomerados
    blobs = []
    for _ in range(58):
        cx = rng.uniform(200, 330); cy = rng.uniform(-10, 56) + (0 if cx > 235 else rng.uniform(0, 6))
        r = rng.uniform(5, 12)
        blobs.append((cx, cy, r))
    blobs += [(214, 58, 8), (228, 66, 7), (205, 48, 9), (245, 64, 8), (300, 66, 10), (318, 74, 8)]
    can = np.zeros((H, W), bool)
    for cx, cy, r in blobs:
        can |= np.hypot(XX - cx, (YY - cy) * 1.15) <= r
    return tm, can, blobs


def pinta_arvore(tm, can, blobs):
    L = light_dir(275, 100)
    idx = shade(tm, 'bark', base=0.25, k=0.55, Rr=5, L=L, rim_thr=0.3)
    # casca: veios verticais um degrau mais escuros
    veio = tm & (((XX * 3 + (YY // 7)) % 7) == 0) & (edt(tm) > 2)
    idx = np.where(veio, np.maximum(idx - 1, 0), idx)
    put(tm, 'bark', idx)
    # oclusão sob a copa
    put(tm & (YY < 74) & (YY > 55), 'bark', 0)
    # copa: cada aglomerado com seu volume; contraluz -> recorte claro na borda baixa/esquerda voltada ao sol
    acc = np.zeros((H, W), int); own = np.zeros((H, W), bool)
    order = sorted(blobs, key=lambda b: b[1])
    for cx, cy, r in order:
        m = np.hypot(XX - cx, (YY - cy) * 1.15) <= r
        L2 = light_dir(cx, cy)
        i = shade(m, 'leaf', base=0.32, k=0.6, Rr=6, L=L2, rim_thr=0.35)
        acc = np.where(m, i, acc); own |= m
        # borda do aglomerado de cima sobre o de baixo: oclusão
        bd = m & ~np.roll(m, -1, 0)
        acc = np.where(bd & (YY < H - 1), np.maximum(acc - 1, 0), acc)
    # textura em aglomerados (folhas): deslocamento para o próximo tom distinto
    n = gaussian_filter(rng.standard_normal((H, W)), 0.8)
    tex = (n > 0.55) & (edt(own) > 1.5)
    acc = np.where(tex & (acc < 4), acc + 1, acc)
    tex2 = (n < -0.65) & (edt(own) > 1.5)
    acc = np.where(tex2, np.maximum(acc - 1, 0), acc)
    put(own, 'leaf', acc)
    # contorno de baixo e do lado de sombra da copa
    out = own & ~np.roll(own, -1, 0)
    put(out & (XX > 250), 'leaf', 0)
    # folhas penduradas soltas (cachos de 2-3 px)
    for _ in range(20):
        x = int(rng.uniform(200, 318)); y0 = int(np.argmax(~own[:, x][::-1][::1]) if False else 0)
        col = np.nonzero(own[:, x])[0]
        if len(col) == 0:
            continue
        y = col.max() + 1
        if y < H - 3:
            img[y:y + 2, x] = RC['leaf'][1]; img[y + 2, x] = RC['leaf'][4]
    return own


# --------------------------------------------------------------- cavaleiro
def cavaleiro():
    P = {}
    hip_n, knee_n, ank_n = (247, 140), (233, 127), (226, 146)
    hip_f, knee_f, ank_f = (253, 144), (237, 145), (219, 147)
    P['perna_f'] = capsule(hip_f, knee_f, 3.6, 3.0) | capsule(knee_f, ank_f, 3.0, 2.3)
    P['pe_f'] = poly([(214, 143), (220, 144), (221, 150), (213, 150), (212, 147)])
    P['braco_f'] = capsule((262, 118), (265, 131), 2.6, 2.3) | capsule((265, 131), (264, 143), 2.3, 2.0)
    P['mao_f'] = ellipse(264, 145, 2.6, 2.0)
    torso = poly([(243, 115), (262, 115), (263, 124), (261, 135), (246, 135), (244, 125)])
    P['torso'] = torso
    P['capa'] = poly([(257, 114), (264, 115), (267, 128), (268, 142), (272, 150), (258, 151), (252, 147), (256, 130)])
    P['cinto'] = (YY >= 134) & (YY <= 135) & (XX >= 245) & (XX <= 261)
    P['gorjal'] = ellipse(253, 114, 4.5, 2.2)
    P['ombro_f'] = ellipse(261, 117, 3.5, 3.0)
    P['cabeca'] = ellipse(252, 107.5, 4.2, 4.8)
    P['cabelo'] = (ellipse(253.2, 106, 4.4, 4.2) & ~(ellipse(250.5, 109, 3.6, 3.6) & (YY > 105))) | ellipse(256, 108, 2.0, 3.5)
    P['perna_n'] = capsule(hip_n, knee_n, 3.8, 3.2) | capsule(knee_n, ank_n, 3.0, 2.4)
    P['joelho_n'] = ellipse(knee_n[0], knee_n[1], 3.3, 3.0)
    P['pe_n'] = poly([(221, 144), (229, 144), (230, 150), (220, 150), (219, 148)])
    P['ombro_n'] = ellipse(244, 118, 4.0, 3.3)
    P['braco_n'] = capsule((244, 120), (238, 130), 2.6, 2.3)
    P['antebraco_n'] = capsule((238, 130), (229, 126), 2.4, 2.0)
    P['mao_n'] = ellipse(227.5, 126.5, 2.4, 2.2)
    P['pao'] = (XX >= 224) & (XX <= 226) & (YY >= 124) & (YY <= 125)
    mat = {'perna_f': 'steel', 'pe_f': 'steel', 'braco_f': 'steel', 'mao_f': 'leather', 'torso': 'steel', 'capa': 'cloth',
           'cinto': 'leather', 'gorjal': 'steel', 'ombro_f': 'steel', 'cabeca': 'skin', 'cabelo': 'hair', 'perna_n': 'steel',
           'joelho_n': 'steel', 'pe_n': 'steel', 'ombro_n': 'steel', 'braco_n': 'steel', 'antebraco_n': 'steel', 'mao_n': 'leather',
           'pao': 'path'}
    ordem = ['capa', 'braco_f', 'mao_f', 'perna_f', 'pe_f', 'torso', 'cinto', 'ombro_f', 'gorjal', 'cabeca', 'cabelo',
             'perna_n', 'joelho_n', 'pe_n', 'ombro_n', 'braco_n', 'antebraco_n', 'mao_n', 'pao']
    return P, mat, ordem


def pinta_cavaleiro(P, mat, ordem):
    pid = np.full((H, W), -1)
    union = np.zeros((H, W), bool)
    for i, k in enumerate(ordem):
        m = P[k]; pid[m] = i; union |= m
    for i, k in enumerate(ordem):
        vis = pid == i
        if not vis.any():
            continue
        ramp = mat[k]
        if k == 'pao':
            put(vis, 'path', 3); put(vis & (YY == 125), 'path', 1); continue
        if ramp == 'steel':
            idx = shade(P[k], 'steel', base=0.34, k=0.62, Rr=3.5, rim_thr=0.35, pos=0.22)
            # especular pontual do metal no ponto mais voltado ao sol
            put(vis, 'steel', idx)
        elif ramp == 'cloth':
            idx = shade(P[k], 'cloth', base=0.38, k=0.5, Rr=4, rim_thr=0.4)
            # dobras do tabardo: duas linhas verticais um tom abaixo
            fold = P[k] & ((XX == 263) | (XX == 266)) & (YY > 128)
            idx = np.where(fold, np.maximum(idx - 1, 0), idx)
            put(vis, 'cloth', idx)
        else:
            idx = shade(P[k], ramp, base=0.35, k=0.55, Rr=3, rim_thr=0.35)
            put(vis, ramp, idx)
    # oclusão: peça de trás encostada numa peça da frente recebe o tom mais escuro da sua rampa (1 px)
    for i, k in enumerate(ordem):
        vis = pid == i
        front = binary_dilation(pid > i, iterations=1) & ~(pid > i)
        occ = vis & front & binary_dilation(np.isin(pid, [j for j in range(i + 1, len(ordem))]), iterations=1)
        if mat[k] != 'path' and k not in ('cinto',):
            put(occ, mat[k], 0)
    # contorno seletivo da silhueta: lado de sombra (oposto ao sol) e de baixo com a cor de contorno
    L = light_dir(245, 130)
    d, h, nx, ny, _ = normal_field(union, 3)
    edge = union & ~(np.roll(union, 1, 0) & np.roll(union, -1, 0) & np.roll(union, 1, 1) & np.roll(union, -1, 1))
    lam = nx * L[0] + ny * L[1]
    put(edge & (lam < 0.25), 'out', 0)
    # rosto: olho, sobrancelha, nariz, barba curta
    img[107, 250] = RC['out'][0]; img[106, 250] = RC['hair'][0]; img[106, 249] = RC['hair'][0]
    img[108, 248] = RC['skin'][3]; img[109, 248] = RC['skin'][1]
    img[110, 249:252] = RC['hair'][1]; img[111, 250:253] = RC['hair'][0]
    # especulares do metal (pontuais, voltados ao sol)
    for (x, y) in [(241, 116), (231, 125), (243, 121), (246, 117)]:
        if union[y, x]:
            img[y, x] = RC['steel'][5]
    # emblema no tabardo
    # peitoral: aresta central clara (lado da luz) e sombra logo à direita; lames (faixas) na cintura
    for y in range(118, 133):
        x = 250 + (y - 118) // 6
        if union[y, x] and union[y, x + 1]:
            img[y, x] = RC['steel'][3]; img[y, x + 1] = RC['steel'][1]
    for y in (137, 140):
        m = (YY == y) & (XX >= 247) & (XX <= 258) & union
        put(m, 'steel', 1)
    # fivela da capa no ombro
    img[116, 257] = RC['f_yel'][1]
    return union


def espada():
    # espada embainhada encostada no tronco, à direita do cavaleiro
    bainha = capsule((271, 151), (268, 124), 1.4, 1.2)
    put(bainha, 'leather', 1); put(bainha & ~np.roll(bainha, 1, 1), 'leather', 2)
    put((YY == 122) & (XX >= 265) & (XX <= 271), 'steel', 3); put((YY == 123) & (XX >= 265) & (XX <= 271), 'steel', 1)
    put((XX >= 267) & (XX <= 268) & (YY >= 117) & (YY <= 121), 'leather', 0)
    put(ellipse(267.5, 116, 1.4, 1.2), 'steel', 4)
    img[115, 267] = RC['steel'][5]
    return bainha | ((YY >= 115) & (YY <= 123) & (XX >= 265) & (XX <= 271))


def elmo_corvo():
    helm = ellipse(201, 147, 5.0, 4.4) & (YY <= 150)
    L = light_dir(201, 147)
    idx = shade(helm, 'steel', base=0.3, k=0.65, Rr=3, L=L, rim_thr=0.3)
    put(helm, 'steel', idx)
    put((YY == 147) & (XX >= 197) & (XX <= 205), 'steel', 0)          # fenda do visor
    for x in (199, 201, 203):
        img[149, x] = RC['steel'][0]                                     # respiros
    put(helm & ~np.roll(helm, -1, 0), 'out', 0)
    # pluma vermelha caída
    pl = ellipse(193.5, 146, 3.2, 1.7) | ellipse(190.5, 148, 2.0, 1.3)
    put(pl & ~helm, 'cloth', 2); put(pl & ~helm & ~np.roll(pl, 1, 0), 'cloth', 3)
    return helm | pl


def corvo():
    # corvo empoleirado na joelheira, recortado contra a planície clara, de olho no pão da mão do cavaleiro
    body = ellipse(233.0, 119.0, 3.6, 2.4)
    head = ellipse(229.2, 116.0, 1.9, 1.8)
    tail = poly([(236, 118), (240, 117), (241, 119), (236, 121)])
    crow = body | head | tail
    put(crow, 'out', 0)
    put(body & (YY <= 119) & (XX >= 233), 'steel', 1)                  # brilho azulado da pena
    put(crow & ~np.roll(crow, 1, 0) & (XX <= 236), 'steel', 3)          # recorte voltado ao sol (alto/esquerda)
    img[115, 229] = RC['steel'][4]                                       # olho com brilho
    img[116, 227] = RC['out'][0]; img[117, 226] = RC['out'][0]           # bico apontando para o pão
    img[121:124, 232] = RC['out'][0]; img[121:124, 234] = RC['out'][0]   # pernas na joelheira
    return crow


def migalhas():
    for (x, y) in [(223, 131)]:
        img[y, x] = RC['path'][3]


def frente(protegido):
    topo = 152 + np.round(2 * np.sin(XX / 7.0) + 1.5 * np.sin(XX / 2.3 + 1)).astype(int)
    m = (YY >= topo) & ~protegido
    yy = np.clip((YY - 152) / 28.0, 0, 1)
    n = gaussian_filter(rng.standard_normal((H, W)), 1.1); n /= n.std()
    v = 4.2 - 3.0 * yy + 0.9 * n
    base = np.clip(np.round(v), 0, 4)
    put(m, 'grass', base)
    # lâminas altas em primeiro plano (câmera baixa): ponta clara de contraluz, base escura
    for _ in range(420):
        x0 = rng.uniform(-4, W + 4); yb = rng.uniform(158, 184)
        ln = rng.uniform(6, 16) * (0.5 + (yb - 150) / 34)
        lean = rng.uniform(-0.35, 0.35)
        steps = int(ln)
        for s in range(steps):
            y = int(yb - s); x = int(round(x0 + lean * s))
            if 0 <= x < W and 0 <= y < H and not protegido[y, x] and y >= 146:
                f = s / max(steps - 1, 1)
                tone = 2 + int(f * 3.2)
                if f > 0.85:
                    tone = 6 if rng.random() < 0.5 else 5
                img[y, x] = RC['grass'][min(tone, 6)]
    # flores multicoloridas (aglomerados de 2-4 px na frente, 1-2 px mais atrás), sem grade regular
    keys = ['f_red', 'f_yel', 'f_vio', 'f_wht', 'f_pnk', 'f_blu']
    for _ in range(170):
        x = rng.uniform(0, W); y = 150 + 30 * rng.random() ** 0.7
        k = keys[rng.integers(len(keys))]; c = RC[k]
        size = 0.6 + (y - 150) / 30 * 2.0 * rng.uniform(0.7, 1.2)
        fm = (np.hypot(XX - x, YY - y) <= size) & ~protegido
        if not fm.any():
            continue
        # caule
        for s in range(1, int(3 + size * 2)):
            yy2, xx2 = int(y + size + s), int(x)
            if 0 <= yy2 < H and 0 <= xx2 < W and not protegido[yy2, xx2]:
                img[yy2, xx2] = RC['grass'][1]
        img[fm] = c[0] if len(c) > 2 else c[0]
        top = fm & (YY < y + 0.3)
        img[top] = c[1] if len(c) > 2 else c[1]
        if len(c) > 2:
            hl = fm & (np.hypot(XX - (x - size * 0.4), YY - (y - size * 0.4)) <= max(size * 0.45, 0.5))
            img[hl] = c[2]
        if size > 1.6 and round(y) < H and round(x) < W:
            img[int(round(y)), int(round(x))] = RC['f_yel'][1] if k != 'f_yel' else RC['f_red'][0]


def sombras_chao(knight, tree_m, helm_m):
    # sombra projetada para a frente e à direita (sol baixo atrás, à esquerda dos objetos)
    sun = np.array(SUN)
    def proj(mask, fy=0.9, ground=150, length=1.0):
        ys, xs = np.nonzero(mask & (YY >= ground - 14))
        out = np.zeros((H, W), bool)
        for x, y in zip(xs, ys):
            hgt = ground - y
            if hgt < 0:
                continue
            dvec = np.array([x, ground]) - sun; dvec /= np.linalg.norm(dvec)
            px = x + dvec[0] * hgt * length * 1.3; py = ground + abs(dvec[1]) * hgt * fy * length + 1
            if 0 <= int(py) < H and 0 <= int(px) < W:
                out[int(py), int(px)] = True
        return binary_dilation(out, iterations=1)
    sk = proj(knight, ground=150) | ((ellipse(238, 151, 17, 2.5)))
    st = proj(tree_m, ground=154, length=0.7) | ellipse(285, 157, 22, 3)
    sh = proj(helm_m, ground=151) | ellipse(201, 151.5, 6, 1.5)
    return sk, st, sh


def cena():
    ceu()
    colina_castelo()
    planicie_vila()
    pm, _ = caminho()
    campo_medio(pm)
    tm, can, blobs = arvore()
    P, mat, ordem = cavaleiro()
    knight = np.zeros((H, W), bool)
    for k in ordem:
        knight |= P[k]
    helm_shape = ellipse(201, 147, 5.0, 4.4) & (YY <= 150)
    sk, st, sh = sombras_chao(knight, tm, helm_shape)
    # primeiro plano (grama esmeralda + flores) antes dos objetos, que ficam por cima
    frente(np.zeros((H, W), bool))
    # sombras projetadas sobre o chão (só onde é chão), em tons da rampa da grama
    chao = YY >= 140
    put(st & chao & ~tm, 'grass', 1)
    put(sk & chao & ~knight, 'grass', 0)
    put(sh & chao & ~helm_shape, 'grass', 0)
    own = pinta_arvore(tm, can, blobs)
    espada()
    pinta_cavaleiro(P, mat, ordem)
    # oclusão de contato: costas no tronco
    back = binary_dilation(knight, iterations=1) & tm & ~knight
    put(back, 'bark', 0)
    elmo_corvo()
    corvo()
    migalhas()
    # tufos de grama na frente dos pés, da base do tronco e do elmo (ancoram no chão)
    for _ in range(70):
        x = int(rng.uniform(190, 312)); y = int(rng.uniform(150, 157))
        for s in range(int(rng.integers(2, 5))):
            if 0 <= y - s < H:
                img[y - s, x] = RC['grass'][min(2 + s, 5)]
    out = img.copy()
    return out


def main():
    miniaturas()
    out = cena()
    cores = {tuple(c) for c in out.reshape(-1, 3)}
    fora = cores - PAL
    assert not fora, f'cores fora da paleta: {fora}'
    Image.fromarray(out, 'RGB').save(os.path.join(AQUI, 'cena.png'))
    Image.fromarray(out, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(AQUI, 'cena_x4.png'))
    print('cores na cena:', len(cores), '| paleta mestre:', len(PAL))


if __name__ == '__main__':
    main()
