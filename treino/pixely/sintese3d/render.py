"""Síntese 3D (proposta, não aprovada para escala): renderiza um personagem 3D licenciado em 4 direções x N quadros.

Roda no Blender como módulo Python (`pip install bpy`), só em CPU (Cycles). Saída: um EXR multicamada por
(direção, quadro) com as passagens que a pixelização usa:
- `DiffCol` (albedo), `DiffDir` + `DiffInd` (luz difusa: vira 3 a 4 níveis de sombra), `GlossDir` (brilho pontual),
  `Combined` (alfa).

Câmera ortográfica com elevação fixa (3/4 de cima ou de frente), luz de três pontos (chave, preenchimento, recorte)
presa à câmera. A escala ortográfica é única para todos os quadros e direções do personagem, para a altura em células
não variar e os pés ficarem na mesma linha.

Uso (venv com bpy, Python 3.11): python treino/pixely/sintese3d/render.py <modelo.glb|.gltf|.fbx|.blend> <saida> --altura 112 [--quadros 8] [--anim Walk]
       [--elevacao 30] [--super 6] [--amostras 16] [--ocultar 'regex'] [--mostrar 'regex']
       [--anim-arquivo walk.glb] [--pele skin.png] [--exr-codec ZIP]
       python treino/pixely/sintese3d/render.py --servir <fd>     (usado pelo lote.py: um pedido por linha no stdin)

No modo `--servir`, uma sessão do Blender atende vários trabalhos e só refaz o que mudou entre um pedido e o seguinte
(`Sessao`): o modelo preparado fica num .blend em /dev/shm e é recarregado a cada animação; as alturas da mesma
animação reusam a caixa, as luzes e o BVH. A saída de cada trabalho é a mesma de um processo novo (alfa idêntico).
"""
import os, re, sys, json, math, difflib, argparse
import bpy
import numpy as np
from mathutils import Vector, Matrix

DIRS = {'frente': 0, 'direita': 90, 'costas': 180, 'esquerda': 270}   # yaw do personagem (glTF olha para -Y no Blender)
DIRS_5 = {'s': 0, 'sl': 45, 'l': 90, 'nl': 135, 'n': 180}            # 5 canônicas (espelha sl->so, l->o, nl->no invertendo R no normal map)
DIRS_8 = {'s': 0, 'sl': 45, 'l': 90, 'nl': 135, 'n': 180, 'no': 225, 'o': 270, 'so': 315}

def mapa_dirs(modo='4'):
    return {'4': DIRS, '5': DIRS_5, '8': DIRS_8}[str(modo)]

def limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for col in (bpy.data.objects, bpy.data.meshes, bpy.data.lights, bpy.data.cameras):
        for o in list(col): col.remove(o)

def importar(caminho):
    ext = os.path.splitext(caminho)[1].lower()
    if ext == '.blend':
        # o .blend vira a cena: tira câmeras, luzes e o que não é personagem; o mundo e o render são refeitos depois
        bpy.ops.wm.open_mainfile(filepath=caminho)
        for o in list(bpy.data.objects):
            if o.type not in ('MESH', 'ARMATURE', 'EMPTY'): bpy.data.objects.remove(o)
        for o in list(bpy.context.scene.objects):
            if o.type == 'MESH' and o.parent is None and not o.modifiers and o.name.lower().startswith(('plane', 'floor', 'ground', 'chao')):
                bpy.data.objects.remove(o)
        return
    if ext in ('.glb', '.gltf'): bpy.ops.import_scene.gltf(filepath=caminho)
    elif ext == '.fbx':
        try: bpy.ops.import_scene.fbx(filepath=caminho)
        except RuntimeError as e:                          # FBX em texto (ASCII): o importador em Python recusa; o nativo (ufbx) lê
            if 'ASCII' not in str(e) or not hasattr(bpy.ops.wm, 'fbx_import'): raise
            bpy.ops.wm.fbx_import(filepath=caminho)
    else: raise SystemExit(f'formato não suportado: {ext}')

IMG_EXT = ('.png', '.jpg', '.jpeg', '.tga', '.bmp', '.tif', '.tiff')
NAO_COR = re.compile(r'normal|nrm|bump|height|disp|spec|rough|metal|gloss|emiss|glow|(?<![a-z])ao(?![a-z])|occlusion|(?<![a-z])occ(?![a-z])|mask|lut|brdf|cube|ibl', re.I)
COR = re.compile(r'diff|albedo|base_?color|basecolor|color|col\b|baked|tex', re.I)

