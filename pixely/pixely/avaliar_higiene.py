"""Avaliação do crítico como guarda de higiene em cenas opacas e sprites de referência (v0.2 x v0.3).

Uso (na pasta pixely/): python3 -I pixely/avaliar_higiene.py --runs runs/v02 runs/v03 --data data_v3 --saida runs/v03/higiene.json

1. Cenas opacas limpas: as 30 cenas de experiments/cavaleiro*/gNN/cena.png (P de cada classe, média por janela).
2. As mesmas cenas corrompidas (borrão, bilinear, JPEG, chuvisco, pillow, bandas): AUC limpa x corrompida com dois
   escores, 1 - P(limpo) e P(classe esperada) (borrão/bilinear/JPEG -> reamostrado).
3. Sprites de referência: experiments/raposa/saidas/fox_v14.png e experiments/raposa/ref/ref.png (lida no lugar, fora do git).
4. Referência de 'sprite limpo' e 'tile/cena limpo': P(limpo) médio em itens do TESTE do dataset (pixel_estrito, sem corrupção).
"""
import os, sys, io, csv, json, argparse
import numpy as np
from PIL import Image, ImageFilter
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely.predict import load_run, score
from pixely import corrupt as C

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
LOTES = ['cavaleiro', 'cavaleiro_criativo', 'cavaleiro_v05']
CORR = {'borrao': 'reamostrado', 'bilinear': 'reamostrado', 'jpeg': 'reamostrado', 'chuvisco': 'chuvisco', 'pillow': 'pillow', 'bandas': 'bandas'}

def rgba(path):
    a = np.array(Image.open(path).convert('RGBA')); a[..., 3] = np.where(a[..., 3] >= 128, 255, 0); return a

def corromper(a, kind, rng):
    if kind == 'borrao': return C._rebin(np.array(Image.fromarray(a).filter(ImageFilter.GaussianBlur(1.0))), a)
    if kind == 'bilinear':
        H, W = a.shape[:2]
        return C._rebin(np.array(Image.fromarray(a).resize((int(W * 1.5), int(H * 1.5)), Image.BILINEAR).resize((W, H), Image.BILINEAR)), a)
    if kind == 'jpeg': return _jpeg(a, 60)
    return C.FUNCS[kind](a, rng)

def _jpeg(a, q):
    buf = io.BytesIO(); Image.fromarray(a[..., :3]).save(buf, 'JPEG', quality=q)
    b = a.copy(); b[..., :3] = np.array(Image.open(io.BytesIO(buf.getvalue())).convert('RGB')); return b

def auc(pos, neg):
    pos, neg = np.asarray(pos), np.asarray(neg)
    return float(((pos[:, None] > neg[None]).sum() + 0.5 * (pos[:, None] == neg[None]).sum()) / (len(pos) * len(neg)))

def avalia(run, data, n_ref=600):
    m = load_run(run)
    cenas = [os.path.join(RAIZ, 'experiments', l, f'g{i:02d}', 'cena.png') for l in LOTES for i in range(1, 11)]
    cenas = [c for c in cenas if os.path.exists(c)]
    limpas = [score(m, rgba(c))['defeitos'] for c in cenas]
    out = {'run': run, 'n_cenas': len(cenas), 'cenas_limpas': {d: round(float(np.mean([x[d] for x in limpas])), 4) for d in C.DEFEITOS},
           'cenas_limpas_defeito_provavel': {d: sum(max(x, key=x.get) == d for x in limpas) for d in C.DEFEITOS}}
    out['corrompidas'] = {}
    for kind, alvo in CORR.items():
        rng = np.random.default_rng(7)
        cor = [score(m, corromper(rgba(c), kind, rng))['defeitos'] for c in cenas]
        out['corrompidas'][kind] = {
            'p_limpo': round(float(np.mean([x['limpo'] for x in cor])), 4), 'p_alvo': round(float(np.mean([x[alvo] for x in cor])), 4), 'alvo': alvo,
            'auc_1_menos_limpo': round(auc([1 - x['limpo'] for x in cor], [1 - x['limpo'] for x in limpas]), 3),
            'auc_alvo': round(auc([x[alvo] for x in cor], [x[alvo] for x in limpas]), 3),
            'detectado_argmax': sum(max(x, key=x.get) != 'limpo' for x in cor)}
    refs = {'fox_v14': os.path.join(RAIZ, 'experiments', 'raposa', 'saidas', 'fox_v14.png'), 'ref': os.path.join(RAIZ, 'experiments', 'raposa', 'ref', 'ref.png')}
    out['sprites_ref'] = {k: score(m, rgba(p)) for k, p in refs.items() if os.path.exists(p)}
    # referência: itens limpos do teste do dataset
    rows = [r for r in csv.DictReader(open(os.path.join(data, 'metadata.csv'))) if r['split'] == 'teste' and r.get('pixel_estrito', '1') == '1']
    rng = np.random.default_rng(0)
    for nome, sel in (('teste_sprites_transparentes', [r for r in rows if r.get('opaco') == '0']), ('teste_opacos', [r for r in rows if r.get('opaco') == '1'])):
        if not sel: continue
        pick = [sel[i] for i in rng.choice(len(sel), min(n_ref, len(sel)), replace=False)]
        ps = [score(m, rgba(os.path.join(data, 'images', r['id'] + '.png')), nativo=False)['defeitos'] for r in pick]
        out[nome] = {'n': len(ps), 'p_limpo_media': round(float(np.mean([p['limpo'] for p in ps])), 4),
                     'p_limpo_mediana': round(float(np.median([p['limpo'] for p in ps])), 4),
                     'p_reamostrado_media': round(float(np.mean([p['reamostrado'] for p in ps])), 4),
                     'acerto_limpo_argmax': round(float(np.mean([max(p, key=p.get) == 'limpo' for p in ps])), 4)}
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--runs', nargs='+', required=True); ap.add_argument('--data', required=True)
    ap.add_argument('--saida', required=True); a = ap.parse_args()
    res = {os.path.basename(os.path.normpath(r)): avalia(r, a.data) for r in a.runs}
    json.dump(res, open(a.saida, 'w'), ensure_ascii=False, indent=1)
    for k, v in res.items():
        print(k, json.dumps({kk: v[kk] for kk in ('cenas_limpas', 'teste_sprites_transparentes', 'teste_opacos') if kk in v}, ensure_ascii=False))
        print('  corrompidas', json.dumps({kk: (vv['auc_1_menos_limpo'], vv['auc_alvo']) for kk, vv in v['corrompidas'].items()}))
        print('  refs', json.dumps({kk: vv['defeitos'] for kk, vv in v['sprites_ref'].items()}))

if __name__ == '__main__':
    main()
