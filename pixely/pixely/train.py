"""pixely — treino multi-tarefa (crítico de defeitos + categoria + modo) com boas práticas de visão computacional.

Uso:
  python3 -I pixely/train.py --out runs/w32 --data data_v2 --width 32 [--critic-input whole --critic-canvas 128 --depth 4]

- Split por GRUPO (folha/pasta/unidade de origem) feito no build_dataset: sem vazamento de quadros do mesmo personagem.
- Categorias e modos lidos do metadata.csv do dataset e gravados no checkpoint (predict/eval_test leem de lá).
- Treino: amostras geradas por época (corrupção sorteada + augmentation). Val/teste: conjuntos fixos (semente).
- Crítico: entrada 'patch' (recorte 32x32, v0.1) ou 'whole' (sprite inteiro em escala nativa num canvas NxN;
  sprites maiores que o canvas viram recorte NxN). Sem reamostragem: as corrupções são de pixel.
- Augmentation: flip horizontal, rotação de matiz da paleta, posição. Sem flip vertical (luz vem de cima).
- AdamW + weight decay, LR cosseno com warmup, label smoothing, pesos de classe (categoria).
- Early stopping e checkpoint POR CABEÇA (best_critic.pt, best_cat.pt): o run só para quando as duas esgotam
  a paciência. A cabeça 'modo' (rótulo fraco) treina com peso menor e é escolhida junto com a categoria.
- Teste só com eval_test.py (ou --final-test), uma vez, depois de escolhida a configuração pela validação.
- v0.3 (higiene compatível com opaco): o crítico treina só com itens `pixel_estrito` (pixel art de alfa binário e paleta
  pequena; render e pintura digital não servem de exemplo 'limpo'); imagem maior que o canvas é RECORTADA em escala nativa
  ANTES da corrupção (cena/tile/fundo opacos viram recortes opacos 64x64); `--opaque-frac` controla a fração de amostras
  do crítico vindas de itens opacos (tile opaco menor que o canvas é repetido em grade até cobrir o canvas, 80% das vezes);
  métricas do crítico também separadas em transparente x opaco.
"""
import os, sys, csv, json, math, time, argparse, colorsys
import numpy as np
from PIL import Image
import torch, torch.nn as nn, torch.nn.functional as F
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely import corrupt as C

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CATS_ORDEM = ['personagem', 'npc_monstro', 'prop', 'tile', 'efeito', 'ui', 'retrato', 'cenario', 'animal', 'antropomorfico']
CATS = CATS_ORDEM[:8]          # padrão do v0.1 (sobrescrito por set_labels)
MODOS = ['chibi', 'realista', 'hiper_realista']
PATCH, CANVAS = 32, 64
MIN_CHANGE = {'chuvisco': 0.02}
torch.set_num_threads(int(os.environ.get("PIXELY_THREADS", "2")))
DEV = torch.device('cuda' if torch.cuda.is_available() and os.environ.get('PIXELY_CPU') != '1' else 'cpu')
CFG = {'critic_input': 'patch', 'critic_canvas': 64, 'opaque_frac': 0.0}

def set_labels(cats):
    global CATS; CATS = list(cats)

def labels_from(rows, merge=None):
    """Categorias presentes no dataset, na ordem canônica. merge='tile+cenario' junta classes no rótulo da primeira."""
    mp = {}
    if merge:
        for grp in merge.split(','):
            names = grp.split('+')
            for n in names[1:]: mp[n] = names[0]
    for r in rows: r['categoria'] = mp.get(r['categoria'], r['categoria'])
    present = {r['categoria'] for r in rows}
    return [c for c in CATS_ORDEM if c in present] + sorted(present - set(CATS_ORDEM))

def modo_idx(r):
    return MODOS.index(r['modo']) if r.get('modo') in MODOS else -1

