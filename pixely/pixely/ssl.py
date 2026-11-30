"""pixely/ssl.py — pré-treino AUTO-SUPERVISIONADO (contrastivo, SimCLR/NT-Xent) de um embedding de ESTILO.

Objetivo: aprender uma representação de estilo de pixel art (sem rótulos) a partir do backbone do pixely
(Net de train.py: blocos b1..b4 e features(x)), para depois servir de feature do "gosto aprendido".

Aumentações (preservam o estilo de pixel — nada de blur, rotação ou escala fracionária):
  - fit_canvas(a, 64, rng): fator inteiro (nearest), posição sorteada;
  - flip horizontal;
  - recorte nativo 48-64 px repreenchido no canvas (native_crop/place_native de train.py);
  - hue_rotate(a, dh) com |dh| <= 0.08 (a paleta faz parte do estilo).

Uso:
  python3 -I pixely/ssl.py --data data_v4 --out runs/ssl_v05 --width 64 --depth 4 --epochs 30 --per-epoch 65536 --batch 256 [--frac 1.0]
  (rodado de dentro de pixely/; data_v4 tem metadata.csv ou metadata.csv.gz e images/<id>.png)

Saídas: best.pt ({'meta': {width, depth, epoch, val_top1}, 'state_dict': backbone}) e history.json.
carregar_embedding(caminho) devolve emb(a: np.ndarray RGBA) -> np.ndarray (4w,) normalizado L2.
"""
import os, sys, json, math, time, argparse
import numpy as np
import torch, torch.nn as nn, torch.nn.functional as F

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely import train as T

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
DEV = T.DEV
TAU = 0.2
VAL_SEED = 101
VAL_N = 2048

def augment(a, rng):
    """Duas vistas por item: fit_canvas + flip + recorte nativo 48-64 + hue leve (|dh| <= 0.08)."""
    a = T.fit_canvas(a, 64, rng)
    if rng.random() < 0.5: a = a[:, ::-1].copy()
    if rng.random() < 0.5:
        size = int(rng.integers(48, 65))
        a = T.place_native(T.native_crop(a, rng, size), 64, rng)
    dh = rng.uniform(-0.08, 0.08)
    if dh != 0: a = T.hue_rotate(a, dh)
    return T.to_tensor(a)

class SSLStream(torch.utils.data.IterableDataset):
    """Gera lotes de duas vistas por item em workers paralelos (como TrainStream em train.py)."""
    def __init__(self, rows, steps, seed, bs):
        self.rows, self.steps, self.seed, self.bs = rows, steps, seed, bs
    def __iter__(self):
        info = torch.utils.data.get_worker_info()
        wid, nw = (info.id, info.num_workers) if info else (0, 1)
        rng = np.random.default_rng(self.seed * 1000 + wid)
        for _ in range(wid, self.steps, nw):
            batch = [self.rows[i] for i in rng.choice(len(self.rows), self.bs, replace=True)]
            x1 = torch.stack([augment(r['img'], rng) for r in batch])
            x2 = torch.stack([augment(r['img'], rng) for r in batch])
            yield x1, x2

class Projection(nn.Module):
    """Cabeça de projeção MLP: 4w -> 4w -> 128 com BN e ReLU."""
    def __init__(self, w):
        super().__init__()
        self.net = nn.Sequential(
            nn.Linear(4 * w, 4 * w), nn.BatchNorm1d(4 * w), nn.ReLU(inplace=True),
            nn.Linear(4 * w, 128), nn.BatchNorm1d(128))
    def forward(self, x): return self.net(x)

def nt_xent(z1, z2, tau=TAU):
    """Perda NT-Xent: para cada vista, a positiva é a outra vista do mesmo item."""
    z = torch.cat([z1, z2], 0).float()
    z = F.normalize(z, dim=1)
    n = z1.shape[0]
    sim = z @ z.T / tau
    sim = sim.masked_fill(torch.eye(2 * n, device=z.device, dtype=torch.bool), -1e9)
    pos = torch.cat([torch.arange(n, 2 * n, device=z.device), torch.arange(0, n, device=z.device)])
    logits = sim.gather(1, pos.unsqueeze(1)).squeeze(1)
    return -(logits - torch.logsumexp(sim, dim=1)).mean()

