#!/usr/bin/env python3
"""Monta pixely/data_v6 a partir do v5 (detalhe alto/medio) + coleta em ~/Downloads/pixel-art-training."""
import os, sys, csv, json, hashlib, random, math, collections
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

DIR_VISTA = {
    'frente': 'frente', 'down': 'frente', 'south': 'frente', 's': 'frente',
    'costas': 'costas', 'up': 'costas', 'north': 'costas', 'n': 'costas',
    'esquerda': 'lado', 'direita': 'lado', 'left': 'lado', 'right': 'lado',
    'e': 'lado', 'w': 'lado', 'east': 'lado', 'west': 'lado',
    'frente_esquerda': 'tres_quartos', 'frente_direita': 'tres_quartos',
    'unica': '',
}


def detalhe_de(h, nc):
    if h >= 48 and nc >= 24:
        return 'alto'
    if h >= 32 and nc >= 16:
        return 'medio'
    return 'baixo'


def vista_de(extra='', nome=''):
    parts = {}
    for x in (extra or '').split(';'):
        if '=' in x:
            k, v = x.split('=', 1)
            parts[k] = v
    d = (parts.get('dir') or '').lower()
    if d in DIR_VISTA:
        return DIR_VISTA[d] or ''
    n = (nome or '').lower()
    for key, val in DIR_VISTA.items():
        if key and key in n and val:
            return val
    if any(x in n for x in ('_n_', '_n.', '/n_', 'north')):
        return 'costas'
    if any(x in n for x in ('_s_', '_s.', '/s_', 'south')):
        return 'frente'
    if any(x in n for x in ('_e_', '_w_', 'east', 'west', 'left', 'right')):
        return 'lado'
    return ''


def load_rgba(path):
    a = np.array(Image.open(path).convert('RGBA'))
    return binar(a)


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
    if H < 8 or W < 8:
        return None, k, 'minimo'
    return c, k, None


class Builder:
    def __init__(self):
        self.rows = []
        self.seen_h = {}
        self.seen_dh = {}
        self.stats = collections.Counter()
        self.img_dir = OUT / 'images'
        self.img_dir.mkdir(parents=True, exist_ok=True)
        (OUT / 'amostras').mkdir(parents=True, exist_ok=True)

    def _add_array(self, c, meta, escala):
        H, W = c.shape[:2]
        nc = B.n_colors(c)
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
        i = len(self.rows)
        iid = f'{i:06d}'
        dst = self.img_dir / f'{iid}.png'
        Image.fromarray(c).save(dst)
        det = detalhe_de(H, nc)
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
            'vista': meta.get('vista') or '',
            'sintetico': str(int(meta.get('sintetico') or 0)),
            'origem_sintetica': meta.get('origem_sintetica') or '',
            'permissao': meta.get('permissao') or 'licenca',
        }
        self.rows.append(row)
        self.stats['ok'] += 1
        self.stats[f'detalhe_{det}'] += 1
        if int(row['sintetico']):
            self.stats['sintetico'] += 1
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
        if not meta.get('vista'):
            meta['vista'] = vista_de(meta.get('extra', ''), str(path))
        return self._add_array(c, meta, k)

    def add_v5_hardlink(self, src, meta, h, w, nc, escala):
        iid_next = f'{len(self.rows):06d}'
        dst = self.img_dir / f'{iid_next}.png'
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
        row = {
            'id': iid_next,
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
            'vista': meta.get('vista') or vista_de(meta.get('extra') or ''),
            'sintetico': '0',
            'origem_sintetica': '',
            'permissao': 'licenca',
        }
        self.rows.append(row)
        self.stats['ok'] += 1
        self.stats['from_v5'] += 1
        self.stats[f'detalhe_{det}'] += 1
        return True


def ingest_v5(b, min_detalhe='alto'):
    order = {'alto': 2, 'medio': 1, 'baixo': 0}
    need = order[min_detalhe]
    n = 0
    with open(V5 / 'metadata.csv', newline='') as f:
        for row in csv.DictReader(f):
            h, nc = int(row['h']), int(float(row['n_cores']))
            det = detalhe_de(h, nc)
            if order[det] < need:
                continue
            if row['categoria'] in ('ui', 'efeito') and det != 'alto':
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
            if n and n % 5000 == 0:
                print(f'  v5 {n}…', flush=True)
    print(f'v5 importados {n}', flush=True)


