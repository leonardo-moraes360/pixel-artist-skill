#!/usr/bin/env python3
"""Dataset v7: o v6 inteiro (mesmos ids e splits) mais personagens multi-direção novos para o bloco A.

Fontes novas (detalhes e licenças em datasets/v7/FONTES_V7.md):
- Hero of Allacrost (github.com/segafan/Hero-of-Allacrost @ 4f1bede6, 2015-09-27): folhas de andar/correr 6x4
  (linhas frente, costas, esquerda, direita), GPL-2.0-or-later (`game/LICENSES`).
- Valyria Tear (github.com/ValyriaTear/ValyriaTear @ 1c882eff, 2022-01-02): folhas descritas pelos `.lua` de animação
  (ANIM_SOUTH/NORTH/WEST/EAST), licença por arquivo em `LICENSES.txt`.
- Add-ons do Wesnoth já baixados (`treino/raw_v4/wes_addons`) cujo último upload no servidor é anterior a 2023-01-01
  (regra anti-IA), agora com direção, animação e quadro no `extra`. Saem os add-ons com ART_LICENSE própria e os sem
  arquivo de licença.

Uso (de treino/): python -m pixely.dataset.build_v7   (baixe antes as fontes: scripts em FONTES_V7.md)
"""
import os, csv, json, re, gzip, hashlib, fnmatch, datetime, collections
from pathlib import Path

import numpy as np
from PIL import Image

from pixely.dataset import build_v6 as V6
from pixely.dataset.build_v3 import key_hash, key_dh

ROOT = V6.ROOT
REPO = V6.REPO
OUT = REPO / 'datasets' / 'v7'
V6DIR = REPO / 'datasets' / 'v6'
RAW = ROOT / 'raw_v7'
WES = ROOT / 'raw_v4' / 'wes_addons'
CORTE = datetime.date(2023, 1, 1)
ROW_DIR_6x4 = ['frente', 'costas', 'esquerda', 'direita']
ANIM_DIR = {'ANIM_SOUTH': 'frente', 'ANIM_NORTH': 'costas', 'ANIM_WEST': 'esquerda', 'ANIM_EAST': 'direita'}
SPLIT_NOVO = ((90, 'treino'), (95, 'validacao'), (100, 'teste'))


def sem_isolados(a):
    """Apaga pixels opacos sem vizinho opaco (marcas de grade, como o pixel vermelho no canto das folhas do Allacrost)."""
    m = a[..., 3] > 0
    p = np.pad(m, 1)
    viz = sum(p[1 + dy:1 + dy + m.shape[0], 1 + dx:1 + dx + m.shape[1]]
              for dy in (-1, 0, 1) for dx in (-1, 0, 1) if (dy, dx) != (0, 0))
    b = a.copy(); b[m & (viz == 0)] = 0
    return b


def split_de(grupo):
    h = int(hashlib.sha1(grupo.encode()).hexdigest(), 16) % 100
    return next(s for lim, s in SPLIT_NOVO if h < lim)


class Builder7(V6.Builder):
    def __init__(self):
        V6.OUT = OUT                       # Builder grava em V6.OUT/images
        super().__init__()
        self.por_hash = {}                 # itens wesnoth_addons do v6 sem direção, pelo hash do recorte

    def add_cell(self, c, meta):
        c = V6.binar(c) if hasattr(V6, 'binar') else c
        c = sem_isolados(c)
        c, k, err = V6.prepare(c)
        if err:
            self.stats[f'rej_{err}'] += 1
            return False
        return self._add_array(c, meta, k)


def meta7(fonte, grupo, lic, aut, url, extra):
    m = V6.meta_base({'licenca': lic, 'autoria': aut, 'url': url}, fonte, '', grupo, extra)
    m['fonte'] = f'v7_{fonte}'; m['grupo'] = f'v7/{grupo}'; m['versao'] = 'v7'
    m['reject_folha'] = False              # células já fatiadas
    return m


def importar_v6(b):
    """Copia o v6 (hardlink) com os mesmos ids e splits e semeia os hashes para deduplicar o que entra."""
    n = 0
    with open(V6DIR / 'metadata.csv', newline='') as f:
        for row in csv.DictReader(f):
            src = V6DIR / 'images' / f"{row['id']}.png"
            dst = b.img_dir / f"{row['id']}.png"
            if not dst.exists():
                try: os.link(src, dst)
                except OSError: Image.open(src).save(dst)
            a = np.array(Image.open(src).convert('RGBA'))
            b.seed_hash(a, row['grupo'])
            if row['fonte'] == 'wesnoth_addons' and not row['extra']: b.por_hash[key_hash(a)] = len(b.rows)
            b.rows.append(row); n += 1
            if n % 20000 == 0: print(f'  v6 {n}…', flush=True)
    print(f'v6 importados {n}', flush=True)


