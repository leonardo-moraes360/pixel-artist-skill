"""Cena 320x180: cavaleiro sentado, escorado numa árvore, soprando um dente-de-leão cujas sementes voam rumo ao castelo.
Roteiro 3 (roteiro.py --seed 107): camadas tipo parallax, câmera alta, amanhecer frio com neblina baixa, paleta análoga
quente (âmbar/ocre/vermelho) + grama esmeralda pedida, personagem médio virado para a esquerda.
Luz: sol baixo à DIREITA e à frente (fora do quadro); sombras projetadas para a esquerda e para trás (para cima na imagem).

Uso: python -I gerar_cena.py  -> cena.png (nativa), cena_x4.png, painel.png, mascara_cavaleiro.png, checks.json
Tudo é desenhado em índices de uma paleta mestre única; o PNG final só contém cores dela.
"""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

AQUI = Path(__file__).resolve().parent
W, H = 320, 180
rng = np.random.default_rng(107)
YY, XX = np.mgrid[:H, :W]

# ----------------------------------------------------------------------------------------------- paleta mestre (63 cores)
RAMPAS = {   # cada rampa: escuro -> claro
    'ceu':      ['#7d84ad', '#a497b6', '#cfa9ac', '#ecc69e', '#f7dfb2'],
    'longe':    ['#7c7896', '#8f8aa8', '#aaa2b6', '#c6b8bc', '#ddd0cc'],   # colina, castelo, serra, neblina
    'vila':     ['#8c6e7e', '#b57c70', '#d4bea6'],                         # telhado sombra, telhado luz, parede luz
    'campo_l':  ['#6c8c80', '#7f9e8e', '#94ae9a'],                         # campos distantes
    'campo_m':  ['#2a775a', '#3a8c66', '#52a276'],                         # prado médio
    'grama':    ['#0e3a33', '#135243', '#18694d', '#1e8656', '#2aa463', '#5cc67e'],  # esmeralda (primeiro plano)
    'caminho':  ['#8a7064', '#ad8a6c', '#cba478', '#e2c290', '#b8a496'],    # o último é o caminho distante
    'tronco':   ['#2b1f25', '#4a352f', '#6d4c38', '#94683f'],
    'copa':     ['#163a31', '#215040', '#2f6a48', '#44864e', '#6ea458'],
    'aco':      ['#1a1f2e', '#323a50', '#525d7a', '#7b88a4', '#b0bcd0', '#eef0ea'],
    'tabardo':  ['#5a1c28', '#8e2a32', '#c0443c'],
    'ouro':     ['#d8aa48'],
    'pele':     ['#8a5040', '#c4845e', '#e6b088'],
    'cabelo':   ['#2e1e1e', '#553628'],
    'flor':     ['#e43c3c', '#f48c34', '#f8d44c', '#9a64d4', '#f294b4', '#f2ead8', '#5a86e0', '#b02e48'],
}
PAL, IDX, RAMPA_DE = [], {}, {}
for nome, cores in RAMPAS.items():
    for i, c in enumerate(cores):
        if c not in IDX:
            IDX[c] = len(PAL); PAL.append(tuple(int(c[k:k + 2], 16) for k in (1, 3, 5)))
        RAMPA_DE.setdefault(IDX[c], (nome, i))
R = {n: [IDX[c] for c in cs] for n, cs in RAMPAS.items()}
CONTORNO = R['aco'][0]
Lx, Ly, Lz = 0.72, -0.42, 0.55                       # luz: direita, alto, à frente
_n = np.sqrt(Lx * Lx + Ly * Ly + Lz * Lz); LUZ = (Lx / _n, Ly / _n, Lz / _n)

cv = np.full((H, W), R['ceu'][0], np.int32)          # canvas de índices


# ----------------------------------------------------------------------------------------------------------- primitivas
def m_poly(pts):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon([tuple(map(float, p)) for p in pts], fill=1)
    return np.array(im, bool)


def m_ell(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1.0


def m_capsula(p0, p1, w):
    im = Image.new('L', (W, H), 0); d = ImageDraw.Draw(im)
    d.line([tuple(p0), tuple(p1)], fill=1, width=int(w))
    r = (w - 1) / 2
    for (x, y) in (p0, p1): d.ellipse([x - r, y - r, x + r, y + r], fill=1)
    return np.array(im, bool)


def m_linha(pts, w=1):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).line([tuple(p) for p in pts], fill=1, width=w)
    return np.array(im, bool)


def campo_luz(mask, suave=1.2, altura=1.0, bias=None):
    """Campo contínuo de luz por peça: normal de um relevo (raiz da distância até a borda) · luz, + viés posicional."""
    d = ndi.distance_transform_edt(np.pad(mask, 2))[2:-2, 2:-2]
    h = ndi.gaussian_filter(np.sqrt(d) * altura, suave)
    gy, gx = np.gradient(h)
    nz = np.full_like(h, 0.6); nn = np.sqrt(gx * gx + gy * gy + nz * nz)
    v = (-gx * LUZ[0] - gy * LUZ[1] + nz * LUZ[2]) / nn
    if bias is not None: v = v + bias
    return v


