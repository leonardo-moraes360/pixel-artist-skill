"""pixely — construtor do dataset v3 (meta: 100 mil itens com licença aberta por item, tipos e categorias misturados).

Duas fases:
  coleta    <raw> <raw_extra> <raw_v3> <pool>   v2 inteiro (mesmos ids e split) + material que os CAPS do v2 cortaram
                                                 + fontes novas (fontes_v3.py). Escala nativa, recorte, filtros e dedup
                                                 (hash exato + dHash entre grupos). Grava <pool>/images e <pool>/pool.csv.
  seleciona <pool> <out> [--v2 data_v2]          limites por fonte x categoria (CAPS_V3) para a mistura, split por grupo
                                                 (grupos do v2 mantêm o split do v2) e grava <out>/images, metadata.csv,
                                                 summary.json.

Uso: python -m pixely.dataset.build_v3 coleta raw raw_extra raw_v3 raw_v3/pool --v2 data_v2
     python -m pixely.dataset.build_v3 seleciona raw_v3/pool data_v3 --v2 data_v2
"""
import os, sys, csv, json, hashlib, random, re, argparse, collections, shutil
import numpy as np
from PIL import Image
from pixely.dataset import build_dataset as B

SEED = 1337
MAX_SPRITE, MAX_CENA = 256, 1024
CAMPOS = ['id', 'fonte', 'categoria', 'resolucao', 'h', 'w', 'n_cores', 'escala_original', 'grupo', 'licenca', 'autoria', 'url',
          'extra', 'modo', 'split', 'tipo', 'opaco', 'pixel_estrito', 'versao', 'id_v2']
V2_VERSAO = {  # commit fixado de cada fonte do v2 (fetch_sources.sh / fetch_sources_extra.sh)
    'crawl': 'a6ea1655db5c044829d9eea19a232fa6fcac87b0', 'superpowers': 'e8674a03ab4456802f71f848c4df79eccca23f7a',
    'lpc': '86a3719ee4a7e2e9fb27c7c152e29a741d3e930a', 'wesnoth': '1f8b69bd14282c3cb27c617ad45af9fd8e540d51',
    'cdda': 'eab55f0e2e4686345e1fbc4b1ce8f2bb1b459bed', 'tuxemon': '4e63c45b436d372daae9f802bb5efa44232fe151',
    'crawl_main': '93133b0ba98d222de2390e0e3cf5fc70dedf0bd2', 'cdda_extra': 'eab55f0e2e4686345e1fbc4b1ce8f2bb1b459bed',
}

def semi_frac(a):
    al = a[..., 3]; nz = al > 0
    return float(((al > 0) & (al < 255)).sum() / max(nz.sum(), 1))

def binar(a):
    a = a.copy(); a[a[..., 3] < 128] = 0; a[..., 3] = np.where(a[..., 3] >= 128, 255, 0); return a

def pixel_estrito(c, semi, tipo):
    """Pixel art 'estrita': alfa quase binário na origem e paleta pequena para a área (render 3D, pintura digital e
    imagens reduzidas com filtro têm milhares de cores). Itens do v2 que falham ficam no dataset com a marca 0."""
    nc = B.n_colors(c); px = int((c[..., 3] > 0).sum())
    if semi > 0.05: return 0
    if tipo == 'cena': return int(nc <= 512)
    return int(nc <= 256 and not (nc > 64 and nc / max(px, 1) > 0.25))

def key_hash(c): return hashlib.sha1(c.tobytes() + f'{c.shape[0]}x{c.shape[1]}'.encode()).hexdigest()
def key_dh(c): return B.dhash(c) + f'{c.shape[0]}x{c.shape[1]}'

