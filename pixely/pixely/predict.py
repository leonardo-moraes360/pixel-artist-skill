"""Inferência do pixely num sprite: probabilidade média de cada defeito (recortes 32x32 com passo 8)
e categoria do sprite inteiro.

Uso: python3 -I pixely/predict.py sprite.png [--weights runs/w32/best.pt | runs/w32/pixely_weights.json] [--width 32]
Saída: JSON com 'defeitos' (média por classe), 'defeito_provavel', 'categoria' (top-3) e 'n_recortes'.
"""
import os, sys, json, argparse
import numpy as np
from PIL import Image
import torch
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely.train import Net, CATS, PATCH, to_tensor, fit_canvas, DEV
from pixely import corrupt as C

def load(weights, width):
    net = Net(width).to(DEV)
    if weights.endswith('.json'):
        d = json.load(open(weights)); st = net.state_dict()
        for k, v in d['state_dict'].items(): st[k] = torch.tensor(v, dtype=st[k].dtype)
        net.load_state_dict(st)
    else:
        net.load_state_dict(torch.load(weights, map_location=DEV))
    return net.eval()

def score(net, a, stride=8):
    a = a.copy(); a[a[..., 3] < 128] = 0; a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    ys, xs = np.nonzero(a[..., 3])
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    H, W = a.shape[:2]
    if H < PATCH or W < PATCH:
        c = np.zeros((max(H, PATCH), max(W, PATCH), 4), np.uint8); c[:H, :W] = a; a = c; H, W = a.shape[:2]
    patches = [a[y:y + PATCH, x:x + PATCH] for y in range(0, H - PATCH + 1, stride) for x in range(0, W - PATCH + 1, stride)]
    patches = [p for p in patches if (p[..., 3] > 0).mean() >= 0.4] or patches[:1]
    with torch.no_grad():
        pc = torch.softmax(net(torch.stack([to_tensor(p) for p in patches]).to(DEV), 'critic').float(), 1).mean(0).cpu().numpy()
        pk = torch.softmax(net(to_tensor(fit_canvas(a))[None].to(DEV), 'cat').float(), 1)[0].cpu().numpy()
    top = np.argsort(-pk)[:3]
    return {'defeitos': {d: round(float(v), 3) for d, v in zip(C.DEFEITOS, pc)}, 'defeito_provavel': C.DEFEITOS[int(pc.argmax())],
            'categoria': [[CATS[i], round(float(pk[i]), 3)] for i in top], 'n_recortes': len(patches)}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('png')
    ap.add_argument('--weights', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'w32', 'best.pt'))
    ap.add_argument('--width', type=int, default=32)
    a = ap.parse_args()
    print(json.dumps(score(load(a.weights, a.width), np.array(Image.open(a.png).convert('RGBA'))), ensure_ascii=False))
