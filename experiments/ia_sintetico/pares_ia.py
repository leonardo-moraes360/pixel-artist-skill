"""Vistas do MV-Adapter (processar_mv.py) -> .npz de pares do gerador, no formato de pares_v5.py.

Cada personagem vira uma folha com 1 quadro (quadro 0) nas direções que passaram. As 4 vistas são quantizadas juntas
para uma paleta única de até --cores cores (median cut sobre os pixels opacos das 4), para a mesma cor do personagem
ser a mesma em todas as direções, como numa folha real. Só entram vistas que cabem no quadro 64×64 (h <= 62).
Todo o conjunto é split de treino (a validação e o teste seguem só com dado real).

Uso (de treino/): python ../experiments/ia_sintetico/pares_ia.py raw_ia/mv3_512 [outras pastas] --saida runs_gerador/dados/v8_ia_mv_pares.npz
"""
import argparse, json, collections
from pathlib import Path
import numpy as np
from PIL import Image
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'treino'))
from pixely.gerador.pares_v5 import recolocar, DIRS  # noqa: E402


def paleta_comum(vistas, n):
    px = np.concatenate([v[v[..., 3] > 0][:, :3] for v in vistas])
    if len(np.unique(px, axis=0)) <= n: return vistas
    q = Image.fromarray(px.reshape(1, -1, 3).astype(np.uint8)).quantize(n, Image.Quantize.MEDIANCUT)
    pal = np.array(q.getpalette()[:3 * n], np.int32).reshape(-1, 3)
    out = []
    for v in vistas:
        m = v[..., 3] > 0; c = v.copy()
        d = ((v[m][:, None, :3].astype(np.int32) - pal[None]) ** 2).sum(-1)
        c[m, :3] = pal[d.argmin(1)]; out.append(c)
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('pastas', nargs='+'); ap.add_argument('--saida', required=True)
    ap.add_argument('--cores', type=int, default=48); ap.add_argument('--f', type=int, default=8)
    a = ap.parse_args()
    fols, disps, grupos, alturas, motivos = [], [], [], [], collections.Counter()
    for pasta in a.pastas:
        for js in sorted((Path(pasta) / 'vistas').glob('*.json')):
            m = json.load(open(js)); ok = {d: v for d, v in m.get('ok', {}).items() if d in DIRS}
            if len(ok) < 2: motivos['menos_de_2'] += 1; continue
            vs = {d: np.array(Image.open(Path(pasta) / 'vistas' / v['arquivo']).convert('RGBA')) for d, v in ok.items()}
            ds = list(vs); q = paleta_comum([vs[d] for d in ds], a.cores)
            fol = np.zeros((4, a.f, 64, 64, 4), np.uint8); disp = np.zeros((4, a.f), bool); h = 0
            for d, v in zip(ds, q):
                c = recolocar(v)
                if c is None: motivos['nao_cabe'] += 1; continue
                fol[DIRS.index(d), 0] = c; disp[DIRS.index(d), 0] = True; h = max(h, v.shape[0])
            if disp.sum() < 2: motivos['menos_de_2_cabem'] += 1; continue
            fols.append(fol); disps.append(disp); grupos.append(f"ia_mv/{Path(pasta).name}/{m['id']}"); alturas.append(h)
    n = len(fols)
    np.savez_compressed(a.saida, folhas=np.stack(fols), disp=np.stack(disps), nq=np.ones(n, np.int8),
                        split=np.zeros(n, np.int8), fonte=np.array(['v8_ia_mv'] * n), hmax=np.array(alturas, np.int16),
                        grupo=np.array(grupos))
    print(json.dumps({'personagens': n, 'vistas': int(np.stack(disps).sum()), 'descartes': dict(motivos)}))


if __name__ == '__main__':
    main()
