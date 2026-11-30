"""Volume por peça: confere numa imagem 2D as features que eliminam o "flat" (SKILL.md §6 e §8).

Uso:
  python3 -I volume.py cena.png --rotulos pecas.png [--nomes a,b,c] [--sobre frente>tras ...] [--metal nome ...] [--luz -1,-1]
  python3 -I volume.py cena.png --npz pecas.npz [--sobre ...] [--metal ...]
--rotulos: PNG em tons de cinza, cada valor > 0 é uma peça (nomes na ordem dos valores crescentes, via --nomes).
--npz: arquivo com PID ou part (int, -1 = fundo) e names (lista de nomes), como os geradores salvam.
--sobre frente>tras: a peça "frente" fica na frente de "tras" (pode repetir). Sem isso, a sombra entre peças não é medida.
--metal: nomes (ou prefixos) das peças de metal polido, para o check de extremos de valor.
--luz dx,dy: direção de onde vem a luz em coordenadas de imagem (padrão -1,-1: alto à esquerda).
Saída (JSON):
  por peça com >= 60 px: coerência da orientação do gradiente de L* (tensor de estrutura), só informativa: na ablação do
    cavaleiro ela não separou o volume inflado do contorno (0,75 contra 0,77 da versão completa); confira o valor pela forma
    no zoom x4;
  por par de peças vizinhas (junção): L* médio na faixa de 2–4 px da junção menos a mediana de cada peça (alvo <= -6);
  por par --sobre: L* na faixa de 1–4 px da peça de trás do lado oposto à luz e do lado da luz, menos a mediana da peça de
    trás (alvo: lado da sombra <= -4, lado da luz sem escurecer);
  por peça --metal: percentis 1 e 99 de L* (alvo: > ~80 e < ~25 na mesma peça).
Lâminas (filete claro de 1 px, sulco escuro de 1 px, uma vez por lâmina) se conferem no zoom ×4.
"""
import sys, json, argparse
import numpy as np
from PIL import Image
from scipy import ndimage as nd

def lab_L(rgb):
    c = rgb.astype(float) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    y = c @ np.array([0.2126, 0.7152, 0.0722]); return 116 * np.cbrt(np.maximum(y, 0.008856)) - 16

def coerencia(L, m):
    Ls = nd.gaussian_filter(L, 1.0); gy, gx = np.gradient(Ls)
    Jxx, Jyy, Jxy = (nd.gaussian_filter(v, 1.5) for v in (gx * gx, gy * gy, gx * gy))
    tr = Jxx + Jyy; det = np.sqrt((Jxx - Jyy) ** 2 + 4 * Jxy ** 2)
    coh = np.where(tr > 1e-6, det / (tr + 1e-9), 0); er = nd.binary_erosion(m, iterations=1)
    w = tr[er]
    return round(float((coh[er] * w).sum() / (w.sum() + 1e-9)), 3) if er.any() else None

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('png'); ap.add_argument('--rotulos'); ap.add_argument('--nomes'); ap.add_argument('--npz')
    ap.add_argument('--sobre', action='append', default=[]); ap.add_argument('--metal', action='append', default=[]); ap.add_argument('--luz', default='-1,-1')
    a = ap.parse_args()
    rgb = np.array(Image.open(a.png).convert('RGB')); L = lab_L(rgb)
    if a.npz:
        d = np.load(a.npz, allow_pickle=False); P = d['PID'] if 'PID' in d else d['part']; nomes = [str(n) for n in d['names']]
    elif a.rotulos:
        lab = np.array(Image.open(a.rotulos).convert('L')); vals = [v for v in np.unique(lab) if v > 0]
        nomes = a.nomes.split(',') if a.nomes else [f'peca_{v}' for v in vals]
        P = np.full(lab.shape, -1); [P.__setitem__(lab == v, i) for i, v in enumerate(vals)]
    else: sys.exit('passe --rotulos ou --npz')
    ids = [i for i in range(len(nomes)) if (P == i).sum() > 0]
    res = {'pecas': {}, 'juncoes': [], 'sobreposicoes': [], 'metal': {}}
    med = {i: float(np.median(L[P == i])) for i in ids}
    for i in ids:
        m = P == i
        if m.sum() >= 60:
            c = coerencia(L, m); res['pecas'][nomes[i]] = {'px': int(m.sum()), 'coerencia_informativa': c}
    # junções: pares vizinhos
    dist = {i: nd.distance_transform_edt(P != i) for i in ids}
    vistos = set()
    for i in ids:
        viz = np.unique(P[nd.binary_dilation(P == i) & (P != i) & (P >= 0)])
        for j in viz:
            if j not in ids or (j, i) in vistos: continue
            vistos.add((i, j)); out = {'pecas': [nomes[i], nomes[j]]}
            ok = True
            for x, y in ((i, j), (j, i)):
                faixa = (P == x) & (dist[y] >= 2) & (dist[y] <= 4)
                if faixa.sum() >= 3:
                    dl = round(float(L[faixa].mean() - med[x]), 1); out[nomes[x]] = dl; ok &= dl <= -6
                else: out[nomes[x]] = None
            out['passa'] = bool(ok); res['juncoes'].append(out)
    # sombra entre peças sobrepostas
    lx, ly = map(float, a.luz.split(',')); n = np.hypot(lx, ly); lx, ly = lx / n, ly / n
    for s in a.sobre:
        f, t = s.split('>'); fi, ti = nomes.index(f), nomes.index(t)
        dt, (iy, ix) = nd.distance_transform_edt(P != fi, return_indices=True)
        faixa = (P == ti) & (dt >= 1) & (dt <= 4)
        yy, xx = np.nonzero(faixa)
        # vetor do pixel até a peça da frente; se a frente está do lado da luz, o pixel está no lado da sombra
        vx, vy = ix[yy, xx] - xx, iy[yy, xx] - yy; lado_sombra = (vx * lx + vy * ly) > 0
        sm = np.zeros_like(faixa); sm[yy[lado_sombra], xx[lado_sombra]] = True
        lz = np.zeros_like(faixa); lz[yy[~lado_sombra], xx[~lado_sombra]] = True
        dS = round(float(L[sm].mean() - med[ti]), 1) if sm.sum() >= 3 else None
        dL = round(float(L[lz].mean() - med[ti]), 1) if lz.sum() >= 3 else None
        res['sobreposicoes'].append({'frente': f, 'tras': t, 'lado_sombra': dS, 'lado_luz': dL,
                                     'passa': dS is not None and dS <= -4 and (dL is None or dL > -4)})
    for pref in a.metal:
        for i in ids:
            if nomes[i].startswith(pref) and (P == i).sum() > 60:
                p1, p99 = np.percentile(L[P == i], [1, 99])
                res['metal'][nomes[i]] = {'L_p1': round(float(p1), 1), 'L_p99': round(float(p99), 1), 'passa': bool(p99 > 80 and p1 < 25)}
    print(json.dumps(res, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