def quantizar(mask, v, rampa, fr):
    """Distribui os tons da rampa pela ordem do campo de luz com as frações fr (escuro -> claro)."""
    vals = v[mask]; fr = np.asarray(fr, float) / np.sum(fr)
    lim = np.quantile(vals, np.cumsum(fr)[:-1]) if len(vals) else []
    out = np.zeros(mask.shape, np.int32)
    out[mask] = np.asarray(rampa)[np.searchsorted(lim, vals, side='right')]
    return out


def pintar(mask, rampa, fr, **kw):
    out = quantizar(mask, campo_luz(mask, **{k: kw[k] for k in kw if k in ('suave', 'altura', 'bias')}), rampa, fr)
    cv[mask] = out[mask]
    return out


def escurecer(mask, passos=1):
    """Sombra projetada/oclusão: desce 'passos' tons na rampa da própria cor (nunca multiplica RGB)."""
    ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs):
        nome, i = RAMPA_DE[cv[y, x]]
        rampa = R[nome] if nome not in ('caminho',) else R['caminho'][:4]
        if nome == 'caminho' and i == 4: rampa, i = [R['longe'][2], R['caminho'][4]], 1
        if nome in ('flor',): continue
        cv[y, x] = rampa[max(0, i - passos)]


def borda(mask):
    return mask & ~ndi.binary_erosion(mask)


def normal_saida(mask):
    g = ndi.gaussian_filter(mask.astype(float), 1.2); gy, gx = np.gradient(g)
    return -gx, -gy


# ===================================================================================================== 1. céu e nuvens
v = (YY / 58.0) * 0.85 + (XX / W) * 0.35 - 0.05
bayer = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0 - 0.5)
v = v + 0.03 * np.sin(XX / 17.0 + YY / 5.0)                # bandas limpas, levemente onduladas (fundo sem pontilhado)
cv[:] = np.asarray(R['ceu'])[np.clip((v * 5).astype(int), 0, 4)]
for (cx, cy, L_, e) in [(150, 14, 46, 2), (238, 25, 36, 2), (60, 36, 30, 1), (300, 8, 30, 1)]:   # nuvens alongadas
    nuv = m_ell(cx, cy, L_, e + 0.6) | m_ell(cx + L_ * 0.35, cy - 1, L_ * 0.5, e + 1.0)
    cv[nuv] = R['ceu'][1]
    cv[nuv & (YY >= cy + 1) & (XX > cx - L_ * 0.2)] = R['ceu'][4]   # base iluminada (sol baixo à direita)

# ===================================================================================== 2. serra distante e campos ao longe
serra_top = 47 + 3 * np.sin(XX / 23.0) + 2 * np.sin(XX / 9.0 + 1)
cv[(YY >= serra_top) & (XX > 110)] = R['longe'][4]
cv[(YY >= serra_top + 3) & (XX > 110)] = R['longe'][3]
campo_top = 57 + 2 * np.sin(XX / 31.0)
campos = YY >= campo_top
cv[campos] = R['campo_l'][1]
# retalhos de campo: faixas suaves (2 tons + cerca-viva), sem textura pixel a pixel
for k, (y0, x0, x1, t) in enumerate([(60, 150, 240, 2), (64, 210, 320, 0), (68, 140, 200, 0), (71, 230, 300, 2),
                                    (75, 170, 260, 2), (62, 260, 320, 2)]):
    faixa = campos & (YY >= y0) & (YY < y0 + 3 + k % 2) & (XX >= x0) & (XX < x1)
    cv[faixa] = R['campo_l'][t]

# ========================================================================================== 3. colina e castelo (fundo)
hx = np.arange(W)
perfil = 70 - 46 * np.exp(-((hx - 64) / 44.0) ** 2)
perfil = np.minimum(perfil, np.where(np.abs(hx - 64) < 26, 26 + 0.004 * (hx - 64) ** 2, 99))   # platô do castelo
colina = (YY >= perfil[XX]) & (YY < 78) & (XX < 175)
cv[colina] = R['longe'][1]
lado_luz = colina & (XX > 66 - (YY - 24) * 0.55 + 3 * np.sin(YY / 4.0))   # terminador inclinado (luz da direita e da frente)
cv[lado_luz] = R['longe'][2]
cv[colina & (YY <= perfil[XX] + 1) & (XX > 50)] = R['longe'][3]       # aresta iluminada do topo

C_S, C_L, C_J = R['longe'][2], R['longe'][3], R['longe'][1]   # castelo: 2 tons próximos (plano mais distante)


