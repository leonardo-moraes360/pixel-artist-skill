"""Inferência do pixely num sprite: probabilidade média de cada defeito, categoria (top-3) e modo.

Uso: python3 -I pixely/predict.py sprite.png [--run runs/<nome>]        # v0.4/v0.3/v0.2: best_critic.pt + best_cat.pt (padrão: runs/v04)
     python3 -I pixely/predict.py sprite.png --realismo chibi             # v0.4: julga relativo ao nível de realismo pedido
     python3 -I pixely/predict.py sprite.png --weights runs/w32/best.pt  # v0.1 (checkpoint único, 8 categorias)
Saída: JSON com 'defeitos' (média por classe), 'defeito_provavel', 'categoria' (top-3), 'modo' e 'n_recortes'.

Crítico 'patch' (v0.1): média sobre recortes 32x32 com passo 8. Crítico 'whole' (v0.2/v0.3): sprite inteiro em escala
nativa no canvas; imagens maiores que o canvas (cenas, tiles, fundos) são cobertas por janelas em escala NATIVA com passo
de meio canvas, e as probabilidades são agregadas (média; 'defeitos_max' traz o máximo entre janelas, para defeito local).
v0.3: a imagem passa antes por `native_scale` (desfaz ampliação inteira por nearest), como no build do dataset.
"""
import os, sys, json, argparse
import numpy as np
from PIL import Image
import torch
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely.train import to_tensor, fit_canvas, place_native, load_checkpoint, build_net, DEV, PATCH

def native_scale(a):
    """Maior fator inteiro k tal que a imagem é ampliação nearest exata por k (igual ao build_dataset)."""
    H, W = a.shape[:2]
    for k in (8, 6, 5, 4, 3, 2):
        if H % k or W % k: continue
        small = a[::k, ::k]
        if np.array_equal(np.repeat(np.repeat(small, k, 0), k, 1), a): return k
    return 1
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

def score(models, a, nativo=True, realismo='desconhecido'):
    mc, nc, mk, nk = models
    a = a.copy()
    if 'alfa_parcial' in (mc.get('defeitos') or []): a[a[..., 3] == 0] = 0     # v0.4: alfa intermediário é defeito a detectar
    else: a[a[..., 3] < 128] = 0; a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    ys, xs = np.nonzero(a[..., 3])
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = native_scale(a) if nativo else 1
    if k > 1: a = a[::k, ::k]
    ps = windows(a, mc)
    with torch.no_grad():
        multi = bool(mc.get('multirrotulo'))
        conds = mc.get('condicoes') or []
        ci = conds.index(realismo) if realismo in conds else 0
        def crit(x):
            c = torch.full((len(x),), ci, dtype=torch.long, device=DEV)
            o = nc(x, 'critic', c).float()
            if not multi: return torch.softmax(o, 1)
            p = torch.sigmoid(o)                                   # v0.4: P(limpo) = P(nenhum defeito)
            return torch.cat([torch.prod(1 - p, 1, keepdim=True), p], 1)
        P = torch.cat([crit(torch.stack([to_tensor(p) for p in ps[i:i + 512]]).to(DEV)) for i in range(0, len(ps), 512)])
        pc = P.mean(0).cpu().numpy(); pmax = P.max(0).values.cpu().numpy()
        ok, om = nk(to_tensor(fit_canvas(a))[None].to(DEV), 'both')
        pk = torch.softmax(ok.float(), 1)[0].cpu().numpy()
    cats = mk['categorias']; top = np.argsort(-pk)[:3]
    out = {'defeitos': {d: round(float(v), 3) for d, v in zip(mc.get('defeitos') or C.DEFEITOS, pc)}, 'defeito_provavel': (mc.get('defeitos') or C.DEFEITOS)[int(pc.argmax())],
           'categoria': [[cats[i], round(float(pk[i]), 3)] for i in top], 'n_recortes': len(ps), 'escala_desfeita': k,
           'defeitos_max': {d: round(float(v), 3) for d, v in zip(mc.get('defeitos') or C.DEFEITOS, pmax)}}
    if om is not None and mk.get('modos'):
        pm = torch.softmax(om.float(), 1)[0].cpu().numpy(); out['modo'] = {m: round(float(v), 3) for m, v in zip(mk['modos'], pm)}
    return out

if __name__ == '__main__':
    here = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
    ap = argparse.ArgumentParser(); ap.add_argument('png')
    ap.add_argument('--run', help='pasta do run v0.2 (best_critic.pt e best_cat.pt)')
    ap.add_argument('--weights', help='checkpoint único (.pt), ex. v0.1 runs/w32/best.pt')
    ap.add_argument('--realismo', default='desconhecido', help='v0.4: chibi | estilizado | realista | hiper_realista (nível pedido à skill)')
    a = ap.parse_args()
    if not a.run and not a.weights:
        a.run = next((os.path.join(here, 'runs', v) for v in ('v05', 'v04', 'v03', 'v02') if os.path.exists(os.path.join(here, 'runs', v, 'best_cat.pt'))), None)
        if not a.run: a.weights = os.path.join(here, 'runs', 'w32', 'best.pt')
    print(json.dumps(score(load_run(a.run, a.weights), np.array(Image.open(a.png).convert('RGBA')), realismo=a.realismo), ensure_ascii=False))
