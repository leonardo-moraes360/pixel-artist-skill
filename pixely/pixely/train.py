"""pixely — treino multi-tarefa (crítico de defeitos + categoria) com boas práticas de visão computacional.

Uso:
  python3 -I -m pixely.train --out runs/w32 --width 32 [--frac 1.0] [--epochs 40] [--final-test]

- Split por GRUPO (folha/pasta de origem) feito no build_dataset: sem vazamento de quadros da mesma folha.
- Treino: amostras geradas por época (corrupção sorteada + augmentation). Val/teste: conjuntos fixos (semente).
- Augmentation: flip horizontal, rotação de matiz da paleta inteira, posição do recorte. Sem flip vertical
  (luz vem de cima; inverter muda a relação luz-forma que o crítico avalia).
- AdamW + weight decay, LR cosseno com warmup, label smoothing, pesos de classe (categoria), early stopping (val loss).
- Teste só com --final-test, uma vez, depois de escolhida a configuração pela validação.
"""
import os, sys, csv, json, math, time, argparse, colorsys
import numpy as np
from PIL import Image
import torch, torch.nn as nn, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely import corrupt as C

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CATS = ['personagem', 'npc_monstro', 'prop', 'tile', 'efeito', 'ui', 'retrato', 'cenario']
PATCH, CANVAS = 32, 64
MIN_CHANGE = {'chuvisco': 0.02}
torch.set_num_threads(int(os.environ.get("PIXELY_THREADS", "2")))
DEV = torch.device('cuda' if torch.cuda.is_available() and os.environ.get('PIXELY_CPU') != '1' else 'cpu')

class TrainStream(torch.utils.data.IterableDataset):
    """Gera lotes de treino (corrupção + augmentation) em workers paralelos: na GPU o gargalo é a CPU."""
    def __init__(self, rows, steps, seed): self.rows, self.steps, self.seed = rows, steps, seed
    def __iter__(self):
        info = torch.utils.data.get_worker_info()
        wid, nw = (info.id, info.num_workers) if info else (0, 1)
        rng = np.random.default_rng(self.seed * 1000 + wid)
        for _ in range(wid, self.steps, nw):
            batch = [self.rows[i] for i in rng.integers(0, len(self.rows), 64)]
            xc, yc = zip(*[critic_sample(r['img'], rng, True) for r in batch])
            xk = [cat_sample(r['img'], rng, True) for r in batch]
            yield torch.stack(xc), torch.tensor(yc), torch.stack(xk), torch.tensor([CATS.index(r['categoria']) for r in batch])

def load_meta():
    rows = list(csv.DictReader(open(os.path.join(ROOT, 'data', 'metadata.csv'))))
    for r in rows: r['img'] = np.array(Image.open(os.path.join(ROOT, 'data', 'images', r['id'] + '.png')).convert('RGBA'))
    return rows

def hue_rotate(a, dh):
    m = a[..., 3] > 0
    if dh == 0 or not m.any(): return a
    b = a.copy(); cols, inv = np.unique(a[m][:, :3], axis=0, return_inverse=True)
    new = []
    for r, g, bl in cols / 255.0:
        h, l, s = colorsys.rgb_to_hls(r, g, bl); new.append(colorsys.hls_to_rgb((h + dh) % 1, l, s))
    vals = b[m]; vals[:, :3] = (np.array(new) * 255).round().astype(np.uint8)[inv.ravel()]; b[m] = vals
    return b

def to_tensor(a):
    x = a.astype(np.float32) / 255.0
    x[..., :3] = (x[..., :3] - 0.5) / 0.5 * x[..., 3:4]     # transparente = 0
    return torch.from_numpy(x.transpose(2, 0, 1).copy())

