"""Fontes extras do dataset pixely v2: animais, antropomórficos e resolução alta (ver raw_extra/RELATORIO.md).

Cada função `<fonte>_items(raw_extra, rng)` produz tuplas
    (rgba_uint8, categoria, grupo, licenca, autoria, url, fonte, modo)
com o sprite JÁ em escala nativa e recortado no bbox. O build principal ainda aplica filtro de tamanho,
dedup (hash + dHash) e CAPS. Download: ./fetch_sources_extra.sh raw_extra (commits fixos).

Uso isolado (contagem + folhas de contato): python3 -I fontes_extra.py raw_extra <dir_saida> [--contra data_v2]
"""
import os, sys, re, csv, json, random, hashlib
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from build_dataset import (to_rgba, crop, native_scale, n_colors, dhash, res_class, components, team_recolor,
                           wesnoth_magenta, WES_SKIP, CDDA_PESSOA, CDDA_ANTRO, CDDA_ZUMBI, HIPER_MIN_CORES)

FRAMES_POR_UNIDADE = 16  # quadros (poses distintas) por unidade; o grupo inteiro fica num só split
FRAMES_FOCO = 40         # animal e antropomórfico (foco do v2): mais poses por unidade, mesmo grupo

def _prep(a):
    """Escala nativa (desfaz ampliação inteira por nearest) + recorte no bbox. None se vazio."""
    k = native_scale(a)
    if k > 1: a = a[::k, ::k]
    return crop(a)

def _modo_wes(c):
    return 'hiper_realista' if c.shape[0] > 64 and n_colors(c) >= HIPER_MIN_CORES else 'realista'

def _w(alts):  # palavra inteira no caminho: 'bat' não casa com 'battle'
    return r'(?<![a-z])(' + alts + r')(?![a-z])'

