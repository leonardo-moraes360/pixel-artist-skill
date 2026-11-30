"""Gerador paramétrico do ruivo (72x128, nativo): sólidos -> campo de sombra por seção transversal -> cota de tons
por peça -> detalhes -> contorno seletivo. Nenhum pixel é copiado da referência: a referência entra só como
distribuição de tons por peça (cota, skill §6) medida por `--medir-cotas` e gravada nos params.

Uso:
  python3 -I ruivo.py gerar params.json saida.png          # gera saida.png e saida_parts.npy (rótulo de peça)
  python3 -I ruivo.py medir-cotas params.json ref.png ref_mat.npy params_saida.json
"""
import sys, json, copy, math
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

W, H = 72, 128
MATS = ['cabelo', 'pele', 'camisa', 'faixa', 'cinto', 'calca', 'bota', 'contorno']

def lum(c): return 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

# ---------------------------------------------------------------- geometria (ordem = de trás para a frente)
# solid: cyl (eixo a->b; seção transversal medida na própria máscara), ell (elipsoide), flat (normal fixa)
DEFAULT = {
    'luz': [0.55, -0.55, 0.63],          # +x = direita do observador, -y = para cima (medida: alto à direita)
    'ambiente': 0.0,
    'occ': {'raio': 3.0, 'amp': 0.35}, 'proj': {'desloc': [-1, 1], 'amp': 0.45, 'larg': 2},
    'parts': [
        {'name': 'cachecol', 'mat': 'faixa', 'polys': [[(48, 62), (52, 63), (55, 69), (58, 74), (60, 79), (60, 86), (58, 91), (55, 89), (53, 84), (51, 79), (48, 72)]],
         'solid': {'t': 'cyl', 'a': (49, 63), 'b': (58, 90)}, 'folds': {'ang': 70, 'per': 4.0, 'amp': 0.25}},
        {'name': 'cabelo_tras', 'mat': 'cabelo', 'polys': [[(39, 12), (44, 11), (47, 16), (48, 21), (47, 26), (43, 27), (40, 22)]],
         'solid': {'t': 'cyl', 'a': (43, 11), 'b': (45, 27)}},
        {'name': 'manga_e', 'mat': 'camisa', 'polys': [[(21, 27), (26, 25), (28, 33), (27, 43), (26, 50), (20, 51), (16, 49), (16, 40), (18, 32)]],
         'solid': {'t': 'cyl', 'a': (23, 27), 'b': (21, 50)}, 'folds': {'ang': 0, 'per': 5.0, 'amp': 0.12}},
        {'name': 'mao_e', 'mat': 'pele', 'polys': [[(18, 49), (24, 49), (24, 55), (22, 58), (19, 57), (18, 53)]],
         'solid': {'t': 'cyl', 'a': (21, 49), 'b': (21, 58)}},
        {'name': 'perna_e', 'mat': 'calca', 'polys': [[(19, 55), (32, 55), (33, 70), (32, 84), (31, 95), (31, 100), (18, 101), (16, 95), (17, 80), (18, 65)]],
         'solid': {'t': 'cyl', 'a': (25, 55), 'b': (24, 100)}, 'folds': {'ang': 90, 'per': 5.0, 'amp': 0.15}},
        {'name': 'perna_d', 'mat': 'calca', 'polys': [[(31, 55), (48, 55), (50, 65), (52, 80), (54, 92), (53, 100), (41, 101), (39, 95), (37, 85), (34, 75), (32, 66)]],
         'solid': {'t': 'cyl', 'a': (40, 55), 'b': (47, 100)}, 'folds': {'ang': 85, 'per': 5.0, 'amp': 0.15}},
        {'name': 'punho_e', 'mat': 'faixa', 'polys': [[(18, 100), (31, 100), (30, 106), (19, 106)]], 'solid': {'t': 'cyl', 'a': (18, 103), 'b': (31, 103)}, 'listras': True},
        {'name': 'punho_d', 'mat': 'faixa', 'polys': [[(41, 100), (53, 100), (53, 106), (42, 106)]], 'solid': {'t': 'cyl', 'a': (41, 103), 'b': (53, 103)}, 'listras': True},
        {'name': 'cano_e', 'mat': 'bota', 'polys': [[(20, 106), (28, 106), (27, 116), (20, 116)]], 'solid': {'t': 'cyl', 'a': (24, 106), 'b': (24, 116)}},
        {'name': 'pe_e', 'mat': 'bota', 'polys': [[(17, 115), (28, 115), (29, 121), (28, 124), (12, 125), (11, 122), (14, 119)]], 'solid': {'t': 'ell', 'c': (21, 119), 'r': (9, 6)}},
        {'name': 'cano_d', 'mat': 'bota', 'polys': [[(45, 106), (52, 106), (52, 118), (46, 118)]], 'solid': {'t': 'cyl', 'a': (48, 106), 'b': (49, 118)}},
        {'name': 'pe_d', 'mat': 'bota', 'polys': [[(46, 117), (53, 117), (55, 121), (55, 126), (47, 126)]], 'solid': {'t': 'ell', 'c': (50, 121), 'r': (5, 6)}},
        {'name': 'tronco', 'mat': 'camisa', 'polys': [[(24, 27), (28, 23), (35, 25), (42, 22), (48, 26), (53, 30), (55, 38), (54, 48), (48, 51), (24, 52), (23, 40)]],
         'solid': {'t': 'cyl', 'a': (24, 38), 'b': (54, 38), 'eixo_vertical': True}, 'folds': {'ang': 75, 'per': 6.0, 'amp': 0.12}},
        {'name': 'faixa_peito', 'mat': 'faixa', 'polys': [], 'lines': [[[(26, 25), (28, 32), (31, 40), (34, 50)], 3], [[(27, 27), (33, 30), (41, 25)], 2]],
         'solid': {'t': 'flat', 'n': (0.25, -0.2, 0.95)}},
        {'name': 'cinto', 'mat': 'cinto', 'polys': [[(20, 51), (48, 50), (48, 55), (20, 56)], [(21, 55), (27, 55), (27, 83), (21, 83)], [(33, 55), (39, 55), (40, 84), (34, 84)]],
         'solid': {'t': 'flat', 'n': (0.2, -0.1, 0.97)}, 'padrao': True},
        {'name': 'manga_d', 'mat': 'camisa', 'polys': [[(48, 27), (54, 30), (58, 36), (61, 43), (61, 48), (56, 50), (50, 50), (46, 47), (46, 38)]],
         'solid': {'t': 'cyl', 'a': (50, 29), 'b': (57, 48)}, 'folds': {'ang': 20, 'per': 5.0, 'amp': 0.12}},
        {'name': 'braco_d', 'mat': 'pele', 'polys': [[(47, 47), (55, 47), (55, 50), (50, 55), (46, 60), (40, 60), (39, 55), (45, 51)]],
         'solid': {'t': 'cyl', 'a': (52, 48), 'b': (42, 58)}},
        {'name': 'cabelo_base', 'mat': 'cabelo', 'polys': [[(23, 5), (44, 5), (46, 20), (42, 26), (36, 26), (26, 24), (22, 15)]],
         'solid': {'t': 'ell', 'c': (35, 12), 'r': (12, 12)}},
        {'name': 'pescoco', 'mat': 'pele', 'polys': [[(28, 21), (35, 21), (35, 27), (28, 27)]], 'solid': {'t': 'cyl', 'a': (28, 24), 'b': (35, 24)}},
        {'name': 'rosto', 'mat': 'pele', 'polys': [[(26, 12), (38, 11), (39, 17), (38, 21), (35, 24), (31, 24), (27, 22), (26, 18)]],
         'solid': {'t': 'ell', 'c': (33, 15), 'r': (8, 10)}},
        {'name': 'cabelo', 'mat': 'cabelo', 'polys': [[(22, 6), (25, 3), (30, 2), (36, 2), (41, 4), (44, 7), (45, 11), (44, 15), (45, 20), (43, 22), (40, 17), (38, 12), (34, 10), (30, 11), (27, 13), (25, 17), (24, 21), (21, 19), (20, 14), (20, 10)]],
         'lines': [[[(24, 5), (22, 1)], 1], [[(33, 3), (34, 0)], 1], [[(40, 4), (43, 1)], 1], [[(21, 10), (18, 9)], 1], [[(21, 16), (19, 17)], 1],
                   [[(44, 9), (47, 8)], 1], [[(44, 14), (47, 15)], 1], [[(28, 12), (27, 17)], 1], [[(36, 11), (37, 15)], 1]],
         'solid': {'t': 'ell', 'c': (33, 9), 'r': (13, 10)}, 'mechas': [[(30, 3), (26, 9), (25, 15)], [(36, 3), (39, 8), (41, 14)], [(33, 4), (31, 9)]]},
    ],
    'rosto': {'olho_y': 15, 'olho_perto_x': 34, 'olho_longe_x': 28, 'nariz': (31, 19), 'boca': (31, 21)},
    'cotas': {}, 'contorno_mat': {}, 'contorno_luz': True,
}

