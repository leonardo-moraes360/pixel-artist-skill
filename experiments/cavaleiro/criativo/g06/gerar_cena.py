"""Gera miniaturas (4 roteiros, seed 106) e a cena final (roteiro 3) do cavaleiro escorado na árvore.

Uso: python -I gerar_cena.py   (escreve miniaturas.png, cena.png, cena_x4.png, painel.png na pasta do script)
Tudo é desenhado num canvas de índices da paleta mestre; o PNG final só contém cores da paleta.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy.ndimage import distance_transform_edt, gaussian_filter, binary_dilation, binary_erosion

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(106)

# ---------------------------------------------------------------- paleta mestre (escuro -> claro em cada rampa)
PAL = {}
def rampa(nome, cores):
    PAL[nome] = cores
rampa('ceu',    [(46, 38, 58), (64, 52, 70), (88, 70, 82), (122, 94, 94), (166, 128, 102), (204, 166, 116)])
rampa('colina', [(76, 64, 82), (96, 80, 92)])
rampa('castelo',[(72, 60, 80), (100, 84, 94)])
rampa('parede', [(116, 100, 94), (154, 132, 110)])
rampa('telhado',[(108, 64, 58), (148, 84, 64)])
rampa('distante',[(72, 104, 86), (98, 128, 98)])
rampa('meio',   [(38, 88, 68), (52, 114, 82), (74, 142, 96)])
rampa('caminho',[(118, 90, 62), (158, 124, 82), (196, 160, 104)])
rampa('grama',  [(12, 50, 40), (18, 82, 58), (24, 118, 76), (40, 154, 92), (96, 196, 114)])
rampa('casca',  [(40, 28, 30), (66, 44, 38), (98, 66, 48), (138, 98, 64)])
rampa('folha',  [(18, 44, 38), (28, 70, 48), (50, 102, 56), (94, 136, 60), (150, 168, 72)])
rampa('aco',    [(36, 38, 52), (66, 70, 88), (106, 112, 128), (158, 162, 170), (228, 214, 188)])
rampa('pano',   [(74, 26, 34), (120, 40, 40), (168, 62, 48), (206, 104, 64)])
rampa('couro',  [(58, 36, 30), (96, 60, 40), (134, 88, 54)])
rampa('ouro',   [(120, 86, 40), (196, 150, 64)])
rampa('contorno',[(24, 18, 26)])
rampa('flor',   [(220, 56, 52), (244, 206, 72), (238, 224, 194), (150, 96, 190), (236, 134, 56), (232, 128, 160)])

CORES = []; IDX = {}
for nome, cs in PAL.items():
    IDX[nome] = []
    for c in cs:
        if c not in CORES:
            CORES.append(c)
        IDX[nome].append(CORES.index(c))
CORES_NP = np.array(CORES, np.uint8)
def R(nome, i=None):
    return IDX[nome] if i is None else IDX[nome][i]
O = R('contorno', 0)

# ---------------------------------------------------------------- utilitários
def poly_mask(pts):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon(pts, fill=1); return np.array(im, bool)
def ellipse_mask(x0, y0, x1, y1):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).ellipse([x0, y0, x1, y1], fill=1); return np.array(im, bool)
def line_mask(pts, width):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).line(pts, fill=1, width=width, joint='curve'); return np.array(im, bool)

LUZ = np.array([0.78, -0.62])  # luz do alto à DIREITA (padrão quebrado)
QUOTAS = {1: [1.0], 2: [0.42, 0.58], 3: [0.3, 0.45, 0.25], 4: [0.14, 0.3, 0.4, 0.16], 5: [0.1, 0.2, 0.34, 0.26, 0.1],
          6: [0.08, 0.14, 0.24, 0.26, 0.18, 0.1]}

def shade(I, mask, ramp, quotas=None, wdepth=0.35, extra=None, luz=LUZ):
    """Campo contínuo por peça (posição ao longo da luz + profundidade até a borda + oclusão) quantizado na rampa."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return
    n = len(ramp); q = np.cumsum(quotas or QUOTAS[n])
    proj = xs * luz[0] + ys * luz[1]
    proj = (proj - proj.min()) / max(np.ptp(proj), 1e-6)
    d = distance_transform_edt(mask)[ys, xs]; d = np.minimum(d / max(d.max() * 0.7, 1), 1)
    f = proj + wdepth * d
    if extra is not None:
        f = f + extra[ys, xs]
    order = np.argsort(np.argsort(f)) / max(len(f) - 1, 1)
    k = np.searchsorted(q, order, side='left').clip(0, n - 1)
    I[ys, xs] = np.array(ramp)[k]

