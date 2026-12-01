"""Cena: cavaleiro de armadura sentado, escorado numa árvore (2º plano), campo florido esmeralda (1º plano),
caminho até a vila no pé da colina e castelo fortificado no topo (último plano).

Roteiro escolhido: variante 2 de roteiro.py --seed 206 (horizonte alto e chão dominante; cavaleiro de frente olhando
para fora da cena; pouco antes da chuva, céu escuro e chão iluminado; complementar laranja x azul; personagem médio;
horizonte fora do meio; detalhe = rastro de ação recente: flecha cravada no tronco a um palmo da cabeça).
Padrões quebrados: horizonte fora do meio (y=62 de 180), luz vindo da direita (sol baixo entrando por baixo das nuvens),
caminho entrando pela lateral direita (e não pela borda de baixo).

Pintura direta em índices de paleta (nenhuma cor fora da paleta mestre, alfa sempre 255).
Uso: python -I gerar_cena.py  -> cena.png, cena_x4.png, ossos_x8.png, painel_x4.png, cena_cinza_x2.png, _uniao.npy
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
YH = 62                       # horizonte (34% da altura: fora do meio)
rng = np.random.default_rng(206)

# ---------------------------------------------------------------- paleta mestre
PAL = {
    # céu de tempestade (escuro -> claro) e bordas de nuvem tocadas pelo sol baixo
    'S0': '1c2036', 'S1': '272e4a', 'S2': '343e5e', 'S3': '465276', 'S4': '5f6a8a', 'S5': '8a8c9e',
    'C1': 'b49f86', 'C2': 'e6c48e',
    # colina distante (enevoada), castelo, vila
    'H0': '536c72', 'H1': '5f7c78', 'H2': '6e8a7c',
    'K0': '565b74', 'K1': '686c86', 'K2': '807f94',
    'V0': '857f74', 'V1': 'a29884', 'R0': '76575a', 'R1': '8e6658',
    # campos enevoados (meio-fundo)
    'G0': '3c6658', 'G1': '4f7c60', 'G2': '6a9668',
    # esmeralda (frente)
    'E0': '0a3328', 'E1': '11553c', 'E2': '18744a', 'E3': '22955a', 'E4': '3cb86c', 'E5': '86de8c',
    # caminho de terra
    'P0': '574334', 'P1': '81634a', 'P2': 'a5845c', 'P3': 'cfac74', 'PF': '9e9884',
    # casca e copa
    'B0': '261b20', 'B1': '402d29', 'B2': '624433', 'B3': '8c6544',
    'T0': '0e2b28', 'T1': '1a4634', 'T2': '2a663e', 'T3': '4f8a44', 'T4': '86ad52',
    # aço (sombra fria -> brilho quente)
    'A0': '1b2034', 'A1': '333b57', 'A2': '56607e', 'A3': '8792aa', 'A4': 'c7c6c4', 'A5': 'f6e8c8',
    # sobreveste laranja (acento saturado do ponto focal)
    'O0': '5c1f1c', 'O1': '9c3420', 'O2': 'd65a2a', 'O3': 'f49040',
    # pele
    'K_s0': '6e3e32', 'K_s1': 'a86a4e', 'K_s2': 'dc9c70',
    # flores
    'Fr0': '8c1a2c', 'Fr1': 'e8384c', 'Fy0': 'c6961c', 'Fy1': 'ffe066', 'Fv0': '5a2c8c', 'Fv1': 'a46ade',
    'Fw1': 'f2f2ea', 'Fp1': 'f28cba', 'Fb1': '5ca8ff',
    # contorno
    'OL': '110d18',
}
NOMES = list(PAL)
IDX = {n: i for i, n in enumerate(NOMES)}
RGB = np.array([[int(PAL[n][k:k + 2], 16) for k in (0, 2, 4)] for n in NOMES], np.uint8)


def ids(*ns):
    return np.array([IDX[n] for n in ns])


C = np.zeros((H, W), int)     # canvas de índices
YY, XX = np.mgrid[0:H, 0:W]
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + 0.5) / 16 - 0.5
BAY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]


def ruido(escala, semente, oit=3):
    r = np.random.default_rng(semente); acc = np.zeros((H, W)); amp = 1; tot = 0
    for o in range(oit):
        s = max(2, int(escala / 2 ** o)); g = r.random((H // s + 3, W // s + 3))
        z = ndi.zoom(g, s, order=3)[:H, :W]; acc += amp * z; tot += amp; amp *= 0.5
    acc /= tot; return (acc - acc.min()) / (acc.max() - acc.min() + 1e-9)


def mascara_poly(pts):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
    return np.array(im, bool)


def mascara_elipse(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1.0


def mascara_capsula(p0, p1, r):
    p0 = np.array(p0, float); p1 = np.array(p1, float); d = p1 - p0
    t = np.clip(((XX - p0[0]) * d[0] + (YY - p0[1]) * d[1]) / (d @ d + 1e-9), 0, 1)
    return (XX - p0[0] - t * d[0]) ** 2 + (YY - p0[1] - t * d[1]) ** 2 <= r * r


LUZ = np.array([0.82, -0.30, 0.48]); LUZ /= np.linalg.norm(LUZ)   # sol baixo vindo da direita


def intensidade(m, achat=1.0, raio=None):
    """Campo contínuo de luz da peça: normal a partir de um campo de altura (distância à borda) na área visível."""
    d = ndi.distance_transform_edt(m)
    if raio is not None: d = np.minimum(d, raio)
    h = np.sqrt(d); h = ndi.gaussian_filter(h, 0.8)
    gy, gx = np.gradient(h)
    n = np.stack([-gx * achat, -gy * achat, np.full_like(h, 0.55)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n @ LUZ


def int_capsula(p0, p1, r):
    """Normal analítica de um cilindro (membro): deslocamento perpendicular ao eixo / raio."""
    p0 = np.array(p0, float); p1 = np.array(p1, float); d = p1 - p0
    t = np.clip(((XX - p0[0]) * d[0] + (YY - p0[1]) * d[1]) / (d @ d + 1e-9), 0, 1)
    ox = (XX - p0[0] - t * d[0]) / r; oy = (YY - p0[1] - t * d[1]) / r
    nz = np.sqrt(np.clip(1 - ox ** 2 - oy ** 2, 0.02, 1))
    return ox * LUZ[0] + oy * LUZ[1] + nz * LUZ[2]


def int_elipse(cx, cy, rx, ry):
    ox = (XX - cx) / rx; oy = (YY - cy) / ry; nz = np.sqrt(np.clip(1 - ox ** 2 - oy ** 2, 0.02, 1))
    return ox * LUZ[0] + oy * LUZ[1] + nz * LUZ[2]


def int_linhas(m):
    """Forma qualquer tratada como volume: normal pelas extensões por linha (horizontal) e por coluna (vertical)."""
    xl = np.where(m, XX, 999).min(1)[:, None]; xr = np.where(m, XX, -1).max(1)[:, None]
    yt = np.where(m, YY, 999).min(0)[None, :]; yb = np.where(m, YY, -1).max(0)[None, :]
    ox = (2 * (XX - xl) / np.maximum(xr - xl, 1) - 1) * 0.9; oy = (2 * (YY - yt) / np.maximum(yb - yt, 1) - 1) * 0.5
    nz = np.sqrt(np.clip(1 - ox ** 2 - oy ** 2, 0.02, 1))
    return ox * LUZ[0] + oy * LUZ[1] + nz * LUZ[2]


def rampa(m, nomes, lo, hi, I=None, extra=0.0, dither=0.0):
    """Quantiza o campo de luz da peça nos tons da rampa daquela peça."""
    if I is None: I = intensidade(m)
    t = (I - lo) / (hi - lo) + extra + dither * BAY
    k = np.clip(np.floor(t * len(nomes)), 0, len(nomes) - 1).astype(int)
    C[m] = ids(*nomes)[k[m]]


def pinta(m, nome):
    C[m] = IDX[nome]


# ================================================================ 1. céu de tempestade
def ceu():
    m = YY < YH + 6
    base = 0.09 + np.clip((YY - 2) / 66.0, 0, 1) ** 1.25 * 0.46               # escuro em cima, mais claro perto do horizonte
    nuv = ruido(26, 11, 4); nuv2 = ruido(9, 12, 2)
    dens = np.clip((nuv * 0.8 + nuv2 * 0.2 - 0.38) * 2.6, 0, 1) * np.clip(1.2 - YY / 70.0, 0, 1)
    rasgo = np.exp(-((XX - 288) / 78.0) ** 2 - ((YY - 30) / 17.0) ** 2)  # rasgo de luz por baixo das nuvens, à direita
    # borda da nuvem voltada para o sol (direita/baixo) fica iluminada
    viz = np.roll(np.roll(dens, -3, 1), -2, 0)
    borda = np.clip(dens - viz, 0, 1) * (0.4 + 1.6 * rasgo)
    v = base - 0.30 * dens + 0.55 * rasgo * (1 - 0.6 * dens) + 1.5 * borda + 0.03 * BAY
    niveis = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'C1', 'C2']
    cortes = [0.07, 0.16, 0.26, 0.37, 0.50, 0.66, 0.80]
    k = np.digitize(v, cortes)
    C[m] = ids(*niveis)[k[m]]


# ================================================================ 2. colina, castelo, serra distante
def y_colina(x):
    x = np.asarray(x, float); pico = 258
    esq = 34 + ((x - pico + 14) / 82.0) ** 2 * 28
    dir_ = 34 + ((x - pico - 14) / 78.0) ** 2 * 26
    y = np.where(x < pico - 14, esq, np.where(x > pico + 14, dir_, 34.0))
    y = y + 1.2 * np.sin(x * 0.21) + 0.8 * np.sin(x * 0.53 + 1)
    return np.minimum(y, YH + 2)


def fundo_distante():
    # serra baixa à esquerda, quase na cor do céu (mais névoa que a colina)
    serra = YH - 5 - 3 * np.sin(XX[0] * 0.05 + 0.7) - 2 * np.sin(XX[0] * 0.13)
    for x in range(W):
        for y in range(int(serra[x]), YH + 3):
            C[y, x] = IDX['S4'] if y < serra[x] + 2 else IDX['H0']
    # colina: lado direito iluminado, esquerdo na sombra (2-3 tons, sem textura)
    yc = y_colina(XX[0])
    m = (YY >= yc[None, :]) & (YY < YH + 4) & (XX > 150)
    inc = np.gradient(yc)                                   # inclinação: encosta voltada à direita sobe para a luz
    I = np.broadcast_to(-inc[None, :], (H, W)) * 0.9 + 0.1 * (YY - yc[None, :]) / 20
    k = np.where(I < -0.35, 0, np.where(I < 0.55, 1, 2))
    C[m] = ids('H0', 'H1', 'H2')[k[m]]
    # bosques simplificados na encosta (massas de 1 tom)
    for cx, cy, rx, ry in [(205, 50, 6, 3), (222, 45, 5, 2.5), (296, 46, 7, 3), (186, 56, 5, 2.5), (310, 50, 6, 3)]:
        mm = mascara_elipse(cx, cy, rx, ry) & m
        C[mm] = IDX['H0']; C[mm & (XX > cx + rx * 0.3)] = IDX['H1']
    castelo()


def torre(x0, x1, ytop, ybase, ameias=True, cone=False):
    m = (XX >= x0) & (XX <= x1) & (YY >= ytop) & (YY <= ybase)
    larg = x1 - x0 + 1; t = (XX - x0) / max(larg - 1, 1)
    k = np.where(t < 0.3, 0, np.where(t > 0.66, 2, 1))
    C[m] = ids('K0', 'K1', 'K2')[k[m]]
    if ameias:
        for x in range(x0, x1 + 1):
            if (x - x0) % 2 == 1: C[ytop, x] = C[ytop - 1, x] if ytop > 0 else C[ytop, x]
        C[ytop + 1, x0:x1 + 1] = np.where(np.arange(x0, x1 + 1) < x0 + larg * 0.3, IDX['K0'], C[ytop + 1, x0:x1 + 1])
    if cone:
        cx = (x0 + x1) / 2
        for i, y in enumerate(range(ytop - 4, ytop)):
            hw = (i + 1) * (larg / 2 + 0.5) / 4
            for x in range(int(np.floor(cx - hw)), int(np.ceil(cx + hw)) + 1):
                C[y, x] = IDX['R1'] if x >= cx else IDX['R0']


def castelo():
    # muralha
    m = (XX >= 234) & (XX <= 283) & (YY >= 27) & (YY <= 38)
    C[m] = IDX['K1']; C[m & (YY == 27) & (XX % 2 == 0)] = C[26, 240]          # ameias
    C[(YY == 28) & (XX >= 234) & (XX <= 283)] = IDX['K0']                     # sombra sob as ameias
    C[(XX >= 276) & (XX <= 283) & (YY >= 29) & (YY <= 38)] = IDX['K2']        # pano de muralha voltado à luz
    torre(229, 235, 19, 39, cone=True)
    torre(280, 286, 20, 40, cone=True)
    torre(249, 264, 12, 30)                                                   # torre de menagem
    torre(254, 258, 5, 12, ameias=False, cone=False)
    C[4, 254:259] = C[3, 254]
    for x in range(254, 259, 2): C[4, x] = IDX['K1']
    C[0:4, 256] = IDX['K0']; C[0, 257:259] = IDX['O1']; C[1, 257] = IDX['O1']  # mastro e flâmula laranja
    for (x, y) in [(252, 17), (260, 17), (252, 22), (232, 25), (283, 26), (240, 31), (270, 31), (256, 8)]:
        C[y, x] = IDX['K0']                                                   # janelas
    C[34:39, 257:261] = IDX['K0']; C[33, 258:260] = IDX['K0']                 # portão
    # base do castelo assentada na colina: oclusão de contato
    C[39, 230:287] = np.where(C[39, 230:287] == IDX['K2'], IDX['K1'], IDX['H0'])


# ================================================================ 3. vila no pé da colina
def vila():
    casas = []
    r = np.random.default_rng(7)
    for x in range(166, 296, 7):
        if 207 <= x <= 218: continue                    # deixa a entrada do caminho
        base = int(63 + r.integers(-2, 3) - (1 if x > 240 else 0))
        casas.append((x + int(r.integers(-1, 2)), base, int(r.integers(5, 8)), int(r.integers(3, 5))))
    for x in range(176, 290, 11):
        if 204 <= x <= 222: continue
        casas.append((x, 59 + int(r.integers(-1, 2)), int(r.integers(5, 7)), 3))
    casas.sort(key=lambda c: c[1])
    for x0, base, w, hp in casas:
        x1 = x0 + w - 1; ytop = base - hp
        C[ytop:base + 1, x0:x1 + 1] = IDX['V1']; C[ytop:base + 1, x0] = IDX['V0']
        C[base - 1, x0 + 2] = IDX['V0']                             # porta/janela
        hr = (w + 1) // 2
        for i in range(hr):
            y = ytop - hr + i
            xa, xb = x0 + hr - 1 - i - (1 if i == hr - 1 else 0), x1 - hr + 1 + i + (1 if i == hr - 1 else 0)
            for x in range(xa, xb + 1):
                C[y, x] = IDX['R1'] if x >= (x0 + x1) / 2 else IDX['R0']
        C[base + 1, x0 - 1:x1 + 1] = IDX['G0']                      # oclusão de contato
    # igreja com torre e flecha
    x0 = 196; C[45:61, x0:x0 + 4] = IDX['V1']; C[45:61, x0] = IDX['V0']
    for i, y in enumerate(range(39, 45)):
        hw = i // 2
        C[y, x0 + 1 - hw:x0 + 3 + hw] = IDX['R0']; C[y, x0 + 2:x0 + 3 + hw] = IDX['R1']
    C[48, x0 + 2] = IDX['V0']
    C[57:62, 190:198] = IDX['V1']; C[57:62, 190] = IDX['V0']; C[55, 191:197] = IDX['R0']; C[56, 190:198] = IDX['R0']
    C[55:57, 194:198] = IDX['R1']


# ================================================================ 4. chão: campos, prado, caminho
def nevoa(y):
    return np.clip(14.0 / (np.maximum(y, YH + 1) - 60) - 0.12, 0, 1)


CAMINHO = [(214, 63), (207, 69), (201, 76), (205, 85), (222, 95), (255, 107), (296, 120), (340, 133)]


def largura(y):
    return 0.8 + (y - YH) * 0.42


def eixo_caminho(y):
    ys = [p[1] for p in CAMINHO]; xs = [p[0] for p in CAMINHO]
    return np.interp(y, ys, xs)


def chao():
    m = YY >= YH + 1
    f0 = nevoa(YY)
    # parcelas de campo no meio-fundo (linhas convergindo para um ponto de fuga e divisas em perspectiva)
    vx = 210
    ang = np.arctan2(XX - vx, (YY - YH + 0.5)); faixa = np.floor((ang + 1.6) * 3.2 + 0.4 * np.sin(YY * 0.3)).astype(int)
    prof = np.floor(np.log(np.maximum(YY - YH, 1)) * 3.2).astype(int)
    parcela = (faixa * 7 + prof * 13) % 5
    lum = ruido(30, 21, 3); tuf = ruido(7, 22, 2)
    f = f0 + 0.06 * (ruido(18, 23, 2) - 0.5)          # divisas entre faixas onduladas, não retas
    out = np.zeros((H, W), int)
    # banda distante (névoa alta): parcelas chapadas G1/G2/H1 com divisas G0
    far = f >= 0.5
    out[far] = ids('H1', 'G1', 'H2', 'G1', 'H1')[parcela[far]]
    # banda intermediária: parcelas G0..G2 e E2, textura de 1 px rara
    mid = (f >= 0.22) & (f < 0.5)
    tm = ids('G1', 'G2', 'E2', 'G2', 'G0')[parcela[mid]]
    out[mid] = tm
    # prado (2º plano): esmeralda com tufos de 2 px
    pr = (f >= 0.06) & (f < 0.22)
    v = lum * 0.6 + tuf * 0.4
    k = np.digitize(v, [0.32, 0.55, 0.78])
    out[pr] = ids('E1', 'E2', 'E3', 'E4')[k[pr]]
    # frente: esmeralda viva
    fr = f < 0.06
    k2 = np.digitize(lum * 0.6 + tuf * 0.4, [0.27, 0.45, 0.68])
    out[fr] = ids('E0', 'E1', 'E2', 'E3')[k2[fr]]
    # transições contínuas: dithering só na faixa de encontro das bandas
    for lim in (0.5, 0.22, 0.06):
        z = (np.abs(f - lim) < 0.035) & ((BAY + 0.5) < 0.5)
        acima = np.roll(out, -3, 0)
        out[z & m] = acima[z & m]
    C[m] = out[m]
    # divisas e sebes do meio-fundo (escuras, cada vez mais finas)
    div = (np.diff(prof, axis=0, prepend=prof[:1]) != 0) & (f > 0.2) & (f < 0.85) & ((faixa % 3) != 1)
    C[div & m] = IDX['G0']
    lat = (np.diff(faixa, axis=1, prepend=faixa[:, :1]) != 0) & (f > 0.3) & (f < 0.85)
    C[lat & m] = IDX['G0']
    caminho()


def caminho():
    for y in range(YH + 1, H):
        xc = eixo_caminho(y); w = largura(y)
        f = float(nevoa(y))
        for x in range(int(xc - w / 2 - 1), int(xc + w / 2 + 2)):
            if not (0 <= x < W): continue
            u = (x - xc) / (w / 2 + 1e-6)
            if abs(u) > 1: continue
            # bordas mordidas por tufos (mais perto, mais mordidas)
            if abs(u) > 0.8 and rng.random() < 0.35 * (1 - f): continue
            if f > 0.45: nm = 'PF'
            elif f > 0.2: nm = 'P2' if u > -0.5 else 'P1'
            else:
                nm = 'P3' if u > 0.25 else 'P2'                         # lado da luz mais claro
                if abs(abs(u) - 0.45) < 0.08 and y > 100: nm = 'P1'    # sulcos das rodas
                if u < -0.8: nm = 'P1'
            C[y, x] = IDX[nm]
    # pedras pequenas no caminho perto
    for _ in range(14):
        y = int(rng.integers(104, 134)); xc = eixo_caminho(y); w = largura(y)
        x = int(xc + rng.uniform(-0.6, 0.6) * w / 2)
        if 0 <= x < W - 1: C[y, x] = IDX['P0']; C[y - 1, x + 1] = IDX['P3']


def arvoretas():
    """Fileira de árvores e arbustos ao longo do caminho, diminuindo com a distância (continuidade entre planos)."""
    pts = [(222, 66, 1.4), (198, 70, 1.8), (190, 76, 2.2), (232, 84, 2.6), (186, 86, 2.8), (250, 92, 3.2),
           (172, 96, 3.6), (290, 99, 4.0), (150, 72, 1.8), (130, 80, 2.4), (300, 76, 2.0), (160, 64, 1.3),
           (275, 70, 1.6), (240, 72, 1.8), (310, 90, 3.4)]
    for cx, cy, r in sorted(pts, key=lambda p: p[1]):
        f = float(nevoa(cy + r))
        m = mascara_elipse(cx, cy, r * 1.15, r)
        # sombra projetada à esquerda (luz da direita)
        sh = mascara_elipse(cx - r * 1.4, cy + r * 0.8, r * 1.3, max(0.8, r * 0.35)) & ~m & (YY > YH)
        C[sh] = IDX['G0'] if f > 0.25 else IDX['E1']
        if f > 0.35:
            C[m] = IDX['H0']; C[m & (XX >= cx + r * 0.2)] = IDX['G1']
        else:
            rampa(m, ['T1', 'T2', 'T3'], -0.4, 0.8)
        tr = (XX == int(round(cx))) & (YY > cy + r - 1) & (YY <= cy + r + max(1, r * 0.5))
        C[tr] = IDX['B1']


# ================================================================ 5. árvore do 2º plano
TRONCO_X = 97


def arvore():
    # sombra longa da copa e do tronco para a esquerda, no chão
    sh = (mascara_elipse(46, 140, 48, 7) | mascara_poly([(84, 138), (110, 140), (60, 146), (20, 147), (28, 141)])) & (YY > 118)
    rec = C.copy()
    lado = {IDX['E2']: 'E1', IDX['E3']: 'E2', IDX['E4']: 'E2', IDX['E1']: 'E0'}
    for a, b in lado.items(): C[sh & (rec == a)] = IDX[b]
    # tronco: cilindro, luz da direita, casca com sulcos verticais
    m = mascara_poly([(78, 141), (84, 138), (87, 128), (89, 100), (89, 80), (86, 70), (76, 58), (66, 48), (70, 46),
                      (82, 55), (93, 64), (98, 56), (100, 40), (104, 40), (104, 60), (110, 62), (126, 50), (130, 53),
                      (110, 72), (106, 84), (106, 104), (108, 128), (110, 137), (116, 140)])
    # largura local para o cilindro
    xl = np.where(m, XX, 999).min(1); xr = np.where(m, XX, -1).max(1)
    t = (XX - xl[:, None]) / np.maximum(xr - xl, 1)[:, None]
    nx = 2 * t - 1; I = nx * 0.85 + 0.15
    I = I + 0.25 * (ruido(4, 31, 1) - 0.5)
    rampa(m, ['B0', 'B1', 'B2', 'B3'], -0.9, 1.0, I=I)
    # sulcos: traços verticais 1 px escuros, um tom abaixo
    sul = ruido(2, 32, 1)
    vert = ndi.uniform_filter1d((sul > 0.72).astype(float), 5, axis=0) > 0.5
    for a, b in [('B3', 'B2'), ('B2', 'B1'), ('B1', 'B0')]:
        C[m & vert & (C == IDX[a]) & ((XX % 3) != 0)] = IDX[b]
    C[m & (XX == xl[:, None])] = IDX['OL']; C[m & (XX == xr[:, None]) & (YY > 70)] = IDX['B1']
    copa()
    return m


def copa():
    r = np.random.default_rng(41)
    blobs = [(64, 30, 26, 18), (100, 18, 30, 17), (138, 30, 26, 17), (40, 46, 18, 12), (160, 46, 16, 11),
             (82, 50, 20, 11), (122, 52, 20, 10), (100, 40, 22, 12), (20, 38, 12, 9), (172, 34, 10, 9), (58, 8, 18, 10),
             (140, 8, 18, 10)]
    uniao = np.zeros((H, W), bool)
    for b in blobs: uniao |= mascara_elipse(*b)
    # contorno recortado em folhas: borda irregular
    borda = uniao & ~ndi.binary_erosion(uniao, iterations=3)
    corta = borda & (ruido(3, 43, 1) < 0.38)
    uniao &= ~corta
    uniao = ndi.binary_opening(uniao, iterations=1)
    # aglomerados: cada aglomerado sombreado pela própria normal (3-5 tons por cacho)
    sub = []
    for _ in range(85):
        cx = r.uniform(14, 182); cy = r.uniform(0, 64); rr = r.uniform(5, 9)
        sub.append((cx, cy, rr))
    sub.sort(key=lambda s: s[1])
    Itot = np.full((H, W), -0.6)
    for cx, cy, rr in sub:
        mm = mascara_elipse(cx, cy, rr * 1.2, rr) & uniao
        if not mm.any(): continue
        nx = (XX - cx) / (rr * 1.2); ny = (YY - cy) / rr; nz = np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0.05, 1))
        I = nx * LUZ[0] + ny * LUZ[1] + nz * LUZ[2]
        Itot[mm] = I[mm] - 0.25 * (cy > 44)                                  # parte de baixo da copa mais escura
    # escurece a parte baixa e o lado esquerdo da massa inteira (copa como volume único)
    Itot += 0.35 * (XX - 100) / 90 - 0.35 * np.clip((YY - 30) / 40, 0, 1)
    k = np.digitize(Itot, [-0.15, 0.25, 0.6, 0.95])
    C[uniao] = ids('T0', 'T1', 'T2', 'T3', 'T4')[k[uniao]]
    # contorno seletivo: lado de luz no tom mais escuro da rampa, sombra/baixo no contorno
    ext = uniao & ~ndi.binary_erosion(uniao)
    fora_dir = ext & ~np.roll(uniao, -1, 1)
    C[ext] = IDX['T0']; C[fora_dir & (YY < 50)] = IDX['T1']
    # buracos no céu
    for (x, y) in [(70, 20), (112, 28), (48, 40), (150, 22)]:
        mm = mascara_elipse(x, y, 2, 1.5) & uniao
        C[mm] = IDX['S1']


# ================================================================ 6. cavaleiro (ossos -> peças)
CX = 97
OSSOS = {
    'cabeca_topo': (96, 104), 'cabeca': (96, 108), 'queixo': (96, 112), 'pescoco': (97, 115),
    'ombro_d': (89, 117), 'ombro_e': (105, 117), 'peito': (98, 122), 'pelve': (97, 136),
    'quadril_d': (93, 135), 'quadril_e': (101, 135),
    'joelho_d': (83, 121), 'tornozelo_d': (76, 135), 'pe_d': (73, 137),
    'joelho_e': (108, 141), 'tornozelo_e': (111, 148), 'pe_e': (113, 150),
    'cotovelo_d': (84, 119), 'pulso_d': (89, 124), 'mao_d': (90, 127),
    'cotovelo_e': (112, 123), 'pulso_e': (113, 132), 'mao_e': (114, 134), 'elmo': (117, 137),
}
LIGACOES = [('cabeca_topo', 'queixo'), ('queixo', 'pescoco'), ('pescoco', 'peito'), ('peito', 'pelve'),
            ('pescoco', 'ombro_d'), ('pescoco', 'ombro_e'), ('pelve', 'quadril_d'), ('pelve', 'quadril_e'),
            ('quadril_d', 'joelho_d'), ('joelho_d', 'tornozelo_d'), ('tornozelo_d', 'pe_d'),
            ('quadril_e', 'joelho_e'), ('joelho_e', 'tornozelo_e'), ('tornozelo_e', 'pe_e'),
            ('ombro_d', 'cotovelo_d'), ('cotovelo_d', 'pulso_d'), ('pulso_d', 'mao_d'),
            ('ombro_e', 'cotovelo_e'), ('cotovelo_e', 'pulso_e'), ('pulso_e', 'mao_e')]
CONTATOS = ['pelve', 'pe_d', 'pe_e', 'elmo']     # pelve no chão, costas no tronco, pés no chão, mão no elmo
ACO = ['A0', 'A1', 'A2', 'A3', 'A4']


def aco(m, I, extra=0.0, spec=True):
    rampa(m, ACO, -0.4, 1.05, I=I, extra=extra)
    if spec and m.any():   # brilho especular pontual (metal: contraste alto)
        alvo = m & (I >= np.max(I[m]) - 0.015) & (I > 0.75)
        C[alvo] = IDX['A5']
    return m


def membro(add, nome, p0, p1, r, extra=0.0, spec=True):
    m = mascara_capsula(p0, p1, r); add(nome, m, 'aco'); aco(m, int_capsula(p0, p1, r), extra, spec); return m


def cavaleiro():
    O = OSSOS; pecas = []

    def add(nome, m, material):
        pecas.append((nome, m, material)); return m
    # espada encostada no tronco (à esquerda do observador), ponta na grama
    lam = mascara_capsula((66, 140), (67, 120), 0.8)
    add('lamina', lam, 'aco'); C[lam] = IDX['A2']; C[lam & (XX >= 67 + (140 - YY) * 1 / 20)] = IDX['A4']
    guarda = (YY == 119) & (XX >= 64) & (XX <= 70)
    punho = (YY >= 115) & (YY <= 118) & (XX >= 67) & (XX <= 68)
    add('guarda', guarda | punho, 'couro')
    C[guarda] = IDX['B1']; C[119, 69:71] = IDX['B3']; C[punho] = IDX['B2']; C[punho & (XX == 67)] = IDX['B1']
    C[114, 67:69] = IDX['O1']
    # peitoral — a coluna curva contra o apoio (linha de ação pelve -> peito -> pescoço -> cabeça)
    tor = mascara_poly([(90, 116), (104, 116), (106, 120), (104, 130), (91, 130), (88, 120)])
    add('peitoral', tor, 'aco'); aco(tor, int_linhas(tor))
    C[tor & (XX == 97) & (YY >= 118) & (YY <= 127)] = IDX['A3']           # quilha do peitoral
    # sobreveste laranja do peito à pelve (dobra no colo)
    sv = mascara_poly([(92, 123), (103, 123), (106, 138), (89, 138)])
    add('sobreveste', sv, 'pano')
    rampa(sv, ['O0', 'O1', 'O1', 'O2', 'O3'], -0.2, 1.6, I=int_linhas(sv))
    C[sv & (XX == 96) & (YY > 131)] = IDX['O1']; C[sv & (XX == 101) & (YY > 132)] = IDX['O1']
    C[(YY == 129) & (XX >= 91) & (XX <= 104)] = IDX['B1']; C[129, 98] = IDX['A4']; C[129, 99] = IDX['A3']
    # ombreiras
    for lado, (ox, oy) in (('d', O['ombro_d']), ('e', O['ombro_e'])):
        m = mascara_elipse(ox, oy + 0.5, 3.5, 2.8); add('ombreira_' + lado, m, 'aco')
        aco(m, int_elipse(ox, oy - 0.5, 3.5, 2.8), extra=0.04)
    # braço esquerdo do personagem (direita da imagem): mão sobre o elmo deixado na grama
    membro(add, 'braco_e', O['ombro_e'], O['cotovelo_e'], 2.2)
    ex, ey = O['elmo']
    elmo = mascara_elipse(ex, ey, 4.3, 3.7) & (YY <= ey + 2)
    add('elmo', elmo, 'aco'); aco(elmo, int_elipse(ex, ey, 4.3, 3.7), extra=0.05)
    C[elmo & (YY == ey) & (XX >= ex - 3) & (XX <= ex + 2)] = IDX['A0']     # fresta da viseira
    C[elmo & (YY == ey + 1) & (XX >= ex - 1) & (XX <= ex) ] = IDX['A1']
    membro(add, 'antebraco_e', O['cotovelo_e'], O['pulso_e'], 1.9)
    m = mascara_elipse(*O['mao_e'], 1.7, 1.4); add('mao_e', m, 'couro'); rampa(m, ['B1', 'B2', 'B3'], -0.2, 1.0, I=int_elipse(*O['mao_e'], 1.7, 1.4))
    # perna estendida (esquerda do personagem): coxa e canela em escorço, apontando para a câmera
    membro(add, 'coxa_e', O['quadril_e'], O['joelho_e'], 3.0)
    membro(add, 'canela_e', O['joelho_e'], O['tornozelo_e'], 2.4)
    jo = mascara_elipse(*O['joelho_e'], 2.0, 1.6); add('joelheira_e', jo, 'aco'); aco(jo, int_elipse(*O['joelho_e'], 2.0, 1.6), 0.08)
    px, py = O['pe_e']
    m = mascara_elipse(px, py - 0.5, 2.6, 2.3); add('pe_e', m, 'aco'); aco(m, int_elipse(px, py - 1, 2.6, 2.3), -0.05)
    # perna dobrada (direita do personagem): joelho erguido, pé plantado na grama
    membro(add, 'pe_d', O['tornozelo_d'], O['pe_d'], 2.0, -0.05)
    membro(add, 'canela_d', O['joelho_d'], O['tornozelo_d'], 2.3)
    membro(add, 'coxa_d', O['quadril_d'], O['joelho_d'], 3.0, 0.04)
    jo = mascara_elipse(*O['joelho_d'], 2.2, 1.8); add('joelheira_d', jo, 'aco'); aco(jo, int_elipse(*O['joelho_d'], 2.2, 1.8), 0.1)
    # braço direito do personagem (esquerda da imagem): antebraço largado sobre o joelho, mão pendendo
    membro(add, 'braco_d', O['ombro_d'], O['cotovelo_d'], 2.2, -0.04)
    membro(add, 'antebraco_d', O['cotovelo_d'], O['pulso_d'], 1.9)
    m = mascara_elipse(*O['mao_d'], 1.4, 1.8); add('mao_d', m, 'couro'); rampa(m, ['B1', 'B2', 'B3'], -0.2, 1.0, I=int_elipse(*O['mao_d'], 1.4, 1.8))
    # gorjal e cabeça descoberta, levemente inclinada para trás contra o tronco
    m = mascara_poly([(94, 112), (100, 112), (101, 115), (93, 115)]); add('gorjal', m, 'aco'); aco(m, int_linhas(m), extra=-0.2, spec=False)
    hx, hy = O['cabeca']
    cab = mascara_elipse(hx + 0.5, hy + 0.3, 3.6, 4.2); add('cabeca', cab, 'pele')
    rampa(cab, ['K_s1', 'K_s2', 'K_s2'], -0.7, 0.75, I=int_elipse(hx + 0.5, hy, 3.6, 4.2))
    cabelo = cab & ((YY <= hy - 2) | ((YY <= hy) & ((XX <= hx - 3) | (XX >= hx + 4))))
    add('cabelo', cabelo, 'cabelo'); C[cabelo] = IDX['B1']; C[cabelo & (XX >= hx + 2) & (YY <= hy - 2)] = IDX['B2']
    C[hy - 4, hx - 1:hx + 3] = IDX['B1']
    C[hy, hx - 1] = IDX['OL']; C[hy, hx + 2] = IDX['OL']                    # olhos na metade da cabeça
    C[hy - 1, hx - 1] = IDX['B1']; C[hy - 1, hx + 2] = IDX['B1']            # sobrancelhas
    C[hy + 2, hx] = IDX['K_s1']                                             # base do nariz (sombra à esquerda)
    C[hy + 3, hx:hx + 2] = IDX['K_s0']                                      # boca
    uniao = np.zeros((H, W), bool)
    for _, m, _ in pecas: uniao |= m
    bur = ndi.binary_fill_holes(uniao) & ~uniao          # frestas fechadas entre peças viram sombra interna
    C[bur] = IDX['A0']; uniao |= bur; pecas.append(('frestas', bur, 'aco'))
    return pecas, uniao


def contorno_seletivo(uniao, sombra_nome='OL'):
    """Borda externa: lado da luz (direita/cima) no tom mais escuro da rampa do material; sombra e baixo no contorno."""
    ext = uniao & ~ndi.binary_erosion(uniao)
    fora_dir = ~np.roll(uniao, -1, 1); fora_cima = ~np.roll(uniao, 1, 0)
    fora_esq = ~np.roll(uniao, 1, 1); fora_baixo = ~np.roll(uniao, -1, 0)
    luz = ext & (fora_dir | fora_cima) & ~fora_esq & ~fora_baixo
    escuro = {IDX[n]: IDX['A1'] for n in ACO + ['A5']}
    escuro.update({IDX[n]: IDX['O0'] for n in ['O0', 'O1', 'O2', 'O3']})
    escuro.update({IDX[n]: IDX['K_s0'] for n in ['K_s0', 'K_s1', 'K_s2']})
    escuro.update({IDX[n]: IDX['B0'] for n in ['B1', 'B2', 'B3']})
    sombra = ext & ~luz
    rec = C.copy()
    C[sombra] = IDX[sombra_nome]
    for a, b in escuro.items(): C[luz & (rec == a)] = b
    return ext


def contornos_internos(pecas):
    """Onde uma peça cobre outra, a borda da peça da frente ganha contorno interno (separa membros sobrepostos)."""
    atras = np.zeros((H, W), bool)
    for nome, m, mat in pecas:
        if nome in ('lamina', 'guarda', 'cabelo'):
            atras |= m; continue
        borda = m & ~ndi.binary_erosion(m) & ndi.binary_dilation(atras & ~m)
        if mat == 'aco':
            # lado da luz um tom acima do contorno, lado da sombra em A0
            # só na borda do lado da sombra (esquerda) e de baixo da peça da frente
            sombra_lado = borda & (~np.roll(m, 1, 1) | ~np.roll(m, -1, 0))
            C[sombra_lado] = IDX['A0']
        elif mat == 'pele':
            C[borda & (YY >= OSSOS['queixo'][1])] = IDX['K_s0']
        atras |= m


def flecha():
    """Detalhe narrativo: flecha cravada no tronco, a um palmo da cabeça, disparada de quem veio pelo caminho."""
    pts = [(105, 96), (106, 96), (107, 97), (108, 97), (109, 97), (110, 98), (111, 98)]
    for x, y in pts: C[y, x] = IDX['P3']
    C[97, 105] = IDX['B0']; C[97, 106] = IDX['B1']                           # sombra da haste no tronco
    for x, y in [(112, 97), (112, 98), (113, 98), (112, 99), (113, 99)]: C[y, x] = IDX['Fr1']   # penas
    C[97, 113] = IDX['Fr0']; C[100, 113] = IDX['Fr0']
    C[95, 104] = IDX['B0']; C[96, 104] = IDX['B0']                           # rachado da casca onde entrou


def sombras_do_cavaleiro(uniao, tronco):
    """Sombra projetada para a esquerda (sol rasante da direita) no chão e no tronco; oclusão de contato."""
    proj = np.zeros((H, W), bool)
    base = uniao & (YY >= 118)
    for dx in range(1, 13):
        dy = int(round(dx * 0.12))
        proj |= np.roll(np.roll(base, -dx, 1), dy, 0)
    rec = C.copy()
    troca = {IDX['E2']: 'E1', IDX['E3']: 'E1', IDX['E4']: 'E2', IDX['E1']: 'E0', IDX['E5']: 'E3',
             IDX['B3']: 'B1', IDX['B2']: 'B1', IDX['B1']: 'B0'}
    alvo = proj & ~uniao & ((YY >= 134) | tronco)
    for a, b in troca.items(): C[alvo & (rec == a)] = IDX[b]
    cont = ndi.binary_dilation(uniao, iterations=1) & ~uniao & ~tronco & (YY >= 135) & (YY <= 154)
    C[cont] = IDX['E0']


# ================================================================ 7. frente: grama e flores
def frente(evitar):
    r = np.random.default_rng(55)
    # tufos de grama: célula cada vez menor com a distância (3 px perto, 2 no meio, 1 adiante)
    n = 3400
    for _ in range(n):
        y = int(H - 1 - (r.random() ** 1.6) * (H - 1 - (YH + 26)))
        x = int(r.integers(0, W))
        f = float(nevoa(y))
        if f > 0.3: continue
        if 0 <= x < W and evitar[min(y, H - 1), x]: continue
        if abs(x - eixo_caminho(y)) < largura(y) / 2 - 1: continue
        alt = 3 if y > 150 else (2 if y > 118 else 1)
        alt += int(r.integers(0, 2)) if y > 160 else 0
        inc = int(r.integers(-1, 2))
        topo = 'E5' if (r.random() < 0.55 and y > 140) else 'E4'
        for i in range(alt + 1):
            yy = y - i; xx = x + (inc if i >= alt - 1 and alt > 1 else 0)
            if not (0 <= yy < H and 0 <= xx < W) or evitar[yy, xx]: break
            C[yy, xx] = IDX[topo] if i == alt else (IDX['E3'] if i >= alt / 2 else IDX['E2'])
        if alt >= 2 and 0 <= x - 1 < W and not evitar[y, x - 1]:
            C[y, x - 1] = IDX['E1']                                    # lado da sombra do tufo
    # flores multicoloridas em aglomerados (manchas) espalhados sem padrão regular; tamanho diminui com a distância
    cores = [('Fr0', 'Fr1'), ('Fy0', 'Fy1'), ('Fv0', 'Fv1'), ('Fv0', 'Fb1'), ('Fr0', 'Fp1'), ('O1', 'O3'), ('Fy0', 'Fw1')]
    for _ in range(170):
        cy = H - 1 - (r.random() ** 1.5) * (H - 1 - (YH + 16)); cx = r.uniform(0, W)
        f = float(nevoa(cy))
        esp = 1 + 9 * (1 - f) ** 3                        # raio da mancha encolhe com a distância
        nflo = int(3 + 10 * (1 - f) ** 2 * r.random())
        par = [cores[int(r.integers(0, len(cores)))] for _ in range(2)]
        for _k in range(nflo):
            y = int(round(cy + r.normal(0, esp * 0.45))); x = int(round(cx + r.normal(0, esp)))
            if not (YH + 12 <= y < H - 1 and 1 <= x < W - 1): continue
            if evitar[max(0, y - 2):y + 2, max(0, x - 2):x + 3].any(): continue
            if abs(x - eixo_caminho(y)) < largura(y) / 2 + 1: continue
            esc, cla = par[int(r.random() < 0.35)]
            if y > 160:      # flor de 5 px em cruz: pétala escura à esquerda/baixo (sombra), clara à direita/cima
                C[y, x] = IDX['Fy1'] if cla != 'Fy1' else IDX['Fw1']
                C[y, x + 1] = IDX[cla]; C[y - 1, x] = IDX[cla]; C[y, x - 1] = IDX[esc]; C[y + 1, x] = IDX[esc]
                if y + 2 < H: C[y + 2, x] = IDX['E1']
            elif y > 136:    # 2-3 px
                C[y, x] = IDX[esc]; C[y, x + 1] = IDX[cla]
                if y > 148: C[y - 1, x + 1] = IDX[cla]
            elif y > 100:    # 2 px
                C[y, x] = IDX[cla]; C[y, x - 1] = IDX[esc]
            else:            # 1 px ao longe, apagadas pela névoa
                C[y, x] = IDX[cla if f < 0.35 else 'G2']


# ================================================================ montagem
def main():
    ceu(); fundo_distante(); vila(); chao(); arvoretas()
    tronco = arvore()
    # sombra do cavaleiro e contato antes das peças (o corpo cobre o que ficar por baixo)
    snap = C.copy()
    pecas, uniao = cavaleiro()
    corpo = C.copy()
    C[:] = snap
    sombras_do_cavaleiro(uniao, tronco)
    C[uniao] = corpo[uniao]
    contornos_internos(pecas)
    contorno_seletivo(uniao)
    # olhos e boca de novo (o contorno interno não pode apagar o rosto)
    flecha()
    evitar = ndi.binary_dilation(uniao, iterations=1) | tronco
    frente(evitar)
    protegido = uniao.copy()
    protegido[94:102, 103:115] = True                    # flecha (detalhe narrativo)
    protegido[0:40, 228:288] = True                      # janelas e flâmula do castelo (detalhe intencional)
    limpar_chuvisco(protegido)
    salvar(pecas, uniao)


def limpar_chuvisco(protegido):
    """Pixel solto cercado por uma única cor (chuvisco em área plana) assume a cor dos vizinhos."""
    for _ in range(2):
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                if protegido[y, x]: continue
                v = C[y - 1:y + 2, x - 1:x + 2].ravel(); viz = np.delete(v, 4)
                if (viz == viz[0]).all() and C[y, x] != viz[0]:
                    C[y, x] = viz[0]


def salvar(pecas, uniao):
    img = RGB[C]
    Image.fromarray(img, 'RGB').save(os.path.join(AQUI, 'cena.png'))
    Image.fromarray(img, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(AQUI, 'cena_x4.png'))
    # overlay dos ossos na resolução nativa (camada bones), ampliado
    ossos = img.copy() // 2 + 40
    im = Image.fromarray(ossos.astype(np.uint8), 'RGB'); d = ImageDraw.Draw(im)
    for a, b in LIGACOES: d.line([OSSOS[a], OSSOS[b]], fill=(255, 60, 200))
    for nome, p in OSSOS.items(): d.point(p, fill=(255, 255, 0))
    # linha de ação: pelve -> peito -> pescoço -> cabeça
    d.line([OSSOS['pelve'], OSSOS['peito'], OSSOS['pescoco'], OSSOS['cabeca']], fill=(0, 255, 255))
    im.crop((70, 98, 126, 158)).resize((56 * 8, 60 * 8), Image.NEAREST).save(os.path.join(AQUI, 'ossos_x8.png'))
    # painel cor / silhueta preta / cinza do ponto focal
    caixa = (70, 98, 126, 158)
    cor = Image.fromarray(img, 'RGB').crop(caixa)
    sil = Image.fromarray(np.where(uniao[..., None], 0, 230).astype(np.uint8).repeat(3, 2), 'RGB').crop(caixa)
    cinza = Image.fromarray(img, 'RGB').convert('L').convert('RGB')
    painel = Image.new('RGB', (3 * 56 * 4 + 8, 60 * 4), (255, 255, 255))
    for i, p in enumerate([cor, sil, cinza.crop(caixa)]):
        painel.paste(p.resize((56 * 4, 60 * 4), Image.NEAREST), (i * (56 * 4 + 4), 0))
    painel.save(os.path.join(AQUI, 'painel_x4.png'))
    cinza.resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(AQUI, 'cena_cinza_x2.png'))
    np.save(os.path.join(AQUI, '_uniao.npy'), uniao)


if __name__ == '__main__':
    main()
