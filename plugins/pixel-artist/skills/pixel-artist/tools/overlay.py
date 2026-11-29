"""Sobrepõe a borda de um material da referência (magenta) e a do gerado (ciano) sobre o sprite gerado.
Mede IoU por material e a distância média entre bordas (chamfer), para guiar correções de contorno.
Uso: python3 -I overlay.py ref.png gen.png anchors.json material x0,y0,x1,y1 escala saida.png
(caixa em coordenadas do recorte = caixa da silhueta da referência; a mesma origem vale para as duas imagens)"""
import sys, json
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, __import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import extract as ex

def mat_mask(png, anchors, name):
    rgb, alpha = ex.load(png)
    names, mat, _, _ = ex.segment(rgb, alpha, anchors)
    return (mat == names.index(name)), rgb, alpha

def border(m): return m & ~ndi.binary_erosion(m)

def chamfer(a, b):
    if not a.any() or not b.any(): return 99.0
    da = ndi.distance_transform_edt(~border(a)); db = ndi.distance_transform_edt(~border(b))
    return float((db[border(a)].mean() + da[border(b)].mean()) / 2)

if __name__ == '__main__':
    ref, gen, anc, name, box, k, out = sys.argv[1:8]
    anchors = json.load(open(anc)); k = int(k)
    x0, y0, x1, y1 = map(int, box.split(','))
    OX, OY = ex.bbox(ex.load(ref)[1])[:2]
    sl = (slice(y0 + OY, y1 + OY), slice(x0 + OX, x1 + OX))
    mr, _, _ = mat_mask(ref, anchors, name); mg, rgb, alpha = mat_mask(gen, anchors, name)
    mr, mg = mr[sl], mg[sl]
    iou = (mr & mg).sum() / max((mr | mg).sum(), 1)
    print(json.dumps({'material': name, 'iou': round(float(iou), 3), 'chamfer_px': round(chamfer(mr, mg), 2), 'recorte_origem': [OX, OY]}))
    base = np.where(alpha[sl][..., None], rgb[sl], 200).astype(np.uint8)
    img = Image.fromarray(base).resize((base.shape[1] * k, base.shape[0] * k), Image.NEAREST)
    px = img.load()
    for m, col in ((border(mg), (0, 255, 255)), (border(mr), (255, 0, 255))):
        for y, x in zip(*np.nonzero(m)):
            for i in range(k):
                px[x * k + i, y * k] = col; px[x * k + i, y * k + k - 1] = col
                px[x * k, y * k + i] = col; px[x * k + k - 1, y * k + i] = col
    img.save(out)
