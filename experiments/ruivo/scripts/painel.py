"""Painel de montagem da skill 0.11.0 (§8.4): por região (cabeça e ombro, braço e mão, perna e joelho, pé), o sprite ×4
ao lado da camada de construção (Loomis na cabeça) e da camada de fluxo (linha de ação e curvas C/S de params['fluxo']).
Uso: python3 -I painel.py params.json sprite.png saida.png [anterior.png]
Sem a referência: o painel é versionável.
"""
import sys, os, json
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ruivo

K = 4
REG = {'cabeca_ombro': (14, 0, 62, 34), 'braco_mao': (14, 24, 63, 62), 'perna_joelho': (14, 50, 62, 104), 'pe': (8, 98, 58, 128)}

def layer(im, box, P, kind):
    x0, y0, x1, y1 = box
    base = Image.new('RGBA', im.size, (120, 140, 120, 255)); base.alpha_composite(im)
    c = base.crop(box).resize(((x1 - x0) * K, (y1 - y0) * K), Image.NEAREST)
    if kind == 'sprite': return c
    c = Image.blend(c, Image.new('RGBA', c.size, (255, 255, 255, 255)), 0.45); d = ImageDraw.Draw(c)
    tr = lambda x, y: ((x - x0 + 0.5) * K, (y - y0 + 0.5) * K)
    if kind == 'construcao':
        Lm = P.get('loomis')
        if Lm:
            cx, cy = Lm['c']; r = Lm['r']
            d.ellipse([tr(cx - r, cy - r), tr(cx + r, cy + r)], outline=(0, 0, 255), width=1)
            for nome, pts in ruivo.loomis_lines(Lm).items():
                vis = [tr(x, y) for x, y, v in pts if v]
                col = {'centro': (255, 0, 0), 'sobrancelha': (0, 0, 255), 'olhos': (0, 150, 0), 'nariz': (200, 0, 200), 'lateral': (0, 120, 200), 'queixo': (255, 0, 0)}[nome]
                if len(vis) > 1: d.line(vis, fill=col, width=1)
                elif vis: d.ellipse([vis[0][0] - 3, vis[0][1] - 3, vis[0][0] + 3, vis[0][1] + 3], outline=col)
        for p in P['parts']:   # eixos dos sólidos
            s = p['solid']
            if s['t'] == 'cyl': d.line([tr(*s['a']), tr(*s['b'])], fill=(0, 0, 0), width=1)
    if kind == 'fluxo':
        for nome, pts in P.get('fluxo', {}).items():
            d.line([tr(x, y) for x, y in pts], fill=(255, 0, 0) if nome == 'acao' else (0, 0, 200), width=2)
    return c

def main():
    P = ruivo.load_params(sys.argv[1]); im = Image.open(sys.argv[2]).convert('RGBA')
    prev = Image.open(sys.argv[4]).convert('RGBA') if len(sys.argv) > 4 else None
    rows = []
    for nome, box in REG.items():
        tiles = ([layer(prev, box, P, 'sprite')] if prev else []) + [layer(im, box, P, k) for k in ('sprite', 'construcao', 'fluxo')]
        w = sum(t.width for t in tiles) + 6 * (len(tiles) - 1); h = tiles[0].height
        row = Image.new('RGBA', (w, h), (230, 230, 230, 255)); x = 0
        for t in tiles: row.paste(t, (x, 0)); x += t.width + 6
        rows.append(row)
    W = max(r.width for r in rows); H = sum(r.height for r in rows) + 6 * (len(rows) - 1)
    out = Image.new('RGBA', (W, H), (230, 230, 230, 255)); y = 0
    for r in rows: out.paste(r, (0, y)); y += r.height + 6
    out.save(sys.argv[3])

if __name__ == '__main__':
    main()