# ---------------------------------------------------------------- Wesnoth: add-ons (UMC)
# Política do servidor de add-ons (src/server/campaignd/server.cpp, default_license_notice): todo conteúdo GPL v2+,
# exceto arte/áudio marcados explicitamente como Creative Commons (ART_LICENSE ou <arquivo>.license).
WES_ADDONS = {  # pasta em raw_extra -> (repo, licença declarada no repo, autoria)
    'wes_war_of_legends': ('knyghtmare/War_of_Legends', 'GPL-2.0-or-later', 'War of Legends contributors (knyghtmare et al.)'),
    'wes_loti': ('Dugy/Legend_of_the_Invincibles', 'GPL-3.0', 'Legend of the Invincibles contributors (Dugy et al.)'),
    'wes_archaic_era': ('doofus-01/wesnoth-Archaic_Era', 'CC-BY-SA-4.0', 'Archaic Era contributors (doofus-01 et al.)'),
    'wes_flight_freedom': ('cooljeanius/Flight_Freedom', 'GPL-2.0-or-later', 'Flight to Freedom contributors'),
    'wes_aria': ('knyghtmare/wesnoth-Aria_of_the_Dragon_Slayer', 'GPL-2.0-or-later;GPL-3.0', 'Aria of the Dragon Slayer contributors (knyghtmare et al.)'),
    'wes_song_winds': ('knyghtmare/wesnoth-A_Song_of_the_Winds', 'GPL-2.0-or-later;GPL-3.0', 'A Song of the Winds contributors (knyghtmare et al.)'),
    'wes_war_jewel': ('knyghtmare/wesnoth-War_of_the_Jewel', 'GPL-2.0-or-later;GPL-3.0', 'War of the Jewel contributors (knyghtmare et al.)'),
    'wes_anlera': ('rwallac/ANLEra', 'GPL-2.0-or-later', 'ANL Era contributors (ver ART_LICENSE.txt)'),
    'wes_after_storm': ('project-ethea/After_the_Storm', 'GPL-2.0-or-later', 'Iris Morelle et al. (ver ART_LICENSE.md)'),
    'wes_iftu': ('project-ethea/Invasion_from_the_Unknown', 'GPL-2.0-or-later', 'Iris Morelle et al. (ver ART_LICENSE.md)'),
    'wes_rootless': ('AnekronCZ/The_Rootless', 'GPL-3.0;CC-BY-SA-4.0', 'The Rootless contributors (AnekronCZ et al.)'),
    'wes_ashen_hearts': ('knyghtmare/Ashen_Hearts', 'GPL-2.0-or-later;GPL-3.0', 'Ashen Hearts contributors (knyghtmare et al.)'),
    'wes_wild_frontiers': ('virtualghetto/Wild_Frontiers', 'GPL-2.0-or-later', 'Wild Frontiers contributors'),
    'wes_new_order': ('nemaara/A_New_Order', 'GPL-2.0-or-later', 'A New Order contributors (Arkadiusz D. Danilecki et al.)'),
    'wes_terrador': ('cooljeanius/The_War_of_Terrador', 'GPL-2.0-or-later', 'The War of Terrador contributors (ver ART_LICENSE)'),
    'wes_eom': ('sevu/EoM', 'GPL-2.0-or-later', 'Era of Myths contributors (sevu et al.)'),
    'wes_eoma_resources': ('inferno8/wesnoth-Era_of_Magic_Resources', 'CC-BY-SA-4.0;GPL-2.0-or-later', 'Era of Magic contributors (inferno8 et al.; ver ART_LICENSE)'),
    'wes_marinaccio_dragons': ('slavrenyuk/Rich_Marinaccios_Dragons', 'GPL-2.0-or-later', 'Rich Marinaccio (dragões) e contribuidores'),
    'wes_tales_of_two': ('Ley-line/Tales_of_Two', 'GPL-2.0-or-later', 'Tales of Two contributors'),
    'wes_german_era': ('Refumee/TBfW_German_Community_Era', 'GPL-2.0-or-later', 'German Community Era contributors (Refumee et al.)'),
    'wes_ilthan': ('Tinend/Wesnoth-Era-of-Ilthan', 'GPL-2.0-or-later', 'Era of Ilthan contributors (Tinend et al.)'),
    'wes_idaamub': ('rodolphecombe/idaamub', 'GPL-3.0', 'idaamub contributors (rodolphecombe et al.)'),
    'wes_earths_gut': ('cooljeanius/The_Earths_Gut', 'GPL-2.0-or-later', "The Earth's Gut contributors (anonymissimus et al.)"),
    'wes_revenge': ('rps29/wesnoth-campaign-the-revenge', 'GPL-3.0', 'The Revenge contributors (rps29 et al.)'),
    'wes_unstoppable_legion': ('cooljeanius/The_Unstoppable_Legion', 'GPL-2.0-or-later', 'The Unstoppable Legion contributors'),
}
# facção (pasta) que vence as palavras-chave (revisão visual: 'salamanders' do Era of Magic são lagartos humanoides armados)
WES_PASTA_FORCADA = {'darkblood-salamanders': 'antropomorfico', 'darkblood-saurians': 'antropomorfico', 'lizard_alliance': 'antropomorfico'}
# facção (pasta) -> categoria, usada só quando nenhuma palavra-chave casou (padrão seria 'personagem'); None = descarta
WES_PASTA = {
    'khthon': 'animal', 'animals': 'animal', 'xylash': 'animal', 'menagerie': None,
    'carapaces': 'antropomorfico', 'minotaurs': 'antropomorfico', 'lizard_alliance': 'antropomorfico',
    'meloen': 'npc_monstro', 'despair': 'npc_monstro', 'birilaz': 'npc_monstro', 'souls': 'npc_monstro', 'ekimmu': 'npc_monstro',
    'aberrations': 'npc_monstro', 'abstractions': 'npc_monstro', 'nightmares': 'npc_monstro', 'fungus': 'npc_monstro',
    'steelhive': 'npc_monstro', 'clockwork': 'npc_monstro', 'alien-verlissh': 'npc_monstro', 'shaxthal': 'npc_monstro',
    'celestials': 'npc_monstro', 'devlings': 'npc_monstro', 'elementals': 'npc_monstro', 'dread': 'npc_monstro',
    'true-elementals': 'npc_monstro', 'gobots': 'npc_monstro', 'ice-beings': 'npc_monstro', 'desert_undead': 'npc_monstro',
    'swamp_undead': 'npc_monstro', 'special': None, 'fake': None, 'portal': None, 'destroyers-portals': None,
}
WES_EXTRA_SKIP = re.compile(r'portrait|/attacks/|/projectiles/|/halo/|/misc/|/icons?/|-sheet|/old/|ellipse|/terrain/|/items/|naia/'
                            r'|flash|spark|beam|missile|bolt|/orbs?[-_/.]|blast|explos|aura|vortex|portal|lightning|fireball|smoke|cloud|teleport|summon|-magic|magic-|spell|-glow|-flame|flames?[-_]\d'
                            r'|[-_](die|death|dying|dead|disintegrat\w*|dissolve)[-_.\d]')   # quadros de morte viram partículas
