"""Inferência do pixely num sprite: probabilidade média de cada defeito, categoria (top-3) e modo.

Uso: python3 -I pixely/predict.py sprite.png [--run runs/<nome>]        # v0.2: best_critic.pt + best_cat.pt
     python3 -I pixely/predict.py sprite.png --weights runs/w32/best.pt  # v0.1 (checkpoint único, 8 categorias)
Saída: JSON com 'defeitos' (média por classe), 'defeito_provavel', 'categoria' (top-3), 'modo' e 'n_recortes'.

Crítico 'patch' (v0.1): média sobre recortes 32x32 com passo 8. Crítico 'whole' (v0.2): sprite inteiro em escala
nativa no canvas; sprites maiores que o canvas são cobertos por janelas com passo de meio canvas.
"""
import os, sys, json, argparse
import numpy as np
from PIL import Image
import torch
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely.train import to_tensor, fit_canvas, place_native, load_checkpoint, build_net, DEV, PATCH
from pixely import corrupt as C

def load(path):
    meta, sd = load_checkpoint(path)
    net = build_net(meta).to(DEV); net.load_state_dict(sd)
    return meta, net.eval()

def load_run(run=None, weights=None):
    """Devolve (meta_critic, net_critic, meta_cat, net_cat)."""
    if weights: m, n = load(weights); return m, n, m, n
    mc, nc = load(os.path.join(run, 'best_critic.pt')); mk, nk = load(os.path.join(run, 'best_cat.pt'))
    return mc, nc, mk, nk

def windows(a, meta, stride=8):
    H, W = a.shape[:2]
    if meta.get('critic_input') == 'whole':
        s = meta['critic_canvas']
        if H <= s and W <= s: return [place_native(a, s)]
        st = s // 2
        ys = list(range(0, max(1, H - s + 1), st)) + ([H - s] if H > s else []); xs = list(range(0, max(1, W - s + 1), st)) + ([W - s] if W > s else [])
        out = [place_native(a[y:y + s, x:x + s], s) for y in sorted(set(max(0, v) for v in ys)) for x in sorted(set(max(0, v) for v in xs))]
        return [p for p in out if (p[..., 3] > 0).any()]
    if H < PATCH or W < PATCH:
        c = np.zeros((max(H, PATCH), max(W, PATCH), 4), np.uint8); c[:H, :W] = a; a = c; H, W = a.shape[:2]
    ps = [a[y:y + PATCH, x:x + PATCH] for y in range(0, H - PATCH + 1, stride) for x in range(0, W - PATCH + 1, stride)]
    return [p for p in ps if (p[..., 3] > 0).mean() >= 0.4] or ps[:1]

def score(models, a):
    mc, nc, mk, nk = models
    a = a.copy(); a[a[..., 3] < 128] = 0; a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    ys, xs = np.nonzero(a[..., 3])
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    ps = windows(a, mc)
    with torch.no_grad():
        pc = torch.softmax(nc(torch.stack([to_tensor(p) for p in ps]).to(DEV), 'critic').float(), 1).mean(0).cpu().numpy()
        ok, om = nk(to_tensor(fit_canvas(a))[None].to(DEV), 'both')
        pk = torch.softmax(ok.float(), 1)[0].cpu().numpy()
    cats = mk['categorias']; top = np.argsort(-pk)[:3]
    out = {'defeitos': {d: round(float(v), 3) for d, v in zip(C.DEFEITOS, pc)}, 'defeito_provavel': C.DEFEITOS[int(pc.argmax())],
           'categoria': [[cats[i], round(float(pk[i]), 3)] for i in top], 'n_recortes': len(ps)}
    if om is not None and mk.get('modos'):
        pm = torch.softmax(om.float(), 1)[0].cpu().numpy(); out['modo'] = {m: round(float(v), 3) for m, v in zip(mk['modos'], pm)}
    return out

if __name__ == '__main__':
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    ap = argparse.ArgumentParser(); ap.add_argument('png')
    ap.add_argument('--run', help='pasta do run v0.2 (best_critic.pt e best_cat.pt)')
    ap.add_argument('--weights', help='checkpoint único (.pt), ex. v0.1 runs/w32/best.pt')
    a = ap.parse_args()
    if not a.run and not a.weights:
        a.run = os.path.join(here, 'runs', 'v02') if os.path.exists(os.path.join(here, 'runs', 'v02', 'best_cat.pt')) else None
        if not a.run: a.weights = os.path.join(here, 'runs', 'w32', 'best.pt')
    print(json.dumps(score(load_run(a.run, a.weights), np.array(Image.open(a.png).convert('RGBA'))), ensure_ascii=False))
