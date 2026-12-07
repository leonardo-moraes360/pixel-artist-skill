"""Unifica `datasets/v7` (base prioritária, 165k detalhados) + `datasets/v5` (cobertura completa de `efeito`, `ui`,
`tile`, `prop`, `animal`, `cenario` e `opaco`) para retreinamento do crítico/classificador `pixely v0.6`.

Garantias:
- Deduplicação exata por MD5 da imagem (v7 vence; entram só imagens exclusivas do v5).
- Zero vazamento entre splits: grupos que existem no v7 mantêm o split do v7; grupos exclusivos do v5 mantêm o split do v5.
- Padronização do rótulo `modo` nos 4 níveis oficiais da skill (`chibi`, `estilizado`, `realista`, `hiper_realista`),
  corrigindo inconsistências históricas (ex.: `v6_wesnoth_core` como chibi, LPC dividido entre chibi e realista).
- Hardlinks para `images/*.png` (quase zero espaço em disco extra) + `metadata.csv`, `metadata.csv.gz` e `summary.json`.

Uso (da raiz):
  treino/.venv/bin/python -m pixely.dataset.build_critico_v06 datasets/v7 datasets/v5 datasets/v7_critico
"""
import argparse, collections, csv, gzip, hashlib, json, os, re, shutil

LIC_PERMITIDAS = re.compile(
    r'^(?:The )?(CC0|CC[- ]?BY(?:[- ]SA)?|OGA[- ]BY|L?A?GPL|GPL|MIT|Unlicense|0BSD|WTFPL|Apache|BSD|Zlib|ISC|EUPL|MPL|OpenRAIL)\b',
    re.I,
)
LIC_PROIBIDAS = re.compile(r'\bN[CD]\b|NonCommercial|NoDerivatives', re.I)


def licenca_ok(r):
    lic = (r.get('licenca') or '').strip()
    if not lic or LIC_PROIBIDAS.search(lic): return False
    if not all(LIC_PERMITIDAS.match(t.strip()) for t in lic.split(';') if t.strip()): return False
    return bool((r.get('autoria') or '').strip() and (r.get('url') or '').strip())

COLS = ['id', 'fonte', 'categoria', 'resolucao', 'h', 'w', 'n_cores', 'escala_original', 'grupo', 'licenca', 'autoria',
        'url', 'extra', 'modo', 'split', 'tipo', 'opaco', 'pixel_estrito', 'versao', 'id_v2', 'detalhe', 'vista',
        'sintetico', 'origem_sintetica', 'permissao']

FONTES_CHIBI = {
    'tuxemon', 'tuxemon_v3', 'v6_tuxemon', 'superpowers', 'browserquest', 'v6_browserquest',
    'solarus', 'v6_solarus', 'remixed', 'pixel_dungeon', 'shattered', 'stendhal', 'v6_stendhal',
}
FONTES_ESTILIZADO = {
    'lpc', 'lpc_v3', 'v6_eliza_compose', 'v6_lpc_compose', 'v6_liberated_pixel_cup', 'v6_universal_lpc',
    'mana_evol', 'mana_tmw2', 'mana_tmwa', 'mana_sourceoftales',
    'v6_mana_evol', 'v6_mana_tmw2', 'v6_mana_tmwa', 'v6_mana_sourceoftales', 'v6_mana-tmw-art',
    'v7_allacrost', 'v7_valyria', 'crawl', 'crawl_main', 'cdda', 'cdda_v3', 'cdda_extra',
    'mindustry', 'v6_raw_extra', 'commons',
}
FONTES_REALISTA = {
    'wesnoth', 'wesnoth_v3', 'wesnoth_addons', 'v6_wesnoth_core', 'v7_wesnoth_addon',
    'opengfx', 'freeciv', 'contentdb', 'crossfire',
}


def normalizar_modo(r):
    """Mapeia o rótulo fraco de fonte para a escala de 4 níveis da skill (`chibi | estilizado | realista | hiper_realista`)."""
    ft = (r.get('fonte') or '').strip()
    m0 = (r.get('modo') or '').strip()
    if m0 == 'hiper_realista':
        return 'hiper_realista'
    if ft in FONTES_REALISTA or ft.startswith(('wesnoth', 'v6_wesnoth', 'v7_wesnoth')):
        return 'realista'
    if ft in FONTES_ESTILIZADO or ft.startswith(('v6_mana', 'mana_', 'lpc', 'v6_eliza', 'v6_lpc', 'cdda', 'crawl')):
        return 'estilizado'
    if ft in FONTES_CHIBI or ft.startswith(('stendhal', 'tuxemon', 'solarus', 'browserquest')):
        return 'chibi'
    if ft == 'oga' or ft.startswith('v6_oga'):
        # OGA mistura chibi (<=32 px) e estilizado (>32 px)
        h = int(float(r.get('h') or 0))
        return 'chibi' if (m0 == 'chibi' and h <= 36) else 'estilizado'
    return m0 if m0 in ('chibi', 'estilizado', 'realista', 'hiper_realista') else 'estilizado'


