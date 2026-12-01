"""Gera os goldens que o binário Go (`internal/`) usa para provar paridade com a inferência Python.

Roda UMA vez, antes de a inferência Python sair do repositório (o resultado é versionado em `internal/testdata/goldens/`):
  - revisor: ~30 sprites versionados de `experiments/` + ~15 com defeito sintético (corrupt.py, semente fixa). Para cada
    um: o PNG de entrada, o JSON do revisor (backend ONNX) e, num .npz, os logits do crítico, o mapa (só sprites de uma
    janela), os logits de categoria e vetores intermediários (imagem preparada, hue_rotate, materiais).
  - gerador: 6 pares do teste (LPC e v5), com o ruído inicial e a saída esperada (8 passos).

Uso (de pixely/, com o pacote ONNX de integracao/exportar.py):
  python3 -I scripts/gerar_goldens.py --pacote runs_gerador/pacote --saida ../internal/testdata/goldens
"""
import os, sys, json, glob, argparse, subprocess
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
sys.path.insert(0, RAIZ); sys.path.insert(0, os.path.join(RAIZ, 'gerador'))
from pixely import revisor as R
from pixely import corrupt as C
from pixely.imagem import to_array, fit_canvas, hue_rotate

def sprites_versionados(repo, n, semente):
    ls = subprocess.run(['git', 'ls-files', 'experiments/**.png'], cwd=repo, capture_output=True, text=True).stdout.split()
    rng = np.random.default_rng(semente); sel = []
    for k in rng.permutation(len(ls)):
        p = os.path.join(repo, ls[k]); im = Image.open(p)
        if im.mode not in ('RGBA', 'LA', 'P') or max(im.size) > 256: continue
        a = np.array(im.convert('RGBA'))
        if (a[..., 3] > 0).sum() < 64: continue
        sel.append((ls[k], a))
        if len(sel) >= n: break
    return sel

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--pacote', default=os.path.join(RAIZ, 'runs_gerador', 'pacote'))
    ap.add_argument('--saida', required=True); ap.add_argument('--n', type=int, default=30); ap.add_argument('--n-defeito', type=int, default=15)
    ap.add_argument('--dados', nargs='+', default=[os.path.join(RAIZ, 'runs_gerador', 'dados', f) for f in ('lpc_pares.npz', 'v5_pares.npz')])
    a = ap.parse_args()
    repo = os.path.abspath(os.path.join(RAIZ, '..'))
    rev = os.path.join(a.saida, 'revisor'); os.makedirs(rev, exist_ok=True)
    px = R.PixelyOnnx(a.pacote, threads=1)
    casos = sprites_versionados(repo, a.n, 0)
    rng = np.random.default_rng(42); defeitos = [d for d in px.defeitos]
    for i, (orig, img) in enumerate(casos[:a.n_defeito]):
        ops = [d for d in defeitos if C.aplicavel(img, d)]; d = ops[rng.integers(len(ops))]
        try: casos.append((f'{orig}#{d}', C.apply(img, d, rng)))
        except Exception: pass
    indice = []
    for k, (origem, img) in enumerate(casos):
        nome = f'{k:03d}'
        Image.fromarray(img).save(os.path.join(rev, nome + '.png'))
        for realismo in ('desconhecido', 'chibi', 'realista'):
            rel = R.revisar(px, img, realismo)[0]
            json.dump(rel, open(os.path.join(rev, f'{nome}_{realismo}.json'), 'w'), ensure_ascii=False, indent=1, sort_keys=True)
        prep, kesc = R.preparar(img, px.mc.get('defeitos') or [])
        js = px._janelas(prep)
        x = np.stack([to_array(j[0]) for j in js]); c = np.zeros(len(js), np.int64)
        lg, mp = px._critico(x, c)
        ok, om = px._categoria(to_array(fit_canvas(prep))[None])
        extra = {'preparada': prep, 'janelas_x': x, 'logits': lg, 'cat_logits': ok, 'hue_006': hue_rotate(prep, 0.06),
                 'materiais': C.materials(prep)[0]}
        if om is not None: extra['cat_modo'] = om
        if len(js) == 1: extra['mapa'] = mp
        np.savez_compressed(os.path.join(rev, nome + '.npz'), **extra)
        indice.append({'id': nome, 'origem': origem, 'escala': int(kesc), 'janelas': len(js)})
    json.dump(indice, open(os.path.join(rev, 'indice.json'), 'w'), ensure_ascii=False, indent=1)
    # escolha inicial do k-means de corrupt.materials: default_rng(0).choice(n, k, replace=False), para portar o PCG64
    tab = [{'n': n, 'k': k, 'idx': np.random.default_rng(0).choice(n, k, replace=False).tolist()} for n in range(2, 400) for k in range(1, 5) if k <= n]
    json.dump(tab, open(os.path.join(a.saida, 'rng_choice.json'), 'w'))

    import onnxruntime as ort, inferencia as G
    from treinar import carregar, conjunto_fixo2
    ger = os.path.join(a.saida, 'gerador'); os.makedirs(ger, exist_ok=True)
    s = ort.InferenceSession(os.path.join(a.pacote, 'gerador.onnx'), providers=['CPUExecutionProvider'])
    fol, disp, split, origd = carregar(a.dados); te = np.nonzero(split == 2)[0]; ind = []
    for kd in range(len(a.dados)):
        for j, p in enumerate(conjunto_fixo2(fol, disp, te[origd[te] == kd], 3, 303)):
            nome = f'{kd}_{j}'; src = p[0]
            ruido = np.random.default_rng(100 + j).standard_normal((1, 4, 64, 64)).astype(np.float32)
            out = G.gerar(s, src, G.DIRS[p[2]], G.DIRS[p[3]], G.TAREFAS[p[4]], 8, ruido=ruido)
            Image.fromarray(src).save(os.path.join(ger, nome + '_src.png')); Image.fromarray(out).save(os.path.join(ger, nome + '_esperado.png'))
            np.save(os.path.join(ger, nome + '_ruido.npy'), ruido)
            ind.append({'id': nome, 'de': G.DIRS[p[2]], 'para': G.DIRS[p[3]], 'tarefa': G.TAREFAS[p[4]], 'passos': 8})
    json.dump(ind, open(os.path.join(ger, 'indice.json'), 'w'), ensure_ascii=False, indent=1)
    meta = json.load(open(os.path.join(a.pacote, 'meta.json')))
    json.dump({'pacote_versao': meta['versao']}, open(os.path.join(a.saida, 'versao.json'), 'w'), indent=1)
    print(json.dumps({'revisor': len(casos), 'gerador': len(ind)}))

if __name__ == '__main__':
    main()
