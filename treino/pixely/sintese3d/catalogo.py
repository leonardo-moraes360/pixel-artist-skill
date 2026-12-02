"""Catálogo da rodada em escala da síntese 3D (dataset v6s): personagem -> modelo, licença, autoria, URL e animações.

Gera `catalogo_v6s.json` com um trabalho por (personagem, variação, animação). As alturas (96, 112, 128) ficam com o
`lote.py`. Regras do dono (proposta `docs/propostas/2026-12-01-sintese-3d-96-128.md`):
- só fontes aprovadas: KayKit (git), Kenney e OpenGameArt baixados à mão pelo dono, com licença por item;
- `grupo` por corpo: altura, skin, roupa e animação são variações do mesmo grupo;
- quadrúpedes ficam fora desta rodada (Khronos Fox, Kenney Cube Pets);
- sem logo nem marca de terceiros; Rock Golem só entra quando o dono baixar de novo (`--com-golem`).

Animações: lista explícita ou `auto`. No `auto`, as ações do arquivo são lidas com o `bpy` e escolhidas por regex, até
uma de cada tipo: andar, correr, parado, ataque (variações de arma, estrafe e "turn" ficam de fora).

Uso (venv com bpy): python treino/pixely/sintese3d/catalogo.py sintese3d_local treino/pixely/sintese3d/catalogo_v6s.json
"""
import os, re, sys, json, subprocess, argparse

KK = 'kaykit/addons/kaykit_character_pack_adventures/Characters/gltf'
KM = 'kenney/Mini Characters/_extraido/kenney_mini-characters/Models/GLB format'
KP = 'kenney/Animated Characters Protagonists/_extraido/kenney_animated-characters-protagonists'
KR = 'kenney/Animated Characters Retro/_extraido/kenney_animated-characters-retro'
KS = 'kenney/Animated Characters Survivors/_extraido/kenney_animated-characters-survivors'
RPG = 'oga/LowPoly RPG Characters/_extraido/rpg_characters_-_nov_2020/RPG Characters - Nov 2020/Blends'
MOD = 'oga/Modular RPG Characters/_extraido/modular_rpg_characters/modular_rpg_characters'

KAYKIT = ('CC0-1.0', 'Kay Lousberg (KayKit Adventurers 1.0)', 'https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0/tree/672074b7')
KENNEY = ('CC0-1.0', 'Kenney (www.kenney.nl)')
MONSTROS = {'oga_horror', 'oga_goblin', 'oga_troll', 'oga_warwolf', 'oga_mutant', 'oga_lizardman', 'oga_mudeater', 'oga_golem',
            'k_mini_zombie', 'k_mini_alien', 'k_mini_robot'}

TIPOS = [   # (tipo, regex de inclusão, regex de exclusão)
    ('andar', r'walk', r'back|strafe|left|right|melee|bow|staff|spear|sword|armed|sexy|crossbow|pistol|range|wheelchair|turn'),
    ('correr', r'run|sprint|jog', r'back|strafe|left|right|melee|bow|staff|spear|sword|armed|turn|skid|stop|enter|weapon|flee'),
    ('parado', r'idle', r'combat|attack|weapon|melee|armed|bow|staff|crossbow|wand|submissive|sleep|2h|1h|flair|new'),
    ('ataque', r'attack|slash|chop|swing|punch|cast|shoot', r'idle|ranged|dual|two|left|2h|enter|loop|raise'),
    ('voar', r'fly|flying', r'idle|attack|death|land|takeoff'),   # só criaturas voadoras têm
]

