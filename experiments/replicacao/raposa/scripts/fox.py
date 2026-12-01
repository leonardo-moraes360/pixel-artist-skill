"""Gera a raposa aventureira em pixel art (chibi, ~204 px) a partir de formas + paleta extraída da referência.
Uso: python3 fox.py <saida_dir> [versao]
Coordenadas no espaço do recorte da referência (136x204); o sprite final é colocado num canvas 256x256 no offset (57,30).
"""
import sys, json, os
from PIL import Image, ImageDraw

W, H = 136, 204
OUTLINE = (55, 25, 31)
R = {
    'fur':   [(232,104,38),(232,104,38),(170,62,41),(127,41,29),(95,32,25)],
    'cream': [(254,225,197),(254,225,197),(201,151,130),(147,89,89),(147,89,89)],
    'earin': [(201,151,130),(201,151,130),(187,136,124),(170,122,111),(147,89,89)],
    'green': [(145,132,87),(145,132,87),(111,97,70),(96,81,64),(71,53,42)],
    'teal':  [(58,103,100),(58,103,100),(34,67,71),(34,67,71),(26,58,61)],
    'leath': [(140,79,63),(108,56,52),(83,40,43),(70,31,37),(55,25,31)],
    'belt':  [(87,67,51),(87,67,51),(65,45,38),(65,45,38),(55,25,31)],
    'blade': [(178,167,163),(153,149,151),(116,108,110),(63,59,66),(39,35,46)],
    'glove': [(92,43,45),(70,31,37),(55,25,31),(55,25,31),(55,25,31)],
    'red':   [(155,43,51),(155,43,51),(112,33,42),(70,26,22),(70,26,22)],
}
PALETTE = sorted({c for r in R.values() for c in r} | {OUTLINE, (255,255,255), (178,112,74), (219,150,94), (146,85,56)})

def mask(fn):
    m = Image.new('1', (W, H), 0); d = ImageDraw.Draw(m); fn(d); return m

def poly(pts):  return lambda d: d.polygon(pts, fill=1)
def ell(box):   return lambda d: d.ellipse(box, fill=1)
def multi(*fs): return lambda d: [f(d) for f in fs]

POLY_DEFAULT = {
    'muzzle': [(33,67),(40,64),(50,68),(60,74),(72,77),(86,75),(98,72),(111,72),(104,77),(94,84),(84,89),(74,91),(60,88),(48,81),(40,73)],
    'ear_in_l': [(42,12),(45,5),(50,12),(57,28),(54,38),(52,44),(47,45),(42,40)],
    'ear_in_r': [(91,24),(99,12),(102,18),(102,40),(99,47),(94,47),(91,40)],
    'tail_tip': [(1,118),(2,104),(8,106),(16,112),(22,118),(19,120),(17,124),(13,121),(11,127),(8,123),(5,129),(1,127)],
    'boot_l': [(50,185),(63,185),(62,197),(61,203),(43,203),(40,201),(41,197),(44,196),(51,194)],
    'boot_r': [(76,180),(89,180),(88,190),(95,193),(99,196),(100,199),(99,201),(78,201),(77,195)],
    'sleeve_r': [(84,102),(91,104),(96,114),(96,124),(88,125),(84,116)],
    'tunic': [(48,98),(58,95),(80,95),(88,100),(92,108),(90,120),(91,136),(86,140),(52,140),(46,134),(44,118),(44,106)],
    'sleeve_l': [(40,108),(48,101),(54,106),(52,124),(46,128),(34,124),(34,118)],
    'collar': [(50,86),(58,90),(70,96),(80,92),(90,86),(94,94),(88,102),(78,106),(68,104),(60,104),(52,100),(48,94)],
    'chest': [(64,92),(78,92),(72,103),(68,103)],
    'blade': [(102,116),(127,93),(135,90),(134,98),(112,124)],
    # v14: peças do tronco e orelhas também ajustáveis por params['poly']
    'ear_l': [(38,36),(40,10),(45,1),(52,10),(61,27),(57,40),(46,50)],
    'ear_r': [(80,30),(92,16),(101,6),(104,14),(105,40),(99,54),(86,46)],
    'leg_l': [(51,172),(61,172),(60,190),(52,190)],
    'leg_r': [(77,172),(87,172),(86,184),(78,184)],
    'pants': [(48,139),(92,139),(95,160),(96,172),(88,176),(76,174),(71,166),(64,176),(52,177),(46,173),(46,158)],
    'arm_r': [(92,112),(98,118),(100,126),(104,130),(98,134),(94,128),(90,120)],
    'neck': [(56,82),(90,82),(88,98),(58,98)],
    'belt': [(50,134),(90,133),(90,140),(50,141)],
    'pouch': [(46,146),(62,146),(62,160),(46,160)],
    'pouch2': [(61,140),(69,140),(69,152),(61,152)],
    'bag': [(28,124),(48,118),(60,124),(66,134),(64,148),(56,154),(42,156),(28,154),(25,140)],
    'bagflap': [(30,127),(48,121),(60,127),(62,140),(46,146),(30,142)],
    'arm_l': [(34,120),(42,122),(52,128),(55,134),(50,138),(40,132),(32,126)],
    'guard': [(100,114),(104,113),(114,124),(112,127),(108,127)],
}

