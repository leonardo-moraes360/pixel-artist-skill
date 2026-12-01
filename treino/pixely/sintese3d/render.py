"""Síntese 3D (proposta, não aprovada para escala): renderiza um personagem 3D licenciado em 4 direções x N quadros.

Roda no Blender como módulo Python (`pip install bpy`), só em CPU (Cycles). Saída: um EXR multicamada por
(direção, quadro) com as passagens que a pixelização usa:
- `DiffCol` (albedo), `DiffDir` + `DiffInd` (luz difusa: vira 3 a 4 níveis de sombra), `GlossDir` (brilho pontual),
  `Combined` (alfa).

Câmera ortográfica com elevação fixa (3/4 de cima ou de frente), luz de três pontos (chave, preenchimento, recorte)
presa à câmera. A escala ortográfica é única para todos os quadros e direções do personagem, para a altura em células
não variar e os pés ficarem na mesma linha.

Uso (venv com bpy, Python 3.11): python treino/pixely/sintese3d/render.py <modelo.glb|.gltf|.fbx> <saida> --altura 112 [--quadros 8] [--anim Walk]
       [--elevacao 30] [--super 6] [--amostras 16] [--ocultar 'regex']
"""
import os, re, sys, json, math, argparse
import bpy
from mathutils import Vector, Matrix

DIRS = {'frente': 0, 'direita': 90, 'costas': 180, 'esquerda': 270}   # yaw do personagem (glTF olha para -Y no Blender)

def limpar():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for col in (bpy.data.objects, bpy.data.meshes, bpy.data.lights, bpy.data.cameras):
        for o in list(col): col.remove(o)

def importar(caminho):
    ext = os.path.splitext(caminho)[1].lower()
    if ext in ('.glb', '.gltf'): bpy.ops.import_scene.gltf(filepath=caminho)
    elif ext == '.fbx': bpy.ops.import_scene.fbx(filepath=caminho)
    else: raise SystemExit(f'formato não suportado: {ext}')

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
    if nome: acts = [a for a in acts if a.name == nome] or [a for a in acts if nome.lower() in a.name.lower()] or acts
    return arms, acts

def caixa(frames, piv):
    """Caixa (no espaço da câmera, eixos x e y da tela) que cobre o personagem em todos os quadros e direções."""
    dg = bpy.context.evaluated_depsgraph_get(); cam = bpy.context.scene.camera
    inv = cam.matrix_world.inverted(); xs, ys = [], []
    for yaw in DIRS.values():
        piv.rotation_euler = (0, 0, math.radians(yaw))
        for f in frames:
            bpy.context.scene.frame_set(f)
            for o in malhas():
                ev = o.evaluated_get(dg); me = ev.to_mesh()
                for v in me.vertices:
                    p = inv @ (ev.matrix_world @ v.co); xs.append(p.x); ys.append(p.y)
                ev.to_mesh_clear()
    piv.rotation_euler = (0, 0, 0)
    return min(xs), max(xs), min(ys), max(ys)

def luz(nome, energia, rot, cam):
    l = bpy.data.lights.new(nome, 'SUN'); l.energy = energia; l.angle = math.radians(2)
    o = bpy.data.objects.new(nome, l); bpy.context.scene.collection.objects.link(o)
    o.parent = cam; o.rotation_euler = tuple(math.radians(r) for r in rot)
    return o

