#!/usr/bin/env python3
"""Gera a cena 'cavaleiro escorado na arvore' em pixel art (skill pixel-artist).

Saidas (mesma pasta do script):
  cena.png            resolucao nativa 256x144, RGB opaco, so cores da paleta mestre
  cena_x4.png         ampliacao 4x nearest
  painel_checks.png   cor / silhueta preta / escala de cinza (cena e cavaleiro)
  cavaleiro_ossos_x8.png  recorte do cavaleiro com a camada de ossos
  camadas/*.png       camadas separadas (fundo, arvore, cavaleiro, frente, ossos)
  checks.json         resultado dos checks automaticos
"""
import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

OUT = Path(__file__).resolve().parent
W, H = 256, 144
rng = np.random.default_rng(9)

# ---------------------------------------------------------------- paleta mestre
# (nome, hex, material). Rampas sempre do mais claro para o mais escuro.
PALETTE = [
    ("S0", "#6fa0dc", "ceu"), ("S1", "#8fb9e6", "ceu"), ("S2", "#b0d0ee", "ceu"), ("S3", "#d2e4f2", "ceu"),
    ("C0", "#f2f6f8", "nuvem"), ("C1", "#d3e2ee", "nuvem"),
    ("F0", "#b8d0c8", "serra"), ("F1", "#a3bfb8", "serra"), ("F2", "#8eaaa6", "serra"),
    ("H0", "#84b072", "colina"), ("H1", "#66925e", "colina"), ("H2", "#50784e", "colina"), ("H3", "#3d5e42", "colina"),
    ("K0", "#b4b2ac", "pedra"), ("K1", "#96959a", "pedra"), ("K2", "#76788a", "pedra"), ("K3", "#4e5066", "pedra"),
    ("RL", "#b9705c", "telhado"), ("R0", "#9a5a52", "telhado"), ("R1", "#7a4648", "telhado"),
    ("V0", "#e0d2b0", "muro_vila"), ("V1", "#bfae8f", "muro_vila"),
    ("P0", "#f0d8a4", "caminho"), ("P1", "#dcbc84", "caminho"), ("P2", "#b8945e", "caminho"), ("P3", "#8a6a44", "caminho"),
    ("M0", "#9ad9a8", "prado"), ("M1", "#5fb07c", "prado"), ("M2", "#4ea372", "prado"),
    ("E0", "#8ef0b0", "grama"), ("E1", "#50c878", "grama"), ("E2", "#2ea65e", "grama"), ("E3", "#1b7f4c", "grama"), ("E4", "#10593a", "grama"),
    ("B0", "#a07c5a", "casca"), ("B1", "#7a5a40", "casca"), ("B2", "#5a4030", "casca"), ("B3", "#3c2a24", "casca"),
    ("G0", "#b4d860", "folha"), ("G1", "#6aa845", "folha"), ("G2", "#44803a", "folha"), ("G3", "#2c5a30", "folha"),
    ("A0", "#f4f7fa", "aco"), ("A1", "#c8d2dc", "aco"), ("A2", "#9aa8b8", "aco"), ("A3", "#6c7a8e", "aco"), ("A4", "#46506a", "aco"),
    ("T0", "#4470cc", "tabardo"), ("T1", "#2c4ca0", "tabardo"), ("T2", "#1e3270", "tabardo"),
    ("Y0", "#f2cf5a", "ouro"), ("Y1", "#c0963a", "ouro"),
    ("L0", "#a8744a", "couro"), ("L1", "#74492f", "couro"),
    ("FR0", "#e8434f", "flor_vermelha"), ("FR1", "#a8283c", "flor_vermelha"),
    ("FY0", "#ffd84a", "flor_amarela"), ("FY1", "#d8a024", "flor_amarela"),
    ("FV0", "#8a5ad0", "flor_violeta"), ("FV1", "#5c3a94", "flor_violeta"),
    ("FP", "#f58bbd", "flor_rosa"), ("FO", "#ff9a3c", "flor_laranja"),
    ("O0", "#2a1e2e", "contorno"),
]
NAMES = [p[0] for p in PALETTE]
IDX = {n: i for i, n in enumerate(NAMES)}
RGB = np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for _, h, _ in PALETTE], dtype=np.uint8)
MAT = [p[2] for p in PALETTE]
RAMPS = {}
for n, _, m in PALETTE:
    RAMPS.setdefault(m, []).append(n)
LUM = RGB @ np.array([0.299, 0.587, 0.114])

LIGHT = (-0.62, -0.70, 0.36)  # luz alta a esquerda (x, y, z) apontando para a luz

yy, xx = np.mgrid[0:H, 0:W]
col = np.full((H, W), IDX["S0"], dtype=np.int32)


def I(n):
    return IDX[n]


def put(c, mask, name):
    c[mask] = IDX[name]


def ellipse(shape, cx, cy, rx, ry):
    y, x = np.mgrid[0:shape[0], 0:shape[1]]
    return ((x - cx) / rx) ** 2 + ((y - cy) / ry) ** 2 <= 1.0


def capsule(shape, p0, p1, r):
    y, x = np.mgrid[0:shape[0], 0:shape[1]]
    ax, ay = p0
    bx, by = p1
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy or 1e-9
    t = np.clip(((x - ax) * dx + (y - ay) * dy) / l2, 0, 1)
    return (x - (ax + t * dx)) ** 2 + (y - (ay + t * dy)) ** 2 <= r * r


def polygon(shape, pts):
    im = Image.new("L", (shape[1], shape[0]), 0)
    ImageDraw.Draw(im).polygon([tuple(p) for p in pts], fill=1, outline=1)
    return np.array(im, dtype=bool)


def litfield(mask, light=LIGHT, nz=0.8):
    """Campo de luz de um volume em domo sobre a mascara (luz unica, sem pillow)."""
    d = ndi.distance_transform_edt(np.pad(mask, 2))[2:-2, 2:-2]
    dmax = max(d.max(), 1.0)
    h = np.sqrt(np.clip(1 - (1 - d / dmax) ** 2, 0, 1)) * dmax
    h = ndi.gaussian_filter(h, 0.8)
    gy, gx = np.gradient(h)
    nx, ny = -gx, -gy
    nn = np.sqrt(nx ** 2 + ny ** 2 + nz ** 2)
    lx, ly, lz = light
    ll = math.sqrt(lx * lx + ly * ly + lz * lz)
    y, x = np.mgrid[0:mask.shape[0], 0:mask.shape[1]]
    lin = -(x * lx + y * ly) * 0.004  # desempate leve no sentido da luz
    return (nx * lx + ny * ly + nz * lz) / (nn * ll) - lin


