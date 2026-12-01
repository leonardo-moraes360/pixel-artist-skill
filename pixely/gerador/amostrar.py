"""Gera outra direção (ou o próximo quadro) de um sprite com o gerador condicionado.

Uso (de pixely/): python3 -I gerador/amostrar.py sprite.png --de frente --para costas [--run runs_gerador/g01]
                    [--tarefa direcao|proximo_quadro] [--saida saida.png] [--sementes 4]
O sprite é desfeito de ampliação inteira, recortado e centralizado com os pés na base de um canvas 64x64 (como no LPC).
Com várias sementes, grava uma variante por semente (`saida_s0.png`, ...). Cada saída usa só a paleta do sprite de entrada,
em escala nativa e com alfa binário.
"""
import os, sys, argparse
import numpy as np
import torch
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import modelo as M

def preparar(a, lado=64):
    from pixely.predict import native_scale
    a = a.copy(); a[a[..., 3] < 128] = 0; a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    k = native_scale(a)
    if k > 1: a = a[::k, ::k]
    ys, xs = np.nonzero(a[..., 3]); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    H, W = a.shape[:2]
    if H > lado or W > lado: raise SystemExit(f'sprite {W}x{H} maior que {lado}x{lado} em escala nativa')
    c = np.zeros((lado, lado, 4), np.uint8); y0 = lado - 2 - H if H <= lado - 2 else 0; x0 = (lado - W) // 2
    c[y0:y0 + H, x0:x0 + W] = a
    return c

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('png')
    ap.add_argument('--de', required=True, choices=M.DIRS); ap.add_argument('--para', required=True, choices=M.DIRS)
    ap.add_argument('--tarefa', default='direcao', choices=M.TAREFAS)
    ap.add_argument('--run', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs_gerador', 'g01'))
    ap.add_argument('--saida'); ap.add_argument('--sementes', type=int, default=1); ap.add_argument('--passos', type=int, default=32)
    a = ap.parse_args()
    dev = torch.device('cuda' if torch.cuda.is_available() and os.environ.get('PIXELY_CPU') != '1' else 'cpu')
    ck = torch.load(os.path.join(a.run, 'ema.pt'), map_location=dev, weights_only=True); cfg = ck['cfg']
    rede = M.GeradorDiT(64, cfg.get('patch', 2), cfg.get('d', 256), cfg.get('camadas', 8)).to(dev); rede.load_state_dict(ck['state_dict']); rede.eval()
    src = preparar(np.array(Image.open(a.png).convert('RGBA')))
    s = M.para_tensor(src)[None].to(dev)
    d1 = torch.tensor([M.DIRS.index(a.de)], device=dev); d2 = torch.tensor([M.DIRS.index(a.para)], device=dev); ta = torch.tensor([M.TAREFAS.index(a.tarefa)], device=dev)
    base = a.saida or os.path.splitext(a.png)[0] + f'_{a.para}.png'
    for k in range(a.sementes):
        x = M.gerar(rede, s, d1, d2, ta, a.passos, semente=k)[0].float()
        out = M.para_rgba(x, src)
        ys, xs = np.nonzero(out[..., 3])
        if len(ys): out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        caminho = base if a.sementes == 1 else base.replace('.png', f'_s{k}.png')
        Image.fromarray(out).save(caminho); print(caminho)

if __name__ == '__main__':
    main()