def load_params(path):
    P = copy.deepcopy(DEFAULT)
    if path and path != '-':
        user = json.load(open(path))
        for k, v in user.items():
            if k == 'parts_override':
                for name, ov in v.items():
                    for p in P['parts']:
                        if p['name'] == name: p.update(ov)
            elif k == 'parts_add':   # peças novas: [[nome_da_peça_anterior, peça], ...] (entra logo depois dela)
                for after, part in v:
                    names = [q['name'] for q in P['parts']]
                    P['parts'].insert(names.index(after) + 1, part)
            else: P[k] = v
    if 'parts_override' in (user if path and path != '-' else {}) and 'parts_add' in user:
        for name, ov in user['parts_override'].items():   # override também vale para peças adicionadas
            for p in P['parts']:
                if p['name'] == name: p.update(ov)
    return P

def mask_of(part):
    m = Image.new('1', (W, H), 0); d = ImageDraw.Draw(m)
    for poly in part.get('polys', []): d.polygon([tuple(p) for p in poly], fill=1)
    for pts, w in part.get('lines', []):
        d.line([tuple(p) for p in pts], fill=1, width=w)
    return np.array(m, bool)

# ---------------------------------------------------------------- campo de sombra
def section_u(mask, a, b):
    """posição na seção transversal: -1 (borda do lado -q) .. +1 (borda +q), medida na máscara ao longo de q."""
    a, b = np.array(a, float), np.array(b, float)
    d = (b - a) / (np.linalg.norm(b - a) + 1e-9); q = np.array([-d[1], d[0]])
    u = np.zeros(mask.shape); ys, xs = np.nonzero(mask)
    for y, x in zip(ys, xs):
        wp = wm = 0.0
        for sgn in (1, -1):
            s = 0.5
            while True:
                px, py = x + sgn * q[0] * s, y + sgn * q[1] * s
                ix, iy = int(round(px)), int(round(py))
                if not (0 <= ix < W and 0 <= iy < H and mask[iy, ix]): break
                s += 0.5
            if sgn == 1: wp = s
            else: wm = s
        u[y, x] = (wm - wp) / (wm + wp)
    return u, q, d

