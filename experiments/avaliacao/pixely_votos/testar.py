"""O pixely (ou outra medida) separa as cenas que o dono aprovou das que ele não escolheu?

Uso (na raiz do repositório): pixely/.venv/bin/python -I experiments/avaliacao/pixely_votos/testar.py [saida.json] [run]
(run padrão: treino/runs/v02; ex.: treino/runs/v03)
Lê as 30 cenas dos três lotes do cavaleiro, roda o pixely v0.2 e o perfil de profundidade, e mede para cada medida a AUC
aprovada × não escolhida (0,5 = acaso) e o p de uma permutação dos votos dentro de cada lote (votos são relativos ao lote).
"""
import sys, os, json
import numpy as np
from PIL import Image

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(RAIZ, 'pixely')); sys.path.insert(0, os.path.join(RAIZ, 'experiments', 'cavaleiro_criativo'))
from pixely.predict import load_run, score
import perfil_planos as pp

VOTOS = {'cavaleiro': {1, 6, 8, 9, 10}, 'cavaleiro_criativo': {1, 3, 4, 5, 9}, 'cavaleiro_v05': {1, 3, 5, 6}}

def auc(pos, neg):
    return sum((a > b) + 0.5 * (a == b) for a in pos for b in neg) / (len(pos) * len(neg))

def main(saida, run=None):
    m = load_run(run or os.path.join(RAIZ, 'pixely', 'runs', 'v02')); rows = []
    for lote, ok in VOTOS.items():
        for i in range(1, 11):
            f = os.path.join(RAIZ, 'experiments', lote, f'g{i:02d}', 'cena.png')
            r = score(m, np.array(Image.open(f).convert('RGBA'))); p = pp.perfil(f, 12)
            rows.append({'lote': lote, 'g': i, 'aprovada': i in ok, **{k: round(float(v), 4) for k, v in r['defeitos'].items()},
                         'salto': p['salto_max'], 'piso': p['piso_fundo']})
    feats = [k for k in rows[0] if k not in ('lote', 'g', 'aprovada')]
    lab = np.array([r['aprovada'] for r in rows]); lotes = np.array([r['lote'] for r in rows]); rng = np.random.default_rng(0)
    res = {}
    for f in feats:
        x = np.array([r[f] for r in rows]); a = auc(x[lab], x[~lab]); cnt = 0; N = 2000
        for _ in range(N):
            l2 = lab.copy()
            for L in VOTOS: idx = np.where(lotes == L)[0]; l2[idx] = rng.permutation(l2[idx])
            cnt += abs(auc(x[l2], x[~l2]) - 0.5) >= abs(a - 0.5)
        res[f] = {'media_aprovadas': round(float(x[lab].mean()), 3), 'media_outras': round(float(x[~lab].mean()), 3),
                  'auc': round(a, 2), 'p_permutacao': round(cnt / N, 3),
                  'auc_por_lote': {L: round(auc(x[lab & (lotes == L)], x[~lab & (lotes == L)]), 2) for L in VOTOS}}
        print(f, res[f])
    json.dump({'cenas': rows, 'resultado': res}, open(saida, 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), 'resultado.json'), sys.argv[2] if len(sys.argv) > 2 else None)
