"""Cena: cavaleiro sentado escorado numa arvore, campo florido esmeralda, caminho ate a vila, castelo no topo da colina.
Roteiro escolhido: Variante 4 (roteiro.py --seed 207): diagonal forte, nivel do olhar, contraluz de entardecer,
paleta complementar laranja x azul, personagem grande, virado para a esquerda; detalhe: o elmo virou ninho.
Saidas: cena.png (320x180, opaca, so cores da paleta), cena_x4.png, ossos.png (overlay dos ossos), ossos.json.
"""
import json
import math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

W, H = 320, 180
rng = np.random.default_rng(207)


def hx(s):
    s = s.lstrip('#'); return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


# ---------------------------------------------------------------- paleta mestre (todas as cores da cena)
P = {
    # ceu (azul profundo -> violeta -> rosa -> laranja -> ouro) + sol
    'S0': '#1d2b5c', 'S1': '#2f4a86', 'S2': '#5a5f9e', 'S3': '#9a6c9c', 'S4': '#e07f6a', 'S5': '#f4a55a',
    'S6': '#ffd88a', 'SUN': '#fff2c4',
    # cordilheira distante e colina (frias, em contraluz)
    'R0': '#7f7896', 'R1': '#958398', 'H0': '#4a4a6a', 'H1': '#5a5a78', 'H2': '#78728f',
    # castelo
    'C0': '#424264', 'C1': '#505072', 'C2': '#66628a',
    # vila
    'W0': '#6e6a84', 'W1': '#857e98', 'F0r': '#5e4a62', 'F1r': '#74566a',
    # gramas: perto (esmeralda), meio (nevoa), longe
    'E0': '#0b3a2e', 'E1': '#105c3f', 'E2': '#178a55', 'E3': '#2fb36b', 'E4': '#7fd77a', 'E5': '#d9e98a',
    'M0': '#2a5a55', 'M1': '#3f7a68', 'M2': '#5f9a7c', 'G0': '#6f8f8a', 'G1': '#8aa39a',
    # caminho
    'P0': '#5a3e3a', 'P1': '#8a6248', 'P2': '#c08a5a', 'P3': '#a38a8a',
    # arvore
    'B0': '#24192a', 'B1': '#3a2830', 'B2': '#5a3a35', 'B3': '#c8784a', 'L1': '#1a4038', 'L3': '#a8c860',
    # aco
    'K0': '#141a33', 'K1': '#26304f', 'K2': '#3d4a6e', 'K3': '#5d6c91', 'K4': '#8e9cbc', 'K5': '#dfe6f2',
    # tabardo, pele
    'T0': '#7a1a2a', 'T1': '#c63640', 'T2': '#e8524a', 'Sk0': '#6a3a3a', 'Sk1': '#a05a48', 'Sk2': '#d88a64',
    # flores
    'FR': '#e0303a', 'FY': '#ffd23a', 'FP': '#f27ab8', 'FW': '#f4efe0', 'FV': '#9a5ad8', 'FB': '#4aa0e8',
}
P = {k: hx(v) for k, v in P.items()}
NOMES = list(P)
IDX = {k: i for i, k in enumerate(NOMES)}
LUT = np.array([P[k] for k in NOMES], np.uint8)

img = np.full((H, W), IDX['S0'], np.int16)   # imagem indexada
zbuf = {}                                     # mascaras por objeto (para checks)


def put(mask, nome_ou_arr):
    if isinstance(nome_ou_arr, str):
        img[mask] = IDX[nome_ou_arr]
    else:
        img[mask] = nome_ou_arr[mask]


