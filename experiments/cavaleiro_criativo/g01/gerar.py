"""Gerador da cena 'cavaleiro sob a árvore' (g01, roteiro V1) e das miniaturas dos 4 roteiros.

Uso: python -I gerar.py   (escreve miniaturas.png, cena.png, cena_x4.png e painel.png nesta pasta)
Tudo é pintado em índices de uma paleta mestre única; sombreamento calculado em float por peça e quantizado na rampa
da própria peça. Luz da cena: sol à direita e acima (padrão quebrado), filtrado pela copa em manchas.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

AQUI = os.path.dirname(os.path.abspath(__file__))
W, H = 320, 180
rng = np.random.default_rng(101)
LUZ = np.array([0.62, -0.50, 0.60]); LUZ = LUZ / np.linalg.norm(LUZ)   # x direita, y para baixo, z para a câmera
L2 = np.array([0.78, -0.62])

# ---------------------------------------------------------------- paleta mestre (62 cores)
PAL = {}
def rampa(nome, cores):
    PAL[nome] = [tuple(c) for c in cores]; return nome
rampa('out', [(28, 24, 48)])
rampa('ceu', [(86, 132, 196), (118, 162, 214), (156, 192, 226), (206, 214, 214)])
rampa('nuvem', [(170, 182, 212), (226, 206, 196), (250, 236, 212)])
rampa('colina', [(118, 152, 156), (150, 184, 160)])
rampa('castelo', [(150, 162, 184), (196, 200, 206)])
rampa('telhado', [(150, 128, 140), (184, 124, 96)])
rampa('prado', [(72, 122, 100), (92, 148, 104), (116, 170, 110)])
rampa('caminho', [(148, 120, 100), (188, 156, 116), (218, 190, 140)])
rampa('grama', [(18, 58, 62), (20, 92, 72), (28, 128, 84), (54, 168, 96), (150, 206, 96)])
rampa('folha', [(16, 44, 56), (24, 76, 66), (40, 112, 70), (96, 152, 64), (196, 192, 86)])
rampa('casca', [(36, 30, 46), (66, 48, 52), (92, 62, 54), (150, 100, 64), (204, 146, 82)])
rampa('aco', [(40, 46, 78), (70, 86, 120), (110, 130, 160), (164, 182, 204), (236, 236, 228)])
rampa('tabardo', [(70, 24, 46), (122, 34, 48), (168, 52, 50), (214, 96, 62)])
rampa('pele', [(98, 58, 58), (150, 94, 76), (214, 150, 112)])
rampa('ouro', [(226, 178, 76)])
for nome, cl, ce in [('f_verm', (220, 48, 56), (150, 28, 52)), ('f_lar', (244, 140, 40), (184, 84, 34)),
                     ('f_ama', (250, 214, 70), (196, 150, 40)), ('f_bra', (244, 240, 228), (178, 186, 200)),
                     ('f_vio', (156, 96, 206), (96, 60, 150)), ('f_ros', (240, 130, 170), (170, 74, 120)),
                     ('f_azul', (90, 140, 236), (50, 84, 170))]:
    rampa(nome, [ce, cl])
CORES = []; IDX = {}
for nome, cs in PAL.items():
    IDX[nome] = []
    for c in cs:
        if c not in CORES: CORES.append(c)
        IDX[nome].append(CORES.index(c))
def C(nome, i=0): return IDX[nome][i]
OUT = C('out')

can = np.full((H, W), C('ceu', 0), np.int32)
yy, xx = np.mgrid[0:H, 0:W]

# ---------------------------------------------------------------- utilitários
def mascara(fn):
    im = Image.new('L', (W, H), 0); fn(ImageDraw.Draw(im)); return np.array(im) > 0
def capsula(p, q, r):
    p, q = np.array(p, float), np.array(q, float); d = q - p; t = np.clip(((xx - p[0]) * d[0] + (yy - p[1]) * d[1]) / max(d @ d, 1e-6), 0, 1)
    return (xx - (p[0] + t * d[0])) ** 2 + (yy - (p[1] + t * d[1])) ** 2 <= r * r
def disco(c, r, ry=None):
    ry = ry or r; return ((xx - c[0]) / r) ** 2 + ((yy - c[1]) / ry) ** 2 <= 1
def poligono(pts): return mascara(lambda d: d.polygon([tuple(p) for p in pts], fill=1))
def blob_ruido(sigma, seed):
    r = np.random.default_rng(seed).random((H, W)); g = ndi.gaussian_filter(r, sigma); return (g - g.mean()) / g.std()

def normal_domo(m, R):
    e = ndi.distance_transform_edt(m); h = np.sqrt(np.clip(e / R, 0, 1)); h = ndi.gaussian_filter(h, 0.7)
    gy, gx = np.gradient(h); n = np.stack([-gx * R, -gy * R, np.ones_like(h)], -1)
    return n / np.linalg.norm(n, axis=-1, keepdims=True)

def pintar(m, nome, R=4, amb=0.22, sol=None, vies=0.0, contorno=True, silhueta=None, campo=None, spec=None):
    """Sombreia a peça m pela normal de domo (luz direcional), quantiza na rampa e aplica contorno seletivo."""
    if not m.any(): return
    ramp = IDX[nome]; n = len(ramp)
    if campo is None:
        lam = np.clip(normal_domo(m, R) @ LUZ, 0, 1)
        s = np.ones((H, W)) if sol is None else sol
        v = amb + (1 - amb) * lam * s + vies
    else:
        v = campo
    k = np.clip((v * n).astype(int), 0, n - 1)
    if spec is not None:
        k = np.where(spec & m, n - 1, k)
    can[m] = np.array(ramp)[k[m]]
    if contorno and n > 1:
        borda = m & ~ndi.binary_erosion(m)
        e = ndi.gaussian_filter(m.astype(float), 1.0); gy, gx = np.gradient(e)
        fora = -np.stack([gx, gy], -1); fora /= (np.linalg.norm(fora, axis=-1, keepdims=True) + 1e-9)
        para_luz = (fora @ L2) > 0.25
        if silhueta is not None:
            viz = ndi.binary_dilation(silhueta & ~m) & borda   # borda interna (contra outra peça)
        else:
            viz = np.zeros_like(m)
        can[borda & (para_luz | viz)] = ramp[0]
        can[borda & ~para_luz & ~viz] = OUT

# ---------------------------------------------------------------- céu e nuvens
HOR = 112
for y0, i in [(0, 0), (34, 1), (66, 2), (94, 3)]:
    can[y0:] = C('ceu', i)
for yb, i in [(34, 1), (66, 2), (94, 3)]:   # transição: 1 linha de xadrez largo (blocos 4 px) entre faixas
    y = yb - 1; can[y, (np.arange(W) // 4) % 2 == 0] = C('ceu', i)
def nuvem(cx, cy, larg, seed):
    r = np.random.default_rng(seed); m = np.zeros((H, W), bool)
    for _ in range(9):
        dx = r.uniform(-larg / 2, larg / 2); rr = r.uniform(3, 6) * (1 - abs(dx) / larg)
        m |= disco((cx + dx, cy - r.uniform(0, 3)), rr * 1.6, rr)
    m &= yy <= cy + 2
    v = 0.15 + np.clip(normal_domo(m, 5) @ LUZ, 0, 1) * 0.95
    pintar(m, 'nuvem', campo=v, contorno=False)
nuvem(40, 22, 40, 1); nuvem(120, 12, 34, 2); nuvem(160, 40, 22, 3)

# ---------------------------------------------------------------- colina (último plano) com castelo e vila
xs = np.arange(W)
pico = 96
dist = np.maximum(np.abs(xs - pico) - 36, 0)                      # platô onde assenta o castelo
perfil = HOR - (HOR - 52) * np.exp(-(dist / 34.0) ** 2) - 1.5 * np.sin(xs / 7.0) * np.exp(-(dist / 40.0) ** 2)
perfil[xs > 190] = np.minimum(perfil[xs > 190], HOR - 6 + 2 * np.sin(xs[xs > 190] / 13.0))   # ondulação baixa à direita
colina = yy >= perfil[None, :].astype(int)
crista = pico + 10 + (yy - 52) * 0.25 + 2 * np.sin(yy / 6.0)           # linha que separa lado de sombra (esq.) e luz (dir.)
can[colina] = C('colina', 0)
can[colina & (xx > crista)] = C('colina', 1)
can[colina & (xx > 175)] = C('colina', 1)

def torre(x0, x1, ytop, ybase, ameias=True, telhado=False):
    m = (xx >= x0) & (xx < x1) & (yy >= ytop) & (yy < ybase)
    lado_luz = xx >= x0 + (x1 - x0) * 0.55
    can[m] = C('castelo', 0); can[m & lado_luz] = C('castelo', 1)
    if ameias:
        for x in range(x0, x1, 2):
            can[ytop - 1, x] = C('castelo', 1 if x >= x0 + (x1 - x0) * 0.55 else 0)
    if telhado:
        cx = (x0 + x1 - 1) / 2; h = (x1 - x0) * 1.1
        t = (yy < ytop) & (yy >= ytop - h) & (np.abs(xx - cx) <= (yy - (ytop - h)) / h * (x1 - x0) / 2 + 0.5)
        can[t] = C('telhado', 0); can[t & (xx > cx)] = C('telhado', 1)
base_castelo = 56
torre(70, 134, 44, base_castelo)                      # muralha
torre(66, 74, 34, base_castelo, telhado=True)          # torre esquerda
torre(128, 136, 36, base_castelo, telhado=True)        # torre direita
torre(92, 108, 22, 46)                                 # torre de menagem
torre(108, 114, 30, 46, ameias=False, telhado=True)    # torre de escada
torre(80, 86, 38, 46)                                  # torreão interno
can[48:54, 99:102] = C('castelo', 0)                   # portão (sombra)
can[26:28, 96] = C('castelo', 0); can[26:28, 103] = C('castelo', 0)   # seteiras
can[16:22, 100] = C('castelo', 0); can[16:18, 101:104] = C('telhado', 1)   # mastro e bandeira

def casa(x0, larg, base, alt, seed):
    m = (xx >= x0) & (xx < x0 + larg) & (yy >= base - alt) & (yy < base)
    can[m] = C('castelo', 0); can[m & (xx >= x0 + larg * 0.5)] = C('castelo', 1)
    cx = x0 + (larg - 1) / 2; h = max(2, larg // 2)
    t = (yy < base - alt) & (yy >= base - alt - h) & (np.abs(xx - cx) <= (yy - (base - alt - h)) + 0.5) & (xx >= x0 - 1) & (xx <= x0 + larg)
    can[t] = C('telhado', 0); can[t & (xx > cx)] = C('telhado', 1)
r = np.random.default_rng(7)
for x0 in [34, 44, 52, 62, 72, 84, 118, 128, 138, 150]:
    casa(x0 + int(r.integers(-1, 2)), int(r.integers(6, 9)), HOR - int(r.integers(0, 3)) + (2 if x0 > 110 else 0), int(r.integers(3, 5)), x0)
casa(100, 6, HOR - 1, 9, 0)                           # igreja
can[HOR - 16:HOR - 10, 102] = C('telhado', 0)
for cx in [30, 58, 80, 113, 145, 160]:                # árvores da vila (massas, sem contorno)
    m = disco((cx, HOR - 3), 3.2, 2.6); can[m] = C('colina', 0); can[m & (xx > cx)] = C('prado', 0)

# ---------------------------------------------------------------- prado do meio e caminho
prado = yy >= HOR
nz = blob_ruido(5.0, 11) + 0.04 * (yy - HOR)                    # faixas largas; mais escuro ao se aproximar
can[prado] = C('prado', 2)
can[prado & (nz > 0.2)] = C('prado', 1)
can[prado & (nz > 1.3)] = C('prado', 0)
can[(yy >= HOR) & (yy < HOR + 2)] = C('prado', 0)   # sebe distante
# caminho: entra pela lateral esquerda e serpenteia até a vila
ts = np.linspace(0, 1, 400)
cxs = 104 - 34 * np.sin(ts * np.pi * 1.1) - 118 * ts ** 1.6
cys = HOR + 1 + 34 * ts ** 1.2
ws = 1.0 + 9.0 * ts ** 1.6
cam = np.zeros((H, W), bool)
for cx, cy, w in zip(cxs, cys, ws):
    cam |= disco((cx, cy), w + 0.5, max(0.8, w * 0.35))
cam &= yy >= HOR
can[cam] = C('caminho', 1)
sul = cam & ~ndi.binary_dilation(cam & ~np.roll(cam, 1, 0), iterations=1)
can[cam & (blob_ruido(1.2, 12) > 0.3)] = C('caminho', 2)
borda_cam = cam & ~ndi.binary_erosion(cam)
can[borda_cam & (yy > HOR + 8)] = C('caminho', 0)
# pares de flores pequenas no prado (2 px, sem chuvisco)
r = np.random.default_rng(21)
for _ in range(40):
    x = int(r.integers(0, W - 2)); y = int(r.integers(HOR + 4, 150))
    if not cam[y, x] and not cam[y, x + 1]:
        can[y, x:x + 2] = C(r.choice(['f_ama', 'f_bra', 'f_ros']), 0)

# ---------------------------------------------------------------- árvore (segundo plano, à direita)
TX = 262; TB = 158
troncal = np.zeros((H, W), bool)
for y in range(20, TB + 1):
    t = (y - 20) / (TB - 20)
    cx = TX + 4 * np.sin(t * 2.6) - 2
    meia = 8 + 3 * t + 60 * max(0, t - 0.86) ** 2
    troncal[y, int(cx - meia):int(cx + meia) + 1] = True
galhos = capsula((256, 60), (214, 40), 3.5) | capsula((268, 48), (300, 22), 4) | capsula((252, 80), (228, 70), 2.5)
arvore = troncal | galhos
sombra_copa_x = np.clip((xx - 246) / 20, 0, 1)            # lado direito do tronco recebe sol
# campo cilíndrico do tronco: normal pela posição horizontal na largura
e = ndi.distance_transform_edt(arvore)
gy, gx = np.gradient(ndi.gaussian_filter(arvore.astype(float), 2.5))
n = np.stack([-gx * 6, -gy * 6, np.ones((H, W)) * 0.6], -1); n /= np.linalg.norm(n, axis=-1, keepdims=True)
lam = np.clip(n @ LUZ, 0, 1)
manchas = blob_ruido(1.8, 31) > 0.85
v_tronco = 0.12 + 0.85 * lam * (0.55 + 0.45 * sombra_copa_x) + 0.18 * manchas
casca_tex = blob_ruido(0.8, 32)
v_tronco = v_tronco - 0.14 * ((np.sin(xx * 1.3 + casca_tex * 2) > 0.75) & (yy % 5 != 0))   # estrias verticais da casca
pintar(arvore, 'casca', campo=v_tronco, contorno=True, silhueta=None)

# copa: aglomerados de folhas, cada um com seu domo, de trás para a frente
copa = np.zeros((H, W), bool)
r = np.random.default_rng(41)
blobs = []
for _ in range(46):
    cx = r.uniform(178, 330); cy = r.uniform(-14, 62) - (cx - 178) * 0.12
    rr = r.uniform(7, 15)
    blobs.append((cy, cx, rr))
blobs += [(70, 214, 8), (66, 232, 9), (74, 196, 6), (40, 186, 10)]
for cy, cx, rr in sorted(blobs):
    m = disco((cx, cy), rr * 1.15, rr * 0.85)
    for _ in range(14):                                   # recorte de folhas na borda
        a = r.uniform(0, 2 * np.pi); m |= disco((cx + np.cos(a) * rr * 1.1, cy + np.sin(a) * rr * 0.8), 2.2, 1.6)
    copa |= m
    nn = normal_domo(m, rr * 0.8); l = np.clip(nn @ LUZ, 0, 1)
    v = 0.1 + 0.85 * l * (0.45 + 0.55 * np.clip((cx - 190) / 110, 0, 1)) + 0.1 * (blob_ruido(1.0, int(cx * 7)) > 0.9)
    k = np.clip((v * 5).astype(int), 0, 4)
    can[m] = np.array(IDX['folha'])[k[m]]
    bd = m & ~ndi.binary_erosion(m)
    can[bd & (yy > cy)] = C('folha', 0)
# buracos de céu dentro da copa
for (cx, cy) in [(232, 22), (276, 10), (300, 44), (210, 54)]:
    m = disco((cx, cy), 2.5, 1.8) & copa; can[m] = C('ceu', 2)

# ---------------------------------------------------------------- chão do primeiro plano (grama esmeralda + flores)
def linha_chao(x): return 148 + 4 * np.sin(x / 17.0) + 2 * np.sin(x / 5.3)
frente = yy >= linha_chao(xx)
sombra_arvore = (xx > 176 - (yy - 140) * 1.6 + 6 * np.sin(yy / 3.0)) & (yy >= 140)   # sombra da copa no chão (projetada para a esq.)
manchas_sol = blob_ruido(2.0, 51) > 0.9
nz1 = blob_ruido(1.4, 52); nz2 = blob_ruido(4.0, 53)
v = 0.5 + 0.18 * nz1 + 0.12 * nz2 + 0.08 * ((yy - 150) / 30)
som = sombra_arvore & ~manchas_sol
v = np.where(som, v - 0.42, v)
v = np.where(sombra_arvore & manchas_sol, v + 0.08, v)
kg = np.clip((v * 5).astype(int), 0, 4)
can[frente] = np.array(IDX['grama'])[kg[frente]]
# lâminas de grama (aglomerados verticais de 2-5 px, deslocando para o próximo tom distinto)
r = np.random.default_rng(61)
for _ in range(1400):
    x = int(r.integers(0, W)); y0 = int(r.integers(int(linha_chao(x)) - 2, H))
    lng = int(r.integers(2, 6)); d = 1 if r.random() < 0.5 else -1
    k = int(kg[min(y0, H - 1), x]) + d; k = int(np.clip(k, 0, 4))
    if k == 4 and not (manchas_sol[y0 % H, x] or not sombra_arvore[y0 % H, x]): k = 3
    for i in range(lng):
        y = y0 - i; xi = x + (i // 3) * (1 if x % 2 else -1)
        if 0 <= y < H and 0 <= xi < W: can[y, xi] = C('grama', k)
# contato e sombra projetada sob a árvore e as raízes
contato = disco((TX - 6, TB + 1), 26, 3.5) & (yy >= TB - 1)
can[contato & frente] = C('grama', 0)

# ---------------------------------------------------------------- cavaleiro (ponto focal), virado para a esquerda
sil = np.zeros((H, W), bool)
luz_k = np.clip(0.35 + 0.65 * (blob_ruido(1.6, 71) > 0.35), 0, 1)     # manchas de sol filtrado no corpo
pecas = {}
pecas['coxa_l'] = capsula((239, 154), (222, 155), 3.5)
pecas['canela_l'] = capsula((222, 155), (207, 155), 3.0)
pecas['pe_l'] = capsula((206, 156), (203, 150), 2.4)
pecas['espada'] = capsula((231, 160), (186, 161), 0.9)
pecas['guarda'] = capsula((232, 157), (232, 163), 0.8)
pecas['punho'] = capsula((233, 160), (237, 160), 0.8)
pecas['tronco'] = poligono([(236, 157), (248, 157), (250, 144), (250, 130), (247, 126), (240, 127), (237, 132), (238, 143)])
pecas['saia'] = poligono([(234, 149), (246, 149), (244, 157), (231, 157)])
pecas['cinto'] = poligono([(237, 146), (250, 146), (250, 148), (237, 148)])
pecas['gorjal'] = disco((243, 125), 4.2, 2.4)
pecas['coxa_r'] = capsula((240, 151), (225, 139), 3.8)
pecas['joelho'] = disco((224, 138), 3.0)
pecas['canela_r'] = capsula((224, 139), (216, 154), 3.0)
pecas['pe_r'] = capsula((215, 156), (208, 156), 2.3)
pecas['elmo'] = disco((243, 119), 4.6, 5.0) | capsula((246, 120), (247, 124), 2.4)
pecas['viseira'] = capsula((238, 115), (244, 113), 1.2)
pecas['rosto'] = poligono([(238, 117), (241, 117), (241, 123), (239, 123), (238, 121)])
pecas['pluma'] = capsula((246, 113), (252, 111), 1.4) | capsula((252, 111), (255, 114), 1.2)
pecas['ombreira'] = disco((243, 131), 4.6, 3.8)
pecas['braco'] = capsula((242, 132), (229, 137), 2.8)
pecas['cotovelo'] = disco((229, 137), 2.6)
pecas['antebraco'] = capsula((229, 137), (215, 131), 2.6)
pecas['manopla'] = disco((213, 130), 2.6, 2.2) | capsula((212, 129), (209, 127), 1.0)
mat = {'coxa_l': 'aco', 'canela_l': 'aco', 'pe_l': 'aco', 'espada': 'aco', 'guarda': 'aco', 'punho': 'casca',
       'tronco': 'tabardo', 'saia': 'tabardo', 'cinto': 'casca', 'gorjal': 'aco', 'coxa_r': 'aco', 'joelho': 'aco',
       'canela_r': 'aco', 'pe_r': 'aco', 'elmo': 'aco', 'viseira': 'aco', 'rosto': 'pele', 'pluma': 'tabardo',
       'ombreira': 'aco', 'braco': 'aco', 'cotovelo': 'aco', 'antebraco': 'aco', 'manopla': 'aco'}
for p in pecas.values(): sil |= p
buraco = ndi.binary_fill_holes(sil) & ~sil                     # fecha furos de 1-2 px (entre elmo, viseira e pluma)
lb, nb = ndi.label(buraco)
for i in range(1, nb + 1):
    if (lb == i).sum() <= 2: pecas['elmo'] |= lb == i; sil |= lb == i
# sombra de contato do corpo na grama (à esquerda, lado oposto à luz)
somb_k = (disco((228, 158), 26, 2.6) | disco((214, 157), 10, 2)) & ~sil & (yy >= 156)
can[somb_k & frente] = C('grama', 0)
for nome, m in pecas.items():
    mt = mat[nome]; R = 2.5 if nome in ('espada', 'guarda', 'punho', 'viseira', 'pluma') else 4
    spec = None
    if mt == 'aco' and nome not in ('espada', 'guarda'):
        nn = normal_domo(m, R); spec = (np.clip(nn @ LUZ, 0, 1) > 0.93) & (luz_k > 0.9) & ndi.binary_erosion(m)
    pintar(m, mt, R=R, amb=0.2, sol=luz_k, vies=0.05 if mt == 'aco' else 0.0, silhueta=sil, spec=spec)
    if nome == 'espada':
        can[m] = C('aco', 3); can[m & (yy == 161)] = C('aco', 1)
    if nome == 'punho':
        can[160, 237] = C('ouro')
# detalhes desenhados dentro das peças (recortados pela máscara de cada uma)
PROT = np.zeros((H, W), bool)
def ponto(nome, pts, cor):
    for x, y in pts:
        if pecas[nome][y, x]: can[y, x] = cor; PROT[y, x] = True
ponto('rosto', [(238, 119)], OUT)                                    # olho, olhando para a mão
ponto('rosto', [(238, 121), (239, 121)], C('pele', 0))               # boca/queixo em sombra
ponto('viseira', [(239, 114), (240, 114), (241, 113)], C('aco', 3))   # viseira levantada (aresta de luz)
ponto('elmo', [(245, 118), (245, 119), (245, 120)], C('aco', 1))     # respiros
ponto('tronco', [(242, 135), (243, 135), (244, 135), (243, 134), (243, 136), (243, 137), (243, 138)], C('ouro'))   # cruz no tabardo
ponto('cinto', [(240, 147)], C('ouro'))                              # fivela

# ---------------------------------------------------------------- detalhe narrativo: borboleta na ponta dos dedos
borb = {(207, 124): 'f_lar1', (208, 124): 'f_lar1', (210, 124): 'f_lar1', (211, 124): 'f_lar1',
        (207, 125): 'f_lar1', (208, 125): 'out', (209, 125): 'out', (210, 125): 'out', (211, 125): 'f_lar1',
        (208, 126): 'f_lar0', (209, 126): 'out', (210, 126): 'f_lar0', (206, 123): 'out', (212, 123): 'out'}
for (x, y), c in borb.items():
    can[y, x] = OUT if c == 'out' else C('f_lar', int(c[-1])); PROT[y, x] = True

# ---------------------------------------------------------------- flores do primeiro plano (por último: sobrepõem tudo)
FLORES = ['f_verm', 'f_lar', 'f_ama', 'f_bra', 'f_vio', 'f_ros', 'f_azul']
r = np.random.default_rng(81)
aglom = [(r.uniform(0, W), r.uniform(152, 190)) for _ in range(34)]
for (ax, ay) in aglom:
    cor_dom = r.choice(FLORES)
    for _ in range(int(r.integers(4, 11))):
        x = int(ax + r.normal(0, 9)); y = int(ay + r.normal(0, 4))
        if not (0 <= x < W - 4 and 0 <= y < H): continue
        if y < linha_chao(x) + 1: continue
        if sil[max(0, y - 3):y + 3, max(0, x - 2):x + 3].any() and y < 160: continue
        nome = cor_dom if r.random() < 0.7 else r.choice(FLORES)
        t = (y - 148) / 34                                        # mais perto (embaixo) = maior
        tam = 1 if t < 0.3 else (2 if t < 0.62 else 3)
        sombra = sombra_arvore[y, x] and not manchas_sol[y, x]
        cl, ce = C(nome, 1), C(nome, 0)
        haste = int(1 + tam * 1.5)
        for i in range(1, haste + 1):
            if y + i < H: can[y + i, x] = C('grama', 1)
        if tam == 1:
            can[y, x:x + 2] = ce if sombra else cl
            if not sombra: can[y, x + 1] = ce
        elif tam == 2:
            for dx, dy in [(0, -1), (-1, 0), (1, 0), (0, 1), (0, 0)]:
                can[y + dy, x + dx] = ce if (sombra or dx < 0 or dy > 0) else cl
            can[y, x] = C('f_ama', 1) if nome != 'f_ama' else C('f_lar', 0)
        else:
            for dx in range(-2, 3):
                for dy in range(-2, 2):
                    if abs(dx) + abs(dy) <= 2 and 0 <= y + dy < H:
                        can[y + dy, x + dx] = ce if (sombra or dx < 0 or dy > 0) else cl
            can[y - 1, x] = C('f_ama', 1) if nome != 'f_ama' else C('f_lar', 0)
            can[y - 1, x - 1] = C('f_ama', 0) if nome != 'f_ama' else C('f_lar', 0)
# folhas altas cortadas pela borda de baixo (câmera rente ao chão)
for x0, h, inc, k in [(6, 22, 0.25, 1), (14, 16, -0.2, 0), (296, 26, -0.3, 0), (308, 18, 0.15, 1), (150, 12, 0.2, 1), (88, 14, -0.15, 0)]:
    for i in range(h):
        x = int(round(x0 + inc * i)); y = H - 1 - i
        w = 2 if i < h * 0.6 else 1
        can[y, x:x + w] = C('grama', k)
        if k == 1 and w == 2: can[y, x + 1] = C('grama', 2)

# flores grandes rente à câmera (cortadas pela borda de baixo)
for (fx, fy, rr, nome) in [(22, 171, 3.4, 'f_bra'), (64, 176, 3.0, 'f_verm'), (121, 169, 2.6, 'f_vio'), (176, 177, 3.2, 'f_ama'),
                          (284, 172, 3.0, 'f_ros'), (312, 176, 3.4, 'f_azul'), (95, 165, 2.2, 'f_lar')]:
    for i in range(1, H - fy):
        can[fy + i, fx] = C('grama', 1); can[fy + i, fx + 1] = C('grama', 2) if i > 2 else C('grama', 1)
    p = disco((fx + 0.5, fy), rr, rr * 0.8)
    sombra = sombra_arvore[fy, fx] and not manchas_sol[fy, fx]
    lado = ((xx - fx) * 0.78 - (yy - fy) * 0.62) > -0.6
    can[p] = C(nome, 0); can[p & lado & (not sombra)] = C(nome, 1)
    bd = p & ~ndi.binary_erosion(p); can[bd & ~lado] = C(nome, 0)
    can[fy - 1:fy + 1, fx:fx + 2] = C('f_ama', 1) if nome != 'f_ama' else C('f_lar', 1)
    can[fy, fx] = C('f_ama', 0) if nome != 'f_ama' else C('f_lar', 0)

# ---------------------------------------------------------------- limpeza: pixel solto vira a cor mais comum dos vizinhos
PROT[14:30, 94:106] = True; PROT[158:163, 230:240] = True      # seteiras, mastro e bandeira; punho da espada
def limpar():
    p = np.pad(can, 1, constant_values=-1); viz = [p[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx]
    iso = np.all([v != can for v in viz], 0) & ~PROT
    for y, x in zip(*np.nonzero(iso)):
        vs = [int(v[y, x]) for v in viz if v[y, x] >= 0]; can[y, x] = max(set(vs), key=vs.count)
    return int(iso.sum())
print('pixels soltos limpos:', limpar(), limpar())

# ---------------------------------------------------------------- saída
img = np.array(CORES, np.uint8)[can]
Image.fromarray(img, 'RGB').save(os.path.join(AQUI, 'cena.png'))
Image.fromarray(img, 'RGB').resize((W * 4, H * 4), Image.NEAREST).save(os.path.join(AQUI, 'cena_x4.png'))
np.save(os.path.join(AQUI, 'silhueta_cavaleiro.npy'), sil)

# painel cor / silhueta preta / cinza do recorte do cavaleiro (6x)
x0, y0, x1, y1 = 196, 104, 262, 166
crop = img[y0:y1, x0:x1]
silp = np.where(sil[y0:y1, x0:x1, None], 0, 255).astype(np.uint8).repeat(3, -1)
cinza = (0.299 * img[..., 0] + 0.587 * img[..., 1] + 0.114 * img[..., 2]).astype(np.uint8)
gry = cinza[y0:y1, x0:x1, None].repeat(3, -1)
gfull = cinza[..., None].repeat(3, -1)
painel = np.concatenate([crop, np.full((y1 - y0, 2, 3), 255, np.uint8), silp, np.full((y1 - y0, 2, 3), 255, np.uint8), gry], 1)
Image.fromarray(painel).resize((painel.shape[1] * 6, painel.shape[0] * 6), Image.NEAREST).save(os.path.join(AQUI, 'painel.png'))
Image.fromarray(gfull).resize((W * 2, H * 2), Image.NEAREST).save(os.path.join(AQUI, 'cena_cinza_x2.png'))
print('cores na paleta:', len(CORES))
