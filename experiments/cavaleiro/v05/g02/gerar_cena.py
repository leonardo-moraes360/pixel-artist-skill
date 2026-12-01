"""Cena 320x180: cavaleiro sentado escorado na árvore (roteiro 1, "O vento leva o recado").

Uso: python -I gerar_cena.py   -> cena.png (nativa, opaca), cena_x4.png, ossos_x4.png, ossos.json, painel.png
Luz: difusa de nuvem, de cima e um pouco à direita (L = (0.45, -0.75, 0.5) em coordenadas de imagem, y para baixo).
Toda cor sai da paleta mestre PAL; sombreamento é calculado por peça em float e quantizado na rampa da peça.
"""
import os, json
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(202)
YY, XX = np.mgrid[0:H, 0:W].astype(float)

def hx(s): return tuple(int(s[i:i + 2], 16) for i in (1, 3, 5))

# ---------------------------------------------------------------- paleta mestre
PAL = []
def rampa(cores):
    idx = []
    for c in cores:
        c = hx(c) if isinstance(c, str) else tuple(int(round(v)) for v in c)
        if c not in PAL: PAL.append(c)
        idx.append(PAL.index(c))
    return idx

CEU_REF = np.array(hx('#c3cfd0'), float)          # cor da névoa / céu na linha do horizonte
R = {}
R['ceu'] = rampa(['#a9b8bf', '#b8c6ca', '#c3cfd0', '#d3dcd9'])
ESM = ['#0d302e', '#11503f', '#17724c', '#20955a', '#55bb76']    # grama esmeralda (escuro -> claro)
R['esm'] = rampa(ESM)
def nevoa(cores, f, sel):
    out = []
    for i in sel:
        c = np.array(hx(cores[i]), float) * (1 - f) + CEU_REF * f
        out.append(tuple(c))
    return out
# níveis de névoa da terra (mistura contínua com o céu, menos tons quanto mais longe)
R['terra1'] = rampa(nevoa(ESM, 0.16, [1, 2, 3, 4]))
R['terra2'] = rampa(nevoa(ESM, 0.32, [1, 2, 4]))
R['terra3'] = rampa(nevoa(ESM, 0.48, [1, 3, 4]))
R['terra4'] = rampa(nevoa(ESM, 0.72, [2, 4]))
TERRA_SET = R['esm'] + R['terra1'] + R['terra2'] + R['terra3'] + R['terra4']
TERRA_F = {}  # f de cada índice da terra
for k, f in [('esm', 0), ('terra1', .16), ('terra2', .32), ('terra3', .48), ('terra4', .72)]:
    for i in R[k]: TERRA_F[i] = f
DIRT = ['#6e5d4c', '#9a8669', '#bcaa88']
R['cam1'] = rampa(nevoa(DIRT, 0.25, [0, 1, 2]))
R['cam2'] = rampa(nevoa(DIRT, 0.5, [1, 2]))
CAM_SET = R['cam1'] + R['cam2']
R['pedra'] = rampa(['#949da2', '#a6aeb1', '#bac0c0'])     # castelo (já com névoa)
R['telha'] = rampa(['#a07f7b', '#b6978f'])                 # telhados distantes (vermelho apagado)
R['casca'] = rampa(['#241d2b', '#3a2e37', '#54423e', '#715c4b', '#8f7860'])
R['copa'] = rampa(['#0f2729', '#143b33', '#1c553c', '#2a7144', '#468d4e'])
R['aco'] = rampa(['#1a1e2b', '#383f50', '#5c677a', '#8894a4', '#b6c0ca', '#eaeeee'])
R['verm'] = rampa(['#4a1426', '#7c1b2b', '#ad2a33', '#d8493b'])
R['pele'] = rampa(['#7a4a45', '#ae725e', '#d69e7e', '#ecc19c'])
R['cabelo'] = R['casca'][:4]
R['couro'] = R['casca'][1:4]
R['amarelo'] = rampa(['#c49530', '#efcd4b'])
R['branco'] = rampa(['#e6eadc'])
R['violeta'] = rampa(['#5a4a98', '#8a78c8'])
R['rosa'] = rampa(['#d679a0'])
CONTORNO = rampa(['#15131e'])[0]
PAL_NP = np.array(PAL, float)

def lab(rgb):
    c = np.asarray(rgb, float) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    x = c @ M.T / [0.95047, 1, 1.08883]; f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)
PAL_LAB = lab(PAL_NP)

def mais_proximo(rgbf, conjunto):
    """rgbf (...,3) float -> índice da paleta mais próximo (Lab) dentro de `conjunto`."""
    cj = np.array(conjunto); L = lab(rgbf)[..., None, :]
    d = ((L - PAL_LAB[cj]) ** 2).sum(-1)
    return cj[d.argmin(-1)]

# ---------------------------------------------------------------- utilidades de forma
LUZ = np.array([0.45, -0.75, 0.5]); LUZ = LUZ / np.linalg.norm(LUZ)
L2 = LUZ[:2] / np.linalg.norm(LUZ[:2])

def poly_mask(pts):
    im = Image.new('L', (W, H), 0); ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1)
    return np.array(im, bool)

def elipse(cx, cy, rx, ry):
    return ((XX - cx) / rx) ** 2 + ((YY - cy) / ry) ** 2 <= 1

def capsula(p0, p1, r0, r1=None):
    r1 = r0 if r1 is None else r1
    p0 = np.array(p0, float); p1 = np.array(p1, float); d = p1 - p0; L = (d ** 2).sum()
    s = np.clip(((XX - p0[0]) * d[0] + (YY - p0[1]) * d[1]) / L, 0, 1)
    px = p0[0] + s * d[0]; py = p0[1] + s * d[1]
    return np.hypot(XX - px, YY - py) <= r0 + (r1 - r0) * s + 0.01

