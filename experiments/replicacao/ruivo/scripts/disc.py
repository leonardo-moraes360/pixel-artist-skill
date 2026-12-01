"""Discriminador da referência (como experiments/replicacao/raposa/ml/disc.py e tools/disc.py): regressão logística em numpy
sobre features de estilo de patches 8x8 (passo 4). Não importa o gerador: só lê PNGs; materiais pela ficha.segment.
Validação em blocos 16x16 em xadrez: treina na paridade 0 e mede na paridade 1.

Uso:
  python3 -I disc.py treinar ref.png pesos.json falso1.png [falso2.png ...]   # + corrupções sintéticas da ref
  python3 -I disc.py pontuar pesos.json img1.png [img2.png ...]              # P(real) média nos blocos de validação
"""
import sys, os, json
import numpy as np
from PIL import Image, ImageFilter
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha

P, S, BLOCK = 8, 4, 16
FEATS = (['cobertura', 'n_cores', 'L_media', 'L_desvio', 'dL_medio', 'passo_pequeno', 'passo_grande', 'isolados',
          'borda_frac', 'borda_L', 'croma_media', 'croma_desvio', 'corrida_media', 'xadrez', 'chuvisco', 'isolado_em_plano', 'laplaciano']
         + [f'L_hist{i}' for i in range(5)] + [f'mat_{m}' for m in ficha.MATS])

def lab_L(rgb):
    c = rgb / 255.0; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    Y = c @ np.array([0.2126, 0.7152, 0.0722])
    return np.where(Y > 0.008856, 116 * np.cbrt(Y) - 16, 903.3 * Y)