def parts(v):
    """Lista (nome, material, mask) de trás para frente. v = dict de ajustes por versão."""
    hx = v.get('head_dx', 0)
    P = []
    PP = lambda n: [tuple(p) for p in (v.get('poly', {}).get(n) or POLY_DEFAULT[n])]
    # cauda (atrás de tudo), ponta creme no alto à esquerda
    P.append(('tail', 'fur', mask(poly([(2,104),(8,106),(18,114),(30,124),(44,134),(50,150),(48,164),(40,174),(28,176),(14,170),(5,158),(1,140),(1,118)]))))
    P.append(('tail_tip', 'cream', mask(poly(PP('tail_tip')))))
    ER = [(80+hx,30),(92+hx,16),(101+hx,6),(104+hx,14),(105+hx,40),(99+hx,54),(86+hx,46)]
    P.append(('ear_r', 'fur', mask(poly([tuple(q) for q in v.get('poly', {}).get('ear_r', ER)]))))
    P.append(('ear_l', 'fur', mask(poly(PP('ear_l')))))
    # pernas (canelas de pelo) e botas
    P.append(('leg_l', 'fur', mask(poly(PP('leg_l')))))
    P.append(('leg_r', 'fur', mask(poly(PP('leg_r')))))
    P.append(('boot_l', 'leath', mask(poly(PP('boot_l')))))
    P.append(('boot_r', 'leath', mask(poly(PP('boot_r')))))
    # calça bufante
    P.append(('pants', 'teal', mask(poly(PP('pants')))))
    # braço direito (do personagem, à direita da imagem) com manga
    P.append(('arm_r', 'fur', mask(poly(PP('arm_r')))))
    P.append(('sleeve_r', 'green', mask(poly(PP('sleeve_r')))))
    # túnica
    P.append(('tunic', 'green', mask(poly(PP('tunic')))))
    P.append(('sleeve_l', 'green', mask(poly(PP('sleeve_l')))))
    P.append(('neck', 'fur', mask(poly(PP('neck')))))
    # gola/capuz enrolado
    P.append(('collar', 'green', mask(poly(PP('collar')))))
    P.append(('chest', 'cream', mask(poly(PP('chest')))))
    # cinto
    P.append(('belt', 'belt', mask(poly(PP('belt')))))
    P.append(('pouch', 'red', mask(poly(PP('pouch')))))
    P.append(('pouch2', 'leath', mask(poly(PP('pouch2')))))
    # bolsa transversal
    P.append(('bag', 'leath', mask(poly(PP('bag')))))
    P.append(('bagflap', 'leath', mask(poly(PP('bagflap')))))
    P.append(('arm_l', 'fur', mask(poly(PP('arm_l')))))
    P.append(('glove_l', 'glove', mask(ell(tuple(v.get('ell', {}).get('glove_l', (51,128,62,139)))))))
    # mão direita + espada
    P.append(('blade', 'blade', mask(poly(PP('blade')))))
    P.append(('guard', 'leath', mask(poly(PP('guard')))))
    P.append(('glove_r', 'glove', mask(ell(tuple(v.get('ell', {}).get('glove_r', (97,121,108,132)))))))
    # cabeça (por cima da gola)
    P.append(('head', 'fur', mask(poly([(39+hx,46),(44+hx,38),(52+hx,33),(62+hx,31),(72+hx,31),(82+hx,33),(92+hx,38),(100+hx,46),(102+hx,52),(104+hx,60),(108+hx,64),(106+hx,66),(112+hx,69),(108+hx,71),(113+hx,74),(105+hx,76),(96+hx,82),(86+hx,88),(74+hx,90),(62+hx,88),(50+hx,82),(42+hx,74),(35+hx,72),(37+hx,70),(30+hx,68),(35+hx,66),(32+hx,63),(38+hx,60),(38+hx,50)]))))
    for tn in ('ear_tuft_l', 'ear_tuft_r'):   # v15: tufo creme na base das orelhas (só se definido em params['poly']);
        # vem antes do interior da orelha para não mudar o sombreamento dele; use part[tn]['on_top'] para desenhá-lo por cima
        if tn in v.get('poly', {}): P.append((tn, 'cream', mask(poly(PP(tn)))))
    P.append(('ear_in_l', 'cream', mask(poly(PP('ear_in_l')))))
    P.append(('ear_in_r', 'cream', mask(poly(PP('ear_in_r')))))
    P.append(('muzzle', 'cream', mask(poly(PP('muzzle')))))
    return P

def shade_part(m, ramp, img, light=(-1,-1), vol=True, k=0.28):
    """Volume: cópia da forma deslocada em direção à luz; o que sobra é a sombra (crescente inferior-direito).
    Largura proporcional ao tamanho da peça. Borda superior-esquerda recebe highlight."""
    px = m.load(); ip = img.load()
    bb = m.getbbox()
    if not bb: return
    size = min(bb[2]-bb[0], bb[3]-bb[1])
    s1 = max(1, round(size*k)); s2 = max(1, round(size*0.10))
    lx, ly = light
    def inside(x, y): return 0 <= x < W and 0 <= y < H and px[x, y]
    for y in range(H):
        for x in range(W):
            if not px[x, y]: continue
            lvl = 1
            if not vol:
                if not inside(x - lx, y - ly): lvl = 3
            else:
                if not inside(x - lx*s1, y - ly*s1): lvl = 2
                if not inside(x - lx*s2, y - ly*s2): lvl = 3
            if lvl == 1 and not inside(x + lx, y + ly): lvl = 0
            ip[x, y] = ramp[lvl] + (255,)

