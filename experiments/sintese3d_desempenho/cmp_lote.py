"""Equivalência entre duas pastas de lote (antigo e novo): alfa por sprite, aceite e métricas de cor.
Uso: cmp_lote.py <lote_orig> <lote_novo>"""
import os, sys, csv, json, colorsys, collections
import numpy as np
from PIL import Image

def metricas(im):
    a = im[..., 3] > 0; rgb = im[..., :3].astype(float) / 255
    p = np.pad(a, 1); dentro = a & p[:-2, 1:-1] & p[2:, 1:-1] & p[1:-1, :-2] & p[1:-1, 2:]; borda = a & ~dentro
    lum = (rgb * [0.2126, 0.7152, 0.0722]).sum(-1) * 255
    mx, mn = rgb.max(-1), rgb.min(-1); sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)
    return {'lum_interna': lum[dentro].mean() if dentro.any() else np.nan, 'lum_borda': lum[borda].mean(),
            'saturacao': sat[a].mean(), 'n_cores': len(np.unique(im[a][:, :3], axis=0))}

def ler(lote):
    partes = {}
    for k in sorted(os.listdir(os.path.join(lote, 'partes'))):
        p = os.path.join(lote, 'partes', k)
        if not os.path.exists(os.path.join(p, 'feito.json')): continue
        f = json.load(open(os.path.join(p, 'feito.json')))
        rows = list(csv.DictReader(open(os.path.join(p, 'metadata.csv')))) if os.path.exists(os.path.join(p, 'metadata.csv')) else []
        rec = list(csv.DictReader(open(os.path.join(p, 'recusados.csv')))) if os.path.exists(os.path.join(p, 'recusados.csv')) else []
        partes[k] = {'feito': f, 'rows': {r['id']: r for r in rows}, 'rec': {r['id']: r['motivo'] for r in rec}, 'dir': p}
    return partes

A, B = ler(sys.argv[1]), ler(sys.argv[2])
print('partes', len(A), len(B), 'mesmas chaves', set(A) == set(B))
tot = collections.Counter(); m = {'orig': collections.defaultdict(list), 'novo': collections.defaultdict(list)}; por_grupo = collections.defaultdict(lambda: collections.Counter())
for k in sorted(set(A) & set(B)):
    a, b = A[k], B[k]; g = a['feito']['trabalho']['grupo']
    tot['aceitos_orig'] += len(a['rows']); tot['aceitos_novo'] += len(b['rows'])
    tot['recusados_orig'] += len(a['rec']) or (32 if a['feito'].get('recusados') == 'todos' else 0)
    tot['recusados_novo'] += len(b['rec']) or (32 if b['feito'].get('recusados') == 'todos' else 0)
    por_grupo[g]['orig'] += len(a['rows']); por_grupo[g]['novo'] += len(b['rows'])
    for iid in set(a['rows']) & set(b['rows']):
        ia = np.array(Image.open(os.path.join(a['dir'], 'images', iid + '.png')).convert('RGBA'))
        ib = np.array(Image.open(os.path.join(b['dir'], 'images', iid + '.png')).convert('RGBA'))
        tot['sprites_comparados'] += 1
        if ia.shape != ib.shape or not np.array_equal(ia[..., 3], ib[..., 3]): tot['alfa_diferente'] += 1; continue
        tot['rgb_identico'] += int(np.array_equal(ia, ib))
        tot['pixels_opacos'] += int((ia[..., 3] > 0).sum()); tot['pixels_cor_dif'] += int(((ia != ib).any(-1) & (ia[..., 3] > 0)).sum())
    for lado, x in (('orig', a), ('novo', b)):
        for iid in x['rows']:
            for kk, v in metricas(np.array(Image.open(os.path.join(x['dir'], 'images', iid + '.png')).convert('RGBA'))).items(): m[lado][kk].append(v)
print(json.dumps(dict(tot)))
print('aceite orig %.4f novo %.4f' % (tot['aceitos_orig'] / max(1, tot['aceitos_orig'] + tot['recusados_orig']), tot['aceitos_novo'] / max(1, tot['aceitos_novo'] + tot['recusados_novo'])))
for kk in m['orig']: print(f"{kk:12s} orig {np.nanmean(m['orig'][kk]):8.3f}  novo {np.nanmean(m['novo'][kk]):8.3f}")
print('grupos', len(por_grupo), {g: (c['orig'], c['novo']) for g, c in por_grupo.items() if c['orig'] != c['novo']})