def image_patches(arr):
    rgb = arr[..., :3].astype(int); alpha = arr[..., 3] > 0
    mat = ficha.segment(rgb, alpha)
    L = lab_L(rgb.astype(float)); H, W = alpha.shape
    chroma = (rgb.max(-1) - rgb.min(-1)) / 255.0
    edge = ficha.edge(alpha)
    code = np.where(alpha, rgb[..., 0] * 65536 + rgb[..., 1] * 256 + rgb[..., 2], -1)
    iso = ficha.isolated(rgb, alpha)
    dh = np.abs(np.diff(L, axis=1)); mh = alpha[:, 1:] & alpha[:, :-1]
    dv = np.abs(np.diff(L, axis=0)); mv = alpha[1:] & alpha[:-1]
    chk = np.zeros((H, W), bool)
    chk[1:-1, 1:-1] = ((code[1:-1, 1:-1] == code[:-2, :-2]) & (code[1:-1, 1:-1] == code[2:, 2:]) &
                       (code[1:-1, 1:-1] != code[1:-1, 2:]) & (code[1:-1, 1:-1] != code[2:, 1:-1]))
    chk &= alpha
    spk = np.zeros((H, W), bool)
    c0 = code[1:-1, 1:-1]; up, dn, lf, rt = code[:-2, 1:-1], code[2:, 1:-1], code[1:-1, :-2], code[1:-1, 2:]
    spk[1:-1, 1:-1] = (up == dn) & (dn == lf) & (lf == rt) & (up != c0) & (up >= 0); spk &= alpha
    flat = np.zeros((H, W), bool)
    for y, x in zip(*np.nonzero(iso)):
        win = code[max(0, y - 2):y + 3, max(0, x - 2):x + 3].ravel(); win = win[(win >= 0) & (win != code[y, x])]
        flat[y, x] = len(np.unique(win)) <= 2
    lap = np.abs(ndi.laplace(np.where(alpha, L, 0.0))) * alpha
    feats, blocks = [], []
    for y in range(0, H - P + 1, S):
        for x in range(0, W - P + 1, S):
            sl = (slice(y, y + P), slice(x, x + P)); a = alpha[sl]; n = a.sum()
            if n < P * P * 0.5: continue
            Lp = L[sl][a]
            hh = dh[y:y + P, x:x + P - 1][mh[y:y + P, x:x + P - 1]]; vv = dv[y:y + P - 1, x:x + P][mv[y:y + P - 1, x:x + P]]
            st = np.concatenate([hh, vv]); stn = st[st > 1.0]; e = edge[sl]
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
            hist = np.histogram(Lp, bins=[0, 20, 40, 60, 80, 101])[0] / n
            ch = chroma[sl][a]
            f = [n / (P * P), len(np.unique(code[sl][a])) / 16, Lp.mean() / 100, Lp.std() / 50,
                 (st.mean() / 30) if len(st) else 0, ((stn <= 12).mean()) if len(stn) else 0,
                 ((stn > 25).mean()) if len(stn) else 0, iso[sl].sum() / n, e.sum() / n,
                 (L[sl][e].mean() / 100) if e.any() else 0, ch.mean(), ch.std(),
                 (np.mean(runs) / P) if runs else 0, chk[sl].sum() / n, spk[sl].sum() / n, flat[sl].sum() / n, lap[sl][a].mean() / 40] \
                + list(hist) + [float((mp == k).mean()) for k in range(len(ficha.MATS))]
            feats.append(f); blocks.append(((x // BLOCK) + (y // BLOCK)) % 2)
    return np.array(feats), np.array(blocks)

def load(png): return np.array(Image.open(png).convert('RGBA'))

def corruptions(ref):
    """falsos sintéticos: material chapado, borrado e requantizado (gradiente mole), ruído de 1 tom."""
    rgb = ref[..., :3]; al = ref[..., 3] > 0; out = []
    pal = np.unique(rgb[al], axis=0).astype(float)
    def quant(x):
        d = ((x[..., None, :] - pal[None, None]) ** 2).sum(-1); return pal[d.argmin(-1)].astype(np.uint8)
    mat = ficha.segment(rgb.astype(int), al)
    fl = ref.copy()
    for k in range(len(ficha.MATS)):
        sel = mat == k
        if sel.any():
            cols, cnt = np.unique(rgb[sel], axis=0, return_counts=True); fl[sel, :3] = cols[cnt.argmax()]
    out.append(fl)
    bl = np.array(Image.fromarray(ref).filter(ImageFilter.GaussianBlur(1.2))).astype(float)
    b2 = ref.copy(); b2[al, :3] = quant(bl[..., :3])[al]; out.append(b2)
    rng = np.random.default_rng(0)
    nz = ref.copy(); nn = np.clip(rgb.astype(float) + rng.normal(0, 18, rgb.shape), 0, 255); nz[al, :3] = quant(nn)[al]; out.append(nz)
    return out

def train(Xr, Xf, lam=1.0, iters=800, lr=0.3):
    X = np.vstack([Xr, Xf]); y = np.r_[np.ones(len(Xr)), np.zeros(len(Xf))]
    mu, sd = X.mean(0), X.std(0) + 1e-6; Z = (X - mu) / sd
    wt = np.where(y == 1, 0.5 / len(Xr), 0.5 / len(Xf)) * len(y)
    w = np.zeros(Z.shape[1]); b = 0.0
    for _ in range(iters):
        p = 1 / (1 + np.exp(-(Z @ w + b)))
        w -= lr * (Z.T @ ((p - y) * wt) / len(y) + lam * w / len(y)); b -= lr * float(((p - y) * wt).mean())
    return {'feats': FEATS, 'mu': mu.tolist(), 'sd': sd.tolist(), 'w': w.tolist(), 'b': b}

def prob_real(model, X):
    Z = (X - np.array(model['mu'])) / np.array(model['sd'])
    return 1 / (1 + np.exp(-(Z @ np.array(model['w']) + model['b'])))

def main():
    cmd = sys.argv[1]
    if cmd == 'treinar':
        ref = load(sys.argv[2]); fakes = [load(p) for p in sys.argv[4:]] + corruptions(ref)
        Xr, br = image_patches(ref)
        F = [image_patches(f) for f in fakes]
        Xf = np.vstack([x for x, _ in F]); bf = np.concatenate([b for _, b in F])
        m = train(Xr[br == 0], Xf[bf == 0])
        pr, pf = prob_real(m, Xr[br == 1]), prob_real(m, Xf[bf == 1])
        acc = float(((pr >= 0.5).mean() + (pf < 0.5).mean()) / 2)
        m['val_acc'] = round(acc, 3); m['P_ref_val'] = round(float(pr.mean()), 3)
        w = np.array(m['w']); top = [(FEATS[i], round(float(w[i]), 2)) for i in np.argsort(-np.abs(w))[:6]]
        json.dump(m, open(sys.argv[3], 'w'))
        print(json.dumps({'val_acc': m['val_acc'], 'P_ref_val': m['P_ref_val'], 'n_real': int(len(Xr)), 'n_falso': int(len(Xf)), 'top': top}, ensure_ascii=False))
    elif cmd == 'pontuar':
        m = json.load(open(sys.argv[2])); res = {}
        for p in sys.argv[3:]:
            X, b = image_patches(load(p)); res[os.path.basename(p)] = round(float(prob_real(m, X[b == 1]).mean()), 3)
        print(json.dumps(res))

if __name__ == '__main__':
    main()