def acoes_do_arquivo(py, raiz, modelo):
    cod = ("import bpy,sys,json\nf=sys.argv[-1]\nbpy.ops.wm.read_factory_settings(use_empty=True)\n"
           "if f.endswith('.blend'): bpy.ops.wm.open_mainfile(filepath=f)\n"
           "elif f.endswith('.fbx'): bpy.ops.import_scene.fbx(filepath=f)\nelse: bpy.ops.import_scene.gltf(filepath=f)\n"
           "print('ACOES '+json.dumps([(a.name, a.frame_range[1]-a.frame_range[0]) for a in bpy.data.actions]))\n")
    r = subprocess.run([py, '-c', cod, os.path.join(raiz, modelo)], capture_output=True, text=True, timeout=300)
    linha = next((l for l in r.stdout.splitlines() if l.startswith('ACOES ')), None)
    return [n for n, d in json.loads(linha[6:]) if d >= 4] if linha else []

def escolher(nomes):
    out = []
    for tipo, inc, exc in TIPOS:
        cands = [n for n in nomes if re.search(inc, n, re.I) and not re.search(exc, n, re.I)]
        if cands: out.append(min(cands, key=lambda n: (len(n), n)))
    return out

def entradas(com_golem):
    E = []
    def add(id, modelo, lic, aut, url, anims, opts=(), variantes=None, quadros=8, modo='estilizado', cat=None, pix_opts=()):
        E.append({'id': id, 'modelo': modelo, 'licenca': lic, 'autoria': aut, 'url': url, 'anims': anims, 'opts': list(opts), 'pix_opts': list(pix_opts),
                  'variantes': variantes or {'': []}, 'quadros': quadros, 'modo': modo,
                  'categoria': cat or ('npc_monstro' if id in MONSTROS else 'personagem')})
    # KayKit Adventurers (git, CC0): uma arma por classe
    kk = {'Knight': ('^(1H_Sword_Offhand|2H_Sword|Badge_Shield|Rectangle_Shield|Spike_Shield)$', '1H_Melee_Attack_Chop'),
          'Barbarian': ('^(1H_Axe_Offhand|2H_Axe|Mug|Barbarian_Round_Shield)$', '1H_Melee_Attack_Chop'),
          'Mage': ('^(2H_Staff|Spellbook|Spellbook_open)$', 'Spellcast_Shoot'),
          'Rogue': ('^(2H_Crossbow|Knife|Knife_Offhand|Throwable)$', '1H_Ranged_Shoot'),
          'Rogue_Hooded': ('^(2H_Crossbow|Knife|Knife_Offhand|Throwable)$', '1H_Ranged_Shoot')}
    for nome, (ocultar, atk) in kk.items():
        add(f'kaykit_{nome.lower()}', f'{KK}/{nome}.glb', *KAYKIT, ['Walking_A', 'Running_A', 'Idle', atk], ['--ocultar', ocultar], modo='chibi')
    # Kenney Mini Characters (manual do dono, CC0): só personagens (cadeiras de rodas e acessórios ficam fora)
    for f in sorted(os.listdir(os.path.join(RAIZ, KM))):
        if f.startswith('character-') and f.endswith('.glb'):
            n = f[len('character-'):-4].replace('-', '_')
            add(f'k_mini_{n}', f'{KM}/{f}', *KENNEY, 'https://kenney.nl/assets/mini-characters', ['walk', 'sprint', 'idle', 'attack-melee-right'], modo='chibi')
    # Kenney Protagonists: corpo x skins compatíveis; animações em arquivos separados
    skins = {'character-medium': ['adventurer', 'criminal-masculine', 'skater-masculine'], 'character-feminine': ['cyborg-feminine', 'skater-feminine'],
             'character-small': ['adventurer', 'skater-masculine'], 'character-large': ['criminal-masculine', 'adventurer']}
    for corpo, ss in skins.items():
        add(f'k_prot_{corpo.split("-")[1]}', f'{KP}/Models/GLB format/{corpo}.glb', *KENNEY, 'https://kenney.nl/assets/animated-characters-protagonists',
            [('Walk', f'{KP}/Animations/GLB format/walk.glb'), ('Run', f'{KP}/Animations/GLB format/run.glb'),
             ('Idle', f'{KP}/Animations/GLB format/idle.glb'), ('Attack', f'{KP}/Animations/GLB format/attack.glb')],
            variantes={s: ['--pele', f'{KP}/Skins/{s}.png'] for s in ss})
    for pack, raiz_, url, ss in (('retro', KR, 'https://kenney.nl/assets/animated-characters-retro', ['humanFemaleA', 'humanMaleA', 'zombieFemaleA', 'zombieMaleA']),
                                 ('survivors', KS, 'https://kenney.nl/assets/animated-characters-survivors', ['survivorFemaleA', 'survivorMaleB', 'zombieA', 'zombieC'])):
        modelo = f'{raiz_}/Model/characterMedium.fbx'
        add(f'k_{pack}', modelo, *KENNEY, url, [('Run', f'{raiz_}/Animations/run.fbx'), ('Idle', f'{raiz_}/Animations/idle.fbx')],
            variantes={s: ['--pele', f'{raiz_}/Skins/{s}.png'] for s in ss})
    # OpenGameArt (manual do dono): licença e autoria do manifesto; animações explícitas onde o arquivo é especial
    oga = [
        ('oga_human_q', 'oga/Animated Human Low Poly/_extraido/Animated Human by @Quaternius/Animated Human by @Quaternius/Blend/Animated Human.blend', 'Animated Human Low Poly', 'auto', [], 'estilizado'),
        ('oga_darkpriest', 'oga/Dark Priest/Dark Priest.blend', 'Dark Priest', 'auto', [], 'estilizado'),
        ('oga_goblin', 'oga/Goblin/goblin-FINAL.blend', 'Goblin', 'auto', [], 'estilizado'),
        *[(f'oga_rpg_{c.lower()}', f'{RPG}/{c}.blend', 'LowPoly RPG Characters', 'auto', [], 'chibi') for c in ('Warrior', 'Wizard', 'Cleric', 'Monk', 'Ranger', 'Rogue')],
        ('oga_mudeater', 'oga/Mudeater (animated)/mudeater.blend', 'Mudeater (animated)', ['Walk.Male.L'], [], 'estilizado'),
        ('oga_executioner', 'oga/Rigged, textured Executioner/_extraido/exec_rigged.blend_/exec_rigged.blend', 'Rigged, textured Executioner', ['Armature.000Action'], [], 'estilizado'),
        ('oga_scifi', 'oga/SciFi Girl/Scifi_girl.blend', 'SciFi Girl', ['03 run', '01 idle'], [], 'estilizado'),
        ('oga_troll', 'oga/Troll Mauler/troll.blend', 'Troll Mauler', ['ArmatureAction'], [], 'realista'),
        ('oga_knight_anim', 'oga/Animated Knight/knight.blend', 'Animated Knight', 'auto', [], 'estilizado'),
        ('oga_knight_q', 'oga/LowPoly Animated Knight/_extraido/Knight Character by @Quaternius/Knight Character by @Quaternius/Blends/KnightCharacter.blend', 'LowPoly Animated Knight', 'auto', [], 'chibi'),
        ('oga_monk_cd', 'oga/Monk/MONK.blend', 'Monk', ['Idle.000'], [], 'estilizado'),
        ('oga_brigand', 'oga/Animated Defender AKA Brigand/_extraido/Defender/Defender.blend', 'Animated Defender AKA Brigand', ['Walk', 'Flee'], ['--sem-material', 'Weapon'], 'realista'),
        ('oga_archer', 'oga/Animated Archer/archer_version_3.blend', 'Animated Archer', 'auto', [], 'estilizado'),
        ('oga_female_mage', 'oga/Animated Female Mage/female_mage_v002.blend', 'Animated Female Mage', 'auto', [], 'estilizado'),
        ('oga_mage', 'oga/Animated Mage/mage.blend', 'Animated Mage', 'auto', [], 'estilizado'),
        ('oga_basic_male', 'oga/Basic male/_extraido/Male/Varsoi male.blend', 'Basic male', ['VM_walk', 'VM_run', 'VM_idle'], [], 'realista'),
        ('oga_dark_elf', 'oga/Dark Elf, game-ready and animated/_extraido/DarkElf-Final/DarkElf-Final.blend', 'Dark Elf, game-ready and animated', ['Run-flee', 'idle'], [], 'realista'),
        ('oga_warwolf', 'oga/WarWolf/WarWolf.blend', 'WarWolf', 'auto', [], 'realista'),
        ('oga_bezerker', 'oga/Animated Bezerker/berzerker_v002.blend', 'Animated Bezerker', 'auto', [], 'estilizado'),
        ('oga_mutant', 'oga/Mutant Grunt/mutant_grunt.blend', 'Mutant Grunt', 'auto', [], 'estilizado'),
        ('oga_lizardman', 'oga/Lizardman/_extraido/Lizardman/Lizardman2.blend', 'Lizardman', 'auto', [], 'estilizado'),
    ]
    if com_golem: oga.append(('oga_golem', 'oga/Rock Golem/RockGolem.blend', 'Rock Golem', 'auto', [], 'estilizado'))
    autoria_fixa = {'oga_warwolf': 'TripleSnail (animações e redução), ThetankOmeter (modelo original, BlendSwap 6773, CC0)',
                    'oga_mutant': 'laleksic (modelo), Nmn (design, CC0)',
                    'oga_golem': 'Dm3d (revisão), umask007 (rig e UV), hendori-sama (modelo original, BlendSwap 9415, CC-BY)'}
    man = {i['pasta']: i for i in json.load(open(os.path.join(RAIZ, 'oga', 'manifesto.json')))}
    # Rock Golem: a pasta atual tem só o .blend e a página do BlendSwap; licença e URL vêm da página do OGA lida antes
    fixos = {'Rock Golem': {'licenca': 'CC-BY-3.0', 'url': 'https://opengameart.org/content/rock-golem'}}
    for id_, modelo, pasta, anims, opts, modo in oga:
        i = man[pasta] if man.get(pasta, {}).get('status') == 'aceito' else fixos[pasta]
        add(id_, modelo, i['licenca'], autoria_fixa.get(id_, (i.get('autoria') or '').replace(';', ',')), i['url'], anims, opts, modo=modo)
    # Quaternius (download manual do dono, só packs com License.txt CC0; packs "Standard"/QAL ficam fora)
    QB = {'Base Characters': 'qt_base1', 'Base Characters 2': 'qt_base2'}
    for pasta, pre in QB.items():
        d = os.path.join(RAIZ, 'quaternius', pasta, 'Individual Characters', 'glTF')
        if not os.path.isdir(d): continue
        for f in sorted(os.listdir(d)):
            if f.endswith('.gltf'):
                add(f'{pre}_{f[:-5].lower()}', f'quaternius/{pasta}/Individual Characters/glTF/{f}', 'CC0-1.0',
                    f'Quaternius (quaternius.com, pack {pasta})', 'https://quaternius.com', 'auto', modo='estilizado')
    # Universal Base Characters (CC0) + animações da Universal Animation Library (CC0) + roupas do Modular Character
    # Outfits - Fantasy (CC0), todos no mesmo esqueleto: um grupo por corpo, visuais base/camponês/ranger
    UB = 'quaternius/Universal Base Characters[Standard]/Base Characters/Godot - UE'
    UAL = 'quaternius/Universal Animation Library[Standard]/Unreal-Godot/UAL1_Standard.glb'
    OUT = 'quaternius/Modular Character Outfits - Fantasy[Standard]/Exports/glTF (Godot-Unreal)/Outfits'
    if os.path.isdir(os.path.join(RAIZ, UB)) and os.path.exists(os.path.join(RAIZ, UAL)):
        for sexo in ('Male', 'Female'):
            vis = {'base': []}
            for roupa in ('Peasant', 'Ranger'):
                if os.path.exists(os.path.join(RAIZ, OUT, f'{sexo}_{roupa}.gltf')): vis[roupa.lower()] = ['--extra-modelo', f'{OUT}/{sexo}_{roupa}.gltf']
            add(f'qt_universal_{sexo.lower()}', f'{UB}/Superhero_{sexo}_FullBody.gltf', 'CC0-1.0',
                'Quaternius (quaternius.com, packs Universal Base Characters, Universal Animation Library e Modular Character Outfits - Fantasy)',
                'https://quaternius.com', [(n, UAL) for n in ('Walk_Loop', 'Jog_Fwd_Loop', 'Idle_Loop', 'Sword_Attack')], variantes=vis, modo='realista')
    # Quaternius, packs antigos com animação no próprio arquivo (License.txt CC0 em cada pack)
    QA = os.path.join(RAIZ, 'quaternius')
    uacp = os.path.join(QA, 'Ultimate Animated Character Pack', 'glTF')
    if os.path.isdir(uacp):
        fora = re.compile(r'^(Cow|Pug|Chef_Hat|Cowboy_Hair|Ninja_Male_Hair|VikingHelmet)\.gltf$')   # quadrúpedes e acessórios soltos
        for f in sorted(os.listdir(uacp)):
            if f.endswith('.gltf') and not fora.match(f):
                id_ = f'qt_uacp_{f[:-5].lower()}'
                if re.match(r'(goblin|zombie)', f, re.I): MONSTROS.add(id_)
                add(id_, f'quaternius/Ultimate Animated Character Pack/glTF/{f}', 'CC0-1.0',
                    'Quaternius (quaternius.com, Ultimate Animated Character Pack)', 'https://quaternius.com', 'auto', modo='estilizado')
    for pack, pre in (('Man pack', 'qt_man'), ('Woman Pack', 'qt_woman'), ('Alien Pack', 'qt_alien'), ('Robot Pack', 'qt_robot'), ('Monster Panck', 'qt_monster')):
        base = os.path.join(QA, pack)
        if not os.path.isdir(base): continue
        for raiz_, _, arqs in sorted(os.walk(base)):
            for f in sorted(arqs):
                if not f.endswith('.blend') or f.startswith('Smooth_') or re.search(r'Helmet|Bat|Dragon|Slime', f): continue   # suavizado = mesmo personagem
                id_ = f'{pre}_{f[:-6].lower()}'
                if pre in ('qt_alien', 'qt_monster'): MONSTROS.add(id_)
                add(id_, os.path.relpath(os.path.join(raiz_, f), RAIZ), 'CC0-1.0', f'Quaternius (quaternius.com, pack {pack})', 'https://quaternius.com', 'auto', modo='estilizado')
    # Quaternius: packs cuja licença veio da página salva pelo dono (CC0); Animated Human do Men Pack = duplicata do OGA
    PAG = {'Pirate kit': 'https://quaternius.com/packs/piratekit.html', 'Man Pack 2': 'https://quaternius.com/packs/animatedmen.html',
           'Women pack 2': 'https://quaternius.com/packs/animatedwoman.html', 'Zombie Pack': 'https://quaternius.com/packs/animatedzombie.html'}
    for pack, url in PAG.items():
        base = os.path.join(QA, pack)
        if not os.path.isdir(base): continue
        if pack == 'Pirate kit':
            d = os.path.join(base, 'glTF')
            for f in sorted(os.listdir(d)):
                if f.startswith('Characters_') and f.endswith('.gltf') and not re.search(r'Headless|Tentacle', f):
                    id_ = f'qt_pirate_{f[11:-5].lower()}'
                    if re.search(r'Skeleton|Shark|Mako', f): MONSTROS.add(id_)
                    add(id_, f'quaternius/{pack}/glTF/{f}', 'CC0-1.0', 'Quaternius (quaternius.com, pack Pirate Kit)', url, 'auto')
            continue
        for raiz_, _, arqs in sorted(os.walk(base)):
            for f in sorted(arqs):
                if not f.endswith('.blend') or re.search(r'smooth|Animated Human', f, re.I): continue
                id_ = f"qt_{pack.split()[0].lower()}2_{re.sub(r'[^a-z0-9]+', '_', f[:-6].lower())}"
                if 'zombie' in f.lower(): MONSTROS.add(id_)
                add(id_, os.path.relpath(os.path.join(raiz_, f), RAIZ), 'CC0-1.0', f'Quaternius (quaternius.com, pack {pack})', url, 'auto')
    # Quadrúpedes e criaturas: uma escala só pelo lado maior (comprimento), sem pedaços soltos de até 4 células
    QUAD = (['--encaixe', 'lado'], ['--sem-ilhas', '4'])
    add('khronos_fox', 'khronos/Models/Fox/glTF-Binary/Fox.glb', 'CC0-1.0 (modelo) + CC-BY-4.0 (rig, animação, conversão)',
        'PixelMannen (modelo); tomkranis (rig e animação); AsoboStudio e scurest (conversão glTF)',
        'https://github.com/KhronosGroup/glTF-Sample-Assets/tree/e124e8d8/Models/Fox', ['Walk', 'Run', 'Survey'],
        QUAD[0], cat='animal', pix_opts=QUAD[1], modo='realista')
    cp = 'kenney/Cube Pets · Kenney/_extraido/kenney_cube-pets_1.0/Models/GLB format'
    if os.path.isdir(os.path.join(RAIZ, cp)):
        for f in sorted(os.listdir(os.path.join(RAIZ, cp))):
            if f.startswith('animal-') and f.endswith('.glb') and 'fish' not in f:
                add(f'k_pet_{f[7:-4]}', f'{cp}/{f}', *KENNEY, 'https://kenney.nl/assets/cube-pets', ['walk', 'run', 'idle'], QUAD[0],
                    cat='animal', pix_opts=QUAD[1], modo='chibi')
    for arq, id_, cat in (('Ultimate Animated Character Pack/glTF/Cow.gltf', 'qt_uacp_cow', 'animal'), ('Ultimate Animated Character Pack/glTF/Pug.gltf', 'qt_uacp_pug', 'animal'),
                          ('Zombies/Characters/glTF/Characters_GermanShepherd.gltf', 'qt_zombies_germanshepherd', 'animal'),
                          ('Zombies/Characters/glTF/Characters_Pug.gltf', 'qt_zombies_pug', 'animal')):
        if os.path.exists(os.path.join(QA, arq)):
            add(id_, f'quaternius/{arq}', 'CC0-1.0', f"Quaternius (quaternius.com, pack {arq.split('/')[0]})", 'https://quaternius.com', 'auto', QUAD[0], cat=cat, pix_opts=QUAD[1])
    for raiz_, _, arqs in sorted(os.walk(os.path.join(QA, 'Monster Panck'))):
        for f in sorted(arqs):
            if f in ('Dragon.blend', 'Bat.blend'):
                add(f'qt_monster_{f[:-6].lower()}', os.path.relpath(os.path.join(raiz_, f), RAIZ), 'CC0-1.0', 'Quaternius (quaternius.com, pack Monster Pack)',
                    'https://quaternius.com', 'auto', QUAD[0], cat='npc_monstro', pix_opts=QUAD[1])
    dz = os.path.join(RAIZ, 'quaternius', 'Zombies', 'Characters', 'glTF')
    if os.path.isdir(dz):
        for f in sorted(os.listdir(dz)):
            if not f.endswith('.gltf') or 'SingleWeapon' in f or re.search(r'Pug|Shepherd', f): continue   # cães ficam fora (quadrúpedes)
            nome = f[:-5].replace('Characters_', '').lower()
            id_ = f'qt_zombies_{nome}'
            if nome.startswith('zombie'): MONSTROS.add(id_)
            add(id_, f'quaternius/Zombies/Characters/glTF/{f}', 'CC0-1.0', 'Quaternius (quaternius.com, pack Zombies)', 'https://quaternius.com', 'auto', modo='estilizado')
    # 3D Horror Game Monster: cada animação vem num FBX com o modelo
    i = man['3D Horror Game Monster']; H = 'oga/3D Horror Game Monster/_extraido/Poses/Poses'
    for nome in ('Walk', 'Run', 'Idle'):
        add('oga_horror', f'{H}/{nome}.fbx', i['licenca'], (i.get('autoria') or '').replace(';', ','), i['url'], [f'Armature|{nome}|BaseLayer'])
    # poses fixas (ações vazias ou vitrine giratória): 1 quadro por direção
    for id_, modelo, pasta, anim in (('oga_barbarian', 'oga/Rigged, textured Barbarian/_extraido/low_barbarian_rig_051/LOW_barbarian_rig_051.blend', 'Rigged, textured Barbarian', 'Armature.000Action'),
                                     ('oga_sinbad', 'oga/Sinbad the Ogre/_extraido/sinbad_blender/Sinbad.blend', 'Sinbad the Ogre', 'RunBase')):
        i = man[pasta]; add(id_, modelo, i['licenca'], (i.get('autoria') or '').replace(';', ','), i['url'], [anim], quadros=1, modo='realista')
    # Modular RPG (CC0): três visuais por corpo
    for sexo in ('male', 'female'):
        i = man['Modular RPG Characters']
        vis = {'leve': ['--mostrar', f'^human_{sexo}_(light_(armor|boots|gloves)|hair_1)$'],
               'medio': ['--mostrar', f'^human_{sexo}_(medium_(armor|boots|gloves)|hair_2)$'],
               'pesado': ['--mostrar', f'^human_{sexo}_(heavy_(armor|boots|gloves|helmet))$']}
        add(f'oga_modular_{sexo}', f'{MOD}/human_{sexo}.blend', i['licenca'], 'System G6 (Qoma)', i['url'],
            [f'human_{sexo}_run', f'human_{sexo}_idle'], variantes=vis, modo='realista')
    return E

