"""Diversidade de um lote de cenas (item 36 da proposta de criatividade): distância média entre pares.

Uso: python3 -I diversidade.py <pasta_lote_A> [<pasta_lote_B> ...]   (cada pasta tem gNN/cena.png)
- composição: miniatura 16x9 em escala de cinza (L*), normalizada por média e desvio; distância = RMS entre miniaturas
  (também com a miniatura espelhada, ficando a menor: espelhar a mesma composição não conta como variação)
- paleta: 6 cores dominantes em Lab (k-means simples); distância = média das menores distâncias entre as cores (simétrica)
- massa escura: posição (x, y) do centro de massa dos pixels mais escuros (quartil inferior de L*), em fração da imagem
Saída: por lote, a média e o desvio de cada distância entre todos os pares, e a dispersão da massa escura.
"""
import sys, glob, json, itertools, statistics as st
import numpy as np
from PIL import Image

def lab(rgb):
    c = rgb.astype(float) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    x = c @ M.T / [0.95047, 1, 1.08883]; f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def miniatura(im):
    L = lab(np.array(im.convert('RGB').resize((16, 9), Image.BOX)))[..., 0]
    return (L - L.mean()) / (L.std() + 1e-6)

def paleta(im, k=6, it=12):
    X = lab(np.array(im.convert('RGB'))).reshape(-1, 3); rng = np.random.default_rng(0)
    C = X[rng.choice(len(X), k, replace=False)]
    for _ in range(it):
        lbl = ((X[:, None] - C[None]) ** 2).sum(-1).argmin(1)
        C = np.array([X[lbl == j].mean(0) if (lbl == j).any() else C[j] for j in range(k)])
    return C

def massa_escura(im):
    L = lab(np.array(im.convert('RGB')))[..., 0]; m = L <= np.percentile(L, 25)
    ys, xs = np.nonzero(m); return xs.mean() / L.shape[1], ys.mean() / L.shape[0]

def d_comp(a, b): return float(min(np.sqrt(((a - b) ** 2).mean()), np.sqrt(((a - b[:, ::-1]) ** 2).mean())))
def d_pal(a, b):
    D = np.sqrt(((a[:, None] - b[None]) ** 2).sum(-1)); return float((D.min(1).mean() + D.min(0).mean()) / 2)

for pasta in sys.argv[1:]:
    ims = [Image.open(f) for f in sorted(glob.glob(f'{pasta}/g*/cena.png'))]
    mins = [miniatura(i) for i in ims]; pals = [paleta(i) for i in ims]; me = [massa_escura(i) for i in ims]
    pares = list(itertools.combinations(range(len(ims)), 2))
    dc = [d_comp(mins[i], mins[j]) for i, j in pares]; dp = [d_pal(pals[i], pals[j]) for i, j in pares]
    print(json.dumps({'lote': pasta, 'n': len(ims),
                      'composicao': {'media': round(st.mean(dc), 3), 'desvio': round(st.stdev(dc), 3)},
                      'paleta_deltaE': {'media': round(st.mean(dp), 2), 'desvio': round(st.stdev(dp), 2)},
                      'massa_escura_dispersao': {'x': round(st.stdev(x for x, _ in me), 3), 'y': round(st.stdev(y for _, y in me), 3)}},
                     ensure_ascii=False))
