"""Folhas turnaround de IA -> vistas em escala nativa, rotuladas por direção.

Para cada <id>.png de gerar_turnaround.py:
1. normalizar.py na folha inteira (grade de ~8 px; confiança mínima 0,3);
2. remove o fundo (cor da borda, preenchimento a partir das bordas com tolerância) e acha as figuras
   (componentes conexos com altura >= --hmin células);
3. rotula cada figura com o classificador de direção (classificador_direcao.py) e fica com a de maior confiança
   por direção;
4. grava as vistas (RGBA, alfa binário) e um JSON com a origem, a confiança e as direções.

Uso (de treino/): python ../experiments/ia_sintetico/processar.py raw_ia/piloto1 --clf raw_ia/dir_clf.pt
"""
import argparse, json, subprocess, sys, tempfile
from pathlib import Path
import numpy as np, torch
from PIL import Image
from scipy import ndimage

AQUI = Path(__file__).resolve().parent
NORMALIZAR = AQUI.parents[1] / 'plugins/pixel-artist/skills/pixel-artist/tools/normalizar.py'
sys.path.insert(0, str(AQUI))
from classificador_direcao import Rede, encaixar, DIRS  # noqa: E402


def normalizar(png, saida):
    r = subprocess.run([sys.executable, '-I', str(NORMALIZAR), str(png), str(saida), '--json', '--limiar', '4'],
                       capture_output=True, text=True, check=True)
    return json.loads(r.stdout.strip().splitlines()[-1])


def sem_fundo(a, tol=18):
    """Fundo = região conectada às bordas com cor perto da mediana da borda (o fundo da difusão tem gradiente leve)."""
    rgb = a[..., :3].astype(int)
    borda = np.concatenate([rgb[0], rgb[-1], rgb[:, 0], rgb[:, -1]])
    ref = np.median(borda, 0)
    perto = np.abs(rgb - ref).max(-1) <= tol
    lab, _ = ndimage.label(perto)
    ids = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    fundo = np.isin(lab, list(ids))
    b = a.copy(); b[fundo] = 0
    return b


def figuras(a, hmin):
    m = a[..., 3] > 0
    m = ndimage.binary_closing(m, np.ones((3, 3)))            # junta arma e mão separadas por 1 célula
    lab, n = ndimage.label(m)
    out = []
    for i, sl in enumerate(ndimage.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if h < hmin or w < 8 or w > 0.8 * h: continue          # mais largo que isso costuma ser duas figuras grudadas
        c = a[sl].copy(); c[lab[sl] != i] = 0
        linhas = (c[..., 3] > 0).any(1)
        if (~linhas[2:-2]).any(): continue               # faixa vazia no meio: duas figuras empilhadas
        out.append((sl[1].start, c))
    return [c for _, c in sorted(out, key=lambda t: t[0])]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('pasta'); ap.add_argument('--clf', required=True)
    ap.add_argument('--hmin', type=int, default=48); ap.add_argument('--conf', type=float, default=0.3)
    ap.add_argument('--pmin', type=float, default=0.9, help='probabilidade mínima da direção')
    a = ap.parse_args()
    ck = torch.load(a.clf, map_location='cpu'); rede = Rede(); rede.load_state_dict(ck['state_dict']); rede.eval()
    pasta = Path(a.pasta); out = pasta / 'vistas'; out.mkdir(exist_ok=True)
    resumo = {'folhas': 0, 'sem_grade': 0, 'figuras': 0, 'aceitas': 0, 'com_2dirs': 0, 'dirs': {d: 0 for d in DIRS}}
    for png in sorted(pasta.glob('*.png')):
        meta = json.load(open(png.with_suffix('.json'))); resumo['folhas'] += 1
        with tempfile.NamedTemporaryFile(suffix='.png') as t:
            nr = normalizar(png, t.name); nat = np.array(Image.open(t.name).convert('RGBA'))
        meta['normalizar'] = nr
        if nr['confianca_grade'] < a.conf: resumo['sem_grade'] += 1; continue
        figs = figuras(sem_fundo(nat), a.hmin); resumo['figuras'] += len(figs)
        if not figs: continue
        with torch.no_grad():
            pr = torch.softmax(rede(torch.stack([encaixar(f) for f in figs])), 1).numpy()
        melhor = {}
        for f, p in zip(figs, pr):
            k = int(p.argmax())
            if p[k] >= a.pmin and (DIRS[k] not in melhor or p[k] > melhor[DIRS[k]][0]): melhor[DIRS[k]] = (float(p[k]), f)
        meta['vistas'] = {}
        for d, (p, f) in melhor.items():
            nome = f"{meta['id']}_{d}.png"; Image.fromarray(f, 'RGBA').save(out / nome)
            meta['vistas'][d] = {'arquivo': nome, 'prob': round(p, 3), 'h': int(f.shape[0]), 'w': int(f.shape[1]),
                                 'cores': int(len(np.unique(f[f[..., 3] > 0][:, :3], axis=0)))}
            resumo['dirs'][d] += 1; resumo['aceitas'] += 1
        if len(melhor) >= 2: resumo['com_2dirs'] += 1
        json.dump(meta, open(out / f"{meta['id']}.json", 'w'), ensure_ascii=False)
    print(json.dumps(resumo, ensure_ascii=False)); json.dump(resumo, open(pasta / 'resumo_processar.json', 'w'))


if __name__ == '__main__':
    main()
