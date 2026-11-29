"""Discriminador independente de estilo pixel art (regressão logística em numpy, pesos em JSON).

Não importa nada do gerador: só lê PNGs. Extrai features de patches 8x8 (passo 4):
  cobertura, nº de cores, luminância (média, desvio, histograma), passos entre vizinhos (pequenos/grandes),
  pixels isolados, borda da silhueta (fração e luminância), croma, comprimento de corrida, padrão xadrez
  (dithering) e fração de cada material.
Validação: blocos 16x16 em xadrez (paridade) -> treino / holdout, para medir se o discriminador generaliza.
"""
import sys, json, os
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract as ex

P, S, BLOCK = 8, 4, 16
FEATS = (['cobertura', 'n_cores', 'L_media', 'L_desvio', 'dL_medio', 'passo_pequeno', 'passo_grande', 'isolados',
          'borda_frac', 'borda_L', 'a_media', 'b_media', 'croma_desvio', 'corrida_media', 'xadrez', 'chuvisco', 'isolado_em_plano', 'laplaciano']
         + [f'L_hist{i}' for i in range(5)] + [f'mat_{i}' for i in range(8)])   # material i = i-ésima âncora (até 8)

def image_patches(png, anchors, box=None):
    """box = (x0, y0, x1, y1) no canvas; padrão: caixa da silhueta da imagem."""
    rgb, alpha = ex.load(png)
    names, mat, lab, _ = ex.segment(rgb, alpha, anchors)
    L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
    H, W = alpha.shape
    edge = ex.edge_mask(alpha)
    # isolados: cor diferente dos 8 vizinhos
    code = rgb[..., 0] * 65536 + rgb[..., 1] * 256 + rgb[..., 2]
    code = np.where(alpha, code, -1)
    Pd = np.pad(code, 1, constant_values=-2)
    same = np.zeros((H, W), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx: same |= Pd[1+dy:1+dy+H, 1+dx:1+dx+W] == code
    iso = alpha & ~same
    # passos horizontais/verticais entre vizinhos opacos
    dh = np.abs(np.diff(L, axis=1)); mh = alpha[:, 1:] & alpha[:, :-1]
    dv = np.abs(np.diff(L, axis=0)); mv = alpha[1:] & alpha[:-1]
    # xadrez: pixel igual às diagonais e diferente dos ortogonais
    chk = np.zeros((H, W), bool)
    chk[1:-1, 1:-1] = ((code[1:-1, 1:-1] == code[:-2, :-2]) & (code[1:-1, 1:-1] == code[2:, 2:]) &
                       (code[1:-1, 1:-1] != code[1:-1, 2:]) & (code[1:-1, 1:-1] != code[2:, 1:-1]))
    chk &= alpha
    # chuvisco: os 4 vizinhos ortogonais são iguais entre si e diferentes do pixel
    spk = np.zeros((H, W), bool)
    c0 = code[1:-1, 1:-1]; up, dn, lf, rt = code[:-2, 1:-1], code[2:, 1:-1], code[1:-1, :-2], code[1:-1, 2:]
    spk[1:-1, 1:-1] = (up == dn) & (dn == lf) & (lf == rt) & (up != c0) & (up >= 0)
    spk &= alpha
    # isolado em área plana: isolado cujo entorno 5x5 (sem ele) tem no máximo 2 cores
    flat = np.zeros((H, W), bool)
    for y, x in zip(*np.nonzero(iso)):
        win = code[max(0, y-2):y+3, max(0, x-2):x+3].ravel()
        win = win[(win >= 0) & (win != code[y, x])]
        flat[y, x] = len(np.unique(win)) <= 2
    lap = np.abs(ndi.laplace(np.where(alpha, L, 0.0))) * alpha
    x0, y0, x1, y1 = box if box else ex.bbox(alpha)
    feats, blocks = [], []
    for y in range(y0, y1 - P + 1, S):
        for x in range(x0, x1 - P + 1, S):
            sl = (slice(y, y + P), slice(x, x + P))
            a = alpha[sl]; n = a.sum()
            if n < P * P * 0.5: continue
            Lp = L[sl][a]
            hh = dh[y:y + P, x:x + P - 1][mh[y:y + P, x:x + P - 1]]
            vv = dv[y:y + P - 1, x:x + P][mv[y:y + P - 1, x:x + P]]
            st = np.concatenate([hh, vv]); stn = st[st > 1.0]
            e = edge[sl]
            runs = []
            for r in range(P):
                row = code[y + r, x:x + P]; row = row[row >= 0]
                if len(row) == 0: continue
                c = 1
                for i in range(1, len(row)):
                    if row[i] == row[i - 1]: c += 1
                    else: runs.append(c); c = 1
                runs.append(c)
            mp = mat[sl][a]
            matfrac = [float((mp == i).mean()) if i < len(names) else 0.0 for i in range(8)]   # ordem das âncoras
            hist = np.histogram(Lp, bins=[0, 20, 40, 60, 80, 101])[0] / n
            chroma = np.hypot(A[sl][a], B[sl][a])
            f = [n / (P * P), len(np.unique(code[sl][a])) / 16, Lp.mean() / 100, Lp.std() / 50,
                 (st.mean() / 30) if len(st) else 0, ((stn <= 12).mean()) if len(stn) else 0,
                 ((stn > 25).mean()) if len(stn) else 0, iso[sl].sum() / n, e.sum() / n,
                 (L[sl][e].mean() / 100) if e.any() else 0, A[sl][a].mean() / 50, B[sl][a].mean() / 50,
                 chroma.std() / 30, (np.mean(runs) / P) if runs else 0, chk[sl].sum() / n, spk[sl].sum() / n, flat[sl].sum() / n, lap[sl][a].mean() / 40] + list(hist) + matfrac
            feats.append(f); blocks.append(((x // BLOCK) + (y // BLOCK)) % 2)
    return np.array(feats), np.array(blocks)

def train(Xr, Xf, lam=1.0, iters=600, lr=0.3):
    X = np.vstack([Xr, Xf]); y = np.r_[np.ones(len(Xr)), np.zeros(len(Xf))]
    mu, sd = X.mean(0), X.std(0) + 1e-6
    Z = (X - mu) / sd
    # pesos balanceados (a referência tem bem menos patches que o pool de falsos)
    wt = np.where(y == 1, 0.5 / len(Xr), 0.5 / len(Xf)) * len(y)
    w = np.zeros(Z.shape[1]); b = 0.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(Z @ w + b)))
        g = Z.T @ ((p - y) * wt) / len(y) + lam * w / len(y)
        w -= lr * g; b -= lr * float(((p - y) * wt).mean())
    return {'feats': FEATS, 'mu': mu.tolist(), 'sd': sd.tolist(), 'w': w.tolist(), 'b': b}

def prob_real(model, X):
    Z = (X - np.array(model['mu'])) / np.array(model['sd'])
    return 1 / (1 + np.exp(-(Z @ np.array(model['w']) + model['b'])))

def accuracy(model, Xr, Xf):
    pr, pf = prob_real(model, Xr), prob_real(model, Xf)
    return float(((pr >= 0.5).mean() + (pf < 0.5).mean()) / 2)

def top_features(model, k=8):
    w = np.array(model['w'])
    idx = np.argsort(-np.abs(w))[:k]
    return [(model['feats'][i], round(float(w[i]), 3)) for i in idx]
