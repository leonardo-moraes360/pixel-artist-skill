"""Gerador condicionado: folhas de direção x quadro a partir do dataset v5 (Stendhal, ManaPlus, BrowserQuest, Solarus,
Remixed, Crossfire, Commons), no mesmo formato de `pares_lpc.py`, com uma máscara `disp` dos quadros existentes.

Cada item do v5 com `dir=` em `extra` (`anim=...;dir=...;quadro=i;...;folha=<png>`) vira uma célula da folha
(personagem = grupo + animação + folha de origem). Só as 4 direções principais (costas, esquerda, frente, direita);
diagonais e `unica` ficam de fora da troca de direção, mas `unica` com vários quadros ainda serve ao próximo quadro, como
`frente`. O build recortou cada quadro pela silhueta, então todos são recolocados centralizados com os pés na base de um
canvas 64x64 (o mesmo que `amostrar.py` faz na inferência). Quadros maiores que 62 px ficam de fora. O split é o do
dataset v5 (por grupo).

Uso (de treino/): python -m pixely.gerador.pares_v5 data_v5 runs_gerador/dados [--f 8]
Grava `<--nome>.npz` (padrão `v5_pares`) com `folhas` [N, 4, F, 64, 64, 4], `disp` [N, 4, F] bool, `nq`, `split`, `fonte`,
`hmax` (altura máxima em células), `grupo` (personagem de origem, para sortear por grupo). `--fontes`/`--sem-fontes` filtram por regex da fonte (o g03 separa os compostos do v6).
"""
import os, sys, re, csv, gzip, json, argparse, collections
import numpy as np
from PIL import Image

DIRS = ['costas', 'esquerda', 'frente', 'direita']

def recolocar(a, lado=64):
    ys, xs = np.nonzero(a[..., 3] > 0)
    if not len(ys): return None
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]; H, W = a.shape[:2]
    if H > lado - 2 or W > lado: return None
    c = np.zeros((lado, lado, 4), np.uint8); y0 = lado - 2 - H; x0 = (lado - W) // 2
    c[y0:y0 + H, x0:x0 + W] = a; c[c[..., 3] < 128] = 0; c[..., 3] = np.where(c[..., 3] >= 128, 255, 0)
    return c

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('data_v5'); ap.add_argument('saida'); ap.add_argument('--f', type=int, default=8)
    ap.add_argument('--nome', default='v5_pares', help='nome do .npz de saída (sem extensão)')
    ap.add_argument('--fontes', help='regex: só fontes que casam (ex.: _compose$)')
    ap.add_argument('--sem-fontes', help='regex: descarta fontes que casam')
    a = ap.parse_args(); F = a.f
    so = re.compile(a.fontes) if a.fontes else None; sem = re.compile(a.sem_fontes) if a.sem_fontes else None
    mp = os.path.join(a.data_v5, 'metadata.csv')
    rows = list(csv.DictReader(open(mp) if os.path.exists(mp) else gzip.open(mp + '.gz', 'rt', encoding='utf-8')))
    pers = collections.defaultdict(dict); meta = {}; hmax = collections.defaultdict(int)
    for r in rows:
        ex = r.get('extra', '')
        if 'dir=' not in ex: continue
        if (so and not so.search(r['fonte'])) or (sem and sem.search(r['fonte'])): continue
        kv = dict(p.split('=', 1) for p in ex.split(';') if '=' in p)
        d = kv.get('dir'); q = int(kv.get('quadro', 0))
        if d == 'unica': d = 'frente'
        if d not in DIRS or q >= F: continue
        chave = (r['grupo'], kv.get('anim', ''), kv.get('folha', ''))
        pers[chave][(DIRS.index(d), q)] = r['id']; meta[chave] = (r['split'], r['fonte'], r['grupo']); hmax[chave] = max(hmax[chave], int(r['h']))
    fols, disps, nqs, splits, fontes, alturas, grupos = [], [], [], [], [], [], []
    for chave, cel in pers.items():
        if len(cel) < 2: continue
        fol = np.zeros((4, F, 64, 64, 4), np.uint8); disp = np.zeros((4, F), bool)
        for (d, q), iid in cel.items():
            img = recolocar(np.array(Image.open(os.path.join(a.data_v5, 'images', iid + '.png')).convert('RGBA')))
            if img is not None: fol[d, q] = img; disp[d, q] = True
        if disp.sum() < 2: continue
        fols.append(fol); disps.append(disp); nqs.append(int(disp.any(0).sum()))
        splits.append({'treino': 0, 'validacao': 1, 'teste': 2}[meta[chave][0]]); fontes.append(meta[chave][1]); alturas.append(hmax[chave]); grupos.append(meta[chave][2])
    os.makedirs(a.saida, exist_ok=True)
    disp = np.stack(disps)
    par_dir = int(sum(int(disp[i, :, q].sum() >= 2) for i in range(len(disps)) for q in range(F)))
    np.savez_compressed(os.path.join(a.saida, a.nome + '.npz'), folhas=np.stack(fols), disp=disp, nq=np.array(nqs, np.int8),
                        split=np.array(splits, np.int8), fonte=np.array(fontes), hmax=np.array(alturas, np.int16), grupo=np.array(grupos))
    print(json.dumps({'personagens_animacoes': len(fols), 'quadros': int(disp.sum()), 'colunas_com_2+_direcoes': par_dir,
                      'split': dict(collections.Counter(splits)), 'fonte': dict(collections.Counter(fontes))}, ensure_ascii=False))

if __name__ == '__main__':
    main()
