"""Inferência do gerador condicionado sem PyTorch: ONNX Runtime + numpy (mesma matemática de `modelo.py`).

O modelo exportado (`integracao/exportar.py`) prevê x0 a partir de (xt, src, t, ds, dt, ta). A amostragem é de Euler de
t = 1 a 0. A saída tem alfa binário e cores encaixadas na paleta do sprite de origem, em escala nativa.
O ruído inicial vem do numpy (`default_rng(semente)`), então a mesma semente não reproduz o `amostrar.py` (torch).
"""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely.imagem import native_scale

DIRS = ['costas', 'esquerda', 'frente', 'direita']
TAREFAS = ['direcao', 'proximo_quadro']

def para_array(a):
    """RGBA uint8 (H, W, 4) -> float32 (4, H, W) em [-1, 1]; RGB pré-multiplicado pelo alfa (igual a `modelo.para_tensor`)."""
    x = a.astype(np.float32) / 255.0
    rgb = (x[..., :3] * 2 - 1) * x[..., 3:4]
    return np.ascontiguousarray(np.concatenate([rgb, x[..., 3:4] * 2 - 1], -1).transpose(2, 0, 1))

def para_rgba(x, src_rgba):
    """(4, H, W) em [-1, 1] -> RGBA uint8 com alfa binário e cores da paleta do sprite de origem (igual a `modelo.para_rgba`)."""
    a = x.transpose(1, 2, 0); al = a[..., 3] > 0
    rgb = np.clip((a[..., :3] + 1) / 2, 0, 1) * 255
    out = np.zeros(a.shape[:2] + (4,), np.uint8); out[..., 3] = al * 255
    pal = np.unique(src_rgba[src_rgba[..., 3] > 0][:, :3], axis=0).astype(float)
    if len(pal):
        v = rgb[al]; idx = np.argmin(((v[:, None] - pal[None]) ** 2).sum(-1), 1)
        out[al, :3] = pal[idx].astype(np.uint8)
    return out

def preparar(a, lado=64):
    """Desfaz ampliação inteira, recorta e centraliza com os pés na base de um canvas lado x lado (igual a `amostrar.preparar`)."""
    a = a.copy(); a[a[..., 3] < 128] = 0; a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    k = native_scale(a)
    if k > 1: a = a[::k, ::k]
    ys, xs = np.nonzero(a[..., 3]); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    H, W = a.shape[:2]
    if H > lado or W > lado: raise ValueError(f'sprite {W}x{H} maior que {lado}x{lado} em escala nativa')
    c = np.zeros((lado, lado, 4), np.uint8); y0 = lado - 2 - H if H <= lado - 2 else 0; x0 = (lado - W) // 2
    c[y0:y0 + H, x0:x0 + W] = a
    return c

def gerar(sess, src, de, para, tarefa='direcao', passos=8, semente=0, ruido=None):
    """src: canvas RGBA (64, 64, 4) de `preparar`. Devolve o sprite RGBA recortado."""
    s = para_array(src)[None]
    x = ruido if ruido is not None else np.random.default_rng(semente).standard_normal(s.shape).astype(np.float32)
    f = {'src': s, 'ds': np.array([DIRS.index(de)]), 'dt': np.array([DIRS.index(para)]), 'ta': np.array([TAREFAS.index(tarefa)])}
    ts = np.linspace(1.0, 0.0, passos + 1, dtype=np.float32)
    for i in range(passos):
        t, tn = ts[i], ts[i + 1]
        x0 = sess.run(None, f | {'xt': x, 't': np.array([t], np.float32)})[0]
        x = x0 if tn <= 0 else x + (tn - t) * (x - x0) / t
    out = para_rgba(x[0], src); ys, xs = np.nonzero(out[..., 3])
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1] if len(ys) else out
