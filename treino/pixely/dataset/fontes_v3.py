"""Fontes novas do dataset pixely v3: tiles, terreno, fundos, UI, efeitos, props e cenas opacas (mapas renderizados).

Cada gerador `<fonte>(raw_v3, rng)` produz dicts com:
    a      RGBA uint8 BRUTO (alfa original; o build binariza, desfaz ampliação inteira e recorta)
    cat    categoria (as 10 do v2)       grupo  grupo de split (folha, pack, mapa, personagem)
    lic, aut, url, versao (commit ou sha256), fonte, modo, tipo ('sprite' | 'tile' | 'cena')
Licenças verificadas e motivo de cada fonte: data_v3/FONTES_V3.md. Download: fetch_sources_v3.sh e oga_fetch.py.
"""
import os, re, csv, json, glob, zlib, base64, struct
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

def load(path):
    """RGBA bruto (paleta com transparência vira alfa 0)."""
    im = Image.open(path)
    if im.mode == 'P' and 'transparency' not in im.info and os.sep + 'opengfx' + os.sep in path:
        a = np.array(im); rgba = np.array(im.convert('RGBA')); rgba[a == 0] = 0; return rgba   # OpenGFX: índice 0 = transparente
    return np.array(im.convert('RGBA'))

def comps(a, min_area=24, max_n=400):
    """Componentes conexos (8-viz.) do alfa. Devolve recortes brutos."""
    m = a[..., 3] > 0
    lab, n = ndi.label(m, structure=np.ones((3, 3)))
    out = []
    for i, sl in enumerate(ndi.find_objects(lab)):
        if sl is None: continue
        sub = a[sl].copy(); sub[lab[sl] != i + 1] = 0
        if (sub[..., 3] > 0).sum() >= min_area: out.append(sub)
        if len(out) >= max_n: break
    return out

def grid(a, tw, th, x0=0, y0=0, border=0):
    """Fatia em células tw x th (com borda entre células)."""
    H, W = a.shape[:2]; out = []
    y = y0
    while y + th <= H:
        x = x0
        while x + tw <= W:
            out.append(((y, x), a[y:y + th, x:x + tw].copy())); x += tw + border
        y += th + border
    return out

def cover(a): return float((a[..., 3] > 0).mean())

# ============================================================== Cataclysm DDA (todos os tipos de tile)
CDDA_URL = 'https://github.com/I-am-Erk/CDDA-Tilesets'
CDDA_SHA = 'eab55f0e2e4686345e1fbc4b1ce8f2bb1b459bed'
# tileset -> modo. Fora: HollowMoon/GiantDays/NeoDays/Retrodays (glifos/silhuetas, como no v2), PenAndPaper (traço
# antisserrilhado, não é pixel art), mapas de overworld (ASCII_Overmap, Larwick_Overmap, SurveyorsMap).
CDDA_TS = {'UltimateCataclysm': 'realista', 'MShockXotto+': 'realista', 'Altica': 'realista', 'BrownLikeBears': 'chibi',
           'HitButton_iso': 'realista', 'Ultica_iso': 'realista', 'IsoMSX+': 'realista', 'Mushroom-Dream': 'realista',
           'MShockXotto+_Portraits': 'realista'}
CDDA_LIC = {'Mushroom-Dream': 'CC-BY-SA-4.0'}
# credits.txt que indicam render 3D ou foto (não é pixel art desenhada): pasta inteira fica de fora
CDDA_RENDER = re.compile(r'render|model by|modeled|sketchfab|blendswap|wikimedia|publicdomainpictures|photo', re.I)
CDDA_SKIP = re.compile(r'(^|_)(overlay|cursor|highlight|line_|weather|lighting|footstep|animation_line|animation_hit|'
                       r'scrap|unknown|fallback|blank|shadow|lit_|darkness|mutation|bionic|effect_|zombie_revival_indicator)', re.I)

def _cdda_cat(name, parts):
    from pixely.dataset.build_dataset import CDDA_PESSOA, CDDA_ANTRO, CDDA_ZUMBI
    from pixely.dataset.fontes_extra import CDDA_ANIMAL, CDDA_HUMANO_X, CDDA_ANTRO_X
    low = '/'.join(parts).lower()
    if name.startswith('mon_'):
        n = name[4:]
        if CDDA_PESSOA.match(n) or CDDA_HUMANO_X.match(n): return 'personagem'
        if CDDA_ANTRO.match(n) or CDDA_ANTRO_X.match(n): return 'antropomorfico'
        if CDDA_ZUMBI.match(n): return 'npc_monstro'
        return 'animal' if CDDA_ANIMAL.search(n) else 'npc_monstro'
    if name.startswith(('npc_', 'player_')): return 'personagem'
    if name.startswith('t_') or '/terrain' in low: return 'tile'
    if name.startswith(('fd_', 'explosion')) or '/field' in low: return 'efeito'
    if 'portrait' in low: return 'retrato'
    return 'prop'   # f_ (móveis), vp_ (peças de veículo), itens

def cdda(raw, rng):
    base = os.path.join(raw, 'cdda', 'gfx')
    for ts in sorted(CDDA_TS):
        root = os.path.join(base, ts)
        if not os.path.isdir(root): continue
        bad_dirs = set()
        for dp, dn, fn in os.walk(root):
            if 'credits.txt' in fn and CDDA_RENDER.search(open(os.path.join(dp, 'credits.txt'), errors='replace').read()): bad_dirs.add(dp)
        for dp, dn, fn in os.walk(root):
            dn.sort()
            if any(dp == b or dp.startswith(b + os.sep) for b in bad_dirs): continue
            rel = os.path.relpath(dp, root); parts = rel.split(os.sep)
            m = re.match(r'pngs_.*?_(\d+)x(\d+)$', parts[0]) if parts[0] != '.' else None
            tw, th = (int(m.group(1)), int(m.group(2))) if m else (None, None)
            for f in sorted(fn):
                if not f.endswith('.png'): continue
                name = f[:-4]
                if CDDA_SKIP.search(name) or 'scrap' in parts: continue
                cat = _cdda_cat(name, parts)
                try: a = load(os.path.join(dp, f))
                except Exception: continue
                cells = [a]
                if tw and a.shape[1] > tw and a.shape[1] % tw == 0 and a.shape[0] == th:   # variações lado a lado
                    cells = [c for _, c in grid(a, tw, th)][:6]
                key = re.sub(r'(_(season|spring|summer|autumn|fall|winter|small|large|giant|huge|s|m|f|mf|\d+))+$', '', name)
                for c in cells:
                    opaque = cover(c) > 0.98
                    yield dict(a=c, cat=cat, grupo='cdda/' + (key[4:] if key.startswith('mon_') else key), lic=CDDA_LIC.get(ts, 'CC-BY-SA-3.0'),
                               aut=f'CDDA-Tilesets contributors ({ts}; créditos em gfx/{ts}/tileset.txt e credits.txt)', url=CDDA_URL,
                               versao=CDDA_SHA, fonte='cdda_v3', modo=CDDA_TS[ts], tipo='tile' if (cat == 'tile' or opaque) else 'sprite')