def patch_of(a, rng, size=PATCH):
    """Recorte size x size com >= 40% opaco (pad se o sprite for menor)."""
    H, W = a.shape[:2]
    if H < size or W < size:
        c = np.zeros((max(H, size), max(W, size), 4), np.uint8)
        y0, x0 = (c.shape[0] - H) // 2, (c.shape[1] - W) // 2; c[y0:y0 + H, x0:x0 + W] = a; a = c; H, W = a.shape[:2]
    best = None
    for _ in range(8):
        y, x = rng.integers(0, H - size + 1), rng.integers(0, W - size + 1)
        p = a[y:y + size, x:x + size]; cov = (p[..., 3] > 0).mean()
        if best is None or cov > best[0]: best = (cov, p)
        if cov >= 0.4: break
    return best[1]

def fit_canvas(a, size=CANVAS):
    """Encaixa o sprite em size x size por fator INTEIRO (nearest), sem reamostragem fracionária."""
    H, W = a.shape[:2]; m = max(H, W)
    if m > size:
        k = math.ceil(m / size); a = a[::k, ::k]
    else:
        k = max(1, size // m); a = np.repeat(np.repeat(a, k, 0), k, 1)
    H, W = a.shape[:2]; c = np.zeros((size, size, 4), np.uint8)
    y0, x0 = (size - H) // 2, (size - W) // 2; c[y0:y0 + H, x0:x0 + W] = a[:size, :size]
    return c

def critic_sample(a, rng, augment):
    if augment:
        if rng.random() < 0.5: a = a[:, ::-1].copy()
        if rng.random() < 0.5: a = hue_rotate(a, rng.uniform(-0.5, 0.5))
    for _ in range(4):
        d = int(rng.integers(0, len(C.DEFEITOS)))
        name = C.DEFEITOS[d]
        b = C.apply(a, name, rng)
        if name == 'limpo' or C.changed_frac(a, b) >= MIN_CHANGE.get(name, 0.03): break
    else:
        d, b = 0, a
    return to_tensor(patch_of(b, rng)), d

def cat_sample(a, rng, augment):
    if augment:
        if rng.random() < 0.5: a = a[:, ::-1].copy()
        if rng.random() < 0.5: a = hue_rotate(a, rng.uniform(-0.5, 0.5))
    return to_tensor(fit_canvas(a))

class Net(nn.Module):
    def __init__(self, w=32, p_drop=0.3):
        super().__init__()
        def blk(i, o): return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True),
                                            nn.Conv2d(o, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True))
        self.b1, self.b2, self.b3 = blk(4, w), blk(w, 2 * w), blk(2 * w, 4 * w)
        self.drop = nn.Dropout(p_drop)
        self.critic = nn.Linear(4 * w, len(C.DEFEITOS)); self.cat = nn.Linear(4 * w, len(CATS))
    def features(self, x):
        x = F.max_pool2d(self.b1(x), 2); x = F.max_pool2d(self.b2(x), 2); x = self.b3(x)
        return self.drop(F.adaptive_avg_pool2d(x, 1).flatten(1))
    def forward(self, x, head):
        f = self.features(x); return self.critic(f) if head == 'critic' else self.cat(f)

def fixed_set(rows, seed, reps=3):
    rng = np.random.default_rng(seed)
    Xc, yc, Xk, yk = [], [], [], []
    for r in rows:
        for _ in range(reps):
            x, d = critic_sample(r['img'], rng, augment=False); Xc.append(x); yc.append(d)
        Xk.append(cat_sample(r['img'], rng, False)); yk.append(CATS.index(r['categoria']))
    return torch.stack(Xc), torch.tensor(yc), torch.stack(Xk), torch.tensor(yk)

