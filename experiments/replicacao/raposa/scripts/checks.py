"""Checks derivados das fontes: doubles no contorno, contraste de valor entre degraus de rampa, teste de silhueta.
Uso: python3 -I checks.py sprite.png"""
import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from PIL import Image
import fox
im = Image.open(sys.argv[1]).convert('RGBA'); p = im.load(); W, H = im.size
OUT = {fox.OUTLINE} | {r[-1] for r in fox.R.values()} | {r[3] for r in fox.R.values()}
def isout(x, y): return 0 <= x < W and 0 <= y < H and p[x, y][3] and p[x, y][:3] in OUT
# double = pixel de contorno em "L": tem vizinho de contorno na horizontal E na vertical, e a diagonal entre eles não é contorno
doubles = 0
for y in range(H):
    for x in range(W):
        if not isout(x, y): continue
        for dx in (-1, 1):
            for dy in (-1, 1):
                if isout(x+dx, y) and isout(x, y+dy) and not isout(x+dx, y+dy): doubles += 1; break
            else: continue
            break
def lum(c): return round(0.299*c[0] + 0.587*c[1] + 0.114*c[2])
ramps = {}
for k, r in fox.R.items():
    u = []
    for c in r:
        if c not in u: u.append(c)
    L = [lum(c) for c in u]; steps = [L[i] - L[i+1] for i in range(len(L)-1)]
    ramps[k] = {'lum': L, 'menor_degrau': min(steps) if steps else None}
print(json.dumps({'doubles_contorno': doubles, 'rampas': ramps, 'degraus_<12': [k for k, v in ramps.items() if v['menor_degrau'] is not None and v['menor_degrau'] < 12]}, ensure_ascii=False))
# teste de silhueta e de valor (cinza)
a = im.getchannel('A'); b = a.getbbox()
sil = Image.new('RGBA', im.size, (230,230,230,255)); sil.paste((0,0,0,255), mask=a)
g = im.convert('LA').convert('RGBA'); bg = Image.new('RGBA', im.size, (230,230,230,255)); bg.alpha_composite(g)
w, h = b[2]-b[0], b[3]-b[1]; outp = Image.new('RGBA', (w*3+20, h), (230,230,230,255))
for i, t in enumerate((im, sil, bg)):
    c = Image.new('RGBA', (w, h), (230,230,230,255)); c.alpha_composite(t.crop(b)); outp.paste(c, (i*(w+10), 0))
outp.resize((outp.width*2, outp.height*2), Image.NEAREST).save(sys.argv[1].replace('.png', '_checks.png'))