# ------------------------------------------------------------------ v2 sem CAPS (mesma sequência de sorteios do v2)
def v2_sem_caps(raw, raw_extra, rng):
    """Reproduz os geradores do build_dataset.py na MESMA ordem e com os mesmos sorteios (os CAPS não consomem o
    rng), sem limite por fonte x categoria e com mais quadros por unidade. Os itens do v2 reaparecem (dedup exato os
    descarta); o que sobra é o material que os CAPS cortaram."""
    B.V2 = True
    crawl = list(B.crawl_items(raw)); rng.shuffle(crawl)
    for path, cat, group, lic, au, url in crawl:
        yield B.to_rgba(path), cat, group, lic, au, url, 'crawl', '', None
    for path, cat, group, lic, au, url in B.superpowers_items(raw):
        a = B.to_rgba(path); k = B.native_scale(a)
        if k > 1: a = a[::k, ::k]
        H, W = a.shape[:2]
        if cat == 'cenario' and (H > 96 or W > 96):
            got = 0
            for _ in range(12):
                if got >= 3: break
                y = rng.randrange(0, max(1, H - 64)); x = rng.randrange(0, max(1, W - 64))
                cr = a[y:y + 64, x:x + 64].copy()
                if B.n_colors(cr) < 6: continue
                yield cr, cat, group, lic, au, url, 'superpowers', '', None; got += 1
            continue
        cs = B.components(a)
        if len(cs) > 1: cs = rng.sample(cs, min(B.FRAMES_PER_SHEET, len(cs)))
        for c in cs: yield c, cat, group, lic, au, url, 'superpowers', '', None
    for a, cat, group, lic, au, url, layers in B.lpc_composites(raw, n=70, rng=rng):
        for row in range(4):
            for col in (0, 4):
                yield a[row * 64:(row + 1) * 64, col * 64:(col + 1) * 64].copy(), cat, group, lic, au, url, 'lpc', '|'.join(layers), None
    magenta = B.wesnoth_magenta(raw)
    B.WES_FRAMES = 64
    for path, cat, group, team in B.wesnoth_items(raw, rng):
        yield B.team_recolor(B.to_rgba(path), magenta, team), cat, group, B.WES_LIC, B.WES_AUTH, B.WES_URL, 'wesnoth', 'time=' + team, None
    for path, cat, group in B.wesnoth_props(raw):
        yield B.to_rgba(path), cat, group, B.WES_LIC, B.WES_AUTH, B.WES_URL, 'wesnoth', '', None
    for path, cat, group in B.cdda_items(raw):
        yield B.to_rgba(path), cat, group, 'CC-BY-SA-3.0', 'CDDA-Tilesets contributors (UltimateCataclysm)', B.CDDA_URL, 'cdda', '', None
    for path, cat, group, lic, au in B.tuxemon_items(raw):
        a = B.to_rgba(path)
        for x0 in (0, 64): yield a[:64, x0:x0 + 64].copy(), cat, group, lic, au, B.TUX_URL, 'tuxemon', '', None
    for a, cat, group, lic, au, url, layers in B.lpc_composites(raw, n=100, rng=rng, heads=B.LPC_ANIMAL_HEADS):
        for row in range(4):
            for col in (0, 4):
                yield a[row * 64:(row + 1) * 64, col * 64:(col + 1) * 64].copy(), cat, group, lic, au, url, 'lpc', '|'.join(layers), None
    from pixely.dataset import fontes_extra as FX
    FX.FRAMES_POR_UNIDADE = 64; FX.FRAMES_FOCO = 64
    for gen in (FX.wesnoth_addons_items(raw_extra, rng, raw_main=raw), FX.crawl_main_items(raw_extra, rng, raw_main=raw), FX.cdda_extra_items(raw_extra, rng)):
        for a, cat, group, lic, au, url, src, modo in gen:
            yield a, cat, group, lic, au, url, src, '', modo

def superpowers_extra(raw, rng):
    """Superpowers: todos os componentes das folhas (o v2 sorteou 6 por folha) e os fundos inteiros como cena opaca."""
    for path, cat, group, lic, au, url in B.superpowers_items(raw):
        a = B.to_rgba(path); k = B.native_scale(a)
        if k > 1: a = a[::k, ::k]
        H, W = a.shape[:2]
        if cat == 'cenario':
            if (a[..., 3] > 0).mean() > 0.98: yield a, cat, group, lic, au, url, 'superpowers', 'fundo inteiro', None, 'cena'
            continue
        for c in B.components(a)[:200]: yield c, cat, group, lic, au, url, 'superpowers', '', None, 'sprite'

