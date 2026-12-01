#!/usr/bin/env python3
import os, sys, csv, json, hashlib, random, math, collections, re, gzip
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from pixely.dataset import build_dataset as B
from pixely.dataset.build_v3 import binar, pixel_estrito, key_hash, key_dh, semi_frac

# Layout do repositório: treino/pixely/dataset/build_v6.py; dados brutos em treino/raw*; datasets em datasets/vN
ROOT = Path(__file__).resolve().parents[2]          # treino/
REPO = ROOT.parent
TRAIN = Path.home() / 'Downloads' / 'pixel-art-training'
OUT = REPO / 'datasets' / 'v6'
V5 = REPO / 'datasets' / 'v5'
SEED = 20261201

CAMPOS = [
    'id', 'fonte', 'categoria', 'resolucao', 'h', 'w', 'n_cores', 'escala_original', 'grupo',
    'licenca', 'autoria', 'url', 'extra', 'modo', 'split', 'tipo', 'opaco', 'pixel_estrito',
    'versao', 'id_v2', 'detalhe', 'vista', 'sintetico', 'origem_sintetica', 'permissao',
]

LIC_OK = re.compile(
    r'^(CC0-1\.0|CC-BY-(SA-)?[234]\.0|OGA-BY-3\.0|(L|A)?GPL-[23]\.[01](-only|-or-later)?|'
    r'MIT|The Unlicense|Unlicense|0BSD|WTFPL|Apache-2\.0|BSD-[23]-Clause(-FreeBSD)?|'
    r'EUPL-1\.[12]|Zlib|ISC|MPL-2\.0|GPL-2\.0|GPL-3\.0|CC0)$'
)
LIC_SO_SERVIDOR = re.compile(r'add-ons\.wesnoth\.org')   # licença só "conforme o servidor de add-ons"

DIR_NORM = {
    'frente': 'frente', 'down': 'frente', 'south': 'frente', 's': 'frente',
    'costas': 'costas', 'up': 'costas', 'north': 'costas', 'n': 'costas',
    'esquerda': 'esquerda', 'left': 'esquerda', 'w': 'esquerda', 'west': 'esquerda',
    'direita': 'direita', 'right': 'direita', 'e': 'direita', 'east': 'direita',
    'se': 'frente_direita', 'sw': 'frente_esquerda', 'ne': 'costas_direita', 'nw': 'costas_esquerda',
    'frente_esquerda': 'frente_esquerda', 'frente_direita': 'frente_direita',
    'unica': 'unica',
}

VISTA_DE_DIR = {
    'frente': 'frente', 'costas': 'costas', 'esquerda': 'lado', 'direita': 'lado',
    'frente_esquerda': 'tres_quartos', 'frente_direita': 'tres_quartos',
    'costas_esquerda': 'tres_quartos', 'costas_direita': 'tres_quartos',
    'unica': '',
}

LPC_ROW_DIR = ['costas', 'esquerda', 'frente', 'direita']

SKIP_TOP = {
    'hedgewars', 'lix', 'openclonk', 'orx-tutorial', 'unknown-horizons',
    'solarus-free-resource-pack', 'solarus-sample-quest', 'mana-evol-media',
}
SKIP_FONTE = {'lpc_makrohn', 'trillium-gitlab', 'solarus-free-resource-pack', 'solarus-sample-quest'}


def detalhe_de(h, nc):
    if h >= 48 and nc >= 24:
        return 'alto'
    if h >= 32 and nc >= 16:
        return 'medio'
    return 'baixo'


def norm_dir(d):
    return DIR_NORM.get((d or '').lower().strip(), '')


def vista_de_dir(d):
    return VISTA_DE_DIR.get(norm_dir(d) or d, '')


def normaliza_licenca_parte(p):
    p = (p or '').strip()
    if not p:
        return ''
    p = p.replace('CC BY-SA', 'CC-BY-SA').replace('CC BY', 'CC-BY')
    p = p.replace('CC-BY-SA ', 'CC-BY-SA-').replace('CC-BY ', 'CC-BY-')
    p = p.replace('OGA-BY ', 'OGA-BY-').replace('GPL ', 'GPL-').replace('LGPL ', 'LGPL-')
    p = p.replace('AGPL ', 'AGPL-')
    if p == 'CC0':
        p = 'CC0-1.0'
    p = p.replace('+', '')
    p = p.replace(' ', '')
    return p


def licenca_ok(lic):
    if not lic:
        return False
    if isinstance(lic, list):
        parts = lic
    else:
        parts = re.split(r'[;,/]', str(lic))
    for p in parts:
        p = p.strip()
        if not p:
            continue
        if p == 'Other (Free/Open)' or ('Other' in p and 'Free' in p):
            return False
        if 'GPL-compatible' in p or LIC_SO_SERVIDOR.search(p):
            return False
        pl = normaliza_licenca_parte(p)
        if not LIC_OK.match(pl) and not LIC_OK.match(p):
            return False
    return True


def load_rgba(path):
    return binar(np.array(Image.open(path).convert('RGBA')))


def prepare(a):
    k = B.native_scale(a)
    if k > 1:
        a = a[::k, ::k]
    c = B.crop(a)
    if c is None:
        return None, k, 'vazio'
    H, W = c.shape[:2]
    if max(H, W) > 512:
        return None, k, 'grande'
    if H < 16 or W < 16:
        return None, k, 'minimo'
    if H <= 3:
        return None, k, 'fragmento'
    return c, k, None


DIRS_MAIN = ['costas', 'esquerda', 'frente', 'direita']