def _chave(nome):
    n = os.path.splitext(os.path.basename(nome))[0].lower()
    return re.sub(r'^(mat|tex|texture|material|m|t)[_\-. ]+|[_\-. ]*(diffuse|diff|color|col|albedo|base|basecolor|d)$', '', n)

def _palavras(nome):
    return {w for w in re.split(r'[^a-z0-9]+', os.path.splitext(os.path.basename(nome))[0].lower()) if len(w) >= 3}

def _ligar(m, fonte):
    """`fonte`: caminho de arquivo ou uma imagem já carregada (empacotada no .blend)."""
    nt = m.node_tree; img = fonte if isinstance(fonte, bpy.types.Image) else bpy.data.images.load(fonte, check_existing=True)
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None) or nt.nodes.new('ShaderNodeBsdfPrincipled')
    tex = nt.nodes.new('ShaderNodeTexImage'); tex.image = img
    nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
    for out in [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'] or [nt.nodes.new('ShaderNodeOutputMaterial')]:
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])      # arquivos antigos têm uma saída por motor

def _ligar_cor_vertice(m, attr):
    nt = m.node_tree
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None) or nt.nodes.new('ShaderNodeBsdfPrincipled')
    vc = nt.nodes.new('ShaderNodeVertexColor'); vc.layer_name = attr
    nt.links.new(vc.outputs['Color'], bsdf.inputs['Base Color'])
    for out in [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'] or [nt.nodes.new('ShaderNodeOutputMaterial')]:
        nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

def consertar_materiais(pasta):
    """Materiais sem textura utilizável (texturas do Blender Internal, perdidas na conversão de arquivos 2.6x). Procura a
    imagem de cor entre as imagens do arquivo e os arquivos da pasta do modelo, nesta ordem:
    1. nome parecido com o do material (mat_corpo_1 <-> tex_corpo_1.png);
    2. palavra em comum com o nome do material ou do objeto (Cultist <-> Cultist.png, cloth <-> 'cloth uv.png');
    3. a única imagem "de cor" (diffuse, basecolor, baked; sem normal, spec, AO, glow nem LUT) entre as que o modelo
       referencia, ou, se não houver, entre as da pasta. Imagens empacotadas no .blend contam.
    4. se ainda sobrarem várias, a ainda não usada de nome mais curto, marcada como "(palpite)" no render.json.
    Sem imagem nenhuma, mas com cor por vértice na malha, liga a cor por vértice. Devolve o que ligou e o que ficou sem."""
    cands = {}                                             # chave -> caminho em disco ou imagem empacotada no .blend
    for i in bpy.data.images:
        if i.source != 'FILE' or NAO_COR.search(i.name + ' ' + os.path.basename(i.filepath)): continue
        if i.packed_file: cands[_chave(i.filepath or i.name)] = i
        elif os.path.exists(bpy.path.abspath(i.filepath)): cands[_chave(i.filepath)] = bpy.path.abspath(i.filepath)
    do_arquivo = list(cands.values())                      # imagens que o próprio modelo referencia valem antes das da pasta
    # a pasta do modelo e até duas acima (packs com Blends/ e Textures/ lado a lado), sem passar da pasta do item
    bases = [pasta, os.path.dirname(pasta), os.path.dirname(os.path.dirname(pasta))]
    bases = [b for b in bases if '_extraido' in b or b == pasta]
    for base in bases:
        for raiz_, _, arqs in os.walk(base):
            if raiz_.count(os.sep) - base.count(os.sep) > 3: continue
            for a in arqs:
                if a.lower().endswith(IMG_EXT) and not NAO_COR.search(a): cands.setdefault(_chave(a), os.path.join(raiz_, a))
    nome = lambda c: os.path.basename(c.filepath or c.name) if isinstance(c, bpy.types.Image) else os.path.basename(c)
    de_cor = sorted({c for c in cands.values() if COR.search(nome(c))}, key=lambda c: (len(nome(c)), nome(c)))
    ligados, sem = {}, []
    donos = {}
    for o in malhas():
        for m in o.data.materials:
            if m: donos.setdefault(m, []).append(o)
    for m, objs in donos.items():
        if not m.node_tree: m.use_nodes = True
        nt = m.node_tree
        if any(n.type == 'TEX_IMAGE' and n.image and (n.image.packed_file or n.image.has_data or os.path.exists(bpy.path.abspath(n.image.filepath)))
               for n in nt.nodes):
            continue
        ach = difflib.get_close_matches(_chave(m.name), list(cands), n=1, cutoff=0.6)
        cam = cands[ach[0]] if ach else None
        if not cam:
            alvo = _palavras(m.name) | {w for o in objs for w in _palavras(o.name)}
            comuns = [(len(alvo & _palavras(nome(c))), -len(nome(c)), nome(c), c) for c in cands.values() if alvo & _palavras(nome(c))]
            cam = max(comuns, key=lambda t: t[:3])[3] if comuns else None
        if not cam:
            cor_arq = [c for c in de_cor if any(c is d or c == d for d in do_arquivo)]
            cam = cor_arq[0] if len(cor_arq) == 1 else (de_cor[0] if len(de_cor) == 1 else None)
        palpite = False
        if not cam:                                        # várias imagens de cor sobrando: a ainda não usada de nome mais curto
            livres = [c for c in de_cor if nome(c) not in ligados.values()]
            livres = [c for c in livres if any(c is d or c == d for d in do_arquivo)] or livres
            if not livres:                                 # nenhuma imagem "de cor" no nome: a maior ainda não usada (atlas do corpo)
                tam = lambda c: (c.size[0] * c.size[1]) if isinstance(c, bpy.types.Image) else os.path.getsize(c)
                livres = sorted((c for c in cands.values() if nome(c) not in {v.split(' (')[0] for v in ligados.values()}), key=tam, reverse=True)
            if livres: cam = livres[0]; palpite = True
        if cam: _ligar(m, cam); ligados[m.name] = nome(cam) + (' (palpite)' if palpite else ''); continue
        attr = next((o.data.color_attributes.active_color.name for o in objs if o.data.color_attributes and o.data.color_attributes.active_color), None)
        if attr: _ligar_cor_vertice(m, attr); ligados[m.name] = f'cor por vértice ({attr})'; continue
        sem.append(m.name)
    return ligados, sem

def _vezes(M, P):
    """`M @ p` para cada linha de P (n x 3, float32) com o arredondamento do mathutils (produto em float32, soma em
    double na ordem das colunas, resultado em float32): o mesmo resultado, bit a bit, do laço `M @ v.co` em Python."""
    A = np.array(M, np.float32); out = np.empty_like(P)
    for r in range(3):
        d = (A[r, 0] * P[:, 0]).astype(np.float64)
        d += A[r, 1] * P[:, 1]; d += A[r, 2] * P[:, 2]; d += np.float64(A[r, 3])
        out[:, r] = d.astype(np.float32)
    return out

def pontos(dg, inv=None):
    """Vértices avaliados (com a deformação do quadro atual) de todas as malhas, no mundo ou, com `inv`, no espaço da
    câmera; na ordem de `malhas()` e dos vértices."""
    out = []
    for o in malhas():
        ev = o.evaluated_get(dg); me = ev.to_mesh(); P = np.empty((len(me.vertices), 3), np.float32)
        me.vertices.foreach_get('co', P.ravel()); M = ev.matrix_world.copy(); ev.to_mesh_clear(); P = _vezes(M, P)
        out.append(P if inv is None else _vezes(inv, P))
    return np.concatenate(out) if out else np.zeros((0, 3), np.float32)

def deslocamentos(frames, piv):
    """Deslocamento horizontal (no mundo, com o pivô sem giro) do centro da malha em cada quadro, relativo à média.
    O render subtrai esse valor: animação que anda pelo cenário (run, walk com raiz no quadril) fica no lugar.
    Usa o centro dos vértices, não um osso: cada rig põe o deslocamento num osso diferente (raiz, quadril, COG).
    A soma é sequencial em float32 (cumsum), como o `soma += p` do mathutils."""
    piv.rotation_euler = (0, 0, 0); piv.location = (0, 0, 0); dg = bpy.context.evaluated_depsgraph_get(); cs = {}; z0, z1 = math.inf, -math.inf
    for f in frames:
        bpy.context.scene.frame_set(f); bpy.context.view_layer.update(); P = pontos(dg)
        soma = Vector(np.cumsum(P, 0, dtype=np.float32)[-1].tolist()) if len(P) else Vector((0, 0, 0))
        if len(P): z0 = min(z0, float(P[:, 2].min())); z1 = max(z1, float(P[:, 2].max()))
        cs[f] = soma / max(len(P), 1)
    media = sum(cs.values(), Vector((0, 0, 0))) / len(cs)
    out = {f: Vector((c.x - media.x, c.y - media.y, 0)) for f, c in cs.items()}
    # só cancela deslocamento de verdade (> 5% da altura): o balanço de uma caminhada no lugar fica como está
    if max(v.length for v in out.values()) < 0.05 * (z1 - z0): return {f: Vector((0, 0, 0)) for f in frames}
    return out

def posicionar(piv, yaw, f, desl):
    piv.rotation_euler = (0, 0, math.radians(yaw)); bpy.context.scene.frame_set(f)
    piv.location = -(Matrix.Rotation(math.radians(yaw), 3, 'Z') @ desl[f])

def importar_animacoes(caminho):
    """Pack com animações em arquivos separados (Kenney Animated Characters): importa o arquivo, guarda as ações dele
    (com usuário falso, para não sumirem) e apaga os objetos que vieram junto."""
    antes = set(bpy.data.objects); acts_antes = set(bpy.data.actions); importar(caminho)
    novas = sorted(set(bpy.data.actions) - acts_antes, key=lambda x: x.name); base = os.path.splitext(os.path.basename(caminho))[0]
    for k, a in enumerate(novas):
        a.use_fake_user = True
        if re.fullmatch(r'(default take|take ?\d*|armature\|?.*|mixamo\.com)(\.\d+)?', a.name, re.I):   # nome genérico: vira o do arquivo
            a.name = base if len(novas) == 1 else f'{base}_{k}'
    for o in set(bpy.data.objects) - antes: bpy.data.objects.remove(o)

def aplicar_pele(img_caminho):
    """Troca a textura de cor de todas as malhas pela pele escolhida (skins do Kenney: uma imagem por visual)."""
    img = bpy.data.images.load(os.path.abspath(img_caminho), check_existing=True)
    for m in {m for o in malhas() for m in o.data.materials if m}:
        m.use_nodes = True; nt = m.node_tree
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None) or nt.nodes.new('ShaderNodeBsdfPrincipled')
        tex = next((n for n in nt.nodes if n.type == 'TEX_IMAGE'), None) or nt.nodes.new('ShaderNodeTexImage')
        tex.image = img; nt.links.new(tex.outputs['Color'], bsdf.inputs['Base Color'])
        if not bsdf.inputs['Metallic'].is_linked: bsdf.inputs['Metallic'].default_value = 0.0   # glTF sem metallic vem 1 e zera o difuso
        if not bsdf.inputs['Alpha'].is_linked: bsdf.inputs['Alpha'].default_value = 1.0         # FBX do Kenney Retro/Survivors vem com alfa 0
        for out in [n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'] or [nt.nodes.new('ShaderNodeOutputMaterial')]:
            nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])