def field(part, mask, L):
    s = part['solid']; ys, xs = np.nonzero(mask)
    n = np.zeros(mask.shape + (3,))
    if s['t'] == 'cyl':
        u, q, d = section_u(mask, s['a'], s['b'])
        uu = np.clip(u, -0.98, 0.98)
        k = s.get('k', 1.0)
        up = np.sign(uu) * np.abs(uu) ** k
        nz = np.sqrt(np.clip(1 - up ** 2, 0, 1))
        n[..., 0] = up * q[0]; n[..., 1] = up * q[1]; n[..., 2] = nz
        if 'tilt' in s:  # inclinação ao longo do eixo (topo do ombro voltado para cima)
            n[..., 0] += s['tilt'] * d[0]; n[..., 1] += s['tilt'] * d[1]
    elif s['t'] == 'cabeca':
        n = loomis_normals(field.Lm, planos=s.get('planos', True))
    elif s['t'] == 'ell':
        cx, cy = s['c']; rx, ry = s['r']
        X = (np.arange(W)[None] - cx) / rx; Y = (np.arange(H)[:, None] - cy) / ry
        X = np.clip(X, -0.98, 0.98); Y = np.clip(Y, -0.98, 0.98)
        n[..., 0] = X; n[..., 1] = Y; n[..., 2] = np.sqrt(np.clip(1 - X ** 2 - Y ** 2, 0.04, 1))
    else:
        n[..., :] = np.array(s['n'], float)
    n /= np.linalg.norm(n, axis=-1, keepdims=True) + 1e-9
    sh = 1 - np.clip((n * np.array(L)).sum(-1), 0, 1)
    if s.get('grad'):   # peça plana: gradiente fraco no sentido da luz (sem ele, a cota cai em ordem de varredura = listras)
        sh = sh - s['grad'] * (np.arange(W)[None] * L[0] + np.arange(H)[:, None] * L[1])
    f = part.get('folds')
    if f:
        ang = math.radians(f['ang']); v = np.array([math.cos(ang), math.sin(ang)])
        # dobras: modulação ATRAVÉS da direção da dobra (as dobras correm na direção ang)
        perp = np.array([-v[1], v[0]])
        coord = np.arange(W)[None] * perp[0] + np.arange(H)[:, None] * perp[1]
        sh = sh + f['amp'] * np.sin(2 * math.pi * coord / f['per'] + f.get('fase', 0))
    return sh