class TrainStream(torch.utils.data.IterableDataset):
    """Gera lotes de treino (corrupção + augmentation) em workers paralelos: na GPU o gargalo é a CPU."""
    def __init__(self, rows, steps, seed, bs, cfg, cats, crit_tr=None, crit_op=None):
        self.rows, self.steps, self.seed, self.bs, self.cfg, self.cats = rows, steps, seed, bs, cfg, cats
        self.crit_tr = crit_tr if crit_tr is not None else rows; self.crit_op = crit_op or []
    def __iter__(self):
        CFG.update(self.cfg); set_labels(self.cats)
        info = torch.utils.data.get_worker_info()
        wid, nw = (info.id, info.num_workers) if info else (0, 1)
        rng = np.random.default_rng(self.seed * 1000 + wid)
        for _ in range(wid, self.steps, nw):
            batch = [self.rows[i] for i in rng.integers(0, len(self.rows), self.bs)]
            cb = [self.crit_op[int(rng.integers(0, len(self.crit_op)))] if (self.crit_op and rng.random() < self.cfg.get('opaque_frac', 0))
                  else self.crit_tr[int(rng.integers(0, len(self.crit_tr)))] for _ in range(self.bs)]
            xc, yc = zip(*[critic_sample(r['img'], rng, True) for r in cb])
            xk = [cat_sample(r['img'], rng, True) for r in batch]
            yield (torch.stack(xc), torch.tensor(yc), torch.stack(xk), torch.tensor([CATS.index(r['categoria']) for r in batch]),
                   torch.tensor([modo_idx(r) for r in batch]))

def load_meta(data=None):
    data = data or os.path.join(ROOT, 'data')
    rows = list(csv.DictReader(open(os.path.join(data, 'metadata.csv'))))
    for r in rows:
        r['img'] = np.array(Image.open(os.path.join(data, 'images', r['id'] + '.png')).convert('RGBA'))
        r['op'] = int(r['opaco']) if r.get('opaco', '') != '' else int((r['img'][..., 3] > 0).mean() > 0.98)
        r['estrito'] = int(r.get('pixel_estrito') or 1)
    return rows

def critic_rows(rows):
    """Itens que servem de exemplo para o crítico (pixel art estrita)."""
    return [r for r in rows if r.get('estrito', 1)]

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

def place_native(a, size, rng=None):
    """Sprite inteiro em escala NATIVA num canvas size x size (posição aleatória se rng); maior que o canvas: recorte
    size x size com mais cobertura (sem reduzir: reduzir apagaria os defeitos de pixel que o crítico procura)."""
    H, W = a.shape[:2]
    if H > size or W > size:
        a = patch_of(a, rng if rng is not None else np.random.default_rng(0), size)[:size, :size]; H, W = a.shape[:2]
    c = np.zeros((size, size, 4), np.uint8)
    if rng is not None: y0, x0 = int(rng.integers(0, size - H + 1)), int(rng.integers(0, size - W + 1))
    else: y0, x0 = (size - H) // 2, (size - W) // 2
    c[y0:y0 + H, x0:x0 + W] = a
    return c

