"""Corrupções sintéticas que reproduzem defeitos reais de pixel art (rótulos do crítico do pixely).

Cada função recebe um sprite RGBA (uint8, alfa binário) e devolve uma cópia corrompida.
Os 'materiais' são aproximados por agrupamento de cores pela crominância (a*, b*), independente da luminância,
de modo que luz e sombra de um mesmo material caem no mesmo grupo.
"""
import numpy as np
from scipy import ndimage as ndi

DEFEITOS = ['limpo', 'flat', 'pillow', 'bandas', 'chuvisco', 'contorno_preto', 'reamostrado']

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
    cols, inv = np.unique(a[m][:, :3], axis=0, return_inverse=True)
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
    cols, cnt = np.unique(a[msk][:, :3], axis=0, return_counts=True)
    L = _lab(cols)[:, 0]; o = np.argsort(-L)
    return cols[o], cnt[o]

def flat(a, rng):
    """Sombreamento chapado: cada material vira seu tom mais frequente."""
    b = a.copy(); mat, *_ = materials(a, rng=rng)
    for j in np.unique(mat[mat >= 0]):
        msk = mat == j
        cols, cnt = _tones(a, msk); b[msk, :3] = cols[np.argmax(cnt)]
    return b

def pillow(a, rng):
    """Pillow shading: tom pela distância à borda da silhueta (escuro na borda, claro no miolo), sem fonte de luz."""
    b = a.copy(); mat, *_ = materials(a, rng=rng)
    dist = ndi.distance_transform_edt(a[..., 3] > 0)
    for j in np.unique(mat[mat >= 0]):
        msk = mat == j
        cols, cnt = _tones(a, msk)
        if len(cols) < 2: continue
        d = dist[msk]; order = np.argsort(-d, kind='stable')        # miolo primeiro -> tons claros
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
    pal = np.unique(a[m][:, :3], axis=0)
    b[ys[idx], xs[idx], :3] = pal[rng.integers(0, len(pal), n)]
    return b

def contorno_preto(a, rng):
    """Contorno da silhueta inteiro em quase-preto uniforme."""
    b = a.copy(); m = a[..., 3] > 0
    edge = m & ~ndi.binary_erosion(m)
    b[edge, :3] = (12, 10, 14)
    return b

def reamostrado(a, rng):
    """Reamostragem não inteira (bilinear) e volta: cores intermediárias e serrilhado irregular."""
    from PIL import Image
    H, W = a.shape[:2]
    f = rng.uniform(1.3, 1.8)
    im = Image.fromarray(a).resize((max(2, int(W * f)), max(2, int(H * f))), Image.BILINEAR).resize((W, H), Image.BILINEAR)
    b = np.array(im); b[..., 3] = np.where(b[..., 3] >= 128, 255, 0); b[b[..., 3] == 0] = 0
    return b

FUNCS = {'flat': flat, 'pillow': pillow, 'bandas': bandas, 'chuvisco': chuvisco, 'contorno_preto': contorno_preto, 'reamostrado': reamostrado}

def apply(a, defeito, rng):
    if defeito == 'limpo': return a
    return FUNCS[defeito](a, rng)

def changed_frac(a, b):
    m = (a[..., 3] > 0) | (b[..., 3] > 0)
    return float((np.any(a != b, -1) & m).sum() / max(m.sum(), 1))