def borda(mask):
    return mask & ~binary_erosion(mask)

# ================================================================ MINIATURAS (48x27, silhueta + 4 valores)
def miniaturas():
    w, h = 48, 27
    V = [(30, 30, 38), (88, 88, 96), (150, 150, 150), (214, 214, 214)]
    def novo():
        return np.zeros((h, w), int)
    def el(a, x0, y0, x1, y1, v):
        im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).ellipse([x0, y0, x1, y1], fill=1); a[np.array(im, bool)] = v
    def pl(a, pts, v):
        im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).polygon(pts, fill=1); a[np.array(im, bool)] = v
    def ln(a, pts, v, wd=1):
        im = Image.new('L', (w, h), 0); ImageDraw.Draw(im).line(pts, fill=1, width=wd); a[np.array(im, bool)] = v
    out = []
    # V1: camadas de parallax, 3/4 por trás, neblina fria, personagem pequeno, horizonte a 1/3
    a = novo(); a[:] = 2; a[:9] = 3
    pl(a, [(0, 13), (14, 6), (24, 10), (30, 13)], 1); pl(a, [(10, 9), (16, 4), (22, 9)], 1)
    a[13:18] = 2; pl(a, [(30, 18), (24, 13), (26, 13)], 3); a[18:] = 1
    pl(a, [(14, 27), (20, 18), (21, 18), (24, 27)], 2)
    a[3:20, 32:35] = 0; el(a, 26, 0, 44, 10, 0); el(a, 29, 16, 32, 21, 0); a[21:, :] = 0
    out.append(a)
    # V2: horizonte baixo, céu dominante, cavaleiro grande de frente virado à esquerda
    a = novo(); a[:] = 3; a[:6] = 2; a[20:] = 2; pl(a, [(2, 20), (8, 16), (14, 20)], 1)
    a[:22, 38:42] = 1; el(a, 30, 0, 48, 10, 1)
    el(a, 20, 5, 27, 11, 0); pl(a, [(16, 11), (30, 11), (32, 22), (14, 22)], 0); pl(a, [(8, 21), (16, 18), (20, 22), (8, 24)], 0)
    a[23:] = 1
    out.append(a)
    # V3: personagem no terço direito, espaço negativo amplo, céu escuro e chão iluminado
    a = novo(); a[:] = 0; a[6:10] = 1; a[10:12] = 2
    pl(a, [(0, 12), (6, 7), (14, 6), (22, 12)], 1); a[4:7, 8:13] = 1
    a[12:] = 3; ln(a, [(34, 21), (26, 16), (20, 12)], 2, 2)
    a[:22, 38:42] = 0; el(a, 28, -4, 52, 8, 0)
    el(a, 34, 13, 37, 16, 0); pl(a, [(33, 16), (37, 16), (38, 21), (28, 21), (30, 18)], 0); a[16:22, 27] = 0
    a[21:] = 2; a[24:, :] = 1
    out.append(a)
    # V4: horizonte alto, chão dominante, câmera rente ao chão, flores grandes na frente
    a = novo(); a[:] = 1; a[:4] = 0
    pl(a, [(0, 7), (8, 3), (16, 7)], 1); a[7:] = 2
    ln(a, [(30, 19), (20, 10), (14, 7)], 3, 2)
    a[:17, 40:43] = 0; el(a, 32, -3, 48, 6, 0)
    el(a, 35, 9, 38, 12, 0); pl(a, [(33, 12), (38, 12), (39, 17), (27, 17)], 0)
    for x in range(0, 48, 5):
        el(a, x, 20 + (x * 7) % 4, x + 3, 23 + (x * 7) % 4, 3)
    a[24:] = 1
    for x in range(2, 48, 6):
        el(a, x, 22, x + 4, 26, 3)
    out.append(a)
    esc, gap = 5, 6
    tela = np.full((h * esc + 24, 4 * w * esc + 5 * gap, 3), 236, np.uint8)
    for i, a in enumerate(out):
        rgb = np.array(V, np.uint8)[a]
        big = rgb.repeat(esc, 0).repeat(esc, 1)
        x0 = gap + i * (w * esc + gap)
        tela[18:18 + h * esc, x0:x0 + w * esc] = big
        # numeração: i+1 pontos escuros acima da miniatura
        for k in range(i + 1):
            tela[5:12, x0 + k * 10:x0 + k * 10 + 7] = 40
    Image.fromarray(tela).save(os.path.join(AQUI, 'miniaturas.png'))