# ---- sombreamento aprendido (ml/shade_model.py) ----
LEARNED_MAP = {  # material do gerador -> (material do modelo, deslocamento de tom: + escurece)
    'fur': ('fur', 0), 'cream': ('cream', 0), 'green': ('green', 0), 'teal': ('teal', 0),
    'leath': ('leather', 0), 'glove': ('leather', 3), 'belt': ('leather', 2), 'red': ('red', 0),
    'blade': ('blade', 0),
}
BLEND_DEFAULT = {'cream': 0.5, 'blade': 0.3, 'green': 0.7}  # materiais com R² baixo misturam com luz de cima
_MODEL = {}
_TM = {}
_REFF = {}
def _ref_feats(model, mname, sm):
    """Features geométricas da referência para um material (cacheadas), no recorte do personagem."""
    import numpy as np
    if mname not in _REFF:
        tmz = _load_tonemap(model['tonemap']); names = list(tmz['names']); k = names.index(mname)
        mat = tmz['mat'][30:30 + H, 57:57 + W]; tone = tmz['tone'][30:30 + H, 57:57 + W]
        m = mat == k; other = (mat >= 0) & ~m
        F = sm.geom_features(m, other)
        nt = len(model['materiais'][mname]['tons'])
        t = np.where(m, tone / max(nt - 1, 1), 0.0)
        _REFF[mname] = (m, F, t)
    return _REFF[mname]

def _local_weights(model, mname, mask, sm, lam=3.0, min_px=40):
    """Ridge ajustado só nos pixels da referência deste material dentro da área (dilatada) da peça."""
    import numpy as np
    from scipy import ndimage as _ndi
    m, F, t = _ref_feats(model, mname, sm)
    reg = _ndi.binary_dilation(mask, iterations=3) & m
    if reg.sum() < min_px: return None
    X = F[reg]; y = t[reg]
    w0 = np.array(model['materiais'][mname]['w'])
    # ridge com prior no modelo global: puxa para w0 quando há poucos dados
    A = X.T @ X + lam * np.eye(X.shape[1])
    return np.linalg.solve(A, X.T @ y + lam * w0)
def _load_tonemap(path):
    path = _resolve(path)
    if path not in _TM:
        import numpy as _np; z = _np.load(path); _TM[path] = {k: z[k] for k in z.files}
    return _TM[path]
def _resolve(path):
    import os as _o
    if _o.path.exists(path): return path
    here = _o.path.dirname(_o.path.abspath(__file__))
    for cand in (_o.path.join(here, _o.path.basename(path)), _o.path.join(here, '..', 'ml', _o.path.basename(path))):
        if _o.path.exists(cand): return cand
    return path

def _load_model(path):
    path = _resolve(path)
    if path not in _MODEL:
        import json as _j; _MODEL[path] = _j.load(open(path))
    return _MODEL[path]