def bayer(n=4):
    b = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16.0
    return np.tile(b, (H // 4 + 1, W // 4 + 1))[:H, :W]


BY = bayer()
YY, XX = np.mgrid[0:H, 0:W]


def ramp_pick(t, nomes, dither_zone=0.22):
    """t em [0, len-1] continuo -> indice de paleta; dither ordenado so na faixa de transicao entre tons."""
    t = np.clip(t, 0, len(nomes) - 1)
    lo = np.floor(t).astype(int); fr = t - lo
    hi = np.minimum(lo + 1, len(nomes) - 1)
    # fora da zona de transicao: tom mais proximo; dentro: xadrez ordenado
    z = np.abs(fr - 0.5) < dither_zone
    pq = np.round(np.clip((fr - (0.5 - dither_zone)) / (2 * dither_zone), 0, 1) * 2) / 2   # 0, 1/2 (xadrez) ou 1
    escolha_hi = np.where(z, (pq >= 1) | ((pq == 0.5) & (BY < 0.5)), fr >= 0.5)
    ids = np.array([IDX[n] for n in nomes])
    return ids[np.where(escolha_hi, hi, lo)]


def poly_mask(pts):
    m = Image.new('L', (W, H), 0); ImageDraw.Draw(m).polygon([tuple(p) for p in pts], fill=1)
    return np.array(m, bool)


def ellipse_mask(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1.0


def capsule(p0, p1, r0, r1=None):
    r1 = r0 if r1 is None else r1
    (x0, y0), (x1, y1) = p0, p1
    vx, vy = x1 - x0, y1 - y0; L2 = vx * vx + vy * vy + 1e-9
    t = np.clip(((XX - x0) * vx + (YY - y0) * vy) / L2, 0, 1)
    px, py = x0 + t * vx, y0 + t * vy
    r = r0 + (r1 - r0) * t
    return (XX - px) ** 2 + (YY - py) ** 2 <= r * r


# ---------------------------------------------------------------- geometria da cena
SUN = (50.0, 72.0)
HORIZ = 104          # base da colina / horizonte de terra (nivel do olhar do cavaleiro sentado)
GROUND_K = 155       # chao sob a pelve do cavaleiro


def colina_y(x):
    """perfil da colina: base ~104, crista ~56 em x~118."""
    x = np.asarray(x, float)
    y = 104 - 50 * np.exp(-((x - 118) / 52.0) ** 2) - 6 * np.exp(-((x - 190) / 30.0) ** 2)
    return y


# ---------------------------------------------------------------- 1. ceu: gradiente radial a partir do sol
def ceu():
    d = np.hypot((XX - SUN[0]) * 0.75, (YY - SUN[1]) * 1.35)
    vert = YY / HORIZ
    # t alto = perto do sol (ouro); baixo = longe (azul profundo)
    t = 6.0 - d / 26.0 + 1.6 * (vert - 0.6)
    nomes = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6']
    img[:, :] = ramp_pick(t, nomes, 0.2)
    # nuvens longas e finas, sombra violeta e borda inferior acesa
    for (cx, cy, L, th) in [(120, 30, 70, 2), (205, 44, 60, 2), (40, 46, 46, 1), (250, 22, 40, 1), (160, 58, 50, 1), (215, 82, 70, 1), (20, 84, 34, 1), (262, 74, 40, 1)]:
        xs = np.arange(int(cx - L / 2), int(cx + L / 2))
        for i, x in enumerate(xs):
            if not 0 <= x < W:
                continue
            u = i / len(xs); esp = max(1, int(round(th * math.sin(math.pi * u) + 0.4)))
            yb = int(round(cy + 1.5 * math.sin(x / 9.0)))
            dd = math.hypot((x - SUN[0]) * 0.75, (yb - SUN[1]) * 1.35)
            corpo = 'S2' if dd > 110 else 'S3'
            borda = 'S4' if dd > 70 else 'S5'
            for k in range(esp):
                img[yb - k, x] = IDX[corpo]
            img[yb + 1, x] = IDX[borda]
    # sol
    m = ellipse_mask(SUN[0], SUN[1], 6.5, 6.5)
    img[m] = IDX['SUN']
    halo = ellipse_mask(SUN[0], SUN[1], 8.5, 8.5) & ~m
    img[halo] = IDX['S6']


# ---------------------------------------------------------------- 2. cordilheira distante (2 tons, sem textura)
def cordilheira():
    xs = np.arange(W)
    yr = 96 - 5 * np.sin(xs / 23.0) - 3 * np.sin(xs / 9.0 + 1) - 4 * np.exp(-((xs - 250) / 40.0) ** 2)
    m = YY >= yr[None, :]
    lado_luz = np.zeros_like(m)
    lado_luz[:, :-1] = m[:, :-1] & ~m[:, 1:]          # nao usado diretamente
    put(m, 'R1')
    # lado de sombra (encostas voltadas para o observador): R0 na metade inferior
    put(m & (YY >= yr[None, :] + 3), 'R0')


# ---------------------------------------------------------------- 3. colina, campos, estrada ate o castelo
def colina():
    xs = np.arange(W)
    yc = colina_y(xs)
    m = (YY >= yc[None, :]) & (XX >= 0)
    zbuf['colina'] = m.copy()
    # contraluz: face visivel na sombra (H1), encosta esquerda recebendo luz rasante (H2), base escura (H0)
    rel = (YY - yc[None, :]) / np.maximum(HORIZ + 4 - yc[None, :], 1)
    t = 1.3 - 0.9 * rel + 0.9 * np.clip((96 - XX) / 60.0, 0, 1) * (rel < 0.8)
    put(m, ramp_pick(t, ['H0', 'H1', 'H2'], 0.18))
    # campos em retalhos na encosta (massas de 1-2 tons, sem textura): faixas por altura relativa x divisas inclinadas
    u = np.clip(rel, 0, 1)
    faixa = np.digitize(u, [0.22, 0.42, 0.62, 0.8])
    col = np.floor(np.arctan2(XX - 118.0, YY - 20.0) * 9 + 0.5 * faixa).astype(int)
    h = (faixa * 7 + col * 13) % 10
    campo = m & (u > 0.16) & (u < 0.95)
    put(campo & (h < 3), 'H2')
    put(campo & ((h == 7) | (h == 5)), 'H0')
    # campos na encosta: divisas em linhas finas (H0) e faixas alternadas (1 tom acima)
    for k, (a, b) in enumerate([(88, 0.45), (150, 0.35)]):
        for x in range(W):
            y = int(yc[x] + (HORIZ - yc[x]) * b)
            if abs(x - a) < 34 and m[y, x] and y < HORIZ - 1:
                img[y, x] = IDX['H0']
    # bosques na encosta (massas de 1-2 tons)
    for (cx, cy, r) in [(78, 92, 4), (150, 86, 3), (98, 97, 3)]:
        mm = ellipse_mask(cx, cy, r + 1, r * 0.7) & m
        put(mm, 'H0')
        put(mm & (XX < cx - r * 0.3) & (YY < cy), 'H1')
    # borda acesa na crista (rim) do lado do sol
    borda = m & ~np.roll(m, 1, axis=0)
    put(borda & (XX < 118), 'R1')
    # estrada em zigue-zague da vila ate o portao do castelo (continuidade do caminho)
    pts = [(178, 103), (150, 95), (165, 86), (134, 77), (148, 68), (128, 62)]
    for (a, b) in zip(pts[:-1], pts[1:]):
        n = int(max(abs(b[0] - a[0]), abs(b[1] - a[1]))) + 1
        for i in range(n):
            x = int(round(a[0] + (b[0] - a[0]) * i / n)); y = int(round(a[1] + (b[1] - a[1]) * i / n))
            if m[y, x]:
                img[y, x] = IDX['P3']


# ---------------------------------------------------------------- 4. castelo fortificado no topo (3 tons, sem contorno)
def castelo():
    base_y = int(colina_y(118)) + 3   # ~ 57
    cm = np.zeros((H, W), bool)

    def rect(x0, y0, x1, y1):
        cm[y0:y1, x0:x1] = True

    def ameias(x0, x1, y):
        for x in range(x0, x1, 2):
            cm[y - 1, x] = True

    # muralha externa descendo a encosta
    for x in range(92, 147):
        y = int(colina_y(x)) + 6
        cm[y - 3:y + 1, x] = True
        if x % 2 == 0:
            cm[y - 4, x] = True
    for tx in (92, 104, 133, 146):
        y = int(colina_y(tx)) + 6
        rect(tx - 2, y - 7, tx + 2, y + 1); ameias(tx - 2, tx + 2, y - 7)
    # muralha interna
    rect(96, base_y - 10, 142, base_y + 2); ameias(96, 142, base_y - 10)
    # torres
    rect(93, base_y - 18, 100, base_y + 2); ameias(93, 100, base_y - 18)
    rect(138, base_y - 17, 145, base_y + 2); ameias(138, 145, base_y - 17)
    rect(118, base_y - 15, 125, base_y)     # portao
    # torre de menagem
    rect(106, base_y - 31, 120, base_y - 8); ameias(106, 120, base_y - 31)
    rect(110, base_y - 36, 115, base_y - 30)
    cm[base_y - 41:base_y - 36, 112] = True    # mastro
    cm[base_y - 41, 113:116] = True; cm[base_y - 40, 113:115] = True   # bandeira
    zbuf['castelo'] = cm.copy()
    put(cm, 'C1')
    # lado de sombra (direita de cada bloco, longe do sol) e base
    sh = cm & ~np.roll(cm, -2, axis=1)
    put(cm & ((XX > 112) | sh) & (YY > base_y - 34), 'C0')
    # lado de luz: coluna esquerda de cada bloco recebe a luz rasante
    luz = cm & ~np.roll(cm, 1, axis=1)
    put(luz, 'C2')
    put(luz & (YY < base_y - 20), 'S4')
    put(cm & (YY == base_y - 41) & (XX > 112), 'S4')   # bandeira contra o sol
    put(cm & (YY == base_y - 40) & (XX > 112), 'T2')
    # janelas acesas (pontuais)
    for (x, y) in [(112, base_y - 22), (112, base_y - 14), (96, base_y - 10), (141, base_y - 9)]:
        img[y, x] = IDX['S6']


# ---------------------------------------------------------------- 5. vila no pe da colina
def vila():
    casas = [(150, 101, 7, 5, 4), (159, 103, 6, 4, 3), (167, 100, 8, 5, 4), (177, 103, 6, 4, 3), (185, 101, 7, 5, 4),
             (194, 104, 6, 4, 3), (203, 102, 7, 4, 3), (142, 104, 6, 4, 3), (212, 104, 5, 3, 3)]
    vm = np.zeros((H, W), bool)
    for (x, yb, w, hw, hr) in casas:
        wall = np.zeros((H, W), bool); wall[yb - hw:yb, x:x + w] = True
        roof = poly_mask([(x - 1, yb - hw), (x + w, yb - hw), (x + w // 2 - 0.5, yb - hw - hr)])
        put(wall, 'W0')
        put(wall & (XX == x), 'W1')                       # quina voltada para o sol
        put(roof, 'F0r')
        put(roof & (XX < x + w // 2), 'F1r')
        if (x // 7) % 2 == 0:
            img[yb - 2, x + w // 2] = IDX['S6']            # janela acesa (algumas)
        vm |= wall | roof
    # igreja com torre e flecha
    t = np.zeros((H, W), bool); t[89:103, 172:176] = True
    sp = poly_mask([(171.5, 89), (176, 89), (174, 82)])
    put(t, 'W0'); put(t & (XX == 172), 'W1'); put(sp, 'F0r'); put(sp & (XX < 174), 'F1r')
    img[93, 174] = IDX['S6']
    vm |= t | sp
    zbuf['vila'] = vm
    # sombra de contato na base das casas
    for x in range(140, 218):
        if vm[104, x] or vm[103, x]:
            img[105, x] = IDX['M0']


# ---------------------------------------------------------------- 6. prado do meio e da frente com nevoa continua
def prado():
    yy = YY.astype(float)
    m = YY >= HORIZ + 1
    zbuf['chao'] = m
    # fog continuo: 0 perto (y=180) -> 2 no horizonte; mistura cresce de forma continua com a distancia
    fog = 2.0 * np.clip((180 - yy) / (180 - HORIZ), 0, 1) ** 1.25
    # valor base: ondulacao suave de baixa frequencia + campos com divisas no meio
    ruido = ndi.gaussian_filter(rng.normal(0, 1, (H, W)), 6) * 6
    # luz rasante em contraluz: grama mais proxima da luz (longe, a esquerda) mais clara
    glow = np.clip((170 - XX) / 170, 0, 1) * np.clip((fog - 0.4) / 0.9, 0, 1)
    val = 1.0 + ruido * 0.25 + 0.2 * glow
    # tufos com celula decrescente: 3 px perto, 2 no meio, 1 adiante, liso no horizonte
    tufos = np.zeros((H, W))
    n_t = 5200
    xs = rng.integers(0, W, n_t); ys = rng.integers(HORIZ + 1, H, n_t)
    for x, y in zip(xs, ys):
        f = fog[y, x]
        if f > 1.9:
            continue
        cel = 3 if f < 0.55 else (2 if f < 1.35 else 1)
        if cel == 1 and rng.random() < 0.5:
            continue
        amp = 1.0 if cel > 1 else 0.7
        for k in range(cel):        # lamina vertical: topo claro, base escura
            yk = y - k
            if yk <= HORIZ:
                break
            tufos[yk, x] += amp * (0.9 if k == cel - 1 else 0.35)
            if cel == 3 and k == 0:
                tufos[y + 1 if y + 1 < H else y, x] -= 0.8
        if cel >= 2:
            tufos[min(y + 1, H - 1), x] -= 0.6
    val = val + tufos
    # nivel: 0 escuro, 1 base, 2 claro, 3 ponta acesa (so perto)
    lvl = np.clip(np.round(val), 0, 3).astype(int)
    perto = np.array([IDX[k] for k in ['E1', 'E2', 'E3', 'E4']])
    meio = np.array([IDX[k] for k in ['M0', 'M1', 'M2', 'M2']])
    longe = np.array([IDX[k] for k in ['G0', 'G0', 'G1', 'G1']])
    # transicao continua entre os 3 conjuntos com dither so na faixa de passagem
    z1 = np.abs(fog - 0.85) < 0.16; z2 = np.abs(fog - 1.6) < 0.12
    q1 = np.round(np.clip((fog - 0.69) / 0.32, 0, 1) * 2) / 2; q2 = np.round(np.clip((fog - 1.48) / 0.24, 0, 1) * 2) / 2
    usa_meio = (fog >= 0.85) & ~z1 | (z1 & ((q1 >= 1) | ((q1 == 0.5) & (BY < 0.5))))
    usa_longe = (fog >= 1.6) & ~z2 | (z2 & ((q2 >= 1) | ((q2 == 0.5) & (BY < 0.5))))
    cor = np.where(usa_longe, longe[lvl], np.where(usa_meio, meio[lvl], perto[lvl]))
    img[m] = cor[m]
    return fog


# ---------------------------------------------------------------- 7. caminho em diagonal (da esquerda ate a vila)
def caminho(fog):
    # linha central: entra pela lateral esquerda (y~150) e estreita ate a vila (178,104)
    t = np.linspace(0, 1, 400)
    cx = 0 + 178 * t ** 0.9 + 18 * np.sin(t * math.pi) * (1 - t)
    cy = 152 - 48 * (1 - (1 - t) ** 1.6)
    larg = 15 * (1 - t) ** 1.3 + 1.2
    m = np.zeros((H, W), bool)
    for x, y, w in zip(cx, cy, larg):
        m |= ((XX - x) ** 2 / (w * w) + (YY - y) ** 2 / ((w * 0.33 + 0.6) ** 2)) <= 1
    m &= YY > HORIZ - 1
    zbuf['caminho'] = m
    f = fog
    # perto: P0/P1/P2 com marcas de roda; longe: P3 (nevoa)
    base = np.where(f > 1.45, IDX['P3'], IDX['P1'])
    put(m, base)
    borda_sup = m & ~np.roll(m, 1, axis=0)
    borda_inf = m & ~np.roll(m, -1, axis=0)
    put(borda_inf & (f <= 1.45), 'P0')
    put(borda_sup & (f <= 1.0), 'P2')                      # rebarba acesa pela luz rasante
    # sulcos de roda (2 linhas) so na parte perto
    for off in (-0.35, 0.35):
        for x, y, w in zip(cx, cy, larg):
            if w > 7 and (int(x) // 3) % 3 == 0:
                yy = int(round(y + off * (w * 0.33))); xx = int(round(x))
                if 0 <= xx < W and m[yy, xx]:
                    img[yy, xx] = IDX['P0']
    # mato invadindo as bordas do caminho
    for x in range(0, 180):
        col = np.where(m[:, x])[0]
        if len(col) and rng.random() < 0.35 and f[col[0], x] < 1.3:
            img[col[0], x] = IDX['E2'] if f[col[0], x] < 0.85 else IDX['M1']
    return cx, cy, larg


# ---------------------------------------------------------------- 8. sebes e fileira de arvorezinhas que diminui (continuidade)
def sebes(fog, trilha):
    # arbustos ao longo da borda de cima do caminho, cada vez menores ate a vila (continuidade entre planos)
    cx, cy, larg = trilha
    for t in [0.06, 0.17, 0.28, 0.39, 0.5, 0.6, 0.69, 0.77, 0.84, 0.9]:
        k = int(t * (len(cx) - 1))
        r = int(round(6 * (1 - t) ** 1.3)) + 1
        x = int(round(cx[k] + 2)); y = int(round(cy[k] - (larg[k] * 0.33 + 0.6) - r * 0.6))
        f = fog[min(y + r, H - 1), x]
        esc, med, cla = ('E0', 'E1', 'E2') if f < 0.85 else (('M0', 'M0', 'M1') if f < 1.4 else ('M0', 'M0', 'G0'))
        mm = ellipse_mask(x, y, r + 0.5, r * 0.75 + 0.5) & (YY > HORIZ)
        # sombra projetada para frente/direita (contraluz), no tom escuro do chao daquela distancia
        sh = ellipse_mask(x + r * 0.5, y + r * 0.75 + 0.8, r + 0.5, max(0.6, r * 0.3)) & ~mm & (YY > HORIZ)
        put(sh, 'E1' if f < 0.85 else 'M0')
        put(mm, med)
        put(mm & ((XX > x + r * 0.2) | (YY > y + r * 0.35)), esc)
        put(mm & (XX < x - r * 0.2) & (YY < y), cla)
        if r >= 3:
            put(mm & ~np.roll(mm, 1, axis=1) & (YY < y + 1), 'L3' if f < 0.85 else 'M2')   # rim do lado do sol
        if r >= 4:   # aglomerados internos (3 tons)
            for _ in range(r):
                xx = int(x + rng.integers(-r + 1, r)); yy = int(y + rng.integers(-r // 2, r // 2 + 1))
                if mm[yy, xx]:
                    img[yy, xx] = IDX[cla if xx < x else esc]
    # sebes entre campos do meio (linhas de arbusto em perspectiva)
    for (y0, x0, x1, esp) in [(116, 190, 262, 2), (110, 200, 250, 1), (124, 120, 214, 2), (108, 120, 146, 1)]:
        for x in range(x0, x1):
            yy = int(y0 + 2 * math.sin(x / 13.0))
            f = fog[yy, x]
            c = 'M0' if f > 0.85 else 'E1'
            for k in range(esp):
                img[yy - k, x] = IDX[c]
            if esp > 1 and x % 3 == 0:
                img[yy - esp, x] = IDX['M1' if f > 0.85 else 'E2']
    # arvores isoladas no meio-campo (copas pequenas)
    for (x, y, r) in [(232, 106, 3), (246, 110, 4), (130, 104, 2), (214, 107, 2)]:
        mm = ellipse_mask(x, y - r, r, r * 1.1)
        put((XX == x) & (YY >= y - 1) & (YY <= y + 1), 'B1')
        put(mm, 'M0'); put(mm & (XX < x) & (YY < y - r), 'M1')
        put((YY == y + 1) & (XX > x) & (XX <= x + r + 1), 'M0')


# ---------------------------------------------------------------- 9. arvore (tronco a direita, copa entrando pelo canto)
def arvore():
    # tronco levemente inclinado, alargando nas raizes
    tm = np.zeros((H, W), bool)
    for y in range(14, 158):
        u = (y - 14) / 144
        cxy = 283 + 4 * (1 - u)
        w = 11 + 2 * u + 9 * max(0, (u - 0.82) / 0.18) ** 2
        tm[y, int(cxy - w):int(cxy + w * 0.9)] = True
    # raizes
    for (a, b) in [((262, 156), (252, 158)), ((300, 152), (312, 158)), ((292, 156), (298, 160))]:
        tm |= capsule(a, b, 2.0, 1.0)
    # galhos para a copa
    for (a, b, r) in [((280, 40), (250, 18), 3.0), ((288, 30), (310, 10), 3.0), ((276, 60), (258, 46), 2.0)]:
        tm |= capsule(a, b, r, r * 0.6)
    zbuf['tronco'] = tm.copy()
    # sombreamento: contraluz vindo da esquerda/atras -> face visivel escura, recorte quente na borda esquerda
    D = ndi.distance_transform_edt(tm)
    esq = tm & ~np.roll(tm, 1, axis=1)
    esq2 = tm & ~np.roll(tm, 2, axis=1) & ~esq
    put(tm, 'B1')
    # casca: estrias verticais (textura da peca, celula 1x3, deslocada) no tom distinto seguinte
    estr = np.zeros((H, W), bool)
    for _ in range(70):
        x = int(rng.integers(266, 300)); y = int(rng.integers(20, 150)); L = int(rng.integers(3, 9))
        estr[y:y + L, x] = True
    estr &= tm & (D > 2)
    put(estr, 'B0')
    put(estr & (XX < 274), 'B2')
    put(tm & (XX > 290) & (D > 1), 'B0')                   # massa de sombra lado direito
    put(esq2 & (D <= 2), 'B2')
    put(esq, 'B3')
    # oclusao de contato na base
    put(tm & (YY >= 154), 'B0')
    # copa: aglomerados de 3-5 tons, entrando pelo canto superior direito
    cm = np.zeros((H, W), bool)
    for (cx, cy, rx, ry) in [(300, 4, 30, 16), (262, 10, 22, 12), (240, 4, 16, 9), (312, 26, 14, 12), (280, 22, 18, 10),
                             (228, 16, 8, 6), (252, 26, 10, 6)]:
        cm |= ellipse_mask(cx, cy, rx, ry)
    # borda irregular: aglomerados
    for _ in range(90):
        x = rng.integers(214, 320); y = rng.integers(0, 40)
        if cm[y, x] or rng.random() < 0.1:
            r = rng.integers(2, 5)
            if not cm[min(y + r, H - 1), x] or rng.random() < 0.5:
                cm |= ellipse_mask(x, y, r, r * 0.8)
    cm &= YY < 44
    zbuf['copa'] = cm.copy()
    Dc = ndi.distance_transform_edt(cm)
    # valor: escuro no miolo (contraluz), mais claro perto das bordas voltadas ao sol (esquerda e baixo), aglomerados
    clump = ndi.gaussian_filter(rng.normal(0, 1, (H, W)), 1.6) * 3
    gx = ndi.sobel(ndi.gaussian_filter(cm.astype(float), 2), axis=1)
    gy = ndi.sobel(ndi.gaussian_filter(cm.astype(float), 2), axis=0)
    face_luz = np.clip(gx * 1.0 + gy * 0.4, 0, None)       # borda esquerda/baixo (gradiente positivo para dentro)
    v = 0.6 + clump * 0.6 + face_luz * 3.0 - np.clip(Dc / 10, 0, 0.8)
    lvl = np.clip(np.round(v), 0, 3).astype(int)
    tons = np.array([IDX[k] for k in ['E0', 'L1', 'E1', 'L3']])
    img[cm] = tons[lvl][cm]
    # recorte de luz fino na borda inferior/esquerda
    rim = cm & (~np.roll(cm, 1, axis=1) | ~np.roll(cm, -1, axis=0)) & (face_luz > 0.05)
    put(rim, 'L3')
    # buracos de ceu na copa (onde a luz atravessa)
    for (x, y) in [(270, 6), (305, 30)]:
        put(ellipse_mask(x, y, 1.5, 1.0) & cm, 'S2')
    # galhos por cima da copa
    for (a, b, r) in [((280, 40), (250, 18), 1.6), ((288, 30), (310, 10), 1.6)]:
        put(capsule(a, b, r, r * 0.6) & (YY > 22), 'B0')


# ---------------------------------------------------------------- 10. cavaleiro (ossos -> pecas -> sombreamento por peca)
HEAD = 13
B = {}   # ossos


def ossos():
    P0 = np.array([250.0, 152.0])           # pelve (base)
    spine_ang = math.radians(12)            # inclinado para tras, contra o tronco
    N = P0 + 2.67 * HEAD * np.array([math.sin(spine_ang), -math.cos(spine_ang)])
    B['pelve'] = P0; B['fossa'] = N
    B['cabeca'] = N + np.array([-2.5, -0.95 * HEAD + 2])   # centro da cabeca (inclinada para frente/esquerda)
    B['ombro_p'] = N + np.array([-7.0, 4.0]); B['ombro_l'] = N + np.array([6.5, 2.5])
    # perna proxima: joelho erguido
    a = math.radians(48)
    B['quadril_p'] = P0 + np.array([-1.0, 0])
    B['joelho_p'] = B['quadril_p'] + 2 * HEAD * np.array([-math.cos(a), -math.sin(a)])
    sa = math.radians(48 + 75)
    B['tornozelo_p'] = B['joelho_p'] + 22 * np.array([math.cos(sa), math.sin(sa)])
    # perna afastada: estendida para a esquerda, joelho levemente dobrado
    a2 = math.radians(8)
    B['quadril_l'] = P0 + np.array([2.0, 1.0])
    B['joelho_l'] = B['quadril_l'] + 2 * HEAD * np.array([-math.cos(a2), -math.sin(a2)])
    sa2 = math.radians(8 + 155)
    B['tornozelo_l'] = B['joelho_l'] + 22 * np.array([math.cos(sa2), math.sin(sa2)])
    # braco proximo: cotovelo apoiado no joelho, antebraco pendendo
    B['cotovelo_p'] = B['joelho_p'] + np.array([1.0, -3.5])
    ang = math.radians(100)
    B['pulso_p'] = B['cotovelo_p'] + 15 * np.array([math.cos(ang), math.sin(ang)])
    # braco afastado: atras do tronco, mao apoiada no chao junto ao quadril
    B['cotovelo_l'] = B['ombro_l'] + np.array([3.0, 19.2])
    B['pulso_l'] = B['cotovelo_l'] + np.array([-9.0, 11.0])


def sombrear(mask, ramp, R=4.0, L=(-0.85, -0.25, -0.45), fill=(0.0, -0.7, 0.7), k_fill=0.45, base=0.02,
             rim=None, spec=None, bandas=None):
    """Campo continuo por peca (normal de um campo de altura circular sobre a mascara) -> tons da rampa.
    Contraluz: L aponta para tras e para a esquerda (z<0); fill = ceu de cima (frio, fraco)."""
    D = ndi.distance_transform_edt(mask)
    h = R * np.sqrt(np.clip(1 - (1 - np.minimum(D, R) / R) ** 2, 0, 1))
    h = ndi.gaussian_filter(h, 0.7) * mask
    gy, gx = np.gradient(h)
    nz = np.ones_like(h)
    n = np.stack([-gx, -gy, nz], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
    Lv = np.array(L) / np.linalg.norm(L); Fv = np.array(fill) / np.linalg.norm(fill)
    dif = np.clip(n @ Lv, 0, None)
    fl = np.clip(n @ Fv, 0, None)
    v = base + k_fill * fl + 1.1 * dif
    nt = len(ramp)
    cuts = bandas if bandas is not None else ([0.2, 0.42, 0.62] if nt == 4 else np.linspace(0.18, 0.62, nt - 1))
    lvl = np.digitize(v, cuts)
    ids = np.array([IDX[k] for k in ramp])
    out = ids[np.clip(lvl, 0, nt - 1)]
    if rim is not None:     # recorte quente: bordas voltadas para o sol
        out = np.where(dif > 0.42, IDX[rim[0]], out)
        if len(rim) > 1:
            out = np.where(dif > 0.62, IDX[rim[1]], out)
    if spec is not None:
        sx, sy = spec
        out = np.where((XX == sx) & (YY == sy), IDX['K5'], out)
    img[mask] = out[mask]
    return v


def cavaleiro():
    ossos()
    b = {k: tuple(v) for k, v in B.items()}
    pecas = []   # (nome, mascara, rampa, kwargs) em ordem de profundidade (de tras para frente)
    ACO = ['K1', 'K2', 'K3', 'K4']
    # braco afastado (atras)
    pecas.append(('braco_l', capsule(b['ombro_l'], b['cotovelo_l'], 3.2, 2.8), ACO, {'rim': ('S5',)}))
    pecas.append(('antebraco_l', capsule(b['cotovelo_l'], b['pulso_l'], 2.8, 2.4), ACO, {}))
    pecas.append(('mao_l', ellipse_mask(b['pulso_l'][0] - 1.5, b['pulso_l'][1] + 1, 2.6, 2.0), ACO, {}))
    # perna afastada (estendida)
    pecas.append(('coxa_l', capsule(b['quadril_l'], b['joelho_l'], 5.0, 3.8), ACO, {'rim': ('S5',)}))
    pecas.append(('canela_l', capsule(b['joelho_l'], b['tornozelo_l'], 3.4, 2.6), ACO, {'rim': ('S5',)}))
    tl = b['tornozelo_l']
    pecas.append(('pe_l', poly_mask([(tl[0] + 2, tl[1] - 2), (tl[0] + 2, tl[1] + 3), (tl[0] - 6, tl[1] + 2.5),
                                      (tl[0] - 7, tl[1] - 3), (tl[0] - 2, tl[1] - 3)]), ACO, {'rim': ('S5',)}))
    # tronco do corpo (peitoral) - curva da coluna contra a arvore
    N, P0 = b['fossa'], b['pelve']
    torso = poly_mask([(N[0] - 9, N[1] + 1), (N[0] + 8, N[1] - 1), (N[0] + 10, N[1] + 12), (P0[0] + 9, P0[1] - 6),
                       (P0[0] + 7, P0[1] + 2), (P0[0] - 9, P0[1] + 2), (P0[0] - 10, P0[1] - 12), (N[0] - 12, N[1] + 10)])
    pecas.append(('peitoral', torso, ACO, {'rim': ('S5',)}))
    # tabardo vermelho por cima do peitoral (acento saturado no ponto focal)
    tab = poly_mask([(N[0] - 7, N[1] + 4), (N[0] + 5, N[1] + 3), (P0[0] + 6, P0[1] - 4), (P0[0] + 4, P0[1] + 3),
                     (P0[0] - 12, P0[1] + 3), (P0[0] - 9, P0[1] - 10), (N[0] - 10, N[1] + 12)])
    pecas.append(('tabardo', tab, ['T0', 'T1', 'T2'], {'rim': ('S4',), 'bandas': [0.3, 0.55]}))
    pecas.append(('cinto', capsule((P0[0] - 10, P0[1] - 9), (P0[0] + 6, P0[1] - 8), 1.3), ['B1', 'P1'], {'bandas': [0.45]}))
    # pescoco e cabeca
    hc = b['cabeca']
    pecas.append(('pescoco', capsule(N, (hc[0] + 0.5, hc[1] + 4), 2.6), ['Sk0', 'Sk1'], {'bandas': [0.5]}))
    pecas.append(('gorjal', ellipse_mask(N[0] - 0.5, N[1] + 1.5, 6.5, 3.2), ACO, {'rim': ('S5',)}))
    cab = ellipse_mask(hc[0], hc[1], 5.4, 6.6)
    pecas.append(('cabeca', cab, ['Sk0', 'Sk1', 'Sk2'], {'bandas': [0.25, 0.6]}))
    cabelo = cab & ((YY < hc[1] - 2.5) | (XX > hc[0] + 0.5 - 0.3 * (YY - hc[1]))) & ~((XX < hc[0] - 3.5) & (YY > hc[1] - 3))
    pecas.append(('cabelo', cabelo | (ellipse_mask(hc[0] + 1, hc[1] - 4.5, 5.6, 3.0) & ~cab & (YY < hc[1] - 3)),
                  ['B0', 'B2', 'B3'], {'bandas': [0.35, 0.7]}))
    # ombreira proxima, braco proximo (cotovelo no joelho)
    pecas.append(('braco_p', capsule(b['ombro_p'], b['cotovelo_p'], 3.4, 3.0), ACO, {'rim': ('S5',)}))
    # perna proxima (joelho erguido) - na frente do braco? nao: o braco apoia por cima do joelho
    pecas.insert(len(pecas) - 1, ('coxa_p', capsule(b['quadril_p'], b['joelho_p'], 5.2, 4.2), ACO, {'rim': ('S5', 'S6')}))
    pecas.insert(len(pecas) - 1, ('canela_p', capsule(b['joelho_p'], b['tornozelo_p'], 3.8, 2.8), ACO, {'rim': ('S5',)}))
    tp = b['tornozelo_p']
    pecas.insert(len(pecas) - 1, ('pe_p', poly_mask([(tp[0] + 3, tp[1] - 2), (tp[0] + 3, tp[1] + 3), (tp[0] - 7, tp[1] + 3),
                                                     (tp[0] - 7, tp[1] - 1), (tp[0] - 1, tp[1] - 3)]), ACO, {'rim': ('S5',)}))
    pecas.insert(len(pecas) - 1, ('joelheira_p', ellipse_mask(b['joelho_p'][0], b['joelho_p'][1], 3.6, 3.2), ACO,
                                  {'rim': ('S5', 'S6')}))
    pecas.append(('antebraco_p', capsule(b['cotovelo_p'], b['pulso_p'], 3.0, 2.5), ACO, {'rim': ('S5',)}))
    pw = b['pulso_p']
    pecas.append(('manopla_p', ellipse_mask(pw[0] - 0.5, pw[1] + 2.2, 2.6, 2.8), ACO, {'rim': ('S5',)}))
    pecas.append(('cotoveleira_p', ellipse_mask(b['cotovelo_p'][0] + 0.5, b['cotovelo_p'][1], 2.8, 2.6), ACO,
                  {'rim': ('S5', 'S6')}))
    pecas.append(('ombreira_p', ellipse_mask(b['ombro_p'][0] + 1, b['ombro_p'][1] + 1, 6.0, 4.8) & (YY < b['ombro_p'][1] + 5),
                  ACO, {'rim': ('S5', 'S6')}))
    # espada cravada no chao, encostada ao tronco
    lam = (XX >= 276) & (XX <= 277) & (YY >= 118) & (YY <= 158)
    guarda = (YY >= 116) & (YY <= 117) & (XX >= 272) & (XX <= 281)
    punho = (XX >= 276) & (XX <= 277) & (YY >= 109) & (YY <= 115)
    pomo = ellipse_mask(276.5, 108, 1.6, 1.4)
    espada = [('espada_lamina', lam, ['K3', 'K4'], {}), ('espada_guarda', guarda, ['K2', 'K4'], {}),
              ('espada_punho', punho, ['B1', 'P1'], {}), ('espada_pomo', pomo, ['K2', 'K4'], {})]
    uniao = np.zeros((H, W), bool)
    for nome, m, ramp, kw in espada:
        put(m, ramp[0]); put(m & (XX == m.nonzero()[1].min()) if m.any() else m, ramp[-1])
        uniao |= m
    zbuf['espada'] = uniao.copy()
    # oclusao de contato e sombra projetada no chao (antes das pecas)
    corpo = np.zeros((H, W), bool)
    for nome, m, ramp, kw in pecas:
        corpo |= m
    zbuf['cavaleiro'] = corpo.copy()
    # pinta as pecas de tras para frente
    pmask = {}
    for nome, m, ramp, kw in pecas:
        vis = m.copy()
        kw = dict(kw)
        R = 4.0 if nome in ('peitoral', 'tabardo', 'coxa_p', 'coxa_l') else 2.6
        sombrear(vis, ramp, R=R, **kw)
        pmask[nome] = vis
    # contraste entre pecas sobrepostas do mesmo material: contorno interno 1 degrau abaixo na borda da peca da frente
    ordem = [n for n, *_ in pecas]
    for i, n in enumerate(ordem):
        frente = pmask[n]
        tras = np.zeros((H, W), bool)
        for j in range(i):
            tras |= pmask[ordem[j]]
        tras &= ~frente
        viz = ndi.binary_dilation(tras) & frente
        borda = viz & ~ndi.binary_erosion(frente)
        mat = pecas[i][2]
        if mat[0] == 'K1':
            # nao escurecer o recorte de luz
            alvo = borda & ~np.isin(img, [IDX['S5'], IDX['S6']])
            put(alvo, 'K1')
        elif mat[0] == 'T0':
            put(borda, 'T0')
    # visiveis finais (ultima peca pintada por cima vence)
    vis = {}
    acumulado = np.zeros((H, W), bool)
    for n in reversed(ordem):
        vis[n] = pmask[n] & ~acumulado
        acumulado |= pmask[n]
    # lames (detalhe desenhado por peca, recortado pela mascara visivel da peca)
    def lame(nome, p0, p1, frac):
        m = vis[nome]
        x = int(round(p0[0] + (p1[0] - p0[0]) * frac)); y = int(round(p0[1] + (p1[1] - p0[1]) * frac))
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
        for s in range(-6, 7):
            xx = int(round(x + nx * s)); yy = int(round(y + ny * s))
            if 0 <= xx < W and 0 <= yy < H and m[yy, xx] and img[yy, xx] not in (IDX['S5'], IDX['S6']):
                img[yy, xx] = IDX['K1']
    lame('coxa_p', b['quadril_p'], b['joelho_p'], 0.45)
    lame('canela_p', b['joelho_p'], b['tornozelo_p'], 0.55)
    lame('canela_l', b['joelho_l'], b['tornozelo_l'], 0.5)
    lame('antebraco_p', b['cotovelo_p'], b['pulso_p'], 0.5)
    lame('coxa_l', b['quadril_l'], b['joelho_l'], 0.5)
    # brilhos especulares pontuais no metal (lado da luz)
    for nome, (x, y) in [('joelheira_p', (b['joelho_p'][0] - 2, b['joelho_p'][1] - 2)),
                         ('ombreira_p', (b['ombro_p'][0] - 3, b['ombro_p'][1] - 2)),
                         ('cotoveleira_p', (b['cotovelo_p'][0] - 1, b['cotovelo_p'][1] - 1))]:
        x, y = int(round(x)), int(round(y))
        if vis[nome][y, x]:
            img[y, x] = IDX['K5']
    # rosto: olho, sobrancelha, nariz voltado para a esquerda (3/4), olhando a vila/castelo
    hx_, hy_ = int(round(hc[0])), int(round(hc[1]))
    img[hy_, hx_ - 3] = IDX['K0']           # olho (linha dos olhos = metade da cabeca)
    img[hy_ - 1, hx_ - 4] = IDX['B0']; img[hy_ - 1, hx_ - 3] = IDX['B0']   # sobrancelha
    img[hy_ + 2, hx_ - 6] = IDX['Sk1']      # ponta do nariz
    img[hy_ + 2, hx_ - 5] = IDX['Sk0']
    img[hy_ + 4, hx_ - 4] = IDX['Sk0']      # boca
    img[hy_ + 5, hx_ - 2] = IDX['B2']       # barba curta no queixo
    img[hy_ + 5, hx_ - 1] = IDX['B2']
    # brasao no tabardo: pequena cruz dourada desbotada
    cxb, cyb = int(N[0] - 2), int(N[1] + 13)
    for (dx, dy) in [(0, -2), (0, -1), (0, 0), (0, 1), (0, 2), (-1, -1), (1, -1)]:
        if vis['tabardo'][cyb + dy, cxb + dx]:
            img[cyb + dy, cxb + dx] = IDX['S5']
    # contorno seletivo na silhueta do cavaleiro: lado de sombra/baixo -> cor de contorno (K0);
    # lado da luz -> tom mais escuro da rampa do material (K1 no aco), com o recorte quente por dentro
    sil = corpo
    out = sil & ~ndi.binary_erosion(sil)
    gx = ndi.sobel(ndi.gaussian_filter(sil.astype(float), 1.2), axis=1)
    gy = ndi.sobel(ndi.gaussian_filter(sil.astype(float), 1.2), axis=0)
    gn = np.hypot(gx, gy) + 1e-9; ux, uy = gx / gn, gy / gn   # normal para dentro
    lado_luz = (ux > 0.3) & (uy > -0.7)       # borda esquerda/alto-esquerda (dentro aponta +x)
    pele = vis['cabeca'] | vis['pescoco']
    cab_m = vis['cabelo']
    tab_m = vis['tabardo']
    sombra_out = out & ~lado_luz
    put(sombra_out & ~pele & ~cab_m & ~tab_m, 'K0')
    put(sombra_out & (pele | cab_m), 'B0')
    put(sombra_out & tab_m, 'T0')
    luz_out = out & lado_luz
    # pixel de borda no lado da luz fica na rampa escura do material, exceto onde o recorte e o ponto mais quente
    put(luz_out & ~pele & ~cab_m & ~tab_m & ~np.isin(img, [IDX['S6']]), 'K1')
    put(luz_out & tab_m, 'T0')
    put(luz_out & pele, 'Sk0')
    # recorte quente logo por dentro da borda iluminada
    dentro = ndi.binary_erosion(sil) & ndi.binary_dilation(luz_out) & ~ndi.binary_erosion(sil, iterations=2)
    put(dentro & ~pele & ~cab_m & ~tab_m & (ux > 0.4), 'S5')
    put(dentro & ~pele & ~cab_m & ~tab_m & (ux > 0.85) & (YY < 132), 'S6')
    put(dentro & tab_m, 'S4')
    put(dentro & pele, 'Sk2')
    put(dentro & cab_m, 'B3')
    # brilho especular pontual (K5) no metal, por ultimo, no ponto da peca mais voltado ao sol e fora do contorno
    interior = ndi.binary_erosion(sil, iterations=2)
    for nome in ('joelheira_p', 'ombreira_p', 'cotoveleira_p'):
        m = vis[nome] & interior
        ys, xs = np.nonzero(m)
        if len(xs):
            k = int(np.argmin(xs * 1.0 + ys * 0.4))
            img[ys[k], xs[k]] = IDX['K5']
    zbuf['vis'] = vis
    return pecas


# ---------------------------------------------------------------- 11. elmo-ninho (detalhe narrativo)
def elmo_ninho():
    cx, cy = 186, 151
    # elmo de topo emborcado (cupula para baixo, abertura para cima)
    elmo = np.zeros((H, W), bool)
    elmo |= ellipse_mask(cx, cy + 1, 6.0, 4.6) & (YY >= cy - 1)
    elmo[cy - 3:cy, cx - 6:cx + 6] = True
    zbuf['elmo'] = elmo.copy()
    sombrear(elmo, ['K1', 'K2', 'K3', 'K4'], R=3.0, rim=('S5',))
    # viseira (fenda) e respiros
    img[cy, cx - 4:cx + 3] = IDX['K0']
    for x in (cx - 1, cx + 1, cx + 3):
        img[cy + 2, x] = IDX['K1']
    put(elmo & ~ndi.binary_erosion(elmo) & ((XX > cx) | (YY > cy + 2)), 'K0')
    # ninho de gravetos transbordando da abertura
    ninho = ellipse_mask(cx, cy - 4, 6.8, 2.2)
    put(ninho, 'B2')
    put(ninho & (((XX + YY) % 3) == 0), 'B1')
    put(ninho & (((XX - YY) % 4) == 0) & (YY < cy - 4), 'P2')
    for (x, y) in [(cx - 7, cy - 5), (cx + 7, cy - 4), (cx - 6, cy - 6), (cx + 6, cy - 6)]:
        img[y, x] = IDX['B2']
    # ovos azul-claros e passarinho (peito laranja) pousado na borda
    img[cy - 5, cx - 1] = IDX['K4']; img[cy - 5, cx] = IDX['K4']
    bx, by = cx - 5, cy - 7
    passaro = {(-1, -1): 'B2', (0, -1): 'B2', (1, -1): 'B1', (2, -1): 'B1', (-1, 0): 'S5', (0, 0): 'S5', (1, 0): 'B2',
               (2, 0): 'B1', (3, 0): 'B0', (4, 0): 'B0', (-1, 1): 'S4', (0, 1): 'S5', (1, 1): 'B2', (-2, -2): 'B2',
               (-1, -2): 'B2', (-3, -2): 'S6', (0, 2): 'B0'}
    for (dx, dy), c in passaro.items():
        img[by + dy, bx + dx] = IDX[c]
    img[by - 2, bx - 1] = IDX['K0']     # olho
    zbuf['ninho'] = ninho | ellipse_mask(bx, by, 3, 2)
    # uma trepadeira com flor subindo pelo elmo
    for (x, y) in [(cx - 5, cy + 3), (cx - 4, cy + 2), (cx - 4, cy + 1), (cx - 3, cy)]:
        img[y, x] = IDX['E2']
    img[cy - 1, cx - 3] = IDX['FP']


# ---------------------------------------------------------------- 12. sombras projetadas e oclusao de contato
def sombras():
    # luz baixa vindo de tras/esquerda: sombras longas para frente e para a direita (em direcao ao observador)
    dirv = np.array([0.55, 1.0]); dirv /= np.linalg.norm(dirv)
    zbuf['sombra'] = np.zeros((H, W), bool)
    escuro = {IDX['E1']: IDX['E0'], IDX['E2']: IDX['E1'], IDX['E3']: IDX['E1'], IDX['E4']: IDX['E2'], IDX['E5']: IDX['E2'],
              IDX['M1']: IDX['M0'], IDX['M2']: IDX['M0'], IDX['P1']: IDX['P0'], IDX['P2']: IDX['P0']}
    for nome, base_y, alt, larg in [('tronco', 156, 34, 14), ('cavaleiro', 156, 22, 16), ('elmo', 155, 6, 6)]:
        m = zbuf[nome]
        xs = np.where(m.any(0))[0]
        if not len(xs):
            continue
        x0 = int(np.median(np.where(m[min(base_y - 4, H - 1)])[0])) if m[min(base_y - 4, H - 1)].any() else int(xs.mean())
        poly = [(x0 - larg * 0.5, base_y - 1), (x0 + larg * 0.5, base_y - 1),
                (x0 + larg * 0.4 + dirv[0] * alt, base_y + dirv[1] * alt), (x0 - larg * 0.6 + dirv[0] * alt, base_y + dirv[1] * alt * 0.9)]
        sm = poly_mask(poly) & (YY >= base_y - 2) & zbuf['chao']
        sm &= ~zbuf['cavaleiro'] & ~zbuf['tronco'] & ~zbuf['elmo'] & ~zbuf['espada']
        cur = img[sm]
        img[sm] = np.array([escuro.get(int(c), int(c)) for c in cur])
        zbuf['sombra_' + nome] = sm.copy(); zbuf['sombra'] |= sm
    # oclusao de contato: pelve na grama, pes, raizes
    for (x0, x1, y) in [(238, 262, 156), (214, 226, 158), (196, 204, 157), (252, 300, 158), (180, 192, 155)]:
        for x in range(x0, x1):
            for yy in (y, y + 1):
                if yy < H and not zbuf['cavaleiro'][yy, x] and not zbuf['elmo'][yy, x]:
                    img[yy, x] = IDX['E0']


# ---------------------------------------------------------------- 13. primeiro plano: campo florido (por cima do resto)
def flores(fog):
    tipos = ['FR', 'FY', 'FP', 'FW', 'FV', 'FB', 'S5']
    fm = np.zeros((H, W), bool)
    # tufos altos de grama esmeralda que passam na frente dos pes do cavaleiro
    for _ in range(260):
        x = int(rng.integers(0, W)); y = int(rng.integers(150, H))
        hgt = int(rng.integers(3, 7)) if y > 160 else int(rng.integers(2, 4))
        lean = rng.choice([-1, 0, 0, 1])
        livre = ~(zbuf['elmo'] | zbuf['ninho'] | (zbuf['cavaleiro'] & (YY < 156)))
        if not livre[max(y - hgt, 0):y + 1, max(x - 1, 0):x + 2].all():
            continue
        for k in range(hgt):
            xx = x + (lean if k > hgt // 2 else 0); yy = y - k
            if 0 <= xx < W and yy > HORIZ:
                img[yy, xx] = IDX['E3'] if k < hgt - 1 else IDX['E5' if rng.random() < 0.4 else 'E4']
                fm[yy, xx] = True
        if y + 1 < H:
            img[y + 1, x] = IDX['E1']
    # flores: tamanho decresce com a distancia (3 px -> 2 -> 1) e somem no meio-campo
    n = 900
    for _ in range(n):
        y = int(H - 1 - (rng.random() ** 1.7) * (H - 1 - 118))
        x = int(rng.integers(0, W))
        f = fog[y, x]
        if f > 1.2:
            continue
        if zbuf['caminho'][y, x] and f > 0.3:
            continue
        if (zbuf['cavaleiro'][y, x] or zbuf['tronco'][y, x] or zbuf['elmo'][y, x]) and y < 158:
            continue
        c = tipos[int(rng.integers(0, len(tipos)))]
        if f < 0.35:       # flor grande em cruz com miolo
            for dx, dy in [(0, 0), (-1, 0), (1, 0), (0, -1), (0, 1)]:
                xx, yy = x + dx, y + dy
                if 0 <= xx < W and 0 <= yy < H:
                    img[yy, xx] = IDX[c]; fm[yy, xx] = True
            img[y, x] = IDX['FY'] if c != 'FY' else IDX['S5']
            if y + 2 < H:
                img[y + 2, x] = IDX['E1']      # caule
        elif f < 0.7:      # flor media 2x1
            img[y, x] = IDX[c]
            if x + 1 < W:
                img[y, x + 1] = IDX[c]
            if y + 1 < H:
                img[y + 1, x] = IDX['E1']
        else:              # ponto de cor no meio-campo (motivo repetido em tamanho menor)
            if rng.random() < 0.5:
                img[y, x] = IDX[c if c not in ('FV', 'FB') else 'FP']
    zbuf['flores'] = fm


def main():
    ceu(); cordilheira(); colina(); castelo(); vila()
    fog = prado(); trilha = caminho(fog); sebes(fog, trilha)
    arvore()
    pecas = cavaleiro()
    elmo_ninho()
    sombras()
    # repinta o cavaleiro por cima das sombras de contato (as sombras ja excluem a mascara dele)
    flores(fog)
    rgb = LUT[img]
    Image.fromarray(rgb, 'RGB').save('cena.png')
    Image.fromarray(rgb, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save('cena_x4.png')
    # overlay de ossos (camada bones) na resolucao nativa e 4x
    ov = Image.fromarray((rgb * 0.45).astype(np.uint8), 'RGB')
    d = ImageDraw.Draw(ov)
    cad = [('pelve', 'fossa'), ('fossa', 'cabeca'), ('fossa', 'ombro_p'), ('fossa', 'ombro_l'),
           ('ombro_p', 'cotovelo_p'), ('cotovelo_p', 'pulso_p'), ('ombro_l', 'cotovelo_l'), ('cotovelo_l', 'pulso_l'),
           ('quadril_p', 'joelho_p'), ('joelho_p', 'tornozelo_p'), ('quadril_l', 'joelho_l'), ('joelho_l', 'tornozelo_l')]
    for a, c in cad:
        d.line([tuple(B[a]), tuple(B[c])], fill=(255, 60, 60), width=1)
    for k, v in B.items():
        d.point(tuple(np.round(v)), fill=(255, 255, 0))
    ov.resize((W * 4, H * 4), Image.NEAREST).save('ossos_x4.png')
    json.dump({k: [round(float(v[0]), 1), round(float(v[1]), 1)] for k, v in B.items()}, open('ossos.json', 'w'), indent=1)
    np.save('mascaras.npy', {k: v for k, v in zbuf.items() if k != 'vis'}, allow_pickle=True)


if __name__ == '__main__':
    main()