WES_REGRAS = [   # primeira que casar no caminho relativo (minúsculo)
    (_w(r'riders?|rider\w*|knights?|cavalry|horseman|horsemen|paladin|lancer|dragoon|cataphract'), 'personagem'),
    (_w(r'drakes?|drakish|drakelings?|saurians?|saurian\w*|lizard\w*|merfolk|mer\w*|mermaid|merman|nagas?|naga\w*|triton|siren|gnolls?|kobolds?|minotaurs?|werewol(f|ves)|wolfm[ae]n|ratm[ae]n|ratkin|rat_?folk|catfolk|felids?|centaurs?|harp(y|ies)|satyrs?|fauns?|frogfolk|toadfolk|tengu|birdm[ae]n|avians?|garuda|dragonborn|dragonkin|beastm[ae]n|kitsune|lizardm[ae]n|troglodytes?|sphinx|bugbears?|hobgoblins?'), 'antropomorfico'),
    (_w(r'ships?|boats?|galleys?|galleons?|carts?|wagons?|catapults?|ballistae?|ballista|cannons?|tanks?|vehicles?|siege|towers?|barges?|rafts?|canoes?|skiffs?|airship|balloon|chariot'), 'prop'),
    (_w(r'undead|skeleton\w*|zombies?|ghosts?|ghouls?|wraiths?|lich\w*|demons?|devils?|imps?|golems?|elementals?|trolls?|ogres?|giants?|woses?|treants?|ents|slimes?|oozes?|horrors?|abominations?|spirits?|shades?|spectres?|specters?|vampires?|mumm(y|ies)|banshees?|devlings?|celestials?|angels?|bone\w*|revenants?|deathblades?|necro\w*|fiends?|shadows?|phantoms?|nightgaunts?|eyes?|tentacles?|wisps?|yetis?|ettins?|cyclops|chimera|hydra|beholder|monsters?'), 'npc_monstro'),
    (_w(r'wol(f|ves)|bats?|spiders?|scorpions?|serpents?|snakes?|horses?|bears?|boars?|ravens?|crows?|falcons?|eagles?|hawks?|crabs?|ants?|beetles?|wyrms?|wyrmlings?|wyverns?|dragons?|gryphons?|griffons?|griff\w*|cats?|dogs?|hounds?|rats?|lions?|tigers?|panthers?|elephants?|mammoths?|rhinos?|deer|stags?|elks?|fish|sharks?|squids?|octopus\w*|krakens?|turtles?|tortoises?|crocodiles?|alligators?|rocs?|birds?|owls?|phoenix|beasts?|worms?|insects?|mosquito\w*|wasps?|bees?|toads?|frogs?|camels?|oxen|ox|bulls?|cows?|goats?|sheep|pigs?|piglets?|hogs?|mules?|donkeys?|apes?|gorillas?|monkeys?|baboons?|jackals?|hyenas?|foxes|fox|weasels?|stoats?|moles?|bugs?|locusts?|mantis|slugs?|snails?|leech\w*|eels?|seahorses?|dolphins?|whales?|seals?|walrus\w*|penguins?|vultures?|pegasus|unicorns?|basilisks?|cockatrices?|drakeling|salamanders?|caribe|scarabs?|cuttlefish|jellyfish|lynx|bison|buffalo|yaks?|lizards?'), 'animal'),
    (r'.', 'personagem'),
]

