"""Avaliação do crítico do pixely em pseudo pixel art gerada por difusão (só avaliação, nada entra no treino).

Uso (da raiz do repositório):
  pixely/.venv/bin/python -I pixely/avaliar_sinteticos.py --run pixely/runs/v03 --n 300 --saida pixely/runs/v03/sinteticos.json [--dados pixely/data_v3]

Lê sintéticos de pixely/raw_v4/sinteticos/<fonte>/*.parquet (fontes: atlas, azygod) e reais de <dados>/metadata.csv
(split=='teste', pixel_estrito=='1', tipo=='sprite'), pontua com o crítico do run e grava JSON com médias, cores únicas
e AUC (sintético vs real). Os sintéticos (Krea 2 + LoRA) têm licença incerta e ficam só na avaliação — nunca entram no treino.
"""
import os, sys, json, argparse, io, csv
import numpy as np
from PIL import Image
import pyarrow.parquet as pq
from scipy.stats import rankdata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from pixely.predict import load_run, score

FONTES = ('atlas', 'azygod', 'pixelgpt')   # pixelgpt: 24x24 gerados por modelo de imagem tipo GPT, sem licença (só avaliação)

def carregar_sinteticos(fonte, n):
    """Lê todos os parquet da fonte e sorteia n linhas (sem reposição). Retorna lista de arrays RGBA."""
    pasta = os.path.join('pixely', 'raw_v4', 'sinteticos', fonte)
    rows = []
    for f in sorted(os.listdir(pasta)):
        if not f.endswith('.parquet'): continue
        t = pq.read_table(os.path.join(pasta, f))
        for r in t.to_pylist():
            rows.append((r['image']['bytes'], r.get('tile_bg')))
    rng = np.random.default_rng(0)
    idx = rng.choice(len(rows), size=min(n, len(rows)), replace=False)
    imgs = []
    for i in idx:
        b, fundo = rows[i]
        a = np.array(Image.open(io.BytesIO(b)).convert('RGBA'))
        if fundo:   # fundo opaco (pixelgpt): a cor de fundo vira transparência, para comparar com sprites transparentes
            cor = np.array(json.loads(fundo) if isinstance(fundo, str) else fundo, np.uint8)
            a[np.all(a[..., :3] == cor, -1)] = 0
        imgs.append(a)
    return imgs

def carregar_reais(dados, n):
    """Lê metadata.csv, filtra teste/pixel_estrito/sprite e sorteia n. Retorna lista de arrays RGBA."""
    with open(os.path.join(dados, 'metadata.csv'), newline='', encoding='utf-8') as f:
        rows = [r for r in csv.DictReader(f) if r.get('split') == 'teste' and r.get('pixel_estrito') == '1' and r.get('tipo') == 'sprite']
    rng = np.random.default_rng(0)
    idx = rng.choice(len(rows), size=min(n, len(rows)), replace=False)
    imgs = []
    for i in idx:
        imgs.append(np.array(Image.open(os.path.join(dados, 'images', rows[i]['id'] + '.png')).convert('RGBA')))
    return imgs

def auc_ranks(s, r):
    """AUC = P(s > r) + 0.5*P(s == r), via ranks (empates com média)."""
    s = np.asarray(s, dtype=float); r = np.asarray(r, dtype=float)
    if len(s) == 0 or len(r) == 0: return None
    ranks = rankdata(np.concatenate([s, r]))
    rs = ranks[:len(s)].mean()
    return float((rs - (len(s) + 1) / 2) / len(r))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--n', type=int, default=300)
    ap.add_argument('--saida', required=True)
    ap.add_argument('--dados', default='pixely/data_v3')
    args = ap.parse_args()

    models = load_run(args.run)

    fontes = {}
    for fonte in FONTES:
        fontes[fonte] = {'imgs': carregar_sinteticos(fonte, args.n), 'falhas': 0, 'scores': []}
    fontes['real'] = {'imgs': carregar_reais(args.dados, args.n), 'falhas': 0, 'scores': []}

    for fonte, d in fontes.items():
        for a in d['imgs']:
            try:
                r = score(models, a)
                d['scores'].append(r)
            except Exception:
                d['falhas'] += 1

    # médias por classe e cores únicas
    medias, cores_medias = {}, {}
    for fonte, d in fontes.items():
        classes = sorted({c for r in d['scores'] for c in r['defeitos']})
        medias[fonte] = {c: round(float(np.mean([r['defeitos'][c] for r in d['scores'] if c in r['defeitos']])), 4)
                         for c in classes if any(c in r['defeitos'] for r in d['scores'])}
        cores_medias[fonte] = round(float(np.mean([np.unique(a[a[..., 3] > 0], axis=0).shape[0]
                                                   for a in d['imgs']])), 2) if d['imgs'] else None

    # AUC por classe: atlas, azygod e sinteticos (atlas+azygod) vs real
    real_scores = fontes['real']['scores']
    classes = sorted({c for r in real_scores for c in r['defeitos']})
    auc = {}
    for nome, grupo in (('atlas', ['atlas']), ('azygod', ['azygod']), ('pixelgpt', ['pixelgpt']), ('sinteticos', ['atlas', 'azygod'])):
        s_scores = [r for f in grupo for r in fontes[f]['scores']]
        auc[nome] = {}
        for c in classes:
            s = [r['defeitos'][c] for r in s_scores if c in r['defeitos']]
            rr = [r['defeitos'][c] for r in real_scores if c in r['defeitos']]
            auc[nome][c] = auc_ranks(s, rr)

    out = {'run': args.run, 'n': args.n, 'medias': medias, 'cores_medias': cores_medias,
           'auc': auc, 'falhas': {f: fontes[f]['falhas'] for f in fontes}}
    with open(args.saida, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)

    print(f'run={args.run} n={args.n}')
    for c in classes:
        v = auc['sinteticos'][c]
        print(f'  AUC sinteticos {c}: {v:.3f}' if v is not None else f'  AUC sinteticos {c}: n/a')
    for fonte in fontes:
        falhas = fontes[fonte]['falhas']
        print(f'  cores medias {fonte}: {cores_medias[fonte]}  (falhas={falhas})')

if __name__ == '__main__':
    main()
