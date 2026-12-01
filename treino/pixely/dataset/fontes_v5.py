"""Fontes novas do dataset pixely v5 (mesmo contrato dos geradores de fontes_v3.py / fontes_v4.py).

Três focos: personagens de várias raças, cenas opacas (mapas Tiled renderizados) e animações (quadros de folhas de
sprite, com a animação e o índice do quadro na coluna `extra` e todos os quadros de um personagem no mesmo grupo).

Repositórios em `raw_v5/git/<nome>` (fetch_sources_v5.sh, commits fixados antes de 2023-01-01) e arquivos do
Wikimedia Commons em `raw_v5/commons` (commons_fetch.py). A licença é lida POR ARQUIVO sempre que o projeto a publica
(Stendhal, The Mana World, Evol, Moubootaur Legends, Source of Tales, Crossfire, Commons). Arquivo sem licença
conhecida ou com licença fora da política (NC, ND, '???') fica de fora.

Geradores (todos `g(raw_v5, rng)`):
  stendhal / stendhal_mapas, mana (tmwa, evol, tmw2, sourceoftales) / mana_mapas, browserquest / browserquest_mapa,
  remixed / remixed_mapas, crossfire, commons.
"""
import os, re, json, glob, fnmatch, collections

GERADORES = ['stendhal', 'stendhal_mapas', 'mana', 'mana_mapas', 'browserquest', 'browserquest_mapa', 'remixed', 'remixed_mapas',
             'crossfire', 'solarus', 'solarus_mapas', 'commons']
import xml.etree.ElementTree as ET
import numpy as np
from PIL import Image
from pixely.dataset.fontes_v3 import load, cover, _layer_gids as _gids_v3

# ============================================================== licenças
_NAO_LIVRE = re.compile(r'(?<![a-z])(nc|nd|non-?commercial|no-?deriv\w*)(?![a-z])', re.I)

def lic_norm(s):
    """Texto de licença (uma ou várias, separadas por vírgula, ';', '/', 'or', 'and') -> lista SPDX aceita pela
    política do pixely, ou None (desconhecida, '???', NC/ND). Várias licenças = o arquivo pode ser usado sob qualquer
    uma (todas as aceitas vão para a coluna `licenca`)."""
    if not s or '?' in s or _NAO_LIVRE.search(s): return None
    t = s.strip().lower().replace('_', '-')
    out = []; fam = None
    for tok in re.split(r'\s*(?:,|;|\bor\b|\band\b|\+|&)\s*|\s*/\s*(?![0-9.]+\b)', t):
        tok = tok.strip(' .()[]')
        if not tok: continue
        for part in re.split(r'\s*/\s*', tok):           # "cc by 3.0/4.0"
            v = re.search(r'(\d\.\d)', part); v = v.group(1) if v else None
            p = part
            if re.fullmatch(r'v?\d(\.\d)?', p) and fam: p = fam + ' ' + p
            if re.search(r'cc0|cc-?zero|public domain dedication|cc-?pd', p): x = 'CC0-1.0'; fam = None
            elif re.search(r'oga[ -]?by', p): x = 'OGA-BY-3.0'; fam = 'oga-by'
            elif re.search(r'(cc|creative commons)[ -]*(attribution[ -]*share[ -]*alike|by[ -]*sa)|^by-sa', p):
                x = f"CC-BY-SA-{v or '3.0'}"; fam = 'cc by-sa'
            elif re.search(r'(cc|creative commons)[ -]*(attribution|by)\b|^cc[ -]?by$|^cc-by', p):
                x = f"CC-BY-{v or '3.0'}"; fam = 'cc by'
            elif re.search(r'\bagpl', p): x = 'AGPL-3.0'; fam = None
            elif re.search(r'\blgpl', p): x = f"LGPL-{v or '2.1'}"; fam = None
            elif re.search(r'\bgpl|gnu general public', p):
                n = re.search(r'gpl[ -]*v?\.?\s*(\d)|version\s*(\d)', p)
                n = (n.group(1) or n.group(2)) if n else '2'
                x = f'GPL-{n}.0' + ('-or-later' if re.search(r'later|\+|or-later', p) else ''); fam = None
            elif re.fullmatch(r'(the )?mit( license)?|expat', p): x = 'MIT'
            elif re.search(r'unlicense', p): x = 'Unlicense'
            elif re.search(r'0bsd', p): x = '0BSD'
            elif re.search(r'wtfpl', p): x = 'WTFPL'
            elif re.search(r'apache', p): x = 'Apache-2.0'
            elif re.search(r'\bbsd\b', p): x = 'BSD-3-Clause' if '3' in p else ('BSD-2-Clause' if '2' in p else 'BSD-3-Clause')
            elif re.search(r'\bzlib\b', p): x = 'Zlib'
            elif re.search(r'\bisc\b', p): x = 'ISC'
            elif re.search(r'\bmpl\b', p): x = 'MPL-2.0'
            elif re.search(r'\beupl\b', p): x = 'EUPL-1.2'
            else: continue
            if x not in out: out.append(x)
    return out or None