def _shade_learned(model, mask, mname, other, gain, shift, blend, light_bias, local=True, noise=0.0, clean=2, orphan_fix=True, noise_kind='hash', hist_exclude=(), drop_tones=(), shift_lum=False, pos_bias=None, hist_exact=False, clean_lum=False):
    import numpy as np, sys as _s, os as _o
    _s.path.insert(0, _o.path.join(_o.path.dirname(_o.path.abspath(__file__)), '..', 'ml'))
    _s.path.insert(0, _o.path.dirname(_o.path.abspath(__file__)))
    import shade_model as sm
    mm = model['materiais'][mname]
    F = sm.geom_features(mask, other)
    w = np.array(mm['w'])
    if local and model.get('tonemap') and __import__('os').path.exists(_resolve(model['tonemap'])):
        wl = _local_weights(model, mname, mask, sm)
        if wl is not None: w = wl
    t_model = F[mask] @ w
    # heurística independente: luz de cima (normal para baixo escurece) + oclusão de cima
    t_heur = 0.5 * F[mask][:, 2] - 0.3 * F[mask][:, 3] + 0.8 * F[mask][:, 13]
    tz = lambda a: (a - a.mean()) / (a.std() + 1e-6)
    t = blend * tz(t_model) + (1 - blend) * tz(t_heur)
    t = t + light_bias[0] * F[mask][:, 1] + light_bias[1] * F[mask][:, 2]
    if pos_bias is not None:   # v14: viés por posição relativa na peça (xr, yr); negativo = mais claro naquela direção
        t = t + pos_bias[0] * tz(F[mask][:, 8]) + pos_bias[1] * tz(F[mask][:, 7])
    t = t * gain
    if noise > 0:  # ruído nas fronteiras de banda: tons intermediários intercalados
        ys, xs = np.nonzero(mask)
        if noise_kind == 'bayer':
            B4 = np.array([[0,8,2,10],[12,4,14,6],[3,11,1,9],[15,7,13,5]]) / 16.0 - 0.47
            t = t + noise * B4[ys % 4, xs % 4]
        else:  # irregular: hash determinístico por posição (sem padrão xadrez)
            h = ((xs * 73856093) ^ (ys * 19349663)) % 1000 / 1000.0 - 0.5
            t = t + noise * h
    tones = np.array(mm['tons']); freq = np.array(mm['freq_tons'], float)
    if local and model.get('tonemap') and __import__('os').path.exists(_resolve(model['tonemap'])):
        # distribuição local: tons que a referência usa neste material dentro da área da peça (dilatada)
        from scipy import ndimage as _ndi
        tmz = _load_tonemap(model['tonemap']); names = list(tmz['names'])
        if mname in names:
            k = names.index(mname)
            reg = mask.copy() if hist_exact else _ndi.binary_dilation(mask, iterations=3)   # v15: cota medida na área exata da peça (regra 48)
            sub_t = tmz['tone'][30:30 + H, 57:57 + W]; sub_m = tmz['mat'][30:30 + H, 57:57 + W]
            sel = reg & (sub_m == k) & (sub_t >= 0)
            for x0, y0, x1, y1 in hist_exclude:   # áreas que viram detalhe desenhado (olhos, nariz): não contam na cota de tons
                sel[y0:y1, x0:x1] = False
            if sel.sum() >= 25:
                freq = np.bincount(sub_t[sel], minlength=len(tones)).astype(float); freq /= freq.sum()
    for i in drop_tones:   # v14: tons de outro material que o segmentador contou neste (ex.: marrom da alça no verde)
        if 0 <= i < len(freq): freq[i] = 0.0
    if freq.sum() > 0: freq = freq / freq.sum()
    if shift and shift_lum:   # v14: desloca na ordem de luminância (a lista de tons não é ordenada: em leather o 6º tom é verde-azulado)
        lo = np.argsort(-(tones @ np.array([0.299, 0.587, 0.114])), kind='stable')
        fs = freq[lo]; fs = np.concatenate([np.zeros(shift), fs[:-shift]]); fs[-1] += 1 - fs.sum(); fs = np.maximum(fs, 0)
        freq = np.zeros_like(freq); freq[lo] = fs; freq = freq / freq.sum()
    elif shift:  # desloca a distribuição para tons mais escuros (luva, cinto)
        freq = np.concatenate([np.zeros(shift), freq[:-shift]]); freq[-1] += 1 - freq.sum(); freq = np.maximum(freq, 0)
        freq = freq / freq.sum()
    if clean_lum:   # v15 (regra 47): cota, ordem e limpeza na rampa ordenada por luminância, só com os tons permitidos
        drop = set(int(i) for i in drop_tones)
        rk = [i for i in np.argsort(-(tones @ np.array([0.299, 0.587, 0.114])), kind='stable') if i not in drop]
        fr = freq[rk]; fr = fr / fr.sum() if fr.sum() > 0 else np.ones(len(rk)) / len(rk)
        order = np.argsort(t, kind='stable'); bounds = np.round(np.cumsum(fr) * len(t)).astype(int)
        lvl = np.full(len(t), len(rk) - 1); start = 0
        for i, b in enumerate(bounds):
            lvl[order[start:b]] = i; start = b
        R2 = np.zeros(mask.shape, int); R2[mask] = lvl
        R2 = _clean_levels(R2, mask, iters=clean, orphan_fix=orphan_fix)   # mediana entre postos vizinhos de luminância
        L2 = np.zeros(mask.shape, int); L2[mask] = np.array(rk)[R2[mask]]
    else:
        order = np.argsort(t, kind='stable'); bounds = np.round(np.cumsum(freq) * len(t)).astype(int)
        lvl = np.full(len(t), len(tones) - 1); start = 0
        for i, b in enumerate(bounds):
            lvl[order[start:b]] = i; start = b
        L2 = np.zeros(mask.shape, int); L2[mask] = lvl
        L2 = _clean_levels(L2, mask, iters=clean, orphan_fix=orphan_fix)
    out = np.zeros(mask.shape + (3,), np.uint8); out[mask] = tones[L2[mask]]
    return out

def _clean_levels(L2, mask, iters=2, orphan_fix=True):
    """Mediana 3x3 restrita à máscara + remoção de pixels isolados (nível diferente de todos os 8 vizinhos)."""
    import numpy as np
    H_, W_ = L2.shape
    for _ in range(iters):
        P = np.pad(np.where(mask, L2, -1), 1, constant_values=-1)
        stack = np.stack([P[1+dy:1+dy+H_, 1+dx:1+dx+W_] for dy in (-1,0,1) for dx in (-1,0,1)], -1).astype(float)
        stack[stack < 0] = np.nan
        med = np.nanmedian(stack, -1)
        L2 = np.where(mask & ~np.isnan(med), np.round(med).astype(int), L2)
    if not orphan_fix: return L2
    # órfãos
    P = np.pad(np.where(mask, L2, -1), 1, constant_values=-1)
    neigh = np.stack([P[1+dy:1+dy+H_, 1+dx:1+dx+W_] for dy in (-1,0,1) for dx in (-1,0,1) if (dy, dx) != (0, 0)], -1)
    same = (neigh == L2[..., None]).any(-1)
    for y, x in zip(*np.nonzero(mask & ~same)):
        nb = neigh[y, x]; nb = nb[nb >= 0]
        if len(nb): L2[y, x] = np.bincount(nb).argmax()
    return L2

KNIT_TONES = [(159,151,96),(150,139,89),(145,132,87),(122,108,76),(111,97,70),(96,81,64),(87,67,51),(71,53,42)]
def _lum(c): return 0.299*c[0] + 0.587*c[1] + 0.114*c[2]
def _next_darker(c, tones):
    darker = [t for t in tones if _lum(t) < _lum(c) - 4]
    return max(darker, key=_lum) if darker else min(tones, key=_lum)

