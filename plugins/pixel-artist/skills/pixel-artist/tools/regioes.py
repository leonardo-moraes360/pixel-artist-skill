"""Superfície por região do personagem: planos de valor e cor quebrada (SKILL.md §6 e §8).

Uso:
  python3 -I regioes.py cena.png --caixa rosto=x0,y0,x1,y1 --caixa maos=... [--hiper] [--ampliar saida.png]
  python3 -I regioes.py cena.png --mascara rotulos.png [--nomes rosto,maos,pes] [--hiper] [--ampliar saida.png]
--caixa nome=x0,y0,x1,y1 (fim exclusivo; pode repetir) ou --mascara: PNG em tons de cinza onde cada valor > 0 é uma região
(nomes na ordem dos valores crescentes, via --nomes). Só pixels opacos contam.
Por região:
  tons, maior_cor (% da região), faixa_L (p5–p95 de L*);
  planos: divide em três faixas de valor pelos tercis de L*; por faixa, nº de manchas contíguas, maior mancha (% da faixa) e
    manchas de >= 3 px. Passa com >= 2 manchas de >= 3 px na luz e na sombra (regiões com >= 150 px) e maior mancha <= 80%;
  cor quebrada: média de tons distintos por janela 4x4 inteira, desvio médio de L* na janela e % de pixels cuja vizinhança
    3x3 é toda de uma cor. Com --hiper, passa com >= 7 tons, desvio <= 10 e <= 5% (use --fundo-min 6 para fundo).
--ampliar grava as regiões recortadas lado a lado em x4 (nearest).
"""
import sys, json, argparse
import numpy as np
from PIL import Image
from scipy import ndimage as nd

def lab_L(rgb):
    c = rgb.astype(float) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    y = c @ np.array([0.2126, 0.7152, 0.0722]); return 116 * np.cbrt(np.maximum(y, 0.008856)) - 16

def medir(code, L, r, hiper, tons_min):
    out = {'px': int(r.sum())}
    if out['px'] == 0: return out
    u, n = np.unique(code[r], return_counts=True)
    p5, p95 = np.percentile(L[r], [5, 95])
    out.update(tons=int(len(u)), maior_cor=round(100 * n.max() / n.sum(), 1), faixa_L=round(float(p95 - p5), 1))
    t1, t2 = np.percentile(L[r], [33, 67]); faixa = np.full(L.shape, -1); faixa[r] = np.digitize(L[r], [t1, t2])
    pl = {}
    for b, nome in enumerate(('sombra', 'meio', 'luz')):
        mb = faixa == b; lab, k = nd.label(mb); sz = np.bincount(lab.ravel())[1:] if k else np.array([0])
        pl[nome] = {'manchas': int(k), 'maior_pct': round(100 * sz.max() / max(mb.sum(), 1)), 'manchas_3px': int((sz >= 3).sum())}
    ok_planos = all(pl[f]['maior_pct'] <= 80 for f in pl) and (out['px'] < 150 or (pl['luz']['manchas_3px'] >= 2 and pl['sombra']['manchas_3px'] >= 2))
    out['planos'] = pl; out['passa_planos'] = bool(ok_planos)
    H, W = code.shape; pad = np.pad(code, 1, mode='edge'); uni = np.ones((H, W), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1): uni &= pad[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] == code
    er = nd.binary_erosion(r); tj, sj = [], []
    for y in range(0, H - 3, 4):
        for x in range(0, W - 3, 4):
            if r[y:y + 4, x:x + 4].all():
                tj.append(len(np.unique(code[y:y + 4, x:x + 4]))); sj.append(float(L[y:y + 4, x:x + 4].std()))
    cq = {'janelas': len(tj), 'tons_por_janela': round(float(np.mean(tj)), 1) if tj else None,
          'desvio_L_janela': round(float(np.mean(sj)), 1) if sj else None,
          'vizinhanca_uniforme_pct': round(100 * float(uni[er].mean()), 1) if er.any() else None}
    out['cor_quebrada'] = cq
    if hiper and tj:
        out['passa_cor_quebrada'] = bool(cq['tons_por_janela'] >= tons_min and cq['desvio_L_janela'] <= 10 and (cq['vizinhanca_uniforme_pct'] or 0) <= 5)
    return out

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('png'); ap.add_argument('--caixa', action='append', default=[])
    ap.add_argument('--mascara'); ap.add_argument('--nomes'); ap.add_argument('--hiper', action='store_true')
    ap.add_argument('--fundo-min', type=float, default=None, help='tons mínimos por janela (padrão 7; use 6 para fundo)')
    ap.add_argument('--ampliar')
    a = ap.parse_args()
    im = np.array(Image.open(a.png).convert('RGBA')); rgb, op = im[..., :3], im[..., 3] >= 128; H, W = op.shape
    r = rgb.astype(int); code = r[..., 0] * 65536 + r[..., 1] * 256 + r[..., 2]; L = lab_L(rgb)
    regs = {}
    for c in a.caixa:
        nome, box = c.split('=', 1); x0, y0, x1, y1 = map(int, box.split(','))
        m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True; regs[nome] = m & op
    if a.mascara:
        lab = np.array(Image.open(a.mascara).convert('L')); vals = [v for v in np.unique(lab) if v > 0]
        nomes = a.nomes.split(',') if a.nomes else [f'regiao_{v}' for v in vals]
        for v, nome in zip(vals, nomes): regs[nome] = (lab == v) & op
    if not regs: sys.exit('passe --caixa ou --mascara')
    tmin = a.fundo_min if a.fundo_min is not None else 7
    res = {nome: medir(code, L, m, a.hiper, tmin) for nome, m in regs.items()}
    print(json.dumps(res, ensure_ascii=False, indent=1))
    if a.ampliar:
        crops = []
        for m in regs.values():
            ys, xs = np.nonzero(m)
            if len(ys): crops.append(Image.fromarray(im[ys.min():ys.max() + 1, xs.min():xs.max() + 1]).resize(((xs.max() - xs.min() + 1) * 4, (ys.max() - ys.min() + 1) * 4), Image.NEAREST))
        if crops:
            Wt = sum(c.width for c in crops) + 8 * (len(crops) - 1); Ht = max(c.height for c in crops)
            sheet = Image.new('RGBA', (Wt, Ht), (40, 40, 44, 255)); x = 0
            for c in crops: sheet.paste(c, (x, 0)); x += c.width + 8
            sheet.save(a.ampliar)

if __name__ == '__main__':
    main()