def parece_folha(c):
    H, W = c.shape[:2]
    if min(H, W) >= 32 and (W >= 3 * H or H >= 3 * W):
        return True
    if H >= 128 and W >= 2 * H:
        return True
    if W >= 128 and H >= 2 * W:
        return True
    return False


def _componentes(mask):
    H, W = mask.shape
    seen = np.zeros_like(mask, dtype=bool)
    sizes = []
    for y in range(H):
        for x in range(W):
            if not mask[y, x] or seen[y, x]:
                continue
            stack = [(y, x)]
            seen[y, x] = True
            n = 0
            while stack:
                cy, cx = stack.pop()
                n += 1
                for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < H and 0 <= nx < W and mask[ny, nx] and not seen[ny, nx]:
                        seen[ny, nx] = True
                        stack.append((ny, nx))
            sizes.append(n)
    return sizes


def parece_grade(c):
    H, W = c.shape[:2]
    if H < 64 or W < 64:
        return False
    step = 4 if max(H, W) >= 128 else 2
    mask = c[::step, ::step, 3] > 0
    if float(mask.mean()) < 0.02:
        return False
    sizes = _componentes(mask)
    if len(sizes) < 8:
        return False
    total = int(mask.sum())
    if total <= 0:
        return False
    sizes.sort(reverse=True)
    if sizes[0] > 0.25 * total:
        return False
    lim = max(8, total // 40)
    pequenos = sum(1 for s in sizes if s <= lim)
    return pequenos >= 8 and pequenos >= 0.7 * len(sizes)


def parece_texto(c):
    H, W = c.shape[:2]
    if H < 10 and W > 40:
        return True
    return False


def parece_mapa_preto(c):
    m = c[..., 3] > 0
    if not m.any():
        return True
    if m.mean() < 0.95:
        return False
    op = c[..., :3][m]
    return float((op.max(axis=1) < 20).mean()) > 0.6


def parse_wesnoth(path):
    name = Path(path).stem.lower()
    parts = name.split('-')
    dirset = {'n', 's', 'e', 'w', 'ne', 'nw', 'se', 'sw'}
    animset = {
        'attack', 'defend', 'idle', 'die', 'melee', 'ranged', 'recruit', 'level',
        'stand', 'slash', 'bow', 'cast', 'magic', 'flying',
    }
    idxs = [i for i, p in enumerate(parts) if p in dirset]
    if not idxs:
        return None
    i = idxs[0]
    d = norm_dir(parts[i])
    if not d:
        return None
    fr = '0'
    last = parts[-1]
    if re.fullmatch(r'\d+', last):
        fr = last
    else:
        m2 = re.match(r'(.*?)(\d+)$', last)
        if m2 and m2.group(1) and m2.group(1) not in dirset:
            fr = m2.group(2)
    leaf_parts = []
    anim = 'andar'
    for p in parts:
        if p in dirset:
            break
        if p in animset and leaf_parts:
            anim = p
            break
        leaf_parts.append(p)
    if anim == 'andar':
        for a in animset:
            if a in name:
                anim = a
                break
    unit_leaf = '-'.join(leaf_parts) or parts[0]
    if '/units/' in path:
        rel_parts = Path(path.split('/units/')[-1]).parts
        if len(rel_parts) >= 3:
            unit = '/'.join(rel_parts[:-1])
        else:
            unit = f'{rel_parts[0]}/{unit_leaf}'
    else:
        unit = unit_leaf
    return unit, anim, d, fr


def slice_lpc_sheet(a):
    H, W = a.shape[:2]
    cell = 64
    if H % cell and W % cell:
        for c in (48, 32, 96, 128):
            if H % c == 0 and W % c == 0:
                cell = c
                break
        else:
            return []
    if H % cell or W % cell:
        return []
    rows, cols = H // cell, W // cell
    if rows * cols < 2:
        return []
    out = []
    for r in range(rows):
        d = LPC_ROW_DIR[r] if rows == 4 and r < 4 else (LPC_ROW_DIR[r % 4] if rows >= 4 else 'unica')
        if rows == 1:
            d = 'unica'
        for c in range(cols):
            tile = a[r * cell:(r + 1) * cell, c * cell:(c + 1) * cell]
            if (tile[..., 3] > 0).sum() < 16:
                continue
            out.append((d, c, tile))
    return out


class Builder:
    def __init__(self):
        self.rows = []
        self.seen_h = {}
        self.seen_dh = {}
        self.stats = collections.Counter()
        self.img_dir = OUT / 'images'
        self.img_dir.mkdir(parents=True, exist_ok=True)
        (OUT / 'amostras').mkdir(parents=True, exist_ok=True)

    def seed_hash(self, c, grupo):
        kh = key_hash(c)
        dh = key_dh(c)
        self.seen_h.setdefault(kh, grupo)
        self.seen_dh.setdefault(dh, grupo)

    def _add_array(self, c, meta, escala):
        H, W = c.shape[:2]
        nc = B.n_colors(c)
        det = detalhe_de(H, nc)
        if det == 'baixo':
            self.stats['rej_baixo'] += 1
            return False
        if parece_texto(c):
            self.stats['rej_texto'] += 1
            return False
        if meta.get('reject_folha') and parece_folha(c):
            self.stats['rej_folha'] += 1
            return False
        if meta.get('reject_folha') and not meta.get('from_v5') and parece_grade(c):
            self.stats['rej_grade'] += 1
            return False
        if not meta.get('from_v5') and parece_mapa_preto(c):
            self.stats['rej_mapa_preto'] += 1
            return False
        semi = semi_frac(c)
        tipo = meta.get('tipo') or 'sprite'
        pe = pixel_estrito(c, semi, tipo)
        if not pe and not meta.get('from_v5'):
            self.stats['rej_pixel'] += 1
            return False
        kh = key_hash(c)
        if kh in self.seen_h:
            self.stats['dup_exata'] += 1
            return False
        dh = key_dh(c)
        g = meta['grupo']
        if dh in self.seen_dh and self.seen_dh[dh] != g:
            self.stats['dup_dhash'] += 1
            return False
        self.seen_h[kh] = g
        self.seen_dh[dh] = g
        iid = f'{len(self.rows):06d}'
        Image.fromarray(c).save(self.img_dir / f'{iid}.png')
        vista = meta.get('vista') or ''
        if not vista:
            parts = dict(x.split('=', 1) for x in (meta.get('extra') or '').split(';') if '=' in x)
            vista = vista_de_dir(parts.get('dir', ''))
        row = {
            'id': iid,
            'fonte': meta['fonte'],
            'categoria': meta.get('categoria') or 'personagem',
            'resolucao': B.res_class(H),
            'h': str(H), 'w': str(W), 'n_cores': str(nc),
            'escala_original': str(escala),
            'grupo': g,
            'licenca': meta.get('licenca') or '',
            'autoria': meta.get('autoria') or '',
            'url': meta.get('url') or '',
            'extra': meta.get('extra') or '',
            'modo': meta.get('modo') or 'chibi',
            'split': '',
            'tipo': tipo,
            'opaco': str(int((c[..., 3] > 0).mean() > 0.98)),
            'pixel_estrito': str(pe),
            'versao': meta.get('versao') or 'v6',
            'id_v2': meta.get('id_v2') or '',
            'detalhe': det,
            'vista': vista,
            'sintetico': '0',
            'origem_sintetica': '',
            'permissao': meta.get('permissao') or 'licenca',
        }
        self.rows.append(row)
        self.stats['ok'] += 1
        self.stats[f'detalhe_{det}'] += 1
        return True

    def add_path(self, path, meta):
        try:
            a = load_rgba(path)
        except Exception:
            self.stats['erro_leitura'] += 1
            return False
        c, k, err = prepare(a)
        if err:
            self.stats[f'rej_{err}'] += 1
            return False
        return self._add_array(c, meta, k)

    def add_v5_hardlink(self, src, meta, h, w, nc, escala):
        iid = f'{len(self.rows):06d}'
        dst = self.img_dir / f'{iid}.png'
        try:
            os.link(src, dst)
        except OSError:
            Image.open(src).save(dst)
        try:
            a = load_rgba(dst)
        except Exception:
            dst.unlink(missing_ok=True)
            self.stats['erro_leitura'] += 1
            return False
        kh = key_hash(a)
        if kh in self.seen_h:
            dst.unlink(missing_ok=True)
            self.stats['dup_exata'] += 1
            return False
        dh = key_dh(a)
        g = meta['grupo']
        if dh in self.seen_dh and self.seen_dh[dh] != g:
            dst.unlink(missing_ok=True)
            self.stats['dup_dhash'] += 1
            return False
        self.seen_h[kh] = g
        self.seen_dh[dh] = g
        det = detalhe_de(int(h), int(nc))
        vista = meta.get('vista') or ''
        if not vista:
            parts = dict(x.split('=', 1) for x in (meta.get('extra') or '').split(';') if '=' in x)
            vista = vista_de_dir(parts.get('dir', ''))
        row = {
            'id': iid,
            'fonte': meta['fonte'],
            'categoria': meta['categoria'],
            'resolucao': meta.get('resolucao') or B.res_class(int(h)),
            'h': str(h), 'w': str(w), 'n_cores': str(nc),
            'escala_original': str(escala),
            'grupo': g,
            'licenca': meta.get('licenca') or '',
            'autoria': meta.get('autoria') or '',
            'url': meta.get('url') or '',
            'extra': meta.get('extra') or '',
            'modo': meta.get('modo') or '',
            'split': '',
            'tipo': meta.get('tipo') or 'sprite',
            'opaco': meta.get('opaco') or '0',
            'pixel_estrito': meta.get('pixel_estrito') or '1',
            'versao': 'v6',
            'id_v2': meta.get('id_v2') or '',
            'detalhe': det,
            'vista': vista,
            'sintetico': '0',
            'origem_sintetica': '',
            'permissao': 'licenca',
        }
        self.rows.append(row)
        self.stats['ok'] += 1
        self.stats['from_v5'] += 1
        self.stats[f'detalhe_{det}'] += 1
        return True


def seed_v5_hashes(b):
    n = 0
    with open(V5 / 'metadata.csv', newline='') as f:
        for row in csv.DictReader(f):
            src = V5 / 'images' / f"{row['id']}.png"
            if not src.exists():
                continue
            h, nc = int(row['h']), int(float(row['n_cores']))
            det = detalhe_de(h, nc)
            if det != 'baixo':
                continue
            try:
                a = load_rgba(src)
            except Exception:
                continue
            b.seed_hash(a, row['grupo'])
            n += 1
            if n % 20000 == 0:
                print(f'  seed baixo {n}…', flush=True)
    print(f'seed v5 baixo {n}', flush=True)


def ingest_v5(b):
    n = 0
    with open(V5 / 'metadata.csv', newline='') as f:
        for row in csv.DictReader(f):
            h, nc = int(row['h']), int(float(row['n_cores']))
            det = detalhe_de(h, nc)
            if det == 'baixo':
                continue
            if row['categoria'] in ('ui', 'efeito') and det != 'alto':
                continue
            if not licenca_ok(row.get('licenca')):
                b.stats['rej_lic'] += 1
                continue
            src = V5 / 'images' / f"{row['id']}.png"
            if not src.exists():
                b.stats['v5_sem_img'] += 1
                continue
            meta = {
                'fonte': row['fonte'], 'categoria': row['categoria'], 'grupo': row['grupo'],
                'licenca': row['licenca'], 'autoria': row['autoria'], 'url': row['url'],
                'extra': row['extra'], 'modo': row['modo'], 'tipo': row['tipo'],
                'opaco': row['opaco'], 'pixel_estrito': row['pixel_estrito'],
                'id_v2': row.get('id_v2') or '', 'resolucao': row['resolucao'],
                'from_v5': True,
            }
            if b.add_v5_hardlink(src, meta, h, int(row['w']), nc, row['escala_original']):
                n += 1
            if n and n % 10000 == 0:
                print(f'  v5 {n}…', flush=True)
    print(f'v5 importados {n}', flush=True)


def meta_base(o, fonte, path, grupo, extra, cat='personagem', tipo='sprite'):
    lic = o.get('licenca')
    if isinstance(lic, list):
        lic = ';'.join(lic)
    aut = o.get('autoria') or ''
    if not aut and 'commons' in fonte:
        aut = 'Battle for Wesnoth artists' if 'Wesnoth' in (o.get('titulo') or o.get('url') or '') else (o.get('titulo') or 'Wikimedia Commons')
    return {
        'fonte': fonte if str(fonte).startswith('v6_') else f'v6_{fonte}',
        'categoria': cat,
        'grupo': grupo if str(grupo).startswith('v6/') else f'v6/{grupo}',
        'licenca': lic or '',
        'autoria': aut,
        'url': o.get('url') or '',
        'extra': extra,
        'modo': 'chibi',
        'tipo': tipo,
        'reject_folha': True,
        'vista': vista_de_dir(dict(x.split('=', 1) for x in extra.split(';') if '=' in x).get('dir', '')),
        'permissao': 'licenca',
    }


def ingest_w05(b):
    man = TRAIN / 'w05' / 'manifest.jsonl'
    n = 0
    with man.open() as f:
        for line in f:
            o = json.loads(line)
            fonte = o.get('fonte') or ''
            if fonte in SKIP_FONTE or fonte == 'lpc_makrohn':
                continue
            if not licenca_ok(o.get('licenca')):
                b.stats['rej_lic'] += 1
                continue
            full = TRAIN / 'w05' / o['path']
            if not full.exists():
                continue
            extra = f"anim={o.get('anim','andar')};dir={norm_dir(o.get('dir')) or o.get('dir')};quadro={o.get('quadro',0)};folha={o.get('folha') or Path(o['path']).name}"
            g = o.get('grupo') or f"{fonte}/{Path(o['path']).stem}"
            meta = meta_base(o, fonte, o['path'], g, extra)
            if b.add_path(full, meta):
                n += 1
            if n and n % 2000 == 0:
                print(f'  w05 {n}…', flush=True)
    print(f'w05 {n}', flush=True)


def ingest_w04(b):
    man = TRAIN / 'w04' / 'manifest.jsonl'
    n = 0
    funnel = collections.Counter()
    with man.open() as f:
        for line in f:
            o = json.loads(line)
            funnel['manifest'] += 1
            if o.get('bloco_candidato') != 'A':
                funnel['skip_nao_A'] += 1
                continue
            funnel['bloco_A'] += 1
            if not licenca_ok(o.get('licenca')):
                b.stats['rej_lic'] += 1
                funnel['rej_lic'] += 1
                continue
            parsed = parse_wesnoth(o['path'])
            if not parsed:
                b.stats['rej_wes_nodir'] += 1
                funnel['rej_wes_nodir'] += 1
                continue
            unit, anim, d, fr = parsed
            if not d or d not in (
                'frente', 'costas', 'esquerda', 'direita',
                'frente_esquerda', 'frente_direita', 'costas_esquerda', 'costas_direita',
            ):
                funnel['rej_dir'] += 1
                continue
            funnel['parse_ok'] += 1
            full = TRAIN / 'w04' / o['path']
            if not full.exists():
                funnel['sem_arquivo'] += 1
                continue
            folha = unit.replace('/', '_')
            extra = f'anim={anim};dir={d};quadro={fr};folha={folha}'
            g = f'wesnoth/{unit}'
            fonte = o.get('fonte') or 'wesnoth_core'
            meta = meta_base(o, fonte, o['path'], g, extra)
            before = b.stats['ok']
            if b.add_path(full, meta):
                n += 1
                funnel['ok'] += 1
            else:
                funnel['rej_add'] += 1
            if n and n % 2000 == 0:
                print(f'  w04 {n}…', flush=True)
    print(f'w04 {n} funnel={dict(funnel)}', flush=True)


def _eliza_list(pattern):
    return sorted(p for p in (TRAIN / 'w02' / 'eliza_lpc').glob(pattern) if p.is_file())


def _eliza_pick_layer(paths, rng):
    if not paths:
        return None
    return rng.choice(paths)


def _compose_sheet(paths):
    sheet = None
    for p in paths:
        im = Image.open(p).convert('RGBA')
        if sheet is None:
            sheet = Image.new('RGBA', im.size, (0, 0, 0, 0))
        if im.size != sheet.size:
            return None
        sheet.alpha_composite(im)
    return None if sheet is None else np.array(sheet)


def _parse_artists_credits(path):
    names = []
    try:
        text = Path(path).read_text(encoding='utf-8', errors='ignore')
    except Exception:
        return names
    has_artist = False
    for line in text.splitlines():
        m = re.search(r'ARTIST\(S\):\s*(.+)$', line.strip(), re.I)
        if m:
            has_artist = True
            for part in re.split(r',|;', m.group(1)):
                n = part.strip()
                if n:
                    names.append(n)
    if has_artist:
        return names
    for line in text.splitlines():
        m = re.match(r'^\t([A-Za-z][^:]{2,80})$', line)
        if not m:
            continue
        n = m.group(1).strip()
        low = n.lower()
        if any(x in low for x in ('http', 'patreon', 'twitter', 'twitch', 'itch.io', 'animation', 'original', 'edited', 'source', 'license')):
            continue
        names.append(n)
    return names


def _eliza_autoria(layers):
    authors = []
    seen = set()
    for p in layers:
        for parent in [p.parent, *p.parents]:
            cred = parent / 'Credits.txt'
            if not cred.exists():
                continue
            for n in _parse_artists_credits(cred):
                if n not in seen:
                    seen.add(n)
                    authors.append(n)
            break
    root_cred = TRAIN / 'w02' / 'eliza_lpc' / 'Credits.txt'
    if root_cred.exists():
        for n in _parse_artists_credits(root_cred):
            if n not in seen:
                seen.add(n)
                authors.append(n)
    if not authors:
        authors = [
            'Eliza Wyatt (DeathsDarling)', 'Lanea Zimmerman (Sharm)',
            'Stephen Challener (Redshrike)', 'Johannes Sjölund (Wulax)',
            'BlueCarrot16', 'BenCreating', 'Durrani', 'YuriNikolai',
            'Craftpix.net 2D Game Assets',
        ]
    return '; '.join(authors)


def ingest_w02_eliza_compose(b, n_chars=900):
    root = TRAIN / 'w02' / 'eliza_lpc' / 'Characters'
    if not root.exists():
        print('w02 eliza compose skip: sem Characters', flush=True)
        return
    rng = random.Random(SEED + 17)
    bodies = {
        'feminine': _eliza_list('Characters/Body/Body 01 - Feminine, Thin/*/Walk.png'),
        'masculine': _eliza_list('Characters/Body/Body 02 - Masculine, Thin/*/Walk.png'),
    }
    bodies['feminine'] = [p for p in bodies['feminine'] if '_Alternate' not in str(p) and '_ Behind' not in str(p)]
    bodies['masculine'] = [p for p in bodies['masculine'] if '_Alternate' not in str(p) and '_ Behind' not in str(p)]
    heads = {
        'feminine': [p for p in _eliza_list('Characters/Head/Head 01 - Feminine/*/Walk.png') if 'Overlay' not in str(p)],
        'masculine': [p for p in _eliza_list('Characters/Head/Head 02 - Masculine/*/Walk.png') if 'Overlay' not in str(p)],
        'elderly': [p for p in _eliza_list('Characters/Head/Head 03 - Elderly/*/Walk.png') if 'Overlay' not in str(p)],
    }
    hairs = [
        p for p in (root / 'Hair').rglob('Walk.png')
        if p.is_file() and 'Eyebrows' not in p.parts and 'Facial Hair' not in p.parts
    ]
    n = 0
    chars = 0
    tent = 0
    url = 'https://github.com/ElizaWy/LPC/tree/386731c5'
    while chars < n_chars and tent < n_chars * 8:
        tent += 1
        sexo = rng.choice(['feminine', 'masculine'])
        body = _eliza_pick_layer(bodies[sexo], rng)
        if body is None:
            continue
        skin = body.parent.name
        head_pool = heads[sexo] + (heads['elderly'] if rng.random() < 0.15 else [])
        head_pool = [p for p in head_pool if p.parent.name == skin] or head_pool
        head = _eliza_pick_layer(head_pool, rng)
        cloth_root = root / 'Clothing' / ('Feminine, Thin' if sexo == 'feminine' else 'Masculine, Thin')
        torso = list(cloth_root.glob('Torso/**/Walk.png')) + list(cloth_root.glob('Torso 2/**/Walk.png'))
        legs = list(cloth_root.glob('Legs/**/Walk.png'))
        feet = list(cloth_root.glob('Feet/**/Walk.png'))
        torso = [p for p in torso if p.parent.name not in ('Walk.png',) and '_ Behind' not in str(p)]
        layers = [body]
        if head:
            layers.append(head)
        for pool in (torso, legs, feet):
            if pool and rng.random() < 0.9:
                layers.append(rng.choice(pool))
        if hairs and rng.random() < 0.85:
            layers.append(rng.choice(hairs))
        anims = ['Walk']
        if rng.random() < 0.5:
            anims.append('Run')
        ok_char = False
        pid = f'{chars:04d}_{sexo}_{skin}_{rng.randrange(1<<20):05x}'
        autoria = _eliza_autoria(layers)
        for anim_name in anims:
            paths = []
            for layer in layers:
                cand = layer.parent / f'{anim_name}.png'
                if not cand.exists():
                    paths = []
                    break
                paths.append(cand)
            if not paths:
                continue
            sheet = _compose_sheet(paths)
            if sheet is None or sheet.shape[0] < 4 * 64 or sheet.shape[1] < 2 * 64:
                continue
            if sheet.shape[0] % 64 or sheet.shape[1] % 64:
                continue
            rows_n, cols_n = sheet.shape[0] // 64, sheet.shape[1] // 64
            if rows_n < 4:
                continue
            g = f'eliza_compose/{pid}'
            folha = f'{pid}_{anim_name.replace(" ", "_")}.png'
            anim = re.sub(r'[^a-z0-9]+', '_', anim_name.lower()).strip('_')
            for ri in range(4):
                d = LPC_ROW_DIR[ri]
                for qi in range(cols_n):
                    tile = sheet[ri * 64:(ri + 1) * 64, qi * 64:(qi + 1) * 64]
                    if (tile[..., 3] > 0).sum() < 40:
                        continue
                    c = B.crop(tile)
                    if c is None:
                        continue
                    extra = f'anim={anim};dir={d};quadro={qi};folha={folha}'
                    meta = {
                        'fonte': 'v6_eliza_compose',
                        'categoria': 'personagem',
                        'grupo': g,
                        'licenca': 'OGA-BY-3.0',
                        'autoria': autoria,
                        'url': url,
                        'extra': extra,
                        'modo': 'chibi',
                        'tipo': 'sprite',
                        'reject_folha': False,
                        'vista': vista_de_dir(d),
                        'permissao': 'licenca',
                    }
                    if b._add_array(c, meta, 1):
                        n += 1
                        ok_char = True
        if ok_char:
            chars += 1
            if chars % 100 == 0:
                print(f'  eliza compose chars {chars} frames {n}…', flush=True)
    print(f'w02 eliza compose chars {chars} frames {n}', flush=True)


def ingest_w02_universal_compose(b, n_chars=600):
    raw = ROOT / 'raw_v3' / 'lpc'
    base = raw / 'spritesheets'
    credits_path = raw / 'CREDITS.csv'
    if not (base / 'body' / 'bodies' / 'male' / 'slash.png').exists():
        alt = TRAIN / 'w02' / 'universal_lpc'
        if (alt / 'spritesheets' / 'body' / 'bodies' / 'male' / 'slash.png').exists():
            base = alt / 'spritesheets'
            credits_path = alt / 'CREDITS.csv'
    if not base.exists() or not credits_path.exists():
        print('w02 universal compose skip', flush=True)
        return
    credits = {}
    with open(credits_path, newline='') as fh:
        for row in csv.DictReader(fh):
            fn = (row.get('filename') or '').strip()
            if fn:
                credits[fn] = ((row.get('authors') or '').strip(), (row.get('licenses') or '').strip())
    from pixely.gerador import pares_lpc as PL
    rng = random.Random(SEED + 99)
    n = 0
    chars = 0
    tent = 0
    while chars < n_chars and tent < n_chars * 5:
        tent += 1
        animal = rng.random() < 0.45
        r = PL.personagem(str(base), rng, animal, credits)
        if r is None:
            continue
        fol, nf, anim, cred = r
        pid = f'{chars:04d}_{anim}_{"animal" if animal else "human"}_{rng.randrange(1<<20):05x}'
        g = f'lpc_compose/{pid}'
        folha = f'{pid}.png'
        lic = ';'.join(cred['licencas']) or 'OGA-BY-3.0'
        if not licenca_ok(lic):
            continue
        aut = ', '.join(cred['autoria']) or 'Universal LPC contributors'
        for di, d in enumerate(DIRS_MAIN):
            for qi in range(nf):
                tile = fol[di, qi]
                if (tile[..., 3] > 0).sum() < 40:
                    continue
                c = B.crop(tile)
                if c is None:
                    continue
                extra = f'anim={anim};dir={d};quadro={qi};folha={folha}'
                meta = {
                    'fonte': 'v6_lpc_compose',
                    'categoria': 'personagem' if not animal else 'antropomorfico',
                    'grupo': g,
                    'licenca': lic,
                    'autoria': aut,
                    'url': 'https://github.com/LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator',
                    'extra': extra,
                    'modo': 'chibi',
                    'tipo': 'sprite',
                    'reject_folha': False,
                    'vista': vista_de_dir(d),
                    'permissao': 'licenca',
                }
                if b._add_array(c, meta, 1):
                    n += 1
        chars += 1
        if chars % 100 == 0:
            print(f'  lpc compose chars {chars} frames {n}…', flush=True)
    print(f'w02 universal compose chars {chars} frames {n}', flush=True)


def ingest_w02_universal(b):
    man = TRAIN / 'w02' / 'manifest.jsonl'
    n = 0
    with man.open() as f:
        for line in f:
            o = json.loads(line)
            if o.get('motivo_exclusao'):
                continue
            if o.get('fonte') not in ('universal_lpc', 'liberated_pixel_cup'):
                continue
            if not licenca_ok(o.get('licenca')):
                continue
            full = TRAIN / 'w02' / o['path']
            if not full.exists():
                continue
            try:
                a = load_rgba(full)
            except Exception:
                continue
            k = B.native_scale(a)
            if k > 1:
                a = a[::k, ::k]
            tiles = slice_lpc_sheet(a)
            if len(tiles) < 2:
                continue
            stem = Path(o['path']).stem
            g = f"{o.get('fonte')}/{'/'.join(Path(o['path']).parts[1:3])}/{stem}"
            folha = Path(o['path']).name
            anim = re.sub(r'[^a-z0-9]+', '_', stem.lower()).strip('_') or 'andar'
            for d, fr, tile in tiles:
                c = B.crop(tile)
                if c is None:
                    continue
                extra = f'anim={anim};dir={d};quadro={fr};folha={folha}'
                meta = meta_base(o, o.get('fonte'), o['path'], g, extra)
                meta['reject_folha'] = False
                if b._add_array(c, meta, k):
                    n += 1
            if n and n % 5000 == 0:
                print(f'  univ {n}…', flush=True)
    print(f'w02 universal/lpc frames {n}', flush=True)


def ingest_w06_mana(b):
    man = TRAIN / 'w06' / 'manifest.jsonl'
    n = 0
    with man.open() as f:
        for line in f:
            o = json.loads(line)
            if o.get('motivo_exclusao'):
                continue
            top = o['path'].split('/')[0]
            if top in SKIP_TOP or not top.startswith('mana'):
                continue
            if not licenca_ok(o.get('licenca')):
                b.stats['rej_lic'] += 1
                continue
            h, w = o.get('h') or 0, o.get('w') or 0
            try:
                h, w = int(h), int(w)
            except Exception:
                continue
            if h < 32 or w < 16:
                continue
            if w >= 4 * h:
                b.stats['rej_folha'] += 1
                continue
            full = TRAIN / 'w06' / o['path']
            if not full.exists():
                continue
            g = f"{top}/{Path(o['path']).stem}"
            extra = ''
            meta = meta_base(o, top, o['path'], g, extra)
            if b.add_path(full, meta):
                n += 1
            if n and n % 2000 == 0:
                print(f'  w06 {n}…', flush=True)
    print(f'w06 mana {n}', flush=True)


def ingest_w01(b):
    man = TRAIN / 'w01' / 'manifest.jsonl'
    n = 0
    with man.open() as f:
        for line in f:
            o = json.loads(line)
            if o.get('motivo_exclusao'):
                continue
            fonte = o.get('fonte') or ''
            if fonte in SKIP_FONTE:
                continue
            if not licenca_ok(o.get('licenca')):
                continue
            full = TRAIN / 'w01' / o['path']
            if not full.exists():
                continue
            h = int(o.get('h') or 0)
            w = int(o.get('w') or 0)
            if h < 32 or (w >= 4 * h and h >= 32):
                b.stats['rej_folha'] += 1
                continue
            g = f"{fonte}/{Path(o['path']).stem}"
            meta = meta_base(o, fonte, o['path'], g, '')
            if b.add_path(full, meta):
                n += 1
    print(f'w01 {n}', flush=True)


def ingest_w07(b):
    man = TRAIN / 'w07' / 'manifest.jsonl'
    n = 0
    with man.open() as f:
        for line in f:
            o = json.loads(line)
            if o.get('motivo_exclusao'):
                continue
            if not licenca_ok(o.get('licenca')):
                continue
            full = TRAIN / 'w07' / o['path']
            if not full.exists():
                continue
            if int(o.get('h') or 0) < 24:
                continue
            g = f"commons/{Path(o['path']).stem}"
            meta = meta_base(o, 'commons', o['path'], g, '')
            if b.add_path(full, meta):
                n += 1
    print(f'w07 {n}', flush=True)


def split_rows(rows):
    rng = random.Random(SEED)
    by_g = collections.defaultdict(list)
    for r in rows:
        by_g[r['grupo']].append(r)
    groups = list(by_g.keys())
    rng.shuffle(groups)
    n = len(groups)
    n_tr = int(n * 0.90)
    n_va = int(n * 0.05)
    assign = {}
    for i, g in enumerate(groups):
        if i < n_tr:
            assign[g] = 'treino'
        elif i < n_tr + n_va:
            assign[g] = 'validacao'
        else:
            assign[g] = 'teste'
    for r in rows:
        r['split'] = assign[r['grupo']]
    return collections.Counter(r['split'] for r in rows)


def write_metadata(rows):
    with open(OUT / 'metadata.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in CAMPOS})
    with open(OUT / 'metadata.csv', 'rb') as fin, gzip.open(OUT / 'metadata.csv.gz', 'wb') as fout:
        fout.write(fin.read())


COMPOSE_SEM_META = {'v6_eliza_compose', 'v6_lpc_compose'}


def summary(rows, stats):
    blocos = collections.Counter()
    por_fonte = collections.Counter()
    vista_c = collections.Counter()
    pers = collections.defaultdict(dict)
    fonte_chave = {}
    frames_a = 0
    for r in rows:
        por_fonte[r['fonte']] += 1
        vista_c[r['vista'] or '(vazia)'] += 1
        if r['categoria'] in ('cenario',) or r['tipo'] == 'cena':
            if r['detalhe'] in ('alto', 'medio'):
                blocos['C'] += 1
        elif r['categoria'] == 'prop':
            if r['detalhe'] in ('alto', 'medio'):
                blocos['D'] += 1
        elif r['categoria'] in ('personagem', 'antropomorfico', 'npc_monstro', 'animal', 'retrato'):
            if r['detalhe'] in ('alto', 'medio'):
                blocos['B'] += 1
        extra = r.get('extra') or ''
        if 'dir=' not in extra or int(r['h']) < 48:
            continue
        parts = dict(x.split('=', 1) for x in extra.split(';') if '=' in x)
        d = parts.get('dir')
        if d == 'unica':
            d = 'frente'
        if d not in DIRS_MAIN:
            continue
        try:
            q = int(parts.get('quadro', 0))
        except Exception:
            q = 0
        chave = (r['grupo'], parts.get('anim', ''), parts.get('folha', ''))
        pers[chave][(DIRS_MAIN.index(d), q)] = r['id']
        fonte_chave[chave] = r['fonte']
        frames_a += 1
    grupos_a = 0
    colunas_a = 0
    meta_a = 0
    meta_colunas = 0
    for chave, cel in pers.items():
        by_q = collections.defaultdict(set)
        for (di, q) in cel:
            by_q[q].add(di)
        cols = sum(1 for ds in by_q.values() if len(ds) >= 2)
        if not cols:
            continue
        grupos_a += 1
        colunas_a += cols
        if fonte_chave.get(chave) not in COMPOSE_SEM_META:
            meta_a += 1
            meta_colunas += cols
    out = {
        'itens': len(rows),
        'grupos': len({r['grupo'] for r in rows}),
        'splits': dict(collections.Counter(r['split'] for r in rows)),
        'detalhe': dict(collections.Counter(r['detalhe'] for r in rows)),
        'sintetico': 0,
        'fracao_sintetica': 0.0,
        'bloco_A_criterio': 'pares_v5: coluna com 2+ dirs (costas/esquerda/frente/direita), h>=48 por quadro',
        'bloco_A_frames_h48': frames_a,
        'bloco_A_chaves_h48': len(pers),
        'bloco_A_personagens_2plus_dirs': grupos_a,
        'bloco_A_colunas_2plus_dirs': colunas_a,
        'bloco_A_meta_sem_compose_lpc': meta_a,
        'bloco_A_meta_colunas_sem_compose_lpc': meta_colunas,
        'bloco_A_meta_nota': 'v6_eliza_compose e v6_lpc_compose ficam no dataset mas nao contam para a meta 1500',
        'bloco_B': blocos['B'],
        'bloco_C': blocos['C'],
        'bloco_D': blocos['D'],
        'vista': dict(vista_c),
        'por_fonte_top': por_fonte.most_common(30),
        'stats_build': dict(stats),
    }
    (OUT / 'summary.json').write_text(json.dumps(out, indent=2, ensure_ascii=False))
    return out


def painel_amostras(rows, n=200):
    alto = [r for r in rows if r['detalhe'] == 'alto']
    rng = random.Random(SEED)
    rng.shuffle(alto)
    sel = sorted(alto[:n], key=lambda r: (r['fonte'], r['grupo']))
    cols, cell = 16, 64
    rws = math.ceil(len(sel) / cols) or 1
    img = Image.new('RGB', (cols * (cell + 2), rws * (cell + 6) + 24), (32, 32, 32))
    d = ImageDraw.Draw(img)
    d.text((4, 4), f'detalhe=alto amostra {len(sel)} (sem sintetico)', fill=(255, 255, 255))
    for i, row in enumerate(sel):
        a = np.array(Image.open(OUT / 'images' / f"{row['id']}.png").convert('RGBA'))
        H, W = a.shape[:2]
        m = max(H, W)
        if m > cell:
            kk = math.ceil(m / cell)
            a = a[::kk, ::kk]
        else:
            kk = max(1, cell // max(m, 1))
            a = np.repeat(np.repeat(a, kk, 0), kk, 1)
        H, W = a.shape[:2]
        bg = np.indices((cell, cell)).sum(0) // 8 % 2
        out = np.where(bg[..., None], 200, 170).astype(np.uint8).repeat(3, 2)
        y0, x0 = (cell - H) // 2, (cell - W) // 2
        sub = out[y0:y0 + H, x0:x0 + W]
        msk = a[..., 3:4] > 0
        out[y0:y0 + H, x0:x0 + W] = np.where(msk, a[..., :3], sub)
        X, Y = (i % cols) * (cell + 2), 22 + (i // cols) * (cell + 6)
        img.paste(Image.fromarray(out), (X, Y))
        d.rectangle([X, Y + cell, X + cell - 1, Y + cell + 3], fill=(80, 160, 220))
    path = OUT / 'amostras' / 'detalhe_alto_200.png'
    img.save(path)
    print('amostra', path)


def main():
    print('OUT', OUT)
    for p in OUT.glob('images/*.png'):
        p.unlink()
    b = Builder()
    print('== seed hashes v5 baixo ==')
    seed_v5_hashes(b)
    print('== v5 medio+alto ==')
    ingest_v5(b)
    print('== w05 multi-dir ==')
    ingest_w05(b)
    print('== w04 wesnoth multi-dir ==')
    ingest_w04(b)
    print('== w02 eliza compose ==')
    ingest_w02_eliza_compose(b, n_chars=900)
    print('== w02 universal compose ==')
    ingest_w02_universal_compose(b, n_chars=600)
    print('== w02 universal/lpc sheets (só fatiáveis) ==')
    ingest_w02_universal(b)
    print('== w06 mana ==')
    ingest_w06_mana(b)
    print('== w01 solarus (sem trillium/frp) ==')
    ingest_w01(b)
    print('== w07 commons ==')
    ingest_w07(b)
    print('itens', len(b.rows), 'stats', dict(b.stats))
    sc = split_rows(b.rows)
    print('splits', dict(sc))
    write_metadata(b.rows)
    sm = summary(b.rows, b.stats)
    print(
        'summary A_h48=', sm['bloco_A_personagens_2plus_dirs'],
        'meta_sem_compose=', sm['bloco_A_meta_sem_compose_lpc'],
        'colunas=', sm['bloco_A_colunas_2plus_dirs'],
        'B=', sm['bloco_B'], 'C=', sm['bloco_C'], 'D=', sm['bloco_D'],
    )
    painel_amostras(b.rows, 200)
    print('DONE')


if __name__ == '__main__':
    main()