# ---------------------------------------------------------------- cabeça por construção Loomis (skill 0.11.0)
# Uma rotação declarada (giro em torno do eixo vertical, inclinação em torno do horizontal, torção no plano da tela).
# Esfera do crânio (raio r) com a metade de baixo alongada até o queixo (fator mand); latitude 0 = linha da sobrancelha.
def _rot(Lm):
    g, i, t = [math.radians(Lm.get(k, 0)) for k in ('giro', 'incl', 'torcao')]
    Ry = np.array([[math.cos(g), 0, -math.sin(g)], [0, 1, 0], [math.sin(g), 0, math.cos(g)]])   # giro > 0: rosto para a esquerda do observador
    Rx = np.array([[1, 0, 0], [0, math.cos(i), -math.sin(i)], [0, math.sin(i), math.cos(i)]])     # incl > 0: queixo para baixo
    Rz = np.array([[math.cos(t), -math.sin(t), 0], [math.sin(t), math.cos(t), 0], [0, 0, 1]])
    return Rz @ Rx @ Ry

def loomis_point(Lm, lon, lat):
    """(lon, lat) em graus no referencial da cabeça -> (x, y, visível) na tela."""
    lo, la = math.radians(lon), math.radians(lat)
    h = np.array([math.cos(la) * math.sin(lo), math.sin(la), math.cos(la) * math.cos(lo)])
    n = _rot(Lm) @ h
    cx, cy = Lm['c']; r = Lm['r']; ry = r * (Lm.get('mand', 1.25) if n[1] > 0 else 1.0)
    return cx + r * n[0], cy + ry * n[1], n[2] > 0

def loomis_normals(Lm, planos=True):
    """normal por pixel de UMA superfície (esfera + mandíbula), com os planos do rosto como deslocamentos suaves
    no referencial da cabeça (órbita, ponte e asas do nariz, sob o nariz, sob o lábio, maçã, mandíbula)."""
    cx, cy = Lm['c']; r = Lm['r']; mand = Lm.get('mand', 1.25)
    X = (np.arange(W)[None] - cx) / r + 0 * np.arange(H)[:, None]
    Y = (np.arange(H)[:, None] - cy) / np.where(np.arange(H)[:, None] > cy, r * mand, r) + 0 * np.arange(W)[None]
    rr = np.sqrt(X ** 2 + Y ** 2); k = np.where(rr > 0.97, 0.97 / (rr + 1e-9), 1.0); X, Y = X * k, Y * k
    Z = np.sqrt(np.clip(1 - X ** 2 - Y ** 2, 0, 1))
    n = np.stack([X, Y, Z], -1)
    R = _rot(Lm); h = n @ R            # tela -> cabeça (R ortonormal: R^T aplicado a vetores-linha)
    if planos:
        lon = np.degrees(np.arctan2(h[..., 0], h[..., 2])); lat = np.degrees(np.arcsin(np.clip(h[..., 1], -1, 1)))
        P = Lm.get('planos', {}); el, ela = P.get('olho_lon', 26), P.get('olho_lat', 12); nl = P.get('nariz_lat', 37); ml = P.get('boca_lat', 55)
        g = lambda v, m, s: np.exp(-((v - m) / s) ** 2)
        d = np.zeros_like(h)
        orb = g(lat, ela - 4, 9) * g(np.abs(lon), el, 14)                         # órbita recuada: face voltada para baixo
        d[..., 1] += P.get('k_orbita', 0.5) * orb
        nar = g(lon, 0, 8) * (lat > ela - 5) * (lat < nl + 3)                      # nariz: asas viram para os lados
        d[..., 0] += P.get('k_nariz', 0.6) * nar * np.tanh(lon / 4)
        d[..., 1] += P.get('k_sob', 0.6) * g(lat, nl + 5, 4) * g(lon, 0, 12)       # sombra sob o nariz
        d[..., 1] += P.get('k_sob', 0.6) * 0.7 * g(lat, ml + 7, 4) * g(lon, 0, 14) # sob o lábio
        d[..., 1] -= P.get('k_maca', 0.3) * g(lat, (ela + ml) / 2, 10) * g(np.abs(lon), 40, 15)   # maçã acesa
        d[..., 1] += P.get('k_mand', 0.5) * np.clip((lat - 70) / 20, 0, 1)        # face de baixo da mandíbula
        h = h + d
        h /= np.linalg.norm(h, axis=-1, keepdims=True) + 1e-9
    return h @ R.T

