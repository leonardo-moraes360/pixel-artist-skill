"""Rubrica: compara o sprite gerado (nativo 72x128) com a referência nativa reconstruída (fora do git).
Uso: python3 -I score.py ref_nativa.png ref_mat.npy gerado.png [--painel saida.png]
Erro por região: erro médio de cor após redução 4x (sobre fundo preto), como na raposa (skill §8.3).
IoU por material: mapa de peças do gerador (<gerado>_parts.npy) contra o mapa de material da referência (ficha.py).
"""
import sys, os, json
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ficha

REG = {'cabeca': (16, 0, 50, 27), 'tronco': (22, 22, 56, 56), 'bracos': [(14, 25, 27, 59), (44, 30, 63, 62)],
       'calca': (15, 50, 62, 101), 'botas': (9, 99, 57, 127)}

def flat(a, box):
    x0, y0, x1, y1 = box; im = Image.fromarray(a).crop(box)
    bg = Image.new('RGBA', im.size, (0, 0, 0, 255)); bg.alpha_composite(im)
    sz = (max(1, im.width // 4), max(1, im.height // 4))
    return np.array(bg.convert('RGB').resize(sz, Image.BOX), float)

def region_err(ref, gen, box):
    boxes = box if isinstance(box, list) else [box]
    e = [np.abs(flat(ref, b) - flat(gen, b)).mean(-1).ravel() for b in boxes]
    return round(float(np.concatenate(e).mean()), 1)

def score(ref_png, ref_mat, gen_png):
    ref = np.array(Image.open(ref_png).convert('RGBA')); gen = np.array(Image.open(gen_png).convert('RGBA'))
    ra, ga = ref[..., 3] > 0, gen[..., 3] > 0
    both = ra & ga
    res = {'iou': round(float(both.sum() / (ra | ga).sum()), 3),
           'erro_cor': round(float(np.abs(ref[..., :3].astype(int) - gen[..., :3].astype(int))[both].mean()), 1)}
    res['regioes'] = {k: region_err(ref, gen, b) for k, b in REG.items()}
    res['media'] = round(float(np.mean(list(res['regioes'].values()))), 1)
    refpal = {tuple(c) for c in ref[ra][:, :3]}
    gcols = [tuple(c) for c in gen[ga][:, :3]]
    res['cores'] = len(set(gcols)); res['fora_paleta_ref'] = sum(1 for c in gcols if c not in refpal)
    res['semi_alfa'] = int(((gen[..., 3] > 0) & (gen[..., 3] < 255)).sum())
    from scipy import ndimage as ndi
    res['buracos'] = int((ndi.binary_fill_holes(ga) & ~ga).sum())
    res['isolados'] = int(ficha.isolated(gen[..., :3].astype(int), ga).sum()); res['isolados_ref'] = int(ficha.isolated(ref[..., :3].astype(int), ra).sum())
    # IoU por material (mapa de peças do gerador x mapa de material da referência), contorno fora
    rmat = np.load(ref_mat)
    pp = gen_png.replace('.png', '_parts.npy')
    if os.path.exists(pp):
        lab = np.load(pp); names = json.load(open(gen_png.replace('.png', '_parts.json')))
        gmat = np.full(lab.shape, -1)
        for i, nm in enumerate(names): gmat[lab == i] = ficha.MATS.index(nm.split(':')[1])
        iou = {}
        for k, m in enumerate(ficha.MATS[:-1]):
            a, b = rmat == k, gmat == k
            if a.sum() + b.sum() == 0: continue
            iou[m] = round(float((a & b).sum() / max((a | b).sum(), 1)), 2)
        res['iou_material'] = iou
    return res

if __name__ == '__main__':
    r = score(sys.argv[1], sys.argv[2], sys.argv[3]); print(json.dumps(r, ensure_ascii=False))
    if '--painel' in sys.argv:
        out = sys.argv[sys.argv.index('--painel') + 1]
        a = Image.open(sys.argv[1]).convert('RGBA'); b = Image.open(sys.argv[3]).convert('RGBA')
        c = Image.new('RGBA', (a.width * 2 + 6, a.height), (120, 140, 120, 255)); c.alpha_composite(a, (0, 0)); c.alpha_composite(b, (a.width + 6, 0))
        c.resize((c.width * 4, c.height * 4), Image.NEAREST).save(out)