def _nc_nd_paths(repo_dir):
    """Arquivos listados sob seções 'CC BY-NC...' (não livres) nos ART_LICENSE*.md: EXCLUÍDOS."""
    out = set()
    for dp, dn, fn in os.walk(repo_dir):
        if '.git' in dp: continue
        for f in fn:
            if not f.upper().startswith('ART_LICENSE'): continue
            base = os.path.relpath(dp, repo_dir)
            nonfree = False
            for line in open(os.path.join(dp, f), errors='replace'):
                if line.startswith('#') or re.match(r'^[A-Z].*\(CC', line):
                    if re.search(r'\(CC', line): nonfree = bool(re.search(r'NC|ND', line.split('(CC', 1)[1]))
                m = re.match(r'\s*\*\s+(\S+\.png)', line)
                if m and nonfree: out.add(os.path.normpath(os.path.join(base, m.group(1))))
    return out

def wesnoth_addons_items(raw_extra, rng, raw_main=None):
    magenta = wesnoth_magenta(raw_main or os.path.join(os.path.dirname(raw_extra.rstrip('/')), 'raw'))
    teams = ['red', 'blue', 'green', 'purple', 'black', 'brown', 'orange', 'white', 'teal', 'gold']
    for key in sorted(WES_ADDONS):
        repo, lic, auth = WES_ADDONS[key]
        root = os.path.join(raw_extra, key)
        if not os.path.isdir(root): continue
        bad = _nc_nd_paths(root)
        units = {}
        for dp, dn, fn in os.walk(root):
            dn.sort()
            if '.git' in dp: continue
            rel = os.path.relpath(dp, root)
            for f in sorted(fn):
                if not f.endswith('.png'): continue
                relf = os.path.normpath(os.path.join(rel, f))
                low = '/' + relf.lower()
                if relf in bad or WES_SKIP.search(low) or WES_EXTRA_SKIP.search(low): continue
                forc = [WES_PASTA_FORCADA[p] for p in rel.lower().split(os.sep) if p in WES_PASTA_FORCADA]
                cat = forc[-1] if forc else next(c for rx, c in WES_REGRAS if re.search(rx, low))
                if cat == 'personagem':   # nenhuma palavra-chave: decide pela facção (pasta), se conhecida
                    pastas = [p.lower() for p in rel.split(os.sep)]
                    hit = [WES_PASTA[p] for p in pastas if p in WES_PASTA]
                    if hit:
                        if hit[-1] is None: continue
                        cat = hit[-1]
                unit = re.sub(r'\d+$', '', re.split(r'[-+_.]', f[:-4])[0].lower())
                parts = rel.split(os.sep)
                top = parts[parts.index('units') + 1] if 'units' in parts and parts.index('units') + 1 < len(parts) else (parts[-1] if parts != ['.'] else '')
                g = f'wes_addon/{key[4:]}/{top}'          # grupo = add-on + pasta da facção/linha de unidades
                units.setdefault((g, rel, unit), []).append((os.path.join(dp, f), cat))
        for (g, rel, unit) in sorted(units):
            fs = units[(g, rel, unit)]
            bases = [x for x in fs if not re.search(r'\d', os.path.basename(x[0]))]
            rest = [x for x in fs if x not in bases]; rng.shuffle(rest)
            team = rng.choice(teams)
            lim = FRAMES_FOCO if fs[0][1] in ("animal", "antropomorfico") else FRAMES_POR_UNIDADE
            for path, cat in (bases + rest)[:lim]:
                try: a = to_rgba(path)
                except Exception: continue
                c = _prep(team_recolor(a, magenta, team))
                if c is None: continue
                yield c, cat, g, lic, auth, f'https://github.com/{repo}', 'wesnoth_addons', _modo_wes(c)