def ingest_manifest(b, worker, fonte_prefix=None, only_sintetico=None, skip_fonte=None, max_n=None):
    man = TRAIN / worker / 'manifest.jsonl'
    if not man.exists():
        print(f'skip {worker}: sem manifest')
        return
    n = 0
    with man.open() as f:
        for line in f:
            o = json.loads(line)
            if o.get('motivo_exclusao'):
                continue
            if only_sintetico is True and not o.get('sintetico'):
                continue
            if only_sintetico is False and o.get('sintetico'):
                continue
            path = o.get('path') or ''
            if path.endswith(('.glb', '.gltf', '.blend')):
                continue
            if not path.lower().endswith('.png'):
                continue
            fonte = o.get('fonte') or fonte_prefix or worker
            if skip_fonte and fonte in skip_fonte:
                continue
            if '_quarentena' in path:
                continue
            full = TRAIN / worker / path
            if not full.exists():
                b.stats['missing_path'] += 1
                continue
            h = o.get('h')
            nc = o.get('n_cores')
            if h and nc:
                try:
                    if detalhe_de(int(h), int(float(nc))) == 'baixo' and not o.get('sintetico'):
                        b.stats['skip_baixo'] += 1
                        continue
                except Exception:
                    pass
            lic = o.get('licenca')
            if isinstance(lic, list):
                lic = ';'.join(lic)
            grupo = o.get('grupo') or f"{fonte}/{Path(path).stem}"
            extra = o.get('extra') or ''
            if o.get('anim') or o.get('dir') is not None:
                bits = []
                if o.get('anim'):
                    bits.append(f"anim={o['anim']}")
                if o.get('dir'):
                    bits.append(f"dir={o['dir']}")
                if o.get('quadro') is not None:
                    bits.append(f"quadro={o['quadro']}")
                if o.get('folha'):
                    bits.append(f"folha={o['folha']}")
                extra = ';'.join(bits)
            cat = 'personagem'
            bloco = o.get('bloco_candidato') or ''
            if bloco == 'C':
                cat = 'cenario'
            elif bloco == 'D':
                cat = 'prop'
            elif bloco == 'B' and 'tile' in path.lower():
                cat = 'tile'
            meta = {
                'fonte': f'v6_{fonte}' if not str(fonte).startswith('v6_') else fonte,
                'categoria': cat,
                'grupo': grupo if str(grupo).startswith('v6_') else f'v6/{grupo}',
                'licenca': lic or '',
                'autoria': o.get('autoria') or '',
                'url': o.get('url') or '',
                'extra': extra,
                'modo': 'chibi',
                'tipo': 'sprite' if cat != 'cenario' else 'cena',
                'sintetico': 1 if o.get('sintetico') else 0,
                'origem_sintetica': o.get('origem_sintetica') or ('render3d' if o.get('sintetico') else ''),
                'permissao': 'licenca',
                'vista': vista_de(extra, path),
            }
            if b.add_path(full, meta):
                n += 1
                if max_n and n >= max_n:
                    break
            if n and n % 2000 == 0:
                print(f'  {worker} {n}…', flush=True)
    print(f'{worker} novos {n}', flush=True)


def split_rows(rows):
    rng = random.Random(SEED)
    by_g = collections.defaultdict(list)
    for r in rows:
        by_g[r['grupo']].append(r)
    groups = list(by_g.items())
    rng.shuffle(groups)
    # sintéticos só treino
    syn_g = [g for g, rs in groups if any(int(r['sintetico']) for r in rs)]
    real_g = [g for g, rs in groups if not any(int(r['sintetico']) for r in rs)]
    rng.shuffle(real_g)
    n = len(real_g)
    n_tr = int(n * 0.90)
    n_va = int(n * 0.05)
    assign = {}
    for i, g in enumerate(real_g):
        if i < n_tr:
            assign[g] = 'treino'
        elif i < n_tr + n_va:
            assign[g] = 'validacao'
        else:
            assign[g] = 'teste'
    for g in syn_g:
        assign[g] = 'treino'
    for r in rows:
        r['split'] = assign[r['grupo']]
    return collections.Counter(r['split'] for r in rows)


