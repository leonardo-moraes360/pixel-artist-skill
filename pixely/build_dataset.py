"""pixely — construtor do dataset de pixel art.

Fontes (todas com licença aberta; créditos por item em metadata.csv):
  crawl     github.com/crawl/tiles (release Nov-2015)                CC0 (exclui TILES_UNDER_UNKNOWN_LICENSE.md)
  superpow  github.com/sparklinlabs/superpowers-asset-packs          CC0
  lpc       github.com/LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator
            camadas compostas em personagens; licenças por camada (CREDITS.csv): OGA-BY 3.0 / CC-BY-SA 3.0 / GPL 3.0

Passos: carregar -> escala nativa (desfaz ampliação inteira) -> fatiar spritesheets por componente ->
recortar bbox -> filtrar tamanho -> deduplicar (hash exato + dHash) -> rotular categoria e resolução ->
grupo (folha/pasta de origem) -> split por grupo estratificado (70/15/15) -> salvar PNGs + metadata.csv + datasheet.

Uso: python3 -I build_dataset.py <raw_dir> <out_dir>
"""
import os, sys, csv, json, hashlib, random, re
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

SEED = 1337
CATS = ['personagem', 'npc_monstro', 'prop', 'tile', 'efeito', 'ui', 'retrato', 'cenario']
CAPS = {  # limite por (fonte, categoria) para não deixar uma fonte dominar
    ('crawl', 'npc_monstro'): 260, ('crawl', 'prop'): 200, ('crawl', 'tile'): 160, ('crawl', 'efeito'): 70,
    ('crawl', 'ui'): 60, ('crawl', 'personagem'): 40,
}
FRAMES_PER_SHEET = 6

def res_class(h):
    return 'baixa' if h <= 32 else ('media' if h <= 64 else 'alta')

def native_scale(a):
    """Maior fator inteiro k tal que a imagem é um upscale nearest exato por k (pixel art ampliada)."""
    H, W = a.shape[:2]
    for k in (8, 6, 5, 4, 3, 2):
        if H % k or W % k: continue
        small = a[::k, ::k]
        if np.array_equal(np.repeat(np.repeat(small, k, 0), k, 1), a): return k
    return 1

def to_rgba(path):
    im = Image.open(path).convert('RGBA'); a = np.array(im)
    a[a[..., 3] < 128] = 0; a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)   # alfa binário
    return a

def crop(a):
    ys, xs = np.nonzero(a[..., 3])
    if len(ys) == 0: return None
    return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]

def components(a, min_area=30):
    m = a[..., 3] > 0
    lab, n = ndi.label(m, structure=np.ones((3, 3)))
    out = []
    for sl in ndi.find_objects(lab):
        if sl is None: continue
        sub = a[sl].copy(); sub[~m[sl]] = 0
        c = crop(sub)
        if c is not None and (c[..., 3] > 0).sum() >= min_area: out.append(c)
    return out

def dhash(a, n=8):
    g = Image.fromarray(a).convert('L').resize((n + 1, n), Image.BILINEAR)
    d = np.array(g, int); return ''.join('1' if v else '0' for v in (d[:, 1:] > d[:, :-1]).ravel())

def n_colors(a):
    m = a[..., 3] > 0; return len(np.unique(a[m][:, :3], axis=0))

# ---------------- rotulagem por fonte ----------------
def crawl_items(raw):
    base = os.path.join(raw, 'crawl_tiles', 'releases', 'Nov-2015')
    bad = set(re.findall(r'- (\S+\.png)', open(os.path.join(raw, 'crawl_tiles', 'TILES_UNDER_UNKNOWN_LICENSE.md')).read()))
    for dp, dn, fn in os.walk(base):
        dn.sort()
        rel = os.path.relpath(dp, base); top = rel.split(os.sep)[0]
        if top in ('UNUSED', 'misc'): continue
        for f in sorted(fn):
            if not f.endswith('.png') or f in bad: continue
            cat = None
            if top == 'mon': cat = 'npc_monstro'
            elif top == 'item': cat = 'prop'
            elif top == 'effect': cat = 'efeito'
            elif top == 'gui': cat = 'ui'
            elif top == 'player': cat = 'personagem' if rel.startswith('player/base') else None
            elif top == 'dngn':
                sub = rel.split(os.sep)[1] if os.sep in rel else ''
                cat = 'tile' if sub in ('floor', 'wall', 'water', 'trees') else 'prop'
            if cat: yield os.path.join(dp, f), cat, 'crawl/' + rel, 'CC0-1.0', 'Dungeon Crawl Stone Soup artists (ver ARTISTS.md)', 'https://github.com/crawl/tiles'