def fit_canvas(a, size=CANVAS, rng=None):
    """Encaixa o sprite em size x size por fator INTEIRO (nearest), sem reamostragem fracionária."""
    H, W = a.shape[:2]; m = max(H, W)
    if m > size:
        k = math.ceil(m / size); a = a[::k, ::k]
    else:
        k = max(1, size // m); a = np.repeat(np.repeat(a, k, 0), k, 1)
    H, W = a.shape[:2]; c = np.zeros((size, size, 4), np.uint8)
    if rng is not None: y0, x0 = int(rng.integers(0, size - H + 1)), int(rng.integers(0, size - W + 1))
    else: y0, x0 = (size - H) // 2, (size - W) // 2
    c[y0:y0 + H, x0:x0 + W] = a[:size, :size]
    return c

def critic_view(b, rng, augment):
    if CFG['critic_input'] == 'whole': return place_native(b, CFG['critic_canvas'], rng if augment else None)
    return patch_of(b, rng)

def native_crop(a, rng, size):
    """Imagem maior que o canvas: recorte size x size em escala nativa ANTES da corrupção. Opaca: posição sorteada
    (fixa sem rng); transparente: recorte com mais cobertura, como no v0.2."""
    H, W = a.shape[:2]
    if H <= size and W <= size: return a
    if (a[..., 3] > 0).mean() > 0.98:
        r = rng if rng is not None else np.random.default_rng(0)
        y, x = int(r.integers(0, max(1, H - size + 1))), int(r.integers(0, max(1, W - size + 1)))
        return a[y:y + size, x:x + size]
    return patch_of(a, rng if rng is not None else np.random.default_rng(0), size)[:size, :size]

def tile_fill(a, size, rng):
    """Tile/textura OPACA menor que o canvas: repete em grade (deslocamento sorteado) até cobrir size x size, para o
    crítico ver um recorte opaco do tamanho do canvas (tiles de terreno são feitos para emendar). Aumentação: não é item."""
    H, W = a.shape[:2]
    t = np.tile(a, (size // H + 2, size // W + 2, 1))
    r = rng if rng is not None else np.random.default_rng(0)
    y, x = int(r.integers(0, H)), int(r.integers(0, W))
    return t[y:y + size, x:x + size].copy()

def critic_sample(a, rng, augment):
    if CFG['critic_input'] == 'whole':
        S = CFG['critic_canvas']; a = native_crop(a, rng, S)
        if (a.shape[0] < S or a.shape[1] < S) and (a[..., 3] > 0).mean() > 0.98 and (rng is None or rng.random() < 0.8):
            a = tile_fill(a, S, rng)
    if augment:
        if rng.random() < 0.5: a = a[:, ::-1].copy()
        if rng.random() < 0.5: a = hue_rotate(a, rng.uniform(-0.5, 0.5))
    for _ in range(6):
        d = int(rng.integers(0, len(C.DEFEITOS)))
        name = C.DEFEITOS[d]
        if not C.aplicavel(a, name): continue
        b = C.apply(a, name, rng)
        if name == 'limpo' or C.changed_frac(a, b) >= MIN_CHANGE.get(name, 0.03): break
    else:
        d, b = 0, a
    return to_tensor(critic_view(b, rng, augment)), d

def cat_sample(a, rng, augment):
    if augment:
        if rng.random() < 0.5: a = a[:, ::-1].copy()
        if rng.random() < 0.5: a = hue_rotate(a, rng.uniform(-0.5, 0.5))
        return to_tensor(fit_canvas(a, rng=rng if rng.random() < 0.5 else None))
    return to_tensor(fit_canvas(a))

class Net(nn.Module):
    def __init__(self, w=32, p_drop=0.3, n_cats=8, depth=3, n_modos=0):
        super().__init__()
        def blk(i, o): return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True),
                                            nn.Conv2d(o, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True))
        self.b1, self.b2, self.b3 = blk(4, w), blk(w, 2 * w), blk(2 * w, 4 * w)
        self.b4 = blk(4 * w, 4 * w) if depth >= 4 else None   # 4º bloco: campo receptivo ~61 px (forma inteira)
        self.drop = nn.Dropout(p_drop)
        self.critic = nn.Linear(4 * w, len(C.DEFEITOS)); self.cat = nn.Linear(4 * w, n_cats)
        self.modo = nn.Linear(4 * w, n_modos) if n_modos else None
    def features(self, x):
        x = F.max_pool2d(self.b1(x), 2); x = F.max_pool2d(self.b2(x), 2); x = self.b3(x)
        if self.b4 is not None: x = self.b4(F.max_pool2d(x, 2))
        return self.drop(F.adaptive_avg_pool2d(x, 1).flatten(1))
    def forward(self, x, head):
        f = self.features(x)
        if head == 'both': return self.cat(f), (self.modo(f) if self.modo is not None else None)
        return self.critic(f) if head == 'critic' else self.cat(f)

LAST_OPAQUE = {}

def fixed_set(rows, seed, reps=3):
    """Conjunto fixo. O crítico usa só itens pixel_estrito; a máscara de opacidade das amostras do crítico fica em
    LAST_OPAQUE[seed] (para as métricas transparente x opaco)."""
    rng = np.random.default_rng(seed)
    Xc, yc, Xk, yk, ym, op = [], [], [], [], [], []
    for r in rows:
        if r.get('estrito', 1):
            for _ in range(reps):
                x, d = critic_sample(r['img'], rng, augment=False); Xc.append(x); yc.append(d); op.append(r.get('op', 0))
        Xk.append(cat_sample(r['img'], rng, False)); yk.append(CATS.index(r['categoria'])); ym.append(modo_idx(r))
    LAST_OPAQUE[seed] = torch.tensor(op, dtype=torch.bool)
    return torch.stack(Xc), torch.tensor(yc), torch.stack(Xk), torch.tensor(yk), torch.tensor(ym)

def evaluate_por_opacidade(net, X, y, opaque):
    """Métricas do crítico separadas em transparente x opaco."""
    out = {}
    for nome, m in (('transparente', ~opaque), ('opaco', opaque)):
        if m.any(): out[nome] = evaluate(net, X[m], y[m], 'critic'); out[nome]['n'] = int(m.sum())
    return out

def evaluate(net, X, y, head, bs=512):
    """head: critic | cat | modo. Amostras com rótulo -1 (modo ausente) são ignoradas."""
    keep = y >= 0; X, y = X[keep], y[keep]
    if len(y) == 0: return None
    net.eval(); losses, preds = [], []
    with torch.no_grad():
        for i in range(0, len(X), bs):
            xb, yb = X[i:i + bs].to(DEV), y[i:i + bs].to(DEV)
            o = (net(xb, 'both')[1] if head == 'modo' else net(xb, head)).float()
            losses.append(F.cross_entropy(o, yb, reduction='sum').item()); preds.append(o.argmax(1).cpu())
    p = torch.cat(preds); n = {'critic': len(C.DEFEITOS), 'cat': len(CATS), 'modo': len(MODOS)}[head]
    cm = np.zeros((n, n), int)
    for t, q in zip(y.tolist(), p.tolist()): cm[t, q] += 1
    rec = cm.diagonal() / np.maximum(cm.sum(1), 1); prec = cm.diagonal() / np.maximum(cm.sum(0), 1)
    f1 = np.where(rec + prec > 0, 2 * rec * prec / np.maximum(rec + prec, 1e-9), 0)
    present = cm.sum(1) > 0
    return {'loss': sum(losses) / len(X), 'acc': float((p == y).float().mean()), 'macro_f1': float(f1[present].mean()), 'cm': cm.tolist(), 'f1': f1.round(3).tolist()}

def meta_of(a, n_params):
    return {'width': a.width, 'drop': a.drop, 'depth': a.depth, 'critic_input': a.critic_input, 'critic_canvas': a.critic_canvas,
            'opaque_frac': a.opaque_frac, 'versao': 'v0.3' if a.opaque_frac > 0 else 'v0.2',
            'critic_patch': PATCH, 'cat_canvas': CANVAS, 'categorias': CATS, 'modos': MODOS if a.modo_weight > 0 else [],
            'defeitos': C.DEFEITOS, 'merge_cats': a.merge_cats, 'params': n_params}

def build_net(meta):
    return Net(meta['width'], meta.get('drop', 0.3), len(meta['categorias']), meta.get('depth', 3), len(meta.get('modos') or []))

def load_checkpoint(path):
    """Checkpoint v0.2: {'meta', 'state_dict'}; v0.1: só state_dict (8 categorias, crítico 32x32)."""
    ck = torch.load(path, map_location=DEV, weights_only=True)
    if 'state_dict' in ck: return ck['meta'], ck['state_dict']
    return {'width': ck['critic.weight'].shape[1] // 4, 'depth': 3, 'critic_input': 'patch', 'critic_canvas': 64,
            'categorias': CATS_ORDEM[:8], 'modos': []}, ck

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', required=True); ap.add_argument('--data', default=os.path.join(ROOT, 'data'))
    ap.add_argument('--width', type=int, default=32); ap.add_argument('--depth', type=int, default=3)
    ap.add_argument('--critic-input', choices=['patch', 'whole'], default='patch'); ap.add_argument('--critic-canvas', type=int, default=64)
    ap.add_argument('--frac', type=float, default=1.0); ap.add_argument('--epochs', type=int, default=40)
    ap.add_argument('--patience', type=int, default=6); ap.add_argument('--lr', type=float, default=2e-3)
    ap.add_argument('--wd', type=float, default=5e-4); ap.add_argument('--drop', type=float, default=0.3)
    ap.add_argument('--per-epoch', type=int, default=3000); ap.add_argument('--batch', type=int, default=64)
    ap.add_argument('--cat-smooth', type=float, default=0.05); ap.add_argument('--modo-weight', type=float, default=0.3)
    ap.add_argument('--merge-cats', default='', help="ex.: 'tile+cenario' junta as duas classes")
    ap.add_argument('--final-test', action='store_true'); ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--opaque-frac', type=float, default=0.0, help='fração das amostras do crítico vindas de itens opacos (v0.3: 0.4)')
    ap.add_argument('--val-reps', type=int, default=3, help='amostras do crítico por item na validação')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    CFG.update({'critic_input': a.critic_input, 'critic_canvas': a.critic_canvas, 'opaque_frac': a.opaque_frac})
    torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed)
    rows = load_meta(a.data); set_labels(labels_from(rows, a.merge_cats))
    use_modo = a.modo_weight > 0 and any(modo_idx(r) >= 0 for r in rows)
    if not use_modo: a.modo_weight = 0
    tr = [r for r in rows if r['split'] == 'treino']; va = [r for r in rows if r['split'] == 'validacao']; te = [r for r in rows if r['split'] == 'teste']
    if a.frac < 1.0:   # curva de aprendizado: subamostra por GRUPO
        gs = sorted({r['grupo'] for r in tr}); rng.shuffle(gs); keep = set(gs[:max(1, int(len(gs) * a.frac))])
        tr = [r for r in tr if r['grupo'] in keep]
    t_fs = time.time(); Vc, vyc, Vk, vyk, vym = fixed_set(va, 101, a.val_reps); vop = LAST_OPAQUE[101]
    ctr = critic_rows(tr); cop = [r for r in ctr if r['op']]
    print(json.dumps({'val_fixo_s': round(time.time() - t_fs), 'n_val_critico': len(vyc), 'val_opacas': int(vop.sum()),
                      'treino_critico': len(ctr), 'treino_critico_opacos': len(cop)})); sys.stdout.flush()
    cnt = np.bincount([CATS.index(r['categoria']) for r in tr], minlength=len(CATS)).astype(float)
    cw = torch.tensor((cnt.sum() / np.maximum(cnt, 1) / len(CATS)) ** 0.5, dtype=torch.float32).to(DEV)
    mcnt = np.bincount([modo_idx(r) for r in tr if modo_idx(r) >= 0], minlength=len(MODOS)).astype(float)
    mw = torch.tensor((mcnt.sum() / np.maximum(mcnt, 1) / len(MODOS)) ** 0.5, dtype=torch.float32).to(DEV) if use_modo else None
    workers = int(os.environ.get('PIXELY_WORKERS', '0'))
    print(json.dumps({'device': str(DEV), 'workers': workers, 'gpu': torch.cuda.get_device_name(0) if DEV.type == 'cuda' else None,
                      'categorias': CATS, 'modo': use_modo, 'n_treino': len(tr), 'n_val': len(va)}))
    net = Net(a.width, a.drop, len(CATS), a.depth, len(MODOS) if use_modo else 0).to(DEV); nparams = sum(p.numel() for p in net.parameters())
    meta = meta_of(a, nparams)
    opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=a.wd)
    steps_ep = math.ceil(a.per_epoch / a.batch); total = steps_ep * a.epochs; warm = steps_ep
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(s, total) / total)))
    hist = []; best = {'critic': (1e9, 0), 'cat': (1e9, 0)}; bad = {'critic': 0, 'cat': 0}
    t0 = time.time()
    for ep in range(1, a.epochs + 1):
        net.train(); tl_c = tl_k = n_c = n_k = 0; corr_c = corr_k = 0
        loader = torch.utils.data.DataLoader(TrainStream(tr, steps_ep, a.seed * 100 + ep, a.batch, dict(CFG), CATS, ctr, cop), batch_size=None,
                                             num_workers=workers, persistent_workers=False, prefetch_factor=4 if workers else None)
        for xc, yc, xk, yk, ym in loader:
            xc, yc, xk, yk, ym = xc.to(DEV, non_blocking=True), yc.to(DEV), xk.to(DEV, non_blocking=True), yk.to(DEV), ym.to(DEV)
            with torch.autocast(device_type=DEV.type, dtype=torch.bfloat16, enabled=DEV.type == 'cuda'):
                oc = net(xc, 'critic'); ok, om = net(xk, 'both')
                lc = F.cross_entropy(oc.float(), yc, label_smoothing=0.05); lk = F.cross_entropy(ok.float(), yk, weight=cw, label_smoothing=a.cat_smooth)
                loss = lc + lk
                if use_modo and (ym >= 0).any():
                    loss = loss + a.modo_weight * F.cross_entropy(om.float(), ym, weight=mw, ignore_index=-1, label_smoothing=0.1)
            opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 2.0)
            opt.step(); sched.step()
            tl_c += lc.item() * len(yc); tl_k += lk.item() * len(yk); n_c += len(yc); n_k += len(yk)
            corr_c += (oc.argmax(1) == yc).sum().item(); corr_k += (ok.argmax(1) == yk).sum().item()
        ec, ek = evaluate(net, Vc, vyc, 'critic'), evaluate(net, Vk, vyk, 'cat')
        em = evaluate(net, Vk, vym, 'modo') if use_modo else None
        h = {'ep': ep, 'train_loss_critic': tl_c / n_c, 'train_acc_critic': corr_c / n_c, 'train_loss_cat': tl_k / n_k, 'train_acc_cat': corr_k / n_k,
             'val_loss_critic': ec['loss'], 'val_acc_critic': ec['acc'], 'val_f1_critic': ec['macro_f1'],
             'val_loss_cat': ek['loss'], 'val_acc_cat': ek['acc'], 'val_f1_cat': ek['macro_f1'], 'lr': sched.get_last_lr()[0], 't': round(time.time() - t0)}
        if em: h.update({'val_acc_modo': em['acc'], 'val_f1_modo': em['macro_f1']})
        if vop.any() and (~vop).any():
            eo = evaluate_por_opacidade(net, Vc, vyc, vop)
            h.update({'val_acc_critic_transp': eo['transparente']['acc'], 'val_acc_critic_opaco': eo['opaco']['acc']})
        hist.append(h); print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in h.items()})); sys.stdout.flush()
        for head, vl in (('critic', ec['loss']), ('cat', ek['loss'])):
            if vl < best[head][0] - 1e-4:
                best[head] = (vl, ep); bad[head] = 0
                torch.save({'meta': meta, 'state_dict': net.state_dict()}, os.path.join(a.out, f'best_{head}.pt'))
            else: bad[head] += 1
        if min(bad.values()) >= a.patience:
            print(json.dumps({'early_stop': ep, 'best_ep_critic': best['critic'][1], 'best_ep_cat': best['cat'][1]})); break
    json.dump(hist, open(os.path.join(a.out, 'history.json'), 'w'))
    res = {'width': a.width, 'depth': a.depth, 'critic_input': a.critic_input, 'critic_canvas': a.critic_canvas, 'params': nparams,
           'frac': a.frac, 'n_treino': len(tr), 'data': os.path.relpath(a.data, ROOT), 'categorias': CATS, 'modos': MODOS if use_modo else [],
           'best_ep': best['cat'][1], 'best_ep_critic': best['critic'][1], 'best_ep_cat': best['cat'][1], 'args': vars(a)}
    sub = [tr[i] for i in np.random.default_rng(7).choice(len(tr), min(len(tr), 1500), replace=False)]
    Tc, tyc, Tk, tyk, tym = fixed_set(sub, 202)
    nets = {}
    for head in ('critic', 'cat'):
        _, sd = load_checkpoint(os.path.join(a.out, f'best_{head}.pt')); n = build_net(meta).to(DEV); n.load_state_dict(sd); nets[head] = n
    res['val_critic'] = evaluate(nets['critic'], Vc, vyc, 'critic'); res['train_critic'] = evaluate(nets['critic'], Tc, tyc, 'critic')
    res['val_critic_por_opacidade'] = evaluate_por_opacidade(nets['critic'], Vc, vyc, vop)
    res['val_cat'] = evaluate(nets['cat'], Vk, vyk, 'cat'); res['train_cat'] = evaluate(nets['cat'], Tk, tyk, 'cat')
    if use_modo: res['val_modo'] = evaluate(nets['cat'], Vk, vym, 'modo'); res['train_modo'] = evaluate(nets['cat'], Tk, tym, 'modo')
    res['baseline_majoritaria'] = {'critic_acc': float((vyc == torch.mode(vyc).values).float().mean()),
                                   'cat_acc': float((vyk == torch.mode(torch.tensor([CATS.index(r['categoria']) for r in tr])).values).float().mean())}
    if use_modo:
        vm = vym[vym >= 0]; res['baseline_majoritaria']['modo_acc'] = float((vm == int(np.argmax(mcnt))).float().mean())
    if a.final_test:
        Ec, eyc, Ek, eyk, eym = fixed_set(te, 303)
        res['test_critic'] = evaluate(nets['critic'], Ec, eyc, 'critic'); res['test_cat'] = evaluate(nets['cat'], Ek, eyk, 'cat')
        res['test_critic_por_opacidade'] = evaluate_por_opacidade(nets['critic'], Ec, eyc, LAST_OPAQUE[303])
        if use_modo: res['test_modo'] = evaluate(nets['cat'], Ek, eym, 'modo')
    json.dump(res, open(os.path.join(a.out, 'result.json'), 'w'), indent=1)
    sd = {h: {k: v.detach().cpu().float().numpy().round(6).tolist() for k, v in nets[h].state_dict().items() if v.dtype.is_floating_point} for h in nets}
    json.dump({'arquitetura': meta, 'state_dict_critic': sd['critic'], 'state_dict_cat': sd['cat']}, open(os.path.join(a.out, 'pixely_weights.json'), 'w'))
    short = {k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk in ('acc', 'macro_f1', 'loss', 'critic_acc', 'cat_acc', 'modo_acc')})
             for k, v in res.items() if k != 'args'}
    print(json.dumps(short, ensure_ascii=False))

if __name__ == '__main__':
    main()