# ============================================================== utilidades de folha / quadros
def quadros(a, fw, fh):
    """Índice -> quadro (linha a linha) de uma folha com células fw x fh."""
    H, W = a.shape[:2]; cols = max(W // fw, 1); rows = H // fh
    return {r * cols + c: a[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw] for r in range(rows) for c in range(cols)}

_DIR = {'down': 'frente', 'baixo': 'frente', 's': 'frente', 'south': 'frente', 'up': 'costas', 'cima': 'costas', 'n': 'costas', 'north': 'costas',
        'left': 'esquerda', 'esquerda': 'esquerda', 'w': 'esquerda', 'west': 'esquerda', 'right': 'direita', 'direita': 'direita', 'e': 'direita', 'east': 'direita'}

def dir_norm(d):
    """Direção do quadro no vocabulário do dataset: frente (virado para a câmera/baixo), costas, esquerda, direita;
    diagonais viram frente_esquerda, costas_direita etc.; sem direção = 'unica'."""
    d = (d or '').lower().replace('-', '').replace('_', '')
    if d in _DIR: return _DIR[d]
    for a, b in (('down', 'frente'), ('up', 'costas')):
        if d.startswith(a) and d[len(a):] in ('left', 'right'): return b + '_' + _DIR[d[len(a):]]
    return 'unica' if d in ('', 'default', 'none') else d

def _vazio(c): return c is None or c.size == 0 or (c[..., 3] > 0).sum() < 12

# classificação por nome (mesma regra dos add-ons do Wesnoth, fontes_extra.WES_REGRAS); em pasta de monstro o padrão
# 'personagem' vira 'npc_monstro', a não ser que o nome seja de pessoa/raça jogável
_PESSOA = re.compile(r'(?<![a-z])(human|man|woman|men|women|boy|girl|kid|child|lady|lord|king|queen|prince|princess|knight|warrior|soldier|guard|'
                     r'bandit|thief|pirate|wizard|witch|mage|sorcer\w*|priest\w*|monk|nun|archer|hunter|ranger|farmer|merchant|villager|'
                     r'elf|elves|elven|elvish|dwarf|dwarves|dwarven|gnome|halfling|hobbit|orc|orcs|orcish|goblin|goblins|amazon\w*|barbarian|'
                     r'assassin|ninja|samurai|viking|cleric|paladin|druid|shaman|necromancer|chief|captain|sailor|miner|smith|blacksmith|npc|player)'
                     r'(?![a-z])', re.I)

def cat_nome(rel, monstro=False):
    from pixely.dataset import fontes_extra as FX
    s = rel.lower().replace('_', '-').replace(' ', '-')
    cat = next(c for rx, c in FX.WES_REGRAS if re.search(rx, s))
    if cat == 'personagem' and monstro and not _PESSOA.search(s.replace('-', ' ')): cat = 'npc_monstro'
    return cat

# ============================================================== renderizador de mapas Tiled (genérico)
def _layer_gids(layer, W, H):
    """csv/base64 (fontes_v3) ou o formato XML antigo (<tile gid=.../> por célula)."""
    g = _gids_v3(layer, W, H)
    if g is not None: return g
    d = layer.find('data')
    if d is None or d.get('encoding'): return None
    ts = d.findall('tile')
    if len(ts) != W * H: return None
    return np.array([int(t.get('gid') or 0) for t in ts], np.uint64).reshape(H, W)

_CAMADA_FORA = re.compile(r'collision|colis|protect|height|walk|block|logic|meta|object|portal|spawn|zone|trigger|hidden|debug|'
                          r'^col$|^coll|^obs', re.I)

# tileset de lógica do editor (colisão, portais, marcadores, cores de teste): nunca é desenhado no jogo
_TS_FORA = re.compile(r'logic|placehold|plain_colou?rs|collision|editor|marker|walkab|blocking|/meta|debug', re.I)

def _tilesets(mp, root, cache):
    """Lista [(firstgid, ts)] com ts = {'tw','th','img','cols','imgs'(coleção de imagens), 'tid'}."""
    out = []
    for ts in root.findall('tileset'):
        first = int(ts.get('firstgid')); node = ts; base = os.path.dirname(mp)
        src = ts.get('source')
        if src:
            p = os.path.normpath(os.path.join(base, src))
            if p not in cache:
                try: cache[p] = ET.parse(p).getroot()
                except Exception: cache[p] = None
            node = cache[p]; base = os.path.dirname(p)
            if node is None: out.append((first, None)); continue
        tw, th = int(node.get('tilewidth')), int(node.get('tileheight'))
        img = node.find('image'); d = {'tw': tw, 'th': th, 'img': None, 'cols': int(node.get('columns') or 0), 'imgs': {},
                                      'sp': int(node.get('spacing') or 0), 'mg': int(node.get('margin') or 0)}
        if img is not None:
            d['img'] = os.path.normpath(os.path.join(base, img.get('source').split('|')[0]))
        else:
            for t in node.findall('tile'):
                im = t.find('image')
                if im is not None: d['imgs'][int(t.get('id'))] = os.path.normpath(os.path.join(base, im.get('source')))
        out.append((first, d))
    out.sort(key=lambda x: x[0])
    return out

def _img(cache, p):
    k = ('img', p)
    if k not in cache:
        try: cache[k] = load(p)
        except Exception: cache[k] = None
    return cache[k]

def _tile(cache, ts, lid):
    """Recorte RGBA do tile local `lid` (ou None)."""
    if ts['img']:
        im = _img(cache, ts['img'])
        if im is None: return None
        tw, th, sp, mg = ts['tw'], ts['th'], ts['sp'], ts['mg']
        cols = ts['cols'] or max((im.shape[1] - 2 * mg + sp) // (tw + sp), 1)
        sy, sx = mg + (lid // cols) * (th + sp), mg + (lid % cols) * (tw + sp)
        t = im[sy:sy + th, sx:sx + tw]
        return t if t.shape[0] == th and t.shape[1] == tw else None
    p = ts['imgs'].get(lid)
    return _img(cache, p) if p else None

def mapa_janelas(mp, lic_of, rng, win_px=256, max_win=12, max_cor=0.35, cache=None, min_sig=8, max_vazio=0.08, max_tent=60):
    """Renderiza janelas opacas de um mapa Tiled ortogonal. `lic_of(caminho_png) -> (lista_licencas, autoria) | None`.
    Uma janela só sai se TODO tile de TODA camada visível que cai nela vier de tileset com licença aceita, se ficar
    100% opaca e se nenhuma cor cobrir mais de `max_cor` dela. Tiles mais altos/largos que a grade (árvores, casas) são
    desenhados ancorados no canto inferior esquerdo, como no Tiled. Janelas sem sobreposição, até `max_win` por mapa.
    Devolve [(img, (x, y) em tiles, licencas, autorias)]."""
    cache = {} if cache is None else cache
    try: root = ET.parse(mp).getroot()
    except Exception: return []
    if root.get('orientation', 'orthogonal') != 'orthogonal' or root.get('infinite') == '1': return []
    W, H, tw, th = (int(root.get(k)) for k in ('width', 'height', 'tilewidth', 'tileheight'))
    win = max(4, win_px // tw); winh = max(4, win_px // th)
    if W < win or H < winh: return []
    tss = _tilesets(mp, root, cache)
    if not tss: return []
    firsts = np.array([f for f, _ in tss], np.int64)
    # licença de cada tileset
    tlic = []
    for f, ts in tss:
        if ts is None or (ts['img'] and _TS_FORA.search(ts['img'])): tlic.append(None); continue
        if ts['img']: tlic.append(lic_of(ts['img']) if os.path.exists(ts['img']) else None)
        else:
            ls = [lic_of(p) for p in ts['imgs'].values() if os.path.exists(p)]
            tlic.append(None if (not ls or any(l is None for l in ls)) else (sorted({x for l in ls for x in l[0]}), '; '.join(sorted({l[1] for l in ls}))[:300]))
    layers = []
    for l in root.iter('layer'):
        if l.get('visible') == '0' or _CAMADA_FORA.search(l.get('name') or ''): continue
        if float(l.get('opacity') or 1) < 0.99: continue
        g = _layer_gids(l, W, H)
        if g is not None: layers.append(g)
    if not layers: return []
    bad = np.zeros((H, W), bool); covered = np.zeros((H, W), bool)
    for L in layers:
        gid = (L & 0x1FFFFFFF).astype(np.int64); ne = gid > 0; covered |= ne
        idx = np.clip(np.searchsorted(firsts, gid, side='right') - 1, 0, len(tss) - 1)
        for i, (f, ts) in enumerate(tss):
            m = ne & (idx == i)
            if not m.any(): continue
            if tlic[i] is None or ts is None: b = m.copy()
            else: b = np.zeros_like(m)
            # tile maior que a grade invade células acima/à direita: a marca de "ruim" também
            if ts is not None and b.any():
                ky = max(1, -(-ts['th'] // th)); kx = max(1, -(-ts['tw'] // tw))
                bb = b.copy()
                for dy in range(ky):
                    for dx in range(kx):
                        bb[:H - dy, dx:] |= b[dy:, :W - dx]
                b = bb
            bad |= b
    ok = covered & ~bad
    # integral para testar janelas inteiras
    S = np.pad(ok.astype(np.int32), ((1, 0), (1, 0))).cumsum(0).cumsum(1)
    cand = [(y, x) for y in range(0, H - winh + 1, 2) for x in range(0, W - win + 1, 2)
            if S[y + winh, x + win] - S[y, x + win] - S[y + winh, x] + S[y, x] == win * winh]
    # estrutura: assinatura da célula = pilha de gids de todas as camadas. Janela só de chão (grama, água, areia
    # texturizada) tem poucas assinaturas e uma dominante; exige >= min_sig distintas e a dominante <= 55% das células.
    sig = np.zeros((H, W), np.uint64)
    for L in layers: sig = sig * np.uint64(1000003) + L.astype(np.uint64)
    pont = []
    for (y, x) in cand:
        _, cnt = np.unique(sig[y:y + winh, x:x + win], return_counts=True)
        if len(cnt) >= min_sig and cnt.max() <= 0.55 * cnt.sum(): pont.append((len(cnt) + rng.random(), y, x))
    pont.sort(reverse=True)
    cand = [(y, x) for _, y, x in pont]
    taken = np.zeros((H, W), bool); out = []
    maxh = max([ts['th'] for _, ts in tss if ts] + [th]); extra = -(-maxh // th)
    tent = 0
    for (y, x) in cand:
        if len(out) >= max_win or tent >= max_tent: break
        if taken[y:y + winh, x:x + win].any(): continue
        tent += 1
        img = np.zeros((winh * th, win * tw, 4), np.uint8); usados = set()
        for L in layers:
            for yy in range(y, min(H, y + winh + extra)):
                for xx in range(max(0, x - 4), x + win):
                    g = int(L[yy, xx]); gid = g & 0x1FFFFFFF
                    if not gid: continue
                    i = int(np.searchsorted(firsts, gid, side='right') - 1); f, ts = tss[i]
                    if ts is None or tlic[i] is None: continue
                    t = _tile(cache, ts, gid - f)
                    if t is None: continue
                    if g & 0x20000000: t = t.transpose(1, 0, 2)
                    if g & 0x80000000: t = t[:, ::-1]
                    if g & 0x40000000: t = t[::-1]
                    py = (yy - y + 1) * th - t.shape[0]; px = (xx - x) * tw
                    y0, x0 = max(py, 0), max(px, 0); y1, x1 = min(py + t.shape[0], img.shape[0]), min(px + t.shape[1], img.shape[1])
                    if y1 <= y0 or x1 <= x0: continue
                    src = t[y0 - py:y1 - py, x0 - px:x1 - px]; dst = img[y0:y1, x0:x1]
                    al = src[..., 3:4].astype(np.float32) / 255
                    dst[..., :3] = (src[..., :3] * al + dst[..., :3] * (1 - al) + 0.5).astype(np.uint8)
                    dst[..., 3] = np.maximum(dst[..., 3], src[..., 3]); usados.add(i)
        if (img[..., 3] < 255).any(): continue
        _, cnt = np.unique(img[..., :3].reshape(-1, 3), axis=0, return_counts=True)
        if cnt.max() > max_cor * cnt.sum(): continue
        if (img[..., :3].max(-1) < 40).mean() > max_vazio: continue        # vazio preto de caverna / fora do mapa
        taken[y:y + winh, x:x + win] = True
        lics = sorted({l for i in usados for l in tlic[i][0]}); auts = sorted({tlic[i][1] for i in usados})
        out.append((img, (x, y), lics, auts))
    return out

def cena_informativa(img, cel=16, min_blocos=4, max_dom=0.7):
    """Recorte de mapa com conteúdo: a cor média de cada bloco cel x cel, quantizada, precisa ter >= min_blocos valores
    distintos e o valor dominante <= max_dom dos blocos (chão liso texturizado, só grama ou só areia não passa)."""
    H, W = img.shape[:2]; c = cel if (H % cel == 0 and W % cel == 0) else 8
    m = img[..., :3].reshape(H // c, c, W // c, c, 3).mean(axis=(1, 3))
    q = (m // 24).astype(np.int32).reshape(-1, 3)
    _, cnt = np.unique(q, axis=0, return_counts=True)
    return len(cnt) >= min_blocos and cnt.max() <= max_dom * cnt.sum()

def cena_partes(img, max_cores=512):
    """Janela de mapa -> [(recorte, sufixo)]. Entra inteira se tiver <= max_cores cores (limite de pixel art estrita
    para cena no build); senão, entram os quadrantes de metade do lado que passam no limite e ainda têm estrutura
    (>= 4 blocos 16x16 distintos, nenhuma cor > 35%, pouco vazio escuro)."""
    def ncor(a): return len(np.unique(a[..., :3].reshape(-1, 3), axis=0))
    if ncor(img) <= max_cores: return [(img, '')] if cena_informativa(img) else []
    H, W = img.shape[:2]; h, w = H // 2, W // 2; out = []
    for qy in range(2):
        for qx in range(2):
            q = img[qy * h:(qy + 1) * h, qx * w:(qx + 1) * w]
            if ncor(q) > max_cores: continue
            _, cnt = np.unique(q[..., :3].reshape(-1, 3), axis=0, return_counts=True)
            if cnt.max() > 0.35 * cnt.sum() or (q[..., :3].max(-1) < 40).mean() > 0.08: continue
            c = 16 if h % 16 == 0 else 8
            bl = q.reshape(h // c, c, w // c, c, 4).transpose(0, 2, 1, 3, 4).reshape(-1, c * c * 4)
            if len(np.unique(bl, axis=0)) < 4 or not cena_informativa(q): continue
            out.append((q.copy(), f';quadrante={qx},{qy}'))
    return out

# ============================================================== Stendhal (GPL-2+, licença por arquivo em doc/sources)
STD_URL, STD_SHA = 'https://github.com/arianne/stendhal', '008c251d4792c72a4de598ac6dacf32bc8139ab9'
STD_CAT = {**{k: 'personagem' for k in ('human', 'human_blordrough', 'amazon', 'albino_elf', 'elf', 'dark_elf', 'dwarf', 'gnome', 'goblin',
                                         'orc', 'fairy', 'giant_human', 'northpole')},
           **{k: 'antropomorfico' for k in ('frogman', 'ratfolk', 'sheepman', 'minotaur', 'kobold', 'hybrid')},
           **{k: 'npc_monstro' for k in ('undead', 'demon', 'chaos', 'elemental', 'elemental_legendary', 'golem', 'giant', 'troll', 'ogre',
                                          'mummy', 'vampire', 'slime', 'beholder', 'gargoyle', 'ent', 'angel', 'mythical_being', 'oni',
                                          'madaram', 'mutant')},
           **{k: 'animal' for k in ('animal', 'farm_animal', 'fowl', 'giant_animal', 'huge_animal', 'insect', 'rodent', 'spider', 'dragon',
                                     'mythical_animal')}}

def _std_lic(root):
    """{(secao, padrao): (licencas, autoria)} de doc/sources/graphics-*.txt. Linhas com '???' na licença ficam None."""
    tab = {}
    for f in sorted(glob.glob(os.path.join(root, 'doc', 'sources', 'graphics-*.txt'))):
        sec = None
        for line in open(f, errors='replace'):
            line = line.rstrip('\n')
            if re.match(r'^[A-Za-z0-9_./ -]+/$', line.strip()) and not line.startswith(' '): sec = line.strip(); continue
            m = re.match(r'^(\S+)\s+(.+)$', line)
            if not (m and sec) or line.startswith('#'): continue
            pat, resto = m.groups(); campos = [c.strip() for c in resto.split(';')]
            lic, aut = None, []
            for i, c in enumerate(campos):
                if '???' in c and i > 0 and not aut: break
                l = lic_norm(c) if re.search(r'cc|gpl|oga|mit|bsd|public|apache|zlib|wtfpl|unlicense|\?\?\?', c, re.I) else None
                if l or '???' in c and i == len(aut):
                    lic = l; break
                aut.append(c)
            tab[(sec, pat)] = (lic, ', '.join(a for a in aut if a and '???' not in a)) if lic else None
    return tab

def _std_busca(tab, secoes, nome):
    for sec in secoes:
        for (s, pat), v in tab.items():
            if s != sec: continue
            if fnmatch.fnmatch(nome, pat) or fnmatch.fnmatch(nome, pat + '.*') or fnmatch.fnmatch(os.path.splitext(nome)[0], pat): return v, True
    return None, False

def _std_secoes(rel):
    d = os.path.dirname(rel) + '/'
    out = [d]
    m = re.match(r'data/sprites/monsters/(.*)', d)
    if m: out.append('data/sprites/entity/' + m.group(1))
    m = re.match(r'data/sprites/npc/(.*)', d)
    if m: out.append('data/sprites/entity/' + m.group(1))
    return out

def stendhal(raw, rng):
    """NPCs e monstros (folha 3 x 4: 3 quadros de andar por direção, linhas cima/direita/baixo/esquerda). Grupo = o
    arquivo do personagem: os 12 quadros ficam no mesmo split."""
    root = os.path.join(raw, 'git', 'stendhal'); tab = _std_lic(root)
    dirs = ('cima', 'direita', 'baixo', 'esquerda'); st = collections.Counter()
    for top in ('monsters', 'npc'):
        for p in sorted(glob.glob(os.path.join(root, 'data', 'sprites', top, '**', '*.png'), recursive=True)):
            rel = os.path.relpath(p, root).replace(os.sep, '/')
            v, achou = _std_busca(tab, _std_secoes(rel), os.path.basename(p))
            if not v: st['sem_licenca' if not achou else 'licenca_fora'] += 1; continue
            a = load(p); H, W = a.shape[:2]
            if W % 3 or H % 4: st['formato'] += 1; continue
            fw, fh = W // 3, H // 4
            if fw > 256 or fh > 256: st['grande'] += 1; continue
            sub = rel.split('/')[3] if top == 'monsters' and rel.count('/') >= 4 else ''
            nome = os.path.splitext(os.path.basename(p))[0]
            if top == 'monsters': cat = STD_CAT.get(sub) or cat_nome(sub + '/' + nome, monstro=True)
            elif sub == 'animal' or '/animal/' in rel: cat = 'animal'
            else: cat = cat_nome(nome)
            if top == 'monsters' and sub in ('reptile', 'mutant', 'hybrid', 'misc', 'other'): cat = cat_nome(nome, monstro=True)
            lic, aut = v
            for r in range(4):
                for c in range(3):
                    fr = a[r * fh:(r + 1) * fh, c * fw:(c + 1) * fw]
                    if _vazio(fr): continue
                    yield dict(a=fr, cat=cat, grupo='stendhal/' + nome, lic=';'.join(lic), aut=(aut or 'Stendhal contributors')[:500],
                               url=STD_URL, versao=STD_SHA, fonte='stendhal', modo='chibi', tipo='sprite',
                               extra=f'anim=andar;dir={dir_norm(dirs[r])};quadro={c};folha={rel}')
    print('stendhal', dict(st), flush=True)

def _lic_of_std(root, tab):
    memo = {}
    def f(p):
        if p in memo: return memo[p]
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        v, _ = _std_busca(tab, [os.path.dirname(rel) + '/'], os.path.basename(p))
        memo[p] = (v[0], v[1] or 'Stendhal contributors') if v else None
        return memo[p]
    return f

def stendhal_mapas(raw, rng):
    root = os.path.join(raw, 'git', 'stendhal'); tab = _std_lic(root); lic_of = _lic_of_std(root, tab); cache = {}
    for mp in sorted(glob.glob(os.path.join(root, 'tiled', '**', '*.tmx'), recursive=True)):
        rel = os.path.relpath(mp, root).replace(os.sep, '/')
        if 'template' in rel or '/tileset/' in rel: continue
        for img, (x, y), lics, auts in mapa_janelas(mp, lic_of, rng, cache=cache):

            for parte, suf in cena_partes(img):
                yield dict(a=parte, cat='cenario', grupo='stendhal/mapa/' + os.path.dirname(rel), lic=';'.join(lics), aut='; '.join(auts)[:500],
                       url=STD_URL, versao=STD_SHA, fonte='stendhal', modo='chibi', tipo='cena', extra=f'mapa={rel};janela={x},{y}' + suf)
        if len(cache) > 400: cache.clear()

# ============================================================== família ManaPlus: TMW, Evol, Moubootaur Legends, Source of Tales
MANA = {
    'tmwa': ('https://github.com/themanaworld/tmwa-client-data', '85390d339df51a7968075098ca4424c2a3902ce9', 'The Mana World'),
    'evol': ('https://gitlab.com/evol/clientdata', '00c5719808872ca7dc6459fb7c45a1f1ac2ea183', 'Evol Online'),
    'tmw2': ('https://gitlab.com/TMW2/clientdata', '9e151abe45637a945f2f39a9a93aafd3a8dc8d60', 'Moubootaur Legends (TMW2)'),
    'sourceoftales': ('https://gitlab.com/tales/sourceoftales', '516b33a3b51741d8b2c10696d78f8982567c8ecc', 'Source of Tales'),
}

def _mana_lic(repo, root):
    """Tabela caminho -> (licencas, autoria) e licença padrão (None = arquivo não listado fica de fora)."""
    tab = {}; padrao = None
    if repo == 'tmwa':
        fora = {l.split('Missing license for ', 1)[1].strip() for l in open(os.path.join(root, 'license-missing'), errors='replace') if 'Missing license for' in l}
        for line in open(os.path.join(root, 'license.md'), errors='replace'):
            m = re.match(r'^`([^`]+)`\s*\|\s*([^|]*)\|\s*([^|]+)$', line.strip())
            if not m or m.group(1) in fora: continue
            l = lic_norm(m.group(3))
            if l: tab[m.group(1)] = (l, re.sub(r':grey_question:', 'desconhecido', m.group(2)).strip(' ,'))
    elif repo in ('evol', 'tmw2'):
        for line in open(os.path.join(root, 'LICENSE'), errors='replace'):
            m = re.match(r'^\s+(\S+\.(?:png|xml|tmx|tsx))\s+\((.*?)\)\s+\((.*?)\)\s*(?:\((.*?)\))?', line)
            if not m: continue
            l = lic_norm(m.group(3))
            if l: tab[m.group(1)] = (l, m.group(2) + ('' if (m.group(4) or '-') == '-' else f' (com {m.group(4)})'))
            else: tab[m.group(1)] = None
        if repo == 'tmw2': padrao = (['GPL-3.0'], 'Moubootaur Legends contributors (não listado no LICENSE: GPL-3 por padrão)')
    else:   # Source of Tales: AUTHORS.txt (AUTOR  LICENÇA  ARQUIVO); não listado = CC-BY-SA-3.0 + GPL-3 (COPYING.txt)
        for line in open(os.path.join(root, 'AUTHORS.txt'), errors='replace'):
            m = re.match(r'^(\S.*?)\s{2,}(\S.*?)\s{2,}(\S+\.png)\s*$', line)
            if not m: continue
            l = lic_norm(m.group(2))
            tab[m.group(3)] = (l, m.group(1)) if l else None
        padrao = (['CC-BY-SA-3.0', 'GPL-3.0'], 'Source of Tales contributors (ver AUTHORS.txt)')
    return tab, padrao

def _mana_lic_of(repo, root):
    tab, padrao = _mana_lic(repo, root)
    nomes = collections.defaultdict(list)
    for k in tab: nomes[os.path.basename(k)].append(k)
    def f(p):
        rel = os.path.relpath(p, root).replace(os.sep, '/')
        if rel in tab: return tab[rel]
        cand = [k for k in nomes.get(os.path.basename(rel), []) if rel.endswith(k) or k.endswith(rel.split('/', 1)[-1])]
        if len(cand) == 1: return tab[cand[0]]
        return padrao
    return f

def _mana_xml(x, base, prof=0):
    """Raiz do XML com os <include file=...> resolvidos (caminho relativo à pasta de sprites)."""
    try: r = ET.parse(x).getroot()
    except Exception: return None
    for inc in list(r.findall('include')):
        f = inc.get('file')
        if not f or prof > 3: continue
        sub = _mana_xml(os.path.join(base, f.split('|')[0]), base, prof + 1)
        if sub is None: continue
        nomes = {i.get('name') for i in r.findall('imageset')}
        for ch in sub:
            if ch.tag == 'imageset' and ch.get('name') in nomes: continue
            r.append(ch)
    return r

def _mana_frames(x, base):
    """XML de sprite ManaPlus -> (src, w, h, [(acao, direcao, indice), ...])."""
    r = _mana_xml(x, base)
    if r is None: return []
    sets = {}
    for i in r.findall('imageset'):
        sets.setdefault(i.get('name'), (i.get('src', '').split('|')[0], int(i.get('width') or 0), int(i.get('height') or 0)))
    out = collections.OrderedDict()
    for act in r.findall('action'):
        iset = sets.get(act.get('imageset'))
        if not iset or not iset[1]: continue
        for an in act.findall('animation'):
            d = an.get('direction') or 'default'
            for ch in an:
                if ch.tag == 'frame' and ch.get('index') is not None: ids = [int(ch.get('index'))]
                elif ch.tag == 'sequence' and ch.get('start') is not None:
                    s, e = int(ch.get('start')), int(ch.get('end') or ch.get('start')); ids = list(range(s, e + 1)) if e >= s else []
                elif ch.tag == 'sequence' and ch.get('value'):
                    ids = []
                    for part in ch.get('value').split(','):
                        part = part.strip()
                        if '-' in part:
                            a_, b_ = part.split('-', 1)
                            if a_.isdigit() and b_.isdigit(): ids += list(range(int(a_), int(b_) + 1))
                        elif part.isdigit(): ids.append(int(part))
                else: continue
                for k, i in enumerate(ids):
                    out.setdefault((iset, i), (act.get('name') or 'acao', d, k))
    return [(k[0], k[1], v) for k, v in out.items()]

_MANA_ACAO = {'stand': 'parado', 'walk': 'andar', 'attack': 'ataque', 'dead': 'morte', 'die': 'morte', 'sit': 'sentado', 'hurt': 'dano',
              'spawn': 'surgir', 'cast': 'magia', 'shoot': 'tiro'}

def mana(raw, rng, max_quadros=64):
    """Monstros, NPCs e raças jogáveis (corpo base) dos clientes ManaPlus. O XML do sprite dá o tamanho do quadro e a
    sequência de cada ação/direção. Grupo = nome do PNG (mesmo personagem nos quatro jogos = um grupo só)."""
    for repo, (url, sha, jogo) in MANA.items():
        root = os.path.join(raw, 'git', repo)
        if not os.path.isdir(root): continue
        lic_of = _mana_lic_of(repo, root); st = collections.Counter()
        base = os.path.join(root, 'sprites') if repo == 'sourceoftales' else os.path.join(root, 'graphics', 'sprites')
        for x in sorted(glob.glob(os.path.join(base, '**', '*.xml'), recursive=True)):
            relx = os.path.relpath(x, base).replace(os.sep, '/'); top = relx.split('/')[0]
            if top not in ('monsters', 'npcs', 'races', 'characters'): continue
            if re.search(r'equipment|accessor|hair|head|effect|emote|icon|shadow|particle', relx, re.I): continue
            frs = _mana_frames(x, base)
            if not frs: continue
            por_src = collections.OrderedDict()
            for (src, w, h), i, v in frs: por_src.setdefault((src, w, h), []).append((i, v))
            for (src, w, h), lst in por_src.items():
                p = os.path.join(root, src)
                if not os.path.exists(p): st['sem_png'] += 1; continue
                lv = lic_of(p)
                if not lv: st['sem_licenca'] += 1; continue
                if w > 256 or h > 256: st['grande'] += 1; continue
                try: a = load(p)
                except Exception: continue
                qs = quadros(a, w, h); nome = os.path.splitext(os.path.basename(src))[0]
                if top in ('races', 'characters'): cat = cat_nome(nome)
                elif top == 'npcs': cat = cat_nome(nome)
                else: cat = cat_nome(nome, monstro=True)
                n = 0
                for i, (acao, d, k) in lst:
                    if n >= max_quadros: break
                    fr = qs.get(i)
                    if _vazio(fr): continue
                    n += 1
                    yield dict(a=fr, cat=cat, grupo='mana/' + nome.lower(), lic=';'.join(lv[0]), aut=f'{lv[1]} ({jogo})'[:500], url=url, versao=sha,
                               fonte='mana_' + repo, modo='chibi', tipo='sprite',
                               extra=f'anim={_MANA_ACAO.get(acao, acao)};dir={dir_norm(d)};quadro={k};indice={i};folha={src}')
        print('mana', repo, dict(st), flush=True)

def mana_mapas(raw, rng):
    for repo, (url, sha, jogo) in MANA.items():
        root = os.path.join(raw, 'git', repo)
        if not os.path.isdir(root): continue
        lic_of = _mana_lic_of(repo, root); cache = {}
        for mp in sorted(glob.glob(os.path.join(root, 'maps', '**', '*.tmx'), recursive=True)):
            rel = os.path.relpath(mp, root).replace(os.sep, '/')
            nome = os.path.splitext(os.path.basename(mp))[0]
            fam = re.split(r'[-_.]', nome)[0].lower()
            for img, (x, y), lics, auts in mapa_janelas(mp, lic_of, rng, cache=cache):
                for parte, suf in cena_partes(img):
                    yield dict(a=parte, cat='cenario', grupo=f'mana/mapa/{repo}/{fam}', lic=';'.join(lics), aut=('; '.join(auts) + f' ({jogo})')[:500],
                               url=url, versao=sha, fonte='mana_' + repo, modo='chibi', tipo='cena', extra=f'mapa={rel};janela={x},{y}' + suf)
            if len(cache) > 300: cache.clear()

# ============================================================== BrowserQuest (Mozilla / Little Workshop, CC-BY-SA 3.0)
BQ_URL, BQ_SHA = 'https://github.com/mozilla/BrowserQuest', 'af32d247cac3495ca430d0effbb88dd5f3250b2c'
BQ_AUT = 'Little Workshop (Franck Lecollinet, Guillaume Lecollinet) para a Mozilla (BrowserQuest)'
BQ_CAT = {'rat': 'animal', 'crab': 'animal', 'bat': 'animal', 'snake': 'animal', 'goblin': 'personagem', 'ogre': 'npc_monstro',
          'skeleton': 'npc_monstro', 'skeleton2': 'npc_monstro', 'spectre': 'npc_monstro', 'deathknight': 'npc_monstro', 'eye': 'npc_monstro',
          'boss': 'npc_monstro', 'wizard': 'personagem',
          **{k: 'personagem' for k in ('clotharmor', 'leatherarmor', 'mailarmor', 'platearmor', 'redarmor', 'goldenarmor', 'guard', 'king',
                                        'villagegirl', 'villager', 'priest', 'scientist', 'agent', 'coder', 'beachnpc', 'forestnpc',
                                        'desertnpc', 'lavanpc', 'sorcerer')}}
# fora: nyan e octocat (personagens de terceiros), rick (paródia de pessoa real), firefox (mascote/marca), armas, itens e efeitos

def browserquest(raw, rng):
    root = os.path.join(raw, 'git', 'browserquest', 'client')
    for k, cat in sorted(BQ_CAT.items()):
        j = os.path.join(root, 'sprites', k + '.json'); p = os.path.join(root, 'img', '1', k + '.png')
        if not (os.path.exists(j) and os.path.exists(p)): continue
        d = json.load(open(j)); a = load(p); w, h = d['width'], d['height']
        for an, v in sorted(d.get('animations', {}).items()):
            acao, _, dr = an.partition('_')
            for c in range(v['length']):
                fr = a[v['row'] * h:(v['row'] + 1) * h, c * w:(c + 1) * w]
                if _vazio(fr): continue
                yield dict(a=fr, cat=cat, grupo='browserquest/' + k, lic='CC-BY-SA-3.0', aut=BQ_AUT, url=BQ_URL, versao=BQ_SHA,
                           fonte='browserquest', modo='chibi', tipo='sprite',
                           extra=f"anim={ {'atk': 'ataque', 'walk': 'andar', 'idle': 'parado'}.get(acao, acao)};dir={dir_norm(dr or 'down')};quadro={c};folha=client/img/1/{k}.png")

def browserquest_mapa(raw, rng):
    root = os.path.join(raw, 'git', 'browserquest')
    lic_of = lambda p: (['CC-BY-SA-3.0'], BQ_AUT)
    for mp in sorted(glob.glob(os.path.join(root, 'tools', 'maps', 'tmx', '*.tmx'))):
        for img, (x, y), lics, auts in mapa_janelas(mp, lic_of, rng, max_win=80):

            for parte, suf in cena_partes(img):
                yield dict(a=parte, cat='cenario', grupo=f'browserquest/mapa/{x // 64}_{y // 64}', lic='CC-BY-SA-3.0', aut=BQ_AUT, url=BQ_URL,
                       versao=BQ_SHA, fonte='browserquest', modo='chibi', tipo='cena', extra=f'mapa=tools/maps/tmx/map.tmx;janela={x},{y}' + suf)

# ============================================================== Remixed Dungeon (GPL-3)
RD_URL, RD_SHA = 'https://github.com/NYRDS/remixed-dungeon', 'df68a8abce4524e016704ddff58fda05cae9eee9'
RD_AUT = 'Remixed Dungeon: NYRDS (Mikhael Garmonov) e contribuidores; base de Pixel Dungeon (Oleg Dolya / Watabou)'
_RD_ANIM = {'idle': 'parado', 'run': 'andar', 'attack': 'ataque', 'die': 'morte', 'zap': 'magia', 'operate': 'acao'}

def remixed(raw, rng):
    root = os.path.join(raw, 'git', 'remixed', 'RemixedDungeon', 'src', 'main', 'assets')
    for j in sorted(glob.glob(os.path.join(root, 'spritesDesc', '*.json'))):
        try: d = json.load(open(j))
        except Exception: continue
        tex = d.get('texture'); w, h = d.get('width'), d.get('height')
        if not (tex and w and h): continue
        p = next((q for q in (os.path.join(root, tex), os.path.join(root, 'mobs', tex)) if os.path.exists(q)), None)
        if not p: continue
        a = load(p); qs = quadros(a, w, h); nome = os.path.splitext(os.path.basename(j))[0]
        cat = 'personagem' if nome.endswith('NPC') else cat_nome(re.sub(r'(?<!^)([A-Z])', r'-\1', nome), monstro=True)
        vistos = set()
        for an, v in sorted(d.items()):
            if not isinstance(v, dict) or 'frames' not in v: continue
            for k, i in enumerate(v['frames']):
                if i in vistos or i not in qs or _vazio(qs[i]): continue
                vistos.add(i)
                yield dict(a=qs[i], cat=cat, grupo='remixed/' + nome.lower(), lic='GPL-3.0', aut=RD_AUT, url=RD_URL, versao=RD_SHA, fonte='remixed',
                           modo='chibi', tipo='sprite', extra=f'anim={_RD_ANIM.get(an, an)};dir=direita;quadro={k};indice={i};folha={os.path.relpath(p, root)}')

# ============================================================== Crossfire (só arte com sidecar *.LICENSE)
CF_URL, CF_SHA = 'https://github.com/crossfire-projects/crossfire-arch', 'a2e1728f20d8b1cfc81ff9a54a28adaaef18039c'

def crossfire(raw, rng):
    """O repositório de arquétipos não tem arquivo de licença; só entra a arte com sidecar `<nome>.LICENSE` (licença
    e autoria por arquivo). Cada PNG `<nome>.<face>.<quadro>.png` é um quadro; grupo = arquétipo."""
    root = os.path.join(raw, 'git', 'crossfire'); st = collections.Counter()
    for side in sorted(glob.glob(os.path.join(root, '**', '*.LICENSE'), recursive=True)):
        txt = open(side, errors='replace').read()
        m = re.search(r'^license\s+(.+)$', txt, re.M)
        l = lic_norm(m.group(1)) if m else None
        if not l: st['licenca_fora'] += 1; continue
        aut = ', '.join(re.findall(r'^sourcename\s+(.+)$', txt, re.M)) or (re.search(r'^comment\s+(.+)$', txt, re.M).group(1)[:200] if re.search(r'^comment', txt, re.M) else 'Crossfire contributors')
        pref = side[:-len('.LICENSE')]
        rel = os.path.relpath(pref, root).replace(os.sep, '/')
        top = rel.split('/')[0]
        if top not in ('monster', 'player', 'races'): st['fora_foco'] += 1; continue
        for k, p in enumerate(sorted(glob.glob(pref + '.*.png'))):
            a = load(p)
            cat = cat_nome(rel, monstro=(top == 'monster'))
            yield dict(a=a, cat=cat, grupo='crossfire/' + rel, lic=';'.join(l), aut=aut[:500], url=CF_URL, versao=CF_SHA, fonte='crossfire',
                       modo='realista', tipo='sprite', extra=f'anim=quadros;dir=unica;quadro={k};folha={os.path.relpath(p, root)}')
    print('crossfire', dict(st), flush=True)

def remixed_mapas(raw, rng):
    root = os.path.join(raw, 'git', 'remixed')
    lic_of = lambda p: (['GPL-3.0'], RD_AUT)
    for mp in sorted(glob.glob(os.path.join(root, 'TiledMaps', '**', '*.tmx'), recursive=True)):
        nome = os.path.splitext(os.path.basename(mp))[0]
        for img, (x, y), lics, auts in mapa_janelas(mp, lic_of, rng, win_px=192):

            for parte, suf in cena_partes(img):
                yield dict(a=parte, cat='cenario', grupo='remixed/mapa/' + nome, lic='GPL-3.0', aut=RD_AUT, url=RD_URL, versao=RD_SHA,
                       fonte='remixed', modo='chibi', tipo='cena', extra=f'mapa={os.path.relpath(mp, root)};janela={x},{y}' + suf)

# ============================================================== Wikimedia Commons (licença por arquivo; commons_fetch.py)
_CM_REGRAS = [   # primeira que casar em "título + categorias" (minúsculo)
    (r'(?<![a-z])(icons?|emoji\w*|emoticons?|smileys?|cursors?|buttons?|favicons?|userbox\w*|badges?)(?![a-z])', 'ui'),
    (r'landscape|scenery|cityscape|townscape|skyline|background|wallpaper|scene\b|scenes\b|tileset|tile set|level design|'
     r'(?<![a-z])(maps?|rooms?|interiors?|streets?|villages?|towns?|castles?|forests?|beach\w*)(?![a-z])', 'cenario'),
    (r'(?<![a-z])(portraits?|self-portraits?|faces?|heads?|busts?)(?![a-z])', 'retrato'),
    (r'(?<![a-z])(animals?|cats?|kittens?|dogs?|birds?|fish\w*|horses?|insects?|butterfl\w*|rabbits?|bunn\w*|foxes|fox|wolf|wolves|bears?|'
     r'mice|mouse|rats?|frogs?|snakes?|turtles?|penguins?|owls?|ducks?|chickens?|cows?|pigs?|sheep|dinosaurs?|dragons?|bats?|spiders?)(?![a-z])', 'animal'),
    (r'(?<![a-z])(monsters?|zombies?|skeletons?|ghosts?|demons?|robots?|aliens?|slimes?|creatures?)(?![a-z])', 'npc_monstro'),
    (r'(?<![a-z])(people|persons?|humans?|characters?|sprites?|men|man|women|woman|girls?|boys?|kids?|children|heroes|hero|knights?|'
     r'warriors?|wizards?|soldiers?|players?|avatars?|elf|elves|dwarf\w*|orcs?|goblins?|ninjas?|princess\w*|kings?|queens?)(?![a-z])', 'personagem'),
]

# categoria de origem (de onde o crawler listou o arquivo) que entra: sprites, ícones e "X em pixel art". As genéricas
# (Art at pixel scale, por profundidade de cor, cubos, abstrata) trazem dithering de foto, capturas e diagramas.
CM_ORIGEM = re.compile(r'RPG_icons|Video_game_sprites|Sprites_\(computer|Pixel_art_icons|8-Bit_icon_set|Animated_pixel_art|'
                       r'(People|Objects|Animals|Buildings|Swords|Plants|Fruit|Apples|Fictional_animals|Wizards|Dragons)_in_pixel_art|'
                       r'Pingus_sprites|Pixel_Dungeon_sprites|Wikipe-tan_in_pixel_art|Angband_sprites|Silmar_sprites|Lincity_sprites')
CM_FORA = re.compile(r'dither|photo|screenshot|diagram|\bmaps?\b|font|typeface|text|letter|glyph|meme|grumpy|logo|flag|'
                     r'user interface|mockup|wikimedia|wikipedia logo|qr code|test (image|pattern)', re.I)

def _grade(n, f):
    """Índices de amostragem (centro de célula) e de reampliação para um eixo de n pixels com período f."""
    m = max(1, int(round(n / f)))
    return np.clip(((np.arange(m) + 0.5) * n / m).astype(int), 0, n - 1), np.clip((np.arange(n) * m / n).astype(int), 0, m - 1)

def desamplia_grade(a, min_p=1.5, max_p=40, tol=0.03):
    """Pixel art ampliada por fator NÃO inteiro (nearest): estima o período da grade em cada eixo pelas corridas de cor
    e refina em passos de 0,05 (cada eixo separado, medindo o erro de reconstrução só naquele eixo). Aceita se a
    imagem reduzida, ampliada de volta, bater com a original em >= 97% dos pixels. Devolve (ys, xs) ou None."""
    H, W = a.shape[:2]
    if max(H, W) <= 256: return None
    def eixo(b):     # b: linhas ao longo do eixo
        n = b.shape[1]; d = (b[:, 1:] != b[:, :-1]).any(-1); runs = []
        for row in d[:: max(1, d.shape[0] // 48)]:
            idx = np.flatnonzero(row)
            if len(idx) > 2: runs += list(np.diff(idx))
        runs = [r for r in runs if r >= 2]
        if len(runs) < 20: return None
        p0 = float(np.median(runs)); best = None
        sub = b[:: max(1, b.shape[0] // 96)]
        for f in np.arange(max(min_p, p0 - 1), min(max_p, p0 + 1) + 1e-9, 0.05):
            smp, back = _grade(n, f)
            err = (sub[:, smp][:, back] != sub).any(-1).mean()
            if best is None or err < best[0]: best = (err, smp, back)
        return best
    bx, by = eixo(a), eixo(a.transpose(1, 0, 2))
    if not bx or not by: return None
    ys, xs = by[1], bx[1]
    red = a[ys][:, xs]
    if (red[by[2]][:, bx[2]] != a).any(-1).mean() > tol: return None
    return ys, xs

def _cm_cat(texto):
    t = texto.lower().replace('_', ' ')
    return next((c for rx, c in _CM_REGRAS if re.search(rx, t)), 'prop')

def commons(raw, rng, max_quadros=24):
    """Arquivos aceitos pelo commons_fetch.py. GIF animado: cada quadro é um item (anim=gif, índice do quadro) no grupo
    do arquivo. Categoria por regra sobre título + categorias do Commons (rótulo fraco)."""
    root = os.path.join(raw, 'commons'); mp = os.path.join(root, 'manifest.json')
    if not os.path.exists(mp): return
    man = json.load(open(mp))
    for f, m in sorted(man.items()):
        if not m.get('arquivo'): continue
        if not any(CM_ORIGEM.search(c) for c in m.get('cats_origem', [])): continue
        if CM_FORA.search(f + ' | ' + ' | '.join(m.get('categorias', []))): continue
        p = os.path.join(root, 'img', m['arquivo'])
        titulo = re.sub(r'^File:', '', m.get('pagina', f).rsplit('/', 1)[-1]).replace('_', ' ')
        import urllib.parse
        titulo = urllib.parse.unquote(titulo)
        texto = titulo + ' | ' + ' | '.join(m.get('categorias', []))
        cat = _cm_cat(texto)
        base = dict(cat=cat, grupo='commons/' + titulo.lower()[:120], lic=';'.join(m['licenca']), url=m['pagina'],
                    aut=(m.get('autor') or m.get('atribuicao') or 'autor no Wikimedia Commons')[:500],
                    versao=f"sha256 {m['sha256'][:12]}; upload {m['primeiro_upload']}", fonte='commons', modo=None)
        try: im = Image.open(p)
        except Exception: continue
        n = getattr(im, 'n_frames', 1)
        if n > 1:
            vistos = set(); k = 0; g = None
            for i in range(n):
                if k >= max_quadros: break
                try: im.seek(i); a = np.array(im.convert('RGBA'))
                except Exception: break
                h = hash(a.tobytes())
                if h in vistos: continue
                vistos.add(h); k += 1
                if i == 0 or g is None and k == 0: g = desamplia_grade(a)
                if g is not None and a.shape[0] > g[0].max() and a.shape[1] > g[1].max(): a = a[g[0]][:, g[1]]
                if cover(a) > 0.98: continue     # opaco: no Commons é quase sempre retrato/pintura/captura/interface
                yield dict(a=a, tipo='sprite', extra=f'anim=gif;dir=unica;quadro={i};n_quadros={n};arquivo={titulo}', **base)
        else:
            a = np.array(im.convert('RGBA')); g = desamplia_grade(a)
            if g is not None: a = a[g[0]][:, g[1]]
            if cover(a) > 0.98: continue
            yield dict(a=a, tipo='sprite', extra=f'arquivo={titulo}', **base)

# ============================================================== Children of Solarus (dados CC-BY-SA 4.0)
SOL_URL, SOL_SHA = 'https://github.com/solarus-games/children-of-solarus', '4d495304f3960bfbfbe1c6f2b003773f6adbfd6e'
SOL_AUT = 'Solarus team (Christopho, Diarandor, Olivier Cléro, Newlink, Eduardo Dueñas, Bertram)'
SOL_DIR = ('direita', 'cima', 'esquerda', 'baixo')
SOL_CAT = {'hero': 'personagem', 'npc': 'personagem', 'enemies': 'npc_monstro', 'animals': 'animal', 'insects': 'animal'}

def _sol_autores(root):
    tab = []
    for line in open(os.path.join(root, 'license.txt'), errors='replace'):
        m = re.match(r'^(\S+\.(?:png|dat|\*)|\S+/\*\*?(?:\.\w+)?)\s{2,}(.+)$', line.rstrip())
        if m: tab.append((m.group(1), m.group(2).strip()))
    def f(rel):
        for pat, aut in tab:
            if fnmatch.fnmatch(rel, pat) or fnmatch.fnmatch(rel, pat.replace('**', '*')): return aut
        return SOL_AUT
    return f

def _lua_blocos(txt, nome):
    """Blocos `nome{ ... }` de um .dat do Solarus (chaves balanceadas)."""
    out = []; i = 0
    while True:
        j = txt.find(nome + '{', i)
        if j < 0: return out
        k = j + len(nome) + 1; prof = 1
        while prof and k < len(txt):
            prof += {'{': 1, '}': -1}.get(txt[k], 0); k += 1
        out.append(txt[j + len(nome) + 1:k - 1]); i = k

def _lua_num(b, chave, padrao=None):
    m = re.search(r'(?<![a-z_])' + chave + r'\s*=\s*\{?\s*(-?\d+)', b)
    return int(m.group(1)) if m else padrao

def solarus(raw, rng):
    root = os.path.join(raw, 'git', 'solarus'); d = os.path.join(root, 'data'); aut_de = _sol_autores(root)
    for dat in sorted(glob.glob(os.path.join(d, 'sprites', '**', '*.dat'), recursive=True)):
        rel = os.path.relpath(dat, os.path.join(d, 'sprites')).replace(os.sep, '/'); top = rel.split('/')[0]
        if top not in SOL_CAT: continue
        if top == 'hero' and not os.path.basename(rel).startswith('tunic'): continue   # espada, escudo etc.: peças soltas
        nome = os.path.splitext(rel)[0]
        cat = SOL_CAT[top] if top in ('hero', 'animals', 'insects') else cat_nome(nome, monstro=(top == 'enemies'))
        txt = open(dat, errors='replace').read(); vistos = set(); cache = {}
        for b in _lua_blocos(txt, 'animation'):
            an = re.search(r'name\s*=\s*"([^"]+)"', b); src = re.search(r'src_image\s*=\s*"([^"]+)"', b)
            if not (an and src) or src.group(1) == 'tileset': continue
            p = os.path.join(d, 'sprites', src.group(1))
            if not os.path.exists(p): continue
            if p not in cache: cache[p] = load(p)
            a = cache[p]
            dirs = re.findall(r'\{([^{}]*frame_width[^{}]*)\}', b)
            for di, ds in enumerate(dirs):
                x, y, fw, fh = (_lua_num(ds, k, 0) for k in ('x', 'y', 'frame_width', 'frame_height'))
                nf = _lua_num(ds, 'num_frames', 1); nc = _lua_num(ds, 'num_columns', nf) or nf
                if not fw or not fh or fw > 256 or fh > 256: continue
                for k in range(nf):
                    fx, fy = x + (k % nc) * fw, y + (k // nc) * fh
                    if (src.group(1), fx, fy) in vistos: continue
                    vistos.add((src.group(1), fx, fy))
                    fr = a[fy:fy + fh, fx:fx + fw]
                    if fr.shape[:2] != (fh, fw) or _vazio(fr): continue
                    dr = dir_norm(SOL_DIR[di]) if len(dirs) == 4 else ('unica' if len(dirs) == 1 else str(di))
                    yield dict(a=fr, cat=cat, grupo='solarus/' + nome, lic='CC-BY-SA-4.0', aut=aut_de('sprites/' + src.group(1))[:500],
                               url=SOL_URL, versao=SOL_SHA, fonte='solarus', modo='chibi', tipo='sprite',
                               extra=f'anim={an.group(1)};dir={dr};quadro={k};folha=data/sprites/{src.group(1)}')

def _janelas_pixel(full, rng, win=256, max_win=12, cel=16, max_cor=0.35, max_vazio=0.2, min_sig=8):
    """Janelas opacas de uma imagem de mapa já renderizada: estrutura medida por blocos cel x cel distintos."""
    H, W = full.shape[:2]
    if H < win or W < win: return []
    cand = [(y, x) for y in range(0, H - win + 1, win // 4) for x in range(0, W - win + 1, win // 4)]
    pont = []
    for (y, x) in cand:
        j = full[y:y + win, x:x + win]
        if (j[..., 3] < 255).any(): continue
        bl = j.reshape(win // cel, cel, win // cel, cel, 4).transpose(0, 2, 1, 3, 4).reshape(-1, cel * cel * 4)
        _, cnt = np.unique(bl, axis=0, return_counts=True)
        if len(cnt) >= min_sig and cnt.max() <= 0.55 * cnt.sum(): pont.append((len(cnt) + rng.random(), y, x))
    pont.sort(reverse=True); out = []; taken = []
    for _, y, x in pont:
        if len(out) >= max_win: break
        if any(abs(y - y2) < win and abs(x - x2) < win for y2, x2 in taken): continue
        img = full[y:y + win, x:x + win].copy()
        _, cnt = np.unique(img[..., :3].reshape(-1, 3), axis=0, return_counts=True)
        if cnt.max() > max_cor * cnt.sum() or (img[..., :3].max(-1) < 24).mean() > max_vazio: continue
        taken.append((y, x)); out.append((img, (x, y)))
    return out

def solarus_mapas(raw, rng):
    root = os.path.join(raw, 'git', 'solarus'); d = os.path.join(root, 'data'); aut_de = _sol_autores(root)
    for mp in sorted(glob.glob(os.path.join(d, 'maps', '**', '*.dat'), recursive=True)):
        rel = os.path.relpath(mp, d).replace(os.sep, '/')
        if 'test' in rel: continue
        txt = open(mp, errors='replace').read()
        pr = _lua_blocos(txt, 'properties')
        if not pr: continue
        W, H = _lua_num(pr[0], 'width'), _lua_num(pr[0], 'height'); ts = re.search(r'tileset\s*=\s*"([^"]+)"', pr[0])
        if not (W and H and ts): continue
        tdat = os.path.join(d, 'tilesets', ts.group(1) + '.dat'); timg = os.path.join(d, 'tilesets', ts.group(1) + '.tiles.png')
        if not (os.path.exists(tdat) and os.path.exists(timg)): continue
        tt = open(tdat, errors='replace').read(); im = load(timg)
        pats = {}
        for b in _lua_blocos(tt, 'tile_pattern'):
            i = re.search(r'id\s*=\s*"([^"]+)"', b)
            if i: pats[i.group(1)] = tuple(_lua_num(b, k, 0) for k in ('x', 'y', 'width', 'height'))
        bg = re.search(r'background_color\{\s*(\d+),\s*(\d+),\s*(\d+)', tt)
        full = np.zeros((H, W, 4), np.uint8)
        if bg: full[..., :3] = [int(v) for v in bg.groups()]; full[..., 3] = 255
        tiles = []
        for kind in ('tile', 'dynamic_tile'):
            for n, b in enumerate(_lua_blocos(txt, kind)):
                pid = re.search(r'pattern\s*=\s*"([^"]+)"', b)
                if not pid or pid.group(1) not in pats: continue
                tiles.append((_lua_num(b, 'layer', 0), n, _lua_num(b, 'x', 0), _lua_num(b, 'y', 0), _lua_num(b, 'width', 0), _lua_num(b, 'height', 0), pats[pid.group(1)]))
        tiles.sort(key=lambda t: (t[0], t[1]))
        for _, _, x, y, w, h, (px, py, pw, ph) in tiles:
            pt = im[py:py + ph, px:px + pw]
            if pt.shape[:2] != (ph, pw) or not pw or not ph: continue
            ry, rx = -(-h // ph), -(-w // pw)
            blk = np.tile(pt, (ry, rx, 1))[:h, :w]
            y0, x0, y1, x1 = max(y, 0), max(x, 0), min(y + h, H), min(x + w, W)
            if y1 <= y0 or x1 <= x0: continue
            src = blk[y0 - y:y1 - y, x0 - x:x1 - x]; dst = full[y0:y1, x0:x1]
            al = src[..., 3:4].astype(np.float32) / 255
            dst[..., :3] = (src[..., :3] * al + dst[..., :3] * (1 - al) + 0.5).astype(np.uint8); dst[..., 3] = np.maximum(dst[..., 3], src[..., 3])
        for img, (x, y) in _janelas_pixel(full, rng):
            if bg and (img[..., :3] == np.array([int(v) for v in bg.groups()], np.uint8)).all(-1).mean() > 0.1: continue   # área sem tile

            for parte, suf in cena_partes(img):
                yield dict(a=parte, cat='cenario', grupo='solarus/mapa/' + rel.split('/')[1], lic='CC-BY-SA-4.0', aut=aut_de('tilesets/' + ts.group(1) + '.tiles.png')[:500],
                       url=SOL_URL, versao=SOL_SHA, fonte='solarus', modo='chibi', tipo='cena', extra=f'mapa=data/{rel};janela={x},{y}' + suf)