def malhas(): return [o for o in bpy.data.objects if o.type == 'MESH' and o.visible_get()]

def raiz():
    """Um vazio novo que vira pai de todos os objetos sem pai: girar ele gira o personagem inteiro."""
    piv = bpy.data.objects.new('pivo', None); bpy.context.scene.collection.objects.link(piv)
    for o in list(bpy.data.objects):
        if o is not piv and o.parent is None and o.type in ('MESH', 'ARMATURE', 'EMPTY'):
            o.parent = piv
    return piv

def acoes(nome=None):
    arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
    acts = list(bpy.data.actions)
    if nome:
        achadas = [a for a in acts if a.name == nome] or [a for a in acts if nome.lower() in a.name.lower()]
        if not achadas: raise SystemExit(f"animação '{nome}' não existe; disponíveis: {', '.join(sorted(a.name for a in acts))}")
        acts = achadas
    return arms, acts

def caixa(frames, piv, desl, dirs=DIRS):
    """Caixa (no espaço da câmera, eixos x e y da tela) que cobre o personagem em todos os quadros e direções."""
    dg = bpy.context.evaluated_depsgraph_get(); cam = bpy.context.scene.camera
    inv = cam.matrix_world.inverted(); b = [math.inf, -math.inf, math.inf, -math.inf]
    for yaw in dirs.values():
        for f in frames:
            posicionar(piv, yaw, f, desl); bpy.context.view_layer.update(); P = pontos(dg, inv)
            if not len(P): continue
            b = [min(b[0], float(P[:, 0].min())), max(b[1], float(P[:, 0].max())), min(b[2], float(P[:, 1].min())), max(b[3], float(P[:, 1].max()))]
    piv.rotation_euler = (0, 0, 0); piv.location = (0, 0, 0)
    if b[0] == math.inf: raise ValueError('nenhuma malha visível')     # o original falhava em min([]) aqui
    return tuple(b)