# ================================================================ CENA FINAL (roteiro 3)
def ruido(sigma, seed):
    r = np.random.default_rng(seed).standard_normal((H, W))
    r = gaussian_filter(r, sigma); return r / r.std()

def cena():
    I = np.zeros((H, W), int)
    yy, xx = np.mgrid[0:H, 0:W]

    # ---- céu de tempestade: escuro em cima, faixa âmbar baixa (chão iluminado vem de uma brecha à direita)
    n1 = ruido((3, 14), 1); n2 = ruido((2, 6), 2)
    v = (yy / 78.0) ** 1.25 + 0.07 * n1 + 0.03 * n2 + 0.10 * (xx / W)
    ceu = R('ceu')
    lim = [0.30, 0.50, 0.68, 0.84, 0.97]
    I[:] = np.array(ceu)[np.searchsorted(lim, v).clip(0, 5)]

    # ---- colina distante com castelo (plano mais distante: 2 tons, sem contorno, sem textura)
    hx = np.arange(W).astype(float)
    # colina arredondada: topo em x~67, desce até a planície (y~92) em x~170 e até y~74 na borda esquerda
    perfil = np.where(hx < 67, 50 + 24 * (1 - np.cos(np.clip((67 - hx) / 67, 0, 1) * np.pi / 2)) ** 1.6,
                      50 + 42 * np.sin(np.clip((hx - 67) / 103, 0, 1) * np.pi / 2) ** 1.8)
    perfil = np.where(hx > 170, 200, perfil) + 0.8 * np.sin(hx / 5.0)
    colina = (yy >= perfil[None, :]) & (yy < 116)
    I[colina] = R('colina', 0)
    # luz da direita: a encosta voltada para a direita fica clara (fronteira curva, segue a forma)
    clara = colina & (xx > 70 + 0.55 * (yy - 50) - 6 * np.sin((yy - 50) / 14.0))
    I[clara] = R('colina', 1)

    # castelo no topo
    cas = np.zeros((H, W), bool)
    def ret(x0, y0, x1, y1):
        cas[y0:y1, x0:x1] = True
    ret(48, 38, 86, 52)          # muralha
    for x in range(48, 86, 4):   # ameias
        ret(x, 36, x + 2, 38)
    ret(44, 30, 51, 52); ret(83, 28, 90, 52)  # torres laterais
    for x0 in (44, 83):
        for x in range(x0, x0 + 7, 3):
            ret(x, 28 if x0 == 44 else 26, x + 2, 30 if x0 == 44 else 28)
    ret(60, 20, 70, 40)          # torre de menagem
    for x in range(60, 70, 3):
        ret(x, 18, x + 2, 20)
    ret(64, 13, 65, 18)          # mastro
    cas[13:16, 65:68] = True     # bandeira
    I[cas] = R('castelo', 0)
    lado_luz = cas & (((xx >= 87) & (xx < 90)) | ((xx >= 67) & (xx < 70) & (yy < 40)) | ((xx >= 48) & (xx < 51) & (yy < 52)) | ((xx >= 76) & (yy >= 38) & (yy < 52)))
    I[lado_luz] = R('castelo', 1)
    I[13:16, 65:68] = R('telhado', 1)   # bandeira: única nota quente do fundo, 2 px de altura
    # porta da muralha (massa escura)
    I[46:52, 66:70] = R('colina', 0)

    # ---- campos distantes (entre a colina e o meio-plano)
    I[(yy >= 92) & (yy < 118)] = R('distante', 1)
    faixa = (yy >= 92) & (yy < 118) & ((ruido((1.2, 10), 3) > 0.55) | (yy > 108))
    I[faixa] = R('distante', 0)

    # ---- vila no pé da colina (2 tons por material, sem contorno)
    casas = [(96, 86, 8, 6), (106, 88, 10, 6), (118, 85, 7, 7), (127, 89, 9, 5), (138, 87, 8, 6), (148, 90, 7, 5),
             (112, 93, 8, 5), (132, 94, 9, 5)]
    for (x, y, w, h) in casas:
        I[y:y + h, x:x + w] = R('parede', 1)
        I[y:y + h, x:x + max(2, w // 3)] = R('parede', 0)          # lado esquerdo na sombra
        for k in range(4):                                         # telhado em duas águas
            I[y - 4 + k, x - 1 + (3 - k):x + w + 1 - (3 - k)] = R('telhado', 1)
            I[y - 4 + k, x - 1 + (3 - k):x - 1 + (3 - k) + max(1, (w + 2 - 2 * (3 - k)) // 2)] = R('telhado', 0)
    I[78:82, 120] = R('parede', 0)  # torre da capela
    I[76:78, 120] = R('telhado', 0)

    # ---- meio-plano: prado esmeralda dessaturado
    meio = yy >= 110 + 4 * np.sin(xx / 23.0)
    nm = ruido((1.2, 9), 4)
    f = 0.5 * nm + 0.35 * (xx / W) + 0.25 * (yy - 125) / 20.0
    I[meio] = np.array(R('meio'))[np.digitize(f, [-0.25, 0.45])][meio]

    # ---- caminho: nasce no meio-plano junto ao cavaleiro e serpenteia até a vila (não entra pela borda de baixo)
    t = np.linspace(0, 1, 400)
    cx = 190 - 70 * t + 22 * np.sin(t * 5.2)
    cy = 152 - 58 * t
    larg = 9 * (1 - t) ** 1.3 + 1
    cam = np.zeros((H, W), bool)
    for x, y, l in zip(cx, cy, larg):
        x0, x1 = int(round(x - l)), int(round(x + l)) + 1
        cam[int(round(y)), max(x0, 0):min(x1, W)] = True
    cam &= yy >= 93
    ncam = ruido((1, 3), 5)
    perto = cam & (yy >= 120)
    I[cam] = R('caminho', 1)
    # perto: 3 tons (sulcos), borda esquerda na sombra (luz da direita)
    I[perto & (ncam > 0.6)] = R('caminho', 2)
    I[perto & (ncam < -0.7)] = R('caminho', 0)
    esq = cam & ~np.roll(cam, 1, axis=1)
    I[esq & perto] = R('caminho', 0)

    # ---- primeiro plano: grama esmeralda (y >= 144) com textura em aglomerados
    G = R('grama')
    chao = yy >= 141 + 3 * np.sin(xx / 17.0 + 1)
    ng = ruido((1.2, 2.2), 6); ng2 = ruido((0.6, 1.0), 7)
    fg = 0.65 * ng + 0.35 * ng2 + 1.4 * (yy - 150) / 30.0 + 0.5 * (xx / W)
    gi = np.digitize(fg, [-1.3, -0.35, 0.55, 1.55])
    I[chao] = np.array(G)[gi][chao]
    # transição meio-plano -> frente: faixa de grama média
    trans = (~chao) & (yy >= 132) & meio
    I[trans & (ruido((1, 3), 8) > 0.3)] = R('meio', 2)
    # lâminas de grama (traços verticais de 2–4 px, deslocam ao próximo tom distinto)
    for _ in range(900):
        x = rng.integers(0, W); y = rng.integers(146, H)
        hgt = 2 + int((y - 146) / 12) + rng.integers(0, 2)
        base = I[y, x]
        if base not in G:
            continue
        k = G.index(base); up = rng.random() < 0.6
        k2 = min(k + 1, 4) if up else max(k - 1, 0)
        for j in range(hgt):
            if y - j >= 0 and I[y - j, x] in G:
                I[y - j, x] = G[k2]

    # ---- árvore no segundo plano, à DIREITA (padrão quebrado), tronco + copa saindo pelo topo/direita
    tronco = poly_mask([(240, 18), (252, 16), (255, 60), (258, 110), (262, 140), (270, 150), (264, 152), (230, 152),
                        (234, 146), (238, 120), (240, 70)])
    galho1 = line_mask([(246, 46), (226, 30), (210, 22)], 5)
    galho2 = line_mask([(252, 40), (275, 24), (300, 18)], 6)
    raiz = line_mask([(258, 146), (276, 152)], 3) | line_mask([(236, 148), (226, 153)], 3)
    arv = tronco | galho1 | galho2 | raiz
    # oclusão: a copa escurece o alto do tronco
    occ = np.clip((60 - yy) / 60.0, 0, 1) * -0.5
    shade(I, arv, R('casca'), quotas=[0.22, 0.34, 0.3, 0.14], wdepth=0.25, extra=occ)
    # textura de casca: estrias verticais, ao próximo tom distinto
    nb = ruido((4, 0.6), 9)
    est = arv & (nb > 1.1)
    for y, x in zip(*np.nonzero(est)):
        k = R('casca').index(I[y, x]); I[y, x] = R('casca', max(k - 1, 0))
    nodo = ellipse_mask(243, 92, 247, 97)
    I[nodo & arv] = R('casca', 0)
    I[borda(arv) & (xx < 250)] = O

    # copa: aglomerados de 5 tons (bolhas sombreadas cada uma com a luz da cena)
    copa = np.zeros((H, W), bool)
    bolhas = [(250, 6, 26), (285, 10, 30), (312, 30, 22), (222, 14, 20), (200, 26, 14), (268, 34, 20), (300, 52, 18),
              (240, 36, 16), (316, 4, 22), (230, -4, 20), (186, 20, 10), (278, 56, 12)]
    rb = np.random.default_rng(13)
    for _ in range(34):   # tufos menores na periferia: borda irregular, tamanhos variados
        cx_, cy_, r = bolhas[rb.integers(0, 10)]
        ang = rb.uniform(0.3, 3.4); rr = r * rb.uniform(0.7, 1.0)
        bolhas.append((int(cx_ + rr * np.cos(ang) * -1), int(cy_ + rr * 0.8 * np.sin(ang)), int(rb.integers(4, 9))))
    campo = np.full((H, W), -9.0)
    for (cx_, cy_, r) in bolhas:
        m = ellipse_mask(cx_ - r, cy_ - r * 0.8, cx_ + r, cy_ + r * 0.8)
        copa |= m
        nx = (xx - cx_) / r; ny = (yy - cy_) / (r * 0.8)
        loc = (nx * LUZ[0] + ny * LUZ[1]) * 0.8 + 0.25 * np.sqrt(np.clip(1 - nx ** 2 - ny ** 2, 0, 1))
        campo = np.where(m, np.maximum(campo, loc + (cy_ < 20) * 0.1 - 0.004 * cy_), campo)
    # recorte irregular da borda da copa (folhas)
    nf = ruido((0.8, 0.8), 11)
    copa &= ~(borda(copa) & (nf > 0.3) & (yy > 2))
    folhagem = copa & (yy < 80)
    campo = campo + 0.22 * ruido((0.9, 0.9), 12)
    shade(I, folhagem, R('folha'), quotas=[0.16, 0.26, 0.28, 0.2, 0.1], wdepth=0.0, extra=campo * 3)
    I[borda(folhagem) & ((xx < 260) | (yy > 50)) & (yy > 4)] = R('folha', 0)
    # copa desenhada de novo por cima dos galhos (galhos somem dentro da folhagem)

    # ---- sombra projetada da árvore e do cavaleiro no chão (luz da direita -> sombra para a esquerda)
    sombra_arv = poly_mask([(230, 150), (264, 150), (210, 158), (172, 158), (160, 154)])
    sombra_cav = ellipse_mask(168, 146, 236, 156)
    sombra = (sombra_arv | sombra_cav) & (yy >= 146)
    for y, x in zip(*np.nonzero(sombra)):
        v0 = I[y, x]
        if v0 in G:
            I[y, x] = G[max(G.index(v0) - 2, 0)]
        elif v0 in R('caminho'):
            I[y, x] = R('caminho', 0)
        elif v0 in R('meio'):
            I[y, x] = G[1]

    # ---- espada fincada no chão, com roseira silvestre enroscada (detalhe narrativo)
    sx = 178
    lamina = np.zeros((H, W), bool); lamina[118:153, sx - 1:sx + 2] = True
    I[lamina] = R('aco', 2); I[118:153, sx + 1] = R('aco', 3); I[118:153, sx - 1] = R('aco', 1)
    I[118:153, sx - 2] = O; I[118:153, sx + 2] = O
    I[116:118, sx - 5:sx + 6] = R('ouro', 1); I[117, sx - 5:sx + 6] = R('ouro', 0)
    I[115, sx - 6:sx + 7] = O; I[118, sx - 6:sx + 7] = O; I[116:118, sx - 6] = O; I[116:118, sx + 6] = O
    I[109:115, sx - 1:sx + 1] = R('couro', 1); I[109:115, sx] = R('couro', 2)
    I[109:115, sx - 2] = O; I[109:115, sx + 1] = O
    I[106:109, sx - 2:sx + 2] = R('ouro', 1); I[108, sx - 2:sx + 2] = R('ouro', 0)
    I[105, sx - 2:sx + 2] = O; I[106:109, sx - 3] = O; I[106:109, sx + 2] = O
    # roseira: caule em zigue-zague subindo a lâmina, folhas, rosas na guarda e no meio
    caule = [(152, 176), (149, 180), (146, 176), (143, 180), (140, 176), (137, 180), (134, 176), (131, 180),
             (128, 176), (125, 180), (122, 176), (119, 179)]
    for (y0, x0), (y1, x1) in zip(caule[:-1], caule[1:]):
        for j in range(4):
            y = y0 + (y1 - y0) * j // 3; x = x0 + (x1 - x0) * j // 3
            I[y, x] = R('grama', 1)
    for (y, x) in [(148, 181), (141, 175), (135, 181), (127, 175), (121, 180)]:
        I[y, x] = R('grama', 3); I[y, x + (1 if x > sx else -1)] = R('grama', 2)
    for (y, x, big) in [(114, 173, 1), (115, 182, 1), (132, 176, 0), (142, 180, 0)]:
        I[y, x] = R('flor', 0); I[y, x + 1] = R('flor', 0)
        I[y + 1, x] = R('pano', 1); I[y + 1, x + 1] = R('flor', 0)
        if big:
            I[y - 1, x] = R('flor', 5); I[y - 1, x + 1] = R('flor', 0); I[y, x - 1] = R('pano', 1)
    I[114, 183] = R('flor', 1)  # miolo aberto

    # ---- CAVALEIRO (sentado, costas no tronco, virado para a ESQUERDA, olhando o castelo)
    K = np.zeros((H, W), int) - 1   # camada própria para contorno e sombra
    partes = []
    def parte(mask, ramp, quotas=None, wdepth=0.35, extra=None):
        partes.append((mask, ramp, quotas, wdepth, extra))
    aco = R('aco')
    # perna estendida (atrás): coxa + canela + bota apontando para cima
    perna_tras = line_mask([(226, 146), (206, 147), (190, 148)], 6)
    bota_tras = poly_mask([(184, 141), (190, 142), (192, 150), (184, 150)])
    parte(perna_tras, aco[:4], quotas=[0.2, 0.35, 0.3, 0.15])
    parte(bota_tras, aco[:3])
    # quadril / assento
    quadril = ellipse_mask(218, 134, 236, 149)
    parte(quadril, aco[:4], quotas=[0.25, 0.35, 0.28, 0.12])
    # perna dobrada (frente): coxa sobe ao joelho, canela desce
    coxa = line_mask([(226, 140), (212, 126)], 7)
    canela = line_mask([(211, 126), (205, 146)], 6)
    joelheira = ellipse_mask(207, 121, 215, 129)
    bota = poly_mask([(198, 143), (208, 142), (209, 150), (197, 150), (196, 147)])
    parte(coxa, aco, quotas=[0.14, 0.26, 0.34, 0.2, 0.06])
    parte(canela, aco[:4], quotas=[0.2, 0.32, 0.32, 0.16])
    parte(joelheira, aco, quotas=[0.15, 0.25, 0.3, 0.2, 0.1])
    parte(bota, aco[:4])
    # tronco (peitoral), inclinado para trás contra a árvore
    peito = poly_mask([(222, 114), (234, 113), (238, 122), (237, 138), (221, 138), (219, 124)])
    parte(peito, aco, quotas=[0.12, 0.24, 0.34, 0.22, 0.08])
    # tabardo vermelho cobrindo a frente do peito e o colo
    tabardo = poly_mask([(221, 118), (229, 117), (231, 138), (224, 143), (217, 141), (219, 127)])
    parte(tabardo, R('pano'), quotas=[0.18, 0.32, 0.34, 0.16])
    cinto = np.zeros((H, W), bool); cinto[135:137, 218:237] = True
    parte(cinto & (peito | tabardo | quadril), R('couro')[:2])
    # braço: ombreira, braço, antebraço apoiado no joelho, manopla pendendo
    ombreira = ellipse_mask(224, 112, 236, 121)
    braco = line_mask([(229, 120), (225, 129)], 5)
    antebraco = line_mask([(225, 129), (213, 125)], 5)
    manopla = ellipse_mask(207, 124, 213, 130)
    parte(braco, aco[:4]); parte(antebraco, aco[:4]); parte(manopla, aco[:3])
    parte(ombreira, aco, quotas=[0.12, 0.22, 0.32, 0.24, 0.1])
    # elmo (9 px = 1 cabeça), visor fechado, crista vermelha
    elmo = poly_mask([(224, 104), (229, 102), (233, 104), (234, 110), (232, 114), (224, 114), (222, 110)])
    parte(elmo, aco, quotas=[0.12, 0.24, 0.34, 0.22, 0.08])
    gorjal = np.zeros((H, W), bool); gorjal[113:116, 225:233] = True
    parte(gorjal & ~elmo, aco[:3])
    crista = line_mask([(228, 102), (231, 99), (234, 99)], 2)
    parte(crista, R('pano')[1:3])

    corpo = np.zeros((H, W), bool)
    for (m, ramp, q, wd, ex) in partes:
        shade(K, m, ramp, quotas=q, wdepth=wd, extra=ex)
        corpo |= m
    # contato com o tronco: oclusão no lado das costas (direita escura junto à casca)
    # contornos internos entre peças de aço sobrepostas
    for (m, ramp, q, wd, ex) in partes:
        if ramp[0] == aco[0]:
            b = borda(m) & corpo
            ext = b & ~binary_erosion(corpo)
            inn = b & ~ext
            # contorno interno só onde a peça cobre outra (lado da sombra/baixo)
            K[inn & ((xx < 226) | (yy > 128))] = aco[0]
    # visor: fenda escura e respiros
    K[108, 223:229] = O; K[109, 223] = O
    for x in (225, 227):
        K[111, x] = aco[1]
    # brilho especular pontual no elmo e na joelheira (luz da direita)
    K[105, 231] = aco[4]; K[123, 213] = aco[4]; K[116, 233] = aco[4]
    # cruz/brasão no tabardo: faixa dourada
    K[124:131, 224] = R('ouro', 1); K[126, 222:227] = R('ouro', 1)
    # contorno seletivo: borda externa do lado da luz usa o tom mais escuro da própria rampa; sombra/baixo = contorno
    ext = corpo & ~binary_erosion(corpo)
    gy, gx = np.gradient(distance_transform_edt(corpo))
    lado_luz = (-gx * LUZ[0] - gy * LUZ[1]) > 0.35  # normal externa aponta para a luz
    for y, x in zip(*np.nonzero(ext)):
        if lado_luz[y, x] and y < 140:
            v0 = K[y, x]
            K[y, x] = aco[0] if v0 in aco else (R('pano', 0) if v0 in R('pano') else v0)
        else:
            K[y, x] = O
    # luz de recorte: 1 px âmbar no topo direito do elmo e ombreira (separa do tronco escuro)
    K[103, 230:232] = aco[3]; K[113, 233:235] = aco[3]
    # limpeza de doubles: tira da silhueta o pixel de canto em L da borda (a linha fica com degraus limpos)
    for _ in range(2):
        b = corpo & ~binary_erosion(corpo)
        rem = np.zeros_like(corpo)
        for y, x in zip(*np.nonzero(b)):
            for dy, dx in [(-1, -1), (-1, 1), (1, -1), (1, 1)]:
                if b[y + dy, x] and b[y, x + dx] and not corpo[y + dy, x + dx]:
                    rem[y, x] = True; break
        corpo &= ~rem
    I[corpo] = K[corpo]
    # oclusão de contato: costas no tronco e corpo na grama
    contato = binary_dilation(corpo, iterations=1) & ~corpo
    I[contato & arv] = R('casca', 0)
    I[contato & (yy >= 147) & ~arv] = O

    # ---- flores do primeiro plano (multicoloridas, tamanhos variados, sem padrão regular)
    F = R('flor')
    pesos = np.array([0.24, 0.24, 0.16, 0.14, 0.12, 0.10])
    ocupado = corpo | arv | lamina
    pontos = []
    tent = 0
    while len(pontos) < 230 and tent < 20000:
        tent += 1
        y = int(rng.integers(144, H)); x = int(rng.integers(0, W))
        prox = (y - 140) / 40.0
        dmin = 3 + 4 * prox
        if ocupado[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3].any():
            continue
        if sombra[y, x] and rng.random() < 0.7:
            continue
        if any((y - py) ** 2 + (x - px) ** 2 < dmin ** 2 for py, px in pontos):
            continue
        # aglomerados: mais flores à esquerda e embaixo (campo aberto), menos sob a árvore
        if rng.random() > (0.45 + 0.5 * prox) * (1.0 - 0.5 * (x > 230)):
            continue
        pontos.append((y, x))
    for (y, x) in pontos:
        prox = (y - 140) / 40.0
        c = F[rng.choice(6, p=pesos)]
        miolo = F[1] if c != F[1] else F[4]
        if prox < 0.35:                    # longe: 1–2 px
            I[y, x] = c
            if rng.random() < 0.5 and x + 1 < W: I[y, x + 1] = c
        elif prox < 0.7:                   # médio: cruz de 5 px
            for dy, dx in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]:
                if 0 <= y + dy < H and 0 <= x + dx < W: I[y + dy, x + dx] = c
            I[y, x] = miolo
            if y + 2 < H: I[y + 2, x] = G[1]
        else:                              # perto: flor de 3x3 com pétalas, miolo e haste
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if abs(dy) + abs(dx) < 2 or rng.random() < 0.5:
                        if 0 <= y + dy < H and 0 <= x + dx < W: I[y + dy, x + dx] = c
            for dy, dx in [(-2, 0), (0, -2), (0, 2)]:
                if rng.random() < 0.6 and 0 <= y + dy < H and 0 <= x + dx < W: I[y + dy, x + dx] = c
            I[y, x] = miolo
            for j in range(2, 5):
                if y + j < H: I[y + j, x] = G[1]
            if y + 3 < H and x + 1 < W: I[y + 3, x + 1] = G[3]
    # pétalas no vento: algumas pétalas soltas indo para a esquerda, em direção ao castelo (do campo para o céu)
    for (y, x, c) in [(126, 160, F[5]), (120, 148, F[0]), (113, 138, F[1]), (122, 132, F[5]), (108, 126, F[2])]:
        I[y, x] = c; I[y, x - 1] = c

    # limpeza de chuvisco: pixel isolado de céu, campo distante ou prado do meio vira a cor dominante dos vizinhos
    plano = set(R('ceu')) | set(R('distante')) | set(R('meio')) | set(R('colina'))
    for _ in range(2):
        for y in range(1, H - 1):
            for x in range(1, W - 1):
                v0 = I[y, x]
                if v0 not in plano:
                    continue
                viz = I[y - 1:y + 2, x - 1:x + 2].ravel()
                if (viz == v0).sum() == 1:
                    vals, cts = np.unique(np.delete(viz, 4), return_counts=True)
                    I[y, x] = vals[np.argmax(cts)]

    cena.mascaras = {'cavaleiro': corpo, 'arvore': arv, 'sombra': sombra, 'espada': lamina}
    return I

def salvar(I):
    rgb = CORES_NP[I]
    Image.fromarray(rgb, 'RGB').save(os.path.join(AQUI, 'cena.png'))
    Image.fromarray(rgb, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(AQUI, 'cena_x4.png'))
    # painel: cor / silhueta preta do ponto focal / escala de cinza
    L = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.uint8)
    cinza = np.stack([L] * 3, -1)
    sil = np.full_like(rgb, 230)
    Image.fromarray(np.concatenate([rgb, cinza], 1), 'RGB').resize((W * 4, H * 2), Image.NEAREST).save(
        os.path.join(AQUI, 'painel.png'))
    return rgb

if __name__ == '__main__':
    miniaturas()
    I = cena()
    salvar(I)
    print('cores na paleta:', len(CORES), '| usadas:', len(np.unique(I)))