# ---------------------------------------------------------------- Dungeon Crawl (repo principal)
CRAWL_ANIMAL = {'animals', 'aquatic', 'mutantbeast'}
CRAWL_ANTRO_MON = {'demihumanoids', 'draco'}
CRAWL_SKIP = {'tentacles', 'sprint', 'statues', 'player', 'panlord'}
CRAWL_PLAYER_ANTRO = re.compile(r'^(barachi|centaur|gale_centaur|draconian|formicid|frog|gnoll|kobold|minotaur|merfolk|naga|octopode|tengu|armataur|anemocentaur|felid|spriggan|lorc)')
CRAWL_PLAYER_MONSTRO = re.compile(r'^(ghoul|mummy|vampire|revenant|poltergeist|shadow|vine_stalker|gargoyle|oni|troll|djinni|demonspawn)')

def _crawl_unknown(raw_main):
    p = os.path.join(raw_main, 'crawl_tiles', 'TILES_UNDER_UNKNOWN_LICENSE.md')
    return set(re.findall(r'(\S+\.png)', open(p).read())) if os.path.exists(p) else None

def crawl_main_items(raw_extra, rng, raw_main=None):
    bad = _crawl_unknown(raw_main or os.path.join(os.path.dirname(raw_extra.rstrip('/')), 'raw'))
    if bad is None: raise SystemExit('precisa de raw/crawl_tiles/TILES_UNDER_UNKNOWN_LICENSE.md (fetch_sources.sh)')
    bad_names = {os.path.basename(b) for b in bad}
    base = os.path.join(raw_extra, 'crawl_main', 'crawl-ref', 'source', 'rltiles')
    for sub in ('mon', 'player/base'):
        for dp, dn, fn in os.walk(os.path.join(base, sub)):
            dn.sort()
            rel = os.path.relpath(dp, base); parts = rel.split(os.sep)
            for f in sorted(fn):
                if not f.endswith('.png') or f in bad_names: continue
                name = f[:-4]
                if parts[0] == 'mon':
                    top = parts[1] if len(parts) > 1 else ''
                    if top in CRAWL_SKIP: continue
                    cat = 'animal' if top in CRAWL_ANIMAL else ('antropomorfico' if top in CRAWL_ANTRO_MON else 'npc_monstro')
                    g = 'crawl_main/' + '/'.join(parts[1:3]) + '/' + re.sub(r'[\d_]+$', '', name)
                else:
                    cat = 'antropomorfico' if CRAWL_PLAYER_ANTRO.match(name) else ('npc_monstro' if CRAWL_PLAYER_MONSTRO.match(name) else 'personagem')
                    g = 'crawl_main/player/' + re.split(r'[\d_]', name)[0]
                c = _prep(to_rgba(os.path.join(dp, f)))
                if c is None: continue
                yield c, cat, g, 'CC0-1.0', 'Dungeon Crawl Stone Soup artists (ver github.com/crawl/tiles ARTISTS.md)', 'https://github.com/crawl/crawl', 'crawl_main', 'realista'

# ---------------------------------------------------------------- Cataclysm DDA: outros tilesets
CDDA_TILESETS = {  # tileset -> modo (rótulo fraco). Descartados após revisão visual (folha de contato):
    # HollowMoon (silhuetas monocromáticas), GiantDays/NeoDays/Retrodays (glifos estilo ASCII): pouca informação de pixel art
    'MShockXotto+': 'realista', 'BrownLikeBears': 'chibi',
}