def luz(nome, energia, rot, cam):
    l = bpy.data.lights.new(nome, 'SUN'); l.energy = energia; l.angle = math.radians(2)
    o = bpy.data.objects.new(nome, l); bpy.context.scene.collection.objects.link(o)
    o.parent = cam; o.rotation_euler = tuple(math.radians(r) for r in rot)
    return o

def parser():
    ap = argparse.ArgumentParser(); ap.add_argument('modelo'); ap.add_argument('saida')
    ap.add_argument('--altura', type=int, default=112, help='altura-alvo do personagem em células (pixels lógicos)')
    ap.add_argument('--quadros', type=int, default=8); ap.add_argument('--anim'); ap.add_argument('--elevacao', type=float, default=30)
    ap.add_argument('--super', type=int, default=6, help='superamostragem: o render sai com altura*super pixels')
    ap.add_argument('--amostras', type=int, default=16); ap.add_argument('--margem', type=int, default=2)
    ap.add_argument('--ocultar', help='regex de objetos a esconder (armas e escudos extras do pack, por exemplo)')
    ap.add_argument('--anim-arquivo', help='arquivo só com animações (mesmo esqueleto), quando o pack separa modelo e animação')
    ap.add_argument('--extra-modelo', action='append', help='outro arquivo importado na mesma cena (roupa no mesmo esqueleto); repetível')
    ap.add_argument('--anim-extra', help='segunda ação tocada junto (pack que separa tronco e pernas)')
    ap.add_argument('--pele', help='imagem de textura a aplicar em todas as malhas (skins trocáveis)')
    ap.add_argument('--mostrar', help='regex de malhas escondidas a mostrar (roupas de packs modulares)')
    ap.add_argument('--sem-material', help='regex de materiais cujas faces são apagadas (arma colada na malha do corpo)')
    ap.add_argument('--encaixe', choices=('altura', 'lado'), default='altura', help='altura: a altura vira --altura; lado: o maior lado (quadrúpedes)')
    ap.add_argument('--gpu', action='store_true', help='Cycles em GPU (OptiX); padrão é só CPU')
    ap.add_argument('--com-cenario', action='store_true', help='mantém malhas que não seguem o esqueleto (padrão: remove)')
    ap.add_argument('--com-deslocamento', action='store_true', help='não cancela o deslocamento do osso raiz')
    ap.add_argument('--exr-codec', default='ZIP', help='compressão do EXR (NONE é mais rápido em disco de RAM)')
    ap.add_argument('--direcoes', choices=('4', '5', '8'), default='4', help='4 ortogonais (padrão), 5 canônicas (s/sl/l/nl/n) ou 8 completas')
    ap.add_argument('--normal-map', action='store_true', help='habilita passagem Normal no EXR e grava matriz cam_rot para normal map OpenGL')
    return ap