def ingest_allacrost(b):
    base = RAW / 'allacrost'; commit = (base / 'COMMIT').read_text().strip(); n = 0
    for p in sorted((base / 'game/img/sprites/characters').glob('*_*.png')):
        m = re.match(r'(.+)_(walk|run)$', p.stem)
        if not m: continue
        nome, anim = m.groups(); anim = {'walk': 'andar', 'run': 'correr'}[anim]
        a = np.array(Image.open(p).convert('RGBA'))
        if a.shape[:2] != (256, 192): b.stats['allacrost_formato'] += 1; continue
        url = f'https://github.com/segafan/Hero-of-Allacrost/blob/{commit}/game/img/sprites/characters/{p.name}'
        for r, d in enumerate(ROW_DIR_6x4):
            for q in range(6):
                cel = a[r * 64:(r + 1) * 64, q * 32:(q + 1) * 32]
                extra = f'anim={anim};dir={d};quadro={q};folha={p.stem}'
                if b.add_cell(cel, meta7('allacrost', f'allacrost/{nome}', 'GPL-2.0-or-later', 'Hero of Allacrost team', url, extra)):
                    n += 1
    print(f'allacrost {n}', flush=True)


def licencas_valyria(base):
    """Linhas `caminho  licença  autores` do LICENSES.txt (colunas separadas por 2+ espaços; aceita curingas)."""
    out = []
    for ln in (base / 'LICENSES.txt').read_text(errors='replace').splitlines():
        cols = re.split(r'\s{2,}', ln.strip())
        if len(cols) >= 2 and '/' in cols[0] and not cols[0].startswith('-'):
            out.append((cols[0], cols[1], cols[2] if len(cols) > 2 else ''))
    return out


LIC_VT = {'CC-By-SA 3.0': 'CC-BY-SA-3.0', 'GPLv2+': 'GPL-2.0-or-later', 'GPLv3+': 'GPL-3.0-or-later', 'GPLv2': 'GPL-2.0', 'GPLv3': 'GPL-3.0',
          'GPLv2-only': 'GPL-2.0-only', 'CC-BY-SA-3.0': 'CC-BY-SA-3.0', 'CC-BY-3.0': 'CC-BY-3.0', 'CC-BY-SA-4.0': 'CC-BY-SA-4.0',
          'CC-BY-4.0': 'CC-BY-4.0', 'CC0': 'CC0-1.0', 'GPLv2/3': 'GPL-2.0;GPL-3.0'}


def lic_vt(s):
    """'GPLv2+, CC-BY-SA-3.0' (várias licenças do mesmo arquivo) -> 'GPL-2.0-or-later;CC-BY-SA-3.0'; None se alguma não mapeia."""
    partes = [x.strip() for x in s.split(',') if x.strip()]
    m = [LIC_VT.get(x) for x in partes]
    return None if not m or None in m else ';'.join(m)


def ingest_valyria(b):
    base = RAW / 'valyria'; commit = (base / 'COMMIT').read_text().strip(); lics = licencas_valyria(base)
    def achar(rel):
        for pat, lic, aut in lics:
            if pat == rel: return lic, aut
        for pat, lic, aut in lics:
            if '*' in pat and fnmatch.fnmatch(rel, pat): return lic, aut
        # o LICENSES.txt (2021-12-16) ainda lista as folhas pelo nome antigo `X_walk.png`; o arquivo atual é
        # `X_spritesheet.png` (mesmo desenho, renomeado na reorganização de 2015). Vale a linha do nome antigo.
        if rel.endswith('_spritesheet.png'):
            antigo = rel.replace('_spritesheet.png', '_walk.png')
            for pat, lic, aut in lics:
                if pat == antigo: return lic, aut
        return None, None
    n = 0; vistos = set()
    for lua in sorted((base / 'data/entities/map').rglob('*.lua')):
        t = lua.read_text(errors='replace')
        img = re.search(r'image_filename\s*=\s*"([^"]+)"', t); rows = re.search(r'rows\s*=\s*(\d+)', t); cols = re.search(r'columns\s*=\s*(\d+)', t)
        if not (img and rows and cols): continue
        rel = img.group(1); png = base / rel
        if not png.exists() or rel in vistos: continue
        blocos = {}
        for k, d in ANIM_DIR.items():
            mb = re.search(r'\[' + k + r'\]\s*=\s*\{(.*?)\n\s*\}', t, re.S)
            if mb: blocos[d] = list(dict.fromkeys(int(x) for x in re.findall(r'id\s*=\s*(\d+)', mb.group(1))))
        if len(blocos) < 2: b.stats['valyria_1dir'] += 1; continue
        lic, aut = achar(rel); licn = lic_vt(lic or '')
        if not licn or not V6.licenca_ok(licn):
            b.stats['valyria_rej_lic'] += 1; print('  valyria sem licença ok:', rel, lic); continue
        vistos.add(rel)
        a = np.array(Image.open(png).convert('RGBA')); R, C = int(rows.group(1)), int(cols.group(1))
        ch, cw = a.shape[0] // R, a.shape[1] // C
        nome = Path(rel).stem.replace('_spritesheet', '')
        anim = 'correr' if '_run' in nome else 'andar'
        url = f'https://github.com/ValyriaTear/ValyriaTear/blob/{commit}/{rel}'
        for d, ids in blocos.items():
            for q, i in enumerate(ids):
                r, c = divmod(i, C)
                if r >= R: continue
                cel = a[r * ch:(r + 1) * ch, c * cw:(c + 1) * cw]
                extra = f'anim={anim};dir={d};quadro={q};folha={Path(lua).stem}'
                grupo = 'valyria/' + re.sub(r'_(walk|run|spritesheet).*$', '', nome)
                if b.add_cell(cel, meta7('valyria', grupo, licn, aut or 'Valyria Tear team', url, extra)):
                    n += 1
    print(f'valyria {n}', flush=True)