def _detalhe(h, nc):
    return 'alto' if h >= 48 and nc >= 24 else ('medio' if h >= 32 and nc >= 16 else 'baixo')


def _ler_meta(pasta):
    pgz = os.path.join(pasta, 'metadata.csv.gz')
    if os.path.exists(pgz):
        with gzip.open(pgz, 'rt', encoding='utf-8', newline='') as f:
            return list(csv.DictReader(f))
    with open(os.path.join(pasta, 'metadata.csv'), encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f))


def _md5(caminho):
    h = hashlib.md5()
    with open(caminho, 'rb') as f:
        for blk in iter(lambda: f.read(65536), b''):
            h.update(blk)
    return h.hexdigest()


def _link_ou_copia(src, dst):
    if os.path.exists(dst):
        os.remove(dst)
    try:
        os.link(src, dst)
    except OSError:
        shutil.copy2(src, dst)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('v7', help='pasta do dataset v7 (base prioritária)')
    ap.add_argument('v5', help='pasta do dataset v5 (cobertura geral de categorias/opacos)')
    ap.add_argument('saida', help='pasta de destino (ex.: datasets/v7_critico)')
    a = ap.parse_args()

    img_out = os.path.join(a.saida, 'images')
    os.makedirs(img_out, exist_ok=True)

    r7 = _ler_meta(a.v7)
    r5 = _ler_meta(a.v5)

    split_por_grupo = {}
    hashes = set()
    linhas = []
    stats = collections.Counter()

    def emitir(r, orig_pasta, tag_origem):
        if not licenca_ok(r):
            stats[f'rej_lic_{tag_origem}'] += 1
            return
        src_img = os.path.join(orig_pasta, 'images', r['id'] + '.png')
        if not os.path.exists(src_img):
            stats['sem_imagem'] += 1
            return
        hsh = _md5(src_img)
        if hsh in hashes:
            stats[f'dup_{tag_origem}'] += 1
            return
        hashes.add(hsh)
        grp = r['grupo']
        sp = split_por_grupo.setdefault(grp, r['split'])
        if sp != r['split']:
            stats['split_alinhado_por_grupo'] += 1
        novo_id = f'{len(linhas) + 1:06d}'
        _link_ou_copia(src_img, os.path.join(img_out, novo_id + '.png'))
        h = int(float(r.get('h') or 0))
        nc = int(float(r.get('n_cores') or 0))
        row = {c: r.get(c, '') for c in COLS}
        row['id'] = novo_id
        row['split'] = sp
        row['modo'] = normalizar_modo(r)
        if not row['detalhe']:
            row['detalhe'] = _detalhe(h, nc)
        if not row['sintetico']:
            row['sintetico'] = '0'
        if not row['permissao']:
            row['permissao'] = 'licenca'
        linhas.append(row)
        stats[f'ok_{tag_origem}'] += 1

    for r in r7:
        emitir(r, a.v7, 'v7')
    for r in r5:
        emitir(r, a.v5, 'v5')

    with open(os.path.join(a.saida, 'metadata.csv'), 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(linhas)
    with gzip.open(os.path.join(a.saida, 'metadata.csv.gz'), 'wt', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, COLS); w.writeheader(); w.writerows(linhas)

    resumo = {
        'itens': len(linhas),
        'grupos': len(split_por_grupo),
        'splits': dict(collections.Counter(r['split'] for r in linhas)),
        'categorias': dict(collections.Counter(r['categoria'] for r in linhas)),
        'modos': dict(collections.Counter(r['modo'] for r in linhas)),
        'detalhe': dict(collections.Counter(r['detalhe'] for r in linhas)),
        'tipo': dict(collections.Counter(r['tipo'] for r in linhas)),
        'opaco': dict(collections.Counter(r['opaco'] for r in linhas)),
        'sintetico': 0,
        'stats_build': dict(stats),
    }
    json.dump(resumo, open(os.path.join(a.saida, 'summary.json'), 'w', encoding='utf-8'), indent=2, ensure_ascii=False)
    print(json.dumps(resumo, indent=2, ensure_ascii=False))


if __name__ == '__main__':
    main()
