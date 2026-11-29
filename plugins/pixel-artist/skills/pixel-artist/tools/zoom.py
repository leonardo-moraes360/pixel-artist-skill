"""Amplia lado a lado a mesma região da referência e da versão gerada.
Uso: python3 -I zoom.py ref.png gen.png x0,y0,x1,y1 saida.png [escala]
A caixa é em coordenadas do recorte = caixa da silhueta da REFERÊNCIA (a mesma origem vale para as duas imagens)."""
import sys
from PIL import Image
ref = Image.open(sys.argv[1]).convert('RGBA'); gen = Image.open(sys.argv[2]).convert('RGBA')
x0, y0, x1, y1 = map(int, sys.argv[3].split(',')); k = int(sys.argv[5]) if len(sys.argv) > 5 else 5
OX, OY = ref.getchannel('A').point(lambda a: 255 if a >= 128 else 0).getbbox()[:2]
box = (x0 + OX, y0 + OY, x1 + OX, y1 + OY); w, h = x1 - x0, y1 - y0
out = Image.new('RGBA', (w * 2 * k + 10, h * k), (190, 190, 190, 255))
for i, im in enumerate((ref, gen)):
    t = Image.new('RGBA', (w, h), (190, 190, 190, 255)); t.alpha_composite(im.crop(box)); out.paste(t.resize((w * k, h * k), Image.NEAREST), (i * (w * k + 10), 0))
out.save(sys.argv[4])
print(f'recorte_origem {OX},{OY}')
