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
CATS = ['personagem', 'npc_monstro', 'prop', 'tile', 'efeito', 'ui', 'retrato', 'cenario', 'animal', 'antropomorfico']
MODOS = ['chibi', 'realista', 'hiper_realista']
CAPS = {  # limite por (fonte, categoria) para não deixar uma fonte dominar
    ('crawl', 'npc_monstro'): 260, ('crawl', 'prop'): 200, ('crawl', 'tile'): 160, ('crawl', 'efeito'): 70,
    ('crawl', 'ui'): 60, ('crawl', 'personagem'): 40,
    # v2: Wesnoth tem ~9 mil quadros de humanos/elfos/anões; limita para animal/antropomórfico não ficarem minoria
    ('wesnoth', 'personagem'): 1400, ('wesnoth', 'npc_monstro'): 900, ('wesnoth', 'prop'): 150,
    ('cdda', 'npc_monstro'): 300, ('cdda', 'personagem'): 80,
    # fontes extras (fontes_extra.py): add-ons do Wesnoth são 46% humanos; limita para o foco animal/antropomórfico
    ('wesnoth_addons', 'personagem'): 2000, ('wesnoth_addons', 'npc_monstro'): 1500,
    ('crawl_main', 'npc_monstro'): 400, ('cdda_extra', 'npc_monstro'): 400,
}
FRAMES_PER_SHEET = 6
WES_FRAMES = 16         # quadros por unidade do Wesnoth (grupo = pasta + nome da unidade); quadros são poses distintas da animação
# modo (rótulo fraco por fonte, seção de modos da skill). Wesnoth: hiper_realista só em resolução alta com muitas cores.
MODO_FONTE = {'superpowers': 'chibi', 'tuxemon': 'chibi', 'lpc': 'realista', 'crawl': 'realista', 'cdda': 'realista', 'wesnoth': 'realista'}
HIPER_MIN_CORES = 48
V2 = True               # False reproduz os rótulos do v1 (--so-v1)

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

def sprite_ok(c):
    """Descarta quadros de partícula (muitos pedaços, nenhum dominante) e imagens com fundo opaco (bbox ~cheio com uma
    cor dominando). Usado nas fontes Wesnoth, cujas animações de morte/efeito viram poeira de pixels."""
    m = c[..., 3] > 0
    lab, n = ndi.label(m, structure=np.ones((3, 3)))
    if n > 6 and np.bincount(lab.ravel())[1:].max() < 0.5 * m.sum(): return False
    if m.mean() > 0.97:
        _, cnt = np.unique(c[m][:, :3], axis=0, return_counts=True)
        if cnt.max() > 0.4 * m.sum(): return False
    return True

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
            if top == 'mon':   # v2: animais e draconianos ganham categoria própria
                sub = rel.split(os.sep)[1] if os.sep in rel else ''
                cat = {'animals': 'animal', 'aquatic': 'animal', 'draco': 'antropomorfico'}.get(sub, 'npc_monstro') if V2 else 'npc_monstro'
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

def lpc_composites(raw, n=70, rng=None, heads=None):
    """heads=None: humanos (v1). heads=[...]: cabeça de animal sobre corpo humano -> antropomórfico (v2)."""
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
        if heads:
            hk = rng.choice(heads); hd = os.path.join(base, 'head', 'heads', hk)
            head = os.path.join(hd, bt, 'walk.png') if os.path.exists(os.path.join(hd, bt, 'walk.png')) else os.path.join(hd, 'adult', 'walk.png')
        else:
            head = os.path.join(base, 'head', 'heads', 'human', bt, 'walk.png')
        layers = [os.path.join(base, 'body', 'bodies', bt, 'walk.png'), head]
        for sub in (('feet', 'legs', 'torso') if heads else ('feet', 'legs', 'torso', 'hair')):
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
        yield a, ('antropomorfico' if heads else 'personagem'), (f'lpc/antro_{i:03d}' if heads else f'lpc/composite_{i:03d}'), ';'.join(sorted(lic)) or 'CC-BY-SA-3.0;GPL-3.0', ';'.join(sorted(auth))[:500], 'https://github.com/LiberatedPixelCup/Universal-LPC-Spritesheet-Character-Generator', [os.path.relpath(l, base) for l in layers]