# oclusão só entre objetos diferentes: partes do mesmo corpo não se sombreiam por proximidade
BODY_GROUP = {'ear_tuft_l': 'cabeca', 'ear_tuft_r': 'cabeca', 'ear_in_l': 'cabeca', 'ear_in_r': 'cabeca', 'tail': 'cauda', 'tail_tip': 'cauda', 'head': 'cabeca', 'muzzle': 'cabeca', 'ear_l': 'cabeca', 'ear_r': 'cabeca', 'neck': 'cabeca', 'chest': 'cabeca'}

LAST_LAYERS = []

def render(v):
    LAST_LAYERS.clear()
    img = Image.new('RGBA', (W, H), (0,0,0,0))
    owner = [[None]*W for _ in range(H)]
    plist = parts(v)
    learned = v.get('learned')
    if learned:
        import numpy as np
        model = _load_model(learned)
        masks = {name: np.array(m, dtype=bool) for name, _, m in plist}
        union = np.zeros((H, W), bool)
        for mk in masks.values(): union |= mk
    for name, mat, m in plist:
        layer = Image.new('RGBA', (W, H), (0,0,0,0))
        lm = LEARNED_MAP.get(mat) if learned else None
        if lm and lm[0] in model['materiais']:
            mk = masks[name]
            # features na área VISÍVEL da peça (a referência só mostra o que está visível)
            later = np.zeros((H, W), bool); seen = False
            for n2, _, _ in plist:
                if seen: later |= masks[n2]
                if n2 == name: seen = True
            vis = mk & ~later
            if v.get('part', {}).get(name, {}).get('on_top'): vis = mk   # v15: peça redesenhada por cima de tudo (ver abaixo)
            grp = BODY_GROUP.get(name)
            other = union & ~mk
            if grp:
                for n2, m2 in masks.items():
                    if BODY_GROUP.get(n2) == grp: other &= ~m2
            g = v.get('gain', {}).get(mat, 1.0)
            pc = v.get('part', {}).get(name, {})   # v13: ajuste por peça (ex.: cabeça) sem mexer no material todo
            arr = _shade_learned(model, vis if vis.sum() >= 6 else mk, lm[0], other, pc.get('gain', g), pc.get('shift', lm[1]),
                                 pc.get('blend', v.get('blend', {}).get(mat, BLEND_DEFAULT.get(lm[0], 1.0))),
                                 pc.get('light_bias', v.get('light_bias', [0.0, 0.0])), local=pc.get('local_hist', v.get('local_hist', True)),
                                 noise=v.get('noise', {}).get(mat, 0.0), clean=pc.get('clean', v.get('clean', 2)), orphan_fix=v.get('orphan_fix', True), noise_kind=v.get('noise_kind', 'hash'),
                                 hist_exclude=[tuple(b) for b in pc.get('hist_exclude', [])],
                                 drop_tones=pc.get('drop_tones', v.get('drop_tones', {}).get(mat, [])), shift_lum=v.get('shift_lum', False), pos_bias=pc.get('pos_bias'), hist_exact=pc.get('hist_exact', False), clean_lum=v.get('clean_lum', False))
            if vis.sum() >= 6:   # área escondida recebe o tom base (não aparece no final)
                arr[mk & ~vis] = model['materiais'][lm[0]]['tons'][0]
            la = np.zeros((H, W, 4), np.uint8); la[..., :3] = arr; la[..., 3] = mk * 255
            layer = Image.fromarray(la, 'RGBA')
        else:
            shade_part(m, R[mat], layer, k=v.get('shade_k', {}).get(name, 0.28))
        img.alpha_composite(layer)
        LAST_LAYERS.append((name, layer))
        mp = m.load()
        for y in range(H):
            for x in range(W):
                if mp[x, y]: owner[y][x] = (name, mat)
    for name, mat, m in plist:   # v15: peças marcadas on_top (ex.: peito creme sobre a ponta do focinho) vão por cima
        if not v.get('part', {}).get(name, {}).get('on_top'): continue
        img.alpha_composite(dict(LAST_LAYERS)[name]); mp = m.load()
        for y in range(H):
            for x in range(W):
                if mp[x, y]: owner[y][x] = (name, mat)
    p = img.load()
    d = ImageDraw.Draw(img)
    # ---- detalhes desenhados à mão ----
    hx = v.get('head_dx', 0)
    # interior das orelhas e ponta da cauda: agora são peças (tail_tip, ear_in_l, ear_in_r) com sombreamento aprendido
    # ---- rosto (medidas extraídas: ml/extract.py marcos + ampliação da referência) ----
    # olhos inclinados para dentro: canto externo mais alto, pálpebra desce em direção ao focinho;
    # íris do lado interno, esclera clara do lado externo
    if v.get('face') == 'v13':
        _face_v13(d, p)
        if v.get('face_fix'): _face_fix(d, p, v['face_fix'])
    else:
        _face_v12(d, p)
    _rest(v, img, owner, p, d)
    return _outline(v, img, owner, p)