def evaluate(net, X, y, head, bs=256):
    net.eval(); losses, preds = [], []
    with torch.no_grad():
        for i in range(0, len(X), bs):
            xb, yb = X[i:i + bs].to(DEV), y[i:i + bs].to(DEV)
            o = net(xb, head).float(); losses.append(F.cross_entropy(o, yb, reduction='sum').item()); preds.append(o.argmax(1).cpu())
    p = torch.cat(preds); n = len(C.DEFEITOS) if head == 'critic' else len(CATS)
    cm = np.zeros((n, n), int)
    for t, q in zip(y.tolist(), p.tolist()): cm[t, q] += 1
    rec = cm.diagonal() / np.maximum(cm.sum(1), 1); prec = cm.diagonal() / np.maximum(cm.sum(0), 1)
    f1 = np.where(rec + prec > 0, 2 * rec * prec / np.maximum(rec + prec, 1e-9), 0)
    present = cm.sum(1) > 0
    return {'loss': sum(losses) / len(X), 'acc': float((p == y).float().mean()), 'macro_f1': float(f1[present].mean()), 'cm': cm.tolist(), 'f1': f1.round(3).tolist()}

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True); ap.add_argument('--width', type=int, default=32)
    ap.add_argument('--frac', type=float, default=1.0); ap.add_argument('--epochs', type=int, default=40)
    ap.add_argument('--patience', type=int, default=6); ap.add_argument('--lr', type=float, default=2e-3)
    ap.add_argument('--wd', type=float, default=5e-4); ap.add_argument('--drop', type=float, default=0.3)
    ap.add_argument('--per-epoch', type=int, default=3000); ap.add_argument('--final-test', action='store_true')
    ap.add_argument('--seed', type=int, default=0)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed)
    rows = load_meta()
    tr = [r for r in rows if r['split'] == 'treino']; va = [r for r in rows if r['split'] == 'validacao']; te = [r for r in rows if r['split'] == 'teste']
    if a.frac < 1.0:   # curva de aprendizado: subamostra por GRUPO
        gs = sorted({r['grupo'] for r in tr}); rng.shuffle(gs); keep = set(gs[:max(1, int(len(gs) * a.frac))])
        tr = [r for r in tr if r['grupo'] in keep]
    Vc, vyc, Vk, vyk = fixed_set(va, 101)
    # pesos de classe (categoria) pelo inverso da frequência no treino
    cnt = np.bincount([CATS.index(r['categoria']) for r in tr], minlength=len(CATS)).astype(float)
    cw = torch.tensor((cnt.sum() / np.maximum(cnt, 1) / len(CATS)) ** 0.5, dtype=torch.float32).to(DEV)
    workers = int(os.environ.get('PIXELY_WORKERS', '0'))
    scaler = torch.amp.GradScaler('cuda', enabled=DEV.type == 'cuda')
    print(json.dumps({'device': str(DEV), 'workers': workers, 'gpu': torch.cuda.get_device_name(0) if DEV.type == 'cuda' else None}))
    net = Net(a.width, a.drop).to(DEV); nparams = sum(p.numel() for p in net.parameters())
    opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=a.wd)
    steps_ep = math.ceil(a.per_epoch / 64); total = steps_ep * a.epochs; warm = steps_ep
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(s, total) / total)))
    hist, best, bad = [], (1e9, None), 0
    t0 = time.time()
    for ep in range(1, a.epochs + 1):
        net.train(); tl_c = tl_k = n_c = n_k = 0; corr_c = corr_k = 0
        loader = torch.utils.data.DataLoader(TrainStream(tr, steps_ep, a.seed * 100 + ep), batch_size=None, num_workers=workers,
                                             persistent_workers=False, prefetch_factor=4 if workers else None)
        for xc, yc, xk, yk in loader:
            xc, yc, xk, yk = xc.to(DEV, non_blocking=True), yc.to(DEV), xk.to(DEV, non_blocking=True), yk.to(DEV)
            with torch.autocast(device_type=DEV.type, dtype=torch.bfloat16 if DEV.type == 'cuda' else torch.bfloat16, enabled=DEV.type == 'cuda'):
                oc, ok = net(xc, 'critic'), net(xk, 'cat')
                lc = F.cross_entropy(oc.float(), yc, label_smoothing=0.05); lk = F.cross_entropy(ok.float(), yk, weight=cw, label_smoothing=0.05)
                loss = lc + lk
            opt.zero_grad(); scaler.scale(loss).backward(); scaler.unscale_(opt); nn.utils.clip_grad_norm_(net.parameters(), 2.0)
            scaler.step(opt); scaler.update(); sched.step()
            tl_c += lc.item() * len(yc); tl_k += lk.item() * len(yk); n_c += len(yc); n_k += len(yk)
            corr_c += (oc.argmax(1) == yc).sum().item(); corr_k += (ok.argmax(1) == yk).sum().item()
        ec, ek = evaluate(net, Vc, vyc, 'critic'), evaluate(net, Vk, vyk, 'cat')
        vloss = ec['loss'] + ek['loss']
        h = {'ep': ep, 'train_loss_critic': tl_c / n_c, 'train_acc_critic': corr_c / n_c, 'train_loss_cat': tl_k / n_k, 'train_acc_cat': corr_k / n_k,
             'val_loss_critic': ec['loss'], 'val_acc_critic': ec['acc'], 'val_f1_critic': ec['macro_f1'],
             'val_loss_cat': ek['loss'], 'val_acc_cat': ek['acc'], 'val_f1_cat': ek['macro_f1'], 'lr': sched.get_last_lr()[0], 't': round(time.time() - t0)}
        hist.append(h); print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in h.items()})); sys.stdout.flush()
        if vloss < best[0] - 1e-4:
            best = (vloss, ep); bad = 0; torch.save(net.state_dict(), os.path.join(a.out, 'best.pt'))
        else:
            bad += 1
            if bad >= a.patience: print(json.dumps({'early_stop': ep, 'best_ep': best[1]})); break
    json.dump(hist, open(os.path.join(a.out, 'history.json'), 'w'))
    net.load_state_dict(torch.load(os.path.join(a.out, 'best.pt'), map_location=DEV))
    res = {'width': a.width, 'params': nparams, 'frac': a.frac, 'n_treino': len(tr), 'best_ep': best[1],
           'val_critic': evaluate(net, Vc, vyc, 'critic'), 'val_cat': evaluate(net, Vk, vyk, 'cat')}
    # treino (conjunto fixo, sem augmentation) para medir o gap treino-validação
    sub = [tr[i] for i in np.random.default_rng(7).choice(len(tr), min(len(tr), 600), replace=False)]
    Tc, tyc, Tk, tyk = fixed_set(sub, 202)
    res['train_critic'] = evaluate(net, Tc, tyc, 'critic'); res['train_cat'] = evaluate(net, Tk, tyk, 'cat')
    # baselines: classe majoritária
    res['baseline_majoritaria'] = {'critic_acc': float((vyc == torch.mode(vyc).values).float().mean()), 'cat_acc': float((vyk == torch.mode(torch.tensor([CATS.index(r['categoria']) for r in tr])).values).float().mean())}
    if a.final_test:
        Ec, eyc, Ek, eyk = fixed_set(te, 303)
        res['test_critic'] = evaluate(net, Ec, eyc, 'critic'); res['test_cat'] = evaluate(net, Ek, eyk, 'cat')
    json.dump(res, open(os.path.join(a.out, 'result.json'), 'w'), indent=1)
    sd = {k: v.detach().cpu().float().numpy().round(6).tolist() for k, v in net.state_dict().items() if v.dtype.is_floating_point}
    json.dump({'arquitetura': {'width': a.width, 'drop': a.drop, 'entrada': 'RGBA normalizado, transparente=0', 'critic_patch': PATCH, 'cat_canvas': CANVAS},
               'defeitos': C.DEFEITOS, 'categorias': CATS, 'state_dict': sd}, open(os.path.join(a.out, 'pixely_weights.json'), 'w'))
    print(json.dumps({k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk in ('acc', 'macro_f1', 'loss', 'critic_acc', 'cat_acc')}) for k, v in res.items()}, ensure_ascii=False))

if __name__ == '__main__':
    main()