# ---------------- v2: Battle for Wesnoth ----------------
WES_URL = 'https://github.com/wesnoth/wesnoth'
WES_LIC = 'GPL-2.0-or-later;CC-BY-SA-4.0'
WES_AUTH = 'Battle for Wesnoth artists (ver data/core/about.cfg e https://wiki.wesnoth.org/Wesnoth:Copyrights)'
WES_SKIP = re.compile(r'ColorMap|-mask|mask\.png|shadow|halo|glow|-icon|/icons/|random-dice|unknown-unit|/flames/|-fog|-swoosh|-dust|fire-ant-flame|/fire\d|wind-\d|storm')
WES_CORE = {  # pasta de data/core/images/units -> categoria
    'bats': 'animal', 'monsters': 'animal', 'drakes': 'antropomorfico', 'saurians': 'antropomorfico',
    'merfolk': 'antropomorfico', 'nagas': 'antropomorfico', 'woses': 'npc_monstro', 'trolls': 'npc_monstro',
    'ogres': 'npc_monstro', 'undead': 'npc_monstro', 'undead-necromancers': 'personagem', 'undead-skeletal': 'npc_monstro',
    'undead-spirit': 'npc_monstro', 'transport': 'prop', 'dunefolk': 'personagem', 'dwarves': 'personagem',
    'elves-wood': 'personagem', 'goblins': 'personagem', 'human-loyalists': 'personagem', 'human-magi': 'personagem',
    'human-outlaws': 'personagem', 'human-peasants': 'personagem', 'orcs': 'personagem',
}
# dentro de monsters/: criaturas que não são animais (elementais, aberrações, humanoides)
WES_MON_NAO_ANIMAL = re.compile(r'firewisp|fireghost|firewraith|jinn|skeletal-dragon|yeti|mudcrawler|deep-tentacle|/cave|bogeyman|imp|demon|golem|snowcreep|/dust|/flesh|eyestalk|/alien|/orb|spire')
def _w(alts):  # palavra inteira no caminho (separadores / - _ + .): 'bat' não casa com 'battleprincess'
    return r'(?<![a-z])(' + alts + r')(?![a-z])'
WES_KEYWORDS = [  # campanhas: primeira regra que casar no caminho relativo
    (WES_SKIP, None),
    (_w(r'drakes?|saurians?|merfolk|mermaid|merman|nagas?|triton|siren|lizard') + r'|tauroch/(flagbearer|protector|rider|stalwart|vanguard)', 'antropomorfico'),
    (_w(r'caravan|caravel|galleon|skiff|outrigger|beacon|gate|quintain|ship|flagship|boat|raft|barge'), 'prop'),
    (_w(r'golem|lich|skeleton|zombie|soulless|ghost|ghoul|wraith|spectre|bone|demon|troll|trolls|ogres?|wose|eyestalk|alien|bogeyman|imp|familiar|undead|mechanical') + r'|monsters/(cave|snow|dust|flesh|dawarf)', 'npc_monstro'),
    (_w(r'gryphons?|ant|crab|wyrm|wyrmlet|wolf|bats?|spider|scorpion|serpent|horse|bear|boar|raven|falcon|leech|cat') + r'|tauroch/tauroch', 'animal'),
    (r'.', 'personagem'),
]
TEAM_RGB = {  # data/core/team-colors.cfg: (mid, max, min)
    'red': ('FF0000', 'FFFFFF', '000000'), 'blue': ('2E419B', 'FFFFFF', '0F0F0F'), 'green': ('62B664', 'FFFFFF', '000000'),
    'purple': ('93009D', 'FFFFFF', '000000'), 'black': ('5A5A5A', 'FFFFFF', '000000'), 'brown': ('945027', 'FFFFFF', '000000'),
    'orange': ('FF7E00', 'FFFFFF', '0F0F0F'), 'white': ('E1E1E1', 'FFFFFF', '1E1E1E'), 'teal': ('30CBC0', 'FFFFFF', '000000'),
    'gold': ('FFF35A', 'FFF8D2', '994F13'),
}

