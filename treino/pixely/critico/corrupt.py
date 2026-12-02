"""Corrupções sintéticas que reproduzem defeitos reais de pixel art (rótulos do crítico do pixely).

Cada função recebe um sprite RGBA (uint8, alfa binário) e devolve uma cópia corrompida.
Os 'materiais' são aproximados por agrupamento de cores pela crominância (a*, b*), independente da luminância,
de modo que luz e sombra de um mesmo material caem no mesmo grupo.

v0.3: as corrupções valem também para recortes OPACOS (cena, tile, fundo). Em recorte opaco o pillow usa a distância à
borda de cada região de material (não à borda do recorte) e o contorno preto não se aplica (não há silhueta); o
'reamostrado' passou a cobrir as formas comuns de perder a grade de pixel: bilinear não inteiro, desfoque, JPEG e
redução bicúbica.
"""
import numpy as np
from scipy import ndimage as ndi
from pixely.comum.imagem import unicas_rgb

DEFEITOS = ['limpo', 'flat', 'pillow', 'bandas', 'chuvisco', 'contorno_preto', 'reamostrado']
# v0.4: regras da §6 da skill como defeitos sintéticos (o crítico passa a reforçar as regras de estilo)
# 'grade': grade de pixel desalinhada, o defeito típico do pseudo pixel art de geradores de difusão (amostragem do
# centro do bloco com período errado: linhas/colunas duplicadas ou puladas e pixels misturados na fronteira)
DEFEITOS_V4 = DEFEITOS + ['doubles', 'degraus', 'alfa_parcial', 'rgb_float', 'preto_puro', 'grade']