def val_top1(net, proj, rows, seed=VAL_SEED, n=VAL_N):
    """Acurácia top-1 de recuperação: para cada vista 1, a vista 2 mais próxima (cosseno) é do mesmo item."""
    rows = rows[:n]
    rng = np.random.default_rng(seed)
    X1 = torch.stack([augment(r['img'], rng) for r in rows])
    X2 = torch.stack([augment(r['img'], rng) for r in rows])
    net.eval(); proj.eval()
    Z1, Z2 = [], []
    with torch.no_grad():
        for i in range(0, len(X1), 512):
            Z1.append(proj(net.features(X1[i:i + 512].to(DEV))).cpu())
            Z2.append(proj(net.features(X2[i:i + 512].to(DEV))).cpu())
    Z1 = F.normalize(torch.cat(Z1), dim=1); Z2 = F.normalize(torch.cat(Z2), dim=1)
    pred = (Z1 @ Z2.T).argmax(1)
    return float((pred == torch.arange(len(Z1))).float().mean())

def carregar_embedding(caminho):
    """Devolve emb(a: np.ndarray RGBA) -> np.ndarray (4w,): fit_canvas sem aleatoriedade + backbone.features, L2-normalizado."""
    ck = torch.load(caminho, map_location=DEV, weights_only=True)
    meta = ck['meta']
    net = T.Net(meta['width'], 0.0, n_cats=1, depth=meta.get('depth', 3)).to(DEV)
    net.load_state_dict(ck['state_dict']); net.eval()
    def emb(a):
        x = T.to_tensor(T.fit_canvas(a)).unsqueeze(0).to(DEV)
        with torch.no_grad():
            f = net.features(x)
        f = f / f.norm(dim=1, keepdim=True)
        return f.squeeze(0).cpu().numpy()
    return emb

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True); ap.add_argument('--data', default=os.path.join(ROOT, 'data'))
    ap.add_argument('--width', type=int, default=32); ap.add_argument('--depth', type=int, default=3)
    ap.add_argument('--epochs', type=int, default=30); ap.add_argument('--per-epoch', type=int, default=65536)
    ap.add_argument('--batch', type=int, default=256); ap.add_argument('--frac', type=float, default=1.0)
    ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    torch.manual_seed(a.seed)
    rows = T.load_meta(a.data)
    tr = [r for r in rows if r['split'] == 'treino']; va = [r for r in rows if r['split'] == 'validacao']
    if a.frac < 1.0:   # subamostra por linha, semente 0
        rng = np.random.default_rng(0)
        idx = rng.choice(len(tr), max(1, int(len(tr) * a.frac)), replace=False)
        tr = [tr[i] for i in idx]
    workers = int(os.environ.get('PIXELY_WORKERS', '0'))
    net = T.Net(a.width, 0.0, n_cats=1, depth=a.depth).to(DEV)
    proj = Projection(a.width).to(DEV)
    params = list(net.parameters()) + list(proj.parameters())
    nparams = sum(p.numel() for p in params)
    opt = torch.optim.AdamW(params, lr=1e-3, weight_decay=1e-4)
    steps_ep = math.ceil(a.per_epoch / a.batch); total = steps_ep * a.epochs; warm = steps_ep
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(s, total) / total)))
    print(json.dumps({'device': str(DEV), 'workers': workers, 'n_treino': len(tr), 'n_val': len(va), 'params': nparams})); sys.stdout.flush()
    hist = []; best = -1.0; t0 = time.time()
    for ep in range(1, a.epochs + 1):
        net.train(); proj.train()
        loader = torch.utils.data.DataLoader(SSLStream(tr, steps_ep, a.seed * 100 + ep, a.batch), batch_size=None,
                                             num_workers=workers, persistent_workers=False, prefetch_factor=4 if workers else None)
        tot = 0.0; n = 0
        for x1, x2 in loader:
            x1, x2 = x1.to(DEV, non_blocking=True), x2.to(DEV, non_blocking=True)
            with torch.autocast(device_type=DEV.type, dtype=torch.bfloat16, enabled=DEV.type == 'cuda'):
                z1 = proj(net.features(x1)); z2 = proj(net.features(x2))
                loss = nt_xent(z1, z2)
            opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(params, 2.0)
            opt.step(); sched.step()
            tot += loss.item() * len(x1); n += len(x1)
        vt = val_top1(net, proj, va)
        h = {'ep': ep, 'train_loss': tot / max(1, n), 'val_top1': vt, 'lr': sched.get_last_lr()[0], 't': round(time.time() - t0)}
        hist.append(h)
        print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in h.items()})); sys.stdout.flush()
        json.dump(hist, open(os.path.join(a.out, 'history.json'), 'w'))
        if vt > best:
            best = vt
            torch.save({'meta': {'width': a.width, 'depth': a.depth, 'epoch': ep, 'val_top1': vt},
                        'state_dict': net.state_dict()}, os.path.join(a.out, 'best.pt'))
    print(json.dumps({'best_val_top1': best}))

if __name__ == '__main__':
    main()