def quantize(c, mask, lit, ramp, fracs):
    """Distribui a rampa pela mascara por percentil do campo de luz."""
    if mask.sum() == 0:
        return
    vals = lit[mask]
    order = np.argsort(-vals, kind="stable")
    ranks = np.empty(len(vals))
    ranks[order] = np.arange(len(vals))
    bounds = np.cumsum(fracs) / np.sum(fracs) * len(vals)
    k = np.searchsorted(bounds, ranks, side="right")
    k = np.clip(k, 0, len(ramp) - 1)
    ids = np.array([IDX[r] for r in ramp])[k]
    c[mask] = ids


def shift_tone(ids, step):
    """Desloca para o proximo tom DISTINTO da rampa do mesmo material."""
    out = ids.copy()
    for i, v in np.ndenumerate(ids):
        ramp = RAMPS[MAT[v]]
        j = ramp.index(NAMES[v]) + step
        j = min(max(j, 0), len(ramp) - 1)
        out[i] = IDX[ramp[j]]
    return out


# ================================================================ 1. ceu
bands = [(0, "S0"), (10, "S1"), (32, "S2"), (56, "S3")]
for i, (y0, n) in enumerate(bands):
    col[y0:, :] = IDX[n]
checker = ((xx + yy) % 2 == 0)
for i in range(1, len(bands)):
    y0, n = bands[i]
    prev = bands[i - 1][1]
    # transicao em dithering xadrez de 2 linhas
    m = (yy >= y0) & (yy < y0 + 2) & checker
    col[m] = IDX[prev]
    m = (yy >= y0 - 2) & (yy < y0) & ~checker & (yy % 2 == 0)
    col[m] = IDX[n]

# nuvens
def cloud(cx, cy, s):
    m = np.zeros((H, W), bool)
    for dx, dy, rx, ry in [(0, 0, 9, 4), (-7, 1, 6, 3), (7, 1, 7, 3), (2, -2, 5, 3), (-3, -1, 5, 3)]:
        m |= ellipse((H, W), cx + dx * s, cy + dy * s, rx * s, ry * s)
    m &= yy <= cy + 2 * s  # base reta
    col[m] = IDX["C0"]
    shade = m & ~np.roll(np.roll(m, 1, 0), 1, 1)  # borda baixo-direita
    low = m & (yy >= cy + 1 * s)
    col[shade | low] = IDX["C1"]


cloud(140, 16, 1.0)
cloud(246, 34, 0.8)
cloud(122, 46, 0.6)

# ================================================================ 2. serra distante
ridge_y = 70 + 3 * np.sin(xx / 17.0) + 2 * np.sin(xx / 7.3 + 1)
ridge = yy >= ridge_y
put(col, ridge, "F1")
rise = np.gradient(ridge_y[0])  # dy/dx
top = ridge & ~np.roll(ridge, 1, 0)
col[top & (rise[None, :].repeat(H, 0) < 0)] = IDX["F0"]
for x in range(0, W, 3):  # arvoredo distante (pontos 2x1)
    y = int(ridge_y[0, x]) + 3 + (x * 7) % 4
    if y < H:
        col[y, x:x + 2] = IDX["F2"]

# ================================================================ 3. colina + castelo
HCX, HCY, HRX, HRY = 205, 95, 75, 58


def hill_y(x):
    u = (x - HCX) / HRX
    return HCY - HRY * math.sqrt(max(0.0, 1 - u * u))


hill = ellipse((H, W), HCX, HCY, HRX, HRY)
lit = litfield(hill)
quantize(col, hill, lit, ["H0", "H1", "H2", "H3"], [0.18, 0.47, 0.25, 0.10])
# arbustos na encosta (2x1 escuro com topo claro)
for _ in range(70):
    x = int(rng.integers(132, 256))
    y0 = hill_y(x)
    y = int(y0 + rng.uniform(6, 48))
    if y < H - 1 and hill[y, x] and hill[y - 1, x]:
        col[y, x:x + 2] = IDX["H3"]
        col[y - 1, x] = IDX["H0"]
# trilha em zigue-zague subindo ao castelo
pts = [(174, 88), (160, 76), (186, 62), (172, 52), (198, 44)]
for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
    n = int(max(abs(x1 - x0), abs(y1 - y0)))
    for k in range(n + 1):
        x = round(x0 + (x1 - x0) * k / n)
        y = round(y0 + (y1 - y0) * k / n)
        if hill[y, x]:
            col[y, x] = IDX["P1"]


def stone_rect(x0, x1, ytop, lit_cols=1, shade_frac=0.3, ground=True):
    for x in range(x0, x1 + 1):
        yb = int(math.ceil(hill_y(x))) + 1 if ground else ytop
        w = x1 - x0 + 1
        rel = x - x0
        if rel < lit_cols:
            n = "K0"
        elif rel >= w - max(1, round(w * shade_frac)):
            n = "K2"
        else:
            n = "K1"
        col[ytop:yb + 1, x] = IDX[n]
        if ground:
            col[yb, x] = IDX["K3"]  # sombra de contato com a colina