SP_RULES = [  # (regex no caminho, categoria) — primeira que casar
    (r'faceset', 'retrato'), (r'/hud|/HUD|/ui', 'ui'),
    (r'background', 'cenario'), (r'/layers', 'cenario'),
    (r'/fx|effects|particles|/shots|/shoot', 'efeito'),
    (r'monster|/npc|enemies|enemy', 'npc_monstro'),
    (r'character|/char|playable|/head', 'personagem'),
    (r'item|weapon|projectile|element|food|ships|attach', 'prop'),
    (r'tile', 'tile'),
]
def superpowers_items(raw):
    base = os.path.join(raw, 'superpowers')
    for dp, dn, fn in os.walk(base):
        dn.sort()
        if '.git' in dp: continue
        rel = os.path.relpath(dp, base)
        for f in sorted(fn):
            if not f.endswith('.png'): continue
            path = '/' + rel + '/' + f
            cat = next((c for rx, c in SP_RULES if re.search(rx, path)), None)
            if cat: yield os.path.join(dp, f), cat, 'superpowers/' + rel + '/' + f[:-4], 'CC0-1.0', 'Sparklin Labs / Pixel-boy (Superpowers asset packs)', 'https://github.com/sparklinlabs/superpowers-asset-packs'

HAIR_HUES = [(0.07, 0.55), (0.08, 0.35), (0.10, 0.65), (0.03, 0.6), (0.11, 0.25), (0.0, 0.0)]
def recolor(im, kind, rng):
    """Camadas LPC vêm em paleta neutra para recolorir: mantém o valor de cada tom, aplica matiz/saturação
    e hue-shift (sombras puxam para tons mais frios), como faz o gerador do LPC."""
    import colorsys
    a = np.array(im).astype(float); m = a[..., 3] > 0
    if kind == 'hair': h0, s0 = rng.choice(HAIR_HUES)
    else: h0, s0 = rng.random(), rng.uniform(0.3, 0.7)
    rgb = a[..., :3][m] / 255.0
    out = []
    for r, g, b in rgb:
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        hh = (h0 + (0.5 - l) * 0.08) % 1.0          # hue-shift com o valor
        ss = s0 * (0.6 + 0.8 * (1 - abs(l - 0.5) * 2))
        out.append(colorsys.hls_to_rgb(hh, min(max(l * 0.92, 0), 1), min(ss, 1)))
    a[..., :3][m] = np.array(out) * 255
    return Image.fromarray(a.astype(np.uint8), 'RGBA')

def lpc_composites(raw, n=70, rng=None):
    base = os.path.join(raw, 'lpc', 'spritesheets')
    credits = {}
    with open(os.path.join(raw, 'lpc', 'CREDITS.csv'), newline='') as fh:
        for row in csv.DictReader(fh): credits[row['filename'].strip()] = (row['authors'].strip(), row['licenses'].strip())
    def find(sub, bodytype):
        out = []
        for dp, dn, fn in os.walk(os.path.join(base, sub)):
            dn.sort()
            if 'walk.png' in fn and (bodytype in dp.split(os.sep)): out.append(os.path.join(dp, 'walk.png'))
        return sorted(out)
    for i in range(n):
        bt = rng.choice(['male', 'female'])
        layers = [os.path.join(base, 'body', 'bodies', bt, 'walk.png'), os.path.join(base, 'head', 'heads', 'human', bt, 'walk.png')]
        for sub in ('feet', 'legs', 'torso', 'hair'):
            opts = find(sub, bt) if sub != 'hair' else sorted(os.path.join(dp, 'walk.png') for dp, _, fn in os.walk(os.path.join(base, 'hair')) if 'walk.png' in fn and ('adult' in dp.split(os.sep) or bt in dp.split(os.sep)))
            if sub == 'torso':   # camisa/jaqueta/armadura completas, não peças mínimas (suspensório, bandagem)
                full = [o for o in opts if any(k in o.split(os.sep) for k in ('clothes', 'jacket', 'armour', 'robes', 'chainmail', 'vest', 'shirts'))]
                opts = full or opts
            if opts: layers.append(rng.choice(opts))
        layers = [l for l in layers if os.path.exists(l)]
        sheet = None
        for l in layers:
            im = Image.open(l).convert('RGBA')
            kind = os.path.relpath(l, base).split(os.sep)[0]
            if kind in ('feet', 'legs', 'torso', 'hair'): im = recolor(im, kind, rng)
            if sheet is None: sheet = Image.new('RGBA', im.size, (0, 0, 0, 0))
            if im.size == sheet.size: sheet.alpha_composite(im)
        a = np.array(sheet)
        auth, lic = set(), set()
        for l in layers:
            key = os.path.relpath(l, base)
            if key in credits:
                auth.update(x.strip() for x in credits[key][0].split(',')); lic.update(x.strip() for x in credits[key][1].split(','))
        yield a, 'personagem', f'lpc/composite_{i:03d}', ';'.join(sorted(lic)) or 'CC-BY-SA-3.0;GPL-3.0', ';'.join(sorted(auth))[:500], 'https://github.com/LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator', [os.path.relpath(l, base) for l in layers]

