"""Painel da prova de síntese 3D: uma folha (direções x quadros) por personagem/altura, lado a lado, sobre xadrez e
ampliada sem interpolação. Cada bloco leva um rótulo (personagem, altura-alvo, cores).

Uso: python treino/pixely/sintese3d/painel.py <saida.png> <pasta pixelizada> [<pasta> ...] [--zoom 2]
"""
import os, json, argparse
import numpy as np
from PIL import Image, ImageDraw

def xadrez(a):
    bg = np.where((np.indices(a.shape[:2]).sum(0) // 4) % 2, 200, 228)[..., None]; al = a[..., 3:4] / 255
    return (a[..., :3] * al + bg * (1 - al)).astype(np.uint8)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('saida'); ap.add_argument('pastas', nargs='+'); ap.add_argument('--zoom', type=int, default=2)
    a = ap.parse_args(); blocos = []
    for p in a.pastas:
        f = np.array(Image.open(os.path.join(p, 'folha.png')).convert('RGBA')); info = json.load(open(os.path.join(p, 'pixelizar.json')))
        im = Image.fromarray(xadrez(f)).resize((f.shape[1] * a.zoom, f.shape[0] * a.zoom), Image.NEAREST)
        rot = f"{os.path.basename(p.rstrip('/'))}  alvo {info['altura_alvo']}  {info['cores_usadas']} cores"
        c = Image.new('RGB', (max(im.width, 8 * len(rot)), im.height + 16), 'white'); c.paste(im, (0, 16))
        ImageDraw.Draw(c).text((2, 2), rot, fill=(20, 20, 20)); blocos.append(c)
    W = sum(b.width for b in blocos) + 12 * (len(blocos) - 1); H = max(b.height for b in blocos)
    out = Image.new('RGB', (W, H), 'white'); x = 0
    for b in blocos: out.paste(b, (x, 0)); x += b.width + 12
    out.save(a.saida); print(a.saida, out.size)

if __name__ == '__main__':
    main()