def main():
    argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else sys.argv[1:]
    ap = argparse.ArgumentParser(); ap.add_argument('modelo'); ap.add_argument('saida')
    ap.add_argument('--altura', type=int, default=112, help='altura-alvo do personagem em células (pixels lógicos)')
    ap.add_argument('--quadros', type=int, default=8); ap.add_argument('--anim'); ap.add_argument('--elevacao', type=float, default=30)
    ap.add_argument('--super', type=int, default=6, help='superamostragem: o render sai com altura*super pixels')
    ap.add_argument('--amostras', type=int, default=16); ap.add_argument('--margem', type=int, default=2)
    ap.add_argument('--ocultar', help='regex de objetos a esconder (armas e escudos extras do pack, por exemplo)')
    a = ap.parse_args(argv); os.makedirs(a.saida, exist_ok=True)

    limpar(); importar(a.modelo); sc = bpy.context.scene
    for o in list(bpy.data.objects):                       # malhas escondidas no arquivo (KayKit traz uma Icosphere auxiliar)
        if o.type == 'MESH' and not o.visible_get(): bpy.data.objects.remove(o)
    if a.ocultar:
        rx = re.compile(a.ocultar)
        for o in list(bpy.data.objects):
            if o.type == 'MESH' and rx.search(o.name): bpy.data.objects.remove(o)
    piv = raiz()
    arms, acts = acoes(a.anim)
    act = acts[0] if acts else None
    if act:
        for arm in arms:
            arm.animation_data_create(); arm.animation_data.action = act
            if hasattr(arm.animation_data, 'action_slot') and act.slots: arm.animation_data.action_slot = act.slots[0]
        f0, f1 = round(act.frame_range[0]), round(act.frame_range[1])
        frames = [round(f0 + (f1 - f0) * i / a.quadros) for i in range(a.quadros)]   # ciclo: o último quadro não repete o 1º
    else: frames = [sc.frame_current]

    cam_d = bpy.data.cameras.new('cam'); cam_d.type = 'ORTHO'
    cam = bpy.data.objects.new('cam', cam_d); sc.collection.objects.link(cam); sc.camera = cam
    el = math.radians(a.elevacao); dist = 20
    cam.location = (0, -dist * math.cos(el), dist * math.sin(el)); cam.rotation_euler = (math.pi / 2 - el, 0, 0)
    bpy.context.view_layer.update()

    x0, x1, y0, y1 = caixa(frames, piv)
    alt_mundo = y1 - y0                                       # altura do personagem na tela, em unidades do mundo
    px = alt_mundo / a.altura                                 # tamanho de uma célula
    W = int(math.ceil((x1 - x0) / px)) + 2 * a.margem; H = a.altura + 2 * a.margem
    W += W % 2                                                # largura par: espelhar esquerda/direita fica alinhado
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    off =cam.matrix_world.to_3x3() @ Vector((cx, cy, 0)); cam.location = cam.location + off
    cam_d.ortho_scale = max(W, H) * px
    sc.render.resolution_x, sc.render.resolution_y = W * a.super, H * a.super
    sc.render.pixel_aspect_x = sc.render.pixel_aspect_y = 1

    # três pontos, presos à câmera (a luz não gira com o personagem: o lado iluminado é sempre o mesmo na tela)
    luz('chave', 3.0, (-35, -35, 0), cam); luz('preench', 0.8, (-10, 40, 0), cam); luz('recorte', 2.0, (160, 0, 0), cam)
    w = bpy.data.worlds.new('mundo'); w.use_nodes = True; sc.world = w
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.18, 0.18, 0.2, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 0.6

    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = a.amostras; sc.cycles.use_denoising = False
    sc.render.film_transparent = True; sc.cycles.pixel_filter_type = 'BOX'; sc.cycles.filter_width = 1.0
    sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
    vl = bpy.context.view_layer
    vl.use_pass_diffuse_color = vl.use_pass_diffuse_direct = vl.use_pass_diffuse_indirect = True
    vl.use_pass_glossy_direct = vl.use_pass_glossy_color = True
    ims = sc.render.image_settings
    if hasattr(ims, 'media_type'): ims.media_type = 'MULTI_LAYER_IMAGE'; ims.file_format = 'OPEN_EXR_MULTILAYER'   # Blender >= 5
    else: ims.file_format = 'OPEN_EXR_MULTILAYER'
    ims.color_depth = '32'
    sc.render.threads_mode = 'FIXED'; sc.render.threads = int(os.environ.get('PIXELY_THREADS', '16'))

    meta = {'modelo': os.path.abspath(a.modelo), 'anim': act.name if act else '', 'frames': frames, 'altura': a.altura,
            'W': W, 'H': H, 'super': a.super, 'elevacao': a.elevacao, 'arquivos': []}
    for nome, yaw in DIRS.items():
        piv.rotation_euler = (0, 0, math.radians(yaw))
        for q, f in enumerate(frames):
            sc.frame_set(f); arq = os.path.join(a.saida, f'{nome}_{q:02d}.exr'); sc.render.filepath = arq
            bpy.ops.render.render(write_still=True); meta['arquivos'].append({'dir': nome, 'quadro': q, 'frame': f, 'exr': arq})
    json.dump(meta, open(os.path.join(a.saida, 'render.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({k: meta[k] for k in ('anim', 'W', 'H', 'frames')}))

if __name__ == '__main__':
    main()
