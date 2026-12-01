"""Mede contraste, saturação e densidade de detalhe por plano (perspectiva atmosférica).
Uso: python3 -I medir_planos.py
- gerações: frente = 20% de baixo; fundo = faixa 20–45% da altura na metade direita (colina, vila, castelo).
- referência CC0 (Superpowers Backgrounds, camadas de parallax separadas): camada longe × perto do mesmo cenário.
Métricas: contraste = desvio de L*; saturação = croma médio (C*ab); detalhe = fração de pixels com cor diferente do
vizinho à direita ou abaixo (mudança de cor por pixel)."""
import json, os, sys
import numpy as np
from PIL import Image

def lab(rgb):
    c = rgb.astype(float) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    x = c @ M.T / [0.95047, 1, 1.08883]; f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def metr(rgb, m):
    L = lab(rgb)
    r = rgb.astype(int); code = r[..., 0] * 65536 + r[..., 1] * 256 + r[..., 2]
    ch = np.zeros(m.shape, bool)
    ch[:, :-1] |= (code[:, :-1] != code[:, 1:]) & m[:, 1:]; ch[:-1] |= (code[:-1] != code[1:]) & m[1:]
    return {'contraste': float(L[..., 0][m].std()), 'saturacao': float(np.hypot(L[..., 1], L[..., 2])[m].mean()),
            'detalhe': float((ch & m).sum() / m.sum()), 'L': float(L[..., 0][m].mean())}

GOSTOU = {1, 6, 8, 9, 10}
res = {'geracoes': {}, 'referencia': {}}
for i in range(1, 11):
    a = np.array(Image.open(f'g{i:02d}/cena.png').convert('RGB')); H, W = a.shape[:2]
    fg = np.zeros((H, W), bool); fg[int(H * 0.8):] = True
    bg = np.zeros((H, W), bool); bg[int(H * 0.2):int(H * 0.45), W // 2:] = True
    F, B = metr(a, fg), metr(a, bg)
    res['geracoes'][f'g{i:02d}'] = {'gostou': i in GOSTOU, 'frente': F, 'fundo': B,
        'razao_fundo_frente': {k: round(B[k] / F[k], 2) for k in ('contraste', 'saturacao', 'detalhe')}}
ref_dir = sys.argv[1] if len(sys.argv) > 1 else '../../pixely/raw/superpowers/backgrounds/layers'
for nome, longe, perto in (('floresta', 1, 3), ('floresta_meio', 2, 3)):
    out = {}
    for tag, n in (('longe', longe), ('perto', perto)):
        im = np.array(Image.open(f'{ref_dir}/{n}.png').convert('RGBA')); out[tag] = metr(im[..., :3], im[..., 3] > 0)
    out['razao_longe_perto'] = {k: round(out['longe'][k] / out['perto'][k], 2) for k in ('contraste', 'saturacao', 'detalhe')}
    res['referencia'][nome] = out
json.dump(res, open('medidas_planos.json', 'w'), indent=1, ensure_ascii=False)
for g, v in res['geracoes'].items(): print(g, 'gostou' if v['gostou'] else 'não   ', v['razao_fundo_frente'])
for k, v in res['referencia'].items(): print('ref', k, v['razao_longe_perto'])