# O que cada nível da sessão reaproveita. Um pedido só refaz o nível que mudou (e os de baixo):
# modelo (importar, limpar, pivô, materiais) -> animação (ação, quadros, câmera, luz, caixa) -> altura (escala, render).
CHAVE_MODELO = ('modelo', 'ocultar', 'anim_arquivo', 'extra_modelo', 'pele', 'mostrar', 'sem_material', 'com_cenario')
CHAVE_ANIM = ('anim', 'quadros', 'elevacao', 'anim_extra', 'gpu', 'com_deslocamento', 'amostras', 'exr_codec', 'direcoes', 'normal_map')

def preparar_modelo(a):
    """Cena do personagem sem animação escolhida: importa, limpa, cria o pivô e conserta os materiais."""
    limpar(); importar(a.modelo)
    for extra in a.extra_modelo or []:                     # roupa ou acessório rigado no mesmo esqueleto (outro arquivo)
        importar(extra)
    mostrar = re.compile(a.mostrar) if a.mostrar else None
    for o in list(bpy.data.objects):                       # malhas escondidas no arquivo (KayKit traz uma Icosphere auxiliar)
        if o.type != 'MESH': continue
        if mostrar and mostrar.search(o.name):             # peças de roupa de packs modulares: escolhidas por regex
            o.hide_set(False); o.hide_viewport = False; o.hide_render = False
            for c in o.users_collection: c.hide_viewport = False; c.hide_render = False
            arm = next((x for x in bpy.data.objects if x.type == 'ARMATURE' and o.vertex_groups
                        and {g.name for g in o.vertex_groups} & {b.name for b in x.data.bones}), None)
            if arm and not any(m.type == 'ARMATURE' for m in o.modifiers):   # peça avulsa com pesos mas sem modificador
                mod = o.modifiers.new('esqueleto', 'ARMATURE'); mod.object = arm
        elif not o.visible_get(): bpy.data.objects.remove(o)
    if any(o.type == 'ARMATURE' for o in bpy.data.objects) and not a.com_cenario:
        # arquivo com esqueleto: fica só o que é personagem (malha deformada pelo esqueleto ou presa a ele, como arma na
        # mão); paredes, chão e outros adereços do cenário do autor saem
        def do_esqueleto(o):
            if any(m.type == 'ARMATURE' and m.object for m in o.modifiers): return True
            p = o.parent
            while p:
                if p.type == 'ARMATURE': return True
                p = p.parent
            return False
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and not do_esqueleto(o) and not (mostrar and mostrar.search(o.name)): bpy.data.objects.remove(o)
    if a.ocultar:
        rx = re.compile(a.ocultar)
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and rx.search(o.name): bpy.data.objects.remove(o)
    if a.anim_arquivo: importar_animacoes(a.anim_arquivo)
    if a.sem_material:                                     # tira as faces de um material (ex.: arma que faz parte da malha)
        import bmesh
        rxm = re.compile(a.sem_material)
        for o in malhas():
            idx = {i for i, m in enumerate(o.data.materials) if m and rxm.search(m.name)}
            if not idx: continue
            bm = bmesh.new(); bm.from_mesh(o.data)
            bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index in idx], context='FACES')
            bm.to_mesh(o.data); bm.free()
    for o in malhas(): o.hide_render = False                # malha visível mas marcada para não renderizar (Quaternius Skeleton)
    piv = raiz()
    # pele e materiais não dependem da animação: feitos aqui, valem para todas as animações da sessão
    if a.pele: aplicar_pele(a.pele)
    mats = consertar_materiais(os.path.dirname(os.path.abspath(a.modelo)))
    return piv.name, mats