def _face_v13(d, p):
    """Rosto medido na referência ampliada com grade (coordenadas do recorte 136x204).
    Olho: pálpebra superior escura e grossa (2 px), íris escura 8x8 com tom mais quente embaixo, esclera rosada
    do lado de FORA, pálpebra inferior avermelhada, sobrancelha em arco. Boca: linha marrom horizontal centrada
    no nariz com realce claro acima e cantos subindo."""
    IRIS, IRIS_D, IRIS_W, HL = (70,31,37), (55,25,31), (70,26,22), (255,255,255)
    SCL, SCL2, SCL3 = (187,136,124), (170,122,111), (244,202,167)
    LID, LID2, LOW, LOW2, BROW = (70,26,22), (127,41,29), (170,62,41), (148,51,31), (184,72,37)
    # ---- olho esquerdo ----
    d.line([(53,64),(55,63),(57,62),(62,62),(64,63)], fill=LID); d.line([(52,63),(55,62)], fill=LID2)
    d.line([(55,63),(63,63)], fill=IRIS_D)
    d.polygon([(55,64),(59,64),(59,67),(55,67)], fill=SCL); d.line([(55,64),(55,66)], fill=SCL2)
    d.line([(56,67),(58,67)], fill=SCL3)
    d.polygon([(60,64),(65,64),(67,66),(67,69),(65,71),(62,71),(60,69)], fill=IRIS)
    d.line([(63,64),(64,65)], fill=IRIS_D); d.line([(66,66),(67,68)], fill=IRIS_W)
    d.line([(61,70),(65,70)], fill=LOW2); d.line([(62,71),(66,71)], fill=LOW)
    p[65,67] = HL + (255,)
    d.line([(57,61),(60,61)], fill=BROW); d.line([(62,59),(65,59)], fill=LOW); d.line([(64,60),(68,61)], fill=BROW)
    # ---- olho direito (íris à esquerda, esclera à direita = lado de fora) ----
    d.line([(88,64),(94,64)], fill=LOW); d.line([(89,65),(95,65)], fill=LID)
    d.polygon([(86,66),(92,66),(92,70),(90,71),(87,71),(86,69)], fill=IRIS)
    d.line([(87,66),(91,66)], fill=IRIS_D); d.line([(86,70),(91,70)], fill=IRIS_D)
    d.polygon([(93,66),(94,66),(94,69),(93,69)], fill=SCL); d.line([(92,67),(92,69)], fill=SCL2)
    d.line([(85,71),(90,71)], fill=LOW2); d.line([(86,72),(92,72)], fill=LOW)
    p[88,68] = HL + (255,)
    d.line([(85,64),(87,62),(90,60)], fill=BROW)
    # ---- nariz ----
    d.polygon([(75,77),(84,77),(85,79),(83,82),(77,82),(74,79)], fill=IRIS)       # escuro embaixo (linhas 80-82)
    d.line([(75,77),(82,77)], fill=(55,25,31))
    d.line([(76,78),(83,78)], fill=(127,69,59)); d.line([(76,79),(84,79)], fill=(127,69,59))   # reflexo largo em cima
    # ---- boca ----
    d.line([(71,84),(83,84)], fill=SCL3)
    d.line([(70,85),(85,85)], fill=(108,56,52))
    d.line([(66,83),(67,84),(69,84)], fill=(147,89,89)); d.line([(86,84),(87,83)], fill=(147,89,89))
    d.line([(68,88),(73,89),(81,89),(88,88)], fill=(127,69,59))   # contorno do queixo

def _face_fix(d, p, ff):
    """v15: correções de forma do rosto por cima do v13: listas de (pontos, tom) desenhadas como linha ou pixel."""
    for pts, tone in ff.get('lines', []):
        q = [tuple(a) for a in pts]
        if len(q) == 1: p[q[0][0], q[0][1]] = tuple(tone) + (255,)
        else: d.line(q, fill=tuple(tone))
    for box, tone in ff.get('rects', []):
        d.rectangle(box, fill=tuple(tone))

def _face_v12(d, p):
    SCL, IRIS, IRIS2, HL = (201,151,130), (70,26,22), (127,69,59), (255,255,255)
    BROW, LOWLID = (202,86,43), (170,62,41)   # sobrancelha e pálpebra inferior mais suaves (referência)
    # olho esquerdo (pálpebra +~11°)
    d.polygon([(55,65),(59,65),(60,70),(56,70)], fill=SCL)
    d.polygon([(59,64),(65,64),(67,67),(66,71),(61,71),(58,68)], fill=IRIS)
    d.line([(60,70),(66,70)], fill=IRIS2); d.line([(62,71),(65,71)], fill=IRIS2)
    d.line([(53,63),(57,63),(62,64),(66,65),(68,66)], fill=OUTLINE)
    d.line([(54,64),(57,64)], fill=OUTLINE)
    d.line([(56,72),(62,72),(66,72)], fill=LOWLID)
    p[64,66] = HL + (255,); p[65,66] = HL + (255,)
    d.line([(58,59),(63,59),(69,62)], fill=BROW)
    # olho direito (pálpebra -~6°, espelhado)
    d.polygon([(93,67),(97,66),(97,72),(93,72)], fill=SCL)
    d.polygon([(86,66),(92,66),(93,71),(91,73),(87,73),(85,70)], fill=IRIS)
    d.line([(86,72),(92,72)], fill=IRIS2); d.line([(87,73),(91,73)], fill=IRIS2)
    d.line([(98,65),(94,65),(90,66),(87,67),(85,67)], fill=OUTLINE)
    d.line([(97,66),(94,66)], fill=OUTLINE)
    d.line([(88,74),(95,74)], fill=LOWLID)
    p[88,68] = HL + (255,); p[89,68] = HL + (255,)
    d.line([(85,63),(90,61),(96,60)], fill=BROW)
    # nariz 10x5, arredondado, com reflexo
    d.polygon([(75,77),(85,77),(86,79),(83,82),(77,82),(74,79)], fill=OUTLINE)
    d.line([(77,78),(82,78)], fill=(108,56,52)); d.line([(78,79),(81,79)], fill=(112,46,50))
    # boca: traço central e sorriso subindo da esquerda para a direita
    MOUTH = (147,89,89)   # mais escuro que o creme sombreado, para a boca não sumir
    d.line([(80,83),(80,84)], fill=(112,46,50))
    d.line([(68,86),(73,87),(77,86),(80,84),(83,85),(87,84),(91,82)], fill=MOUTH)

