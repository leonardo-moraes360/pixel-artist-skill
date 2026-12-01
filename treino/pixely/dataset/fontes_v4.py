"""Fontes novas do dataset pixely v4 (mesmo contrato dos geradores de fontes_v3.py).

- `contentdb(raw_v4, rng)`: pacotes do ContentDB do Luanti (contentdb_fetch.py), só os de media_license aberta e
  ai_disclosure != GENERATED. Texturas de bloco (tile 16×16 etc.), itens/ferramentas (prop), HUD/GUI (ui) e
  partículas (efeito). Peles de personagem/mob (UV de modelo 3D) e fundos de menu ficam de fora: não são sprites.
- `wesnoth_addons_v4(raw_v4, rng, raw_main)`: add-ons do servidor oficial do Wesnoth (wesnoth_addons_fetch.py), pelo
  mesmo pipeline de unidades do v2/v3 (filtro NC/ND por ART_LICENSE, recoloração de time, quadros por unidade).
"""
import os, re, json
import numpy as np
from pixely.dataset.fontes_v3 import load, cover

CDB = 'https://content.luanti.org/packages/'
# caminho que não é sprite: UV de modelo, pele de personagem, fundo de menu, captura de tela, máscara
CDB_FORA = re.compile(r'(^|/)(models?|meshes|skins?|menu|screenshots?|locale|doc|docs|\.git)(/|$)|screenshot|(^|[/_])(character|player|skin)[^/]*\.png$'
                      r'|_mesh|_uv|mask|overlay_?\d*\.png$|_alpha|crack|^.*/header\.png$|^.*/icon\.png$|background|splash|sky_?box|skybox|_sky_|sky\d|'
                      r'(^|/)mobs?_[^/]*\.png$(?<!_inv\.png)(?<!_egg\.png)', re.I)
CDB_UI = re.compile(r'(^|[/_])(gui|hud|formspec|button|btn|icon|icons|inventory_?bg|slot|cursor|crosshair|heart|bubble|hotbar|menu|ui)([/_.]|$)', re.I)
CDB_FX = re.compile(r'(^|[/_])(particle|particles|smoke|spark|flame|fire_?anim|explosion|bubble_?anim|splash|dust|magic|beam|ray)([/_.]|$)', re.I)
CDB_PROP = re.compile(r'(^|[/_])(tool|tools|item|items|craftitem|ingot|lump|food|seed|bucket|sword|pick|axe|shovel|hoe|bow|arrow|potion|book|key|gem|'
                      r'coin|dye|egg|bread|apple|bone|stick|inv|wield|armor|armour|shield|helmet|chestplate|boots|leggings|bottle|flower|sapling|torch|door|sign|chest)([/_.0-9]|$)', re.I)
CDB_ANIMAL = re.compile(r'(^|[/_])(cow|pig|sheep|chicken|horse|wolf|dog|cat|fish|bird|bee|bunny|rabbit|fox|bear|deer|duck|frog|spider|bat|rat|mouse|snake|turtle|parrot|owl|goat|llama|squid)([/_.0-9]|$)', re.I)

def _cdb_cat(rel, a):
    op = cover(a) > 0.98
    if CDB_FX.search(rel): return 'efeito', 'sprite'
    if CDB_UI.search(rel): return 'ui', 'sprite'
    if CDB_ANIMAL.search(rel) and not op: return 'animal', 'sprite'
    if op: return 'tile', 'tile'
    if CDB_PROP.search(rel): return 'prop', 'sprite'
    return 'prop', 'sprite'      # bloco com transparência (planta, vidro, grade), decoração: prop

def _cdb_inteiro(a):
    """Descarta atlas de UV de modelo 3D (várias ilhas desdobradas, nenhuma dominante). Sprite/ícone/tile: uma ilha
    principal (>= 75% da área opaca) ou no máximo 3 ilhas."""
    from scipy import ndimage as ndi
    m = a[..., 3] > 0
    if m.mean() > 0.98: return True
    lab, n = ndi.label(m, structure=np.ones((3, 3)))
    if n <= 3: return True
    areas = np.bincount(lab.ravel())[1:]
    return areas.max() >= 0.75 * areas.sum()

def contentdb(raw, rng, max_por_pacote=1500):
    root = os.path.join(raw, 'contentdb'); man = json.load(open(os.path.join(root, 'manifest.json')))
    for k, m in sorted(man.items()):
        pasta = os.path.join(root, 'pkg', k.replace('/', '__'))
        if not m.get('sha256') or not os.path.isdir(pasta): continue
        fs = []
        for dp, dn, fn in os.walk(pasta):
            dn.sort()
            for f in sorted(fn):
                if not f.lower().endswith('.png'): continue
                rel = os.path.relpath(os.path.join(dp, f), pasta).replace(os.sep, '/')
                if CDB_FORA.search(rel): continue
                if m['type'] != 'txp' and '/textures/' not in '/' + rel.lower(): continue
                fs.append(rel)
        rng.shuffle(fs)
        for rel in fs[:max_por_pacote]:
            try: a = load(os.path.join(pasta, rel))
            except Exception: continue
            H, W = a.shape[:2]
            if H > 256 or W > 256: continue
            if H > 2 * W and H % W == 0 and W >= 8:     # animação vertical (frames empilhados): primeiro quadro
                a = a[:W]
            if not _cdb_inteiro(a): continue
            cat, tipo = _cdb_cat(rel, a)
            sub = rel.split('/')[0] if m['type'] in ('game', 'txp') and '/' in rel else ''
            yield dict(a=a, cat=cat, grupo=f'contentdb/{k}', lic=m['media_license'], aut=', '.join([m['author']] + [x for x in (m.get('maintainers') or []) if x != m['author']]) + ' e contribuidores (ver créditos do pacote)',
                       url=CDB + k + '/', versao=f"release {m.get('baixado_release')}:{m['sha256'][:12]}", fonte='contentdb', modo=None, tipo=tipo,
                       extra=(m['type'] + (('/' + sub) if sub else '') + ('; ai_disclosure=' + m['ai_disclosure'] if m.get('ai_disclosure') not in (None, 'NONE') else '')))

def wesnoth_addons_v4(raw, rng, raw_main):
    from pixely.dataset import fontes_extra as FX
    root = os.path.join(raw, 'wes_addons'); man = json.load(open(os.path.join(root, 'manifest.json')))
    por_pasta = {m['pasta']: m for m in man.values() if m.get('pasta') and m.get('pngs')}
    old = (FX.WES_ADDONS, FX.FRAMES_POR_UNIDADE, FX.FRAMES_FOCO)
    FX.WES_ADDONS = {p: ('', 'GPL-2.0-or-later', f"{m['autor']} (add-on {m['nome']} {m['versao_addon']})") for p, m in por_pasta.items()}
    FX.FRAMES_POR_UNIDADE = 32; FX.FRAMES_FOCO = 64
    try:
        for c, cat, g, lic, auth, url, src, modo in FX.wesnoth_addons_items(root, rng, raw_main=raw_main):
            m = por_pasta['wes_' + g.split('/')[1]]
            yield dict(a=c, cat=cat, grupo='v4/' + g, lic=lic, aut=auth, url=m['url'], versao=m['sha256'][:12], fonte='wesnoth_addons',
                       modo=modo, tipo='sprite', extra='servidor de add-ons ' + m['serie'])
    finally:
        FX.WES_ADDONS, FX.FRAMES_POR_UNIDADE, FX.FRAMES_FOCO = old
