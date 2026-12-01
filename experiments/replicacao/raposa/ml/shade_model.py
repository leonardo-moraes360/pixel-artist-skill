"""Modelo de sombreamento aprendido da referência (regressão ridge por material, pesos em JSON).

Treino:  python3 -I shade_model.py train <ref.png> <anchors.json> <saida_modelo.json>
Uso em código: apply(model, mask_bool, material) -> array HxWx3 de cores (só onde mask)

Ideia: o volume de um desenho em pixel art vem de como o nível de tom (claro -> escuro) acompanha a
geometria da forma. Para cada pixel de cada componente de material da referência calculamos:
  nx, ny   normal estimada (gradiente da distância à borda, apontando para fora)
  d        profundidade normalizada (0 na borda, 1 no miolo do componente)
  yr, xr   posição relativa no componente (0 = topo/esquerda)
e ajustamos t = f(features) com ridge. Na geração, o mesmo cálculo roda na máscara de cada peça; o t
previsto é casado com o histograma de níveis da referência (mantém a fração de luz/meio-tom/sombra) e
quantizado nos tons reais da referência daquele material, em ordem de luminância.
"""
import sys, json
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import extract as ex

FEATS = ['1', 'nx', 'ny', 'd', 'd2', 'nx*d', 'ny*d', 'yr', 'xr', 'yr2', 'nx*ny', 'rim', 'occ', 'occ_up', 'occ_up2']

def occlusion(mask, other):
    """occ: proximidade de outro material (qualquer direção); occ_up: de outro material logo acima (sombra projetada)."""
    H, W = mask.shape
    d_other = ndi.distance_transform_edt(~other) if other.any() else np.full((H, W), 99.0)
    occ = np.exp(-d_other / 3.0)
    up = np.full((H, W), 99.0)
    for k in range(1, 13):
        hit = np.zeros((H, W), bool); hit[k:] = other[:-k]
        up = np.where(hit & (up == 99.0), k, up)
    occ_up = np.exp(-up / 4.0)
    return occ, occ_up

def geom_features(mask, other=None):
    """Features por pixel de uma máscara (pode ter vários componentes). other = pixels opacos de outros materiais."""
    H, W = mask.shape
    F = np.zeros((H, W, len(FEATS)))
    if other is None: other = np.zeros_like(mask)
    occ, occ_up = occlusion(mask, other)
    lab, n = ndi.label(mask)
    for i in range(1, n + 1):
        m = lab == i
        if m.sum() < 4: continue
        dist = ndi.distance_transform_edt(m)
        dmax = dist.max()
        gy, gx = np.gradient(ndi.gaussian_filter(dist, 1.2))
        nr = np.hypot(gx, gy) + 1e-6
        nx, ny = -gx / nr, -gy / nr
        ys, xs = np.nonzero(m)
        y0, y1, x0, x1 = ys.min(), ys.max(), xs.min(), xs.max()
        yr = (np.arange(H)[:, None] - y0) / max(y1 - y0, 1) * np.ones((1, W))
        xr = np.ones((H, 1)) * (np.arange(W)[None, :] - x0) / max(x1 - x0, 1)
        d = dist / max(dmax, 1)
        rim = (dist <= 1.5).astype(float)
        stack = [np.ones_like(d), nx, ny, d, d * d, nx * d, ny * d, yr, xr, yr * yr, nx * ny, rim, occ, occ_up, occ_up ** 2]
        for k, a in enumerate(stack): F[..., k][m] = a[m]
    return F