def _rest(v, img, owner, p, d):
    # textura de tricô na túnica: grade diagonal de losangos 4x4 em tom de sombra
    KNIT_ON = set(v.get('knit_on', ['tunic', 'sleeve_l', 'sleeve_r', 'collar']))   # v15: peças com tricô
    for y in range(H):
        for x in range(W):
            o = owner[y][x]
            if not (o and o[0] in KNIT_ON): continue
            row = y // 3; off = 2 if row % 2 else 0
            if y % 3 == 0 or (x + off) % 4 == 0:
                c = p[x, y][:3]
                p[x, y] = _next_darker(c, KNIT_TONES) + (255,)  # próximo tom mais escuro e distinto do tom local
    cs = v.get('collar_shadow')   # v14: sombra projetada pela gola enrolada sobre a túnica (faixa logo abaixo da gola)
    if cs:
        tgt = set(cs.get('on', ['tunic', 'sleeve_l', 'sleeve_r'])); src = set(cs.get('from', ['collar']))
        for y in range(H):
            for x in range(W):
                o = owner[y][x]
                if not (o and o[0] in tgt): continue
                for k in range(1, cs.get('depth', 3) + 1):
                    if y - k >= 0 and owner[y-k][x] and owner[y-k][x][0] in src:
                        c = p[x, y][:3]
                        for _ in range(cs.get('steps', 2) if k <= cs.get('core', 1) else 1): c = _next_darker(c, KNIT_TONES)
                        p[x, y] = c + (255,); break
    # alça da bolsa (diagonal sobre a túnica)
    st = v.get('strap', {})   # v14: alça parametrizável (trajeto, larguras, tons, argola)
    spts = [tuple(q) for q in st.get('pts', [(50,97),(60,105),(72,115),(84,125),(90,131)])]
    sw = st.get('w', [5, 3]); sc = st.get('tones', [R['leath'][3], R['leath'][1], R['leath'][0]])
    under = set(st.get('under', []))   # peças que ficam POR CIMA da alça (ex.: gola enrolada)
    sl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); sd = ImageDraw.Draw(sl)
    sd.line(spts, fill=tuple(sc[0]) + (255,), width=sw[0])
    sd.line(spts, fill=tuple(sc[1]) + (255,), width=sw[1])
    hl = [tuple(q) for q in st.get('hl', [(51,96),(61,104),(73,114),(85,124)])]
    if hl: sd.line(hl, fill=tuple(sc[2]) + (255,), width=1)
    rg = st.get('ring', [60,103,65,108])
    if rg: sd.ellipse(rg, outline=tuple(st.get('ring_tone', (202,86,43))) + (255,))
    slp = sl.load()
    for y in range(H):
        for x in range(W):
            if slp[x, y][3] and not (owner[y][x] and owner[y][x][0] in under): p[x, y] = slp[x, y]
    # aba da bolsa
    bf = v.get('bag_flap')   # v15: borda inferior da aba (linha escura + filete claro acima), recortada na bolsa
    if bf:
        fl = Image.new('RGBA', (W, H), (0, 0, 0, 0)); fd = ImageDraw.Draw(fl)
        for pts, tone in bf.get('lines', []):
            fd.line([tuple(q) for q in pts], fill=tuple(tone) + (255,), width=1)
        flp = fl.load(); on = set(bf.get('on', ['bag', 'bagflap']))
        for y in range(H):
            for x in range(W):
                if flp[x, y][3] and owner[y][x] and owner[y][x][0] in on: p[x, y] = flp[x, y]
    # fivela
    bk = v.get('buckle', [66,134,72,140]); bi = v.get('buckle_in', R['belt'][1])
    if v.get('buckle_style') == 'ring':   # v14: argola redonda clara com miolo escuro (referência)
        d.ellipse(bk, outline=(204,128,105)); d.arc(bk, 180, 300, fill=(219,150,94))
        d.ellipse([bk[0]+2,bk[1]+2,bk[2]-2,bk[3]-2], fill=tuple(bi))
    else:
        d.rectangle(bk, fill=(178,112,74)); d.rectangle([bk[0]+2,bk[1]+2,bk[2]-2,bk[3]-2], fill=tuple(bi))
    # bordas das botas (cano)
    d.line([(51,187),(62,187)], fill=R['leath'][0]); d.line([(77,182),(88,182)], fill=R['leath'][0])
    # calça: punhos franzidos, divisão central, dobras
    for (x0,x1,y0) in ((47,64,171),(73,92,169)):
        d.line([(x0,y0),(x1,y0)], fill=R['teal'][3]); d.line([(x0,y0+1),(x1,y0+1)], fill=R['teal'][2])
        for x in range(x0+1, x1, 3): p[x, y0+2] = R['teal'][3] + (255,)
    d.line([(70,150),(70,168)], fill=R['teal'][3])
    for (x,y) in [(54+i//3,152+i) for i in range(10)] + [(84+i//5,150+i) for i in range(10)]:
        if owner[y][x] and owner[y][x][0] == 'pants': p[x,y] = R['teal'][2] + (255,)
    # botas: cano dobrado derivado da forma (4 linhas do topo de cada bota), sem coordenadas fixas
    for bn in ('boot_l', 'boot_r'):
        pts = [(x, y) for y in range(H) for x in range(W) if owner[y][x] and owner[y][x][0] == bn]
        if not pts: continue
        top = min(y for _, y in pts)
        for x, y in pts:
            if y == top: p[x, y] = R['leath'][2] + (255,)
            elif y <= top + 3: p[x, y] = R['leath'][3] + (255,)
    # cartuchos laranja no bolso
    ca = v.get('cartridges', {'xs': [62,64,66,68], 'y': [142,146]})
    if ca.get('style') == 'stack':   # v14: porta-cartuchos vertical, cartuchos empilhados
        x0, y0, x1, y1 = ca['box']
        d.rectangle([x0, y0, x1, y1], fill=R['leath'][4]); d.line([(x0, y0), (x0, y1)], fill=R['leath'][2])
        for cy in ca['ys']:
            d.rectangle([x0+1, cy, x1-1, cy+2], fill=(202,86,43)); d.line([(x0+1, cy), (x1-1, cy)], fill=(219,150,94))
            d.line([(x0+1, cy+3), (x1-1, cy+3)], fill=(127,41,29))
    else:
        for x in ca['xs']: d.line([(x,ca['y'][0]),(x,ca['y'][1])], fill=R['fur'][1]); p[x,ca['y'][0]] = (219,150,94,255)
    # lâmina: fio claro e lombada escura
    d.line([(104,118),(133,91)], fill=R['blade'][0]); d.line([(108,121),(133,97)], fill=R['blade'][2])
    # guarda perpendicular
    d.line([(99,113),(111,127)], fill=R['leath'][2], width=3); d.line([(100,113),(111,125)], fill=(178,112,74))
    # cabo da espada
    d.line([(100,122),(106,128)], fill=(70,26,22), width=2)

def _outline(v, img, owner, p):
    # ---- recorte: detalhe nunca sai da união das peças (evita buracos e franjas quando a forma muda) ----
    for y in range(H):
        for x in range(W):
            if p[x, y][3] and owner[y][x] is None: p[x, y] = (0, 0, 0, 0)
    # ---- contorno ----
    out = img.copy(); op = out.load()
    SKIP = [set(q) for q in v.get('inner_skip', [])]   # v15: pares de peças sem contorno interno (ex.: bochecha creme x pelo)
    FORCE = [set(q) for q in v.get('inner_force', [])]   # v15: contorno interno entre peças do MESMO material (ex.: gola x túnica)
    ITONE = {frozenset(k.split('|')): t for k, t in v.get('inner_tone', {}).items()}   # v15: tom do contorno interno por par de peças
    for y in range(H):
        for x in range(W):
            if p[x, y][3] == 0: continue
            edge = any(not (0 <= x+dx < W and 0 <= y+dy < H) or p[x+dx, y+dy][3] == 0 for dx, dy in ((1,0),(-1,0),(0,1),(0,-1)))
            if edge:
                lit = any(not (0 <= x+dx < W and 0 <= y+dy < H) or p[x+dx, y+dy][3] == 0 for dx, dy in ((-1,0),(0,-1)))
                o = owner[y][x]
                lm = LEARNED_MAP.get(o[1]) if (o and v.get('learned_outline') and v.get('learned')) else None
                if lm and _load_model(v['learned'])['materiais'].get(lm[0], {}).get('contorno'):
                    cc = _load_model(v['learned'])['materiais'][lm[0]]['contorno']
                    op[x, y] = tuple(cc[0][1] if (lit or len(cc) < 2) else cc[min(1, len(cc)-1)][1]) + (255,)
                elif v.get('sel_outline') and lit and o and o[1] in R:
                    op[x, y] = R[o[1]][4 if o[1] != 'cream' else 3] + (255,)
                else:
                    op[x, y] = OUTLINE + (255,)
            elif v.get('inner_lines', True):
                # contorno interno seletivo: borda entre partes de materiais diferentes, só no lado de baixo/direita da parte da frente
                o = owner[y][x]
                for dx, dy in ((0,1),(1,0)):
                    if 0 <= x+dx < W and 0 <= y+dy < H:
                        o2 = owner[y+dy][x+dx]
                        if o and o2 and (o[1] != o2[1] or {o[0], o2[0]} in FORCE) and o[0] != o2[0] and o2[1] not in ('blade',) and not ({o[0], o2[0]} in SKIP):
                            ramp = R[o2[1]]
                            op[x+dx, y+dy] = tuple(ITONE.get(frozenset((o[0], o2[0])), ramp[-1])) + (255,)
    return out

def to_canvas(sprite):
    c = Image.new('RGBA', (256, 256), (0,0,0,0)); c.alpha_composite(sprite, (57, 30)); return c

if __name__ == '__main__':
    outdir = sys.argv[1]; ver = sys.argv[2] if len(sys.argv) > 2 else 'v1'
    v = json.loads(sys.argv[3]) if len(sys.argv) > 3 else {}
    os.makedirs(outdir, exist_ok=True)
    s = render(v)
    to_canvas(s).save(f'{outdir}/fox_{ver}.png')
    print('ok', ver)
