"""Vistas do MV-Adapter -> sprites em escala nativa (direção já conhecida pelo azimute).

Para cada personagem: normalizar.py em cada vista (grade de ~8 px), tira o fundo (processar.sem_fundo), fica com a
maior figura e confere altura >= --hmin e confiança de grade >= --conf. Grava <id>_<dir>.png em vistas/ e o JSON.
Uso (de treino/): python ../experiments/ia_sintetico/processar_mv.py raw_ia/mv1
"""
import argparse, json, sys, tempfile
from pathlib import Path
import numpy as np
from PIL import Image
from scipy import ndimage
sys.path.insert(0, str(Path(__file__).resolve().parent))
from processar import normalizar, sem_fundo  # noqa: E402


def maior_figura(a):
    m = a[..., 3] > 0
    lab, n = ndimage.label(ndimage.binary_closing(m, np.ones((3, 3))))
    if not n: return None
    k = np.bincount(lab.ravel())[1:].argmax() + 1
    sl = ndimage.find_objects(lab)[k - 1]
    c = a[sl].copy(); c[lab[sl] != k] = 0
    return c


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('pasta'); ap.add_argument('--hmin', type=int, default=48)
    ap.add_argument('--conf', type=float, default=0.3); a = ap.parse_args()
    pasta = Path(a.pasta); out = pasta / 'vistas'; out.mkdir(exist_ok=True)
    res = {'personagens': 0, 'vistas_ok': 0, 'com_4': 0, 'com_2': 0, 'sem_grade': 0, 'baixo': 0}
    for js in sorted(pasta.glob('*.json')):
        meta = json.load(open(js)); res['personagens'] += 1; ok = {}
        for d, nome in meta['vistas'].items():
            with tempfile.NamedTemporaryFile(suffix='.png') as t:
                nr = normalizar(pasta / nome, t.name); nat = np.array(Image.open(t.name).convert('RGBA'))
            if nr['confianca_grade'] < a.conf: res['sem_grade'] += 1; continue
            f = maior_figura(sem_fundo(nat))
            if f is None or f.shape[0] < a.hmin: res['baixo'] += 1; continue
            arq = f"{meta['id']}_{d}.png"; Image.fromarray(f, 'RGBA').save(out / arq)
            ok[d] = {'arquivo': arq, 'h': int(f.shape[0]), 'w': int(f.shape[1]), 'confianca_grade': nr['confianca_grade'],
                     'cores': int(len(np.unique(f[f[..., 3] > 0][:, :3], axis=0)))}
        meta['ok'] = ok; res['vistas_ok'] += len(ok); res['com_4'] += len(ok) == 4; res['com_2'] += len(ok) >= 2
        json.dump(meta, open(out / js.name, 'w'), ensure_ascii=False)
    print(json.dumps(res)); json.dump(res, open(pasta / 'resumo_processar.json', 'w'))


if __name__ == '__main__':
    main()