def main():
    global RAIZ
    ap = argparse.ArgumentParser(); ap.add_argument('raiz'); ap.add_argument('saida'); ap.add_argument('--com-golem', action='store_true')
    a = ap.parse_args(); RAIZ = a.raiz; py = sys.executable; trabalhos = []; cache = {}
    for e in entradas(a.com_golem):
        anims = e['anims']
        if anims == 'auto':
            if e['modelo'] not in cache: cache[e['modelo']] = acoes_do_arquivo(py, RAIZ, e['modelo'])
            anims = escolher(cache[e['modelo']])
            if not anims: print('sem animação escolhida:', e['id'], cache[e['modelo']][:10]); continue
        for var, vopts in e['variantes'].items():
            for an in anims:
                nome, arq = (an if isinstance(an, (list, tuple)) else (an, None))
                opts = e['opts'] + vopts + (['--anim-arquivo', arq] if arq else [])
                trabalhos.append({'grupo': e['id'], 'variante': var, 'anim': nome, 'modelo': e['modelo'], 'opts': opts, 'quadros': e['quadros'],
                                  **({'pix_opts': e['pix_opts']} if e['pix_opts'] else {}),
                                  'licenca': e['licenca'], 'autoria': e['autoria'], 'url': e['url'], 'modo': e['modo'], 'categoria': e['categoria']})
    json.dump(trabalhos, open(a.saida, 'w'), indent=1, ensure_ascii=False)
    grupos = {t['grupo'] for t in trabalhos}
    print(json.dumps({'trabalhos': len(trabalhos), 'grupos': len(grupos)}, ensure_ascii=False))

RAIZ = '.'
if __name__ == '__main__':
    main()