def ingest_wesnoth_addons(b):
    man = json.load(open(WES / 'manifest.json'))
    n = 0; usados = []
    for v in man.values():
        pasta = v.get('pasta')
        if not pasta or not (WES / pasta).is_dir(): continue
        if datetime.datetime.fromtimestamp(v['data']).date() >= CORTE: continue
        arqs = [p for p in (WES / pasta).rglob('*') if p.is_file()]
        nomes = {p.name.lower() for p in arqs}
        if any('art_license' in x or x.endswith('.license') for x in nomes): b.stats['wes_art_license'] += 1; continue
        if not any(x.startswith(('copying', 'license')) for x in nomes): b.stats['wes_sem_licenca'] += 1; continue
        k0 = n
        for p in arqs:
            if p.suffix.lower() != '.png' or '/units/' not in str(p): continue
            pr = V6.parse_wesnoth(str(p))
            if not pr: continue
            unit, anim, d, fr = pr
            if d not in ('frente', 'costas', 'esquerda', 'direita', 'frente_esquerda', 'frente_direita', 'costas_esquerda', 'costas_direita'):
                continue
            extra = f"anim={anim};dir={d};quadro={fr};folha={unit.replace('/', '_')}"
            meta = meta7('wesnoth_addon', f'wesnoth_addon/{pasta}/{unit}', 'GPL-2.0-or-later', v.get('autor') or pasta, v.get('url') or '', extra)
            try: a = V6.load_rgba(p)
            except Exception: b.stats['erro_leitura'] += 1; continue
            c, k, err = V6.prepare(a)
            if err: b.stats[f'rej_{err}'] += 1; continue
            i = b.por_hash.get(key_hash(c))
            if i is not None:
                # o item já está no v6 (veio do v4 sem direção): só ganha anim/dir/quadro/folha no extra
                r = b.rows[i]
                if not r['extra']:
                    r['extra'] = extra; r['vista'] = V6.vista_de_dir(d); b.stats['wes_enriquecido'] += 1; n += 1
                continue
            if b._add_array(c, meta, k): n += 1
        if n > k0: usados.append((pasta, n - k0, datetime.datetime.fromtimestamp(v['data']).date().isoformat(), v.get('serie')))
    print(f"wesnoth add-ons {n} (enriquecidos {b.stats['wes_enriquecido']}) de {len(usados)} add-ons", flush=True)
    return usados


def main():
    print('OUT', OUT)
    OUT.mkdir(parents=True, exist_ok=True)
    for p in (OUT / 'images').glob('*.png') if (OUT / 'images').exists() else []: p.unlink()
    V6.OUT = OUT
    b = Builder7()
    importar_v6(b)
    n6 = len(b.rows)
    ingest_allacrost(b)
    ingest_valyria(b)
    usados = ingest_wesnoth_addons(b)
    for r in b.rows[n6:]: r['split'] = split_de(r['grupo'])
    print('novos', len(b.rows) - n6, 'stats', dict(b.stats))
    V6.write_metadata(b.rows)
    sm = V6.summary(b.rows, b.stats)
    novos = collections.Counter(r['fonte'] for r in b.rows[n6:])
    sm['v7_novos_por_fonte'] = dict(novos); sm['v7_wesnoth_addons'] = usados
    (OUT / 'summary.json').write_text(json.dumps(sm, indent=2, ensure_ascii=False))
    print('summary A_h48=', sm['bloco_A_personagens_2plus_dirs'], 'meta_sem_compose=', sm['bloco_A_meta_sem_compose_lpc'], 'novos', dict(novos))


if __name__ == '__main__':
    main()
