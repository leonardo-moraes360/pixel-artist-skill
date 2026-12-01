"""Folhas de contato do dataset para revisão visual dos rótulos (uma por categoria ou por modo).

Uso: python -m pixely.dataset.contato data_v2 [--por categoria|modo] [--n 160] [--fonte wesnoth]
Saída: <data>/contato/<valor>.png. Cada célula: sprite encaixado por fator inteiro em 64x64 sobre xadrez,
com uma faixa colorida embaixo indicando a fonte (legenda no topo).
"""
import os, sys, csv, math, random, argparse
import numpy as np
from PIL import Image, ImageDraw

CORES_FONTE = {'crawl': (230, 80, 60), 'superpowers': (240, 200, 40), 'lpc': (60, 170, 80), 'wesnoth': (60, 120, 230),
               'cdda': (150, 90, 200), 'tuxemon': (240, 130, 200),
               # v2 extras e v3
               'wesnoth_addons': (60, 200, 230), 'crawl_main': (230, 120, 60), 'cdda_extra': (180, 120, 230),
               'cdda_v3': (120, 60, 160), 'wesnoth_v3': (30, 70, 160), 'tuxemon_v3': (250, 170, 220), 'lpc_v3': (40, 120, 50),
               'pixel_dungeon': (200, 200, 200), 'mindustry': (250, 150, 0), 'opengfx': (0, 160, 140), 'freeciv': (140, 70, 20),
               'oga': (255, 255, 255)}
CELL = 64

def cell(a):
    H, W = a.shape[:2]; m = max(H, W)
    if m > CELL: k = math.ceil(m / CELL); a = a[::k, ::k]
    else: k = max(1, CELL // m); a = np.repeat(np.repeat(a, k, 0), k, 1)
    bg = np.indices((CELL, CELL)).sum(0) // 8 % 2
    out = np.where(bg[..., None], 200, 170).astype(np.uint8).repeat(3, 2)
    H, W = a.shape[:2]; y0, x0 = (CELL - H) // 2, (CELL - W) // 2
    sub = out[y0:y0 + H, x0:x0 + W]; m = a[..., 3:4] > 0
    out[y0:y0 + H, x0:x0 + W] = np.where(m, a[..., :3], sub)
    return out

def sheet(rows, data, title, cols=16):
    n = len(rows); r = math.ceil(n / cols)
    img = Image.new('RGB', (cols * (CELL + 2), r * (CELL + 6) + 18), (40, 40, 40)); d = ImageDraw.Draw(img)
    d.text((4, 3), title + '  |  ' + '  '.join(f + '' for f in CORES_FONTE), fill=(255, 255, 255))
    x = 4 + len(title + '  |  ') * 6
    for f, c in CORES_FONTE.items():
        d.rectangle([x - 2, 13, x + len(f) * 6, 15], fill=c); x += (len(f) + 2) * 6
    for i, row in enumerate(rows):
        a = np.array(Image.open(os.path.join(data, 'images', row['id'] + '.png')).convert('RGBA'))
        X, Y = (i % cols) * (CELL + 2), 18 + (i // cols) * (CELL + 6)
        img.paste(Image.fromarray(cell(a)), (X, Y))
        d.rectangle([X, Y + CELL, X + CELL - 1, Y + CELL + 3], fill=CORES_FONTE.get(row['fonte'], (255, 255, 255)))
    return img

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('data'); ap.add_argument('--por', default='categoria')
    ap.add_argument('--n', type=int, default=160); ap.add_argument('--fonte'); ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args()
    rows = list(csv.DictReader(open(os.path.join(a.data, 'metadata.csv'))))
    if a.fonte: rows = [r for r in rows if r['fonte'] == a.fonte]
    out = os.path.join(a.data, 'contato'); os.makedirs(out, exist_ok=True)
    rng = random.Random(a.seed)
    for v in sorted({r[a.por] for r in rows}):
        sel = [r for r in rows if r[a.por] == v]; rng.shuffle(sel); sel = sorted(sel[:a.n], key=lambda r: (r['fonte'], r['grupo']))
        name = v + (f'_{a.fonte}' if a.fonte else '')
        sheet(sel, a.data, f'{a.por}={v} ({len(sel)} de {sum(r[a.por] == v for r in rows)})').save(os.path.join(out, name + '.png'))
        print(os.path.join(out, name + '.png'))

if __name__ == '__main__':
    main()