def preparar_anim(a, piv):
    """Animação, quadros, câmera, luzes, Cycles e a caixa do personagem: tudo o que não depende da altura."""
    sc = bpy.context.scene
    trecho = None                                          # --anim com o nome de um trecho NLA: avalia pelo NLA, como o autor
    if a.anim and not any(x.name == a.anim for x in bpy.data.actions):   # ação com o nome exato vale antes do trecho NLA
        for arm in (x for x in bpy.data.objects if x.type == 'ARMATURE' and x.animation_data):
            for t in arm.animation_data.nla_tracks:
                for st in t.strips:
                    if st.name.lower() == a.anim.lower(): trecho = (arm, st)
    if trecho:
        arm, st = trecho; arms, act = [arm], None
        for t in arm.animation_data.nla_tracks: t.mute = False; t.is_solo = False
        arm.animation_data.use_nla = True; arm.animation_data.action = None
        f0, f1 = st.frame_start, st.frame_end              # meio de cada intervalo: as pontas do trecho costumam ser pose de descanso
        frames = [round(f0 + (f1 - f0) * (i + 0.5) / a.quadros) for i in range(a.quadros)]
    else:
        arms, acts = acoes(a.anim)
        act = acts[0] if acts else None
    if trecho: pass
    elif act:
        for arm in [x for x in arms if len(x.data.bones)]:   # esqueleto sem ossos (metarig vazio) não recebe a ação
            ad = arm.animation_data_create()
            ad.use_nla = False                                  # trilhas NLA do arquivo (ex.: "Pose" em solo) anulariam a ação
            ad.action = act
            if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
            if a.anim_extra:                                    # ação complementar (ex.: tronco e pernas separados), tocada junto
                extra = bpy.data.actions.get(a.anim_extra)
                if not extra: raise SystemExit(f"--anim-extra '{a.anim_extra}' não existe")
                for t in list(ad.nla_tracks): ad.nla_tracks.remove(t)
                t = ad.nla_tracks.new(); st = t.strips.new(extra.name, int(extra.frame_range[0]), extra)
                st.extrapolation = 'HOLD'; st.blend_type = 'COMBINE'; ad.use_nla = True
        if not [x for x in arms if len(x.data.bones)]:      # sem esqueleto: animação por objeto (Kenney Cube Pets)
            for o in bpy.data.objects:
                slot = next((sl for sl in act.slots if sl.target_id_type == 'OBJECT' and sl.name_display == o.name), None)
                if slot is None: continue
                ad = o.animation_data_create(); ad.use_nla = False; ad.action = act; ad.action_slot = slot
        f0, f1 = round(act.frame_range[0]), round(act.frame_range[1])
        frames = [round(f0 + (f1 - f0) * i / a.quadros) for i in range(a.quadros)]   # ciclo: o último quadro não repete o 1º
    else: frames = [sc.frame_current]

    cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
    el = math.radians(a.elevacao); dist = 20
    cam.location = (0, -dist * math.cos(el), dist * math.sin(el)); cam.rotation_euler = (math.pi / 2 - el, 0, 0)
    bpy.context.view_layer.update()

    dirs = mapa_dirs(a.direcoes)
    desl = deslocamentos(frames, piv) if not a.com_deslocamento else {f: Vector((0, 0, 0)) for f in frames}
    caixa_ = caixa(frames, piv, desl, dirs)

    # três pontos, presos à câmera (a luz não gira com o personagem: o lado iluminado é sempre o mesmo na tela)
    luz('chave', 3.0, (-35, -35, 0), cam); luz('preench', 0.8, (-10, 40, 0), cam); luz('recorte', 2.0, (160, 0, 0), cam)
    w = bpy.data.worlds.new('mundo'); w.use_nodes = True; sc.world = w
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.18, 0.18, 0.2, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6

    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    if a.gpu:                                              # OptiX na GPU (o dono libera a GPU quando não há treino rodando)
        pr = bpy.context.preferences.addons['cycles'].preferences
        if pr.compute_device_type != 'OPTIX' or not any(d.use for d in pr.devices):   # preferências sobrevivem ao recarregar a cena
            pr.compute_device_type = 'OPTIX'; pr.get_devices()
            for d in pr.devices: d.use = d.type == 'OPTIX'
        sc.cycles.device = 'GPU'
    sc.cycles.samples = a.amostras; sc.cycles.use_denoising = False
    sc.render.use_persistent_data = True                   # mantém BVH, kernels e texturas entre os renders da animação
    sc.render.film_transparent = True; sc.cycles.pixel_filter_type = 'BOX'; sc.cycles.filter_width = 1.0
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    vl = bpy.context.view_layer
    vl.use_pass_diffuse_color = vl.use_pass_diffuse_direct = vl.use_pass_diffuse_indirect = True
    vl.use_pass_glossy_direct = vl.use_pass_glossy_color = True
    vl.use_pass_normal = bool(a.normal_map)
    ims = sc.render.image_settings
    if hasattr(ims, 'media_type'): ims.media_type = 'MULTI_LAYER_IMAGE'; ims.file_format = 'OPEN_EXR_MULTILAYER'   # Blender >= 5
    else: ims.file_format = 'OPEN_EXR_MULTILAYER'
    ims.color_depth = '32'; ims.exr_codec = a.exr_codec
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('PIXELY_THREADS', '16'))
    anim = f'nla:{trecho[1].name}' if trecho else (act.name if act else '')
    return {'anim': anim, 'frames': frames, 'desl': desl, 'caixa': caixa_, 'cam': cam, 'base': cam.location.copy()}