def loomis_lines(Lm):
    """linhas de construção projetadas (para o painel): contorno, linha de centro, sobrancelha, base do nariz, queixo."""
    P = Lm.get('planos', {}); out = {}
    out['centro'] = [loomis_point(Lm, 0, la) for la in range(-90, 91, 6)]
    out['sobrancelha'] = [loomis_point(Lm, lo, 0) for lo in range(-90, 91, 6)]
    out['olhos'] = [loomis_point(Lm, lo, P.get('olho_lat', 12)) for lo in range(-90, 91, 6)]
    out['nariz'] = [loomis_point(Lm, lo, P.get('nariz_lat', 37)) for lo in range(-90, 91, 6)]
    for lo in (70, -70):   # plano lateral: meridiano visível do lado para onde a cabeça NÃO gira (orelha)
        pts = [loomis_point(Lm, lo, la) for la in range(-60, 61, 6)]
        if sum(v for _, _, v in pts) > len(pts) / 2: out['lateral'] = pts
    out['queixo'] = [loomis_point(Lm, 0, 90)]
    return out

# ---------------------------------------------------------------- cotas
def quota_assign(sh, vis, tones):
    """tones = [[cor, frac], ...] do mais claro ao mais escuro; atribui por posto do campo."""
    ys, xs = np.nonzero(vis); out = {}
    if len(ys) == 0: return out
    order = np.argsort(sh[ys, xs], kind='stable')
    fr = np.array([t[1] for t in tones], float); fr = fr / fr.sum()
    cuts = np.round(np.cumsum(fr) * len(order)).astype(int)
    k = 0
    for i, idx in enumerate(order):
        while k < len(cuts) - 1 and i >= cuts[k]: k += 1
        out[(ys[idx], xs[idx])] = tuple(tones[k][0])
    return out

def ramp_sorted(tones):
    cols = []
    for c, _ in tones:
        if tuple(c) not in cols: cols.append(tuple(c))
    return sorted(cols, key=lambda c: -lum(c))

def shift(col, ramp, steps):
    """desloca na rampa ordenada por luminância para o próximo tom distinto (skill §6, regra do deslocamento)."""
    if col not in ramp: return col
    i = ramp.index(col); j = int(np.clip(i + steps, 0, len(ramp) - 1)); return ramp[j]

