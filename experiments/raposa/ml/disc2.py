"""Discriminador v2 (rodada 15): o mesmo extrator e a mesma regressão de disc.py, com duas mudanças.

1. Entrada sem manchas de outro matiz: antes das features, cada mancha pequena (componente de cor idêntica com até
   MAX_PX pixels) cujo matiz difere mais de HUE_MAX graus do matiz dominante do anel em volta (as duas cores saturadas;
   padrão 4 px e 25°, o limiar da regra 47) é trocada pela cor dominante do anel. Vale para a referência e para as
   versões geradas. Assim um tom isolado de outro matiz (o verde-azulado (26,58,61) que vazava no couro) não muda n_cores, isolados nem croma.
2. Treino: positivos só da referência (blocos de paridade 0); negativos de versões geradas COM e SEM o vazamento
   (saidas/fox_v1..v14 e as mesmas v11..v14 re-renderizadas com a regra 47), para que o tom não seja pista.
   Validação nos blocos de paridade 1 (não usados no treino).

Uso: python3 -I disc2.py train <saida.json> [neg.png ...]   (sem negativos: usa o conjunto padrão, re-renderizando
     v11..v14 sem vazamento num diretório temporário)     |     python3 -I disc2.py score <pesos.json> <png ...>
"""
import sys, os, json, colorsys
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract as ex
import disc

MAX_PX, HUE_MAX, SAT_MIN = int(os.environ.get('D2_MAXPX', 4)), float(os.environ.get('D2_HUE', 25)), 0.2
EXCLUDE = [f for f in os.environ.get('D2_EXCL', '').split(',') if f]   # features zeradas (não entram na decisão)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')

def _hs(c):
    h, s, v = colorsys.rgb_to_hsv(*(np.asarray(c) / 255.0)); return h * 360, s

def clean_offhue(rgb, alpha):
    rgb = rgb.copy(); code = np.where(alpha, rgb[..., 0] * 65536 + rgb[..., 1] * 256 + rgb[..., 2], -1)
    n_fix = 0
    for c in np.unique(code[code >= 0]):
        col = ((c >> 16) & 255, (c >> 8) & 255, c & 255); h, s = _hs(col)
        if s < SAT_MIN: continue
        lab, n = ndi.label(code == c, structure=np.ones((3, 3)))
        if n == 0: continue
        sizes = ndi.sum(np.ones_like(lab), lab, range(1, n + 1))
        for k in np.nonzero(sizes <= MAX_PX)[0] + 1:
            comp = lab == k
            ring = ndi.binary_dilation(comp, structure=np.ones((3, 3))) & ~comp & alpha
            if not ring.any(): continue
            rc = code[ring]; vals, cnt = np.unique(rc, return_counts=True); dom = vals[cnt.argmax()]
            dcol = ((dom >> 16) & 255, (dom >> 8) & 255, dom & 255); hd, sd = _hs(dcol)
            if sd < SAT_MIN: continue
            dh = abs(h - hd); dh = min(dh, 360 - dh)
            if dh > HUE_MAX:
                rgb[comp] = dcol; n_fix += int(comp.sum())
    return rgb, n_fix

def image_patches(png, anchors):
    orig = ex.load
    def load_clean(path):
        rgb, alpha = orig(path); return clean_offhue(rgb, alpha)[0], alpha
    ex.load = load_clean
    try: X, B = disc.image_patches(png, anchors)
    finally: ex.load = orig
    for f in EXCLUDE: X[:, disc.FEATS.index(f)] = 0.0
    return X, B

SEM_VAZAMENTO = {'clean_lum': True, 'drop_tones': {'leath': [6, 11], 'glove': [6, 11], 'belt': [6, 11], 'red': [4, 6, 8], 'fur': [15, 17]}}

def default_negatives(tmp):
    sys.path.insert(0, os.path.join(ROOT, 'scripts')); import fox
    negs = [os.path.join(ROOT, 'saidas', f'fox_v{i}.png') for i in range(1, 15)]
    for v in ('v11', 'v12', 'v13', 'v14'):
        p = json.load(open(os.path.join(ROOT, 'params', f'{v}_params.json')))
        d = p.get('drop_tones', {}); d.update(SEM_VAZAMENTO['drop_tones']); p['drop_tones'] = d; p['clean_lum'] = True
        cwd = os.getcwd(); os.chdir(os.path.join(ROOT, 'scripts'))
        try: out = os.path.join(tmp, f'fox_{v}_semvaz.png'); fox.to_canvas(fox.render(p)).save(out)
        finally: os.chdir(cwd)
        negs.append(out)
    return negs

def main():
    anc = json.load(open(os.path.join(HERE, 'anchors_raposa.json')))
    if sys.argv[1] == 'train':
        out, negs = sys.argv[2], sys.argv[3:]
        if not negs:
            import tempfile; negs = default_negatives(tempfile.mkdtemp())
        Xr, Br = image_patches(os.path.join(ROOT, 'ref', 'ref.png'), anc)
        F = [image_patches(p, anc) for p in negs]
        Xf = np.vstack([x for x, _ in F]); Bf = np.concatenate([b for _, b in F])
        D = disc.train(Xr[Br == 0], Xf[Bf == 0])
        D['versao'] = 'v2'; D['holdout_acc'] = round(disc.accuracy(D, Xr[Br == 1], Xf[Bf == 1]), 3)
        D['negativos'] = [os.path.basename(p) for p in negs]
        D['limpeza'] = {'max_px': MAX_PX, 'hue_max': HUE_MAX, 'sat_min': SAT_MIN}; D['excluidas'] = EXCLUDE
        json.dump(D, open(out, 'w')); print(json.dumps({'holdout_acc': D['holdout_acc'], 'top': disc.top_features(D, 8)}, ensure_ascii=False))
    else:
        D = json.load(open(sys.argv[2]))
        for p in sys.argv[3:]:
            X, B = image_patches(p, anc)
            print(os.path.basename(p), round(float(disc.prob_real(D, X).mean()), 3), round(float(disc.prob_real(D, X[B == 1]).mean()), 3))

if __name__ == '__main__':
    main()