def normal_forma(mask, suav=1.0, alt=None):
    """Campo de normal a partir da distância até a borda (profundidade da forma)."""
    if alt is None:
        d = ndi.distance_transform_edt(mask); alt = np.sqrt(d)
    a = ndi.gaussian_filter(alt.astype(float), suav)
    gy, gx = np.gradient(a)
    n = np.stack([-gx * 1.6, -gy * 1.6, np.ones_like(a)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)

def luz_campo(n):
    return n @ LUZ

def quantiza_cotas(campo, area, rampa_idx, cotas):
    """Quantiza `campo` na área por cotas (do escuro para o claro) -> array de índices da paleta (-1 fora)."""
    out = np.full((H, W), -1, int)
    v = campo[area]
    if v.size == 0: return out
    cs = np.cumsum(cotas) / np.sum(cotas)
    limiares = np.quantile(v, cs[:-1]) if len(cotas) > 1 else []
    k = np.searchsorted(limiares, v, side='right')
    out[area] = np.array(rampa_idx)[k]
    return out

def borda_int(mask):
    return mask & ~ndi.binary_erosion(mask)

# ---------------------------------------------------------------- canvas
img = np.full((H, W), -1, int)
def pinta(sub):
    m = sub >= 0; img[m] = sub[m]

def suave_ruido(sigma, amp=1.0):
    r = ndi.gaussian_filter(rng.standard_normal((H, W)), sigma)
    return r / (r.std() + 1e-9) * amp

# ---------------------------------------------------------------- 1. céu nublado
ceu_t = 1 - YY / 60.0 * 0.55 + suave_ruido((3, 14), 0.22) + (XX / W) * 0.25   # mais claro à direita (sol atrás das nuvens)
ceu = quantiza_cotas(ceu_t, np.ones((H, W), bool), R['ceu'], [3, 3, 3, 2])
pinta(ceu)

RUIDO_TRANS = suave_ruido((0.9, 1.6), 0.8)
# névoa contínua por distância (y do chão): f = 0.64 no horizonte -> 0 na frente
def f_dist(y):
    return np.clip(0.64 * np.clip(1 - (y - 50) / 105.0, 0, 1) ** 1.6, 0, 0.64)

def terra(mask, t, y_ref=None):
    """Chão/colina: cor esmeralda sombreada (t 0..1) misturada ao céu pela distância e quantizada no conjunto da terra."""
    y = YY if y_ref is None else y_ref
    tt = np.clip(t, 0, 1)
    ramp = np.array([hx(c) for c in ESM], float)
    pos = tt * (len(ESM) - 1); i0 = np.floor(pos).astype(int).clip(0, len(ESM) - 2); fr = pos - i0
    cor = ramp[i0] * (1 - fr[..., None]) + ramp[i0 + 1] * fr[..., None]
    f = f_dist(y)[..., None]
    cor = cor * (1 - f) + CEU_REF * f
    out = np.full((H, W), -1, int)
    # cada pixel só usa o nível de névoa vizinho ao seu f (evita saltos de nível)
    fpix = f_dist(y)
    niveis = [('esm', 0), ('terra1', .16), ('terra2', .32), ('terra3', .48), ('terra4', .72)]
    # nível de névoa por pixel; entre dois níveis, xadrez/Bayer só na faixa de transição (fração 0,3-0,7)
    nivf = np.clip(fpix / 0.16, 0, len(niveis) - 1)
    k0 = np.floor(nivf).astype(int).clip(0, len(niveis) - 2); fr = nivf - k0
    lim = 0.5 + 0.3 * np.clip(RUIDO_TRANS, -1, 1)     # transição em manchas de 2-4 px (dithering leve e orgânico)
    kk = np.where(fr > lim, k0 + 1, k0)
    for k in range(len(niveis)):
        sel = mask & (kk == k)
        if sel.any():
            out[sel] = mais_proximo(cor[sel], R[niveis[k][0]])
    return out

# ---------------------------------------------------------------- 2. colina distante e serra do horizonte
x = np.arange(W)
serra = 52 - 3 * np.sin(x / 37.0) - 2 * np.sin(x / 13.0 + 1)            # linha do horizonte (alta)
colina = 64 - 30 * np.exp(-((x - 100) / 58.0) ** 2) - 2 * np.exp(-((x - 60) / 12.0) ** 2)
topo_chao = np.minimum(serra, colina)
chao = YY >= topo_chao[None, :]
# sombreamento da colina: encosta voltada para a direita (luz) mais clara
dcol = np.gradient(colina)
t_col = np.where(dcol[None, :] > 0, 0.8, 0.35) + np.zeros((H, 1))
t_col += suave_ruido((2, 6), 0.05)
y_col = np.where(YY < 52, 50.0, YY)                                     # a colina inteira fica no nível mais distante
m_col = chao & (YY < 60)
pinta(terra(m_col, t_col, y_col))
# bosquinhos na encosta (1 tom mais escuro, sem textura)
for cx, cy, rx, ry in [(48, 48, 5, 2), (140, 50, 6, 2), (152, 47, 3, 1.5), (30, 54, 7, 2)]:
    m = elipse(cx, cy, rx, ry) & chao
    pinta(np.where(m, R['terra4'][0], -1))

# ---------------------------------------------------------------- 3. castelo no topo
cast = np.full((H, W), -1, int)
P0, P1, P2 = R['pedra']
def caixa(x0, y0, x1, y1, v):
    cast[y0:y1, x0:x1] = v
# muralha
caixa(74, 28, 123, 38, P1)
caixa(117, 28, 123, 38, P2)                  # face direita iluminada
for mx in range(74, 117, 4): caixa(mx, 26, mx + 2, 28, P1)
caixa(119, 26, 121, 28, P2)
# torre esquerda (redonda): metade esquerda na sombra
caixa(70, 21, 79, 38, P1); caixa(70, 21, 73, 38, P0); caixa(77, 21, 79, 38, P2)
# torre direita
caixa(118, 19, 127, 38, P1); caixa(118, 19, 121, 38, P0); caixa(125, 19, 127, 38, P2)
# torre de menagem (caixa em 3/4: frente + lado direito)
caixa(89, 14, 101, 38, P1); caixa(101, 15, 105, 38, P2)
for mx in (89, 93, 97): caixa(mx, 12, mx + 2, 14, P1)
caixa(102, 13, 104, 15, P2)
caixa(85, 28, 89, 38, P0)                    # sombra da menagem na muralha (luz à direita)
# portão
caixa(106, 24, 113, 38, P1); caixa(111, 24, 113, 38, P2); caixa(107, 22, 109, 24, P1); caixa(111, 22, 113, 24, P2)
caixa(108, 33, 111, 38, P0)
# janelas (seteiras)
for (wx, wy) in [(93, 18), (97, 18), (95, 24), (74, 26), (122, 24), (80, 31), (116, 31)]:
    cast[wy:wy + 2, wx] = P0
# telhados cônicos (vermelho apagado; lado esquerdo na sombra)
T0, T1 = R['telha']
for (x0, x1, yb, ht) in [(69, 80, 21, 7), (117, 128, 19, 7)]:
    cx = (x0 + x1 - 1) / 2
    for yy in range(yb - ht, yb):
        hw = (yy - (yb - ht) + 1) / ht * (x1 - x0) / 2
        for xx in range(x0, x1):
            if abs(xx - cx) <= hw:
                cast[yy, xx] = T1 if xx >= cx else T0
# mastro e bandeira tremulando para a esquerda (mesmo vento)
cast[5:12, 99] = P0
cast[5, 95:99] = T1; cast[6, 96:99] = T1; cast[6, 95] = R['verm'][1]
pinta(cast)

# ---------------------------------------------------------------- 4. vila no pé da colina
vila = np.full((H, W), -1, int)
casas = [(66, 66, 5, 3), (72, 65, 4, 3), (79, 67, 6, 3), (88, 64, 5, 3), (95, 66, 4, 3), (102, 63, 6, 3),
         (110, 65, 5, 3), (118, 67, 4, 3), (125, 64, 6, 3), (133, 66, 5, 3), (141, 65, 4, 3), (148, 67, 5, 3),
         (84, 70, 4, 3), (98, 71, 5, 3), (113, 71, 4, 3), (128, 71, 5, 3), (142, 70, 4, 3)]
for (hx0, hy, hw, hh) in casas:
    vila[hy:hy + hh, hx0:hx0 + hw] = P2
    vila[hy:hy + hh, hx0] = P1
    vila[hy + 1, hx0 + hw // 2] = P0                 # porta/janela
    for k in range(2):                               # telhado: 2 linhas, lado esquerdo na sombra
        yy = hy - 1 - k
        xs = range(hx0 + k, hx0 + hw - k)
        for xx in xs:
            vila[yy, xx] = T1 if xx >= hx0 + hw / 2 - 0.5 else T0
# igreja com torre
vila[56:66, 106:109] = P2; vila[56:66, 106] = P1; vila[58, 107] = P0
vila[53, 107] = T1; vila[54, 106] = T0; vila[54, 107:109] = T1; vila[55, 106] = T0; vila[55, 107:109] = T1
# árvores entre as casas
for (tx, ty) in [(62, 67), (76, 70), (92, 69), (121, 69), (137, 69), (154, 66)]:
    vila[ty - 1:ty + 1, tx:tx + 3] = R['terra3'][0]; vila[ty - 2, tx + 1] = R['terra3'][0]
pinta(vila)

# ---------------------------------------------------------------- 5. campos, sebes, prado do meio
f_area = chao & (YY >= 56)
t_campo = 0.55 + suave_ruido((4, 10), 0.08)
# divisas de campos (faixas com tons diferentes), mais estreitas ao longe
faixa = np.sin((XX - 160) * 0.02 + (YY - 50) * 0.32 + np.sin(XX * 0.03) * 1.5)
t_campo += np.where(faixa > 0.4, 0.18, 0) * (YY < 92)
base = terra(f_area & ~(vila >= 0) & ~(cast >= 0), t_campo)
pinta(base)
# sebes: linhas escuras levemente curvas que diminuem com a distância
sebes = np.zeros((H, W), bool)
for y0, amp, ph, x0, x1 in [(74, 1.5, 0.0, 0, 60), (77, 2, 1.0, 170, 320), (84, 2, 2.0, 0, 90), (88, 2, 0.5, 175, 320),
                            (97, 2.5, 1.3, 0, 105), (101, 2.5, 2.2, 160, 320)]:
    xs = np.arange(x0, x1); ys = (y0 + amp * np.sin(xs / 23.0 + ph)).astype(int)
    esp = 1 if y0 < 90 else 2
    for xx, yy in zip(xs, ys):
        sebes[yy:yy + esp, xx] = True
t_sebe = np.where(sebes, 0.05, 0)
pinta(terra(sebes, t_sebe + 0.12 * (np.roll(sebes, 1, 0) & ~sebes)))

# arbustos do meio-campo (tamanho cresce com a proximidade), lado de luz à direita
arbusto_m = np.zeros((H, W), bool); arb_alt = np.zeros((H, W))
for _ in range(38):
    y = rng.uniform(80, 128); x0 = rng.uniform(0, W)
    if 110 < x0 < 175 and y < 125: continue           # deixa o caminho livre
    r = 1.2 + (y - 80) / 48 * 3.2
    m = elipse(x0, y, r * 1.6, r)
    arbusto_m |= m; arb_alt = np.maximum(arb_alt, np.where(m, 1 - ((XX - x0) / (r * 1.6)) ** 2 - ((YY - y) / r) ** 2, 0))
n_arb = normal_forma(arbusto_m, 0.7, np.sqrt(np.clip(arb_alt, 0, 1)) * 3)
t_arb = 0.15 + 0.35 * np.clip(luz_campo(n_arb), 0, 1)

# ---------------------------------------------------------------- 6. caminho (nasce no meio-campo e estreita até a vila)
ys_c = np.array([69, 76, 84, 93, 103, 113, 122]); xs_c = np.array([122, 128, 136, 131, 138, 148, 152])
cam = np.zeros((H, W), bool); cam_t = np.zeros((H, W))
for y in range(69, 123):
    xc = np.interp(y, ys_c, xs_c) + 1.5 * np.sin(y / 5.0)
    w = 0.6 + (y - 69) / 53 * 5.5
    # borda irregular perto do fim (a grama toma o caminho)
    if y > 114: w *= 1 - (y - 114) / 10
    xa, xb = int(round(xc - w + (rng.integers(0, 2) if y > 112 else 0))), int(round(xc + w - (rng.integers(0, 2) if y > 112 else 0)))
    if xb < xa: continue
    cam[y, xa:xb + 1] = True
    u = (np.arange(xa, xb + 1) - xc) / max(w, 1)
    cam_t[y, xa:xb + 1] = 0.7 - 0.45 * np.abs(u) ** 2 + 0.15 * u     # sulcos nas bordas, lado direito mais claro
cam &= ~(vila >= 0)
corc = np.array([hx(c) for c in DIRT], float)
pos = np.clip(cam_t, 0, 1) * 2; i0 = np.floor(pos).astype(int).clip(0, 1); fr = pos - i0
cor_c = corc[i0] * (1 - fr[..., None]) + corc[i0 + 1] * fr[..., None]
fc = f_dist(YY)[..., None] * 0.9
cor_c = cor_c * (1 - fc) + CEU_REF * fc
cam_img = np.full((H, W), -1, int)
longe = cam & (YY < 92); perto = cam & (YY >= 92)
cam_img[longe] = mais_proximo(cor_c[longe], R['cam2'])
cam_img[perto] = mais_proximo(cor_c[perto], R['cam1'] + R['cam2'])
pinta(cam_img)
pinta(terra(arbusto_m, t_arb))

# ---------------------------------------------------------------- 7. chão do 2º/1º plano com tufos (célula cresce com a proximidade)
frente = chao & (YY >= 84)
t_chao = 0.5 - 0.14 * np.clip((YY - 135) / 45, 0, 1) + suave_ruido((3, 8), 0.07)
tufo = np.zeros((H, W))
# densidade e tamanho dos tufos crescem continuamente com a proximidade (1 px longe, 2 px no meio, 3 px na frente)
TUFO_P0, TUFO_P1 = 0.09, 0.30
for y in range(84, H):
    s_ = (y - 84) / (H - 84)
    pr = TUFO_P0 + (TUFO_P1 - TUFO_P0) * s_ ** 1.1
    for x0 in np.nonzero(rng.random(W) < pr)[0]:
        if cam[y, x0]: continue
        a_ = 1 + s_ * 2.2 + rng.normal(0, 0.45)
        alt = int(np.clip(round(a_), 1, 3))
        for k in range(alt):
            yy = y - k
            if 0 <= yy < H: tufo[yy, x0] = max(tufo[yy, x0], 0.16 + 0.07 * k + 0.12 * (1 - s_) + 0.1 * max(0, s_ - 0.55))
        if alt >= 2 and y + 1 < H: tufo[y + 1, x0] = min(tufo[y + 1, x0], -0.16)
        if alt == 1 and x0 + 1 < W:          # ao longe o tufo é um traço de 2x1 (não um pixel solto)
            tufo[y, x0 + 1] = max(tufo[y, x0 + 1], tufo[y, x0])
t_chao = t_chao + tufo
# escurece o chão sob a copa (oclusão difusa) e perto do tronco
sob_copa = np.exp(-(((XX - 250) / 70.0) ** 2 + ((YY - 152) / 14.0) ** 2))
t_chao -= 0.22 * sob_copa
chao_img = terra(frente & ~cam & ~arbusto_m, t_chao)
pinta(chao_img)

# ---------------------------------------------------------------- 8. árvore (tronco à direita, copa saindo pelo topo)
tronco = np.zeros((H, W), bool)
for y in range(18, 156):
    t = (y - 18) / 138
    xc = 238 + 4 * np.sin(y / 30.0)
    w = 9 + 6 * t ** 2 + (10 * ((y - 140) / 16) ** 2 if y > 140 else 0)   # raízes alargam
    tronco[y, int(xc - w):int(xc + w * 0.95)] = True
# galhos para a copa
for p0, p1, r0, r1 in [((236, 40), (205, 12), 5, 2.5), ((242, 34), (282, 8), 5, 2.5), ((240, 30), (248, 0), 5, 3)]:
    tronco |= capsula(p0, p1, r0, r1)
# raiz saliente à esquerda (onde o cavaleiro apoia)
tronco |= capsula((226, 151), (214, 156), 3, 1.5)
tronco |= capsula((252, 150), (266, 156), 3, 1.5)
n_tr = np.zeros((H, W, 3)); n_tr[..., 2] = 1
cxs = 238 + 4 * np.sin(YY / 30.0)
wl = 9 + 6 * ((YY - 18) / 138).clip(0, 1) ** 2
u = np.clip((XX - cxs) / wl, -1, 1)
n_tr = np.stack([u, -0.15 * np.ones_like(u), np.sqrt(1 - u ** 2)], -1)
t_tr = luz_campo(n_tr)
# casca: estrias verticais (textura desloca para o próximo tom distinto)
estria = ndi.gaussian_filter(rng.standard_normal((H, W)), (6, 0.6))
t_tr += np.where(estria > 0.5, 0.25, 0) - np.where(estria < -0.6, 0.25, 0)
copa = np.zeros((H, W), bool); copa_alt = np.zeros((H, W))
blobs = []
for _ in range(120):
    bx = rng.uniform(180, 330); by = rng.uniform(-14, 50 + 8 * np.sin(bx / 17.0) - (bx - 180) * 0.04)
    br = rng.uniform(5, 11)
    blobs.append((bx, by, br))
for bx, by, br in blobs:
    dd = 1 - ((XX - bx) / br) ** 2 - ((YY - by) / (br * 0.8)) ** 2
    m = dd > 0
    copa |= m; copa_alt = np.maximum(copa_alt, np.where(m, np.sqrt(np.clip(dd, 0, 1)) * br * 0.5 + by * -0.0, 0))
n_copa = normal_forma(copa, 1.0, copa_alt)
t_copa = luz_campo(n_copa) + 0.25 * (-(YY - 20) / 60)               # base da copa mais escura
# aglomerados de folhas: pequenas massas de 3-5 px mais claras em cima, escuras embaixo
folha = np.zeros((H, W))
for _ in range(1100):
    fx = int(rng.uniform(176, W)); fy = int(rng.uniform(0, 75))
    if not copa[fy, fx]: continue
    s = rng.integers(2, 4)
    folha[fy:fy + 1, fx:fx + s] += 0.22
    folha[fy + 1:fy + 2, fx - 1:fx + s - 1] -= 0.18
t_copa += folha
tr_vis = tronco & ~copa | (tronco & (YY > 64))
copa_vis = copa & ~(tronco & (YY > 64))
pinta(quantiza_cotas(t_tr, tr_vis, R['casca'][1:], [3, 3, 3, 1.5]))
pinta(quantiza_cotas(t_copa, copa_vis, R['copa'], [2.2, 3, 2.6, 1.8, 0.9]))
# borda inferior da copa: tom intermediário (transição para o céu/fundo, sem contorno preto)
bc = borda_int(copa_vis) & (n_copa[..., 1] > 0.1)
img[bc] = R['copa'][1]

# ---------------------------------------------------------------- 9. cavaleiro (ossos -> peças)
CAB = 13
OSSOS = {
    'cabeca': (205, 106), 'topo': (205, 99.5), 'queixo': (205, 112.5), 'fossa': (210, 116), 'peito': (209, 128), 'pelve': (207, 146),
    'ombro_f': (199, 119), 'cotovelo_f': (195, 132), 'pulso_f': (183, 124), 'mao_f': (179, 128),
    'ombro_t': (216, 120), 'cotovelo_t': (215, 134), 'pulso_t': (204, 141), 'mao_t': (201, 144),
    'quadril_a': (208, 147), 'joelho_a': (188, 128), 'tornozelo_a': (182, 148), 'pe_a': (174, 151),
    'quadril_b': (204, 150), 'joelho_b': (180, 156), 'tornozelo_b': (186, 170), 'pe_b': (180, 174),
}
O = {k: np.array(v, float) for k, v in OSSOS.items()}
partes = []   # (nome, mask, material, cotas, contorno_proprio)
def parte(nome, mask, mat, cotas):
    partes.append((nome, mask, mat, cotas))

ACO = R['aco']
# ombreira de trás (encostada no tronco)
parte('ombro_t', elipse(217, 120, 4, 3.5), 'aco', [3, 3, 2, 1])
# braço de trás (sobre o colo)
parte('braco_t', capsula(O['ombro_t'], O['cotovelo_t'], 3, 2.8), 'aco', [3, 3, 2, 1])
# tronco: placa peitoral (3/4 virado à esquerda, costas inclinadas contra a árvore)
torso = poly_mask([(197, 120), (203, 115), (214, 115), (220, 119), (220, 130), (217, 140), (215, 149), (200, 150), (199, 141), (197, 131)])
parte('torso', torso, 'aco', [3, 3, 2.5, 1.2])
# tabardo vermelho sobre a placa (peito para baixo) e aba entre as pernas
tab = poly_mask([(199, 124), (216, 123), (217, 140), (215, 151), (201, 152), (199, 141)]) & ~poly_mask([(212, 141), (220, 141), (220, 153), (214, 153)])
parte('tabardo', tab, 'verm', [2.5, 3, 2.5, 1])
# perna B (deitada, joelho para a esquerda, canela vindo para o observador em escorço)
parte('coxa_b', capsula(O['quadril_b'], O['joelho_b'], 4.2, 3.8), 'aco', [3, 3, 2.5, 1])
parte('canela_b', capsula(O['joelho_b'], O['tornozelo_b'], 3.4, 3.0), 'aco', [3, 3, 2.5, 1])
parte('bota_b', capsula(O['tornozelo_b'], O['pe_b'], 2.6, 2.2), 'couro', [3, 3, 2])
# perna A (joelho erguido)
parte('coxa_a', capsula(O['quadril_a'], O['joelho_a'], 4.3, 3.8), 'aco', [3, 3, 2.5, 1])
parte('joelheira_a', elipse(O['joelho_a'][0], O['joelho_a'][1], 3.6, 3.2), 'aco', [2.5, 3, 2.5, 1.2])
parte('canela_a', capsula(O['joelho_a'], O['tornozelo_a'], 3.3, 2.8), 'aco', [3, 3, 2.5, 1])
parte('bota_a', capsula(O['tornozelo_a'], O['pe_a'], 2.6, 2.2), 'couro', [3, 3, 2])
# cinto
cinto = poly_mask([(199, 138), (216, 137), (216, 139), (199, 140)]) & tab
parte('cinto', cinto, 'couro', [2, 2])
# antebraço de trás e manopla no colo
parte('antebraco_t', capsula(O['cotovelo_t'], O['pulso_t'], 2.6, 2.4), 'aco', [3, 3, 2, 1])
parte('mao_t', capsula(O['pulso_t'], O['mao_t'], 2.4, 2.2), 'aco', [3, 3, 2])
# pescoço (gorjal) e cabeça
parte('gorjal', poly_mask([(204, 111), (211, 111), (213, 117), (203, 117)]), 'aco', [3, 3, 2])
cab = elipse(205, 106, 5.2, 6.6)
parte('rosto', cab, 'pele', [2.2, 3, 2.6, 1.2])
cabelo = cab & ((YY < 103.5 - (XX - 200) * 0.12) | (XX > 207.5 + (YY - 104) * 0.3)) & ~elipse(208.5, 107.5, 1.2, 1.7)
cabelo |= elipse(207, 101.2, 4.6, 2.3) & ~elipse(201, 105, 2, 3)
parte('cabelo', cabelo, 'cabelo', [2, 3, 2.5, 1.5])
# braço da frente: ombreira, braço, cotoveleira, antebraço apoiado no joelho, manopla pendurada
parte('braco_f', capsula(O['ombro_f'], O['cotovelo_f'], 3.2, 2.9), 'aco', [3, 3, 2.5, 1])
parte('ombro_f', elipse(199.5, 119.5, 5.2, 4.2), 'aco', [2.5, 3, 2.5, 1.2])
parte('cotov_f', elipse(195, 132, 2.6, 2.4), 'aco', [2, 2, 2])
parte('antebraco_f', capsula(O['cotovelo_f'], O['pulso_f'], 2.7, 2.5), 'aco', [3, 3, 2.5, 1])
parte('mao_f', capsula(O['pulso_f'], O['mao_f'], 2.7, 2.4), 'aco', [3, 3, 2])

# capacete no chão e espada cravada (à direita, diante do tronco)
props = []
elmo = elipse(227, 146, 5.5, 4.8) & (YY <= 149)
props.append(('elmo', elmo, 'aco', [3, 3, 2.5, 1]))
espada_lam = (np.abs(XX - 239.5) <= 1) & (YY >= 125) & (YY <= 152)
guarda = (YY >= 123) & (YY <= 124) & (np.abs(XX - 239.5) <= 4.5)
punho = (np.abs(XX - 239.5) <= 0.6) & (YY >= 118) & (YY <= 122)
pomo = elipse(239.5, 117, 1.2, 1.2)

# ordem de pintura e posse dos pixels
dono = np.full((H, W), -1, int)
todas = props + partes
for i, (nome, m, mat, c) in enumerate(todas):
    dono[m] = i
silh = dono >= 0
cav = np.zeros((H, W), int)
for i, (nome, m, mat, c) in enumerate(todas):
    vis = dono == i
    if not vis.any(): continue
    n = normal_forma(m, 0.9)
    campo = luz_campo(n)
    # oclusão por OUTRAS peças à frente (pixels logo abaixo/atrás de uma peça posterior)
    frente_m = ndi.binary_dilation(dono > i, iterations=1) & vis
    campo = campo - 0.35 * frente_m
    rmp = R[mat]
    fill = rmp[1:] if len(rmp) >= 5 else rmp
    if mat == 'aco': fill = rmp[1:5]
    pinta(quantiza_cotas(campo, vis, fill, c[:len(fill)]))
    # brilho especular pontual no aço
    if mat == 'aco' and vis.sum() > 12:
        v = np.where(vis, campo, -9); k = np.unravel_index(np.argmax(v), v.shape)
        img[k] = rmp[5]

# rosto: olho, sobrancelha, nariz, boca, orelha (pertencem à cabeça; recortados pela máscara do rosto)
rosto_vis = dono == [n for n, *_ in todas].index('rosto')
for (px, py, cor) in [(202, 106, CONTORNO), (203, 106, R['pele'][0]), (202, 104, R['cabelo'][1]), (203, 104, R['cabelo'][1]),
                      (200, 109, R['pele'][1]), (202, 111, R['pele'][0]), (208, 107, R['pele'][1])]:
    if rosto_vis[py, px]: img[py, px] = cor
img[109, 199] = R['pele'][2]   # ponta do nariz saindo do perfil 3/4
silh[109, 199] = True

# espada (peça fina: no máximo 2 tons)
img[espada_lam & (XX < 239.5)] = ACO[3]; img[espada_lam & (XX >= 239.5)] = ACO[4]
img[guarda] = ACO[2]; img[guarda & (XX > 240)] = ACO[3]
img[punho] = R['couro'][0]; img[pomo] = ACO[3]
espada = espada_lam | guarda | punho | pomo

# viseira e penacho (peças do elmo)
elmo_vis = dono == 0
for xx in range(222, 228):
    if elmo_vis[146, xx]: img[146, xx] = ACO[0]
# frestas minúsculas (<= 4 px) entre peças viram parte da silhueta (o espaço negativo grande entre os membros fica)
_h, _n = ndi.label(ndi.binary_fill_holes(silh) & ~silh)
for _i in range(1, _n + 1):
    _m = _h == _i
    if _m.sum() <= 4: silh |= _m; img[_m] = CONTORNO
# ---------------------------------------------------------------- 10. contorno seletivo (cavaleiro, props, árvore)
def contorno_seletivo(mask, mat_por_pixel):
    b = borda_int(mask)
    d = ndi.distance_transform_edt(mask); g = ndi.gaussian_filter(d, 1.0)
    gy, gx = np.gradient(g)
    out_n = np.stack([-gx, -gy], -1); out_n /= np.linalg.norm(out_n, axis=-1, keepdims=True) + 1e-9
    face_luz = (out_n @ L2) > 0.25
    for y, x in zip(*np.nonzero(b)):
        if face_luz[y, x] and mat_por_pixel[y, x] is not None:
            img[y, x] = mat_por_pixel[y, x]
        else:
            img[y, x] = CONTORNO
mat_px = np.empty((H, W), object)
for i, (nome, m, mat, c) in enumerate(todas):
    mat_px[dono == i] = R[mat][0]
mat_px[109, 199] = R['pele'][0]
contorno_seletivo(silh, mat_px)
# contorno interno entre peças do mesmo material (aço sobre aço): tom mais escuro da rampa na peça de trás
for i, (nome, m, mat, c) in enumerate(todas):
    vis = (dono == i) & ~borda_int(silh)
    frente_mesmo = np.zeros((H, W), bool)
    for j in range(i + 1, len(todas)):
        if todas[j][2] == mat: frente_mesmo |= dono == j
    lim = vis & ndi.binary_dilation(frente_mesmo, iterations=1)
    img[lim] = R[mat][0]
# penacho vermelho do elmo, levado pelo mesmo vento (depois do contorno, para não virar borda)
for (px, py, c) in [(228, 141, 2), (227, 141, 1), (227, 140, 3), (226, 140, 3), (225, 140, 2), (225, 139, 3), (224, 139, 3), (223, 139, 2), (222, 140, 2)]:
    img[py, px] = R['verm'][c]
# tronco: contorno só no lado da sombra (esquerda) e na base
tr_b = borda_int(tr_vis) & ~silh
img[tr_b & (XX < cxs)] = R['casca'][0]
# oclusão de contato: costas do cavaleiro no tronco
cont = tr_vis & ~silh & ndi.binary_dilation(silh, iterations=2)
img[cont] = R['casca'][0]

# ---------------------------------------------------------------- 11. sombra projetada e oclusão de contato no chão
# luz de cima/direita: sombra curta para baixo-esquerda, em tom da rampa do chão
sombra = np.zeros((H, W), bool)
for (cx, cy, rx, ry) in [(196, 153, 20, 4), (184, 172, 9, 3), (175, 151, 7, 2), (227, 151, 7, 2), (238, 155, 22, 3.2), (237, 153, 5, 1.6)]:
    sombra |= elipse(cx, cy, rx, ry)
sombra &= ~silh & ~tr_vis & (YY > 145) & chao
esc = {R['esm'][4]: R['esm'][2], R['esm'][3]: R['esm'][1], R['esm'][2]: R['esm'][1], R['esm'][1]: R['esm'][0],
       R['terra1'][3]: R['esm'][2], R['terra1'][2]: R['esm'][1], R['terra1'][1]: R['esm'][1], R['terra1'][0]: R['esm'][0]}
for y, x in zip(*np.nonzero(sombra)):
    img[y, x] = esc.get(img[y, x], img[y, x])

# ---------------------------------------------------------------- 12. primeiro plano: flores multicoloridas (sem padrão regular)
flor_cores = [('verm', 0.34), ('amarelo', 0.22), ('branco', 0.16), ('violeta', 0.16), ('rosa', 0.12)]
nomes = [c for c, _ in flor_cores]; pesos = np.array([p for _, p in flor_cores]); pesos /= pesos.sum()
def flor(x, y, tam, cor):
    rmp = R[cor]
    claro = rmp[-1]; base = rmp[-2] if len(rmp) > 1 else rmp[-1]
    if cor == 'verm': claro, base = rmp[3], rmp[2]
    pts = []
    if tam == 1: pts = [(x, y, claro)]
    elif tam == 2: pts = [(x, y, claro), (x + 1, y, base), (x, y + 1, base), (x + 1, y + 1, base if cor != 'branco' else claro)]
    else:
        pts = [(x, y - 1, claro), (x - 1, y, base), (x + 1, y, claro), (x, y + 1, base), (x, y, R['amarelo'][1] if cor != 'amarelo' else R['verm'][2])]
        for k in range(2, 4):
            if y + k < H: pts.append((x, y + k, R['esm'][1]))     # caule
    for (px, py, c) in pts:
        if 0 <= px < W and 0 <= py < H and not silh[py, px] and chao[py, px]:
            img[py, px] = c
# aglomerados (clusters) com densidade e tamanho crescendo para a frente
centros = [(rng.uniform(-10, W + 10), rng.uniform(112, 182)) for _ in range(44)]
for _ in range(1100):
    cx, cy = centros[rng.integers(len(centros))]
    x0 = int(cx + rng.normal(0, 14)); y0 = int(cy + rng.normal(0, 5))
    if not (108 <= y0 < H): continue
    p = (y0 - 108) / 72
    if rng.random() > 0.05 + 0.95 * p ** 1.5: continue
    tam = 1 if y0 < 140 else (2 if y0 < 162 else 3)
    if tam == 3 and rng.random() < 0.45: tam = 2
    if x0 > 160 and x0 < 250 and y0 < 160 and rng.random() < 0.7: continue      # menos flores atrás do cavaleiro
    flor(x0, y0, tam, nomes[rng.choice(len(nomes), p=pesos)])
# flores raras no meio-campo (1 px, só tons claros apagados)
for _ in range(40):
    y0 = int(rng.uniform(96, 110)); x0 = int(rng.uniform(0, W))
    if chao[y0, x0] and not cam[y0, x0] and not silh[y0, x0] and img[y0, x0] in TERRA_SET:
        img[y0, x0] = rng.choice([R['rosa'][0], R['branco'][0], R['amarelo'][1]])
# folhas de grama altas na borda de baixo, por cima da bota B (sobreposição frente/personagem)
for x0 in list(range(170, 196, 3)) + list(range(0, W, 7)):
    hgt = int(rng.integers(3, 6))
    for k in range(hgt):
        yy = H - 1 - k if x0 % 7 == 0 else 176 - k
        xx = x0 + (k // 2)
        if 0 <= xx < W and 0 <= yy < H:
            img[yy, xx] = R['esm'][3] if k == hgt - 1 else R['esm'][2]

# ---------------------------------------------------------------- 13. detalhe narrativo: fita vermelha e pétalas ao vento
fita = [(181, 123), (180, 122), (179, 122), (178, 121), (177, 121), (176, 122), (175, 122), (174, 121), (173, 120), (172, 120), (171, 121)]
for k, (fx, fy) in enumerate(fita):
    img[fy, fx] = R['verm'][3] if k % 3 == 0 else R['verm'][2]
img[124, 182] = R['verm'][2]; img[124, 183] = R['verm'][1]          # nó no pulso
img[122, 170] = R['verm'][1]                                          # ponta
petalas = [(164, 117, 2), (156, 113, 2), (148, 108, 2), (139, 104, 1), (131, 98, 1), (123, 93, 1), (116, 86, 1), (110, 80, 1), (105, 74, 1)]
for k, (px, py, s) in enumerate(petalas):
    c1 = R['verm'][3] if k < 4 else (R['verm'][2] if k < 7 else R['telha'][1])
    img[py, px] = c1
    if s == 2: img[py, px + 1] = R['verm'][2]

assert (img >= 0).all(), 'pixel sem cor'
rgb = PAL_NP[img].astype(np.uint8)
Image.fromarray(rgb).save(os.path.join(AQUI, 'cena.png'))
Image.fromarray(rgb).resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(AQUI, 'cena_x4.png'))

# ---------------------------------------------------------------- overlay dos ossos (check de pose) e painel
cadeia = [('topo', 'queixo'), ('queixo', 'fossa'), ('fossa', 'peito'), ('peito', 'pelve'),
          ('fossa', 'ombro_f'), ('ombro_f', 'cotovelo_f'), ('cotovelo_f', 'pulso_f'), ('pulso_f', 'mao_f'),
          ('fossa', 'ombro_t'), ('ombro_t', 'cotovelo_t'), ('cotovelo_t', 'pulso_t'), ('pulso_t', 'mao_t'),
          ('pelve', 'quadril_a'), ('quadril_a', 'joelho_a'), ('joelho_a', 'tornozelo_a'), ('tornozelo_a', 'pe_a'),
          ('pelve', 'quadril_b'), ('quadril_b', 'joelho_b'), ('joelho_b', 'tornozelo_b'), ('tornozelo_b', 'pe_b')]
E = 4
ov = Image.fromarray(rgb).resize((W * E, H * E), Image.NEAREST).convert('RGB')
d = ImageDraw.Draw(ov)
for a, b in cadeia:
    d.line([tuple(O[a] * E + E / 2), tuple(O[b] * E + E / 2)], fill=(255, 0, 255), width=2)
for k, p in O.items():
    d.ellipse([p[0] * E + E / 2 - 3, p[1] * E + E / 2 - 3, p[0] * E + E / 2 + 3, p[1] * E + E / 2 + 3], fill=(0, 255, 255))
ov.crop((150 * E, 90 * E, 260 * E, 180 * E)).save(os.path.join(AQUI, 'ossos_x4.png'))
json.dump({'cabeca_px': CAB, 'ossos': OSSOS, 'cadeia': cadeia}, open(os.path.join(AQUI, 'ossos.json'), 'w'), ensure_ascii=False, indent=1)

cinza = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.uint8)
preta = np.where(silh, 0, 255).astype(np.uint8)
pn = Image.new('RGB', (W * 3 * 2, H * 2))
pn.paste(Image.fromarray(rgb).resize((W * 2, H * 2), Image.NEAREST), (0, 0))
pn.paste(Image.fromarray(preta).convert('RGB').resize((W * 2, H * 2), Image.NEAREST), (W * 2, 0))
pn.paste(Image.fromarray(cinza).convert('RGB').resize((W * 2, H * 2), Image.NEAREST), (W * 4, 0))
pn.save(os.path.join(AQUI, 'painel.png'))
np.save(os.path.join(AQUI, '_silh.npy'), silh)
print('cores na paleta:', len(PAL), '| cores usadas:', len(np.unique(img)))