def _lab(rgb):
    c = rgb.astype(float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def materials(a, k=4, rng=None):
    """Rótulo de material por pixel (-1 transparente, -2 contorno muito escuro)."""
    m = a[..., 3] > 0
    cols, inv = unicas_rgb(a[m][:, :3], return_inverse=True)
    lab = _lab(cols)
    dark = lab[:, 0] < 22
    ab = lab[:, 1:]
    k = max(1, min(k, len(cols) // 2))
    rng = rng or np.random.default_rng(0)
    cent = ab[rng.choice(len(ab), k, replace=False)]
    for _ in range(12):
        lbl = np.argmin(((ab[:, None] - cent[None]) ** 2).sum(-1), 1)
        for j in range(k):
            if (lbl == j).any(): cent[j] = ab[lbl == j].mean(0)
    lbl = np.where(dark, -2, lbl)
    out = np.full(a.shape[:2], -1); out[m] = lbl[inv.ravel()]
    return out, cols, lab, inv

def _tones(a, msk):
    cols, cnt = unicas_rgb(a[msk][:, :3], return_counts=True)
    L = _lab(cols)[:, 0]; o = np.argsort(-L)
    return cols[o], cnt[o]

def flat(a, rng):
    """Sombreamento chapado: cada material vira seu tom mais frequente."""
    b = a.copy(); mat, *_ = materials(a, rng=rng)
    for j in np.unique(mat[mat >= 0]):
        msk = mat == j
        cols, cnt = _tones(a, msk); b[msk, :3] = cols[np.argmax(cnt)]
    return b

def is_opaque(a, thr=0.98):
    return bool((a[..., 3] > 0).mean() > thr)

def pillow(a, rng):
    """Pillow shading: tom pela distância à borda da silhueta (escuro na borda, claro no miolo), sem fonte de luz.
    Recorte opaco: distância à borda da região de cada material."""
    b = a.copy(); mat, *_ = materials(a, rng=rng)
    op = is_opaque(a)
    dist = None if op else ndi.distance_transform_edt(a[..., 3] > 0)
    for j in np.unique(mat[mat >= 0]):
        msk = mat == j
        cols, cnt = _tones(a, msk)
        if len(cols) < 2: continue
        d = (ndi.distance_transform_edt(np.pad(msk, 1))[1:-1, 1:-1] if op else dist)[msk]; order = np.argsort(-d, kind='stable')        # miolo primeiro -> tons claros
        bounds = np.round(np.cumsum(cnt / cnt.sum()) * len(d)).astype(int)
        lv = np.zeros(len(d), int); s = 0
        for i, e in enumerate(bounds): lv[order[s:e]] = i; s = e
        vals = b[msk]; vals[:, :3] = cols[lv]; b[msk] = vals
    return b

def bandas(a, rng):
    """Poucos tons por material (2): bandas largas, sem meio-tom."""
    b = a.copy(); mat, *_ = materials(a, rng=rng)
    for j in np.unique(mat[mat >= 0]):
        msk = mat == j
        cols, cnt = _tones(a, msk)
        if len(cols) < 3: continue
        L = _lab(a[msk][:, :3])[:, 0]; thr = np.median(L)
        light, darkc = cols[0], cols[min(len(cols) - 1, max(1, len(cols) * 2 // 3))]
        vals = b[msk]; vals[:, :3] = np.where((L >= thr)[:, None], light, darkc); b[msk] = vals
    return b

def chuvisco(a, rng, frac=0.05):
    """Pixels isolados aleatórios no interior (ruído, não textura)."""
    b = a.copy(); m = a[..., 3] > 0
    inner = ndi.binary_erosion(m)
    ys, xs = np.nonzero(inner)
    if len(ys) == 0: return b
    n = max(1, int(frac * len(ys))); idx = rng.choice(len(ys), n, replace=False)
    pal = unicas_rgb(a[m][:, :3])
    b[ys[idx], xs[idx], :3] = pal[rng.integers(0, len(pal), n)]
    return b

def contorno_preto(a, rng):
    """Contorno da silhueta inteiro em quase-preto uniforme."""
    b = a.copy(); m = a[..., 3] > 0
    edge = m & ~ndi.binary_erosion(m)
    b[edge, :3] = (12, 10, 14)
    return b

def _rebin(b, a):
    b[..., 3] = np.where(b[..., 3] >= 128, 255, 0); b[b[..., 3] == 0] = 0
    if is_opaque(a): b[..., 3] = 255
    return b

def reamostrado(a, rng, modo=None):
    """Perda da grade de pixel. modo (sorteado se None):
    bilinear  reamostragem não inteira (x1,3-1,8) e volta: cores intermediárias e serrilhado irregular (v0.1/v0.2)
    desfoque  gaussiano leve (sigma 0,5-1,2)
    jpeg      compressão JPEG (qualidade 30-85) do RGB
    bicubico  redução bicúbica (x0,5-0,8) e ampliação de volta"""
    from PIL import Image, ImageFilter
    import io
    H, W = a.shape[:2]
    modo = modo or ['bilinear', 'bilinear', 'desfoque', 'jpeg', 'bicubico'][int(rng.integers(0, 5))]
    im = Image.fromarray(a)
    if modo == 'bilinear':
        f = rng.uniform(1.3, 1.8)
        im = im.resize((max(2, int(W * f)), max(2, int(H * f))), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    elif modo == 'desfoque':
        im = im.filter(ImageFilter.GaussianBlur(float(rng.uniform(0.5, 1.2))))
    elif modo == 'bicubico':
        f = rng.uniform(0.5, 0.8)
        im = im.resize((max(2, int(W * f)), max(2, int(H * f))), Image.BICUBIC).resize((W, H), Image.BICUBIC)
    elif modo == 'jpeg':
        buf = io.BytesIO(); Image.fromarray(a[..., :3]).save(buf, 'JPEG', quality=int(rng.integers(30, 86)))
        rgb = np.array(Image.open(io.BytesIO(buf.getvalue())).convert('RGB'))
        b = a.copy(); b[..., :3] = rgb; b[b[..., 3] == 0] = 0
        return b
    return _rebin(np.array(im.convert('RGBA')), a)

# ------------------------------------------------------------------ v0.4: regras da skill (§6)
def _borda(m):
    return m & ~ndi.binary_erosion(m)

def doubles(a, rng):
    """'Linhas de 1 px sem doubles': engrossa trechos do contorno/linhas de 1 px com pixels redundantes em L, na cor
    do próprio traço (do lado de dentro em sprite; ao longo das linhas finas em recorte opaco)."""
    b = a.copy(); m = a[..., 3] > 0
    L = _lab(a[..., :3])[..., 0]
    if is_opaque(a):   # linhas: pixel bem mais escuro que a vizinhança
        loc = ndi.uniform_filter(L, 3); linha = (L < loc - 12)
    else: linha = _borda(m)
    ys, xs = np.nonzero(linha)
    if len(ys) < 4: return b
    H, W = m.shape; n = max(2, int(len(ys) * rng.uniform(0.15, 0.35)))
    idx = rng.choice(len(ys), n, replace=False)
    viz = [(0, 1), (1, 0), (0, -1), (-1, 0)]
    for i in idx:
        y, x = ys[i], xs[i]
        for dy, dx in [viz[j] for j in rng.permutation(4)]:
            yy, xx = y + dy, x + dx
            if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not linha[yy, xx]:
                b[yy, xx, :3] = a[y, x, :3]; break
    return b

def degraus(a, rng):
    """'Diagonais e curvas com degraus regulares': desloca a silhueta em ±1 px em trechos aleatórios de borda,
    tornando a sequência de degraus errática (jaggies). Recorte opaco: o mesmo nas fronteiras entre materiais."""
    b = a.copy(); m = a[..., 3] > 0; H, W = m.shape
    if is_opaque(a):
        mat, *_ = materials(a, rng=rng)
        fr = np.zeros_like(m)
        fr[:, 1:] |= mat[:, 1:] != mat[:, :-1]; fr[1:] |= mat[1:] != mat[:-1]
        ys, xs = np.nonzero(fr)
        if len(ys) < 4: return b
        idx = rng.choice(len(ys), max(2, len(ys) // 5), replace=False)
        for i in idx:
            y, x = ys[i], xs[i]; dy, dx = [(0, 1), (1, 0), (0, -1), (-1, 0)][int(rng.integers(0, 4))]
            if 0 <= y + dy < H and 0 <= x + dx < W: b[y + dy, x + dx] = a[y, x]
        return b
    e = _borda(m); ys, xs = np.nonzero(e)
    if len(ys) < 6: return b
    inner = ndi.binary_erosion(m)
    for i in rng.choice(len(ys), max(2, len(ys) // 5), replace=False):
        y, x = ys[i], xs[i]
        if rng.random() < 0.5:   # morde: o pixel de borda some
            if inner[max(0, y - 1):y + 2, max(0, x - 1):x + 2].any(): b[y, x] = 0
        else:                    # cresce: um pixel novo para fora, com a cor da borda
            for dy, dx in [(0, 1), (1, 0), (0, -1), (-1, 0)]:
                yy, xx = y + dy, x + dx
                if 0 <= yy < H and 0 <= xx < W and not m[yy, xx]: b[yy, xx] = a[y, x]; break
    return b

def alfa_parcial(a, rng):
    """'Alfa binário em tudo': borda com alfa intermediário (AA por transparência), glow/sombra semitransparente.
    Recorte opaco: tom misturado com o vizinho (equivalente a camada semitransparente achatada)."""
    b = a.copy(); m = a[..., 3] > 0
    if is_opaque(a):
        cor = rng.integers(0, 256, 3); w = rng.uniform(0.25, 0.6)
        yy, xx = np.mgrid[:m.shape[0], :m.shape[1]]
        cy, cx, r = rng.uniform(0, m.shape[0]), rng.uniform(0, m.shape[1]), rng.uniform(6, 20)
        g = np.clip(1 - np.hypot(yy - cy, xx - cx) / r, 0, 1)[..., None] * w
        b[..., :3] = np.round(a[..., :3] * (1 - g) + cor * g).astype(np.uint8); return b
    fora = ndi.binary_dilation(m, iterations=int(rng.integers(1, 3))) & ~m
    e = _borda(m)
    b[e, 3] = rng.integers(90, 200, e.sum())
    if rng.random() < 0.6:   # halo/sombra semitransparente
        ys, xs = np.nonzero(fora)
        b[ys, xs, :3] = a[m][:, :3].mean(0).astype(np.uint8) // 2; b[ys, xs, 3] = rng.integers(40, 140, len(ys))
    return b

def rgb_float(a, rng):
    """'Nunca multiplique ou ajuste RGB em float na imagem toda': gradiente multiplicativo contínuo sobre a peça,
    gerando dezenas de cores fora da rampa (sem perder a grade, ao contrário do reamostrado)."""
    b = a.copy(); m = a[..., 3] > 0; H, W = m.shape
    yy, xx = np.mgrid[:H, :W].astype(float)
    ang = rng.uniform(0, 2 * np.pi)
    t = (np.cos(ang) * xx + np.sin(ang) * yy); t = (t - t.min()) / max(np.ptp(t), 1)
    k = rng.uniform(0.55, 0.8) + t * rng.uniform(0.4, 0.7)
    tint = 1 + rng.uniform(-0.12, 0.12, 3)
    v = a[..., :3].astype(float) * k[..., None] * tint
    b[m, :3] = np.clip(np.round(v[m]), 0, 255).astype(np.uint8)
    return b

def preto_puro(a, rng):
    """'Sombras com tons da paleta, nunca preto puro': o tom mais escuro de cada material vira preto puro, e a
    sombra cresce 1 px para dentro do material."""
    b = a.copy(); mat, *_ = materials(a, rng=rng)
    for j in np.unique(mat[mat >= 0]):
        msk = mat == j
        cols, cnt = _tones(a, msk)
        if len(cols) < 3: continue
        esc = msk & np.all(a[..., :3] == cols[-1], -1)
        fr = esc.sum() / msk.sum()
        if fr > 0.35: continue                     # tom mais escuro é a cor base: não é sombra
        if fr < 0.15: esc = ndi.binary_dilation(esc) & msk & ~np.all(a[..., :3] == cols[0], -1)
        b[esc, :3] = 0
    return b

def grade(a, rng):
    """Grade desalinhada: reamostra linhas e colunas com período 0,8-1,25 e fase sorteada (duplica ou pula
    linhas/colunas, como extrair `img[c::k, c::k]` com k errado) e mistura 10-25% dos pixels de fronteira com o
    vizinho (bloco amostrado na transição; v0.5: sempre)."""
    H, W = a.shape[:2]
    def idx(n):
        p = rng.uniform(0.8, 1.25)
        while abs(p - 1) < 0.08: p = rng.uniform(0.8, 1.25)
        return np.clip(np.floor((np.arange(n) + rng.uniform(0, 1)) * p).astype(int), 0, n - 1)
    b = a[idx(H)][:, idx(W)].copy()
    if True:   # v0.5: a mistura na fronteira é SEMPRE aplicada; só a duplicação de linhas imitava a irregularidade legítima
               # da arte feita à mão (no v0.4 a 'grade' saía invertida nos sintéticos: AUC 0,36)
        m = b[..., 3] > 0
        dif = np.zeros(m.shape, bool); dif[:, 1:] |= np.any(b[:, 1:] != b[:, :-1], -1); dif[1:] |= np.any(b[1:] != b[:-1], -1)
        ys, xs = np.nonzero(dif & m & np.roll(m, 1, 1))
        if len(ys):
            sel = rng.random(len(ys)) < rng.uniform(0.10, 0.25)
            ys, xs = ys[sel], xs[sel]
            b[ys, xs, :3] = ((b[ys, xs, :3].astype(int) + b[ys, np.maximum(xs - 1, 0), :3]) // 2).astype(np.uint8)
    return b

FUNCS = {'flat': flat, 'pillow': pillow, 'bandas': bandas, 'chuvisco': chuvisco, 'contorno_preto': contorno_preto, 'reamostrado': reamostrado,
         'doubles': doubles, 'degraus': degraus, 'alfa_parcial': alfa_parcial, 'rgb_float': rgb_float, 'preto_puro': preto_puro, 'grade': grade}

def aplicavel(a, defeito):
    """Contorno preto não se aplica a recorte opaco (não há silhueta)."""
    return not (defeito == 'contorno_preto' and is_opaque(a))

def apply(a, defeito, rng):
    if defeito == 'limpo' or not (a[..., 3] > 0).any(): return a     # imagem vazia: nada a corromper
    return FUNCS[defeito](a, rng)

def changed_frac(a, b):
    m = (a[..., 3] > 0) | (b[..., 3] > 0)
    return float((np.any(a != b, -1) & m).sum() / max(m.sum(), 1))