def train(ref_png, anchors_path, out_path, lam=2.0):
    anchors = json.load(open(anchors_path))
    rgb, alpha = ex.load(ref_png)
    names, mat, lab_img, dark = ex.segment(rgb, alpha, anchors)
    sil = ex.edge_mask(alpha)
    model = {'feats': FEATS, 'materiais': {}}
    rng = np.random.default_rng(0)
    for k, n in enumerate(names):
        m = (mat == k) & ~sil
        if m.sum() < 30: continue
        L = lab_img[..., 0]
        lo, hi = np.percentile(L[m], 98), np.percentile(L[m], 2)
        t = np.clip((lo - L) / max(lo - hi, 1e-6), 0, 1)
        other = alpha & (mat != k) & (mat >= 0)
        F = geom_features(m, other)
        # alvo = campo de sombra de baixa frequência (volume), via convolução normalizada dentro da máscara
        mf = m.astype(float)
        ts = ndi.gaussian_filter(np.where(m, t, 0), 1.5) / np.maximum(ndi.gaussian_filter(mf, 1.5), 1e-6)
        X = F[m]; y = ts[m]; y_raw = t[m]
        idx = rng.permutation(len(y)); cut = int(0.8 * len(y))
        tr, te = idx[:cut], idx[cut:]
        A = X[tr]; w = np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ y[tr])
        pred = X[te] @ w
        r2 = 1 - ((y[te] - pred) ** 2).sum() / max(((y[te] - y[te].mean()) ** 2).sum(), 1e-9)
        A = X; w = np.linalg.solve(A.T @ A + lam * np.eye(A.shape[1]), A.T @ y)   # reajuste com tudo
        # tons reais da referência neste material, ordenados do claro para o escuro, com frequência
        cols, cnt = np.unique(rgb[m], axis=0, return_counts=True)
        Lc = ex.srgb_to_lab(cols)[:, 0]
        keep = cnt >= max(3, 0.003 * m.sum())    # mantém tons de transição; ignora só os muito raros
        order = np.argsort(-Lc[keep])
        tones = cols[keep][order].tolist(); freq = (cnt[keep][order] / cnt[keep].sum()).tolist()
        pr = X[te] @ w
        r2_raw = 1 - ((y_raw[te] - pr) ** 2).sum() / max(((y_raw[te] - y_raw[te].mean()) ** 2).sum(), 1e-9)
        model['materiais'][n] = {
            'w': [round(float(v), 5) for v in w], 'r2_holdout': round(float(r2), 3), 'r2_holdout_bruto': round(float(r2_raw), 3),
            'tons': tones, 'freq_tons': [round(f, 4) for f in freq],
            'quantis_t': [round(float(q), 4) for q in np.quantile(y, np.linspace(0, 1, 21))],
            'contorno': ex.outline_features(names, mat, rgb, alpha, sil).get(n, {}).get('cores_borda_top3', []),
        }
    # mapa de tons da referência (índice no 'tons' do material, -1 fora): permite casar a distribuição
    # de tons por região (a cabeça da referência é mais clara que a cauda, por exemplo)
    tm = np.full(alpha.shape, -1, np.int16); mm_idx = np.full(alpha.shape, -1, np.int16)
    for k, n in enumerate(names):
        if n not in model['materiais']: continue
        tones = np.array(model['materiais'][n]['tons'])
        m = (mat == k) & ~sil
        cols = rgb[m]
        # tom mais próximo (cores raras caem no tom frequente mais próximo)
        dd = ((cols[:, None, :] - tones[None, :, :]) ** 2).sum(-1)
        tm[m] = dd.argmin(1); mm_idx[m] = k
    np.savez_compressed(out_path.replace('.json', '_tonemap.npz'), tone=tm, mat=mm_idx, names=np.array(names))
    model['tonemap'] = out_path.replace('.json', '_tonemap.npz')
    json.dump(model, open(out_path, 'w'), indent=1)
    return model

def apply(model, mask, material, gain=1.0, light_bias=(0.0, 0.0), other=None):
    """Retorna array HxWx3 (uint8) com cores só onde mask. gain >1 aumenta o contraste do campo previsto;
    light_bias soma um termo linear em (nx, ny) para girar a luz se necessário."""
    mm = model['materiais'][material]
    F = geom_features(mask, other)
    w = np.array(mm['w'])
    t = F[mask] @ w
    t = t + light_bias[0] * F[mask][:, 1] + light_bias[1] * F[mask][:, 2]
    t = (t - t.mean()) * gain + t.mean()
    # casa a distribuição com a frequência de tons da referência: ordena pixels por t e
    # distribui os tons do claro ao escuro na mesma proporção que a referência usa
    tones = np.array(mm['tons']); freq = np.array(mm['freq_tons'])
    order = np.argsort(t, kind='stable')
    bounds = np.round(np.cumsum(freq) * len(t)).astype(int)
    lvl = np.zeros(len(t), int)
    start = 0
    for i, b in enumerate(bounds):
        lvl[order[start:b]] = i; start = b
    lvl[order[start:]] = len(tones) - 1
    out = np.zeros(mask.shape + (3,), np.uint8)
    out[mask] = tones[lvl]
    return out

if __name__ == '__main__':
    if sys.argv[1] == 'train':
        m = train(sys.argv[2], sys.argv[3], sys.argv[4])
        for n, v in m['materiais'].items():
            print(f"{n:8} r2_volume={v['r2_holdout']:.3f} r2_bruto={v['r2_holdout_bruto']:.3f} tons={len(v['tons'])}")