def torre(x0, x1, y0, y1, ameias=True, telhado=False):
    cv[y0:y1, x0:x1] = C_L
    sombra = max(1, int((x1 - x0) * 0.4)); cv[y0:y1, x0:x0 + sombra] = C_S    # luz da direita: lado esquerdo na sombra
    if ameias:
        for x in range(x0, x1):
            if (x - x0) % 2 == 1: cv[y0, x] = cv[y0 - 1, x] if y0 > 0 else cv[y0, x]
        for x in range(x0, x1, 2): cv[y0 - 1, x] = C_S if x < x0 + sombra else C_L
    if telhado:
        for i in range((x1 - x0 + 1) // 2 + 1):
            cv[y0 - 1 - i, x0 + i:x1 - i] = C_S


# muralha que acompanha o platô
for x in range(36, 94):
    topo = int(perfil[x]) - 7
    cv[topo:int(perfil[x]) + 1, x] = C_L if x >= 52 else C_S
    if x % 2 == 0: cv[topo - 1, x] = C_L if x >= 52 else C_S
torre(33, 39, 13, 26); torre(89, 95, 14, 27)
torre(52, 58, 12, 22)                                  # portão
cv[17:22, 54:57] = C_J                                 # arco do portão
torre(62, 74, 4, 22)                                   # torre de menagem
torre(66, 70, -0 + 1, 4, ameias=False, telhado=True)   # torrinha
for (x, y) in [(64, 8), (71, 8), (64, 13), (71, 13), (36, 17), (92, 18)]: cv[y, x] = C_J   # seteiras
cv[0:2, 69] = C_J; cv[0, 70:72] = R['vila'][1]          # mastro e flâmula (rosa dessaturado, o único acento do fundo)

# ========================================================================================== 4. vila no pé da colina
casas = [(112, 63, 7, 4), (121, 61, 6, 4), (129, 64, 8, 4), (139, 62, 6, 4), (147, 65, 7, 4), (104, 66, 6, 3),
         (156, 63, 6, 4), (136, 67, 7, 3), (120, 67, 6, 3), (163, 66, 6, 3)]
for (x, y, w, h) in casas:
    cv[y - h:y, x:x + w] = R['vila'][2]
    cv[y - h:y, x:x + max(1, w // 3)] = R['longe'][2]                  # parede na sombra
    for i in range(3):                                                  # telhado de duas águas, cumeeira ao meio
        cv[y - h - 1 - i, x + i - 1:x + w + 1 - i] = R['vila'][1]
        cv[y - h - 1 - i, x + i - 1:x + (w // 2)] = R['vila'][0]
    cv[y - 2, x + w - 2] = R['longe'][0]                               # janela
    if x + w < W: cv[y - h:y, x + w] = cv[y - h:y, x + w]              # sem contorno no plano distante
igreja = (143, 56, 4, 10)
cv[46:56, 143:147] = R['vila'][2]; cv[46:56, 143:144] = R['longe'][2]
for i in range(3): cv[45 - i, 143 + i // 2:147 - i // 2 - (i == 2)] = R['vila'][0] if i else R['vila'][1]
cv[44:46, 145] = R['vila'][0]; cv[50, 145] = R['longe'][0]

# ================================================================================================ 5. neblina baixa
nevoa = np.zeros((H, W), bool)
for (cx, cy, rx, ry) in [(100, 69, 60, 3), (170, 67, 50, 2.5), (40, 74, 50, 3), (240, 60, 60, 2), (300, 63, 30, 2),
                         (140, 72, 40, 2)]:
    nevoa |= m_ell(cx, cy, rx, ry)
nevoa &= (YY > 52)
cv[nevoa] = R['longe'][4]
cv[nevoa & ~ndi.binary_erosion(nevoa, iterations=1) & (YY < 70)] = R['longe'][3]

# ===================================================================================================== 6. prado médio
meio_top = 78 + 2.5 * np.sin(XX / 27.0 + 0.5) + 1.5 * np.sin(XX / 11.0)
meio = YY >= meio_top
ruido_m = ndi.gaussian_filter(rng.random((H, W)), 5)
ruido_m = (ruido_m - ruido_m.min()) / np.ptp(ruido_m)
vm = ruido_m * 0.6 + (YY - 78) / 70.0 * 0.6
cv[meio] = np.asarray(R['campo_m'])[np.clip((vm * 3).astype(int), 0, 2)][meio]
faixa_transicao = meio & (YY < meio_top + 9)                      # prado ao longe puxado para os campos distantes
cv[faixa_transicao & (ruido_m > 0.45)] = R['campo_l'][0]
cv[meio & (YY < meio_top + 3)] = R['campo_l'][0]

# =============================================================================== 7. caminho: entra pela borda DIREITA
eixo = np.array([(321, 100), (300, 99), (275, 98.5), (250, 98), (226, 96), (205, 93), (188, 89), (176, 84),
                 (166, 79), (157, 74), (150, 70), (146, 67)], float)
larg = np.linspace(11, 2, len(eixo))
caminho = np.zeros((H, W), bool)
for (p0, p1, w0, w1) in zip(eixo[:-1], eixo[1:], larg[:-1], larg[1:]):
    for t in np.linspace(0, 1, 30):
        p = p0 + (p1 - p0) * t; w = w0 + (w1 - w0) * t
        caminho |= m_ell(p[0], p[1], w * 0.62, max(0.8, w * 0.28))
caminho &= ~(YY < 63)
perto = caminho & (XX >= 196)
medio = caminho & (XX >= 165) & (XX < 196)
longe = caminho & (XX < 165)
vc = campo_luz(caminho, suave=1.5) + ndi.gaussian_filter(rng.random((H, W)), 1.5) * 0.6
cv[perto] = quantizar(perto, vc, R['caminho'][:4], [0.10, 0.25, 0.45, 0.20])[perto]
cv[medio] = quantizar(medio, vc, R['caminho'][1:4], [0.25, 0.5, 0.25])[medio]
cv[longe] = quantizar(longe, vc, [R['caminho'][4], R['longe'][3]], [0.5, 0.5])[longe]
# sulcos de roda no trecho próximo
for dy in (-2, 2):
    sul = m_linha([(320, 100 + dy), (290, 99 + dy * 0.9), (262, 98 + dy * 0.8), (236, 96.5 + dy * 0.6)])
    cv[sul & perto] = R['caminho'][1]

# =================================================================================== 8. primeiro plano: campo florido
frente_top = (139 + 3 * np.sin(XX / 19.0) + 2 * np.sin(XX / 7.0 + 2)).astype(int)
frente = YY >= frente_top
rf = ndi.gaussian_filter(rng.random((H, W)), 2.2); rf = (rf - rf.min()) / np.ptp(rf)
vf = rf * 0.75 + (YY - 139) / 41.0 * 0.15 + (XX / W) * 0.25
cv[frente] = np.asarray(R['grama'])[np.clip((vf * 4.2).astype(int) + 1, 1, 4)][frente]
cv[borda(frente) & (YY == frente_top)] = R['grama'][1]           # linha de oclusão entre prado e campo florido

# tufos de grama: aglomerados de 3–5 lâminas, escuro na base, claro na ponta (luz da direita)
def tufos(regiao, n, alt, tons):
    ys, xs = np.nonzero(regiao)
    for k in rng.choice(len(ys), n, replace=False):
        y0, x0 = ys[k], xs[k]
        for j in range(rng.integers(3, 6)):
            x = x0 + rng.integers(-2, 3); a = rng.integers(alt[0], alt[1] + 1); incl = rng.choice([-1, 0, 0, 1])
            for s in range(a):
                yy, xx = y0 - s, x + (incl if s >= a - 1 else 0)
                if 0 <= yy < H and 0 <= xx < W:
                    cv[yy, xx] = tons[min(len(tons) - 1, (s * len(tons)) // a)]


tufos(frente & (YY > 145), 260, (2, 4), [R['grama'][1], R['grama'][3], R['grama'][4], R['grama'][5]])
tufos(meio & (YY > 100) & ~caminho & ~frente, 120, (1, 3), [R['campo_m'][0], R['campo_m'][2]])

# arbustos ao longo do caminho (plano médio) e árvores pequenas nos campos distantes
for (cx, cy, r) in [(150, 88, 4), (161, 90, 3), (132, 82, 3), (184, 97, 4), (118, 92, 3), (60, 98, 5), (70, 97, 3),
                    (300, 112, 5), (310, 110, 3)]:
    b = m_ell(cx, cy, r * 1.2, r * 0.9) | m_ell(cx + r * 0.6, cy - r * 0.4, r * 0.8, r * 0.7)
    escurecer(m_ell(cx - r * 1.1, cy + r * 0.5, r * 1.3, r * 0.45) & ~b & ~caminho, 1)
    cv[b] = quantizar(b, campo_luz(b, suave=0.8), R['copa'][1:4], [0.3, 0.45, 0.25])[b]
for (cx, cy, r) in [(205, 60, 2.5), (226, 62, 3), (292, 58, 2.5), (180, 64, 2)]:
    b = m_ell(cx, cy, r, r * 0.9)
    cv[b] = R['campo_l'][0]; cv[b & (XX > cx)] = R['longe'][1] if False else R['campo_l'][1]

# ======================================================================================= 9. árvore (segundo plano, direita)
tronco = m_poly([(247, 153), (251, 148), (252, 120), (253, 95), (254, 66), (260, 66), (261, 95), (263, 122), (265, 148),
                 (271, 154), (262, 152), (256, 154)])
galhos = (m_capsula((256, 72), (232, 50), 4) | m_capsula((258, 70), (284, 46), 4) | m_capsula((246, 58), (222, 38), 3)
          | m_capsula((278, 52), (300, 36), 3))
# sombra projetada do tronco e da copa no chão (para a esquerda/para trás) e manchas de luz filtrada
sombra_copa = (m_ell(196, 121, 56, 13) | m_ell(232, 128, 30, 10)) & meio & ~frente
luz_filtrada = ndi.gaussian_filter(rng.random((H, W)), 2.0)
luz_filtrada = luz_filtrada > np.quantile(luz_filtrada[sombra_copa], 0.72)
escurecer(sombra_copa & ~luz_filtrada & ~caminho, 1)
escurecer(sombra_copa & ~luz_filtrada & caminho, 1)
sombra_tronco = m_poly([(248, 153), (264, 153), (196, 133), (190, 136)])
escurecer(sombra_tronco & ~frente, 1)
escurecer(sombra_tronco & frente, 2)

# tronco: luz à direita, casca em estrias verticais
bias_t = (XX - 258) / 8.0 * 0.5
tro = quantizar(tronco | galhos, campo_luz(tronco | galhos, suave=1.0, bias=bias_t), R['tronco'], [0.18, 0.32, 0.32, 0.18])
cv[tronco | galhos] = tro[tronco | galhos]
estrias = tronco & ((XX * 3 + (YY // 5) * 7) % 11 == 0) & (np.isin(cv, R['tronco'][2:]))
cv[estrias] = R['tronco'][1]
raizes = m_capsula((246, 153), (241, 155), 2) | m_capsula((268, 153), (274, 156), 2)
cv[raizes] = R['tronco'][2]; cv[raizes & (XX > 266)] = R['tronco'][3]
cv[borda(tronco) & (XX < 256)] = R['tronco'][0]

# copa: união de esferas (relevo) + aglomerados de folhas
copa = np.zeros((H, W), bool); hcopa = np.zeros((H, W))
blobs = [(232, 18, 22), (262, 8, 22), (298, 16, 24), (318, 40, 18), (214, 44, 16), (246, 44, 20), (282, 48, 20),
         (306, 66, 15), (266, 70, 14), (238, 66, 12), (200, 22, 14), (286, -4, 20)]
for (cx, cy, r) in blobs:
    d2 = (XX - cx) ** 2 + ((YY - cy) * 1.15) ** 2
    m = d2 <= r * r; copa |= m
    hcopa = np.maximum(hcopa, np.sqrt(np.clip(r * r - d2, 0, None)) / r)
for _ in range(160):                                    # aglomerados de folhas (bolhas de 2–4 px)
    cx, cy = rng.integers(190, 320), rng.integers(0, 82); r = rng.integers(2, 5)
    d2 = (XX - cx) ** 2 + (YY - cy) ** 2; m = d2 <= r * r
    if (copa & m).sum() < 0.5 * m.sum(): continue
    copa |= m
    hcopa = np.maximum(hcopa, np.where(m, hcopa + 0.25 * np.sqrt(np.clip(r * r - d2, 0, None)) / r, 0))
gy, gx = np.gradient(ndi.gaussian_filter(hcopa, 0.8))
vcopa = (-gx * LUZ[0] * 6 - gy * LUZ[1] * 6 + 0.6 * LUZ[2]) + (XX - 255) / 90.0 + (YY - 30) / 140.0
cv_copa = quantizar(copa, vcopa, R['copa'], [0.20, 0.26, 0.26, 0.18, 0.10])
cv[copa] = cv_copa[copa]
nb = normal_saida(copa)
e = borda(copa)
cv[e & ((nb[0] * LUZ[0] + nb[1] * LUZ[1]) < 0)] = R['copa'][0]   # contorno só no lado da sombra (segundo plano)
for (cx, cy) in [(224, 40), (290, 30), (252, 26)]:                # frestas de céu na copa
    fr = m_ell(cx, cy, 2.2, 1.4) & copa
    cv[fr] = R['ceu'][2]; cv[borda(fr) & (YY > cy)] = R['copa'][0]

# =================================================================================================== 10. o cavaleiro
# cânone: cabeça de 9 px (realista ~7 cabeças -> 63 px em pé); sentado, costas no tronco, virado para a esquerda.
# quadril (238,148); fossa do pescoço ~1,3 cabeça abaixo do topo; coxa e canela ~2 cabeças cada.
PECAS = []          # (nome, máscara, rampa, frações)
AC = R['aco']
A2 = [AC[2], AC[4]]                         # peças com < 6 px de largura: no máximo 2 tons
PECAS += [
    ('perna_tras_coxa', m_capsula((238, 145), (224, 133), 6), [AC[1], AC[2], AC[3], AC[4]], [0.25, 0.30, 0.30, 0.15]),
    ('perna_tras_canela', m_capsula((223, 134), (219, 149), 5), A2, [0.5, 0.5]),
    ('perna_tras_joelheira', m_ell(223.5, 133, 2.6, 2.6), [AC[2], AC[3], AC[5]], [0.4, 0.45, 0.15]),
    ('pe_tras', m_poly([(212, 148), (220, 147), (221, 153), (210, 153), (209, 151)]), A2, [0.5, 0.5]),
    ('bainha', m_capsula((236, 150), (206, 168), 2), [R['tronco'][1], R['tronco'][2]], [0.5, 0.5]),
    ('torso', m_poly([(235, 121), (245, 119), (247, 124), (248, 147), (239, 150), (235, 147), (233, 139), (233, 130)]),
     AC[1:6], [0.26, 0.30, 0.24, 0.15, 0.05]),
    ('perna_frente_coxa', m_capsula((239, 151), (223, 156), 7), AC[1:5], [0.25, 0.30, 0.30, 0.15]),
    ('perna_frente_canela', m_capsula((222, 157), (206, 159), 5), A2, [0.5, 0.5]),
    ('perna_frente_joelheira', m_ell(222.5, 156, 2.6, 2.6), [AC[2], AC[3], AC[5]], [0.4, 0.45, 0.15]),
    ('pe_frente', m_poly([(201, 152), (205, 152), (208, 160), (200, 161), (198, 157)]), A2, [0.5, 0.5]),
    ('tabardo', m_poly([(234, 139), (247, 138), (248, 147), (244, 154), (236, 155), (231, 152), (233, 145)]),
     R['tabardo'], [0.3, 0.45, 0.25]),
    ('cinto', m_poly([(233, 137), (247, 136), (247, 138), (233, 139)]), [R['tronco'][1], R['tronco'][2]], [0.5, 0.5]),
    ('punho_espada', m_capsula((236, 146), (241, 141), 2), [R['tronco'][1], R['tronco'][2]], [0.5, 0.5]),
    ('guarda', m_linha([(233, 145), (237, 149)]), [AC[3]], [1]),
    ('pomo', m_ell(241.5, 140.5, 1.1, 1.1), R['ouro'], [1]),
    ('gorjal', m_ell(242, 119.5, 4.0, 2.0), [AC[2], AC[4]], [0.5, 0.5]),
    ('cabeca', m_ell(241, 112, 4.3, 4.6) | m_poly([(237, 113), (240, 117.5), (237, 116.5)]), R['pele'], [0.12, 0.50, 0.38]),
    ('ombreira', m_ell(241, 123.5, 4.8, 3.6), AC[1:6], [0.22, 0.28, 0.28, 0.16, 0.06]),
    ('braco', m_capsula((239, 126), (229, 131), 4), A2, [0.5, 0.5]),
    ('antebraco', m_capsula((228, 130), (232, 120), 4), A2, [0.45, 0.55]),
    ('manopla', m_ell(232.3, 118.6, 2.0, 2.0), [AC[3], AC[4]], [0.5, 0.5]),
]
uniao = np.zeros((H, W), bool)
for _, m, _, _ in PECAS: uniao |= m
# oclusão de contato e sombra projetada do cavaleiro (para a esquerda/para trás)
sombra_cav = (m_ell(220, 151, 22, 4) | m_ell(210, 146, 10, 4)) & ~uniao
escurecer(sombra_cav & frente, 2); escurecer(sombra_cav & ~frente, 1)
escurecer(borda(ndi.binary_dilation(tronco, iterations=1)) & ~tronco & (YY > 118) & (XX < 256), 1)   # costas no tronco
fundo_sem_cav = cv.copy()

desenhado = np.zeros((H, W), bool)
for nome, m, rampa, fr in PECAS:
    bias = None
    if nome == 'cabeca': bias = -(XX - 241) / 4.3 * 0.25             # rosto (à esquerda) recebe a luz frontal
    out = quantizar(m, campo_luz(m, suave=1.0, bias=bias), rampa, fr)
    cv[m] = out[m]
    desenhado |= m
    # contorno seletivo: silhueta (borda que dá para fora do cavaleiro) e contorno interno no lado da sombra
    e = borda(m); nx_, ny_ = normal_saida(m); lit = (nx_ * LUZ[0] + ny_ * LUZ[1]) > 0
    fora = ndi.binary_dilation(~uniao) & e
    cv[fora & lit] = rampa[0]
    cv[fora & ~lit] = CONTORNO if nome != 'cabeca' else R['pele'][0]
    if nome not in ('guarda', 'pomo', 'cinto', 'punho_espada', 'cabeca'):
        dentro = e & ~fora & ~lit & ndi.binary_dilation(desenhado & ~m)
        cv[dentro] = rampa[0]
# cabelo curto e barba; rosto de perfil virado para a esquerda
cab = m_ell(241, 112, 4.3, 4.6)
cabelo = cab & ((YY <= 108.5) | ((XX >= 243) & (YY <= 115)) | (XX >= 244))
cv[cabelo] = R['cabelo'][1]
cv[cabelo & ((XX >= 245) | (YY <= 107.5)) & ~((XX >= 243) & (YY <= 108))] = R['cabelo'][0]
cv[cabelo & (XX >= 243) & (YY <= 108)] = R['cabelo'][1]
for (x, y, c) in [(238, 111, R['cabelo'][0]),                       # olho
                  (237, 110, R['cabelo'][1]), (238, 110, R['cabelo'][1]),   # sobrancelha
                  (236, 112, R['pele'][1]), (236, 113, R['pele'][0]),       # nariz
                  (237, 115, R['pele'][0]),                         # boca em bico (soprando)
                  (239, 116, R['cabelo'][1]), (240, 116, R['cabelo'][1]), (241, 115, R['cabelo'][1]),  # barba
                  (242, 112, R['pele'][0])]:                         # orelha
    cv[y, x] = c
uniao_cav = uniao.copy()

# limpeza de cantos: raspa cantos convexos de 90° na silhueta (evita "doubles" no contorno)
for _ in range(1):
    e = borda(uniao_cav)
    for y, x in zip(*np.nonzero(e)):
        if not (2 <= y < H - 2 and 2 <= x < W - 2): continue
        for dy, dx in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            fora3 = [uniao_cav[y - dy, x - dx], uniao_cav[y - dy, x], uniao_cav[y, x - dx]]
            dentro3 = [uniao_cav[y, x + dx], uniao_cav[y + dy, x], uniao_cav[y + dy, x + dx]]
            if not any(fora3) and all(dentro3) and not uniao_cav[y - dy, x + dx] and not uniao_cav[y + dy, x - dx]:
                cv[y, x] = fundo_sem_cav[y, x]; uniao_cav[y, x] = False; break

# ========================================================== 11. detalhe narrativo: dente-de-leão e sementes rumo ao castelo
haste = m_linha([(232, 117), (234, 114), (234, 112)])
cv[haste & ~m_ell(232.3, 118.6, 2.0, 2.0)] = R['copa'][3]
pompom = [(234, 110), (235, 111), (233, 111)]
for (x, y) in pompom: cv[y, x] = R['flor'][5]                     # o que restou do pompom
sementes = [(230, 107), (225, 105), (219, 102), (212, 99), (204, 96), (195, 92), (185, 89), (174, 85), (162, 81),
            (149, 76), (135, 71), (120, 65), (104, 58), (88, 50)]
for i, (x, y) in enumerate(sementes):
    cv[y, x] = R['flor'][5] if i < 9 else R['longe'][4]               # some na névoa quando se afasta
    if i < 7: cv[y + 1, x] = R['ceu'][3]                               # filamento da semente
uniao_cav |= haste
for (x, y) in pompom: uniao_cav[y, x] = True

# ================================================================================ 12. elmo deixado no meio das flores
elmo = m_ell(183, 162, 5.2, 4.4) | m_poly([(178, 162), (188, 162), (187, 166), (179, 166)])
escurecer(m_ell(178, 160, 7, 3.2) & ~elmo & frente, 2)                         # sombra projetada à esquerda
out = quantizar(elmo, campo_luz(elmo, suave=1.0), AC[1:6], [0.2, 0.28, 0.28, 0.18, 0.06])
cv[elmo] = out[elmo]
ex, ey = normal_saida(elmo); lit = (ex * LUZ[0] + ey * LUZ[1]) > 0
cv[borda(elmo) & lit] = AC[1]; cv[borda(elmo) & ~lit] = CONTORNO
cv[161, 179:186] = AC[0]                                                       # fenda do visor
for x in (180, 182, 184): cv[164, x] = AC[1]                                    # furos de respiro
cv[156:158, 182:185] = R['tabardo'][2]; cv[157, 181] = R['tabardo'][1]; cv[155, 183] = R['tabardo'][2]   # penacho

# ============================================================================================ 13. flores (multicoloridas)
def flor(x, y, cor, tam):
    pts = [(0, 0)] if tam == 1 else ([(0, 0), (1, 0)] if tam == 2 else [(0, -1), (-1, 0), (1, 0), (0, 1)])
    if tam >= 3:
        if 0 <= y + 2 < H: cv[y + 2, x] = R['grama'][1]                          # caule
        cv[y, x] = R['flor'][2] if cor != R['flor'][2] else R['flor'][1]          # miolo
    for dx, dy in pts:
        if 0 <= y + dy < H and 0 <= x + dx < W: cv[y + dy, x + dx] = cor


CORES_PERTO = [R['flor'][i] for i in (0, 1, 2, 3, 4, 5, 6, 7)]
proibido = ndi.binary_dilation(uniao_cav | elmo, iterations=1)
# aglomerados irregulares: centros de manchas + espalhamento
for _ in range(34):
    cx, cy = rng.integers(0, W), rng.integers(146, 180); cor0 = rng.choice(CORES_PERTO)
    for _k in range(rng.integers(3, 9)):
        x = int(np.clip(cx + rng.normal(0, 6), 1, W - 2)); y = int(np.clip(cy + rng.normal(0, 3), 145, H - 2))
        if proibido[y, x] or not frente[y, x]: continue
        cor = cor0 if rng.random() < 0.6 else rng.choice(CORES_PERTO)
        flor(x, y, cor, 3 if y > 158 else 2)
for _ in range(150):                                                           # flores soltas, menores ao longe
    x, y = rng.integers(1, W - 1), rng.integers(141, 179)
    if proibido[y, x] or not frente[y, x]: continue
    flor(x, y, rng.choice(CORES_PERTO), 2 if y > 160 else 1)
CORES_MEIO = [R['flor'][7], R['tabardo'][2], R['flor'][3], R['ceu'][3], R['flor'][4]]
for _ in range(26):                     # prado médio: manchas de flores (pares de 2 px agrupados), nunca pontos soltos
    cx, cy = rng.integers(0, W), rng.integers(96, 137); cor = CORES_MEIO[rng.integers(len(CORES_MEIO))]
    for _k in range(rng.integers(3, 7)):
        x = int(np.clip(cx + rng.normal(0, 5), 0, W - 2)); y = int(np.clip(cy + rng.normal(0, 1.5), 90, 138))
        if not all(meio[y, x + j] and not caminho[y, x + j] and not frente[y, x + j] and not tronco[y, x + j]
                   and not proibido[y, x + j] and RAMPA_DE[cv[y, x + j]][0] == 'campo_m' for j in (0, 1)): continue
        cv[y, x:x + 2] = cor
# algumas hastes de flor na frente dos pés (integra o cavaleiro ao campo)
for (x, y) in [(199, 160), (206, 161), (213, 160)]:
    cv[y - 1:y + 1, x] = R['grama'][3]; cv[y - 2, x] = R['flor'][2]

# ================================================================================================= saída e checks
rgb = np.asarray(PAL, np.uint8)[cv]
Image.fromarray(rgb, 'RGB').save(AQUI / 'cena.png')
Image.fromarray(rgb, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(AQUI / 'cena_x4.png')
Image.fromarray((uniao_cav * 255).astype(np.uint8)).save(AQUI / 'mascara_cavaleiro.png')

# painel: cor / silhueta preta do cavaleiro / escala de cinza (3x)
cinza = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.uint8)
sil = np.where(uniao_cav, 0, 255).astype(np.uint8)
x0, y0, x1, y1 = 180, 100, 280, 170
tiles = [Image.fromarray(rgb[y0:y1, x0:x1]), Image.fromarray(np.stack([sil[y0:y1, x0:x1]] * 3, -1)),
         Image.fromarray(np.stack([cinza[y0:y1, x0:x1]] * 3, -1))]
pan = Image.new('RGB', ((x1 - x0) * 3 * 3 + 8, (y1 - y0) * 3 + (H * 2) + 8), (24, 24, 28))
for i, t in enumerate(tiles): pan.paste(t.resize(((x1 - x0) * 3, (y1 - y0) * 3), Image.NEAREST), (i * ((x1 - x0) * 3 + 4), 0))
pan.paste(Image.fromarray(np.stack([cinza] * 3, -1)).resize((W * 2, H * 2), Image.NEAREST), (0, (y1 - y0) * 3 + 8))
pan.save(AQUI / 'painel.png')

# --- checks automáticos
cores = {tuple(c) for c in rgb.reshape(-1, 3)}
fora_paleta = len(cores - set(PAL))
buracos = int((ndi.binary_fill_holes(uniao_cav) & ~uniao_cav).sum())
e = borda(uniao_cav)
Lc = int(sum(1 for y, x in zip(*np.nonzero(e)) if 0 < y < H - 1 and 0 < x < W - 1
             and ((e[y, x + 1] or e[y, x - 1]) and (e[y + 1, x] or e[y - 1, x]))))
area_cav = int(uniao_cav.sum())
vals, cont = np.unique(cv[uniao_cav], return_counts=True)
maior = float(cont.max() / area_cav)
iso = 0
for y in range(1, H - 1):
    for x in range(1, W - 1):
        c = cv[y, x]
        if c != cv[y - 1, x] and c != cv[y + 1, x] and c != cv[y, x - 1] and c != cv[y, x + 1]: iso += 1
iso_frente = sum(1 for y in range(141, H - 1) for x in range(1, W - 1)
                 if all(cv[y, x] != cv[y + a, x + b] for a, b in ((-1, 0), (1, 0), (0, -1), (0, 1))))
checks = {
    'tamanho': [W, H], 'cores_distintas_png': len(cores), 'cores_paleta_mestre': len(PAL), 'cores_fora_da_paleta': fora_paleta,
    'alfa': 'RGB opaco (sem canal alfa)', 'cavaleiro_area_px': area_cav, 'cavaleiro_buracos_px': buracos,
    'cavaleiro_borda_px': int(e.sum()), 'cavaleiro_cantos_L_px': Lc, 'cavaleiro_cantos_L_frac': round(Lc / max(1, e.sum()), 4),
    'cavaleiro_maior_cor_frac': round(maior, 3), 'pixels_isolados_total': iso, 'pixels_isolados_no_campo_florido': iso_frente,
    'pixels_isolados_fora_do_campo_florido': iso - iso_frente,
}
json.dump(checks, open(AQUI / 'checks.json', 'w'), ensure_ascii=False, indent=1)
print(json.dumps(checks, ensure_ascii=False))
