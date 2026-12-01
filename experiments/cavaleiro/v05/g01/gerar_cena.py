"""Cena 320x180: cavaleiro de armadura sentado, escorado numa arvore; campo florido esmeralda na frente;
caminho ate a vila no pe da colina; castelo fortificado no topo. Roteiro 1 (roteiro.py --seed 201):
diagonal forte, cavaleiro de frente olhando para fora, entardecer em contraluz, complementar vermelho x verde
(verde dominante), cavaleiro grande, arvore a direita, detalhe = rastro de acao recente (flecha cravada no tronco).

Saidas: cena.png (nativa, opaca, so cores da paleta mestre), cena_x4.png, cena_ossos_x4.png (overlay da camada bones),
painel_x2.png (cor / silhueta preta / cinza), checks.json.
Luz: sol baixo em (160,76), atras da cena. Luz direcional: o lado iluminado de cada objeto e o voltado para o ponto do
sol na tela, e as sombras projetadas se afastam dele (vem na direcao do observador).
"""
import json, math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

OUT = '/home/leonardo/workspace/pessoal/pixel-artist-skill/geracoes/cavaleiro_v05/g01/'
W, H = 320, 180
SUN = (160.0, 76.0)
rng = np.random.default_rng(201)
yy, xx = np.mgrid[0:H, 0:W].astype(float)
BAYER = np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) / 16 + 1 / 32
BAY = np.tile(BAYER, (H // 4 + 1, W // 4 + 1))[:H, :W]

# ---------------------------------------------------------------- paleta mestre (64 cores, fixa antes do desenho)
def hx(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def mix(a, b, t): return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))
BASE = {
    # ceu do entardecer (topo -> horizonte) e sol
    'S0': '2b2d5c', 'S1': '4a3f73', 'S2': '7a4f7f', 'S3': 'b8607a', 'S4': 'e3825f', 'S5': 'f2a85a', 'S6': 'f9d27a', 'SUN': 'fff0c0',
    # serras distantes
    'R0': '9a6a86', 'R1': 'b98490',
    # grama esmeralda do primeiro plano (6 tons)
    'G0': '0f3b33', 'G1': '14574a', 'G2': '1b7a5a', 'G3': '2a9a68', 'G4': '4dbb72', 'G5': '9fd36a',
    # caminho de terra
    'P0': '5a3e3a', 'P1': '8a6248', 'P2': 'b08458', 'P3': 'd8a868',
    # casca
    'B0': '2a1c24', 'B1': '4a2e2c', 'B2': '6e4634', 'B3': 'b0663e',
    # copa contra a luz (folhas translucidas na borda)
    'O1': '6f9a48', 'O2': 'c8b85a',
    # aco
    'M0': '232838', 'M1': '44506c', 'M2': '8290aa', 'M3': 'aab6c6', 'M4': 'd2d8de', 'M5': 'ffe2b0',
    # sobreveste vermelha (acento complementar)
    'X0': '3e1424', 'X1': '6a1e2e', 'X2': '9a2834', 'X3': 'cc4a40',
    # pele
    'K0': '5a3434', 'K1': '8a5040', 'K2': 'c07a5a', 'K3': 'eab088',
    # vila
    'V0': '7e4a52', 'V1': 'b86a5c', 'V2': '9a8088', 'V3': 'dcae8a',
    # flores
    'FP': 'f2a0b8', 'FW': 'f4ecd8', 'FV0': '8a5ad0', 'FV1': 'b48af0', 'FB0': '4a7ae0', 'FB1': '8ab8f8',
    'OUT': '1a1420',
}
PAL = {k: hx(v) for k, v in BASE.items()}
NEVOA = hx('c88c84')        # cor da nevoa = media do ceu perto do horizonte, puxada para o malva
NEVOA_ESC = PAL['R0']       # nevoa em contraluz para massas escuras distantes
# grama com nevoa crescente (menos tons quanto mais longe)
PAL['D0'], PAL['D1'], PAL['D2'] = mix(PAL['G1'], NEVOA, .16), mix(PAL['G2'], NEVOA, .16), mix(PAL['G4'], NEVOA, .16)
PAL['E0'], PAL['E1'], PAL['E2'] = mix(PAL['G1'], NEVOA, .36), mix(PAL['G3'], NEVOA, .36), mix(PAL['G5'], NEVOA, .36)
PAL['F0'], PAL['F1'] = mix(PAL['G2'], NEVOA, .58), mix(PAL['G4'], NEVOA, .58)
# colina e castelo (muito distantes, em contraluz)
PAL['H0'], PAL['H1'], PAL['H2'] = mix(PAL['G1'], NEVOA_ESC, .64), mix(PAL['G3'], NEVOA_ESC, .64), mix(PAL['S5'], NEVOA, .25)
PAL['C0'], PAL['C1'] = mix(PAL['M1'], NEVOA_ESC, .55), mix(PAL['M2'], NEVOA_ESC, .55)
NOMES = list(PAL)
IDX = {n: i for i, n in enumerate(NOMES)}
LUT = np.array([PAL[n] for n in NOMES], np.uint8)
assert len(NOMES) <= 64, len(NOMES)

canvas = np.zeros((H, W), np.int16)
def put(mask, nome): canvas[mask] = IDX[nome]
def quant(v, rampa, mask, dither=0.0):
    """v em [0,1] -> tom da rampa; dither so na faixa estreita entre dois tons (largura `dither`)."""
    n = len(rampa); f = np.clip(v, 0, 0.9999) * n; i = np.floor(f).astype(int); fr = f - i
    if dither > 0:
        p = np.clip((fr - 0.5) / dither + 0.5, 0, 1)
        i = i + (p > BAY)
        i = np.where(fr < 0.5 - dither / 2, np.floor(f), i)
    i = np.clip(i, 0, n - 1).astype(int)
    ids = np.array([IDX[r] for r in rampa])
    canvas[mask] = ids[i[mask]]

def ruido(sig, seed, shape=(H, W)):
    r = np.random.default_rng(seed).standard_normal(shape)
    r = ndi.gaussian_filter(r, sig); return r / (r.std() + 1e-9)

# ---------------------------------------------------------------- ceu
HZ = 88
dsun = np.hypot((xx - SUN[0]) / 1.5, yy - SUN[1])
s = 0.10 + 0.62 * np.clip(yy / HZ, 0, 1) ** 1.25 + 0.42 * np.exp(-dsun / 38)
ceu = np.ones((H, W), bool)
quant(s, ['S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6'], ceu, dither=0.22)
# nuvens alongadas, lidas por baixo (sol abaixo delas)
nv = ruido((1.1, 9), 7)
nuvem = (nv > 1.05) & (yy > 8) & (yy < 70) & (dsun > 24)
nuvem = ndi.binary_opening(nuvem, np.ones((1, 3)))
sky_i = canvas.copy()
ordem = ['S0', 'S1', 'S2', 'S3', 'S4', 'S5', 'S6']
pos = {IDX[n]: k for k, n in enumerate(ordem)}
base_k = np.vectorize(lambda v: pos.get(v, 3))(sky_i)
corpo = np.clip(base_k - 1, 0, 6); borda = np.clip(base_k + 2, 0, 6)
baixo_livre = nuvem & ~np.roll(nuvem, -1, 0)
ids_o = np.array([IDX[n] for n in ordem])
canvas[nuvem] = ids_o[corpo[nuvem]]
canvas[baixo_livre] = ids_o[borda[baixo_livre]]
# sol baixo, meio escondido pela serra
put(np.hypot(xx - SUN[0], yy - SUN[1]) <= 6.2, 'SUN')
CEU = canvas.copy()

# ---------------------------------------------------------------- serras distantes (1 tom cada, sem textura)
r1 = 79 + 2.5 * np.sin(xx[0] / 19 + 1) + 1.5 * np.sin(xx[0] / 7.0)
r0 = 84 + 2.0 * np.sin(xx[0] / 27 + 3) + 1.0 * np.sin(xx[0] / 9.0 + 2)
put(yy >= r1[None, :], 'R1'); put(yy >= r0[None, :], 'R0')

# ---------------------------------------------------------------- chao (campo de valor + nivel de nevoa, quantizado no fim)
chao = yy >= HZ
gv = 0.50 + 0.10 * ruido(6, 11) + 0.05 * ruido(2, 12)
# nivel de nevoa continuo por profundidade: 0 frente (G) .. 3 horizonte (F); transicao com dithering estreito
prof = (yy - HZ) / (H - HZ)
nivel = np.interp(yy, [HZ, 96, 99, 110, 114, 130, 135, H], [3, 3, 2, 2, 1, 1, 0, 0])
nivel_d = np.floor(nivel) + ((nivel - np.floor(nivel)) > BAY)
# tufos: celula cada vez menor com a distancia (4 px perto, 3, 2, 1 px no fundo, liso no horizonte)
tufo = np.zeros((H, W))
for (y0, y1, alt, dens, seed) in [(150, 181, 4, 0.30, 21), (132, 150, 3, 0.26, 22), (114, 132, 2, 0.22, 23), (100, 114, 1, 0.03, 24)]:
    rr = np.random.default_rng(seed)
    nt = int((y1 - y0) * W * dens / max(alt, 1))
    for _ in range(nt):
        x = rr.integers(0, W); y = rr.integers(y0, min(y1, H))
        for k in range(alt):
            yk = y - k
            if HZ <= yk < H: tufo[yk, x] = max(tufo[yk, x], (k + 1) / alt)
gv = gv + 0.30 * tufo - 0.10 * (tufo == 0) * (yy > 132)
# brilho quente nas pontas (contraluz): mais perto do sol na tela, mais brilho
gv += 0.10 * np.exp(-np.hypot(xx - SUN[0], (yy - 120) * 2) / 140)

# sombras projetadas (afastando-se do sol): arvore + copa, cavaleiro, arvores medias
sombra = np.zeros((H, W))
def sombra_poligono(p0, larg0, comprimento, larg1, forca):
    dx, dy = p0[0] - SUN[0], p0[1] - SUN[1]; L = math.hypot(dx, dy); ux, uy = dx / L, dy / L
    rx, ry = xx - p0[0], yy - p0[1]; t = (rx * ux + ry * uy) / comprimento; d = np.abs(-rx * uy + ry * ux)
    lw = larg0 + (larg1 - larg0) * np.clip(t, 0, 1)
    m = (t >= 0) & (t <= 1) & (d <= lw / 2)
    sombra[m] = np.maximum(sombra[m], forca)
sombra_poligono((262, 158), 26, 70, 60, 0.45)                    # tronco + copa
copa_sombra = ((xx - 300) / 95) ** 2 + ((yy - 176) / 20) ** 2 <= 1
sombra[copa_sombra] = np.maximum(sombra[copa_sombra], 0.32)
contato = ((xx - 255) / 34) ** 2 + ((yy - 160) / 6) ** 2 <= 1   # oclusao de contato sob o cavaleiro e raizes
sombra[contato] = np.maximum(sombra[contato], 0.55)
ARV_MEDIAS = [(34, 119, 7.0), (72, 108, 5.0), (101, 101, 3.5), (124, 97, 2.5), (186, 103, 3.0), (205, 110, 4.5)]
for (tx, ty, tr) in ARV_MEDIAS:
    sombra_poligono((tx, ty + 1), tr * 1.6, tr * 2.2, tr * 1.2, 0.35)
gv = gv - sombra

# caminho: Bezier da borda esquerda ate a vila, estreitando (continuidade entre planos)
P0, P1, P2 = np.array([-8, 146.0]), np.array([92, 132.0]), np.array([150, 97.0])
caminho = np.zeros((H, W), bool); cam_t = np.full((H, W), 9.0)
for t in np.linspace(0, 1, 400):
    c = (1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2
    w = 28 * (1 - t) ** 1.35 + 1.6
    m = ((xx - c[0]) / (w / 2)) ** 2 + ((yy - c[1]) / max(w / 2.6, 0.8)) ** 2 <= 1
    caminho |= m; cam_t[m] = np.minimum(cam_t[m], t)
caminho &= chao

for lv, rampa in [(0, ['G0', 'G1', 'G2', 'G3', 'G4', 'G5']), (1, ['D0', 'D1', 'D2']), (2, ['E0', 'E1', 'E2']), (3, ['F0', 'F1'])]:
    m = chao & (nivel_d == lv) & ~caminho
    vv = gv if lv == 0 else (gv - 0.1) * 1.0
    quant(vv, rampa, m)

# caminho: centro claro (reflete o ceu), sulcos, pedrinhas perto; longe so 2 tons claros (nevoa)
cp = np.zeros((H, W));
for t in np.linspace(0, 1, 400):
    c = (1 - t) ** 2 * P0 + 2 * (1 - t) * t * P1 + t * t * P2
    w = 28 * (1 - t) ** 1.35 + 1.6
    d = np.hypot((xx - c[0]) / (w / 2), (yy - c[1]) / max(w / 2.6, 0.8))
    cp = np.maximum(cp, np.clip(1 - d, 0, 1))
pv = 0.30 + 0.55 * cp + 0.08 * ruido(1.2, 31) - 0.5 * sombra
perto = caminho & (cam_t < 0.55)
quant(pv, ['P0', 'P1', 'P2', 'P3'], perto)
quant(pv + 0.25, ['P2', 'P3'], caminho & (cam_t >= 0.55))
pedras = perto & (np.random.default_rng(32).random((H, W)) < 0.035) & (yy > 125)
put(pedras & (cp < 0.6), 'P0')
# grama invadindo a borda do caminho (tufos de 2 px)
borda_cam = caminho & ~ndi.binary_erosion(caminho, np.ones((3, 3))) & (yy > 118)
inv = borda_cam & (np.random.default_rng(33).random((H, W)) < 0.45)
put(inv, 'D1'); put(inv & (yy > 135), 'G2')

# ---------------------------------------------------------------- colina do castelo (plano mais distante)
hx_ = xx[0]
hp = 96 - 44 * np.exp(-((hx_ - 92) / 44) ** 2) - 5 * np.exp(-((hx_ - 22) / 22) ** 2)
colina = (yy >= hp[None, :]) & (yy < 97)
# lado voltado para o sol (direita) mais claro; crista com recorte quente
lado = np.clip((xx - 92) / 60, -1, 1)
hv = 0.35 + 0.25 * lado + 0.05 * ruido(4, 41)
quant(hv, ['H0', 'H1'], colina, dither=0.12)
crista = colina & ~np.roll(colina, 1, 0)
put(crista & (xx > 84) & (xx < 150), 'H2')
# estrutura propria em escala menor: sebes e bosques em 1 tom (H0 sobre H1, H1 sobre H0)
for k, (a, b) in enumerate([(62, 0.10), (66, -0.12), (70, 0.18), (75, -0.05), (79, 0.22), (84, -0.10), (90, 0.30)]):
    linha = colina & (np.abs(yy - (a + b * (xx - 92)) - 2 * np.sin(xx / 9 + k)) < 0.5) & (yy > hp[None, :] + 3)
    put(linha & (lado > 0), 'H0'); put(linha & (lado <= 0), 'H1')
for (bx, by) in [(52, 80), (60, 84), (128, 82), (135, 86), (40, 88), (116, 79), (78, 64), (106, 66), (70, 72), (112, 72), (96, 70)]:
    m = (((xx - bx) / 2.5) ** 2 + ((yy - by) / 1.5) ** 2 <= 1) & colina
    put(m, 'H0')
# pe da colina misturando com o campo distante
pe = colina & (yy >= 94) & (BAY > (97 - yy) / 4)
put(pe & (nivel_d == 3), 'F0')

# ---------------------------------------------------------------- castelo fortificado (C0 sombra, C1 face, H2 recorte, S6 janelas)
def rect(x0, y0, x1, y1, nome): canvas[y0:y1, x0:x1] = IDX[nome]
def ameias(x0, x1, y, nome, passo=2):
    for x in range(x0, x1, passo * 2): canvas[y - 1:y, x:min(x + passo, x1)] = IDX[nome]
base_c = 55
rect(72, 45, 115, base_c, 'C1'); ameias(72, 115, 45, 'C1')                 # muralha
rect(72, 52, 115, base_c, 'C0')                                            # sombra de contato na base
rect(67, 36, 75, base_c, 'C1'); ameias(67, 75, 36, 'C1')                   # torre esquerda
rect(112, 38, 120, base_c, 'C1'); ameias(112, 120, 38, 'C1')               # torre direita
rect(85, 28, 99, base_c, 'C1'); ameias(85, 99, 28, 'C1')                   # torre de menagem
rect(95, 22, 99, 28, 'C1'); ameias(95, 99, 22, 'C1', 1)                    # torreao
rect(97, 15, 98, 22, 'C0')                                                 # mastro
rect(98, 15, 102, 17, 'X2'); rect(98, 16, 101, 17, 'X1')                   # bandeira ao vento
for (x0, x1, y0) in [(74, 75, 36), (119, 120, 38), (98, 99, 28), (114, 115, 45), (98, 99, 22)]:
    rect(x0, y0, x1, base_c - 1, 'H2')                                     # face direita voltada para o sol
for (x0, x1, y0) in [(67, 68, 36), (85, 86, 28), (112, 113, 38)]:
    rect(x0, y0, x1, base_c, 'C0')                                         # face esquerda na sombra
rect(90, 49, 94, base_c, 'C0')                                             # portao
for (wx, wy) in [(70, 41), (116, 43), (89, 33), (93, 33), (91, 39), (80, 48), (105, 48)]:
    rect(wx, wy, wx + 1, wy + 1, 'S6')                                     # janelas acesas

# ---------------------------------------------------------------- vila no pe da colina
casas = []
rv = np.random.default_rng(51)
for _ in range(15):
    cx = int(rv.integers(116, 186)); gy = int(93 + rv.integers(0, 5) + (cx - 150) ** 2 / 900)
    casas.append((gy, cx, int(rv.integers(4, 7)), int(rv.integers(2, 4)), int(rv.integers(2, 4))))
casas.append((95, 150, 3, 9, 3))   # igreja
for (gy, cx, w, hw, hr) in sorted(casas):
    x0, x1 = cx - w // 2, cx - w // 2 + w
    rect(x0, gy - hw, x1, gy, 'V2'); rect(x1 - 1, gy - hw, x1, gy, 'V3') if cx < SUN[0] else rect(x0, gy - hw, x0 + 1, gy, 'V3')
    for k in range(hr):   # telhado: agua voltada ao sol clara
        ya = gy - hw - 1 - k; xa0, xa1 = x0 + k, x1 - k
        if xa1 <= xa0: xa0, xa1 = cx, cx + 1
        meio = (xa0 + xa1) // 2
        rect(xa0, ya, meio, ya + 1, 'V0' if cx < SUN[0] else 'V1'); rect(meio, ya, xa1, ya + 1, 'V1' if cx < SUN[0] else 'V0')
    if w >= 5 and rv.random() < 0.6: rect(cx, gy - 2, cx + 1, gy - 1, 'S6')
for (bx, by) in [(113, 95), (176, 93), (189, 96), (160, 91)]:
    m = ((xx - bx) / 2.5) ** 2 + ((yy - by) / 2) ** 2 <= 1; put(m, 'E0'); put(m & (xx > bx), 'E1')

# ---------------------------------------------------------------- meio-campo: sebes em perspectiva e arvores que diminuem
for (ya, yb, esp) in [(126, 103, 1.0), (112, 99, 0.6)]:
    # sebe da borda esquerda ate perto da vila, mais fina ao longe
    for x in range(0, 140):
        t = x / 140; y = ya + (yb - ya) * t; e = esp + 0.8 * (1 - t)
        m = (np.abs(yy[:, x] - y) <= e / 2 + 0.3) & chao[:, x] & ~caminho[:, x]
        canvas[m, x] = IDX['D0' if y > 114 else 'E0']
        canvas[int(round(y - e / 2 - 0.6)), x] = IDX['D2' if y > 114 else 'E2'] if (x % 3 == 0 and not caminho[int(round(y - e / 2 - 0.6)), x]) else canvas[int(round(y - e / 2 - 0.6)), x]
for (tx, ty, tr) in ARV_MEDIAS:
    tronco = (np.abs(xx - tx) <= max(tr / 5, 0.5)) & (yy > ty - tr * 0.6) & (yy <= ty + 1)
    put(tronco, 'B1')
    cop = ((xx - tx) / tr) ** 2 + ((yy - (ty - tr * 1.2)) / (tr * 0.9)) ** 2 <= 1
    lit = cop & ((xx - tx) * (SUN[0] - tx) + (yy - ty + tr * 1.2) * (SUN[1] - ty) > 0)
    if tr >= 4.5:
        put(cop, 'G1'); put(lit, 'D2'); put(cop & ~np.roll(cop, -1, 0), 'G0')
    elif tr >= 3:
        put(cop, 'D0'); put(lit, 'D2')
    else:
        put(cop, 'E0'); put(lit, 'E2')
# flores do meio-campo: 1 px, densidade decrescente (continuidade do motivo)
for (y0, y1, dens, cores) in [(100, 114, 0.006, ['FP', 'S6']), (114, 133, 0.020, ['FP', 'S6', 'FW', 'X3', 'FB1', 'FV1']),
                              (133, 150, 0.035, ['FP', 'S6', 'FW', 'X3', 'FB1', 'FV1', 'S4'])]:
    rf = np.random.default_rng(y0)
    m = chao & ~caminho & (yy >= y0) & (yy < y1) & (rf.random((H, W)) < dens) & (sombra < 0.3)
    escolha = rf.integers(0, len(cores), (H, W))
    for k, c in enumerate(cores): put(m & (escolha == k), c)
# flores de 2 px (horizontal) na faixa 133-150
rf = np.random.default_rng(140)
for _ in range(70):
    x, y = int(rf.integers(0, W - 1)), int(rf.integers(136, 150))
    if caminho[y, x] or sombra[y, x] > 0.3: continue
    c = ['X3', 'FP', 'S6', 'FW', 'FB1', 'FV1'][rf.integers(0, 6)]
    canvas[y, x:x + 2] = IDX[c]

# ---------------------------------------------------------------- arvore (tronco, galhos, copa)
tronco = np.zeros((H, W), bool); tu = np.zeros((H, W))
for y in range(38, 158):
    cx = 262 + 2.0 * math.sin((y - 40) / 30)
    hw = 7.5 + max(0, y - 60) / 100 * 4.5 + (max(0, y - 146) ** 1.5) * 0.25
    hw += 1.2 * math.sin(y / 5.0) * (y > 150)
    for x in range(int(cx - hw - 1), int(cx + hw + 2)):
        if 0 <= x < W and abs(x - cx) <= hw:
            tronco[y, x] = True; tu[y, x] = (x - cx) / hw
def galho(p, q, r0, r1):
    global tronco
    a, b = np.array(p, float), np.array(q, float); ab = b - a
    t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / (ab @ ab), 0, 1)
    d = np.hypot(xx - (a[0] + t * ab[0]), yy - (a[1] + t * ab[1])); r = r0 + (r1 - r0) * t
    m = d <= r; perp = np.array([-ab[1], ab[0]]) / np.linalg.norm(ab)
    u = ((xx - (a[0] + t * ab[0])) * perp[0] + (yy - (a[1] + t * ab[1])) * perp[1]) / np.maximum(r, 0.5)
    if perp[0] > 0: u = -u
    tu[m & ~tronco] = u[m & ~tronco]; tronco |= m
galho((260, 74), (230, 38), 5, 2.5); galho((265, 70), (298, 28), 5.5, 3); galho((231, 40), (198, 30), 2.5, 1.2)
galho((262, 60), (268, 18), 4, 2.5)
bv = 0.45 - 0.35 * tu + 0.10 * ruido((6, 0.6), 61)
bv = np.where(tu < -0.72, 0.95, bv)                                     # recorte quente do lado do sol
quant(bv, ['B0', 'B1', 'B2', 'B3'], tronco)
# casca: estrias verticais deslocam para o proximo tom distinto
estria = tronco & (ruido((3, 0.5), 62) > 1.1) & (tu > -0.6)
ci = canvas.copy(); ordemB = [IDX[n] for n in ['B0', 'B1', 'B2', 'B3']]
for k in range(1, 4): canvas[estria & (ci == ordemB[k])] = ordemB[k - 1]
# raizes
for (rx0, ry0, rx1, ry1) in [(252, 153, 234, 159), (273, 153, 294, 159)]:
    galho((rx0, ry0), (rx1, ry1), 3, 1.5)
raiz = tronco & (yy > 152)
quant(bv, ['B0', 'B1', 'B2', 'B3'], raiz & ~(canvas == IDX['B3']))

# copa: blobs, sombreada contra a luz baixa (borda de baixo-esquerda translucida)
copa = np.zeros((H, W), bool); cv = np.zeros((H, W))
rc = np.random.default_rng(71)
blobs = [(212, 52, 11), (200, 36, 9), (224, 40, 12), (190, 30, 7)] + \
        [(int(rc.integers(214, 330)), int(rc.integers(-14, 52)), int(rc.integers(12, 22))) for _ in range(16)]
blobs.sort(key=lambda b: -b[2])
for (bx, by, br) in blobs:
    pert = br + 1.6 * ruido(1.2, bx * 7 + by)
    d = np.hypot(xx - bx, (yy - by) * 1.1)
    m = d <= pert
    nx, ny = (xx - bx) / br, (yy - by) / br
    lx, ly = SUN[0] - bx, SUN[1] - by; ll = math.hypot(lx, ly); lx, ly = lx / ll, ly / ll
    v = 0.40 + 0.28 * (nx * lx + ny * ly) - 0.15 * ny * (ny < 0)
    cv[m] = v[m]; copa |= m
copa &= yy < 72
cv += 0.15 * ruido(1.7, 72)                    # aglomerados de folhas (celula ~2-3 px)
borda_luz = copa & ~ndi.binary_erosion(copa, np.ones((3, 3))) & ((xx - 250) * -1 + (yy - 20) > 0)
cv[borda_luz] += 0.35
quant(cv, ['G0', 'G1', 'G2', 'O1', 'O2'], copa)
buracos = copa & (ruido(1.5, 73) > 2.0) & ndi.binary_erosion(copa, np.ones((5, 5)))
canvas[buracos] = CEU[buracos]
put(copa & ~np.roll(copa, -1, 0) & ~borda_luz, 'G0')

# flecha cravada no tronco, logo acima da cabeca (detalhe narrativo)
for (fx, fy, nome) in [(267, 91, 'B0'), (266, 90, 'P1'), (265, 90, 'P3'), (264, 89, 'P3'), (263, 89, 'P3'), (262, 88, 'P3'),
                       (261, 88, 'P3'), (260, 87, 'P3'), (259, 87, 'X3'), (258, 86, 'X3'), (259, 86, 'X2'), (258, 87, 'X2'),
                       (258, 88, 'X1'), (260, 86, 'X1')]:
    canvas[fy, fx] = IDX[nome]

# espada encostada no tronco, a direita
rect(289, 111, 291, 113, 'M3')                                     # pomo
rect(289, 113, 291, 119, 'B1'); rect(289, 113, 290, 119, 'B2')     # empunhadura de couro
rect(285, 119, 295, 121, 'M2'); rect(285, 119, 295, 120, 'M4'); canvas[119, 294] = IDX['M3']
for y in range(121, 159):
    x = 289 + (y - 121) // 19
    canvas[y, x] = IDX['M4']; canvas[y, x + 1] = IDX['M2']
canvas[159, 290] = IDX['M2']
ESPADA = np.zeros((H, W), bool); ESPADA[111:160, 284:296] = (canvas[111:160, 284:296] == IDX['M2']) | (canvas[111:160, 284:296] == IDX['M3']) | (canvas[111:160, 284:296] == IDX['M4']) | (canvas[111:160, 284:296] == IDX['B1']) | (canvas[111:160, 284:296] == IDX['B2'])

# ---------------------------------------------------------------- cavaleiro: ossos -> pecas -> sombreamento por peca
CAB = 15
J = {  # juntas (camada bones), em px da cena
    'topo': (255, 99), 'queixo': (255, 114), 'pescoco': (255, 119),
    'ombro_d': (240, 122), 'ombro_e': (270, 121),          # d = direito do cavaleiro (esquerda da tela)
    'cotovelo_d': (238, 134), 'pulso_d': (224, 133), 'mao_d': (222, 139),
    'cotovelo_e': (283, 137), 'pulso_e': (278, 150), 'mao_e': (275, 154),
    'meio_coluna': (252, 137), 'pelve': (255, 155),
    'quadril_d': (246, 151), 'joelho_d': (232, 137), 'tornozelo_d': (220, 161), 'pe_d': (214, 165),
    'quadril_e': (262, 152), 'joelho_e': (283, 157), 'tornozelo_e': (280, 170), 'pe_e': (287, 173),
}
LUZ = np.array([-0.70, -0.40, -0.50]); LUZ /= np.linalg.norm(LUZ)     # vem de tras, do lado do sol
FILL = np.array([0.45, -0.35, 0.82]); FILL /= np.linalg.norm(FILL)    # ceu atras do observador

RAMPA = {'aco': ['M1', 'M2', 'M3', 'M4', 'M5'], 'pano': ['X0', 'X1', 'X2', 'X3'], 'pele': ['K0', 'K1', 'K2', 'K3'],
         'cabelo': ['B0', 'B1', 'B2', 'B3'], 'couro': ['B0', 'B1', 'B2'], 'malha': ['M1', 'M2', 'M3']}
ESCURO = {'aco': 'M1', 'pano': 'X0', 'pele': 'K0', 'cabelo': 'B0', 'couro': 'B0', 'malha': 'M1'}
pecas = []   # (nome, material, mask, nx, ny, nz)

def capsula(nome, mat, a, b, r0, r1):
    a, b = np.array(a, float), np.array(b, float); ab = b - a
    t = np.clip(((xx - a[0]) * ab[0] + (yy - a[1]) * ab[1]) / (ab @ ab), 0, 1)
    qx, qy = a[0] + t * ab[0], a[1] + t * ab[1]; r = r0 + (r1 - r0) * t
    dx, dy = xx - qx, yy - qy; d = np.hypot(dx, dy); m = d <= r
    ux, uy = dx / r, dy / r; nz = np.sqrt(np.clip(1 - ux ** 2 - uy ** 2, 0, 1))
    pecas.append((nome, mat, m, ux, uy, nz))

def elipse(nome, mat, c, rx, ry, ang=0.0):
    ca, sa = math.cos(math.radians(ang)), math.sin(math.radians(ang))
    X, Y = xx - c[0], yy - c[1]; u = (X * ca + Y * sa) / rx; v = (-X * sa + Y * ca) / ry
    m = u * u + v * v <= 1; nz = np.sqrt(np.clip(1 - u * u - v * v, 0, 1))
    pecas.append((nome, mat, m, u * ca - v * sa, u * sa + v * ca, nz))

def tronco_corpo(nome, mat, y0, y1, larg):
    m = np.zeros((H, W), bool); ux = np.zeros((H, W)); uy = np.zeros((H, W))
    for y in range(y0, y1):
        f = (y - 119) / 36; cx = 255 - 3 * math.sin(math.pi * np.clip(f, 0, 1)); hw = larg(y)
        row = np.abs(xx[y] - cx) <= hw; m[y] = row
        ux[y] = (xx[y] - cx) / hw; uy[y] = 0.35 * (f - 0.35)
    nz = np.sqrt(np.clip(1 - ux ** 2 - uy ** 2, 0.02, 1))
    pecas.append((nome, mat, m, ux, uy, nz))

def larg_tronco(y):
    return float(np.interp(y, [119, 121, 126, 136, 144, 150, 157], [6, 12, 13, 12, 10.5, 12, 12]))

# elmo tirado, no chao ao lado da bota direita
elipse('elmo', 'aco', (204, 158), 5.6, 6.4, -12)
capsula('pluma', 'pano', (203, 151), (209, 149), 1.8, 1.4)
# perna esquerda (estendida, joelho caido para fora)
capsula('coxa_e', 'aco', J['quadril_e'], J['joelho_e'], 6.5, 5.2)
capsula('canela_e', 'aco', (283, 158), J['tornozelo_e'], 4.6, 3.8)
elipse('joelheira_e', 'aco', J['joelho_e'], 4.6, 4.0, 15)
capsula('pe_e', 'aco', J['tornozelo_e'], J['pe_e'], 3.3, 2.6)
# tronco: peitoral de aco em cima, sobreveste vermelha
tronco_corpo('peitoral', 'aco', 119, 127, larg_tronco)
tronco_corpo('sobreveste', 'pano', 124, 158, lambda y: larg_tronco(y) - (1 if y < 128 else 0))
tronco_corpo('cinto', 'couro', 145, 148, lambda y: larg_tronco(y))
capsula('gorjal', 'malha', (255, 115), (255, 121), 4.5, 5.5)
capsula('pescoco', 'pele', (255, 111), (255, 116), 3.2, 3.4)
elipse('cabeca', 'pele', (255, 106.5), 6.4, 7.6, 4)
# braco esquerdo (lado direito da tela): mao pousada na coxa
capsula('braco_e', 'aco', J['ombro_e'], J['cotovelo_e'], 4.2, 3.7)
elipse('cotoveleira_e', 'aco', J['cotovelo_e'], 3.6, 3.4)
capsula('antebraco_e', 'aco', J['cotovelo_e'], J['pulso_e'], 3.5, 3.0)
capsula('manopla_e', 'aco', J['pulso_e'], J['mao_e'], 3.4, 3.2)
# perna direita (joelho erguido, escorco: coxa vindo para a camera)
capsula('coxa_d', 'aco', J['quadril_d'], J['joelho_d'], 6.6, 5.2)
capsula('canela_d', 'aco', (232, 138), J['tornozelo_d'], 4.6, 3.6)
elipse('joelheira_d', 'aco', J['joelho_d'], 4.8, 4.2, -20)
capsula('pe_d', 'aco', J['tornozelo_d'], J['pe_d'], 3.3, 2.6)
# braco direito: cotovelo apoiado no joelho, antebraco cruzando a coxa, mao no elmo
capsula('braco_d', 'aco', J['ombro_d'], J['cotovelo_d'], 4.2, 3.7)
elipse('cotoveleira_d', 'aco', J['cotovelo_d'], 3.6, 3.4)
capsula('antebraco_d', 'aco', J['cotovelo_d'], J['pulso_d'], 3.5, 3.0)
capsula('manopla_d', 'aco', J['pulso_d'], J['mao_d'], 3.4, 3.2)
# ombreiras por cima dos bracos
elipse('ombreira_d', 'aco', (240, 123), 7.2, 6.0, -22)
elipse('ombreira_e', 'aco', (270, 122), 7.2, 6.0, 22)

dono = np.full((H, W), -1)
for i, p in enumerate(pecas): dono[p[2]] = i
CAV = dono >= 0

def sombrear(mat, nx, ny, nz):
    n = np.stack([nx, ny, nz], -1)
    dif = np.clip(n @ LUZ, 0, 1); fil = np.clip(n @ FILL, 0, 1)
    v = 0.12 + 0.45 * fil + 0.95 * dif + 0.10 * np.clip(-ny, 0, 1)
    if mat == 'aco':   # metal: contraste alto, brilho especular pontual do sol e reflexo do ceu nas faces de cima
        r = 2 * nz[..., None] * n - np.array([0, 0, 1.0]); spec = np.clip(r @ LUZ, 0, 1) ** 10
        v = v + 0.55 * spec + 0.25 * np.clip(-ny - 0.3, 0, 1)
    return v

DIST = {}
COTAS = {'aco': [0.22, 0.30, 0.30, 0.13, 0.05], 'pano': [0.14, 0.32, 0.38, 0.16], 'pele': [0.10, 0.33, 0.44, 0.13],
         'couro': [0.0, 0.6, 0.4], 'malha': [0.5, 0.4, 0.1], 'cabelo': [0.2, 0.4, 0.3, 0.1]}
for i, (nome, mat, m, nx, ny, nz) in enumerate(pecas):
    vis = dono == i
    v = sombrear(mat, nx, ny, nz)
    rampa = RAMPA[mat]
    # cota de tons por material (sem referencia: massa de sombra ~22-25%, meio-tom estreito, brilho pontual no aco)
    cota = COTAS[mat]
    larg_min = min(ndi.distance_transform_edt(vis).max() * 2, 99)
    if larg_min < 6:   # peca fina: no maximo 2 tons
        rampa = rampa[1:3] if len(rampa) > 2 else rampa; cota = [0.5, 0.5]
    vals = v[vis]; ordem_v = np.argsort(np.argsort(vals)) / max(len(vals) - 1, 1)
    lim = np.cumsum(cota)[:-1]; k = np.searchsorted(lim, ordem_v, side='right')
    ids = np.array([IDX[r] for r in rampa]); canvas[vis] = ids[k]
    if vis.sum() > 25:
        cnt = [int((canvas[vis] == IDX[r]).sum()) for r in rampa]
        DIST[nome] = {r: round(c / vis.sum(), 2) for r, c in zip(rampa, cnt)}

# cabelo: topo da cabeca (com franja irregular), cortado pela mascara da cabeca
cab_i = [k for k, p in enumerate(pecas) if p[0] == 'cabeca'][0]
cab_m = dono == cab_i
ang = math.radians(4)
yr = -(xx - 255) * math.sin(ang) + (yy - 106.5) * math.cos(ang)
franja = -3.6 + 0.8 * ((xx.astype(int) % 3) == 0)
cabelo = cab_m & ((yr < franja) | ((np.abs(xx - 255) > 5.0) & (yr < -1.5)))
nm = pecas[cab_i]
vcab = sombrear('pele', nm[3], nm[4], nm[5])
quant(np.clip(vcab * 0.85, 0, 1), RAMPA['cabelo'], cabelo)
# rosto (detalhes na mascara da cabeca, girados com a inclinacao)
def rot(px, py):
    X, Y = px - 255, py - 106.5
    return int(round(255 + X * math.cos(ang) - Y * math.sin(ang))), int(round(106.5 + X * math.sin(ang) + Y * math.cos(ang)))
for (px, py, nome) in [(-4, 0.5, 'K0'), (-3, 0.5, 'K0'), (2, 0.5, 'K0'), (3, 0.5, 'K0'),       # olhos fechados
                       (-4, -1.5, 'B1'), (-3, -1.5, 'B1'), (2, -1.5, 'B1'), (3, -1.5, 'B1'),   # sobrancelhas
                       (0.6, 3.0, 'K1'), (0.6, 3.8, 'K0'),                                     # nariz (sombra do lado oposto ao sol)
                       (-1, 5.5, 'K1'), (0, 5.5, 'K0'), (1, 5.5, 'K1'),                        # boca
                       (-6.3, 1.5, 'K1'), (6.3, 1.5, 'K1')]:                                   # orelhas
    qx, qy = rot(255 + px, 106.5 + py)
    if cab_m[qy, qx]: canvas[qy, qx] = IDX[nome]
# emblema dourado na sobreveste (cruz) e fivela
sob_i = [k for k, p in enumerate(pecas) if p[0] == 'sobreveste'][0]
sob_m = dono == sob_i
for (px, py, nome) in [(253, 130, 'S5'), (253, 131, 'S5'), (253, 132, 'S5'), (253, 133, 'S5'), (253, 134, 'S5'),
                       (251, 132, 'S5'), (252, 132, 'S5'), (254, 132, 'S5'), (255, 132, 'S5'), (252, 131, 'S6')]:
    if sob_m[py, px]: canvas[py, px] = IDX[nome]
cin_i = [k for k, p in enumerate(pecas) if p[0] == 'cinto'][0]
for (px, py) in [(251, 146), (252, 146)]:
    if dono[py, px] == cin_i: canvas[py, px] = IDX['S5']
# lamina das ombreiras e viseira do elmo
for nome_p, linha in [('ombreira_d', lambda X, Y: np.abs(Y - (126 + 0.35 * (X - 240))) < 0.55),
                      ('ombreira_e', lambda X, Y: np.abs(Y - (125 - 0.35 * (X - 270))) < 0.55),
                      ('elmo', lambda X, Y: (np.abs(Y - (157 - 0.2 * (X - 204))) < 0.55) & (np.abs(X - 205) < 4.0))]:
    k = [i for i, p in enumerate(pecas) if p[0] == nome_p][0]
    put((dono == k) & linha(xx, yy), 'M0')
elmo_k = [i for i, p in enumerate(pecas) if p[0] == 'elmo'][0]
put((dono == elmo_k) & (np.abs(xx - 206) < 0.6) & (yy > 158) & (yy < 163), 'M1')   # nervura central

# contorno interno entre pecas sobrepostas do mesmo material (aco sobre aco)
mat_de = np.array([p[1] for p in pecas])
cont_int = np.zeros((H, W), bool)
for dy, dx in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
    viz = np.roll(np.roll(dono, dy, 0), dx, 1)
    cont_int |= CAV & (viz >= 0) & (viz < dono) & (mat_de[np.clip(viz, 0, None)] == mat_de[np.clip(dono, 0, None)]) & (mat_de[np.clip(dono, 0, None)] == 'aco')
cont_int &= ~cabelo
put(cont_int, 'M1')

# contorno seletivo: lado do sol (esquerda/cima) = tom mais escuro do proprio material; resto = cor de contorno
fora = ~CAV
borda = CAV & (np.roll(fora, 1, 0) | np.roll(fora, -1, 0) | np.roll(fora, 1, 1) | np.roll(fora, -1, 1))
def pixel_perfect(b):
    b = b.copy()
    for y in range(1, H - 1):
        for x in range(1, W - 1):
            if not b[y, x]: continue
            h = b[y, x - 1] or b[y, x + 1]; v = b[y - 1, x] or b[y + 1, x]
            if h and v and not (b[y, x - 1] and b[y, x + 1]) and not (b[y - 1, x] and b[y + 1, x]):
                # canto em L: remove se os dois vizinhos do L continuam ligados pela diagonal
                if (b[y, x - 1] and b[y - 1, x] and not b[y - 1, x - 1]) or (b[y, x + 1] and b[y - 1, x] and not b[y - 1, x + 1]) or \
                   (b[y, x - 1] and b[y + 1, x] and not b[y + 1, x - 1]) or (b[y, x + 1] and b[y + 1, x] and not b[y + 1, x + 1]):
                    b[y, x] = False
    return b
borda = pixel_perfect(borda)
lado_sol = borda & (np.roll(fora, 1, 1) | np.roll(fora, 1, 0))   # vizinho de fora a esquerda ou acima
lado_sol &= ~(np.roll(fora, -1, 1) & ~np.roll(fora, 1, 1))
for i, p in enumerate(pecas):
    put(lado_sol & (dono == i), ESCURO[p[1]])
put(borda & ~lado_sol, 'OUT')
CONTORNO = borda

# ---------------------------------------------------------------- primeiro plano: grama alta e flores grandes por cima
rg = np.random.default_rng(91)
sobre_cav = np.zeros((H, W), bool)
def folha(x, y, alt, incl, sombra_local):
    rampa = ['G1', 'G2', 'G3', 'G5'] if sombra_local < 0.3 else ['G0', 'G1', 'G2', 'G3']
    for k in range(alt):
        px = int(round(x + incl * k * k / max(alt, 1))); py = y - k
        if 0 <= px < W and HZ <= py < H:
            t = k / max(alt - 1, 1); nome = rampa[min(3, int(t * 3.999))]
            canvas[py, px] = IDX[nome]
            if CAV[py, px]: sobre_cav[py, px] = True
for _ in range(260):   # folhas altas na borda de baixo (4-11 px), emoldurando
    x = int(rg.integers(0, W)); y = int(rg.integers(171, 181)); alt = int(rg.integers(4, 12))
    folha(x, min(y, H - 1), alt, rg.choice([-1.5, -0.8, 0.8, 1.5]), sombra[min(y, H - 1), x])
for _ in range(90):    # tufos afundando o contato do cavaleiro na grama
    x = int(rg.integers(206, 296)); y = int(rg.integers(160, 176))
    if CAV[max(y - 1, 0), x] or CAV[min(y + 1, H - 1), x]:
        folha(x, y, int(rg.integers(2, 4)), rg.choice([-0.5, 0.5]), 0.5)

FLORES = [('X2', 'X3'), ('S3', 'FP'), ('S5', 'S6'), ('FW', 'FW'), ('FV0', 'FV1'), ('FB0', 'FB1'), ('S4', 'S5')]
pts = []
for _ in range(2400):
    x, y = float(rg.uniform(0, W)), float(rg.uniform(150, 182))
    esp = 2.5 + (y - 150) / 32 * 5.5
    if all((x - a) ** 2 + (y - b) ** 2 > esp * esp for a, b in pts[-200:]): pts.append((x, y))
for (x, y) in pts:
    x, y = int(x), int(min(y, H - 1))
    if CAV[y, x] and y < 166: continue
    if caminho[y, x]: continue
    esc, cla = FLORES[rg.integers(0, len(FLORES))]
    sh = sombra[y, x] >= 0.3
    if y >= 168:     # flor grande: cruz de 5 px + miolo
        pet = [(0, -1), (-1, 0), (1, 0), (0, 1)]
        canvas[min(y + 1, H - 1), x] = IDX['G1']; canvas[min(y + 2, H - 1), x] = IDX['G1']
        for (dx, dy) in pet:
            if 0 <= x + dx < W and 0 <= y + dy < H:
                canvas[y + dy, x + dx] = IDX[esc if (sh or dx + dy > 0) else cla]
        canvas[y, x] = IDX['S6' if esc != 'S5' else 'S4']
    elif y >= 158:   # flor media: 2x2
        for (dx, dy) in [(0, 0), (1, 0), (0, 1), (1, 1)]:
            if x + dx < W and y + dy < H:
                canvas[y + dy, x + dx] = IDX[esc if (sh or dx + dy > 0) else cla]
        if y + 2 < H: canvas[y + 2, x] = IDX['G1']
    else:            # flor pequena: 2 px
        canvas[y, x] = IDX[esc if sh else cla]
        if x + 1 < W: canvas[y, x + 1] = IDX[esc]

# ---------------------------------------------------------------- limpeza: pixel solto em area plana acima do horizonte
# (fora das janelas do castelo, da vila e do sol, que sao detalhes intencionais de 1 px)
protegido = np.zeros((H, W), bool); protegido[14:57, 64:122] = True; protegido[83:99, 108:194] = True
protegido |= np.hypot(xx - SUN[0], yy - SUN[1]) <= 7
for _ in range(2):
    pad = np.pad(canvas, 1, mode='edge')
    viz = [pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
    iguais = np.all([v == viz[0] for v in viz], 0)
    solto = iguais & (canvas != viz[0]) & (yy < HZ) & ~protegido
    canvas[solto] = viz[0][solto]

# ---------------------------------------------------------------- saida
rgb = LUT[canvas]
Image.fromarray(rgb).save(OUT + 'cena.png')
Image.fromarray(rgb).resize((W * 4, H * 4), Image.NEAREST).save(OUT + 'cena_x4.png')

# overlay dos ossos (camada bones) sobre a cena, 4x
from PIL import ImageDraw
E = 4; ov = Image.fromarray(rgb).resize((W * E, H * E), Image.NEAREST).convert('RGB')
ov = Image.blend(ov, Image.new('RGB', ov.size, (0, 0, 0)), 0.35); d = ImageDraw.Draw(ov)
OSSOS = [('topo', 'queixo'), ('queixo', 'pescoco'), ('pescoco', 'meio_coluna'), ('meio_coluna', 'pelve'),
         ('ombro_d', 'pescoco'), ('pescoco', 'ombro_e'), ('ombro_d', 'cotovelo_d'), ('cotovelo_d', 'pulso_d'), ('pulso_d', 'mao_d'),
         ('ombro_e', 'cotovelo_e'), ('cotovelo_e', 'pulso_e'), ('pulso_e', 'mao_e'), ('pelve', 'quadril_d'), ('pelve', 'quadril_e'),
         ('quadril_d', 'joelho_d'), ('joelho_d', 'tornozelo_d'), ('tornozelo_d', 'pe_d'),
         ('quadril_e', 'joelho_e'), ('joelho_e', 'tornozelo_e'), ('tornozelo_e', 'pe_e')]
sc = lambda p: ((p[0] + .5) * E, (p[1] + .5) * E)
for a, b in OSSOS: d.line([sc(J[a]), sc(J[b])], fill=(0, 255, 255), width=2)
pts_acao = [J['pelve'], J['meio_coluna'], J['pescoco'], J['topo']]
d.line([sc(p) for p in pts_acao], fill=(255, 60, 200), width=3)                     # linha de acao
for k, p in J.items(): d.ellipse([sc(p)[0] - 4, sc(p)[1] - 4, sc(p)[0] + 4, sc(p)[1] + 4], outline=(255, 255, 0), width=2)
for (cx, cy) in [J['pelve'], J['pe_d'], (J['tornozelo_e'][0], J['tornozelo_e'][1] + 3), (262, 128), J['mao_e'], (250, 159)]:
    d.rectangle([sc((cx, cy))[0] - 6, sc((cx, cy))[1] - 6, sc((cx, cy))[0] + 6, sc((cx, cy))[1] + 6], outline=(255, 120, 0), width=2)
ov.crop((180 * E, 80 * E, 310 * E, 180 * E)).save(OUT + 'cena_ossos_x4.png')

# painel cor / silhueta preta / cinza (2x)
cinza = (0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]).astype(np.uint8)
sil = np.where(CAV | ESPADA, 0, 235).astype(np.uint8)
pan = np.concatenate([rgb, np.stack([sil] * 3, -1), np.stack([cinza] * 3, -1)], 1)
Image.fromarray(pan).resize((pan.shape[1] * 2, H * 2), Image.NEAREST).save(OUT + 'painel_x2.png')

np.save(OUT + '_mascara_cavaleiro.npy', CAV); np.save(OUT + '_tronco.npy', tronco); np.save(OUT + '_contorno.npy', CONTORNO)
np.save(OUT + '_dono.npy', dono); np.save(OUT + '_sombra.npy', sombra)
json.dump({'juntas': J, 'cab': CAB, 'paleta': {n: '%02x%02x%02x' % PAL[n] for n in NOMES},
           'pecas': [p[0] for p in pecas]}, open(OUT + '_dados.json', 'w'), ensure_ascii=False, indent=1)
print('cores na paleta mestre:', len(NOMES))
for k, v in DIST.items(): print(k, v)
json.dump(DIST, open(OUT + '_dist_tons.json', 'w'), indent=1)