# ============================================================== Dungeon Crawl: dngn, item, effect, gui
CRAWL_URL, CRAWL_SHA = 'https://github.com/crawl/crawl', '93133b0ba98d222de2390e0e3cf5fc70dedf0bd2'

def crawl(raw, rng, raw_main):
    bad = {os.path.basename(b) for b in re.findall(r'(\S+\.png)', open(os.path.join(raw_main, 'crawl_tiles', 'TILES_UNDER_UNKNOWN_LICENSE.md')).read())}
    base = os.path.join(raw, 'crawl', 'crawl-ref', 'source', 'rltiles')
    for top in ('dngn', 'item', 'effect', 'gui', 'misc'):
        for dp, dn, fn in os.walk(os.path.join(base, top)):
            dn.sort()
            rel = os.path.relpath(dp, base); parts = rel.split(os.sep)
            sub = parts[1] if len(parts) > 1 else ''
            if top == 'misc' and sub != 'icons': continue      # máscaras, halos, cursores
            for f in sorted(fn):
                if not f.endswith('.png') or f in bad: continue
                if re.search(r'mask|overlay|halo|cursor', f): continue
                if top == 'dngn': cat = 'tile' if sub in ('floor', 'wall', 'water', 'trees') else 'prop'
                elif top == 'item': cat = 'prop'
                elif top == 'effect': cat = 'efeito'
                elif sub in ('backgrounds', 'startup'): cat = 'cenario'
                else: cat = 'ui'
                a = load(os.path.join(dp, f))
                yield dict(a=a, cat=cat, grupo='crawl/' + rel, lic='CC0-1.0', aut='Dungeon Crawl Stone Soup artists (ver github.com/crawl/tiles ARTISTS.md)',
                           url=CRAWL_URL, versao=CRAWL_SHA, fonte='crawl_main', modo='realista', tipo='tile' if cat == 'tile' else ('cena' if cat == 'cenario' else 'sprite'))

# ============================================================== Wesnoth: terreno, cenário, itens
WES_URL, WES_SHA = 'https://github.com/wesnoth/wesnoth', '1f8b69bd14282c3cb27c617ad45af9fd8e540d51'
WES_TRANS = re.compile(r'-(n|ne|se|s|sw|nw)(-(n|ne|se|s|sw|nw))*(-\w+)?$|-(in|out|inner|outer|concave|convex|edge|border|transition|tr|bl|br|tl)\b|mask|shadow|overlay|fog|void|off-map|-to-|_to_|grid|hover|editor|alpha')

def wesnoth(raw, rng, raw_main):
    from pixely.dataset.build_dataset import wesnoth_magenta, team_recolor, TEAM_RGB, WES_LIC, WES_AUTH
    magenta = wesnoth_magenta(raw_main); teams = sorted(TEAM_RGB)
    base = os.path.join(raw, 'wesnoth', 'data')
    roots = [('core', os.path.join(base, 'core', 'images'))] + [(c, os.path.join(base, 'campaigns', c, 'images')) for c in sorted(os.listdir(os.path.join(base, 'campaigns'))) if os.path.isdir(os.path.join(base, 'campaigns', c, 'images'))]
    for name, root in roots:
        for kind in ('terrain', 'scenery', 'items'):
            r = os.path.join(root, kind)
            if not os.path.isdir(r): continue
            for dp, dn, fn in os.walk(r):
                dn.sort()
                rel = os.path.relpath(dp, r)
                for f in sorted(fn):
                    if not f.endswith('.png'): continue
                    stem = f[:-4]
                    if kind == 'terrain' and WES_TRANS.search(stem): continue      # peças de transição: fragmentos
                    if re.search(r'mask|shadow|halo|-glow|ColorMap', stem): continue
                    a = load(os.path.join(dp, f))
                    if kind != 'terrain': a = team_recolor(a, magenta, teams[hash(stem) % len(teams)])
                    g0 = re.sub(r'[-_]?\d+$', '', re.split(r'-(?=[a-z]+\d*$)', stem)[0]) or stem
                    yield dict(a=a, cat='tile' if kind == 'terrain' else 'prop', grupo=f'wesnoth/{kind}/{name}/{rel}/{g0}' if name != 'core' else f'wesnoth/{kind}/{rel}/{g0}',
                               lic=WES_LIC, aut=WES_AUTH, url=WES_URL, versao=WES_SHA, fonte='wesnoth_v3', modo='realista', tipo='tile' if kind == 'terrain' else 'sprite')

# ============================================================== Tuxemon: tiles e recortes de mapas Tiled
TUX_URL, TUX_SHA = 'https://github.com/Tuxemon/Tuxemon', '4e63c45b436d372daae9f802bb5efa44232fe151'
# tilesets cuja cadeia de origem em ATTRIBUTIONS.md é toda CC0/CC-BY/CC-BY-SA (sem XYG Open Source License nem LimeZu)
TUX_OK = {
    'core_outdoor.png': ('CC-BY-SA-4.0', 'rubberduck; base: Buch, George_, luke83, PastTheFuture, Midi, ArMM1998, Isaiah658, Drummyfish, Redshrike, Sanglorian (Tuxemon ATTRIBUTIONS.md, Core Outdoor)'),
    'core_outdoor_nature.png': ('CC-BY-SA-4.0', 'rubberduck; base: Buch, George_, luke83, PastTheFuture, Midi, ArMM1998, ZaPaper (Core Outdoor Nature)'),
    'core_outdoor_water.png': ('CC-BY-SA-4.0', 'rubberduck; base: Buch, George_, luke83, PastTheFuture, Midi, ArMM1998, ZaPaper (Core Outdoor Water)'),
    'core_city_and_country.png': ('CC-BY-SA-4.0', 'Tuxemon contributors; base: ArMM1998 (Core City and Country)'),
    'core_indoor_stairs.png': ('CC-BY-SA-4.0', 'rubberduck; base: ArMM1998, Redshrike, Mike Bramson (Core Indoor Stairs)'),
    'Superpowers_Tilesheet.png': ('CC0-1.0', 'Sparklin Labs / Pixel-boy (Superpowers Asset Packs)'),
}

def _tsx(path):
    t = ET.parse(path).getroot(); img = t.find('image')
    return {'tw': int(t.get('tilewidth')), 'th': int(t.get('tileheight')), 'cols': int(t.get('columns') or 0),
            'img': os.path.normpath(os.path.join(os.path.dirname(path), img.get('source'))), 'count': int(t.get('tilecount') or 0)}