# ------------------------------------------------------------------ coleta
def coleta(a):
    from pixely.dataset import fontes_v3 as F3
    rng = random.Random(SEED)
    pool = a.pool; os.makedirs(os.path.join(pool, 'images'), exist_ok=True)
    seen_hash, seen_dh = set(), {}
    rows = []; st = collections.Counter()
    if a.anexar:   # continua um pool existente: só roda os geradores de --so, com dedup contra tudo o que já está nele
        rows = list(csv.DictReader(open(os.path.join(pool, 'pool.csv'))))
        if a.refazer:   # descarta do pool os itens destas fontes (serão coletados de novo)
            fora = set(a.refazer.split(','))
            for r in rows:
                if r['fonte'] in fora and not r['id_v2']:
                    try: os.remove(os.path.join(pool, 'images', r['id'] + '.png'))
                    except FileNotFoundError: pass
            rows = [r for r in rows if r['id_v2'] or r['fonte'] not in fora]
        for r in rows:
            p = os.path.join(a.v2, 'images', r['id_v2'] + '.png') if r['id_v2'] else os.path.join(pool, 'images', r['id'] + '.png')
            c = np.array(Image.open(p).convert('RGBA')); seen_hash.add(key_hash(c)); seen_dh.setdefault(key_dh(c), r['grupo'])
        v2 = []; print('pool carregado', len(rows), flush=True)
    # 1) v2 inteiro: mesmos ids, mesmo split
    else: v2 = list(csv.DictReader(open(os.path.join(a.v2, 'metadata.csv'))))
    for r in v2:
        c = np.array(Image.open(os.path.join(a.v2, 'images', r['id'] + '.png')).convert('RGBA'))
        seen_hash.add(key_hash(c)); seen_dh.setdefault(key_dh(c), r['grupo'])
        tipo = 'cena' if (r['categoria'] == 'cenario' and (c[..., 3] > 0).mean() > 0.98) else ('tile' if r['categoria'] == 'tile' else 'sprite')
        rows.append({**r, 'id': 'v2_' + r['id'], 'tipo': tipo, 'opaco': int((c[..., 3] > 0).mean() > 0.98),
                     'pixel_estrito': pixel_estrito(c, 0.0, tipo), 'versao': V2_VERSAO.get(r['fonte'], ''), 'id_v2': r['id'], 'split': r['split']})
    st['v2'] = len(v2)
    n_ini = len(rows)
    print('v2 carregado', len(v2), flush=True)

    def add(raw_a, cat, group, lic, au, url, source, extra, modo, tipo, versao, binarizado=False):
        semi = 0.0 if binarizado else semi_frac(raw_a)
        x = raw_a if binarizado else binar(raw_a)
        k = B.native_scale(x)
        if k > 1: x = x[::k, ::k]
        c = B.crop(x)
        if c is None: st['vazio'] += 1; return
        h, w = c.shape[:2]; mx = MAX_CENA if tipo == 'cena' else MAX_SPRITE
        if h > mx or w > mx:
            if tipo != 'cena': st['tamanho'] += 1; return
            y0, x0 = (h - min(h, mx)) // 2, (w - min(w, mx)) // 2; c = c[y0:y0 + mx, x0:x0 + mx]; h, w = c.shape[:2]
        if h < 8 or w < 8 or (c[..., 3] > 0).sum() < 40: st['tamanho'] += 1; return
        nc = B.n_colors(c)
        if nc < 3: st['poucas_cores'] += 1; return
        if source in ('wesnoth', 'wesnoth_addons') and not B.sprite_ok(c): st['fragmento'] += 1; return
        est = pixel_estrito(c, semi, tipo)
        if not est: st['nao_estrito'] += 1; return             # item novo: só pixel art estrita entra (o v2 fica, marcado)
        hx = key_hash(c)
        if hx in seen_hash: st['dup_exata'] += 1; return
        dh = key_dh(c)
        if dh in seen_dh and seen_dh[dh] != group: st['dup_dhash'] += 1; return
        seen_hash.add(hx); seen_dh[dh] = group
        iid = f'p{len(rows):06d}'
        while os.path.exists(os.path.join(pool, 'images', iid + '.png')): iid = 'a' + iid
        Image.fromarray(c).save(os.path.join(pool, 'images', iid + '.png'))
        if modo is None:
            modo = B.MODO_FONTE.get(source, 'realista')
            if source == 'wesnoth' and h > 64 and nc >= B.HIPER_MIN_CORES: modo = 'hiper_realista'
        op = int((c[..., 3] > 0).mean() > 0.98)
        if tipo == 'sprite' and op and cat in ('tile', 'cenario'): tipo = 'tile' if cat == 'tile' else 'cena'
        rows.append({'id': iid, 'fonte': source, 'categoria': cat, 'resolucao': B.res_class(h), 'h': h, 'w': w, 'n_cores': nc,
                     'escala_original': k, 'grupo': group, 'licenca': lic, 'autoria': au, 'url': url, 'extra': extra, 'modo': modo,
                     'split': '', 'tipo': tipo, 'opaco': op, 'pixel_estrito': est, 'versao': versao, 'id_v2': ''})
        st['novo_' + source] += 1

    # 2) material do v2 cortado pelos CAPS
    if a.teste or a.anexar: v2gen, spgen = [], []
    else: v2gen, spgen = v2_sem_caps(a.raw, a.raw_extra, rng), superpowers_extra(a.raw, random.Random(SEED + 1))
    for x, cat, group, lic, au, url, src, extra, modo in v2gen:
        tipo = 'tile' if cat == 'tile' else 'sprite'
        add(x, cat, group, lic, au, url, src, extra, modo, tipo, V2_VERSAO.get(src, ''), binarizado=True)
    print('v2 sem caps', dict(st), flush=True)
    rng2 = random.Random(SEED + 1 + (a.lpc_ini if a.anexar else 0))
    for x, cat, group, lic, au, url, src, extra, modo, tipo in spgen:
        add(x, cat, group, lic, au, url, src, extra, modo, tipo, V2_VERSAO['superpowers'], binarizado=True)
    print('superpowers extra', dict(st), flush=True)
    # 3) fontes novas
    gens = [('cdda_v3', lambda: F3.cdda(a.raw_v3, rng2)), ('crawl', lambda: F3.crawl(a.raw_v3, rng2, a.raw)),
            ('wesnoth_v3', lambda: F3.wesnoth(a.raw_v3, rng2, a.raw)), ('tuxemon_mapas', lambda: F3.tuxemon_mapas(a.raw_v3, rng2)),
            ('tuxemon_tiles', lambda: F3.tuxemon_tiles(a.raw_v3, rng2)), ('pixel_dungeon', lambda: F3.pixel_dungeon(a.raw_v3, rng2)),
            ('mindustry', lambda: F3.mindustry(a.raw_v3, rng2)), ('opengfx', lambda: F3.opengfx(a.raw_v3, rng2)),
            ('freeciv', lambda: F3.freeciv(a.raw_v3, rng2)), ('oga', lambda: F3.oga(a.raw_v3, rng2)),
            ('lpc_v3', lambda: F3.lpc_anim(a.raw_v3, rng2, n=a.lpc_n, ini=a.lpc_ini)),
            ('wesnoth_addons_v3', lambda: F3.wesnoth_addons_v3(a.raw_v3, rng2, a.raw))]
    if a.raw_v4:   # fontes do v4 (fontes_v4.py; crawlers contentdb_fetch.py e wesnoth_addons_fetch.py)
        from pixely.dataset import fontes_v4 as F4
        gens += [('contentdb', lambda: F4.contentdb(a.raw_v4, rng2)), ('wesnoth_addons_v4', lambda: F4.wesnoth_addons_v4(a.raw_v4, rng2, a.raw))]
    if a.raw_v5:   # fontes do v5 (fontes_v5.py; fetch_sources_v5.sh e commons_fetch.py)
        from pixely.dataset import fontes_v5 as F5
        gens += [(n, (lambda n=n: getattr(F5, n)(a.raw_v5, rng2))) for n in F5.GERADORES]
    so = set(a.so.split(',')) if a.so else None
    for name, g in gens:
        if so and name not in so: continue
        n0 = len(rows)
        try:
            for d in g():
                add(d['a'], d['cat'], d['grupo'], d['lic'], d['aut'], d['url'], d['fonte'], d.get('extra', ''), d['modo'], d['tipo'], d['versao'])
        except Exception as e:
            import traceback; traceback.print_exc(); st['erro_' + name] += 1
        print(name, len(rows) - n0, dict(st), flush=True)
    with open(os.path.join(pool, 'pool.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS, extrasaction='ignore'); w.writeheader(); w.writerows(rows)
    sp = os.path.join(pool, 'coleta_stats.json')
    old = json.load(open(sp)) if (a.anexar and os.path.exists(sp)) else {}
    for k, v in st.items(): old[k] = old.get(k, 0) + v if a.anexar else v
    json.dump(old, open(sp, 'w'), indent=1)
    print('pool', len(rows))

# ------------------------------------------------------------------ seleção (mistura) e split
# Mistura. O pool tem mais material do que cabe com animal + antropomórfico >= 25% (regra do dono). A seleção:
#  1) mantém o v2 inteiro e TODO item novo de animal, antropomórfico, ui, efeito, cenário e retrato;
#  2) limita cada pacote/fonte por categoria (MAX_POR_FONTE, exceto animal/antropomórfico; pacote do OpenGameArt conta
#     como fonte própria);
#  3) reparte o orçamento restante entre tile, prop, personagem e npc_monstro (proporção ALVO_REL) e, dentro de cada
#     categoria, entre as fontes por "nivelamento" (cada fonte recebe min(disponível, nível)), cortando por grupo
#     embaralhado. O orçamento sai de A+A / 0,25.
MIN_AA = 0.25
TODOS = {'animal', 'antropomorfico', 'ui', 'efeito', 'cenario', 'retrato'}
ALVO_REL = {'tile': 0.34, 'prop': 0.30, 'personagem': 0.19, 'npc_monstro': 0.17}
MAX_POR_FONTE = 4000     # por (fonte-ou-pacote, categoria), fora animal/antropomórfico: lpc-mountains sozinho tinha 20 mil tiles

def fonte_chave(r):
    return 'oga/' + r['url'].rstrip('/').split('/')[-1] if r['fonte'] == 'oga' else r['fonte']

def nivelar(disp, total):
    """disp: {fonte: n}. Devolve {fonte: cota} com soma <= total e cotas niveladas (água enchendo)."""
    if sum(disp.values()) <= total: return dict(disp)
    lo, hi = 0, max(disp.values())
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if sum(min(n, mid) for n in disp.values()) <= total: lo = mid
        else: hi = mid - 1
    return {f: min(n, lo) for f, n in disp.items()}

def seleciona(a):
    rng = random.Random(SEED)
    rows = list(csv.DictReader(open(os.path.join(a.pool, 'pool.csv'))))
    v2 = [r for r in rows if r['id_v2']]; novos = [r for r in rows if not r['id_v2']]
    # ordem: grupos embaralhados (o corte pega grupos inteiros primeiro, não sempre as mesmas pastas)
    por_grupo = collections.OrderedDict()
    for r in novos: por_grupo.setdefault(r['grupo'], []).append(r)
    gs = list(por_grupo); rng.shuffle(gs)
    ordem = [r for g in gs for r in por_grupo[g]]
    # 2) limite por fonte/pacote x categoria
    cnt = collections.Counter(); base = []; cortados = collections.Counter()
    for r in ordem:
        k = (fonte_chave(r), r['categoria'])
        if cnt[k] >= MAX_POR_FONTE and r['categoria'] not in ('animal', 'antropomorfico'): cortados['max_por_fonte'] += 1; continue
        cnt[k] += 1; base.append(r)
    aa = sum(r['categoria'] in ('animal', 'antropomorfico') for r in v2 + base)
    fixos = [r for r in base if r['categoria'] in TODOS]
    v2_outros = sum(r['categoria'] not in ('animal', 'antropomorfico') for r in v2)
    orcamento = int(aa / MIN_AA) - aa - v2_outros - sum(r['categoria'] not in ('animal', 'antropomorfico') for r in fixos)
    keep = list(fixos)
    # cotas por categoria; o que uma categoria não consegue preencher vai para as outras (na mesma proporção)
    disp_cat = {c: sum(r['categoria'] == c for r in base) for c in ALVO_REL}
    alvo = {}; resto = max(0, orcamento); abertas = dict(ALVO_REL)
    while abertas and resto > 0:
        tot = sum(abertas.values()); cheias = {}
        for c, f in abertas.items():
            q = int(resto * f / tot)
            if alvo.get(c, 0) + q >= disp_cat[c]: cheias[c] = disp_cat[c] - alvo.get(c, 0)
        if not cheias:
            for c, f in abertas.items(): alvo[c] = alvo.get(c, 0) + int(resto * f / tot)
            break
        for c, q in cheias.items(): alvo[c] = alvo.get(c, 0) + q; resto -= q; abertas.pop(c)
    for cat in ALVO_REL:
        cand = [r for r in base if r['categoria'] == cat]
        disp = collections.Counter(fonte_chave(r) for r in cand)
        cota = nivelar(disp, alvo.get(cat, 0))
        usado = collections.Counter()
        for r in cand:
            f = fonte_chave(r)
            if usado[f] < cota[f]: usado[f] += 1; keep.append(r)
            else: cortados['mistura_' + cat] += 1
    print(json.dumps({'aa': aa, 'orcamento_tile_prop_pers_npc': orcamento, 'cortados': dict(cortados)}))
    if a.tudo:   # v4: a regra de mistura (A+A >= 25%) vai para o sampler do treino; o dataset guarda todo o pool
        keep = list(ordem); cortados = collections.Counter()
    items = v2 + keep
    # split por grupo: grupos do v2 mantêm o split do v2; grupos novos 70/15/15 estratificado pela categoria dominante
    split_of = {r['grupo']: r['split'] for r in v2}
    if a.split_de:   # v5: grupos que já existiam no dataset anterior mantêm o split dele (teste do v4 continua teste)
        import gzip
        mp = os.path.join(a.split_de, 'metadata.csv')
        fh = open(mp) if os.path.exists(mp) else gzip.open(mp + '.gz', 'rt')
        for r in csv.DictReader(fh): split_of.setdefault(r['grupo'], r['split'])
    groups = collections.OrderedDict()
    for it in keep:
        if it['grupo'] not in split_of: groups.setdefault(it['grupo'], []).append(it)
    by_cat = {}
    for g, its in groups.items():
        c = collections.Counter(i['categoria'] for i in its).most_common(1)[0][0]; by_cat.setdefault(c, []).append(g)
    for cat in sorted(by_cat):
        gl = sorted(by_cat[cat]); rng.shuffle(gl)
        tot = sum(len(groups[g]) for g in gl); acc = 0
        for g in gl:
            frac = acc / max(tot, 1)
            split_of[g] = 'treino' if frac < 0.70 else ('validacao' if frac < 0.85 else 'teste')
            acc += len(groups[g])
        if len(gl) >= 3:
            if not any(split_of[g] == 'validacao' for g in gl): split_of[gl[-2]] = 'validacao'
            if not any(split_of[g] == 'teste' for g in gl): split_of[gl[-1]] = 'teste'
    out = a.out; os.makedirs(os.path.join(out, 'images'), exist_ok=True)
    final = []
    for i, it in enumerate(items):
        nid = f'{i:06d}'
        src = os.path.join(a.v2, 'images', it['id_v2'] + '.png') if it['id_v2'] else os.path.join(a.pool, 'images', it['id'] + '.png')
        dst = os.path.join(out, 'images', nid + '.png')
        if not os.path.exists(dst): shutil.copyfile(src, dst)
        final.append({**it, 'id': nid, 'split': split_of[it['grupo']]})
    with open(os.path.join(out, 'metadata.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=CAMPOS, extrasaction='ignore'); w.writeheader(); w.writerows(final)
    S = {'total': len(final), 'v2': len(v2), 'novos': len(keep), 'pool': len(rows), 'cortados': dict(cortados), 'grupos': len({r['grupo'] for r in final})}
    for key in ('fonte', 'categoria', 'resolucao', 'split', 'modo', 'tipo', 'opaco', 'pixel_estrito'):
        S[key] = dict(collections.Counter(str(r[key]) for r in final).most_common())
    S['licenca'] = dict(collections.Counter(l for r in final for l in r['licenca'].split(';')).most_common())
    def tab(k1, k2): return {x: dict(collections.Counter(str(r[k2]) for r in final if r[k1] == x)) for x in sorted({r[k1] for r in final})}
    S['fonte_x_categoria'] = tab('fonte', 'categoria'); S['categoria_x_split'] = tab('categoria', 'split'); S['fonte_x_opaco'] = tab('fonte', 'opaco')
    S['categoria_x_opaco'] = tab('categoria', 'opaco'); S['tipo_x_split'] = tab('tipo', 'split'); S['modo_x_split'] = tab('modo', 'split')
    S['resolucao_x_split'] = tab('resolucao', 'split')
    an = sum(r['categoria'] in ('animal', 'antropomorfico') for r in final); S['animal_mais_antropomorfico'] = [an, round(an / len(final), 4)]
    json.dump(S, open(os.path.join(out, 'summary.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({k: S[k] for k in ('total', 'v2', 'novos', 'pool', 'cortados', 'grupos', 'categoria', 'tipo', 'opaco', 'split', 'animal_mais_antropomorfico')}, ensure_ascii=False))

def main():
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest='cmd', required=True)
    c = sub.add_parser('coleta'); c.add_argument('raw'); c.add_argument('raw_extra'); c.add_argument('raw_v3'); c.add_argument('pool')
    c.add_argument('--v2', default='data_v2'); c.add_argument('--so', default=''); c.add_argument('--lpc-n', type=int, default=300); c.add_argument('--lpc-ini', type=int, default=0); c.add_argument('--teste', action='store_true')
    c.add_argument('--anexar', action='store_true', help='acrescenta ao pool existente (use com --so)')
    c.add_argument('--raw-v4', default='', help='pasta das fontes do v4 (habilita os geradores contentdb e wesnoth_addons_v4)')
    c.add_argument('--raw-v5', default='', help='pasta das fontes do v5 (habilita os geradores de fontes_v5.GERADORES)')
    c.add_argument('--refazer', default='', help='com --anexar: tira estas fontes do pool antes de coletar')
    s = sub.add_parser('seleciona'); s.add_argument('pool'); s.add_argument('out'); s.add_argument('--v2', default='data_v2')
    s.add_argument('--tudo', action='store_true', help='v4: sem limites de mistura (o balanceamento fica no sampler do treino)')
    s.add_argument('--split-de', default='', help='v5: dataset anterior (metadata.csv ou .gz) cujos grupos mantêm o split')
    a = ap.parse_args()
    coleta(a) if a.cmd == 'coleta' else seleciona(a)

if __name__ == '__main__':
    main()