def write_metadata(rows):
    with open(OUT / 'metadata.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=CAMPOS)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, '') for k in CAMPOS})
    import gzip
    with open(OUT / 'metadata.csv', 'rb') as fin, gzip.open(OUT / 'metadata.csv.gz', 'wb') as fout:
        fout.write(fin.read())


def summary(rows, stats):
    blocos = {'A': 0, 'B': 0, 'C': 0, 'D': 0}
    chars_a = set()
    por_fonte = collections.Counter()
    por_lic = collections.Counter()
    for r in rows:
        por_fonte[r['fonte']] += 1
        for L in (r['licenca'] or '').split(';'):
            if L.strip():
                por_lic[L.strip()] += 1
        extra = r.get('extra') or ''
        if 'anim=' in extra and 'dir=' in extra and r['detalhe'] == 'alto':
            parts = dict(x.split('=', 1) for x in extra.split(';') if '=' in x)
            chars_a.add((r['grupo'], parts.get('anim'), parts.get('folha')))
            blocos['A'] += 1
        elif r['categoria'] in ('cenario',) or r['tipo'] == 'cena':
            if r['detalhe'] in ('alto', 'medio'):
                blocos['C'] += 1
        elif r['categoria'] == 'prop':
            if r['detalhe'] in ('alto', 'medio'):
                blocos['D'] += 1
        elif r['categoria'] in ('personagem', 'antropomorfico', 'npc_monstro', 'animal', 'retrato'):
            if r['detalhe'] in ('alto', 'medio'):
                blocos['B'] += 1
    syn = sum(1 for r in rows if r['sintetico'] == '1')
    out = {
        'itens': len(rows),
        'grupos': len({r['grupo'] for r in rows}),
        'splits': dict(collections.Counter(r['split'] for r in rows)),
        'detalhe': dict(collections.Counter(r['detalhe'] for r in rows)),
        'sintetico': syn,
        'fracao_sintetica': round(syn / max(len(rows), 1), 4),
        'bloco_A_frames_alto': blocos['A'],
        'bloco_A_personagens': len(chars_a),
        'bloco_B': blocos['B'],
        'bloco_C': blocos['C'],
        'bloco_D': blocos['D'],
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
    cols = 16
    cell = 64
    rws = math.ceil(len(sel) / cols)
    img = Image.new('RGB', (cols * (cell + 2), rws * (cell + 6) + 24), (32, 32, 32))
    d = ImageDraw.Draw(img)
    d.text((4, 4), f'detalhe=alto amostra {len(sel)}', fill=(255, 255, 255))
    for i, row in enumerate(sel):
        a = np.array(Image.open(OUT / 'images' / f"{row['id']}.png").convert('RGBA'))
        H, W = a.shape[:2]
        m = max(H, W)
        if m > cell:
            k = math.ceil(m / cell)
            a = a[::k, ::k]
        else:
            k = max(1, cell // max(m, 1))
            a = np.repeat(np.repeat(a, k, 0), k, 1)
        H, W = a.shape[:2]
        bg = np.indices((cell, cell)).sum(0) // 8 % 2
        out = np.where(bg[..., None], 200, 170).astype(np.uint8).repeat(3, 2)
        y0, x0 = (cell - H) // 2, (cell - W) // 2
        sub = out[y0:y0 + H, x0:x0 + W]
        msk = a[..., 3:4] > 0
        out[y0:y0 + H, x0:x0 + W] = np.where(msk, a[..., :3], sub)
        X, Y = (i % cols) * (cell + 2), 22 + (i // cols) * (cell + 6)
        img.paste(Image.fromarray(out), (X, Y))
        col = (180, 80, 80) if row['sintetico'] == '1' else (80, 160, 220)
        d.rectangle([X, Y + cell, X + cell - 1, Y + cell + 3], fill=col)
    path = OUT / 'amostras' / 'detalhe_alto_200.png'
    img.save(path)
    print('amostra', path)


def main():
    print('OUT', OUT)
    b = Builder()
    print('== v5 detalhe>=medio ==')
    ingest_v5(b, min_detalhe='medio')
    print('== w08 sintetico ==')
    ingest_manifest(b, 'w08', only_sintetico=True)
    print('== w01 solarus ==')
    ingest_manifest(b, 'w01')
    print('== w07 commons ==')
    ingest_manifest(b, 'w07')
    print('== w05 bloco A (sem lpc_makrohn) ==')
    ingest_manifest(b, 'w05', skip_fonte={'lpc_makrohn'})
    print('itens', len(b.rows), 'stats', dict(b.stats))
    sc = split_rows(b.rows)
    print('splits', dict(sc))
    write_metadata(b.rows)
    sm = summary(b.rows, b.stats)
    print('summary', {k: sm[k] for k in ('itens', 'grupos', 'bloco_A_personagens', 'bloco_B', 'bloco_C', 'bloco_D', 'sintetico', 'fracao_sintetica')})
    painel_amostras(b.rows, 200)
    print('DONE')


if __name__ == '__main__':
    main()