# ---------------------------------------------------------------- composição
def render(P):
    parts = P['parts']; L = np.array(P['luz'], float); L /= np.linalg.norm(L)
    field.Lm = P.get('loomis')
    masks = [mask_of(p) for p in parts]
    label = np.full((H, W), -1)
    for i, m in enumerate(masks): label[m] = i
    img = np.zeros((H, W, 4), np.uint8)
    ramps = {}
    for i, p in enumerate(parts):
        vis = label == i
        if not vis.any(): continue
        Lp = np.array(p.get('luz', L), float); Lp /= np.linalg.norm(Lp)   # luz medida por peça, quando a ficha diverge
        sh = field(p, masks[i], Lp)
        # oclusão e sombra projetada por peças da frente (desenhadas depois) que tocam esta
        front = label > i
        if front.any():
            dist = ndi.distance_transform_edt(~front)
            occ = P['occ']['amp'] * np.clip(1 - (dist - 1) / P['occ']['raio'], 0, 1)
            sh = sh + np.where(vis, occ, 0)
            dx, dy = P['proj']['desloc']
            cast = np.zeros_like(front)
            for k in range(1, P['proj']['larg'] + 1):
                cast |= np.roll(np.roll(front, dy * k, 0), dx * k, 1)
            sh = sh + np.where(vis & cast & ~front, P['proj']['amp'], 0)
        tones = P['cotas'].get(p['name']) or P['cotas'].get('mat:' + p['mat'])
        if not tones: tones = [[(200, 0, 200), 1.0]]
        ramps[i] = ramp_sorted(tones)
        for (y, x), c in quota_assign(sh, vis, tones).items(): img[y, x] = (*c, 255)
    details(P, parts, label, img, ramps)
    outline(P, parts, label, img, ramps)
    return img, label

def put(img, x, y, c):
    if 0 <= x < W and 0 <= y < H and img[y, x, 3]: img[y, x, :3] = c

def line_px(pts):
    m = Image.new('1', (W, H), 0); ImageDraw.Draw(m).line([tuple(p) for p in pts], fill=1, width=1); return np.array(m, bool)

