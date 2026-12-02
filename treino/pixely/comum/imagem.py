"""Pré-processamento de imagem do pixely sem PyTorch (só numpy): usado no treino, no `predict`, no revisor e na
inferência via ONNX Runtime. Antes estes trechos viviam em `train.py` e `predict.py`, que importam torch.
"""
import math, colorsys
import numpy as np

PATCH, CANVAS = 32, 64

def native_scale(a):
    """Maior fator inteiro k tal que a imagem é ampliação nearest exata por k (igual ao build_dataset)."""
    H, W = a.shape[:2]
    for k in (8, 6, 5, 4, 3, 2):
        if H % k or W % k: continue
        small = a[::k, ::k]
        if np.array_equal(np.repeat(np.repeat(small, k, 0), k, 1), a): return k
    return 1

def to_array(a):
    """RGBA uint8 (H, W, 4) -> float32 (4, H, W): RGB em [-1, 1] pré-multiplicado pelo alfa (transparente = 0), alfa em [0, 1]."""
    x = a.astype(np.float32) / 255.0
    x[..., :3] = (x[..., :3] - 0.5) / 0.5 * x[..., 3:4]
    return np.ascontiguousarray(x.transpose(2, 0, 1))

def unicas_rgb(px, return_inverse=False, return_counts=False):
    """Igual a np.unique(px, axis=0) para linhas RGB uint8 (N, 3), mas ~10x mais rápido: empacota cada cor num inteiro
    r<<16 | g<<8 | b (a ordem crescente do código é a mesma ordem lexicográfica de (r, g, b)), então devolve as mesmas
    cores, na mesma ordem, com o mesmo inverse e as mesmas contagens."""
    px = np.asarray(px)
    cod = (px[:, 0].astype(np.int32) << 16) | (px[:, 1].astype(np.int32) << 8) | px[:, 2].astype(np.int32)
    res = np.unique(cod, return_inverse=return_inverse, return_counts=return_counts)
    u = res[0] if isinstance(res, tuple) else res
    cols = np.stack([(u >> 16) & 255, (u >> 8) & 255, u & 255], -1).astype(px.dtype)
    return (cols,) + tuple(res[1:]) if isinstance(res, tuple) else cols

def hue_rotate(a, dh):
    m = a[..., 3] > 0
    if dh == 0 or not m.any(): return a
    b = a.copy(); cols, inv = unicas_rgb(a[m][:, :3], return_inverse=True)
    new = []
    for r, g, bl in cols / 255.0:
        h, l, s = colorsys.rgb_to_hls(r, g, bl); new.append(colorsys.hls_to_rgb((h + dh) % 1, l, s))
    vals = b[m]; vals[:, :3] = (np.array(new) * 255).round().astype(np.uint8)[inv.ravel()]; b[m] = vals
    return b

def patch_of(a, rng, size=PATCH):
    """Recorte size x size com >= 40% opaco (pad se o sprite for menor)."""
    H, W = a.shape[:2]
    if H < size or W < size:
        c = np.zeros((max(H, size), max(W, size), 4), np.uint8)
        y0, x0 = (c.shape[0] - H) // 2, (c.shape[1] - W) // 2; c[y0:y0 + H, x0:x0 + W] = a; a = c; H, W = a.shape[:2]
    best = None
    for _ in range(8):
        y, x = rng.integers(0, H - size + 1), rng.integers(0, W - size + 1)
        p = a[y:y + size, x:x + size]; cov = (p[..., 3] > 0).mean()
        if best is None or cov > best[0]: best = (cov, p)
        if cov >= 0.4: break
    return best[1]

def place_native(a, size, rng=None):
    """Sprite inteiro em escala NATIVA num canvas size x size (posição aleatória se rng); maior que o canvas: recorte
    size x size com mais cobertura (sem reduzir: reduzir apagaria os defeitos de pixel que o crítico procura)."""
    H, W = a.shape[:2]
    if H > size or W > size:
        a = patch_of(a, rng if rng is not None else np.random.default_rng(0), size)[:size, :size]; H, W = a.shape[:2]
    c = np.zeros((size, size, a.shape[2]), np.uint8)
    if rng is not None: y0, x0 = int(rng.integers(0, size - H + 1)), int(rng.integers(0, size - W + 1))
    else: y0, x0 = (size - H) // 2, (size - W) // 2
    c[y0:y0 + H, x0:x0 + W] = a
    return c

def fit_canvas(a, size=CANVAS, rng=None):
    """Encaixa o sprite em size x size por fator INTEIRO (nearest), sem reamostragem fracionária."""
    H, W = a.shape[:2]; m = max(H, W)
    if m > size:
        k = math.ceil(m / size); a = a[::k, ::k]
    else:
        k = max(1, size // m); a = np.repeat(np.repeat(a, k, 0), k, 1)
    H, W = a.shape[:2]; c = np.zeros((size, size, 4), np.uint8)
    if rng is not None: y0, x0 = int(rng.integers(0, size - H + 1)), int(rng.integers(0, size - W + 1))
    else: y0, x0 = (size - H) // 2, (size - W) // 2
    c[y0:y0 + H, x0:x0 + W] = a[:size, :size]
    return c

def sigmoid(x): return (1 / (1 + np.exp(-x))).astype(x.dtype)

def softmax(x, eixo=-1):
    e = np.exp(x - x.max(eixo, keepdims=True)); return e / e.sum(eixo, keepdims=True)
