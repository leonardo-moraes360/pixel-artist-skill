"""Rubrica: compara sprite gerado com a referência.
Uso: python3 -I score.py ref.png gen.png out_compare.png
"""
import sys, json
from PIL import Image
from collections import Counter

ref = Image.open(sys.argv[1]).convert('RGBA'); gen = Image.open(sys.argv[2]).convert('RGBA')
rp, gp = ref.load(), gen.load()
W, H = ref.size
inter = uni = 0; colerr = []; n = 0
for y in range(H):
    for x in range(W):
        a, b = rp[x, y][3] > 0, gp[x, y][3] > 0
        inter += a and b; uni += a or b
        if a and b:
            colerr.append(sum(abs(rp[x, y][i] - gp[x, y][i]) for i in range(3)) / 3)
refpal = {p[:3] for p in ref.getdata() if p[3] > 0}
genpal = Counter(p[:3] for p in gen.getdata() if p[3] > 0)
off = {c: k for c, k in genpal.items() if c not in refpal}
# pixels órfãos: opacos sem vizinho de mesma cor (exclui contorno)
orph = 0
for y in range(1, H-1):
    for x in range(1, W-1):
        c = gp[x, y]
        if c[3] == 0 or c[:3] == (55,25,31): continue
        if all(gp[x+dx, y+dy][:3] != c[:3] for dx, dy in ((1,0),(-1,0),(0,1),(0,-1),(1,1),(-1,-1),(1,-1),(-1,1))): orph += 1
semi = sum(1 for p in gen.getdata() if 0 < p[3] < 255)
bb_r, bb_g = ref.getchannel('A').getbbox(), gen.getchannel('A').getbbox()
res = {
    'silhouette_iou': round(inter / uni, 3),
    'mean_color_err_overlap': round(sum(colerr) / len(colerr), 1),
    'n_colors': len(genpal), 'off_palette_px': sum(off.values()),
    'orphan_px': orph, 'semi_alpha_px': semi,
    'bbox_ref': bb_r, 'bbox_gen': bb_g,
}

# métrica por região: erro médio de cor após redução 4x (captura massas de sombra/luz, ignora deslocamento de 1-2 px)
def region_err(box):
    a = ref.crop(box); b = gen.crop(box)
    sz = (max(1, a.width//4), max(1, a.height//4))
    def flat(im):
        bg = Image.new('RGBA', im.size, (0,0,0,255)); bg.alpha_composite(im); return bg.convert('RGB').resize(sz, Image.BOX)
    A, B = flat(a).load(), flat(b).load()
    e = [sum(abs(A[x,y][i]-B[x,y][i]) for i in range(3))/3 for y in range(sz[1]) for x in range(sz[0])]
    return round(sum(e)/len(e), 1)
OX, OY = 57, 30
REG = {'cabeca': (30,0,113,90), 'tronco': (33,88,100,142), 'pernas': (40,140,102,204), 'cauda': (0,104,50,180), 'arma': (95,88,136,135)}
res['regioes'] = {k: region_err((x0+OX, y0+OY, x1+OX, y1+OY)) for k, (x0,y0,x1,y1) in REG.items()}
res['regioes_media'] = round(sum(res['regioes'].values())/len(REG), 1)
print(json.dumps(res, ensure_ascii=False))
# comparação lado a lado 3x
bg = (190, 190, 190, 255)
cmp = Image.new('RGBA', (W*2+8, H), bg)
for i, im in enumerate((ref, gen)):
    t = Image.new('RGBA', (W, H), bg); t.alpha_composite(im); cmp.paste(t, (i*(W+8), 0))
cmp.crop((40, 20, W*2+8-40, H-15)).resize(((W*2+8-80)*3, (H-35)*3), Image.NEAREST).save(sys.argv[3])