# lista de PERMISSÃO de animais reais (e dinossauros): o resto do bestiário do CDDA é aberração, fae, robô ou humano
CDDA_ANIMAL = re.compile(r'^(?!.*(skeleton|zomb|zom|fae|gummy|marshmallow|globule|cocoon|imaginifer|renfield|changeling|shark|xe_|halloween|dragon|kraken|owlbear|loup|wild_hunt|thornhound|tindalos|octupus|swarm|mosquito_dream|dream|fowler|claw_hunter|monstrous|giant_appendage|meat)).*('
    r'ant|ant_\w+|antlion\w*|aphid|auk|bear|bear_\w+|beaver|giant_beaver|big_rat|bison|bluejay|boar\w*|bullfrog\w*|butterfly|camelops|cardinal|cat|cat_\w+|caterpillar\w*|centipede\w*|chickadee|chicken\w*|cicada\w*|cockroach|giant_cockroach\w*|large_cockroach|coot|cormorant|cow\w*|coyote|crocodile|crow|deer\w*|direwolf|diving_\w+|dog|dog_\w+|dragonfly|dragonfly_naiad|duck\w*|ferret|finch\w*|firefly\w*|fish\w*|fly|fly_larva|frog|frog_mother|gartersnake|goat\w*|goose\w*|gracke|grasshopper\w*|grebe|grouse|great_kiskadee|horse\w*|hummingbird|lab_rat|lady_bug\w*|llama|locust\w*|macaw|mammoth|mantis\w*|mastodon|mole_cricket|moorhen|moose\w*|mosquito\w*|moth\w*|opossum|otter|pack_rat|parrot|pheasant|pig\w*|pigeon|raven|rattlesnake|reindeer|robin|sabcat\w*|salamander_tiny|sheep|silverfish|skink\w*|skunk|slug|snail\w*|sparrow|spitting_lizard|stagmoose|strider|tadpole\w*|tiger|toucan|turkey\w*|tusked_moose\w*|wasp\w*|water_scorpion\w*|waxwing|woodlouse|woodpecker|worm|american_zebra|albino_penguin|large_claw_sloth|scotts_horse|soergoat|spider_gum|'
    r'acrocanthosaurus|apatosaurus|ceratosaurus|coelophysis|dilophosaurus|eoraptor|seratosaurus|silophosaurus|siats|spinosaurus|tenontosaurus|torvosaurus|tyrannosaurus|shortface|\w*saurus|\w*raptor|\w*ceratops|\w*onychus)$')
CDDA_HUMANO_X = re.compile(r'^(renfield\w*|hedge_\w+|hollow_tribal\w*|wild_huntsman|fetch_child|horse_police_rider|uica_imaginifer\w*|old_imaginifer\w*|wraitheon_imaginifer\w*|march_lord\w*|forgedwarves|stiltwalker)$')
CDDA_ANTRO_X = re.compile(r'^(goblin_\w+|orc_\w+|zorc|ogre_mage|xe_troll\w*|loup_garou|pooka_aspirant|redcap_aspirant|euzhvil_\w+|ratatosk_children)$')

def cdda_extra_items(raw_extra, rng):
    for ts in sorted(CDDA_TILESETS):
        base = os.path.join(raw_extra, 'cdda_extra', 'gfx', ts)
        for dp, dn, fn in os.walk(base):
            dn.sort()
            if 'scrap' in dp.split(os.sep): continue
            for f in sorted(fn):
                if not (f.startswith('mon_') and f.endswith('.png')): continue
                name = f[4:-4]
                if CDDA_PESSOA.match(name) or CDDA_HUMANO_X.match(name): cat = 'personagem'
                elif CDDA_ANTRO.match(name) or CDDA_ANTRO_X.match(name): cat = 'antropomorfico'
                elif CDDA_ZUMBI.match(name): cat = 'npc_monstro'
                elif CDDA_ANIMAL.search(name): cat = 'animal'
                else: cat = 'npc_monstro'   # padrão conservador: só é 'animal' o que está na lista de animais reais
                a = to_rgba(os.path.join(dp, f))
                # alguns arquivos trazem variações lado a lado (sazonais/animação): fatia por componente
                comps = components(a) if a.shape[1] >= 2 * a.shape[0] else [a]
                for c in comps[:4]:
                    c = _prep(c)
                    if c is None: continue
                    # grupo = nome do monstro SEM o tileset: o mesmo monstro em tilesets derivados (NeoDays<-RetroDays)
                    # fica no mesmo grupo, e o build já agrupa o UltiCa por 'cdda/<nome>'
                    g = 'cdda/' + re.sub(r'(_(small|large|giant|mega|huge|s|m|f|mf|\d))+$', '', name)
                    yield c, cat, g, 'CC-BY-SA-3.0', f'CDDA-Tilesets contributors ({ts}; ver gfx/{ts}/tileset.txt)', 'https://github.com/I-am-Erk/CDDA-Tilesets', 'cdda_extra', CDDA_TILESETS[ts]