def crenels(x0, x1, y, h=2):
    for x in range(x0, x1 + 1):
        if ((x - x0) // 2) % 2 == 0:
            col[y - h:y, x] = IDX["K0" if x == x0 else ("K2" if x >= x1 - 1 else "K1")]


def cone(cx, apex_y, base_y, half):
    for y in range(apex_y, base_y + 1):
        w = round(half * (y - apex_y) / max(1, base_y - apex_y))
        for x in range(int(cx) - w, int(cx) + w + 1):
            col[y, x] = IDX["RL" if x < cx else ("R0" if x == cx else "R1")]


# muralha
stone_rect(181, 229, 30, lit_cols=0, shade_frac=0.0)
crenels(181, 229, 30)
col[31, 181:230] = IDX["K2"]  # sombra sob o adarve
# torres de canto
for tx in (175, 225):
    stone_rect(tx, tx + 9, 20, lit_cols=2, shade_frac=0.3)
    cone(tx + 4.5 if False else tx + 4, 10, 19, 5)
    col[24:26, tx + 4] = IDX["K3"]
    col[32:34, tx + 3] = IDX["K3"]
# torre de menagem
stone_rect(194, 216, 14, lit_cols=2, shade_frac=0.25)
crenels(194, 216, 14)
col[15, 194:217] = IDX["K2"]
stone_rect(200, 209, 6, lit_cols=2, shade_frac=0.3, ground=False)
col[6:14, 200:210] = col[6:14, 200:210]
for x in range(200, 210):
    rel = x - 200
    col[6:14, x] = IDX["K0" if rel < 2 else ("K2" if rel >= 7 else "K1")]
cone(204, 0, 5, 6)
for wx in (198, 204, 212):
    col[18:20, wx] = IDX["K3"]
col[9:11, 204] = IDX["K3"]
# portao
for x in range(202, 208):
    yb = int(math.ceil(hill_y(x))) + 1
    y0 = 35 if x in (202, 207) else 34
    col[y0:yb + 1, x] = IDX["K3"]
# mastro e bandeira na torre direita
col[3:10, 229] = IDX["K3"]
col[3, 230:234] = IDX["FR0"]
col[4, 230:235] = IDX["FR0"]
col[5, 230:233] = IDX["FR1"]
col[4, 233:235] = IDX["FR1"]

# ================================================================ 4. prado distante (campos em perspectiva)
far_top = 88 + np.round(0.6 * np.sin(xx / 13.0)).astype(int)
far = (yy >= far_top)
VPX, VPY = 172, 78
u = (xx - VPX) / np.maximum(yy - VPY, 1)
cell = np.floor(u * 2.2).astype(int) * 7 + np.floor((yy - 86) / 4.0).astype(int)
field_tone = np.array(["M0", "M1", "M2", "M1"])[(cell * 2654435761 % 7) % 4]
for n in ("M0", "M1", "M2"):
    col[far & (field_tone == n)] = IDX[n]
col[far & (yy == far_top)] = IDX["M1"]  # linha do horizonte do prado
# sebes entre os campos
edge = far & (np.floor(u * 2.2) != np.floor(np.roll(u, 1, 1) * 2.2)) & (yy % 3 == 0) & ((cell % 3) == 0)
col[edge] = IDX["M2"]

# ================================================================ 5. vila no pe da colina
houses = [  # (x, largura, altura_muro, base_y)
    (148, 7, 4, 90), (157, 6, 4, 89), (165, 8, 5, 89), (186, 7, 4, 89),
    (194, 6, 3, 90), (201, 8, 4, 90), (152, 6, 3, 92), (191, 7, 4, 92),
]
for hx, hw, hh, by in houses:
    for x in range(hx, hx + hw):
        col[by - hh:by + 1, x] = IDX["V0" if x < hx + hw - 2 else "V1"]
    # telhado (2:1) com aba lit a esquerda
    rh = (hw + 1) // 2
    for k in range(rh):
        y = by - hh - 1 - k
        x0, x1 = hx - 1 + 2 * k, hx + hw - 2 * k
        if x0 > x1:
            break
        mid = (x0 + x1) / 2
        for x in range(x0, x1 + 1):
            col[y, x] = IDX["RL" if x < mid else "R1"]
    col[by - 1, hx + 1] = IDX["K3"]  # porta/janela
    if hw > 6:
        col[by - hh + 1, hx + hw - 3] = IDX["K3"]
# igreja com torre
col[78:90, 176:180] = IDX["V0"]
col[78:90, 179] = IDX["V1"]
cone(177, 72, 77, 3)
col[81, 177] = IDX["K3"]
for x in range(172, 184):
    col[86:90, x] = IDX["V0" if x < 181 else "V1"]
for k in range(3):
    col[85 - k, 171 + 2 * k:184 - 2 * k] = IDX["RL"]
    col[85 - k, 178:184 - 2 * k] = IDX["R1"]

# ================================================================ 6. prado proximo e frente
near_top = 100 + np.round(1.2 * np.sin(xx / 21.0 + 0.5)).astype(int)
near = yy >= near_top
put(col, near, "E2")
fg_top = (121 + 2 * np.sin(xx / 9.0) + 1.5 * np.sin(xx / 4.3 + 1)).astype(int)
fg = yy >= fg_top
put(col, fg, "E1")
# faixa de transicao em dithering entre prado distante e proximo
trans = (yy >= near_top - 2) & (yy < near_top) & checker
col[trans] = IDX["E2"]

# ================================================================ 7. caminho
path = np.zeros((H, W), bool)
path_c = {}
for y in range(89, H):
    t = (y - 89) / (H - 1 - 89)
    w = 1.2 + 23 * t ** 1.6
    cx = 174 - 22 * t ** 2 + 12 * math.sin(math.pi * t)
    path_c[y] = (cx, w)
    x0, x1 = int(round(cx - w / 2)), int(round(cx + w / 2))
    path[y, max(x0, 0):min(x1, W - 1) + 1] = True
put(col, path, "P1")
for y, (cx, w) in path_c.items():
    if w > 7:  # sulcos de roda
        for s in (-0.22, 0.22):
            x = int(round(cx + s * w))
            col[y, x] = IDX["P2"]
    x0 = int(round(cx - w / 2))
    x1 = int(round(cx + w / 2))
    if w > 3:
        col[y, x0] = IDX["P0"]  # borda esquerda iluminada
    col[y, x1] = IDX["P3"]  # borda direita na sombra
# pedrinhas
for _ in range(60):
    y = int(rng.integers(104, H))
    cx, w = path_c[y]
    x = int(round(cx + rng.uniform(-0.35, 0.35) * w))
    if path[y, x] and path[y, x + 1]:
        col[y, x] = IDX["P0"]
        col[y, x + 1] = IDX["P2"]

# ================================================================ 8. sombra da arvore no chao
shadow = ellipse((H, W), 52, 118, 56, 4.5) & near & ~path
sh_in = shadow & ellipse((H, W), 52, 118, 50, 3.5)
sh_edge = shadow & ~sh_in & checker
col[sh_in | sh_edge] = shift_tone(col[sh_in | sh_edge], 1)

# ================================================================ 9. arvore
tree = np.zeros((H, W), bool)
TRUNK_BASE = 117
trunk = np.zeros((H, W), bool)
tu = np.zeros((H, W))
for y in range(38, TRUNK_BASE + 1):
    xc = 41 + 2.5 * math.sin((y - 40) / 22.0)
    hw = 8 + 0.04 * (y - 40) + 7 * math.exp(-(TRUNK_BASE - 1 - y) / 3.5)
    for x in range(int(xc - hw), int(xc + hw) + 1):
        if 0 <= x < W:
            trunk[y, x] = True
            tu[y, x] = (x - xc) / hw
roots = capsule((H, W), (30, 114), (18, 118), 2.0) | capsule((H, W), (54, 114), (66, 118), 1.8)
branches = capsule((H, W), (46, 62), (74, 40), 3.0) | capsule((H, W), (36, 64), (14, 46), 3.0)
# tronco: cilindro com luz pela esquerda
tk = trunk.copy()
for name, lo, hi in [("B0", -1.1, -0.55), ("B1", -0.55, 0.45), ("B2", 0.45, 0.8), ("B3", 0.8, 1.1)]:
    col[tk & (tu >= lo) & (tu < hi)] = IDX[name]
rb = (roots | branches) & ~trunk
quantize(col, rb, litfield(rb), ["B0", "B1", "B2", "B3"], [0.2, 0.45, 0.25, 0.1])
# textura de casca: estrias verticais (ruido alongado em y), proximo tom distinto
noise = ndi.gaussian_filter(rng.standard_normal((H, W)), (3.0, 0.5))
streak = tk & (noise > 0.18) & (tu > -0.55) & (tu < 0.8)
col[streak] = shift_tone(col[streak], 1)
lite = tk & (noise < -0.22) & (tu < 0.1) & (tu > -0.75)
col[lite] = shift_tone(col[lite], -1)
# no da madeira
knot = ellipse((H, W), 37, 84, 1.6, 2.4)
col[knot] = IDX["B3"]
col[83, 35] = IDX["B0"]
tree |= trunk | roots | branches

# copa: blocos de folhas, sombreados juntos (luz local + global)
blobs = [(-6, 20, 15), (20, 6, 22), (52, 2, 20), (82, 8, 18), (104, 22, 13), (10, 32, 16),
         (38, 33, 18), (66, 31, 18), (90, 40, 13), (24, 51, 10), (50, 50, 12), (76, 51, 10)]
canopy = np.zeros((H, W), bool)
owner = np.full((H, W), -1)
for i, (cx, cy, r) in enumerate(sorted(blobs, key=lambda b: b[1])):
    m = ellipse((H, W), cx, cy, r, r * 0.85)
    for a in np.linspace(0, 2 * math.pi, 14, endpoint=False):  # borda recortada em tufos
        m |= ellipse((H, W), cx + r * math.cos(a), cy + r * 0.85 * math.sin(a), 2.6, 2.2)
    canopy |= m
    owner[m] = i
glob_lit = litfield(canopy)
loc_lit = np.zeros((H, W))
for i in range(len(blobs)):
    m = owner == i
    if m.any():
        loc_lit[m] = litfield(m)[m]
clit = 0.6 * loc_lit + 0.4 * glob_lit
quantize(col, canopy, clit, ["G0", "G1", "G2", "G3"], [0.2, 0.38, 0.28, 0.14])
# textura de folhas: pequenos tufos 2x1 deslocados para o tom vizinho distinto
leaf = canopy & (rng.random((H, W)) < 0.07)
leaf2 = leaf | (np.roll(leaf, 1, 1) & canopy)
up = leaf2 & (clit > np.percentile(clit[canopy], 45))
dn = leaf2 & ~up
col[up] = shift_tone(col[up], -1)
col[dn] = shift_tone(col[dn], 1)
tree |= canopy

# ================================================================ 10. cavaleiro (camada local com ossos)
S = 8 / 7  # escala do desenho-base (cabeca 7 px) para cabeca 8 px
KW, KH = 60, 41
OX, OY = 41, 78  # chao local y=38 -> y=116 na cena


def P(p):
    return (p[0] * S, p[1] * S)


def R(v):
    return int(round(v * S))

kc = np.full((KH, KW), -1, dtype=np.int32)  # -1 = transparente
kpart = np.full((KH, KW), -1, dtype=np.int32)
KS = (KH, KW)

# ossos (cânone 7,5 cabecas, cabeca = 7 px; sentado)
HEAD = 8
BONES = {
    "topo_cabeca": (16.5, 4), "queixo": (16.5, 10), "fossa_pescoco": (16, 13),
    "ombro": (17, 14), "cotovelo": (18, 21), "pulso": (26, 19.5), "mao": (29, 22),
    "pelve": (16, 31), "quadril_perto": (18, 30), "joelho_perto": (28, 21), "tornozelo_perto": (31, 31),
    "quadril_longe": (15, 30), "joelho_longe": (28, 31), "tornozelo_longe": (40, 31),
}
BONE_SEGS = [("topo_cabeca", "queixo"), ("queixo", "fossa_pescoco"), ("fossa_pescoco", "pelve"),
             ("ombro", "cotovelo"), ("cotovelo", "pulso"), ("pulso", "mao"),
             ("pelve", "quadril_perto"), ("quadril_perto", "joelho_perto"), ("joelho_perto", "tornozelo_perto"),
             ("pelve", "quadril_longe"), ("quadril_longe", "joelho_longe"), ("joelho_longe", "tornozelo_longe")]
B0 = BONES  # coordenadas do desenho-base
B = {k: P(v) for k, v in BONES.items()}

def kcap(a, b, r):
    return capsule(KS, P(a), P(b), r * S)


def kell(cx, cy, rx, ry):
    return ellipse(KS, cx * S, cy * S, rx * S, ry * S)


def kpoly(pts):
    return polygon(KS, [P(p) for p in pts])


parts = []  # (nome, mascara, material, longe?)


def add(name, mask, ramp_key, far=False):
    parts.append((name, mask & ~np.zeros(KS, bool), ramp_key, far))


# atras
add("braco_longe", kcap((12, 15), (10, 23), 1.6) | kcap((10, 23), (9, 29), 1.4), "aco", True)
add("perna_longe_coxa", kcap(B0["quadril_longe"], B0["joelho_longe"], 2.4), "aco", True)
add("perna_longe_canela", kcap(B0["joelho_longe"], B0["tornozelo_longe"], 2.0), "aco", True)
add("pe_longe", kcap((41, 32), (43, 27), 1.6), "aco", True)
# espada encostada na arvore
sword = np.zeros(KS, bool)
add("espada", sword, "aco")
# tronco
add("peitoral", kpoly([(11, 12), (21, 12), (22, 16), (21, 22), (12, 22), (10, 17)]), "aco")
add("saia_tabardo", kpoly([(12, 22), (21, 22), (25, 32), (10, 32)]), "tabardo")
add("tabardo", kpoly([(13, 13), (20, 13), (21, 22), (12, 22)]), "tabardo")
add("cinto", kpoly([(12, 22), (21, 22), (21, 23), (12, 23)]), "couro")
# perna perto (joelho levantado)
add("coxa_perto", kcap(B0["quadril_perto"], B0["joelho_perto"], 2.6), "aco")
add("canela_perto", kcap(B0["joelho_perto"], B0["tornozelo_perto"], 2.1), "aco")
add("joelheira", kell(28, 21, 2.3, 2.3), "aco")
add("pe_perto", kcap((30, 32), (35, 32), 1.5), "aco")
# cabeca
add("elmo", kell(16.5, 7.2, 3.7, 3.6), "aco")
add("gorjal", kpoly([(14, 11), (19, 11), (19, 12), (14, 12)]), "aco")
add("braco_perto", kcap(B0["ombro"], B0["cotovelo"], 1.9), "aco")
add("ombreira", kell(17.5, 14.2, 3.6, 2.4), "aco")
add("antebraco", kcap(B0["cotovelo"], B0["pulso"], 1.7), "aco")
add("manopla", kcap((27, 19.5), B0["mao"], 1.5), "aco")

FULL = {"aco": (["A0", "A1", "A2", "A3", "A4"], [0.02, 0.22, 0.40, 0.26, 0.10]),
        "tabardo": (["T0", "T1", "T2"], [0.25, 0.50, 0.25]),
        "couro": (["L0", "L1"], [0.5, 0.5])}
FAR = {"aco": (["A2", "A3", "A4"], [0.30, 0.45, 0.25])}
part_width = {}
for pi, (name, m, mat, far) in enumerate(parts):
    if not m.any():
        continue
    width = 2 * ndi.distance_transform_edt(np.pad(m, 1))[1:-1, 1:-1].max()
    part_width[name] = round(float(width), 1)
    if far:
        ramp, fr = FAR[mat]
    elif width < 6 and mat == "aco":
        ramp, fr = ["A1", "A2"], [0.35, 0.65]  # pecas finas: no maximo 2 tons, sem sombra volumetrica
    else:
        ramp, fr = FULL[mat]
    tmp = np.full(KS, -1)
    quantize(tmp, m, litfield(m), ramp, fr)
    kc[m] = tmp[m]
    kpart[m] = pi

# espada encostada na arvore: lamina 2 px (lado da luz A1, sombra A3), guarda e cabo
for y in range(12, 38):
    x = 7 if y < 25 else 8
    kc[y, x] = IDX["A1"]
    kc[y, x + 1] = IDX["A3"]
    kpart[y, x:x + 2] = 99
kc[11, 4:13] = IDX["Y1"]
kc[11, 4:8] = IDX["Y0"]
kc[6:11, 7] = IDX["L0"]
kc[6:11, 8] = IDX["L1"]
kc[5, 7:9] = IDX["Y0"]
kpart[5:12, 4:13][kc[5:12, 4:13] >= 0] = 99


# detalhes desenhados por peca (dentro da mascara da peca)
def part_mask(name):
    i = [p[0] for p in parts].index(name)
    return kpart == i


elmo = part_mask("elmo")
for x in range(19, 24):  # fenda da viseira
    if elmo[8, x]:
        kc[8, x] = IDX["O0"]
for (x, y) in [(21, 10), (19, 10)]:  # furos de respiro
    if elmo[y, x]:
        kc[y, x] = IDX["A4"]
# pluma vermelha voltada para tras
for (x, y, n) in [(20, 4, "FR0"), (19, 4, "FR0"), (18, 4, "FR0"), (17, 4, "FR0"), (16, 5, "FR0"), (15, 5, "FR0"),
                  (18, 5, "FR1"), (17, 5, "FR1"), (14, 6, "FR1"), (15, 6, "FR1"), (13, 7, "FR1")]:
    kc[y, x] = IDX[n]
    kpart[y, x] = 98
# fivela e barra do tabardo
belt = part_mask("cinto")
by_ = int(np.nonzero(belt.any(1))[0].min())
kc[by_, 20:22] = IDX["Y0"]
saia = part_mask("saia_tabardo")
hem = int(np.nonzero(saia.any(1))[0].max())
kc[hem][saia[hem]] = IDX["Y1"]

knight = kc >= 0

# oclusao entre pecas do mesmo material: a peca de tras escurece 1 tom distinto
# (a) onde fica abaixo/a direita da peca da frente (sombra projetada pela luz alta a esquerda)
# (b) onde a fronteira teria a mesma cor dos dois lados (garante >= 1 degrau entre pecas)
occl = np.zeros(KS, bool)
for pi, (name, m, mat, far) in enumerate(parts):
    own = kpart == pi
    if not own.any():
        continue
    front = np.zeros(KS, bool)
    for pj in range(pi + 1, len(parts)):
        if parts[pj][2] == mat:
            front |= kpart == pj
    below = own & (np.roll(front, 1, 0) | np.roll(front, 1, 1))
    same = np.zeros(KS, bool)
    for dy, dx in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
        fr = np.roll(front, (dy, dx), (0, 1))
        cc = np.roll(kc, (dy, dx), (0, 1))
        same |= own & fr & (cc == kc)
    occl |= below | same
kc[occl] = shift_tone(kc[occl], 1)

# limpeza de pixels orfaos (cor diferente dos 8 vizinhos) dentro das pecas grandes
def orphans(c, m):
    res = []
    for y in range(1, c.shape[0] - 1):
        for x in range(1, c.shape[1] - 1):
            if not m[y, x]:
                continue
            nb = c[y - 1:y + 2, x - 1:x + 2].ravel()
            nb = np.delete(nb, 4)
            if np.all(nb != c[y, x]):
                res.append((y, x))
    return res


protect = np.isin(kpart, [98, 99]) | np.isin(kc, [IDX["O0"], IDX["Y0"], IDX["Y1"], IDX["A0"]])
for (y, x) in orphans(kc, knight & ~protect):
    nb = kc[y - 1:y + 2, x - 1:x + 2].ravel()
    nb = nb[nb >= 0]
    vals, cnt = np.unique(nb, return_counts=True)
    kc[y, x] = vals[np.argmax(cnt)]

# limpeza de cantos em L (doubles) na silhueta: remove o pixel de canto convexo redundante
def l_corner_mask(mask):
    p = np.pad(mask, 1)
    inner = p[1:-1, 1:-1]
    out4 = ~p[:-2, 1:-1] | ~p[2:, 1:-1] | ~p[1:-1, :-2] | ~p[1:-1, 2:]
    border = inner & out4
    b = np.pad(border, 1)
    up, dn, lf, rt = b[:-2, 1:-1], b[2:, 1:-1], b[1:-1, :-2], b[1:-1, 2:]
    ul, ur, dl, dr = b[:-2, :-2], b[:-2, 2:], b[2:, :-2], b[2:, 2:]
    return border & ((up & rt & ~ur) | (up & lf & ~ul) | (dn & rt & ~dr) | (dn & lf & ~dl)), border


removed_L = 0
for _ in range(4):
    knight = kc >= 0
    Lm, _b = l_corner_mask(knight)
    pk = np.pad(knight, 1)
    # so cantos convexos: o pixel tem 2 vizinhos de fora (um vertical e um horizontal)
    ov = (~pk[:-2, 1:-1] | ~pk[2:, 1:-1]) & (~pk[1:-1, :-2] | ~pk[1:-1, 2:])
    cand = Lm & ov & ~np.isin(kpart, [98, 99])
    n0 = ndi.label(knight, structure=np.ones((3, 3)))[1]
    done = 0
    for y, x in zip(*np.nonzero(cand)):
        old = kc[y, x]
        kc[y, x] = -1
        if ndi.label(kc >= 0, structure=np.ones((3, 3)))[1] != n0:
            kc[y, x] = old
        else:
            done += 1
    removed_L += done
    if not done:
        break
kpart[kc < 0] = -1

# contorno seletivo na silhueta
knight = kc >= 0
pad = np.pad(knight, 1)
out_up = ~pad[:-2, 1:-1] & knight
out_dn = ~pad[2:, 1:-1] & knight
out_lf = ~pad[1:-1, :-2] & knight
out_rt = ~pad[1:-1, 2:] & knight
border = out_up | out_dn | out_lf | out_rt
lit_side = (out_up | out_lf) & ~(out_dn | out_rt)
for y, x in zip(*np.nonzero(border)):
    if kpart[y, x] in (98,):  # pluma: contorno vermelho escuro
        kc[y, x] = IDX["FR1"] if not lit_side[y, x] else kc[y, x]
        continue
    mat = MAT[kc[y, x]]
    if lit_side[y, x]:
        kc[y, x] = IDX[RAMPS[mat][-1]]
    else:
        kc[y, x] = IDX["O0"]

# orfaos internos depois do contorno (borda fica de fora: contorno e intencional)
interior = knight & ~border
protect2 = np.isin(kpart, [98, 99]) | np.isin(kc, [IDX["O0"], IDX["Y0"], IDX["Y1"], IDX["A0"]])
for (y, x) in orphans(kc, interior & ~protect2):
    nb = kc[y - 1:y + 2, x - 1:x + 2].ravel()
    nb = nb[nb >= 0]
    vals, cnt = np.unique(nb, return_counts=True)
    kc[y, x] = vals[np.argmax(cnt)]

# buracos na silhueta
holes = ndi.binary_fill_holes(knight) & ~knight
if holes.any():
    kc[holes] = IDX["A4"]
knight = kc >= 0

# sombra do cavaleiro no chao (antes de compor)
ksh = ellipse((H, W), OX + 30, OY + 38.5, 24, 1.8) & near & ~fg
col[ksh] = shift_tone(col[ksh], 1)

# compoe
scene_knight = np.zeros((H, W), bool)
scene_knight[OY:OY + KH, OX:OX + KW] = knight
col_k = col.copy()
col[OY:OY + KH, OX:OX + KW][knight] = kc[knight]

# ================================================================ 11. frente: laminas de grama e flores
blade_layer = np.full((H, W), -1, dtype=np.int32)
for _ in range(900):
    x = int(rng.integers(0, W))
    y = int(rng.integers(fg_top[0, x] if x < W else 121, H + 4))
    y = min(y, H - 1)
    if path[y, x] and rng.random() < 0.85:
        continue
    depth = (y - 118) / (H - 118)
    L = int(2 + depth * 5 + rng.integers(0, 2))
    lean = rng.choice([-1, 0, 0, 1])
    for k in range(L):
        yy_ = y - k
        xx_ = x + (lean if k >= L * 0.66 else 0)
        if 0 <= yy_ < H and 0 <= xx_ < W:
            n = "E0" if k == L - 1 else ("E3" if k < 1 else "E2")
            blade_layer[yy_, xx_] = IDX[n]
# tufos curtos no prado proximo
for _ in range(500):
    x = int(rng.integers(0, W))
    y = int(rng.integers(near_top[0, x] + 1, fg_top[0, x]))
    if path[y, x] or scene_knight[y, x] or tree[y, x]:
        continue
    base = col[y, x]
    if MAT[base] != "grama":
        continue
    col[y, x] = shift_tone(np.array([base]), -1)[0]
    if y + 1 < H and MAT[col[y + 1, x]] == "grama":
        col[y + 1, x] = shift_tone(np.array([col[y + 1, x]]), 1)[0]
m = blade_layer >= 0
# laminas nao cobrem o rosto/tronco do cavaleiro: so ate a altura das botas
m &= ~(scene_knight & (yy < OY + 34))
col[m] = blade_layer[m]

# flores
FLOWERS = [("FR0", "FR1"), ("FY0", "FY1"), ("FV0", "FV1"), ("C0", "FY0"), ("FP", "FR1"), ("FO", "FR1")]
placed = []
for _ in range(240):
    x = int(rng.integers(1, W - 1))
    y = int(rng.integers(near_top[0, x] + 2, H - 1))
    if path[max(y - 1, 0):y + 2, max(x - 2, 0):x + 3].any() or scene_knight[y, x] or tree[y, x] and y < 112:
        continue
    if any(abs(x - px) < 3 and abs(y - py) < 3 for px, py in placed):
        continue
    if scene_knight[max(y - 2, 0):y + 3, max(x - 2, 0):x + 3].any():
        continue
    placed.append((x, y))
    a, b = FLOWERS[int(rng.integers(0, len(FLOWERS)))]
    if y < fg_top[0, x] and a in ("FR0", "FV0"):  # no prado proximo (E2) so flores claras: valor
        a, b = ("FY0", "FY1") if rng.random() < 0.5 else ("C0", "FY0")
    if y >= 128:  # perto: flor em cruz com miolo e caule
        col[y, x] = IDX["FY0"] if a != "FY0" else IDX["FO"]
        for dx, dy in [(-1, 0), (1, 0), (0, -1)]:
            col[y + dy, x + dx] = IDX[a]
        col[y + 1, x] = IDX[b]
        if y + 2 < H:
            col[y + 2, x] = IDX["E3"]
    elif y >= fg_top[0, x]:  # meio: 2 px
        col[y, x] = IDX[a]
        col[y, x + 1] = IDX[b]
    else:  # prado proximo: 1 px
        col[y, x] = IDX[a]

# ================================================================ 12. saida
img = RGB[col]
Image.fromarray(img, "RGB").save(OUT / "cena.png")
Image.fromarray(img, "RGB").resize((W * 4, H * 4), Image.NEAREST).save(OUT / "cena_x4.png")

# camadas
lay = OUT / "camadas"
lay.mkdir(exist_ok=True)
krgba = np.zeros((KH, KW, 4), np.uint8)
krgba[knight, :3] = RGB[kc[knight]]
krgba[knight, 3] = 255
kfull = np.zeros((H, W, 4), np.uint8)
kfull[OY:OY + KH, OX:OX + KW] = krgba
Image.fromarray(kfull, "RGBA").save(lay / "cavaleiro.png")
bones_img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
d = ImageDraw.Draw(bones_img)
for a, b_ in BONE_SEGS:
    (x0, y0), (x1, y1) = B[a], B[b_]
    d.line([(OX + x0, OY + y0), (OX + x1, OY + y1)], fill=(255, 0, 255, 255), width=1)
for (x, y) in B.values():
    d.point((OX + round(x), OY + round(y)), fill=(255, 255, 0, 255))
bones_img.save(lay / "ossos.png")

# recorte x8 com ossos por cima
crop = Image.fromarray(img[OY - 2:OY + KH, OX - 2:OX + KW], "RGB").resize(((KW + 2) * 8, (KH + 2) * 8), Image.NEAREST)
ov = Image.new("RGBA", crop.size, (0, 0, 0, 0))
d = ImageDraw.Draw(ov)
for a, b_ in BONE_SEGS:
    (x0, y0), (x1, y1) = B[a], B[b_]
    d.line([((x0 + 2.5) * 8, (y0 + 2.5) * 8), ((x1 + 2.5) * 8, (y1 + 2.5) * 8)], fill=(255, 0, 255, 200), width=2)
for (x, y) in B.values():
    cx, cy = (x + 2.5) * 8, (y + 2.5) * 8
    d.ellipse([cx - 4, cy - 4, cx + 4, cy + 4], outline=(255, 255, 0, 255), width=2)
crop = crop.convert("RGBA")
crop.alpha_composite(ov)
crop.convert("RGB").save(OUT / "cavaleiro_ossos_x8.png")

# ================================================================ 13. checks
checks = {}
im = np.array(Image.open(OUT / "cena.png"))
checks["tamanho"] = [im.shape[1], im.shape[0]]
checks["modo_imagem"] = Image.open(OUT / "cena.png").mode
pal_set = {tuple(c) for c in RGB.tolist()}
uniq = {tuple(c) for c in im.reshape(-1, 3).tolist()}
checks["cores_usadas"] = len(uniq)
checks["cores_paleta"] = len(PALETTE)
checks["cores_fora_da_paleta"] = len(uniq - pal_set)
checks["pixels_semitransparentes"] = 0 if checks["modo_imagem"] == "RGB" else int(
    ((np.array(Image.open(OUT / "cena.png"))[..., 3] > 0) & (np.array(Image.open(OUT / "cena.png"))[..., 3] < 255)).sum())
checks["camada_cavaleiro_alpha_valores"] = sorted(set(np.unique(kfull[..., 3]).tolist()))
checks["buracos_silhueta_cavaleiro"] = int((ndi.binary_fill_holes(knight) & ~knight).sum())


def l_corner_rate(mask):
    p = np.pad(mask, 1)
    inner = p[1:-1, 1:-1]
    out4 = ~p[:-2, 1:-1] | ~p[2:, 1:-1] | ~p[1:-1, :-2] | ~p[1:-1, 2:]
    border = inner & out4
    b = np.pad(border, 1)
    up, dn, lf, rt = b[:-2, 1:-1], b[2:, 1:-1], b[1:-1, :-2], b[1:-1, 2:]
    ul, ur, dl, dr = b[:-2, :-2], b[:-2, 2:], b[2:, :-2], b[2:, 2:]
    # canto em L redundante: dois vizinhos ortogonais de borda que ja se tocam na diagonal
    L = border & ((up & rt & ~ur) | (up & lf & ~ul) | (dn & rt & ~dr) | (dn & lf & ~dl))
    return int(L.sum()), int(border.sum())


lc, bc = l_corner_rate(knight)
Lm_final, _ = l_corner_mask(knight)
checks["cantos_L_posicoes_local"] = [[int(x), int(y), parts[kpart[y, x]][0] if 0 <= kpart[y, x] < len(parts) else int(kpart[y, x])] for y, x in zip(*np.nonzero(Lm_final))]
checks["cantos_L_silhueta_cavaleiro"] = {"cantos": lc, "borda": bc, "taxa_pct": round(100 * lc / bc, 2)}
checks["orfaos_internos_cavaleiro_restantes"] = len(orphans(kc, interior & ~protect2))
checks["cantos_L_removidos_na_limpeza"] = removed_L

# valor: pares de materiais realmente adjacentes na cena, luminancia da base
mat_img = np.array([MAT[i] for i in range(len(PALETTE))])[col]
base_of = {}
for m_, ramp in RAMPS.items():
    base_of[m_] = ramp[len(ramp) // 2] if len(ramp) > 2 else ramp[0]
base_of.update({"aco": "A2", "tabardo": "T1", "grama": "E2", "casca": "B1", "folha": "G1", "colina": "H1",
                "pedra": "K1", "caminho": "P1", "ceu": "S1", "prado": "M1", "serra": "F1", "telhado": "R0"})
pairs = {}
for dy, dx in [(0, 1), (1, 0)]:
    ma, mb = mat_img[:H - dy, :W - dx], mat_img[dy:, dx:]
    ca, cb = col[:H - dy, :W - dx], col[dy:, dx:]
    diff = ma != mb
    for a_m, b_m, a_c, b_c in zip(ma[diff].tolist(), mb[diff].tolist(), ca[diff].tolist(), cb[diff].tolist()):
        if a_m > b_m:
            a_m, b_m, a_c, b_c = b_m, a_m, b_c, a_c
        d_ = pairs.setdefault((a_m, b_m), [[], []])
        d_[0].append(a_c)
        d_[1].append(b_c)
val = []
for (a, b_), (ca_, cb_) in sorted(pairs.items()):
    if "contorno" in (a, b_):
        continue
    ta = np.bincount(ca_).argmax()
    tb = np.bincount(cb_).argmax()
    dl = abs(LUM[ta] - LUM[tb])
    val.append({"par": f"{a}/{b_}", "tons_dominantes_na_fronteira": f"{NAMES[ta]}/{NAMES[tb]}",
                "n_fronteira": len(ca_), "dif_lum": round(float(dl), 1), "ok": bool(dl >= 12)})
checks["valor_pares_adjacentes"] = val
checks["valor_pares_reprovados"] = [v["par"] for v in val if not v["ok"]]

# degraus de rampa (tons usados)
steps = {}
used = set(np.unique(col).tolist())
for m_, ramp in RAMPS.items():
    tones = [IDX[n] for n in ramp if IDX[n] in used]
    if len(tones) >= 2:
        ls = sorted(LUM[tones])
        steps[m_] = round(float(min(np.diff(ls))), 1)
checks["menor_degrau_rampa_usada"] = steps

# sombra volumetrica por peca (fracao de tons de sombra na peca)
shadow_tones = {"aco": {"A3", "A4"}, "tabardo": {"T2"}}
vol = {}
for pi, (name, m, mat, far) in enumerate(parts):
    own = (kpart == pi) & knight
    if own.sum() == 0 or mat not in shadow_tones:
        continue
    own = own & ~border
    if own.sum() == 0:
        continue
    names = [NAMES[v] for v in kc[own]]
    frac = sum(n in shadow_tones[mat] for n in names) / len(names)
    vol[name] = {"largura_px": part_width.get(name), "sombra_pct": round(100 * frac, 1), "tons": len(set(names))}
checks["sombra_por_peca"] = vol

# proporcao (canone 7,5 cabecas, cabeca = 7 px)
def dist(a, b_):
    return math.dist(B[a], B[b_])


checks["proporcao"] = {
    "cabeca_px": HEAD,
    "altura_em_pe_equivalente_px": round(7.5 * HEAD, 1),
    "topo->pelve_px (alvo 4 cab = 32)": round(B["pelve"][1] - B["topo_cabeca"][1] + 1, 1),
    "topo->fossa_pescoco_px (alvo 1,33 cab = 10,7)": round(B["fossa_pescoco"][1] - B["topo_cabeca"][1], 1),
    "coxa_perto_px (alvo 2 cab = 16)": round(dist("quadril_perto", "joelho_perto"), 1),
    "joelho->sola_perto_px (alvo 2 cab = 16)": round(38 - B["joelho_perto"][1] + 2.3 * S, 1),
    "coxa_longe_px (alvo 16)": round(dist("quadril_longe", "joelho_longe"), 1),
    "joelho->tornozelo_longe_px (alvo ~13,3 = 5/6 de 16)": round(dist("joelho_longe", "tornozelo_longe"), 1),
    "cotovelo_y (alvo meio fossa->pelve = 25)": round(B["cotovelo"][1], 1),
    "largura_ombros_3/4_px (frente seria 16)": int(np.ptp(np.nonzero((knight & ~np.isin(kpart, [98, 99]))[14:18].any(0))[0]) + 1),
}
(OUT / "checks.json").write_text(json.dumps(checks, ensure_ascii=False, indent=2))

# painel: cor / silhueta / cinza para a cena e o cavaleiro
gray = (LUM[col]).astype(np.uint8)
sil = np.where(scene_knight | tree, 0, 255).astype(np.uint8)
panel = np.concatenate([img, np.stack([sil] * 3, -1), np.stack([gray] * 3, -1)], axis=1)
Image.fromarray(panel).resize((panel.shape[1] * 2, panel.shape[0] * 2), Image.NEAREST).save(OUT / "painel_checks.png")
kg = LUM[np.where(knight, kc, IDX["S3"])].astype(np.uint8)
kcol = RGB[np.where(knight, kc, IDX["S3"])]
ks = np.where(knight, 0, 255).astype(np.uint8)
kp = np.concatenate([kcol, np.stack([ks] * 3, -1), np.stack([kg] * 3, -1)], axis=1)
Image.fromarray(kp).resize((kp.shape[1] * 6, kp.shape[0] * 6), Image.NEAREST).save(OUT / "painel_cavaleiro_x6.png")
print(json.dumps({k: v for k, v in checks.items() if k != "valor_pares_adjacentes"}, ensure_ascii=False, indent=1))