def renderizar(a, piv, ani, mats):
    """Uma altura: escala da câmera e resolução, os 4 x N renders e o render.json."""
    sc = bpy.context.scene; cam = ani['cam']; frames = ani['frames']; desl = ani['desl']
    os.makedirs(a.saida, exist_ok=True)
    x0, x1, y0, y1 = ani['caixa']
    alt_mundo = y1 - y0                                       # altura do personagem na tela, em unidades do mundo
    if a.encaixe == 'lado': alt_mundo = max(y1 - y0, x1 - x0)  # quadrúpede: o lado maior (comprimento) vira a medida-alvo
    px = alt_mundo / a.altura                                 # tamanho de uma célula (uma escala só para as 4 direções)
    W = int(math.ceil((x1 - x0) / px)) + 2 * a.margem; H = int(math.ceil((y1 - y0) / px)) + 2 * a.margem
    W += W % 2                                                # largura par: espelhar esquerda/direita fica alinhado
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cam.location = ani['base']; bpy.context.view_layer.update()   # a câmera volta ao ponto de partida antes do deslocamento
    off = cam.matrix_world.to_3x3() @ Vector((cx, cy, 0)); cam.location = cam.location + off
    cam.data.ortho_scale = max(W, H) * px
    sc.render.resolution_x, sc.render.resolution_y = W * a.super, H * a.super
    sc.render.pixel_aspect_x = sc.render.pixel_aspect_y = 1
    sc.render.resolution_percentage = 100; sc.render.use_border = False   # .blend antigos trazem 50% ou borda ligada

    dirs = mapa_dirs(a.direcoes)
    cam_rot = [list(row) for row in cam.matrix_world.to_3x3().transposed()]   # mundo -> câmera (+X dir, +Y cima, +Z câmera = OpenGL)
    meta = {'modelo': os.path.abspath(a.modelo), 'anim': ani['anim'], 'frames': frames, 'altura': a.altura,
            'W': W, 'H': H, 'super': a.super, 'elevacao': a.elevacao, 'direcoes': a.direcoes, 'normal_map': bool(a.normal_map),
            'cam_rot': cam_rot, 'texturas_ligadas': mats[0], 'materiais_sem_textura': mats[1],
            'deslocamento_cancelado': not a.com_deslocamento, 'arquivos': []}
    for nome, yaw in dirs.items():
        for q, f in enumerate(frames):
            posicionar(piv, yaw, f, desl); arq = os.path.join(a.saida, f'{nome}_{q:02d}.exr'); sc.render.filepath = arq
            bpy.ops.render.render(write_still=True); meta['arquivos'].append({'dir': nome, 'quadro': q, 'frame': f, 'exr': arq})
    json.dump(meta, open(os.path.join(a.saida, 'render.json'), 'w'), indent=1, ensure_ascii=False)
    return meta