FONTES = {'wesnoth_addons': wesnoth_addons_items, 'crawl_main': crawl_main_items, 'cdda_extra': cdda_extra_items}

# ---------------------------------------------------------------- teste: contagem, dedup e folhas de contato
def main():
    import argparse
    ap = argparse.ArgumentParser(); ap.add_argument('raw_extra'); ap.add_argument('out')
    ap.add_argument('--contra', help='dataset já construído (metadata.csv + images/) para dedup')
    ap.add_argument('--fontes', default=','.join(FONTES)); ap.add_argument('--contato', type=int, default=160)
    a = ap.parse_args()
    rng = random.Random(1337)
    seen_hash, seen_dh = set(), {}
    if a.contra:
        for r in csv.DictReader(open(os.path.join(a.contra, 'metadata.csv'))):
            c = np.array(Image.open(os.path.join(a.contra, 'images', r['id'] + '.png')).convert('RGBA'))
            seen_hash.add(hashlib.sha1(c.tobytes() + bytes(c.shape[:2])).hexdigest())
            seen_dh[dhash(c) + f'{c.shape[0]}x{c.shape[1]}'] = r['grupo']
    os.makedirs(os.path.join(a.out, 'images'), exist_ok=True)
    rows, st = [], {'tamanho': 0, 'dup_exata': 0, 'dup_dhash': 0}
    for fonte in a.fontes.split(','):
        for c, cat, g, lic, auth, url, src, modo in FONTES[fonte](a.raw_extra, rng):
            h, w = c.shape[:2]
            if h < 8 or w < 8 or h > 256 or w > 256 or (c[..., 3] > 0).sum() < 40: st['tamanho'] += 1; continue
            hx = hashlib.sha1(c.tobytes() + bytes(c.shape[:2])).hexdigest()
            if hx in seen_hash: st['dup_exata'] += 1; continue
            dh = dhash(c) + f'{h}x{w}'
            if dh in seen_dh and seen_dh[dh] != g: st['dup_dhash'] += 1; continue
            seen_hash.add(hx); seen_dh[dh] = g
            iid = f'x{len(rows):05d}'
            Image.fromarray(c).save(os.path.join(a.out, 'images', iid + '.png'))
            rows.append({'id': iid, 'fonte': src, 'categoria': cat, 'resolucao': res_class(h), 'modo': modo, 'grupo': g, 'licenca': lic, 'autoria': auth, 'url': url})
    with open(os.path.join(a.out, 'metadata.csv'), 'w', newline='') as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0])); wr.writeheader(); wr.writerows(rows)
    def tab(k1, k2):
        t = {}
        for r in rows: t.setdefault(r[k1], {}).setdefault(r[k2], 0); t[r[k1]][r[k2]] += 1
        return t
    summ = {'total': len(rows), 'descartes': st, 'grupos': len({r['grupo'] for r in rows}),
            'fonte_x_categoria': tab('fonte', 'categoria'), 'fonte_x_resolucao': tab('fonte', 'resolucao'), 'fonte_x_modo': tab('fonte', 'modo')}
    json.dump(summ, open(os.path.join(a.out, 'summary.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(summ, ensure_ascii=False, indent=1))
    if a.contato:
        from contato import sheet, CORES_FONTE
        CORES_FONTE.update({'wesnoth_addons': (60, 200, 230), 'crawl_main': (230, 120, 60), 'cdda_extra': (180, 120, 230)})
        os.makedirs(os.path.join(a.out, 'contato'), exist_ok=True)
        for cat in sorted({r['categoria'] for r in rows}):
            sel = [r for r in rows if r['categoria'] == cat]; random.Random(0).shuffle(sel)
            sel = sorted(sel[:a.contato], key=lambda r: (r['fonte'], r['grupo']))
            sheet(sel, a.out, f'{cat} ({len(sel)} de {sum(r["categoria"] == cat for r in rows)})').save(os.path.join(a.out, 'contato', cat + '.png'))

if __name__ == '__main__':
    main()