def main():
    raw, out = sys.argv[1], sys.argv[2]
    rng = random.Random(SEED)
    os.makedirs(os.path.join(out, 'images'), exist_ok=True)
    items, seen_hash, seen_dh = [], set(), {}
    stats = {'descartado_duplicata': 0, 'descartado_tamanho': 0, 'reescalado': 0, 'descartado_cap': 0}
    cap_count = {}

    def add(a, cat, group, lic, author, url, source, extra=''):
        k = native_scale(a)
        if k > 1: a = a[::k, ::k]; stats['reescalado'] += 1
        c = crop(a)
        if c is None: return
        h, w = c.shape[:2]
        if h < 8 or w < 8 or h > 256 or w > 256 or (c[..., 3] > 0).sum() < 40: stats['descartado_tamanho'] += 1; return
        hx = hashlib.sha1(c.tobytes() + bytes(c.shape[:2])).hexdigest()
        if hx in seen_hash: stats['descartado_duplicata'] += 1; return
        dh = dhash(c) + f'{h}x{w}'
        if dh in seen_dh and seen_dh[dh] != group: stats['descartado_duplicata'] += 1; return  # quase-duplicata entre grupos (vazamento)
        key = (source, cat); lim = CAPS.get(key)
        if lim and cap_count.get(key, 0) >= lim: stats['descartado_cap'] += 1; return
        cap_count[key] = cap_count.get(key, 0) + 1
        seen_hash.add(hx); seen_dh[dh] = group
        iid = f'{len(items):05d}'
        Image.fromarray(c).save(os.path.join(out, 'images', iid + '.png'))
        items.append({'id': iid, 'fonte': source, 'categoria': cat, 'resolucao': res_class(h), 'h': h, 'w': w, 'n_cores': n_colors(c),
                      'escala_original': k, 'grupo': group, 'licenca': lic, 'autoria': author, 'url': url, 'extra': extra})

    crawl = list(crawl_items(raw)); rng.shuffle(crawl)
    for path, cat, group, lic, au, url in crawl:
        add(to_rgba(path), cat, group, lic, au, url, 'crawl')
    for path, cat, group, lic, au, url in superpowers_items(raw):
        a = to_rgba(path)
        k = native_scale(a)
        if k > 1: a = a[::k, ::k]
        H, W = a.shape[:2]
        if cat == 'cenario' and (H > 96 or W > 96):   # cenários grandes: recortes 64x64 opacos
            got = 0
            for _ in range(12):
                if got >= 3: break
                y = rng.randrange(0, max(1, H - 64)); x = rng.randrange(0, max(1, W - 64))
                cr = a[y:y + 64, x:x + 64].copy()
                if n_colors(cr) < 6: continue    # recorte quase liso (céu) não carrega informação
                add(cr, cat, group, lic, au, url, 'superpowers'); got += 1
            continue
        comps = components(a)
        if len(comps) > 1: comps = rng.sample(comps, min(FRAMES_PER_SHEET, len(comps)))
        for c in comps: add(c, cat, group, lic, au, url, 'superpowers')
    for a, cat, group, lic, au, url, layers in lpc_composites(raw, n=70, rng=rng):
        # quadros: 4 direções x (parado, meio passo) numa grade 64x64
        for row in range(4):
            for col in (0, 4):
                fr = a[row * 64:(row + 1) * 64, col * 64:(col + 1) * 64].copy()
                add(fr, cat, group, lic, au, url, 'lpc', extra='|'.join(layers))

    # -------- split por grupo, estratificado por categoria dominante do grupo --------
    groups = {}
    for it in items: groups.setdefault(it['grupo'], []).append(it)
    by_cat = {}
    for g, its in groups.items():
        cat = max(set(i['categoria'] for i in its), key=lambda c: sum(i['categoria'] == c for i in its))
        by_cat.setdefault(cat, []).append(g)
    split_of = {}
    for cat, gs in by_cat.items():
        gs = sorted(gs); rng.shuffle(gs)
        tot = sum(len(groups[g]) for g in gs); acc = 0
        for g in gs:
            frac = acc / max(tot, 1)
            split_of[g] = 'treino' if frac < 0.70 else ('validacao' if frac < 0.85 else 'teste')
            acc += len(groups[g])
        # garante pelo menos 1 grupo em validação e teste quando possível
        if len(gs) >= 3:
            if not any(split_of[g] == 'validacao' for g in gs): split_of[gs[-2]] = 'validacao'
            if not any(split_of[g] == 'teste' for g in gs): split_of[gs[-1]] = 'teste'
    for it in items: it['split'] = split_of[it['grupo']]

    with open(os.path.join(out, 'metadata.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(items[0].keys())); w.writeheader(); w.writerows(items)
    summary = {'total': len(items), 'stats': stats}
    for key in ('fonte', 'categoria', 'resolucao', 'split', 'licenca'):
        summary[key] = {}
        for it in items: summary[key][it[key]] = summary[key].get(it[key], 0) + 1
    summary['categoria_x_split'] = {c: {s: sum(1 for it in items if it['categoria'] == c and it['split'] == s) for s in ('treino', 'validacao', 'teste')} for c in CATS}
    summary['resolucao_x_split'] = {r: {s: sum(1 for it in items if it['resolucao'] == r and it['split'] == s) for s in ('treino', 'validacao', 'teste')} for r in ('baixa', 'media', 'alta')}
    summary['grupos'] = len(groups)
    json.dump(summary, open(os.path.join(out, 'summary.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
