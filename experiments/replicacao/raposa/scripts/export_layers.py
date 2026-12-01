"""Exporta camadas por peça + bones + detalhes/contorno e um build.lua para o Aseprite.
Uso: python3 -I export_layers.py <params.json> <saida_dir> [versao]"""
import sys, json, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fox
from PIL import Image, ImageDraw
v = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out + '/layers', exist_ok=True)
OX, OY = 57, 30
order = []
final = fox.render(v)
comp = Image.new('RGBA', (fox.W, fox.H), (0,0,0,0))
for name, L in fox.LAST_LAYERS:
    comp.alpha_composite(L)
    c = Image.new('RGBA', (256,256), (0,0,0,0)); c.alpha_composite(L, (OX, OY))
    c.save(f'{out}/layers/{len(order):02d}_{name}.png'); order.append(f'{len(order):02d}_{name}')
# detalhes + contorno = pixels do final que diferem da composição das peças
fp, cp = final.load(), comp.load()
det = Image.new('RGBA', (fox.W, fox.H), (0,0,0,0)); dp = det.load()
for y in range(fox.H):
    for x in range(fox.W):
        if fp[x,y] != cp[x,y]: dp[x,y] = fp[x,y]
c = Image.new('RGBA', (256,256), (0,0,0,0)); c.alpha_composite(det, (OX, OY)); c.save(f'{out}/layers/{len(order):02d}_detalhes_contorno.png'); order.append(f'{len(order):02d}_detalhes_contorno')
# bones: esqueleto chibi (~2,9 cabeças) com juntas
B = Image.new('RGBA', (256,256), (0,0,0,0)); d = ImageDraw.Draw(B); col = (0,255,255,255); j = (255,0,255,255)
J = {'topo':(72,29),'queixo':(72,90),'pescoco':(70,94),'omb_e':(48,102),'omb_d':(88,102),'cot_e':(40,122),'cot_d':(94,116),
     'pulso_e':(56,134),'pulso_d':(103,127),'pelve':(70,140),'quad_e':(58,142),'quad_d':(82,142),'joelho_e':(56,170),'joelho_d':(82,168),
     'torn_e':(56,192),'torn_d':(82,186),'cauda_base':(46,150),'cauda_ponta':(10,112)}
for a,b in [('topo','queixo'),('queixo','pescoco'),('pescoco','pelve'),('omb_e','omb_d'),('omb_e','cot_e'),('cot_e','pulso_e'),('omb_d','cot_d'),('cot_d','pulso_d'),
            ('quad_e','quad_d'),('quad_e','joelho_e'),('joelho_e','torn_e'),('quad_d','joelho_d'),('joelho_d','torn_d'),('pelve','cauda_base'),('cauda_base','cauda_ponta')]:
    d.line([(J[a][0]+OX,J[a][1]+OY),(J[b][0]+OX,J[b][1]+OY)], fill=col)
for x,y in J.values(): B.putpixel((x+OX,y+OY), j)
B.save(f'{out}/layers/bones.png')
VER = sys.argv[3] if len(sys.argv) > 3 else "v8"
fox.to_canvas(final).save(f"{out}/fox_{VER}.png")
lua = [f'-- Monta raposa_{VER}.aseprite: aseprite -b --script build.lua (rodar dentro desta pasta)',
       'local dir = app.fs.filePath(debug.getinfo(1, "S").source:sub(2))',
       'local spr = Sprite(256, 256, ColorMode.RGB)', 'local first = spr.layers[1]', 'local function add(name, file, visible)',
       '  local img = Image{ fromFile = app.fs.joinPath(dir, file) }', '  local l = spr:newLayer(); l.name = name; l.isVisible = visible',
       '  spr:newCel(l, spr.frames[1], img, Point(0, 0))', 'end']
for n in order: lua.append(f'add("{n[3:]}", "layers/{n}.png", true)')
lua += ['add("bones", "layers/bones.png", false)', 'spr:deleteLayer(first)', 'spr.frames[1].duration = 0.2',
        'spr:newTag(1, 1).name = "idle"', f'spr:saveAs(app.fs.joinPath(dir, "raposa_{VER}.aseprite"))', f'print("ok: raposa_{VER}.aseprite")']
open(f'{out}/build.lua', 'w').write('\n'.join(lua) + '\n')
# verificação: soma das camadas == final
chk = Image.new('RGBA', (256,256), (0,0,0,0))
for n in order: chk.alpha_composite(Image.open(f'{out}/layers/{n}.png'))
print('camadas', len(order)+1, 'recompõe_final:', list(chk.getdata()) == list(fox.to_canvas(final).getdata()))