class Sessao:
    """Uma sessão do Blender que atende vários pedidos (mesmas opções do CLI) sem refazer o que não mudou.

    A cena preparada do modelo é gravada num .blend em disco de RAM; cada animação nova recarrega essa cena (dezenas de
    ms, contra segundos para importar glTF/FBX e consertar materiais), então nenhum estado de pose, trilha NLA ou quadro
    de uma animação passa para a seguinte. As alturas da mesma animação reusam ação, caixa, luzes e o BVH do Cycles."""
    def __init__(self, gravar=True):
        d = '/dev/shm' if os.path.isdir('/dev/shm') else None
        self.blend = os.path.join(d, f'sintese3d_sessao_{os.getpid()}.blend') if gravar and d else None
        self.k_modelo = self.k_anim = None; self.cena_limpa = False

    def _chave(self, a, campos): return json.dumps([getattr(a, c) for c in campos])

    def pedido(self, a):
        km, ka = self._chave(a, CHAVE_MODELO), self._chave(a, CHAVE_ANIM)
        try:
            if km != self.k_modelo:
                self.k_modelo = self.k_anim = None
                self.piv, self.mats = preparar_modelo(a)
                if self.blend:
                    bpy.ops.file.make_paths_absolute()         # texturas relativas ao arquivo de origem continuam achadas
                    bpy.context.preferences.filepaths.save_version = 0   # sem .blend1 de segurança
                    if bpy.data.use_autopack: bpy.ops.file.autopack_toggle()   # .blend com autopack tenta empacotar imagem que não existe (WarWolf)
                    bpy.ops.wm.save_as_mainfile(filepath=self.blend, copy=True, compress=False)
                self.k_modelo = km; self.cena_limpa = True
            if ka != self.k_anim:
                self.k_anim = None
                if not self.cena_limpa:
                    if not self.blend: raise RuntimeError('sem disco de RAM para a sessão')
                    bpy.ops.wm.open_mainfile(filepath=self.blend)
                self.cena_limpa = False
                self.ani = preparar_anim(a, bpy.data.objects[self.piv]); self.k_anim = ka
            return renderizar(a, bpy.data.objects[self.piv], self.ani, self.mats)
        except BaseException:
            self.k_modelo = self.k_anim = None                 # estado incerto: o próximo pedido reimporta
            raise

    def fechar(self):
        for f in (self.blend, (self.blend or '') + '1'):
            if f and os.path.exists(f): os.remove(f)

def servir(fd):
    """Modo servidor do `lote.py`: um pedido por linha no stdin (a lista de argumentos do CLI, em JSON); uma resposta
    JSON por linha no descritor `fd` (o stdout fica com o log do Blender)."""
    import time, traceback
    saida = os.fdopen(fd, 'w', buffering=1); s = Sessao(); ap = parser()
    try:
        for linha in sys.stdin:
            if not linha.strip(): continue
            t0 = time.time()
            try:
                a = ap.parse_args(json.loads(linha)); meta = s.pedido(a)
                r = {'ok': True, 'saida': a.saida, 'W': meta['W'], 'H': meta['H'], 'segundos': round(time.time() - t0, 2)}
            except BaseException as e:
                if isinstance(e, KeyboardInterrupt): raise
                msg = str(e) if isinstance(e, SystemExit) else traceback.format_exc(limit=3)
                r = {'ok': False, 'erro': msg[-600:], 'segundos': round(time.time() - t0, 2)}
            saida.write(json.dumps(r, ensure_ascii=False) + '\n')
    finally:
        s.fechar()

def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    if argv[:1] == ['--servir']: return servir(int(argv[1]))
    a = parser().parse_args(argv); s = Sessao(gravar=False)     # um pedido só: não precisa gravar a cena
    meta = s.pedido(a)
    print(json.dumps({k: meta[k] for k in ('anim', 'W', 'H', 'frames')} | {'texturas_ligadas': meta['texturas_ligadas'],
                      'materiais_sem_textura': meta['materiais_sem_textura']}, ensure_ascii=False))

if __name__ == '__main__':
    main()