def _layer_gids(layer, W, H):
    d = layer.find('data')
    if d is None: return None
    if d.get('encoding') == 'csv':
        g = [int(x) for x in d.text.replace('\n', '').split(',') if x.strip()]
    elif d.get('encoding') == 'base64':
        raw = base64.b64decode(d.text.strip())
        if d.get('compression') == 'zlib': raw = zlib.decompress(raw)
        elif d.get('compression') == 'gzip': raw = zlib.decompress(raw, 16 + zlib.MAX_WBITS)
        g = list(struct.unpack('<%dI' % (len(raw) // 4), raw))
    else: return None
    return np.array(g, np.uint64).reshape(H, W) if len(g) == W * H else None

def tuxemon_mapas(raw, rng, win=12):
    """Recortes de win x win tiles (192 px) de mapas Tiled em que TODO tile de TODAS as camadas vem de um tileset
    da lista TUX_OK e a área fica 100% coberta (cena opaca). Janelas sem sobreposição; até 12 por mapa. Grupo = família do
    mapa (primeiro token do nome: azure_town e azure_town_hall ficam juntos), porque mapas irmãos repetem trechos."""
    mods = os.path.join(raw, 'tuxemon', 'mods')
    cache = {}
    for mp in sorted(glob.glob(os.path.join(mods, '*', 'maps', '*.tmx'))):
        try: root = ET.parse(mp).getroot()
        except Exception: continue
        if root.get('orientation') != 'orthogonal' or root.get('infinite') == '1': continue
        W, H, tw, th = (int(root.get(k)) for k in ('width', 'height', 'tilewidth', 'tileheight'))
        if W < win or H < win: continue
        tss = []
        for ts in root.findall('tileset'):
            src = ts.get('source')
            if not src: continue
            p = os.path.normpath(os.path.join(os.path.dirname(mp), src))
            if not os.path.exists(p): continue
            if p not in cache: cache[p] = _tsx(p)
            tss.append((int(ts.get('firstgid')), cache[p]))
        tss.sort(key=lambda x: x[0])
        layers = [_layer_gids(l, W, H) for l in root.iter('layer') if l.get('visible') != '0']
        layers = [l for l in layers if l is not None]
        if not layers or not tss: continue
        okmask = np.ones((H, W), bool); covered = np.zeros((H, W), bool)
        firsts = np.array([f for f, _ in tss], np.int64)
        lic_of = {}
        for L in layers:
            gid = (L & 0x1FFFFFFF).astype(np.int64)
            ne = gid > 0; covered |= ne
            idx = np.searchsorted(firsts, gid, side='right') - 1
            for i, (f, ts) in enumerate(tss):
                good = os.path.basename(ts['img']) in TUX_OK
                if not good: okmask &= ~(ne & (idx == i))
        ok = okmask & covered
        if not ok.any(): continue
        # renderiza o mapa inteiro uma vez (só células permitidas), depois corta janelas
        full = np.zeros((H * th, W * tw, 4), np.uint8); usedmap = {}
        for L in layers:
            for yy, xx in zip(*np.nonzero(ok & ((L & 0x1FFFFFFF) > 0))):
                g = int(L[yy, xx]); gid = g & 0x1FFFFFFF
                i = int(np.searchsorted(firsts, gid, side='right') - 1); f, ts = tss[i]
                if ('img', ts['img']) not in cache: cache[('img', ts['img'])] = np.array(Image.open(ts['img']).convert('RGBA'))
                im = cache[('img', ts['img'])]
                cols = ts['cols'] or im.shape[1] // ts['tw']; lid = gid - f
                sy, sx = (lid // cols) * ts['th'], (lid % cols) * ts['tw']
                t = im[sy:sy + ts['th'], sx:sx + ts['tw']]
                if t.shape[0] != th or t.shape[1] != tw: continue
                if g & 0x80000000: t = t[:, ::-1]
                if g & 0x40000000: t = t[::-1]
                if g & 0x20000000: t = t.transpose(1, 0, 2)
                dst = full[yy * th:(yy + 1) * th, xx * tw:(xx + 1) * tw]
                al = t[..., 3:4].astype(np.float32) / 255
                dst[..., :3] = (t[..., :3] * al + dst[..., :3] * (1 - al)).astype(np.uint8)
                dst[..., 3] = np.maximum(dst[..., 3], t[..., 3]); usedmap.setdefault((yy, xx), set()).add(os.path.basename(ts['img']))
        cellop = (full[..., 3] == 255).reshape(H, th, W, tw).all(axis=(1, 3)) & ok
        # janelas gulosas sem sobreposição
        taken = np.zeros((H, W), bool); got = 0
        cand = [(y, x) for y in range(0, H - win + 1, 4) for x in range(0, W - win + 1, 4) if cellop[y:y + win, x:x + win].all()]
        rng.shuffle(cand)
        slug = os.path.relpath(mp, mods)
        for (y, x) in cand:
            if got >= 12: break
            if taken[y:y + win, x:x + win].any(): continue
            img = full[y * th:(y + win) * th, x * tw:(x + win) * tw].copy()
            _, cnt = np.unique(img[..., :3].reshape(-1, 3), axis=0, return_counts=True)
            if cnt.max() > 0.6 * cnt.sum(): continue                 # janela quase só grama/água: pouca informação
            used = set().union(*[usedmap.get((yy, xx), set()) for yy in range(y, y + win) for xx in range(x, x + win)])
            taken[y:y + win, x:x + win] = True; got += 1
            lics = sorted({TUX_OK[u][0] for u in used}); auts = '; '.join(TUX_OK[u][1] for u in sorted(used))
            yield dict(a=img, cat='cenario', grupo='tuxemon/mapa/' + re.split(r'[_\-. ]', os.path.basename(slug))[0].lower(), lic=';'.join(lics), aut=auts[:500], url=TUX_URL, versao=TUX_SHA,
                       fonte='tuxemon_v3', modo='chibi', tipo='cena', extra=f'mapa={slug};janela={x},{y}')

def tuxemon_tiles(raw, rng):
    d = os.path.join(raw, 'tuxemon', 'mods', 'tuxemon', 'gfx', 'tilesets')
    for f, (lic, aut) in sorted(TUX_OK.items()):
        p = os.path.join(d, f)
        if not os.path.exists(p): continue
        a = load(p)
        for (y, x), c in grid(a, 16, 16):
            if cover(c) < 0.15: continue
            yield dict(a=c, cat='tile' if cover(c) > 0.98 else 'prop', grupo=f'tuxemon/tileset/{f[:-4]}', lic=lic, aut=aut, url=TUX_URL,
                       versao=TUX_SHA, fonte='tuxemon_v3', modo='chibi', tipo='tile' if cover(c) > 0.98 else 'sprite')

# ============================================================== Shattered Pixel Dungeon e Pixel Dungeon (GPL-3.0)
SPD = {'shattered': ('https://github.com/00-Evan/shattered-pixel-dungeon', '0fbf411d7e785c4cd99e2459d5361e2c534d65f6', 'core/src/main/assets', 'Shattered Pixel Dungeon: Evan Debenham, Aleksandar Komitov e contribuidores; arte original de Watabou'),
       'pixel_dungeon': ('https://github.com/watabou/pixel-dungeon', 'ca458a28f053612973d5d6059dae5f6f2ca4fcb7', 'assets', 'Pixel Dungeon: Oleg Dolya (Watabou)')}
PD_ANIMAL = re.compile(r'^(rat|bat|crab|snake|bee|spinner|scorpio|piranha|swarm|albino|spirit_hawk|fungal_spinner|larva|sheep)')
PD_HEROI = re.compile(r'^(warrior|mage|rogue|huntress|duelist|cleric|avatars|ratking|shopkeeper|blacksmith|wandmaker|ghost|thief|king|guard|monk|necromancer|imp)')
PD_ANTRO = re.compile(r'^(gnoll|tengu|brute|shaman|succubus|ratking|demon)')
SPD_TILE = re.compile(r'^(tiles_|terrain|water\d|raised_terrain|custom_tiles|wall_blocking)')

def pixel_dungeon(raw, rng):
    for src, (url, sha, sub, aut) in SPD.items():
        root = os.path.join(raw, src, sub)
        for dp, dn, fn in os.walk(root):
            dn.sort()
            rel = os.path.relpath(dp, root)
            for f in sorted(fn):
                if not f.endswith('.png'): continue
                stem = f[:-4]; low = (rel + '/' + stem).lower()
                if re.search(r'shadow|occlusion|visual_grid|cursor|textfield|fog|arcs\d|chrome|font|pixel_font|banners|toolbar|status_pane|menu_|surface|boss_hp', low): continue
                a = load(os.path.join(dp, f))
                g = 'pd/' + re.sub(r'\d+$', '', stem)     # mesmo nome nas duas fontes = mesmo grupo (redesenhos ficam juntos)
                if SPD_TILE.match(stem) or 'environment' in rel or rel == '.' and stem.startswith('tiles'):
                    for (y, x), c in grid(a, 16, 16):
                        if cover(c) < 0.15: continue
                        op = cover(c) > 0.98
                        yield dict(a=c, cat='tile' if op else 'prop', grupo=g, lic='GPL-3.0', aut=aut, url=url, versao=sha, fonte='pixel_dungeon', modo='chibi', tipo='tile' if op else 'sprite')
                    continue
                if stem in ('items', 'item_icons') or 'items' in stem:
                    for (y, x), c in grid(a, 16, 16):
                        if cover(c) < 0.05: continue
                        yield dict(a=c, cat='prop', grupo=g, lic='GPL-3.0', aut=aut, url=url, versao=sha, fonte='pixel_dungeon', modo='chibi', tipo='sprite')
                    continue
                if 'effects' in low or stem in ('specks', 'spell_icons'): cat = 'efeito'
                elif 'interfaces' in low or 'icons' in stem or stem in ('buffs', 'badges', 'large_buffs', 'talent_icons'): cat = 'ui'
                elif 'splash' in low: cat = 'cenario'
                elif PD_ANIMAL.match(stem): cat = 'animal'
                elif PD_ANTRO.match(stem): cat = 'antropomorfico'
                elif PD_HEROI.match(stem): cat = 'personagem'
                else: cat = 'npc_monstro'
                if cat == 'cenario':
                    yield dict(a=a, cat=cat, grupo=g, lic='GPL-3.0', aut=aut, url=url, versao=sha, fonte='pixel_dungeon', modo='chibi', tipo='cena'); continue
                for c in comps(a, max_n=60):
                    yield dict(a=c, cat=cat, grupo=g, lic='GPL-3.0', aut=aut, url=url, versao=sha, fonte='pixel_dungeon', modo='chibi', tipo='sprite')

# ============================================================== Mindustry (GPL-3.0)
MDY_URL, MDY_SHA = 'https://github.com/Anuken/Mindustry', '19a0f40d44514f4802a8b79770456e7e32e34da0'

def mindustry(raw, rng):
    root = os.path.join(raw, 'mindustry', 'core', 'assets-raw', 'sprites')
    for dp, dn, fn in os.walk(root):
        dn.sort()
        rel = os.path.relpath(dp, root); parts = rel.split(os.sep)
        for f in sorted(fn):
            if not f.endswith('.png'): continue
            stem = f[:-4]; low = rel.lower() + '/' + stem
            if re.search(r'shadow|-heat|-glow|-light|-mask|-outline|-cell|-team|-top-team|edge|cracks|-preview|-icon|logo|splash|white|alpha|circle|shape', low): continue
            if parts[0] == 'blocks':
                cat = 'tile' if parts[1:2] == ['environment'] else 'prop'
            elif parts[0] == 'units': cat = 'npc_monstro'
            elif parts[0] == 'items': cat = 'prop'
            elif parts[0] == 'effects': cat = 'efeito'
            elif parts[0] in ('ui', 'statuses'): cat = 'ui'
            elif parts[0] == 'bullets': cat = 'efeito'
            else: continue
            a = load(os.path.join(dp, f))
            op = cover(a) > 0.98
            if cat == 'tile' and not op: cat = 'prop'
            g = 'mindustry/' + '/'.join(parts[:2]) + '/' + re.sub(r'\d+$', '', stem.split('-')[0])
            yield dict(a=a, cat=cat, grupo=g, lic='GPL-3.0', aut='Anuken e contribuidores do Mindustry', url=MDY_URL, versao=MDY_SHA,
                       fonte='mindustry', modo='chibi', tipo='tile' if op else 'sprite')

# ============================================================== OpenGFX (GPL-2.0)
OG_URL, OG_SHA = 'https://github.com/OpenTTD/OpenGFX', 'bdea55136ab72c9acd69c8fc761bd8088398bef1'
OG_CAT = {'terrain': 'tile', 'landscape': 'tile', 'trees': 'prop', 'houses': 'prop', 'industries': 'prop', 'infrastructure': 'prop',
          'stations': 'prop', 'trains': 'prop', 'roadvehicles': 'prop', 'ships': 'prop', 'aircraft': 'prop', 'gui': 'ui',
          'AfricanManagerFaces': 'retrato', 'miscellaneous': 'prop', 'extra': 'prop'}

def opengfx(raw, rng):
    root = os.path.join(raw, 'opengfx', 'sprites', 'png')
    for top in sorted(OG_CAT):
        for dp, dn, fn in os.walk(os.path.join(root, top)):
            dn.sort()
            for f in sorted(fn):
                if not f.endswith('.png'): continue
                im = Image.open(os.path.join(dp, f))
                if im.mode != 'P': continue
                idx = np.array(im); rgb = np.array(im.convert('RGB'))
                # caixas azuis (índice 0) contêm o sprite; texto vermelho fica fora delas sobre branco (índice 255)
                inbox = idx != 255
                lab, n = ndi.label(inbox)
                for i, sl in enumerate(ndi.find_objects(lab)):
                    if sl is None: continue
                    reg = lab[sl] == i + 1
                    if not (idx[sl][reg] == 0).any(): continue            # sem fundo azul: é legenda
                    a = np.zeros(reg.shape + (4,), np.uint8); a[..., :3] = rgb[sl]
                    a[..., 3] = np.where(reg & (idx[sl] != 0), 255, 0)
                    if (a[..., 3] > 0).sum() < 30: continue
                    cat = OG_CAT[top]
                    yield dict(a=a, cat=cat, grupo=f'opengfx/{top}/{os.path.splitext(f)[0]}', lic='GPL-2.0', aut='OpenGFX team (ver README.md, seção Credits)',
                               url=OG_URL, versao=OG_SHA, fonte='opengfx', modo='realista', tipo='tile' if cat == 'tile' else 'sprite')

# ============================================================== Freeciv (GPL-2.0+): grades dos .spec
FC_URL, FC_SHA = 'https://github.com/freeciv/freeciv', '92270a750c089c1d460b4884869ea559f46af1cf'
FC_CAT = {'tiles': 'tile', 'earth': 'tile', 'roads': 'prop', 'highways': 'prop', 'cities': 'prop', 'units': 'personagem',
          'extra_units': 'personagem', 'explosions': 'efeito', 'items': 'prop', 'buildings': 'ui', 'small': 'ui', 'events': 'ui',
          'governments': 'ui', 'specialists': 'retrato', 'techs': 'ui', 'treaty': 'ui', 'editor': 'ui', 'space': 'prop', 'citybar': 'ui',
          'icons': 'ui', 'chiefs': 'retrato', 'overlays': None, 'grid': None, 'select': None, 'fog': None, 'cursors': None, 'flags': None,
          'shields': None, 'unitcost': None}

def freeciv(raw, rng):
    data = os.path.join(raw, 'freeciv', 'data')
    for ts in ('trident', 'isotrident', 'hex2t', 'isophex', 'misc'):
        for spec in sorted(glob.glob(os.path.join(data, ts, '*.spec'))):
            kind = os.path.basename(spec)[:-5]
            cat = FC_CAT.get(kind)
            if cat is None: continue
            txt = open(spec, errors='replace').read()
            gm = re.search(r'gfx\s*=\s*"([^"]+)"', txt)
            if not gm: continue
            png = os.path.join(data, gm.group(1) + '.png')
            if not os.path.exists(png): continue
            a = load(png)
            for sec in re.split(r'\n\[grid_', txt)[1:]:
                def num(k, d=0):
                    m = re.search(rf'^{k}\s*=\s*(-?\d+)', sec, re.M); return int(m.group(1)) if m else d
                dx, dy = num('dx'), num('dy')
                if not dx or not dy: continue
                x0, y0, bd = num('x_top_left'), num('y_top_left'), num('pixel_border')
                seen = set()
                for r, c in re.findall(r'^\s*(\d+)\s*,\s*(\d+)\s*,', sec, re.M):
                    r, c = int(r), int(c)
                    if (r, c) in seen: continue
                    seen.add((r, c))
                    y, x = y0 + r * (dy + bd), x0 + c * (dx + bd)
                    cell = a[y:y + dy, x:x + dx]
                    if cell.shape[0] != dy or cell.shape[1] != dx or cover(cell) < 0.1: continue
                    op = cover(cell) > 0.98
                    yield dict(a=cell.copy(), cat=cat, grupo=f'freeciv/{ts}/{kind}', lic='GPL-2.0-or-later', aut='Freeciv artists (ver [info] artists em ' + os.path.relpath(spec, data) + ')',
                               url=FC_URL, versao=FC_SHA, fonte='freeciv', modo='realista', tipo='tile' if (cat == 'tile' or op) else 'sprite')

# ============================================================== Universal LPC: mais animações dos compostos
LPC_URL = 'https://github.com/LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator'

def lpc_anim(raw, rng, n=200, ini=0):
    """Personagens compostos (corpo + cabeça + pés + pernas + torso recoloridos) nas animações slash/spellcast/thrust.
    Grupo = personagem composto (todas as poses dele ficam num só split). Grupos novos (lpc/v3_*): não se misturam com os do v2."""
    from pixely.dataset.build_dataset import recolor
    base = os.path.join(raw, 'lpc', 'spritesheets')
    credits = {}
    with open(os.path.join(raw, 'lpc', 'CREDITS.csv'), newline='') as fh:
        for row in csv.DictReader(fh): credits[row['filename'].strip()] = (row['authors'].strip(), row['licenses'].strip())
    anims = {'slash': 6, 'spellcast': 7, 'thrust': 8}
    from pixely.dataset.build_dataset import LPC_ANIMAL_HEADS
    for i in range(ini, ini + n):
        anim = rng.choice(sorted(anims)); bt = rng.choice(['male', 'female'])
        animal = (i % 2 == 1) if i < 300 else (i % 4 != 0 if i < 1400 else True)   # 300-1399: 3/4 com cabeça de animal; 1400+: todos
        if animal:
            hk = rng.choice(LPC_ANIMAL_HEADS); hd = os.path.join(base, 'head', 'heads', hk)
            head = next((p for p in (os.path.join(hd, bt, anim + '.png'), os.path.join(hd, 'adult', anim + '.png'), os.path.join(hd, anim + '.png')) if os.path.exists(p)), None)
        else:
            head = os.path.join(base, 'head', 'heads', 'human', bt, anim + '.png')
        body = os.path.join(base, 'body', 'bodies', bt, anim + '.png')
        if not head or not os.path.exists(head) or not os.path.exists(body): continue
        layers = [body, head]
        for sub in ('feet', 'legs', 'torso'):
            opts = sorted(os.path.join(dp, anim + '.png') for dp, _, fn in os.walk(os.path.join(base, sub)) if anim + '.png' in fn and bt in dp.split(os.sep))
            if sub == 'torso':
                full = [o for o in opts if any(k in o.split(os.sep) for k in ('clothes', 'jacket', 'armour', 'robes', 'chainmail', 'vest', 'shirts'))]
                opts = full or opts
            if opts: layers.append(rng.choice(opts))
        sheet = None
        for l in layers:
            im = Image.open(l).convert('RGBA')
            kind = os.path.relpath(l, base).split(os.sep)[0]
            if kind in ('feet', 'legs', 'torso'): im = recolor(im, kind, rng)
            if sheet is None: sheet = Image.new('RGBA', im.size, (0, 0, 0, 0))
            if im.size == sheet.size: sheet.alpha_composite(im)
        a = np.array(sheet)
        auth, lic = set(), set()
        for l in layers:
            key = os.path.relpath(l, base)
            if key in credits:
                auth.update(x.strip() for x in credits[key][0].split(',')); lic.update(x.strip() for x in credits[key][1].split(','))
        nf = anims[anim]
        for row in range(4):
            for col in rng.sample(range(nf), min(3, nf)):
                fr = a[row * 64:(row + 1) * 64, col * 64:(col + 1) * 64].copy()
                yield dict(a=fr, cat='antropomorfico' if animal else 'personagem', grupo=f'lpc/v3_{i:03d}', lic=';'.join(sorted(lic)) or 'CC-BY-SA-3.0;GPL-3.0',
                           aut=';'.join(sorted(auth))[:500], url=LPC_URL, versao='86a3719ee4a7e2e9fb27c7c152e29a741d3e930a', fonte='lpc_v3', modo='realista',
                           tipo='sprite', extra=anim + '|' + '|'.join(os.path.relpath(l, base) for l in layers))

# ============================================================== OpenGameArt (pacotes com licença por pacote)
# slug -> (categoria padrão, tamanho de célula p/ folhas (None = arquivo inteiro / componentes), modo, tipo de leitura)
#   leitura: 'tiles' (arquivos individuais), 'grid' (fatia folhas), 'cena' (fundos/parallax inteiros), 'comps' (componentes)
OGA = {
    'dawnlike-16x16-universal-rogue-like-tileset-v181': ('auto', 16, 'chibi', 'grid'),
    'roguelikerpg-pack-1700-tiles': ('auto', 16, 'chibi', 'grid1'),
    'roguelike-indoor-pack': ('auto', 16, 'chibi', 'grid1'),
    'roguelike-modern-city-pack': ('auto', 16, 'chibi', 'grid1'),
    'roguelike-caves-dungeons-pack': ('auto', 16, 'chibi', 'grid1'),
    '1-bit-pack': ('auto', 16, 'chibi', 'grid1'),
    'tiny-dungeon': ('auto', 16, 'chibi', 'tiles'),
    'tiny-town': ('auto', 16, 'chibi', 'tiles'),
    'micro-roguelike': ('auto', 8, 'chibi', 'tiles'),
    'pixel-shmup': ('auto', 16, 'chibi', 'tiles'),
    'lpc-tile-atlas': ('auto', 32, 'realista', 'grid'),
    'lpc-tile-atlas2': ('auto', 32, 'realista', 'grid'),
    'liberated-pixel-cup-lpc-base-assets-sprites-map-tiles': ('auto', 32, 'realista', 'grid'),
    'zelda-like-tilesets-and-sprites': ('auto', 16, 'chibi', 'grid'),
    'gothicvania-church-pack': ('auto', None, 'chibi', 'misto'),
    'gothicvania-town': ('auto', None, 'chibi', 'misto'),
    'gothicvania-cemetery-pack': ('auto', None, 'chibi', 'misto'),
    'warped-city': ('auto', None, 'chibi', 'misto'),
    'magic-cliffs-environment': ('auto', None, 'chibi', 'misto'),
    'industrial-parallax-background': ('cenario', None, 'chibi', 'cena'),
    'mountain-at-dusk-background': ('cenario', None, 'chibi', 'cena'),
    'space-background-3': ('cenario', None, 'chibi', 'cena'),
    'tiny-16-basic': ('auto', 16, 'chibi', 'grid'),
    'lpc-terrains': ('auto', 32, 'realista', 'grid'),
    'lpc-floors': ('auto', 32, 'realista', 'grid'),
    'lpc-walls': ('auto', 32, 'realista', 'grid'),
    'rpg-icons': ('prop', 32, 'chibi', 'grid'),
    'pokemon-inspired-16x16-tiles': ('auto', 16, 'chibi', 'grid'),
    '10-fantasy-rpg-enemies': ('npc_monstro', None, 'chibi', 'comps'),
    '24x32-characters-16x16-tiles': ('auto', 16, 'chibi', 'grid'),
    'buddha-statues-16x16': ('prop', 16, 'chibi', 'grid'),
    'pixel-farm-and-shack': ('auto', 16, 'chibi', 'grid'),
    'lpc-animated-water-and-waterfalls': ('tile', 32, 'realista', 'grid'),
    'splash-effect-32x32': ('efeito', 32, 'chibi', 'grid'),
    'tiny-battle': ('auto', 16, 'chibi', 'tiles'), 'tiny-ski': ('auto', 16, 'chibi', 'tiles'),
    'pixel-line-platformer': ('auto', 16, 'chibi', 'tiles'), 'monochrome-rpg': ('auto', 16, 'chibi', 'tiles'),
    'dungeon-crawl-32x32-tiles-supplemental': ('auto', 32, 'realista', 'tiles'),
    'lpc-submissions-merged': ('auto', 32, 'realista', 'grid'), 'lpc-castle': ('auto', 32, 'realista', 'grid'),
    'lpc-farming-tilesets-magic-animations-and-ui-elements': ('auto', 32, 'realista', 'grid'),
    'lpc-house-insides': ('auto', 32, 'realista', 'grid'), 'lpc-mountains': ('auto', 32, 'realista', 'grid'),
    'lpc-cavern-and-ruin-tiles': ('auto', 32, 'realista', 'grid'), 'lpc-interior-castle-tiles': ('auto', 32, 'realista', 'grid'),
    'lpc-adobe-building-set': ('auto', 32, 'realista', 'grid'), 'lpc-dungeon-elements': ('auto', 32, 'realista', 'grid'),
    'lpc-trees': ('prop', None, 'realista', 'comps'), 'lpc-city-outside': ('auto', 32, 'realista', 'grid'),
    'lpc-jungle': ('auto', 32, 'realista', 'grid'), 'lpc-wooden-furniture': ('prop', None, 'realista', 'comps'),
    'lpc-thatched-roof-cottage': ('auto', 32, 'realista', 'grid'),
    'cyberpunk-street-environment': ('auto', None, 'chibi', 'misto'), 'tiny-rpg-forest': ('auto', None, 'chibi', 'misto'),
    'country-side-platform-tiles': ('auto', None, 'chibi', 'misto'), 'space-ship-shooter-pixel-art-assets': ('auto', None, 'chibi', 'misto'),
    'pixel-explosion-12-frames': ('efeito', None, 'chibi', 'comps'), 'dungeon-tileset': ('auto', 16, 'chibi', 'grid'),
    'overworld-tiles-0': ('auto', 16, 'chibi', 'grid'), 'tiny-16-expanded-character-sprites': ('personagem', None, 'chibi', 'comps'),
    'pixel-art-forest': ('auto', None, 'chibi', 'misto'), '16x16-rpg-tileset': ('auto', 16, 'chibi', 'grid'),
    'rpg-town-pixel-art-assets': ('auto', None, 'chibi', 'misto'), 'hero-spritesheets-ars-notoria': ('personagem', None, 'chibi', 'comps'),
    'generic-platformer-tiles': ('auto', 16, 'chibi', 'grid'), 'rpg-tiles-cobble-stone-paths-town-objects': ('auto', 32, 'realista', 'grid'),
    '16x16-fantasy-tileset': ('auto', 16, 'chibi', 'grid'), 'outdoor-tiles-again': ('auto', 16, 'chibi', 'grid'),
    '32x32-fantasy-tileset': ('auto', 32, 'chibi', 'grid'), 'seasonal-platformer-tiles': ('auto', 16, 'chibi', 'grid'),
    # animais e criaturas (v3: animal + antropomórfico eram 8% do material novo)
    'lpc-wolf-animation': ('animal', None, 'realista', 'comps'), 'lpc-birds': ('animal', None, 'realista', 'comps'),
    'lpc-horses': ('animal', None, 'realista', 'comps'), 'lpc-cats-and-dogs': ('animal', None, 'realista', 'comps'),
    'lpc-style-farm-animals': ('animal', None, 'realista', 'comps'), 'farm-animals': ('animal', None, 'realista', 'comps'),
    'cats': ('animal', None, 'realista', 'comps'), 'lpc-snake': ('animal', None, 'realista', 'comps'),
    'lpc-spider': ('animal', None, 'realista', 'comps'), 'lpc-fish': ('animal', None, 'realista', 'comps'),
    'tiny-creatures': ('auto', 16, 'chibi', 'grid'), 'bat-sprite': ('animal', None, 'chibi', 'comps'),
    'lpc-monsters': ('npc_monstro', None, 'realista', 'comps'), 'lpc-imp': ('npc_monstro', None, 'realista', 'comps'),
    'lpc-golem': ('npc_monstro', None, 'realista', 'comps'), 'denzis-public-domain-art': ('auto', None, 'chibi', 'comps'),
}
# DawnLike: pasta Characters/<tipo>N.png
DAWN_ANIMAL = re.compile(r'characters/(avian|aquatic|cat|dog|pest|quadraped|rodent|reptile)\d', re.I)
DAWN_PESSOA = re.compile(r'characters/(player|humanoid)\d|commissions/', re.I)
DAWN_MONSTRO = re.compile(r'characters/(demon|elemental|undead|slime|plant|misc)\d', re.I)
OGA_LIC = {'CC0': 'CC0-1.0', 'CC-BY 3.0': 'CC-BY-3.0', 'CC-BY 4.0': 'CC-BY-4.0', 'CC-BY-SA 3.0': 'CC-BY-SA-3.0', 'CC-BY-SA 4.0': 'CC-BY-SA-4.0',
           'OGA-BY 3.0': 'OGA-BY-3.0', 'GPL 2.0': 'GPL-2.0', 'GPL 3.0': 'GPL-3.0'}
OGA_CHAR = re.compile(r'(?<![a-z])(char\w*|players?|heros?|heroes|npcs?|people|persons?|villagers?|knights?|warriors?|mages?|enem(y|ies)|monsters?|mobs?|creatures?|skeletons?|zombies?|ghosts?|slimes?|bats?|boss\w*)(?![a-z])', re.I)
OGA_UI = re.compile(r'(^|[/_ -])(ui|gui|hud|icon|icons|button|font|cursor|menu|interface|input)', re.I)
OGA_FX = re.compile(r'effect|fx|explosion|smoke|fire|spark|magic|splash|hit|particle|projectile|bullet|shot', re.I)
OGA_BG = re.compile(r'background|parallax|layer|sky|bg[-_]|backdrop|far|mid|near', re.I)
OGA_ANIMAL = re.compile(r'(?<![a-z])(dog|cat|bird|horse|cow|pig|chicken|sheep|wolf|bear|rat|fish|snake|spider|animal|crab|frog|deer|fox|rabbit|bunny|duck)s?(?![a-z])', re.I)

def _oga_cat(path, cell, default):
    if default != 'auto': return default
    low = path.lower()
    if DAWN_ANIMAL.search(low): return 'animal'
    if DAWN_PESSOA.search(low): return 'personagem'
    if DAWN_MONSTRO.search(low): return 'npc_monstro'
    if OGA_UI.search(low): return 'ui'
    if OGA_FX.search(low): return 'efeito'
    if OGA_ANIMAL.search(low): return 'animal'
    if OGA_CHAR.search(low): return 'npc_monstro' if re.search(r'enem|monster|mob|creature|skeleton|zombie|ghost|slime|bat|boss', low) else 'personagem'
    return 'tile' if cover(cell) > 0.98 else 'prop'

def _detect_cell(a, base):
    """Kenney 'packed' (sem margem) usa base; folhas com margem de 1 px usam base+1."""
    return base

def oga(raw, rng):
    root = os.path.join(raw, 'oga'); man = json.load(open(os.path.join(root, 'manifest.json')))
    for slug in sorted(OGA):
        info = man.get(slug)
        if not info or not info.get('aceito') or not os.path.isdir(os.path.join(root, slug)): continue
        default, cell, modo, mode = OGA[slug]
        lic = ';'.join(OGA_LIC.get(l, l) for l in info['licencas'])
        aut = (info.get('autor', '') + (' — ' + info['atribuicao'] if info.get('atribuicao') else ''))[:500]
        ver = ';'.join(f'{k}:{v[:12]}' for k, v in sorted(info.get('sha256', {}).items()))
        pngs = sorted(p for p in glob.glob(os.path.join(root, slug, '**', '*.*'), recursive=True) if p.lower().endswith(('.png', '.gif')))
        # prefere a pasta extraída do zip; se houver tiles individuais, ignora as folhas montadas (tilemap/tilesheet)
        pngs = [p for p in pngs if '__MACOSX' not in p and not re.search(r'preview|sample|example|screenshot|mockup|demo|thumb|cover|promo|license|tilemap\.png', p, re.I)]
        indiv = [p for p in pngs if re.search(r'tile_\d+\.png$', p, re.I) or re.search(r'/tiles?/', p, re.I)]
        if mode == 'tiles' and indiv: pngs = indiv
        if mode == 'grid1':   # Kenney: usa a folha 'packed' (sem margens) se existir; senão a folha com margem 1 px
            packed = [p for p in pngs if 'packed' in p.lower()]
            pngs = packed or pngs
        seen_files = set()
        for p in pngs:
            try:
                im = Image.open(p)
                if getattr(im, 'n_frames', 1) > 1: im.seek(0)
                a = np.array(im.convert('RGBA'))
            except Exception: continue
            if (a[..., 3] == 255).all():   # folhas antigas usam magenta (255,0,255) como cor-chave de transparência
                key = (a[..., 0] == 255) & (a[..., 1] == 0) & (a[..., 2] == 255)
                if key.mean() > 0.01: a[key] = 0
            hsh = hash(a.tobytes())
            if hsh in seen_files: continue
            seen_files.add(hsh)
            rel = os.path.relpath(p, os.path.join(root, slug))
            g = f'oga/{slug}'
            H, W = a.shape[:2]
            def emit(c, cat, tipo, sub=''):
                return dict(a=c, cat=cat, grupo=g + sub, lic=lic, aut=aut, url=info['url'], versao=ver, fonte='oga', modo=modo, tipo=tipo, extra=rel[:200])
            if mode == 'cena' or (mode == 'misto' and OGA_BG.search(rel) and cover(a) > 0.5) or (mode == 'misto' and W >= 160 and H >= 120 and cover(a) > 0.97):
                yield emit(a, 'cenario', 'cena', '/' + os.path.dirname(rel)); continue
            if mode == 'misto' or mode == 'comps' or cell is None:
                if max(H, W) <= 64:
                    yield emit(a, _oga_cat(rel, a, default), 'sprite', '/' + os.path.dirname(rel)); continue
                for c in comps(a, max_n=200):
                    yield emit(c, _oga_cat(rel, c, default), 'sprite', '/' + os.path.dirname(rel))
                continue
            if max(H, W) <= cell * 2 and mode in ('tiles',):
                cat = _oga_cat(rel, a, default)
                yield emit(a, cat, 'tile' if cover(a) > 0.98 else 'sprite', '/' + os.path.dirname(rel)); continue
            if H == cell and W == cell:
                cat = _oga_cat(rel, a, default); yield emit(a, cat, 'tile' if cover(a) > 0.98 else 'sprite', '/' + os.path.dirname(rel)); continue
            # folha: margem 1 px se as dimensões encaixam em (cell+1)
            bd = 1 if ((W + 1) % (cell + 1) == 0 and (H + 1) % (cell + 1) == 0 and (W % cell or H % cell)) else 0
            for (y, x), c in grid(a, cell, cell, border=bd):
                if cover(c) < 0.1: continue
                cat = _oga_cat(rel, c, default)
                yield emit(c, cat, 'tile' if cover(c) > 0.98 else 'sprite', f'/{rel}')

# ============================================================== Mais add-ons do Wesnoth (mesmo pipeline do v2: fontes_extra.wesnoth_addons_items)
WES_ADDONS_V3 = {  # pasta em raw_v3/wes_extra -> (repo, licença do repositório (GitHub), autoria, commit)
    'wes_the_great_steppe_era': ('ForestDragon-wesnoth/1The_Great_Steppe_Era', 'GPL-2.0-or-later', '1The_Great_Steppe_Era contributors (ForestDragon-wesnoth et al.)', '7c02f947a95cab0892bbba043ec0efcaddb737f6'),
    'wes_spartan': ('ForestDragon-wesnoth/Spartan', 'GPL-2.0-or-later', 'Spartan contributors (ForestDragon-wesnoth et al.)', '6fa19e0d6cb87d9c21c743cad11f19aaf8196f98'),
    'wes_rage': ('ForestDragon-wesnoth/1Rage', 'GPL-3.0', '1Rage contributors (ForestDragon-wesnoth et al.)', '05659b73066fce1ad310befd20d5a7900d2f566a'),
    'wes_new_era': ('fstltna/Wesnoth-New-Era', 'GPL-2.0-or-later', 'Wesnoth-New-Era contributors (fstltna et al.)', '217253626090653116e1587550ebb162b19cebff'),
    'wes_era_of_hermes': ('stefanbeeman/Era_of_Hermes', 'GPL-2.0-or-later', 'Era_of_Hermes contributors (stefanbeeman et al.)', 'd2cd9b24b91849e7e0d22959525279d8022be9a0'),
    'wes_cagematchera': ('mstgst/cagematchEra', 'GPL-2.0-or-later', 'cagematchEra contributors (mstgst et al.)', '65cb6256f25afa9df89e8c0721f241dcc7763fd8'),
    'wes_era_of_magic': ('inferno8/wesnoth-Era_of_Magic', 'GPL-2.0-or-later', 'wesnoth-Era_of_Magic contributors (inferno8 et al.)', '17a1310c50f092fb6eac636502dccc5576fc4b52'),
    'wes_a_song_of_fire': ('inky17/a-song-of-fire', 'GPL-2.0-or-later', 'a-song-of-fire contributors (inky17 et al.)', '8c2d1fa6128da9cba7fb6d373c467589fceb8ed6'),
    'wes_bad_moon_rising': ('doofus-01/wesnoth-Bad_Moon_Rising', 'GPL-2.0-or-later', 'wesnoth-Bad_Moon_Rising contributors (doofus-01 et al.)', '92dbd34d52aec7ceba9dbbdb27c261b2b7dd6df7'),
    'wes_danse_macabre': ('konecnyjakub/Danse_Macabre', 'GPL-2.0-or-later', 'Danse_Macabre contributors (konecnyjakub et al.)', '46110bb4adad86f5b1649bf90389bbecd19b2da0'),
    'wes_roboke': ('cooljeanius/Roboke', 'GPL-2.0-or-later', 'Roboke contributors (cooljeanius et al.)', '11e048741cdde2a097938b088c43e5a423d11557'),
    'wes_dawn_of_thunder': ('cooljeanius/dawn_of_thunder', 'GPL-2.0-or-later', 'dawn_of_thunder contributors (cooljeanius et al.)', 'cbdfe7c83fb4486ba75c925c7658da0c0651f2ab'),
    'wes_trinity': ('doofus-01/wesnoth-Trinity', 'GPL-2.0-or-later', 'wesnoth-Trinity contributors (doofus-01 et al.)', 'a0fb605ccabda69db8f0ac59599dfd616cfe2258'),
    'wes_undead_in_the_sewers': ('matsjoyce/Undead_in_the_Sewers', 'GPL-2.0-or-later', 'Undead_in_the_Sewers contributors (matsjoyce et al.)', 'eeafdfabd45e5b1c70bd046ee05b0e3176c34b2f'),
    'wes_chasing_the_light': ('mavpii/Chasing_the_Light', 'GPL-2.0-or-later', 'Chasing_the_Light contributors (mavpii et al.)', 'afbc409d7a3341d6fd43e0b75de9028ef3598271'),
    'wes_legend_of_wesmere_revise': ('knyghtmare/Legend_of_Wesmere_Revised', 'GPL-3.0', 'Legend_of_Wesmere_Revised contributors (knyghtmare et al.)', 'b4bbcc40a9dd74b7b254eb0b47395541b4f69ed1'),
    'wes_son_of_the_black_eye_eas': ('cooljeanius/Son_Of_The_Black_Eye_Easy_Edition', 'GPL-2.0-or-later', 'Son_Of_The_Black_Eye_Easy_Edition contributors (cooljeanius et al.)', '1bf935edf5574eb9575c53f9bd161e54a2017624'),
    'wes_greenwoods_tears': ('aloneTurtle/Greenwoods_Tears', 'GPL-2.0-or-later', 'Greenwoods_Tears contributors (aloneTurtle et al.)', 'f0cc3e8f3faeb8bed37d2b93d7e779a1e8f7be1c'),
    'wes_war_and_home': ('hopes-light/war_and_home', 'GPL-2.0-or-later', 'war_and_home contributors (hopes-light et al.)', '54187d4e9de0ed9ed6f711de874b142d705b8ebb'),
    'wes_struggle_for_freedom': ('knyghtmare/Struggle_For_Freedom', 'GPL-3.0', 'Struggle_For_Freedom contributors (knyghtmare et al.)', '77d66cfe8c24492cb40748a3d470209d3c4f8471'),
    'wes_electrifyre': ('knyghtmare/Electrifyre', 'GPL-3.0', 'Electrifyre contributors (knyghtmare et al.)', 'fa9276b65fe86a509255176de9e617ea34735c25'),
}

def wesnoth_addons_v3(raw, rng, raw_main):
    from pixely.dataset import fontes_extra as FX
    old = FX.WES_ADDONS; FX.WES_ADDONS = {k: v[:3] for k, v in WES_ADDONS_V3.items()}
    FX.FRAMES_POR_UNIDADE = 64; FX.FRAMES_FOCO = 64
    try:
        for c, cat, g, lic, auth, url, src, modo in FX.wesnoth_addons_items(os.path.join(raw, 'wes_extra'), rng, raw_main=raw_main):
            key = 'wes_' + g.split('/')[1]
            yield dict(a=c, cat=cat, grupo=g, lic=lic, aut=auth, url=url, versao=WES_ADDONS_V3.get(key, ('', '', '', ''))[3], fonte='wesnoth_addons',
                       modo=modo, tipo='sprite')
    finally:
        FX.WES_ADDONS = old