def details(P, parts, label, img, ramps):
    idx = {p['name']: i for i, p in enumerate(parts)}
    for i, p in enumerate(parts):
        vis = label == i; r = ramps.get(i)
        if r is None: continue
        for pts, k in p.get('dobras', []):   # dobra de tecido: k degraus mais escuro na rampa ordenada por luminância
            for y, x in zip(*np.nonzero(line_px(pts) & vis)): img[y, x, :3] = shift(tuple(img[y, x, :3]), r, k)
        if p.get('linha'):   # linha interna: borda da peça contra peças de trás (desenhadas antes)
            ln = p['linha']; behind = (label >= 0) & (label < i)
            if ln.get('contra'): behind = np.isin(label, [idx[n] for n in ln['contra'] if n in idx])
            nb = np.zeros_like(vis)
            for dy, dx in ln.get('dirs', [(0, 1), (0, -1), (1, 0), (-1, 0)]):
                nb |= np.roll(np.roll(behind, -dy, 0), -dx, 1)
            c = tuple(ln['cor']) if 'cor' in ln else r[-1]
            for y, x in zip(*np.nonzero(vis & nb)): img[y, x, :3] = c
        if p.get('mechas_auto'):   # mechas: curvas da raiz até cada ponta de tufo do polígono (casca do cabelo)
            ma = p['mechas_auto']; rx, ry = ma['raiz']; Lv = np.array(P['luz'][:2], float); Lv /= np.linalg.norm(Lv)
            poly = p['polys'][0]; cx = np.mean([q[0] for q in poly]); cy = np.mean([q[1] for q in poly])
            dist = [math.hypot(q[0] - cx, q[1] - cy) for q in poly]
            tips = [poly[j] for j in range(len(poly)) if dist[j] >= dist[j - 1] and dist[j] >= dist[(j + 1) % len(poly)]]
            dark = np.zeros_like(vis); lit = np.zeros_like(vis)
            for tx, ty in tips:
                mx, my = (rx + tx) / 2, (ry + ty) / 2 + ma.get('queda', 2)   # controle abaixo do meio: a mecha cai
                pts = [((1 - t) ** 2 * rx + 2 * (1 - t) * t * mx + t * t * tx, (1 - t) ** 2 * ry + 2 * (1 - t) * t * my + t * t * ty)
                       for t in np.linspace(ma.get('t0', 0.35), 1, 12)]
                m = line_px([(round(x), round(y)) for x, y in pts]) & vis; dark |= m
                lit |= np.roll(np.roll(m, -int(round(Lv[1])), 0), -int(round(Lv[0])), 1) & vis
            for y, x in zip(*np.nonzero(lit & ~dark)): img[y, x, :3] = shift(tuple(img[y, x, :3]), r, -ma.get('k_luz', 1))
            for y, x in zip(*np.nonzero(dark)): img[y, x, :3] = shift(tuple(img[y, x, :3]), r, ma.get('k', 2))
        if p.get('mechas'):   # mechas do cabelo: um degrau mais escuro ao longo de curvas da raiz para fora
            for pts in p['mechas']:
                for y, x in zip(*np.nonzero(line_px(pts) & vis)): img[y, x, :3] = shift(tuple(img[y, x, :3]), r, 2)
        if p.get('listras'):  # punho: listras vermelho/claro em tijolinho 2x1
            ys, xs = np.nonzero(vis); y0 = ys.min()
            light = (241, 214, 202); red = r[min(2, len(r) - 1)]; dark = r[-1]
            for y, x in zip(ys, xs):
                row = y - y0
                if row in (0, 5): img[y, x, :3] = dark
                elif row in (2, 3): img[y, x, :3] = light if (x // 2 + row) % 2 == 0 else red
                else: img[y, x, :3] = red if row == 1 else shift(red, r, 1)
        if p.get('padrao'):   # cinto: borda vermelha, miolo laranja tracejado
            er = ndi.binary_erosion(vis)
            ys, xs = np.nonzero(vis)
            for y, x in zip(ys, xs):
                if not er[y, x]: img[y, x, :3] = r[-2] if len(r) > 1 else r[-1]
                elif (y // 2 + x) % 4 == 0: img[y, x, :3] = shift(tuple(img[y, x, :3]), r, 1)
    # rosto (marcos de Loomis: olhos na metade da cabeça, nariz na metade olhos-queixo, boca a 1/3 nariz-queixo)
    if 'rosto' in idx and P.get('loomis'):
        Lm = P['loomis']; Pp = Lm.get('planos', {}); F = P.get('rosto', {})
        dark = (16, 12, 24); iris = (49, 81, 92); lash = (89, 16, 35)
        el, ela = Pp.get('olho_lon', 26), Pp.get('olho_lat', 12)
        for lon, perto in ((el, True), (-el, False)):
            x, y, vis = loomis_point(Lm, lon, ela); x, y = int(round(x)), int(round(y))
            if not vis: continue
            if perto:
                put(img, x - 1, y, dark); put(img, x, y, iris); put(img, x + 1, y, (112, 186, 180))
                if F.get('cilios', False): put(img, x - 1, y - 1, lash); put(img, x, y - 1, lash)
            else:
                put(img, x, y, dark)
                if F.get('iris_longe', False): put(img, x + 1, y, iris)
        x, y, _ = loomis_point(Lm, Pp.get('nariz_lon', 6), Pp.get('nariz_lat', 37)); put(img, int(round(x)), int(round(y)), (227, 120, 111))
        x, y, _ = loomis_point(Lm, 0, Pp.get('boca_lat', 55)); put(img, int(round(x)), int(round(y)), (196, 82, 89)); put(img, int(round(x)) + 1, int(round(y)), (227, 120, 111))
    elif 'rosto' in idx:
        F = P['rosto']; ey = F['olho_y']; dark = (16, 12, 24); iris = (49, 81, 92); lash = (89, 16, 35)
        xn, xf = F['olho_perto_x'], F['olho_longe_x']
        if F.get('cilios', True):
            for x in (xn - 1, xn, xn + 1): put(img, x, ey - 1, lash)
            put(img, xf, ey - 1, lash)
        put(img, xn, ey, iris); put(img, xn + 1, ey, (112, 186, 180)); put(img, xn - 1, ey, dark)
        put(img, xf, ey + F.get('olho_longe_dy', 0), dark)
        if F.get('iris_longe', True): put(img, xf + 1, ey, iris)
        nx, ny = F['nariz']; put(img, nx, ny, (238, 156, 140)); put(img, nx - 1, ny, (227, 120, 111))
        bx, by = F['boca']; put(img, bx, by, (196, 82, 89)); put(img, bx + 1, by, (227, 120, 111))

def outline(P, parts, label, img, ramps):
    alpha = img[..., 3] > 0
    out = img.copy()
    Lv = np.array(P['luz'])
    for y, x in zip(*np.nonzero(alpha)):
        nb = [(dx, dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)) if not (0 <= x + dx < W and 0 <= y + dy < H and alpha[y + dy, x + dx])]
        if not nb: continue
        i = label[y, x]; p = parts[i]; r = ramps.get(i, [(16, 12, 24)])
        # borda voltada para a luz: tom mais escuro da rampa do material (contorno seletivo); senão, cor de contorno
        lit = any(dx * Lv[0] + dy * Lv[1] > 0.3 for dx, dy in nb)
        oc = tuple(P['contorno_mat'].get(p['mat'], (16, 12, 24)))
        if lit and P.get('contorno_luz', True): out[y, x, :3] = r[-1] if p['mat'] != 'cabelo' else r[max(0, len(r) - 3)]
        else: out[y, x, :3] = oc
    img[:] = out

# ---------------------------------------------------------------- medição de cotas na referência
def medir_cotas(P, ref_png, ref_mat_npy):
    ref = np.array(Image.open(ref_png).convert('RGBA')); rgb = ref[..., :3]; al = ref[..., 3] > 0
    rmat = np.load(ref_mat_npy)
    er = ndi.binary_erosion(al)   # fora a borda (contorno)
    masks = [mask_of(p) for p in P['parts']]
    label = np.full((H, W), -1)
    for i, m in enumerate(masks): label[m] = i
    cotas = {}
    for i, p in enumerate(P['parts']):
        k = MATS.index(p['mat'])
        sel = (label == i) & er & (rmat == k)
        if p.get('cota_caixa'):                            # peça escondida/pequena: cota medida numa caixa da referência
            x0, y0, x1, y1 = p['cota_caixa']; bx = np.zeros_like(sel); bx[y0:y1, x0:x1] = True; sel = bx & al & (rmat == k)
        if sel.sum() < 8: sel = er & (rmat == k)          # peça pequena: distribuição do material inteiro
        cols, cnt = np.unique(rgb[sel].reshape(-1, 3), axis=0, return_counts=True)
        cm = P.get('cota_min', {}); fmin = cm.get(p['name'], cm.get('*', 0.03)) if isinstance(cm, dict) else cm
        keep = cnt >= max(2, fmin * cnt.sum())            # tons raros (< 3% por padrão) saem: ruído de JPEG ou detalhe
        cols, cnt = cols[keep], cnt[keep]
        o = np.argsort([-lum(c) for c in cols])
        cotas[p['name']] = [[[int(v) for v in cols[j]], round(float(cnt[j] / cnt.sum()), 3)] for j in o]
    for k, m in enumerate(MATS):
        sel = er & (rmat == k)
        cols, cnt = np.unique(rgb[sel].reshape(-1, 3), axis=0, return_counts=True)
        o = np.argsort([-lum(c) for c in cols])
        cotas['mat:' + m] = [[[int(v) for v in cols[j]], round(float(cnt[j] / cnt.sum()), 3)] for j in o if cnt[j] >= 3]
    # cor de contorno por material: cor escura (L<60) mais comum na borda da silhueta
    edge = al & ~er; cm = {}
    for k, m in enumerate(MATS):
        e = edge & (rmat == k)
        cols = [tuple(int(v) for v in c) for c in rgb[e] if lum(c) < 60]
        if cols: cm[m] = max(set(cols), key=cols.count)
    return cotas, cm

def main():
    cmd = sys.argv[1]
    if cmd == 'gerar':
        P = load_params(sys.argv[2]); img, label = render(P)
        Image.fromarray(img).save(sys.argv[3]); np.save(sys.argv[3].replace('.png', '_parts.npy'), label)
        json.dump([p['name'] + ':' + p['mat'] for p in P['parts']], open(sys.argv[3].replace('.png', '_parts.json'), 'w'))
    elif cmd == 'medir-cotas':
        P = load_params(sys.argv[2]); cotas, cm = medir_cotas(P, sys.argv[3], sys.argv[4])
        user = json.load(open(sys.argv[2])) if sys.argv[2] != '-' else {}
        user['cotas'] = cotas; user['contorno_mat'] = {k: list(v) for k, v in cm.items()}
        json.dump(user, open(sys.argv[5], 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
