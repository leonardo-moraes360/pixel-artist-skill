"""Cena 320x180 — roteiro 3 "O elmo que virou ninho" (pixel-artist 0.4.0, criatividade alta).

Cavaleiro grande, virado para a esquerda, sentado e escorado num carvalho do lado direito; sol baixo vindo da direita
(e um pouco da frente) por baixo de um céu de tempestade; campo esmeralda florido na frente; caminho em diagonal até a
vila no pé da colina; castelo fortificado no topo, em pastel atmosférico. O elmo dele está caído na grama, virado ninho.

Uso: python -I gerar_cena.py  -> cena.png, cena_x4.png, painel.png (cor | silhueta | cinza), mascaras.npz
Tudo determinístico (seed 110). Gera cores só da PALETA abaixo.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(110)
yy, xx = np.mgrid[0:H, 0:W]


def hx(s):
    return (int(s[1:3], 16), int(s[3:5], 16), int(s[5:7], 16))


# ---------------------------------------------------------------- paleta mestre (rampas escuro -> claro)
PAL = {
    'ceu':      ['#1e2033', '#2c2d48', '#3e3d5c', '#57527a'],             # tempestade
    'nevoa':    ['#7d7393', '#9a8ca8', '#b7a7bb', '#cfbcc4'],             # céu baixo / névoa lilás-rosada
    'serra':    ['#8a8aa2', '#9e9aae'],                                   # serra mais distante
    'colina':   ['#7c8c95', '#96a8a4'],                                   # colina do castelo (pastel)
    'pedra':    ['#76708c', '#928ca4'],                                   # castelo e paredes da vila
    'telha':    ['#7a6480', '#927888'],                                   # telhados distantes
    'flamula':  ['#b8707c'],
    'prado':    ['#6c8e80', '#84a690'],                                   # campo perto da vila (verde-água)
    'trilha':   ['#6e5a44', '#8f7656', '#b09370', '#cdb08a'],             # caminho perto / palha do ninho
    'trilha_l': ['#a8998f', '#c0ae9a'],                                   # caminho longe
    'grama':    ['#0a3324', '#0f5236', '#16774b', '#1f9e60', '#3cc47c', '#86e3a6'],   # esmeralda
    'casca':    ['#1d1a22', '#2e2830', '#463a3c', '#61504a', '#7f6a5c'],
    'copa':     ['#0d2629', '#163a3a', '#1f5049', '#2d6a55', '#4a8a66'],
    'aco':      ['#1a1d2c', '#2f3548', '#4b5470', '#717c96', '#a2adc2', '#dfe6f0'],
    'tabardo':  ['#3a0f1e', '#64142a', '#951f33', '#c43440', '#e0644f'],
    'ouro':     ['#9a6a1e', '#d9a640'],
    'pele':     ['#4a2a2a', '#7a4638', '#a86a50', '#cf946e', '#e8b88e'],
    'cabelo':   ['#2a1a16', '#4a2e22', '#6e4630'],                       # cabelo, barba, couro, passarinho
    'f_verm':   ['#a8202c', '#e2453c'],
    'f_amar':   ['#c99a1a', '#f4d24a'],
    'f_bran':   ['#c9d3dc', '#f2f4f0'],
    'f_viol':   ['#5a3a9a', '#8a64d0'],
    'f_lara':   ['#c8601e', '#f08c3a'],
    'f_rosa':   ['#c04a86', '#ee88b4'],
    'f_azul':   ['#2f5fb0', '#5a90e0'],
    'ovo':      ['#8cc8dc'],
    'contorno': ['#120f1a'],
}
P = {k: [hx(c) for c in v] for k, v in PAL.items()}
TODAS = sorted({c for v in P.values() for c in v})

img = np.zeros((H, W, 3), np.uint8)
L3 = np.array([0.65, -0.35, 0.68]); L3 = L3 / np.linalg.norm(L3)     # luz: direita, um pouco do alto e da frente
L2 = np.array([0.88, -0.47])


def put(m, c):
    img[m] = c


def by_thresh(m, f, ramp, t):
    """f em [0,1] -> tom da rampa pelos limiares t (len(ramp)-1)."""
    idx = np.searchsorted(np.asarray(t), f[m])
    img[m] = np.asarray(ramp)[idx]
    return idx


def by_quant(m, f, ramp, fr):
    """Distribuição de tons pela cota fr (soma 1) sobre o campo f dentro de m."""
    v = f[m]; order = np.argsort(np.argsort(v, kind='stable'), kind='stable') / max(len(v) - 1, 1)
    cut = np.cumsum(fr)[:-1]
    idx = np.searchsorted(cut, order)
    img[m] = np.asarray(ramp)[idx]
    out = np.full(m.shape, -1); out[m] = idx
    return out


def shade(m, R=4.0, sigma=1.3, bias=None):
    """Campo de luz por peça: normal da forma (gradiente da máscara suavizada + profundidade até a borda) · L3."""
    s = ndi.gaussian_filter(m.astype(float), sigma)
    gy, gx = np.gradient(s); n = np.hypot(gx, gy) + 1e-6
    nx, ny = -gx / n, -gy / n
    d = ndi.distance_transform_edt(m)
    w = np.clip(d / R, 0, 1)
    nz = w; nx = nx * np.sqrt(1 - nz ** 2); ny = ny * np.sqrt(1 - nz ** 2)
    f = nx * L3[0] + ny * L3[1] + nz * L3[2]
    if bias is not None:
        f = f + bias
    return f


def capsule(p0, p1, r0, r1=None):
    r1 = r0 if r1 is None else r1
    p0, p1 = np.array(p0, float), np.array(p1, float); v = p1 - p0; L = (v ** 2).sum()
    t = np.clip(((xx - p0[0]) * v[0] + (yy - p0[1]) * v[1]) / L, 0, 1)
    d = np.hypot(xx - (p0[0] + t * v[0]), yy - (p0[1] + t * v[1]))
    return d <= r0 + (r1 - r0) * t


def ellipse(cx, cy, rx, ry):
    return ((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2 <= 1


def poly(pts):
    from PIL import ImageDraw
    im = Image.new('1', (W, H), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
    return np.array(im, bool)


def smooth_noise(sig, seed_shift=0):
    n = ndi.gaussian_filter(rng.random((H, W)), sig)
    return (n - n.mean()) / (n.std() + 1e-9)


def limpa_isolados(m, passes=2):
    """Troca pixels sem vizinho-4 da mesma cor (dentro de m) pela cor mais comum entre os vizinhos-8."""
    for _ in range(passes):
        code = img[..., 0].astype(np.int64) * 65536 + img[..., 1].astype(np.int64) * 256 + img[..., 2]
        same = np.zeros((H, W), int)
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0)):
            same += (np.roll(np.roll(code, dy, 0), dx, 1) == code)
        iso = m & (same == 0)
        iso[0], iso[-1], iso[:, 0], iso[:, -1] = False, False, False, False
        for y, x in zip(*np.nonzero(iso)):
            viz = [code[y + dy, x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy or dx) and m[y + dy, x + dx]]
            if viz:
                vals, cnt = np.unique(viz, return_counts=True); c = vals[cnt.argmax()]
                img[y, x] = (c >> 16, (c >> 8) & 255, c & 255)


# ================================================================ PLANO 4 — céu
nz_ceu = ndi.gaussian_filter(rng.random((H, W)), (2.5, 9)); nz_ceu = (nz_ceu - nz_ceu.mean()) / nz_ceu.std()
amp = np.clip(1.0 - (yy - 18) / 40.0, 0.45, 1.0)          # nuvens mais calmas perto do horizonte
brecha = np.exp(-((xx - 77) / 55.0) ** 2 - ((yy - 30) / 20.0) ** 2)    # névoa clara atrás do castelo
amp = amp * (1 - 0.6 * brecha)
f = yy / 78.0 + amp * (0.09 * nz_ceu + 0.025 * smooth_noise(3)) + 0.10 * (xx / W) + 0.30 * brecha
ceu = np.ones((H, W), bool)
by_thresh(ceu, f, P['ceu'] + P['nevoa'], [0.10, 0.20, 0.31, 0.43, 0.56, 0.70, 0.84])

# ================================================================ PLANO 4 — serra distante, colina, castelo, vila
serra_y = 70 + 2.5 * np.sin(xx / 21.0) + 1.5 * np.sin(xx / 8.0 + 1.3)
serra = yy >= serra_y
by_thresh(serra, 0.5 + 0.0 * xx + 0.4 * np.sin(xx / 21.0 + 1.2), P['serra'], [0.5])

colina_y = np.minimum(43 + ((xx - 76) / 66.0) ** 2 * 30, 200)
colina = yy >= colina_y
# lado de luz à direita do topo, sombra à esquerda (fronteira irregular)
lum_col = (xx - 66) / 22.0 + 0.5 * smooth_noise(3) - 0.02 * (yy - 43)
by_thresh(colina, lum_col, P['colina'], [0.0])
# moitas escuras na colina (massas de 3-6 px, tom de sombra da colina)
for (cx, cy) in [(30, 64), (112, 62)]:
    m = ellipse(cx, cy, 3, 2) & colina; put(m, P['colina'][0])


def torre(x0, x1, ytop, ybase, cone=False):
    m = (xx >= x0) & (xx < x1) & (yy >= ytop) & (yy < ybase)
    face = (xx >= x0 + (x1 - x0) // 2)
    put(m & ~face, P['pedra'][0]); put(m & face, P['pedra'][1])
    if cone:
        cx = (x0 + x1 - 1) / 2; h = (x1 - x0) + 2
        c = (yy < ytop) & (yy >= ytop - h) & (np.abs(xx - cx) <= (yy - (ytop - h)) * (x1 - x0 + 1) / (2 * h))
        put(c & (xx < cx + 0.5), P['telha'][0]); put(c & (xx >= cx + 0.5), P['telha'][1])
    else:   # ameias
        for x in range(x0, x1, 2):
            img[ytop - 1, x] = P['pedra'][0] if x < x0 + (x1 - x0) // 2 else P['pedra'][1]


# muralha
mur = (xx >= 46) & (xx < 108) & (yy >= 36) & (yy < 46)
put(mur & (xx < 60), P['pedra'][0]); put(mur & (xx >= 60), P['pedra'][1])
for x in range(46, 108, 2):
    img[35, x] = P['pedra'][0] if x < 60 else P['pedra'][1]
torre(44, 50, 28, 46, cone=True)
torre(104, 110, 27, 46, cone=True)
torre(62, 76, 20, 38)                       # torre de menagem
torre(78, 84, 25, 38, cone=True)
torre(86, 92, 30, 40)
# portão (sombra da pedra) e flâmula
put((xx >= 92) & (xx < 96) & (yy >= 41) & (yy < 46), P['pedra'][0])
put((xx == 69) & (yy >= 14) & (yy < 19), P['pedra'][0])
put((xx >= 70) & (xx < 73) & (yy >= 14) & (yy < 16), P['flamula'][0])
# base da colina sob o castelo levemente em sombra (contato)
put((yy == 46) & (xx >= 46) & (xx < 108) & colina, P['colina'][0])

# prado próximo da vila (transição para o esmeralda)
chao_y = 80 + 1.5 * np.sin(xx / 30.0)
prado = yy >= chao_y
by_thresh(prado, 0.5 + 0.5 * smooth_noise(3), P['prado'], [0.45])

# vila no pé da colina
casas = [(112, 80, 7, 4), (121, 82, 8, 5), (131, 79, 6, 4), (139, 83, 8, 5), (149, 80, 7, 4), (157, 84, 8, 5),
         (166, 82, 6, 4), (104, 83, 7, 4), (127, 86, 7, 4), (146, 87, 7, 4)]
for (x, yb, w, h) in casas:
    parede = (xx >= x) & (xx < x + w) & (yy >= yb - h) & (yy < yb)
    put(parede & (xx < x + 2), P['pedra'][0]); put(parede & (xx >= x + 2), P['pedra'][1])
    for i in range(3):                                   # telhado em duas águas
        r = (yy == yb - h - 1 - i) & (xx >= x - 1 + i) & (xx < x + w + 1 - i)
        put(r & (xx < x + w // 2), P['telha'][0]); put(r & (xx >= x + w // 2), P['telha'][1])
    put((yy == yb) & (xx >= x) & (xx < x + w), P['prado'][0])     # contato
# igreja com torre
put((xx >= 136) & (xx < 140) & (yy >= 66) & (yy < 79), P['pedra'][1]); put((xx == 136) & (yy >= 66) & (yy < 79), P['pedra'][0])
for i in range(5):
    r = (yy == 65 - i) & (np.abs(xx - 137.5) <= 2 - i * 0.45)
    put(r & (xx < 138), P['telha'][0]); put(r & (xx >= 138), P['telha'][1])

# ================================================================ PLANO 2/3 — campo esmeralda e caminho
chao2_y = 89 + 2 * np.sin(xx / 40.0 + 0.5)
campo = yy >= chao2_y
prof = np.clip((yy - 89) / 91.0, 0, 1)                 # 0 longe, 1 perto
ond = 0.35 * np.sin(xx / 37.0 + yy / 13.0) + 0.25 * np.sin(xx / 15.0 - yy / 7.0)
tex = 0.6 * smooth_noise(1.4) + 0.4 * smooth_noise(0.8)
fg = 0.55 + 0.20 * ond + (0.04 + 0.26 * prof ** 1.3) * tex - 0.25 * prof
# longe: só tons claros (2-3), perto: rampa inteira
t_longe = [-9, -9, 0.35, 0.62, 0.80]
t_perto = [0.10, 0.25, 0.45, 0.66, 0.86]
lim = np.array(t_longe)[None, None, :] * (1 - prof[..., None]) + np.array(t_perto)[None, None, :] * prof[..., None]
idx = (fg[..., None] > lim).sum(-1)
img[campo] = np.asarray(P['grama'])[idx[campo]]

# caminho: bezier da vila até perto dos pés do cavaleiro
def bez(t, p0, p1, p2):
    return (1 - t) ** 2 * p0 + 2 * (1 - t) * t * p1 + t ** 2 * p2


p0, p1, p2 = np.array([158., 86.]), np.array([142., 122.]), np.array([196., 158.])
cam = np.zeros((H, W), bool); camt = np.zeros((H, W))
for t in np.linspace(0, 1, 600):
    c = bez(t, p0, p1, p2); w = 1.7 + 11 * t ** 1.6
    m = np.hypot((xx - c[0]) / 1.0, (yy - c[1]) * 1.6) <= w
    camt[m & ~cam] = t; cam |= m
# borda gasta: a grama come o caminho em pontas (massas, não pixels soltos)
borda = smooth_noise(1.2) > 0.9
cam &= ~(borda & ~ndi.binary_erosion(cam, iterations=2) & (camt > 0.35))
cl = cam & (camt < 0.25)
nl = smooth_noise(2) > 0.3
put(cl & nl, P['trilha_l'][0]); put(cl & ~nl, P['trilha_l'][1])
cn = cam & (camt >= 0.25)
ft = 0.55 + 0.25 * smooth_noise(1.0)
# sulcos de roda: duas faixas mais escuras ao longo do caminho perto
ft = ft - 0.35 * (np.abs(np.sin((xx - 150) / 3.2 + yy / 5.0)) < 0.18) * (camt > 0.6)
by_thresh(cn, ft, P['trilha'], [0.15, 0.40, 0.75])

campo_total = (campo | cam) & ~(yy < chao2_y)

# ================================================================ árvore (carvalho à direita)
tronco = poly([(262, 0), (280, 0), (281, 60), (284, 110), (292, 140), (298, 146), (252, 146), (258, 138), (262, 110),
               (261, 60)])
galho = capsule((266, 40), (232, 22), 4, 2.5) | capsule((276, 30), (300, 8), 4, 3)
copa = np.zeros((H, W), bool)
for (cx, cy, r) in [(240, 8, 22), (268, 18, 26), (300, 14, 26), (222, 22, 13), (250, 34, 14), (290, 40, 16),
                    (316, 46, 14), (206, 10, 12), (230, 36, 9)]:
    copa |= ellipse(cx, cy, r, r * 0.8)
copa &= ~(smooth_noise(1.6) > 1.4)      # recorte irregular da borda
madeira = (tronco | galho)
fc = shade(madeira, R=6, sigma=2.0) + 0.25 * smooth_noise(0.7) * (np.sin(xx / 1.3) > 0)
q = by_quant(madeira, fc, P['casca'][1:], [0.30, 0.30, 0.25, 0.15])
# sulcos verticais da casca (aglomerados escuros, não pixels soltos)
sulco = madeira & (np.abs(np.sin(xx / 2.1 + 0.6 * smooth_noise(2))) < 0.22) & (yy % 9 < 6)
put(sulco & (q <= 1), P['casca'][0]); put(sulco & (q >= 2), P['casca'][2])
# copa: aglomerados por massa, luz da direita
fcop = shade(copa, R=10, sigma=3.0) + 0.35 * smooth_noise(1.1) - 0.003 * (yy - 20)
by_quant(copa, fcop, P['copa'], [0.24, 0.26, 0.24, 0.18, 0.08])
arvore = madeira | copa

# ================================================================ cavaleiro (virado para a esquerda)
pecas = []     # (nome, máscara, material)


def peca(nome, m, mat):
    pecas.append((nome, m, mat))


peca('coxa_longe', capsule((242, 141), (216, 141), 5.0, 4.4), 'aco')
peca('canela_longe', capsule((215, 141), (192, 143), 4.0, 3.2), 'aco')
peca('joelho_longe', ellipse(215, 140, 4.2, 3.8), 'aco')
peca('pe_longe', poly([(195, 139), (188, 135), (183, 137), (183, 143), (187, 147), (196, 147)]), 'aco')
peca('peito', poly([(238, 107), (252, 104), (258, 112), (259, 126), (255, 140), (236, 141), (234, 126), (236, 114)]), 'aco')
peca('tabardo', poly([(236, 120), (258, 118), (259, 134), (256, 147), (230, 148), (233, 134)]), 'tabardo')
peca('cinto', poly([(234, 131), (258, 129), (258, 132), (234, 134)]), 'cabelo')
peca('coxa_perto', capsule((243, 139), (227, 119), 5.6, 4.8), 'aco')
peca('canela_perto', capsule((226, 119), (220, 142), 4.2, 3.4), 'aco')
peca('joelho_perto', ellipse(226, 118, 4.4, 4.0), 'aco')
peca('pe_perto', poly([(224, 139), (215, 140), (209, 143), (209, 147), (226, 147)]), 'aco')
peca('espada_lam', (xx >= 267) & (xx <= 268) & (yy >= 108) & (yy <= 146), 'aco')
peca('espada_guarda', (yy >= 104) & (yy <= 105) & (xx >= 264) & (xx <= 271), 'ouro')
peca('espada_cabo', (xx >= 267) & (xx <= 268) & (yy >= 97) & (yy <= 103), 'cabelo')
peca('espada_pomo', ellipse(267.5, 95.5, 1.6, 1.6), 'ouro')
peca('braco', capsule((247, 113), (241, 127), 4.2, 3.8), 'aco')
peca('antebraco', capsule((241, 127), (224, 114), 3.6, 3.0), 'aco')
peca('manopla', capsule((224, 114), (219, 120), 2.8, 2.4), 'aco')
peca('ombreira', ellipse(248, 110, 7.2, 6.2) & (yy <= 115), 'aco')
peca('gorjal', capsule((244, 103), (246, 108), 4.2), 'aco')
cabeca = ellipse(242, 96.5, 6.6, 7.6)
peca('cabeca', cabeca, 'pele')

# sombra projetada (sol baixo à direita e à frente -> sombra para a esquerda e um pouco para trás)
cav = np.zeros((H, W), bool)
for _, m, _ in pecas:
    cav |= m
sombra = np.zeros((H, W), bool)


def projeta(occ, yb, k=1.15, back=0.10, hmax=200):
    ys, xs = np.nonzero(occ)
    h = np.clip(yb - ys, 0, hmax)
    sx = np.round(xs - k * h).astype(int); sy = np.round(yb - back * h + 0.0).astype(int)
    ok = (sx >= 0) & (sx < W) & (sy >= 0) & (sy < H)
    s = np.zeros((H, W), bool); s[sy[ok], sx[ok]] = True
    return ndi.binary_closing(s, iterations=1)


sombra |= projeta(cav, 147, k=0.9, back=0.32)
sombra |= projeta(tronco, 146, k=0.9, back=0.08, hmax=80)
sombra = ndi.binary_dilation(sombra, iterations=1)
# oclusão de contato: sob o assento, base do tronco
contato = (ndi.binary_dilation(cav | tronco, iterations=2) & ~(cav | arvore)) & (yy >= 140)
chao = campo_total & ~cav & ~arvore
# sombra = 2 degraus abaixo do tom atual na rampa do chão (grama ou trilha)
for nome in ('grama', 'trilha'):
    rp = [np.array(c) for c in P[nome]]
    for i, c in enumerate(rp):
        m = chao & (img == c).all(-1)
        put(m & sombra, P[nome][max(i - 2, 0)])
        put(m & contato, P[nome][max(i - 3, 0)])

# pintura das peças do cavaleiro e da espada
desenhado = np.zeros((H, W), bool)
fr_mat = {'aco': [0.24, 0.22, 0.26, 0.20, 0.08], 'tabardo': [0.28, 0.30, 0.28, 0.14], 'pele': [0.14, 0.30, 0.40, 0.16],
          'cabelo': [0.4, 0.6], 'ouro': [0.5, 0.5]}
for nome, m, mat in pecas:
    ramp = P[mat]
    larg = min(np.ptp(np.nonzero(m)[1]) + 1, np.ptp(np.nonzero(m)[0]) + 1)
    f = shade(m, R=3.5 if mat != 'tabardo' else 5, sigma=1.2)
    if larg < 6 or mat in ('cabelo', 'ouro'):
        sub = ramp[-2:] if mat != 'aco' else [ramp[2], ramp[4]]
        by_quant(m, f, sub, [0.5, 0.5])
    else:
        by_quant(m, f, ramp[1:], fr_mat[mat])
    # contorno interno contra peça de trás do mesmo personagem
    borda_int = m & ~ndi.binary_erosion(m) & ndi.binary_dilation(desenhado & ~m) & desenhado
    if larg >= 6:
        put(borda_int, ramp[0] if mat != 'pele' else P['pele'][1])
    desenhado |= m

# rosto e cabelo (virado para a esquerda: rosto à esquerda, cabelo em cima/atrás)
# cabeça desenhada à mão (15x15, perfil 3/4 para a esquerda; luz da direita: bochecha/orelha mais claras,
# frente do rosto no tom base, sombra sob a sobrancelha e no queixo). Cânone: olhos na metade da cabeça.
CAB = ["......ooooo....",
       "....oohHHkHoo..",
       "...ohHHHkkHHHo.",
       "..ohHHkkHHHHhho",
       "..ohhhhHHHHhhho",
       ".oSSSSLLhHHhhho",
       ".ohhSLLLLhHhhho",
       ".oseSLLLLsLhho.",
       "oSSSSLLLssLLho.",
       ".osSSSLLLsLsho.",
       ".obbbSSLLsssho.",
       ".omBbbbSsLsoo..",
       "..obBbbbBso....",
       "...obbbBbo.....",
       "....oooo......."]
COR_CAB = {'o': P['contorno'][0], 'h': P['cabelo'][0], 'H': P['cabelo'][1], 'k': P['cabelo'][2],
           's': P['pele'][2], 'S': P['pele'][3], 'L': P['pele'][4], 'e': P['contorno'][0],
           'b': P['cabelo'][1], 'B': P['cabelo'][0], 'm': P['pele'][1]}
cab_x0, cab_y0 = 235, 89
cabeca_m = np.zeros((H, W), bool)
for r, linha in enumerate(CAB):
    for c, ch in enumerate(linha):
        if ch != '.':
            img[cab_y0 + r, cab_x0 + c] = COR_CAB[ch]; cabeca_m[cab_y0 + r, cab_x0 + c] = True
cav = (cav & ~(cabeca & ~cabeca_m)) | cabeca_m
# devolve o fundo onde a elipse da cabeça não coincide com o desenho (refaz céu/grama por baixo não é possível
# depois de pintar; a elipse foi pintada só como pele -> cobre com a cor do vizinho mais próximo fora do cavaleiro)
resto = cabeca & ~cabeca_m & ~ndi.binary_dilation(cav & ~cabeca, iterations=0)
if resto.any():
    _, (iy, ix) = ndi.distance_transform_edt(resto | cav, return_indices=True)
    img[resto] = img[iy[resto], ix[resto]]
# brasão: leão-rampante simplificado = cruz dourada no tabardo
for (y, x) in [(121, 251), (122, 250), (122, 251), (122, 252), (123, 251), (124, 251)]:
    img[y, x] = P['ouro'][1]
img[122, 252] = P['ouro'][0]; img[124, 251] = P['ouro'][0]
# barra dourada do tabardo
bar = (pecas[5][1] & ~ndi.binary_erosion(pecas[5][1])) & (yy >= 145)
put(bar, P['ouro'][0])

# contorno seletivo da silhueta do cavaleiro (+ espada): lado da luz = tom mais escuro do material; resto = contorno
mat_de = np.full((H, W), '', object)
for nome, m, mat in pecas:
    mat_de[m] = mat
silh = cav.copy()
bord = silh & ~ndi.binary_erosion(silh)
s = ndi.gaussian_filter(silh.astype(float), 1.5); gy, gx = np.gradient(s)
n = np.hypot(gx, gy) + 1e-6; luz = (-gx / n) * L2[0] + (-gy / n) * L2[1]
for y, x in zip(*np.nonzero(bord)):
    mt = mat_de[y, x] or 'pele'
    if luz[y, x] > 0.35 and y < 144:
        img[y, x] = P[mt][0] if mt != 'pele' else P['pele'][1]
    else:
        img[y, x] = P['contorno'][0]
# limpeza: pixels soltos do sombreamento quantizado dentro das peças (fora do rosto e do brasão)
limpa_isolados(ndi.binary_erosion(cav) & ~ndi.binary_dilation(cabeca_m) & ~((yy >= 119) & (yy <= 126) & (xx >= 248) & (xx <= 254)))
# luz de recorte: 1 px no lado da luz das peças de aço grandes (sol baixo à direita)
rim = np.zeros((H, W), bool)
for nome in ('ombreira', 'coxa_perto', 'joelho_perto', 'peito'):
    m = dict((a, b) for a, b, _ in pecas)[nome]
    ed = m & ~ndi.binary_erosion(m)
    inn = ndi.binary_erosion(m) & ndi.binary_dilation(ed & (luz > 0.6))
    rim |= inn & ~ndi.binary_erosion(m, iterations=2)
put(rim & (mat_de == 'aco'), P['aco'][5])

# ================================================================ elmo-ninho (detalhe narrativo), à esquerda à frente
# elmo fechado caído de lado: cúpula para a esquerda, abertura do pescoço para a direita (para o cavaleiro),
# palha saindo pela abertura, três ovos azuis à vista e um pisco pousado no alto da cúpula.
ex, ey = 122, 149
elmo = ellipse(ex, ey, 8.5, 6.5) & (xx <= ex + 5)
f = shade(elmo, R=3, sigma=1.0)
by_quant(elmo, f, P['aco'][1:5], [0.26, 0.30, 0.30, 0.14])
put((yy == ey - 1) & (xx >= ex - 7) & (xx <= ex + 2), P['aco'][0])            # fenda dos olhos
for x in range(ex - 5, ex + 2, 2):
    img[ey + 2, x] = P['aco'][1]                                               # respiros
put((xx == ex + 1) & (yy >= ey - 5) & (yy <= ey + 5) & elmo, P['aco'][1])      # aro da viseira
ninho = ellipse(ex + 6, ey, 3.4, 5.6) & ~(xx <= ex + 3)
put(ninho, P['trilha'][2]); put(ninho & (smooth_noise(0.7) > 0.4), P['trilha'][3])
put(ninho & ~ndi.binary_erosion(ninho) & ((yy > ey + 2) | (xx > ex + 8)), P['trilha'][0])
palha_px = [(ex + 9, ey - 4), (ex + 9, ey + 3), (ex + 10, ey - 1), (ex + 4, ey - 7), (ex + 8, ey + 5), (ex + 10, ey + 1)]
for (x, y) in palha_px:
    img[y, x] = P['trilha'][3]
for (x, y) in [(ex + 6, ey - 3), (ex + 6, ey - 2), (ex + 8, ey - 1), (ex + 8, ey), (ex + 6, ey + 1), (ex + 6, ey + 2)]:
    img[y, x] = P['ovo'][0]                                                    # três ovos azuis
# pisco no alto da cúpula, virado para a esquerda (cabeça, bico, peito laranja, dorso, cauda)
BIRD = ["..hh....",
        ".yhkh...",
        "..ohkkh.",
        "..rrkkhh",
        "...rr..h",
        "...o.o.."]
CB = {'h': P['cabelo'][1], 'k': P['cabelo'][2], 'y': P['f_amar'][0], 'o': P['contorno'][0], 'r': P['f_lara'][1]}
bx, by = ex - 4, ey - 12
bird = {}
for r, linha in enumerate(BIRD):
    for c, ch in enumerate(linha):
        if ch != '.':
            img[by + r, bx + c] = CB[ch]; bird[(bx + c, by + r)] = 1
img[by + 1, bx + 2] = P['contorno'][0]                                         # olho
elmo_all = elmo | ninho
for (x, y) in list(bird) + palha_px:
    elmo_all[y, x] = True
bd = elmo & ~ndi.binary_erosion(elmo)
s_e = ndi.gaussian_filter(elmo.astype(float), 1.2); gy_e, gx_e = np.gradient(s_e)
lz = (-gx_e * L2[0] - gy_e * L2[1]) / (np.hypot(gx_e, gy_e) + 1e-6)
put(bd & (lz > 0.35), P['aco'][1]); put(bd & ~(lz > 0.35), P['contorno'][0])
# sombra do elmo
se = ellipse(ex - 5, ey + 4, 8, 2.5) & ~elmo_all & chao
for i, c in enumerate(P['grama']):
    put(se & (img == np.array(c)).all(-1), P['grama'][max(i - 2, 0)])

# ================================================================ flores e lâminas de grama (aglomerados)
FLOR = ['f_verm', 'f_amar', 'f_bran', 'f_viol', 'f_lara', 'f_rosa', 'f_azul']
proibido = ndi.binary_dilation(cav | arvore | cam, iterations=2) | ndi.binary_dilation(elmo_all, iterations=4)
pode = campo & ~proibido
pts = []
for _ in range(1500):
    y = int(95 + (H - 95) * rng.random() ** 0.6); x = int(rng.random() * W)
    pts.append((x, y))
# manchas de cor (drifts): cada região do campo tem uma cor dominante, com flores avulsas de outras cores
mancha = np.argsort(np.stack([ndi.gaussian_filter(rng.random((H, W)), (4, 10)) for _ in FLOR]), 0)[-1]
for (x, y) in pts:
    if not (0 <= x < W and 0 <= y < H) or not pode[y, x]:
        continue
    pr = (y - 89) / 91.0
    if rng.random() > 0.10 + 0.80 * pr:
        continue
    k = mancha[y, x] if rng.random() < 0.65 else rng.integers(len(FLOR))
    cor = P[FLOR[k]]
    if sombra[y, x]:
        cor = [cor[0], cor[0]]
    if y < 112:                                   # longe: 1 px claro
        img[y, x] = cor[1] if rng.random() < 0.6 else cor[0]
    elif y < 140:                                 # meio: 2 px (flor + sombra)
        img[y, x] = cor[1]
        if y + 1 < H: img[y + 1, x] = cor[0]
    else:                                         # perto: cruz de pétalas, sombra embaixo/esquerda, miolo
        big = y > 160 and rng.random() < 0.55
        r = 2 if big else 1
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if abs(dx) + abs(dy) <= r and 0 <= y + dy < H and 0 <= x + dx < W and pode[y + dy, x + dx]:
                    img[y + dy, x + dx] = cor[0] if (dy > 0 or dx < 0) and abs(dx) + abs(dy) == r else cor[1]
        miolo = P['f_amar'][1] if FLOR[k] != 'f_amar' else P['f_lara'][0]
        img[y, x] = miolo
        if y + r + 1 < H and pode[min(y + r + 1, H - 1), x]:          # caule
            img[min(y + r + 1, H - 1), x] = P['grama'][1]

# lâminas no primeiro plano (frente da câmera baixa): tufos de 3-7 px, base escura, ponta clara
for _ in range(520):
    x = int(rng.random() * W); y0 = int(150 + 30 * rng.random() ** 0.7)
    if y0 >= H or proibido[min(y0, H - 1), x] and y0 < 160:
        continue
    L = int(3 + 5 * (y0 - 150) / 30 + rng.integers(0, 3))
    inc = rng.choice([-1, 0, 0, 1])
    for k in range(L):
        y = y0 - k; xk = x + (inc if k > L // 2 else 0)
        if 0 <= y < H and 0 <= xk < W and not (elmo_all[y, xk] or cav[y, xk]):
            t = k / max(L - 1, 1)
            img[y, xk] = P['grama'][0] if t < 0.3 else (P['grama'][2] if t < 0.7 else P['grama'][4])

# limpeza de pixels soltos da textura da grama (as flores ficam: são textura intencional)
_g = np.zeros((H, W), bool)
for c in P['grama']:
    _g |= (img == np.array(c)).all(-1)
limpa_isolados(_g & campo & (yy < 150) & ~sombra)
# limpeza de pixels isolados nos planos distantes (sem textura pixel a pixel)
limpa_isolados((yy < 92) & ~cav & ~arvore)

# ================================================================ saída
out = Image.fromarray(img, 'RGB')
out.save(os.path.join(AQUI, 'cena.png'))
out.resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(AQUI, 'cena_x4.png'))
np.savez_compressed(os.path.join(AQUI, 'mascaras.npz'), cavaleiro=cav, arvore=arvore, elmo=elmo_all, caminho=cam)
g = (0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]).astype(np.uint8)
sil = np.where(cav | arvore | elmo_all, 0, 235).astype(np.uint8)
painel = np.concatenate([img, np.stack([sil] * 3, -1), np.stack([g] * 3, -1)], 1)
Image.fromarray(painel).resize((W * 3 * 2, H * 2), Image.NEAREST).save(os.path.join(AQUI, 'painel.png'))
print('ok', len(TODAS), 'cores na paleta')