def _hex(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

def wesnoth_magenta(raw):
    txt = open(os.path.join(raw, 'wesnoth', 'data', 'core', 'team-colors.cfg')).read()
    return [_hex(h) for h in re.search(r'^\s*magenta=([0-9A-Fa-f,]+)', txt, re.M).group(1).split(',')]

def team_recolor(a, magenta, team):
    """Recolore a faixa magenta (cor de time) como o jogo faz (src/color_range.cpp, recolor_range):
    a primeira cor da paleta mapeia para 'mid'; as mais escuras interpolam até 'min', as mais claras até 'max'."""
    mid, mx, mn = (np.array(_hex(h), float) for h in TEAM_RGB[team])
    ref = sum(magenta[0]) // 3
    b = a.copy(); rgb = a[..., :3].reshape(-1, 3); flat = b[..., :3].reshape(-1, 3)
    for c in magenta:
        avg = sum(c) // 3
        if avg <= ref: r = avg / ref; new = r * mid + (1 - r) * mn
        else: r = (255 - avg) / (255 - ref); new = r * mid + (1 - r) * mx
        hit = np.all(rgb == np.array(c), 1)
        flat[hit] = np.clip(new, 0, 255).astype(np.uint8)
    return b

def wesnoth_items(raw, rng):
    """Unidades do Wesnoth (core + campanhas) e itens. Grupo = pasta + primeiro token do nome (unidade);
    até WES_FRAMES quadros por grupo, priorizando a imagem base (sem dígitos)."""
    base = os.path.join(raw, 'wesnoth', 'data')
    roots = [('core', os.path.join(base, 'core', 'images', 'units'))]
    camp = os.path.join(base, 'campaigns')
    for c in sorted(os.listdir(camp)):
        u = os.path.join(camp, c, 'images', 'units')
        if os.path.isdir(u): roots.append((c, u))
    groups = {}
    for name, root in roots:
        for dp, dn, fn in os.walk(root):
            dn.sort()
            rel = os.path.relpath(dp, root)
            for f in sorted(fn):
                if not f.endswith('.png'): continue
                relf = '/' + (rel + '/' if rel != '.' else '') + f
                if WES_SKIP.search(relf): continue
                top = rel.split(os.sep)[0] if rel != '.' else ''
                if name == 'core':
                    cat = WES_CORE.get(top)
                    if top == 'monsters' and WES_MON_NAO_ANIMAL.search(relf): cat = 'npc_monstro'
                else:
                    cat = next((c for rx, c in WES_KEYWORDS if re.search(rx, relf)), None)
                if cat is None: continue
                unit = re.sub(r'\d+$', '', re.split(r'[-+_]', f[:-4])[0])
                # core: pasta + unidade. Campanhas: pasta de 1º nível (o mesmo herói aparece em níveis/pastas
                # irmãs como deoran1/, deoran2/; grupo grosso evita o mesmo personagem em splits diferentes)
                g = f'wesnoth/core/{rel}/{unit}' if name == 'core' else f'wesnoth/{name}/' + (re.sub(r'[-_\d]+.*$', '', top) or unit if top else unit)
                groups.setdefault((g, rel, unit), []).append((os.path.join(dp, f), cat))   # limite de quadros por unidade
    teams = sorted(TEAM_RGB)
    for key in sorted(groups):
        g, fs = key[0], groups[key]
        bases = [x for x in fs if not re.search(r'\d', os.path.basename(x[0]))]
        rest = [x for x in fs if x not in bases]; rng.shuffle(rest)
        pick = (bases + rest)[:WES_FRAMES]
        team = rng.choice(teams)
        for path, cat in pick:
            yield path, cat, g, team

def wesnoth_props(raw):
    root = os.path.join(raw, 'wesnoth', 'data', 'core', 'images', 'items')
    for dp, dn, fn in os.walk(root):
        dn.sort()
        for f in sorted(fn):
            if f.endswith('.png') and not WES_SKIP.search(f):
                yield os.path.join(dp, f), 'prop', 'wesnoth/items/' + re.split(r'[-+_\d]', f[:-4])[0]

# ---------------- v2: Cataclysm DDA (UltiCa) ----------------
CDDA_URL = 'https://github.com/I-am-Erk/CDDA-Tilesets'
CDDA_ZUMBI = re.compile(r'^(zombie|zomb|zolf|zoose|zougar|zow|ziger|zllama|zpig|zhark|zeindeer|zpider|zeer|skeleton|.*_skeleton|.*zombie.*|.*fungus.*|.*fungal.*|.*mutant.*|.*_thing|dog_thing|tentacle_dog|.*bot.*|.*hack|.*drone.*|.*turret.*|.*cyborg.*|.*golem.*|.*hound_tindalos.*|gum_.*|spore|.*_hub|.*horror.*|.*polyp.*|.*shoggoth.*|.*blob.*|.*slime.*|.*mass|.*swarmer|manhack|graboid|yugg|kreck|gozu|jabberwock|biollante|vinebeast|vineling|creeper.*|leech_.*|triffid.*|.*plague.*|razorclaw|alpha_razorclaw|dark_wyrm|amigara.*|.*eye.*|.*shadow.*|breather.*|halfworm|devourer|thing|darkman|dementia|memory|n|shia|shifter|sapient_light|hologram|vortex|wraith|yulecat.*|nuckalavee|venus_doll|charred_nightmare|twisted_body|twisting_blade|impossible_shape|flaming_eye|eigenspectre.*|dragon_dummy|blank|c4_hack|generator|crows_m240|talon_m202a1|player_blob|human_snail|archunk.*|mi_go.*|teke.*|nether.*|hallu.*|secubot.*|mech.*|spawn.*|dermatik.*|demon.*|strange.*|boomer.*|irradiated.*|exodii.*|robofac.*|feral.*|marloss.*|flesh.*|fleshy.*|giant_appendage|moxie.*|blood_sacrifice|lab_security.*|zap_rat|odd_bigfrog|freedom_toad|mausketeer_x)$')
CDDA_PESSOA = re.compile(r'^(civilian.*|beekeeper|dispatch.*|lieutenant.*|workshop_elf|leprechaun|fetch_daffodil_warrior)$')
CDDA_ANTRO = re.compile(r'^(lizardfolk.*|lab_ratkin|mausketeer|ogre|troll)$')

def cdda_items(raw):
    """Monstros mon_* do UltiCa (tamanhos 32..96). Grupo = nome do monstro (mesmo monstro em pastas de tamanhos
    diferentes cai no mesmo grupo; quase-duplicatas saem no dHash)."""
    base = os.path.join(raw, 'cdda', 'gfx', 'UltimateCataclysm')
    for dp, dn, fn in os.walk(base):
        dn.sort()
        for f in sorted(fn):
            if not (f.startswith('mon_') and f.endswith('.png')): continue
            name = f[4:-4]
            if CDDA_PESSOA.match(name): cat = 'personagem'
            elif CDDA_ANTRO.match(name): cat = 'antropomorfico'
            elif CDDA_ZUMBI.match(name): cat = 'npc_monstro'
            else: cat = 'animal'
            yield os.path.join(dp, f), cat, 'cdda/' + re.sub(r'(_(small|large|giant|mega|huge|s|m|f|mf|\d))+$', '', name)

# ---------------- v2: Tuxemon ----------------
TUX_URL = 'https://github.com/Tuxemon/Tuxemon'
TUX_SHAPE = {'humanoid': 'antropomorfico', 'blob': 'npc_monstro', 'sprite': 'npc_monstro'}   # demais formas: animal

def _norm(s): return re.sub(r'[^a-z0-9]', '', s.lower())

def tuxemon_attrib(raw):
    """ATTRIBUTIONS.md, seção '### Tuxemon': nome -> (autores, licença). Monstro sem entrada é EXCLUÍDO."""
    t = open(os.path.join(raw, 'tuxemon', 'ATTRIBUTIONS.md')).read()
    sec = t[t.index('### Tuxemon'):t.index('### Bubbles')]
    out = {}
    for e in re.split(r'\n\s*\n', sec):
        m = re.match(r'\s*\* \[?"([^"]+)"', e)
        if not m: continue
        lic = re.search(r'licensed\s+under\s+\[?([^\]\n(]+)', e)
        first = e.split('licensed under')[0]
        auth = re.findall(r'\[([^\]"]+)\]\((?:https?://(?:wiki|forum|github|www)|mailto)', first) or re.findall(r' by \[?([^\]\(\n,]+)', first)
        out[_norm(m.group(1))] = ('; '.join(a.strip() for a in auth) or 'ver ATTRIBUTIONS.md', lic.group(1).strip().replace('CC-BY', 'CC BY') if lic else 'ver ATTRIBUTIONS.md')
    return out

def tuxemon_items(raw):
    att = tuxemon_attrib(raw)
    base = os.path.join(raw, 'tuxemon', 'mods', 'tuxemon')
    for f in sorted(os.listdir(os.path.join(base, 'gfx', 'sprites', 'battle'))):
        if not f.endswith('-sheet.png'): continue
        slug = f[:-len('-sheet.png')]
        if _norm(slug) not in att: continue
        y = os.path.join(base, 'db', 'monster', slug + '.yaml')
        shape = re.search(r'^shape:\s*(\S+)', open(y).read(), re.M).group(1) if os.path.exists(y) else ''
        auth, lic = att[_norm(slug)]
        if lic.startswith('ver ') or auth.startswith('ver ') or 'N/A' in auth: continue   # sem licença ou autor identificável: exclui
        yield os.path.join(base, 'gfx', 'sprites', 'battle', f), TUX_SHAPE.get(shape, 'animal'), 'tuxemon/' + slug, lic, auth

# ---------------- v2: LPC com cabeças de animais (antropomórficos) ----------------
LPC_ANIMAL_HEADS = ['boarman', 'lizard', 'minotaur', 'mouse', 'pig', 'rabbit', 'rat', 'sheep', 'wolf', 'wartotaur']

def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('raw'); ap.add_argument('out')
    ap.add_argument('--v1-splits', help='metadata.csv do v1: grupos do v1 mantêm o split (permite comparar v0.1 no teste do v2)')
    ap.add_argument('--so-v1', action='store_true', help='só as fontes do v1 (reprodução)')
    ap.add_argument('--extra', help='raw_extra/ de fetch_sources_extra.sh: add-ons do Wesnoth, crawl principal, outros tilesets do CDDA')
    args = ap.parse_args(); raw, out = args.raw, args.out
    global V2; V2 = not args.so_v1
    rng = random.Random(SEED)
    os.makedirs(os.path.join(out, 'images'), exist_ok=True)
    items, seen_hash, seen_dh = [], set(), {}
    stats = {'descartado_duplicata': 0, 'descartado_tamanho': 0, 'reescalado': 0, 'descartado_cap': 0}
    cap_count = {}

    def add(a, cat, group, lic, author, url, source, extra='', modo=None):
        k = native_scale(a)
        if k > 1: a = a[::k, ::k]; stats['reescalado'] += 1
        c = crop(a)
        if c is None: return
        h, w = c.shape[:2]
        if h < 8 or w < 8 or h > 256 or w > 256 or (c[..., 3] > 0).sum() < 40: stats['descartado_tamanho'] += 1; return
        if source in ('wesnoth', 'wesnoth_addons') and not sprite_ok(c): stats['descartado_fragmento'] = stats.get('descartado_fragmento', 0) + 1; return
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
        nc = n_colors(c)
        if modo is None:
            modo = MODO_FONTE[source]
            if source == 'wesnoth' and h > 64 and nc >= HIPER_MIN_CORES: modo = 'hiper_realista'
        items.append({'id': iid, 'fonte': source, 'categoria': cat, 'resolucao': res_class(h), 'h': h, 'w': w, 'n_cores': nc,
                      'escala_original': k, 'grupo': group, 'licenca': lic, 'autoria': author, 'url': url, 'extra': extra, 'modo': modo})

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

    if not args.so_v1:
        # ---- v2 ----
        magenta = wesnoth_magenta(raw)
        for path, cat, group, team in wesnoth_items(raw, rng):
            add(team_recolor(to_rgba(path), magenta, team), cat, group, WES_LIC, WES_AUTH, WES_URL, 'wesnoth', extra='time=' + team)
        for path, cat, group in wesnoth_props(raw):
            add(to_rgba(path), cat, group, WES_LIC, WES_AUTH, WES_URL, 'wesnoth')
        for path, cat, group in cdda_items(raw):
            add(to_rgba(path), cat, group, 'CC-BY-SA-3.0', 'CDDA-Tilesets contributors (UltimateCataclysm)', CDDA_URL, 'cdda')
        for path, cat, group, lic, au in tuxemon_items(raw):
            a = to_rgba(path)
            for x0 in (0, 64):        # folha: frente e costas 64x64 na linha de cima; ícones de menu embaixo
                add(a[:64, x0:x0 + 64].copy(), cat, group, lic, au, TUX_URL, 'tuxemon')
        for a, cat, group, lic, au, url, layers in lpc_composites(raw, n=100, rng=rng, heads=LPC_ANIMAL_HEADS):
            for row in range(4):
                for col in (0, 4):
                    fr = a[row * 64:(row + 1) * 64, col * 64:(col + 1) * 64].copy()
                    add(fr, cat, group, lic, au, url, 'lpc', extra='|'.join(layers))

    if args.extra and not args.so_v1:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import fontes_extra as FX   # -I tira a pasta do script do path
        gens = [FX.wesnoth_addons_items(args.extra, rng, raw_main=raw), FX.crawl_main_items(args.extra, rng, raw_main=raw), FX.cdda_extra_items(args.extra, rng)]
        for gen in gens:
            for a, cat, group, lic, au, url, src, modo in gen:
                add(a, cat, group, lic, au, url, src, modo=modo)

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
    if args.v1_splits:   # grupos que já existiam no v1 mantêm o split do v1 (sem vazamento ao comparar com o v0.1)
        v1 = {r['grupo']: r['split'] for r in csv.DictReader(open(args.v1_splits))}
        kept = sum(1 for g in split_of if g in v1)
        for g in split_of:
            if g in v1: split_of[g] = v1[g]
        stats['grupos_split_v1'] = kept
    for it in items: it['split'] = split_of[it['grupo']]

    with open(os.path.join(out, 'metadata.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(items[0].keys())); w.writeheader(); w.writerows(items)
    summary = {'total': len(items), 'stats': stats}
    for key in ('fonte', 'categoria', 'resolucao', 'split', 'licenca', 'modo'):
        summary[key] = {}
        for it in items: summary[key][it[key]] = summary[key].get(it[key], 0) + 1
    summary['categoria_x_split'] = {c: {s: sum(1 for it in items if it['categoria'] == c and it['split'] == s) for s in ('treino', 'validacao', 'teste')} for c in CATS}
    summary['resolucao_x_split'] = {r: {s: sum(1 for it in items if it['resolucao'] == r and it['split'] == s) for s in ('treino', 'validacao', 'teste')} for r in ('baixa', 'media', 'alta')}
    summary['grupos'] = len(groups)
    summary['fonte_x_categoria'] = {f: {c: sum(1 for it in items if it['fonte'] == f and it['categoria'] == c) for c in CATS} for f in sorted({it['fonte'] for it in items})}
    summary['modo_x_split'] = {m: {s: sum(1 for it in items if it['modo'] == m and it['split'] == s) for s in ('treino', 'validacao', 'teste')} for m in MODOS}
    json.dump(summary, open(os.path.join(out, 'summary.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(summary, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
