#!/usr/bin/env python3
import os, sys, csv, json, hashlib, random, math, collections, re, gzip
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import build_dataset as B
from build_v3 import binar, pixel_estrito, key_hash, key_dh, semi_frac

ROOT = Path(__file__).resolve().parent
TRAIN = Path.home() / 'Downloads' / 'pixel-art-training'
OUT = ROOT / 'data_v6'
V5 = ROOT / 'data_v5'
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
        if p == 'Other (Free/Open)' or 'Other' in p and 'Free' in p:
            return False
        if not LIC_OK.match(p.replace(' ', '')):
            if not LIC_OK.match(p):
                pl = p.replace('CC-BY-SA 3.0', 'CC-BY-SA-3.0').replace('CC-BY-SA 4.0', 'CC-BY-SA-4.0')
                pl = pl.replace('CC BY-SA 3.0', 'CC-BY-SA-3.0').replace('CC BY-SA 4.0', 'CC-BY-SA-4.0')
                pl = pl.replace('CC0', 'CC0-1.0') if pl == 'CC0' else pl
                if not LIC_OK.match(pl) and not LIC_OK.match(pl.replace(' ', '')):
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


def parece_folha(c):
    H, W = c.shape[:2]
    if W >= 4 * H and H >= 32:
        return True
    if H >= 4 * W and W >= 32:
        return True
    return False


def parece_texto(c):
    H, W = c.shape[:2]
    if H < 10 and W > 40:
        return True
    return False


def parse_wesnoth(path):
    name = Path(path).stem.lower()
    m = re.search(r'^(?P<base>.+?)-(?P<dir>n|s|e|w|ne|nw|se|sw)(?:-(?P<fr>\d+))?$', name)
    if not m:
        m = re.search(r'^(?P<base>.+?)-(?P<dir>n|s|e|w|ne|nw|se|sw)-(?P<fr>\d+)$', name)
    if not m:
        return None
    base = m.group('base')
    d = norm_dir(m.group('dir'))
    fr = m.group('fr') or '0'
    anim = 'andar'
    for a in ('attack', 'defend', 'idle', 'die', 'melee', 'ranged', 'recruit', 'level'):
        if a in base:
            anim = a
            break
    unit = path.split('/units/')[-1].rsplit('/', 1)[0] if '/units/' in path else base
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
    with man.open() as f:
        for line in f:
            o = json.loads(line)
            if o.get('bloco_candidato') != 'A':
                continue
            if not licenca_ok(o.get('licenca')):
                b.stats['rej_lic'] += 1
                continue
            parsed = parse_wesnoth(o['path'])
            if not parsed:
                b.stats['rej_wes_nodir'] += 1
                continue
            unit, anim, d, fr = parsed
            if not d:
                continue
            full = TRAIN / 'w04' / o['path']
            if not full.exists():
                continue
            folha = Path(o['path']).name
            extra = f'anim={anim};dir={d};quadro={fr};folha={folha}'
            g = f"wesnoth/{unit}"
            fonte = o.get('fonte') or 'wesnoth_core'
            meta = meta_base(o, fonte, o['path'], g, extra)
            if b.add_path(full, meta):
                n += 1
            if n and n % 2000 == 0:
                print(f'  w04 {n}…', flush=True)
    print(f'w04 {n}', flush=True)


def ingest_w02_eliza(b):
    man = TRAIN / 'w02' / 'manifest.jsonl'
    n = 0
    with man.open() as f:
        for line in f:
            o = json.loads(line)
            if o.get('motivo_exclusao'):
                continue
            if o.get('fonte') != 'eliza_lpc':
                continue
            if o.get('bloco_candidato') != 'A':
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
            if not tiles:
                b.stats['rej_eliza_noslice'] += 1
                continue
            stem = Path(o['path']).stem
            body = '/'.join(Path(o['path']).parts[1:4]) if len(Path(o['path']).parts) > 4 else stem
            g = f'eliza_lpc/{body}/{stem}'
            folha = Path(o['path']).name
            anim = re.sub(r'[^a-z0-9]+', '_', stem.lower()).strip('_') or 'andar'
            for d, fr, tile in tiles:
                c = B.crop(tile)
                if c is None:
                    continue
                extra = f'anim={anim};dir={d};quadro={fr};folha={folha}'
                meta = meta_base(o, 'eliza_lpc', o['path'], g, extra)
                meta['reject_folha'] = False
                if b._add_array(c, meta, k):
                    n += 1
            if n and n % 5000 == 0:
                print(f'  eliza {n}…', flush=True)
    print(f'w02 eliza frames {n}', flush=True)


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


def summary(rows, stats):
    chars_a = set()
    frames_a = 0
    blocos = collections.Counter()
    por_fonte = collections.Counter()
    vista_c = collections.Counter()
    for r in rows:
        por_fonte[r['fonte']] += 1
        vista_c[r['vista'] or '(vazia)'] += 1
        extra = r.get('extra') or ''
        if 'anim=' in extra and 'dir=' in extra:
            parts = dict(x.split('=', 1) for x in extra.split(';') if '=' in x)
            dirs = {parts.get('dir')}
            key = (r['grupo'], parts.get('anim'), parts.get('folha'))
            if int(r['h']) >= 48:
                frames_a += 1
                chars_a.add(key)
        if r['categoria'] in ('cenario',) or r['tipo'] == 'cena':
            if r['detalhe'] in ('alto', 'medio'):
                blocos['C'] += 1
        elif r['categoria'] == 'prop':
            if r['detalhe'] in ('alto', 'medio'):
                blocos['D'] += 1
        elif r['categoria'] in ('personagem', 'antropomorfico', 'npc_monstro', 'animal', 'retrato'):
            if r['detalhe'] in ('alto', 'medio'):
                blocos['B'] += 1
    by_g_dirs = collections.defaultdict(set)
    for r in rows:
        extra = r.get('extra') or ''
        if 'dir=' not in extra or int(r['h']) < 48:
            continue
        parts = dict(x.split('=', 1) for x in extra.split(';') if '=' in x)
        d = parts.get('dir')
        if d and d != 'unica':
            by_g_dirs[(r['grupo'], parts.get('anim'), parts.get('folha'))].add(d)
    chars_multi = sum(1 for k, ds in by_g_dirs.items() if len(ds) >= 2)
    out = {
        'itens': len(rows),
        'grupos': len({r['grupo'] for r in rows}),
        'splits': dict(collections.Counter(r['split'] for r in rows)),
        'detalhe': dict(collections.Counter(r['detalhe'] for r in rows)),
        'sintetico': 0,
        'fracao_sintetica': 0.0,
        'bloco_A_frames_h48': frames_a,
        'bloco_A_chaves': len(chars_a),
        'bloco_A_personagens_2plus_dirs': chars_multi,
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
    print('== w02 eliza sheets ==')
    ingest_w02_eliza(b)
    print('== w02 universal/lpc sheets ==')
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
    print('summary A=', sm['bloco_A_personagens_2plus_dirs'], 'B=', sm['bloco_B'], 'C=', sm['bloco_C'], 'D=', sm['bloco_D'])
    painel_amostras(b.rows, 200)
    print('DONE')


if __name__ == '__main__':
    main()
