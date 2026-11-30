"""Amplia lado a lado a mesma região da referência e da versão. Uso: python3 -I zoom.py ref.png gen.png x0,y0,x1,y1 saida.png [escala]"""
import sys
from PIL import Image
ref = Image.open(sys.argv[1]).convert('RGBA'); gen = Image.open(sys.argv[2]).convert('RGBA')
box = tuple(map(int, sys.argv[3].split(','))); k = int(sys.argv[5]) if len(sys.argv) > 5 else 8
w, h = box[2] - box[0], box[3] - box[1]; out = Image.new('RGBA', (w * 2 * k + 10, h * k), (120, 140, 120, 255))
for i, im in enumerate((ref, gen)):
    t = Image.new('RGBA', (w, h), (120, 140, 120, 255)); t.alpha_composite(im.crop(box)); out.paste(t.resize((w * k, h * k), Image.NEAREST), (i * (w * k + 10), 0))
out.save(sys.argv[4])
