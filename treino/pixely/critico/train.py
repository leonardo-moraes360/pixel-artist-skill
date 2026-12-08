"""pixely — treino multi-tarefa (crítico de defeitos + categoria + modo) com boas práticas de visão computacional.

Uso:
  python -m pixely.critico.train --out runs/w32 --data data_v2 --width 32 [--critic-input whole --critic-canvas 128 --depth 4]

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
from pixely.critico import corrupt as C

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
CATS_ORDEM = ['personagem', 'npc_monstro', 'prop', 'tile', 'efeito', 'ui', 'retrato', 'cenario', 'animal', 'antropomorfico']
CATS = CATS_ORDEM[:8]          # padrão do v0.1 (sobrescrito por set_labels)
MODOS_ORDEM = ['chibi', 'estilizado', 'realista', 'hiper_realista']
MODOS = ['chibi', 'realista', 'hiper_realista']   # padrão v0.2–v0.5 (sobrescrito por set_modos quando estilizado existe)
from pixely.comum.imagem import PATCH, CANVAS, hue_rotate, patch_of, place_native, fit_canvas, to_array   # sem torch (inferência via ONNX)

def to_tensor(a): return torch.from_numpy(to_array(a))
MIN_CHANGE = {'chuvisco': 0.02, 'doubles': 0.01, 'degraus': 0.01}
torch.set_num_threads(int(os.environ.get("PIXELY_THREADS", "2")))
DEV = torch.device('cuda' if torch.cuda.is_available() and os.environ.get('PIXELY_CPU') != '1' else 'cpu')
CFG = {'critic_input': 'patch', 'critic_canvas': 64, 'opaque_frac': 0.0, 'defeitos': list(C.DEFEITOS), 'multi': False}
# v0.4: condicionamento pelo nível de realismo pedido à skill (§1). Alguns defeitos só são defeito em certos níveis:
# contorno completo é correto em chibi (§6 'Contorno conforme o realismo'); planos de 1-2 tons valem até estilizado.
NIVEIS = ['desconhecido', 'chibi', 'estilizado', 'realista', 'hiper_realista']
DEPENDE = {'contorno_preto': {'desconhecido', 'estilizado', 'realista', 'hiper_realista'},
           'bandas': {'desconhecido', 'realista', 'hiper_realista'}}
N_DEFEITOS_P = [0.25, 0.45, 0.22, 0.08]    # quantos defeitos por amostra (0 = limpo)
LAST_COND = {}
LAST_MAPA = {}      # v0.5: máscaras de defeito por pixel de parte do conjunto fixo (as primeiras N_MAPA amostras)
N_MAPA = 3000

def set_defeitos(nomes):
    """Lista de classes do crítico (v0.4: C.DEFEITOS_V4, com as regras da §6 da skill)."""
    CFG['defeitos'] = list(nomes); C.DEFEITOS = list(nomes)

def set_labels(cats):
    global CATS; CATS = list(cats)

def set_modos(modos):
    global MODOS; MODOS = list(modos)

def modos_from(rows):
    present = {r.get('modo') for r in rows if r.get('modo') in MODOS_ORDEM}
    if not present: return list(MODOS)
    return [m for m in MODOS_ORDEM if m in present]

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
    def __init__(self, rows, steps, seed, bs, cfg, cats, crit_tr=None, crit_op=None, p_rows=None, p_tr=None, p_op=None, modos=None):
        self.rows, self.steps, self.seed, self.bs, self.cfg, self.cats = rows, steps, seed, bs, cfg, cats
        self.modos = list(modos) if modos is not None else list(MODOS)
        self.crit_tr = crit_tr if crit_tr is not None else rows; self.crit_op = crit_op or []
        self.p_rows, self.p_tr, self.p_op = p_rows, p_tr, p_op   # pesos de amostragem (v0.4); None = uniforme
    def __iter__(self):
        CFG.update(self.cfg); set_labels(self.cats); set_modos(self.modos); set_defeitos(self.cfg['defeitos'])
        info = torch.utils.data.get_worker_info()
        wid, nw = (info.id, info.num_workers) if info else (0, 1)
        rng = np.random.default_rng(self.seed * 1000 + wid)
        for _ in range(wid, self.steps, nw):
            batch = [self.rows[i] for i in rng.choice(len(self.rows), self.bs, p=self.p_rows)]
            cb = [self.crit_op[int(rng.choice(len(self.crit_op), p=self.p_op))] if (self.crit_op and rng.random() < self.cfg.get('opaque_frac', 0))
                  else self.crit_tr[int(rng.choice(len(self.crit_tr), p=self.p_tr))] for _ in range(self.bs)]
            mc = None
            if self.cfg.get('multi'):
                amostras = [critic_sample_multi(r['img'], rng, True, r.get('modo')) for r in cb]
                if self.cfg.get('mapa'): xc, yc, cc, mc = zip(*amostras); mc = torch.stack(mc)
                else: xc, yc, cc = zip(*amostras)
                yc = torch.tensor(np.stack(yc)); cc = torch.tensor(cc)
            else:
                xc, yc = zip(*[critic_sample(r['img'], rng, True) for r in cb]); yc = torch.tensor(yc); cc = torch.zeros(len(cb), dtype=torch.long)
            xk = [cat_sample(r['img'], rng, True) for r in batch]
            out = (torch.stack(xc), yc, cc, torch.stack(xk), torch.tensor([CATS.index(r['categoria']) for r in batch]),
                   torch.tensor([modo_idx(r) for r in batch]))
            yield out + ((mc,) if self.cfg.get('mapa') else ())

CACHE = os.environ.get('PIXELY_CACHE', os.path.join(ROOT, '.cache'))     # cache em disco (treino/.cache, fora do git)

def _chave(*partes):
    import hashlib
    return hashlib.sha1(json.dumps(partes, sort_keys=True, default=str).encode()).hexdigest()[:16]

def carregar_imagens(data, ids):
    """Imagens RGBA decodificadas, como views de um único buffer uint8 (compartilhado por fork com os workers do
    DataLoader, sem cópia). O buffer fica em cache (treino/.cache, ~1,6 GB no v4): a decodificação serial dos PNGs
    levava ~1 min; o cache carrega em segundos. A chave usa o caminho, os ids e o tamanho/mtime de cada pasta."""
    pasta = os.path.join(data, 'images'); st = os.stat(pasta)
    chave = _chave(os.path.abspath(data), len(ids), ids[:3], ids[-3:], st.st_mtime_ns, _chave(ids))
    pb, pi = os.path.join(CACHE, f'imgs_{chave}.npy'), os.path.join(CACHE, f'imgs_{chave}_idx.npy')
    if os.path.exists(pb) and os.path.exists(pi):
        buf, idx = np.load(pb), np.load(pi)
    else:
        from concurrent.futures import ThreadPoolExecutor
        def ler(i): return np.array(Image.open(os.path.join(pasta, i + '.png')).convert('RGBA'))
        with ThreadPoolExecutor(min(16, os.cpu_count() or 4)) as ex: imgs = list(ex.map(ler, ids, chunksize=256))
        idx = np.zeros((len(imgs), 3), np.int64); off = 0
        for k, im in enumerate(imgs): idx[k] = (off, im.shape[0], im.shape[1]); off += im.size
        buf = np.empty(off, np.uint8)
        for k, im in enumerate(imgs): o, h, w = idx[k]; buf[o:o + h * w * 4] = im.ravel()
        del imgs; os.makedirs(CACHE, exist_ok=True)
        np.save(pb + '.tmp.npy', buf); np.save(pi + '.tmp.npy', idx); os.replace(pb + '.tmp.npy', pb); os.replace(pi + '.tmp.npy', pi)
    return [buf[o:o + h * w * 4].reshape(h, w, 4) for o, h, w in idx]

def load_meta(data=None):
    data = data or os.path.join(ROOT, 'data')
    mp = os.path.join(data, 'metadata.csv')
    if not os.path.exists(mp) and os.path.exists(mp + '.gz'):   # v4: o git versiona só o metadata.csv.gz (79 MB sem compressão)
        import gzip; rows = list(csv.DictReader(gzip.open(mp + '.gz', 'rt', encoding='utf-8')))
    else: rows = list(csv.DictReader(open(mp)))
    for r, im in zip(rows, carregar_imagens(data, [r['id'] for r in rows])):
        r['img'] = im
        r['op'] = int(r['opaco']) if r.get('opaco', '') != '' else int((r['img'][..., 3] > 0).mean() > 0.98)
        r['estrito'] = int(r.get('pixel_estrito') or 1)
    return rows

def critic_rows(rows):
    """Itens que servem de exemplo para o crítico (pixel art estrita)."""
    return [r for r in rows if r.get('estrito', 1)]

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

def cond_de(modo, rng):
    """Nível de realismo da amostra: 15% desconhecido; senão o modo do item (70%) ou um nível sorteado."""
    if rng.random() < 0.15: return 0
    base = {'chibi': 1, 'estilizado': 2, 'realista': 3, 'hiper_realista': 4}.get(modo)
    if base is not None and rng.random() < 0.7:
        return 2 if ('estilizado' not in MODOS and base == 3 and rng.random() < 0.3) else base
    return int(rng.integers(1, len(NIVEIS)))

def critic_sample_multi(a, rng, augment, modo=None):
    """v0.4: 0 a 3 defeitos sorteados e aplicados em sequência; rótulo = vetor 0/1 por defeito (sem 'limpo'), já
    resolvido pelo nível de realismo (DEPENDE). Devolve (tensor, rótulo float, nível)."""
    if CFG['critic_input'] == 'whole':
        S = CFG['critic_canvas']; a = native_crop(a, rng, S)
        if (a.shape[0] < S or a.shape[1] < S) and (a[..., 3] > 0).mean() > 0.98 and (rng is None or rng.random() < 0.8):
            a = tile_fill(a, S, rng)
    if augment:
        if rng.random() < 0.5: a = a[:, ::-1].copy()
        if rng.random() < 0.5: a = hue_rotate(a, rng.uniform(-0.5, 0.5))
    nomes = C.DEFEITOS[1:]; y = np.zeros(len(nomes), np.float32)
    cond = cond_de(modo, rng)
    k = int(rng.choice(len(N_DEFEITOS_P), p=N_DEFEITOS_P))
    b = a; aplicados = 0
    M = np.zeros(a.shape[:2] + (len(nomes),), np.uint8) if CFG.get('mapa') else None
    for i in rng.permutation(len(nomes)):
        if aplicados >= k: break
        nome = nomes[i]
        if not C.aplicavel(b, nome): continue
        c = C.apply(b, nome, rng)
        if C.changed_frac(b, c) < MIN_CHANGE.get(nome, 0.03) or (c[..., 3] > 0).sum() < 16: continue
        # aplicado mas correto neste nível (ex.: contorno completo em chibi) -> rótulo 0
        y[i] = 1 if (nome not in DEPENDE or NIVEIS[cond] in DEPENDE[nome]) else 0
        if M is not None:
            mud = np.any(b != c, -1)
            # 'grade' desloca linhas/colunas: as máscaras dos defeitos anteriores ficam aproximadas (aceito)
            if y[i]: M[..., i] |= mud.astype(np.uint8)
        b = c; aplicados += 1
    if M is None:
        return to_tensor(critic_view(b, rng, augment)), y, cond
    z = critic_view(np.concatenate([b, M * 255], -1), rng, augment)   # mesmo recorte/posição para imagem e máscara
    return to_tensor(np.ascontiguousarray(z[..., :4])), y, cond, torch.from_numpy(np.ascontiguousarray((z[..., 4:] > 0).transpose(2, 0, 1)))

def cat_sample(a, rng, augment):
    if augment:
        if rng.random() < 0.5: a = a[:, ::-1].copy()
        if rng.random() < 0.5: a = hue_rotate(a, rng.uniform(-0.5, 0.5))
        return to_tensor(fit_canvas(a, rng=rng if rng.random() < 0.5 else None))
    return to_tensor(fit_canvas(a))

class Net(nn.Module):
    def __init__(self, w=32, p_drop=0.3, n_cats=8, depth=3, n_modos=0, n_def=None, n_cond=0, n_mapa=0):
        super().__init__()
        def blk(i, o): return nn.Sequential(nn.Conv2d(i, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True),
                                            nn.Conv2d(o, o, 3, padding=1, bias=False), nn.BatchNorm2d(o), nn.ReLU(inplace=True))
        self.b1, self.b2, self.b3 = blk(4, w), blk(w, 2 * w), blk(2 * w, 4 * w)
        self.b4 = blk(4 * w, 4 * w) if depth >= 4 else None   # 4º bloco: campo receptivo ~61 px (forma inteira)
        self.drop = nn.Dropout(p_drop)
        self.critic = nn.Linear(4 * w, n_def or len(C.DEFEITOS)); self.cat = nn.Linear(4 * w, n_cats)
        self.modo = nn.Linear(4 * w, n_modos) if n_modos else None
        self.film = nn.Embedding(n_cond, 8 * w) if n_cond else None     # v0.4: (gama, beta) por canal do último bloco
        if self.film is not None: nn.init.zeros_(self.film.weight)      # começa neutro (identidade)
        self.n_mapa = n_mapa
        if n_mapa:   # v0.5: decodificador tipo FPN -> logits por pixel e por defeito, na resolução de entrada
            d = 32
            self.lat = nn.ModuleList([nn.Conv2d(c, d, 1) for c in (w, 2 * w, 4 * w, 4 * w)])
            self.dec = nn.Sequential(nn.Conv2d(d, d, 3, padding=1, bias=False), nn.BatchNorm2d(d), nn.ReLU(inplace=True), nn.Conv2d(d, n_mapa, 1))
    def critic_e_mapa(self, x, cond=None):
        """Uma passada: logits do crítico (B, K) e do mapa (B, K, H, W)."""
        f1 = self.b1(x); f2 = self.b2(F.max_pool2d(f1, 2)); f3 = self.b3(F.max_pool2d(f2, 2)); f4 = self.b4(F.max_pool2d(f3, 2))
        if self.film is not None:
            if cond is None: cond = torch.zeros(x.shape[0], dtype=torch.long, device=x.device)
            g, b = self.film(cond).chunk(2, 1); f4 = f4 * (1 + g[:, :, None, None]) + b[:, :, None, None]
        crit = self.critic(self.drop(F.adaptive_avg_pool2d(f4, 1).flatten(1)))
        t = self.lat[3](f4)
        for lat, f in ((self.lat[2], f3), (self.lat[1], f2), (self.lat[0], f1)):
            t = F.interpolate(t, size=f.shape[-2:], mode='nearest') + lat(f)
        return crit, self.dec(t)
    def features(self, x, cond=None):
        x = F.max_pool2d(self.b1(x), 2); x = F.max_pool2d(self.b2(x), 2); x = self.b3(x)
        if self.b4 is not None: x = self.b4(F.max_pool2d(x, 2))
        if self.film is not None:
            if cond is None: cond = torch.zeros(x.shape[0], dtype=torch.long, device=x.device)
            g, b = self.film(cond).chunk(2, 1)
            x = x * (1 + g[:, :, None, None]) + b[:, :, None, None]
        return self.drop(F.adaptive_avg_pool2d(x, 1).flatten(1))
    def forward(self, x, head, cond=None):
        f = self.features(x, cond if head == 'critic' else None)
        if head == 'both': return self.cat(f), (self.modo(f) if self.modo is not None else None)
        return self.critic(f) if head == 'critic' else self.cat(f)

LAST_OPAQUE = {}

def de_tensor(x):
    """Inverso de to_array em lote: float (N, 4, H, W) -> RGBA uint8 (N, H, W, 4). Onde o alfa é 0 o RGB se perde, mas
    to_array dá 0 ali de qualquer jeito, então to_array(de_tensor(x)) == x bit a bit (conferido ao gravar o cache)."""
    x = x.numpy() if isinstance(x, torch.Tensor) else x
    al = np.round(x[:, 3] * 255).astype(np.uint8)
    a = al.astype(np.float32) / 255.0
    with np.errstate(divide='ignore', invalid='ignore'):
        rgb = np.where(a[:, None] > 0, np.round((x[:, :3] / a[:, None] * 0.5 + 0.5) * 255), 0)
    return np.concatenate([np.clip(rgb, 0, 255).astype(np.uint8), al[:, None]], 1).transpose(0, 2, 3, 1)

def de_uint8(u):
    """RGBA uint8 (N, H, W, 4) -> tensor float (N, 4, H, W), vetorizado (mesma conta de to_array)."""
    x = u.astype(np.float32) / 255.0
    x[..., :3] = (x[..., :3] - 0.5) / 0.5 * x[..., 3:4]
    return torch.from_numpy(np.ascontiguousarray(x.transpose(0, 3, 1, 2)))

def fixed_set(rows, seed, reps=3):
    """Conjunto fixo, com cache em disco (treino/.cache): a chave é o conjunto de itens, a semente, reps, a configuração
    do crítico, a lista de defeitos, as categorias e os modos. Gerar o da validação do v4 levava 1 a 4 min por run."""
    chave = _chave('fixo', seed, reps, CFG, C.DEFEITOS, CATS, MODOS, N_MAPA, [(r['id'], r['img'].shape) for r in rows])
    p = os.path.join(CACHE, f'fixo_{chave}.npz')
    if os.path.exists(p):
        z = np.load(p)
        LAST_OPAQUE[seed] = torch.from_numpy(z['op']); LAST_COND[seed] = torch.from_numpy(z['cc'])
        if 'mm' in z: LAST_MAPA[seed] = torch.from_numpy(z['mm'])
        return de_uint8(z['Xc']), torch.from_numpy(z['yc']), de_uint8(z['Xk']), torch.from_numpy(z['yk']), torch.from_numpy(z['ym'])
    out = _fixed_set(rows, seed, reps)
    Xc, Xk = de_tensor(out[0]), de_tensor(out[2])
    if torch.equal(de_uint8(Xc), out[0]) and torch.equal(de_uint8(Xk), out[2]):
        os.makedirs(CACHE, exist_ok=True); extra = {'mm': LAST_MAPA[seed].numpy()} if seed in LAST_MAPA else {}
        np.savez(p + '.tmp.npz', Xc=Xc, yc=out[1].numpy(), Xk=Xk, yk=out[3].numpy(), ym=out[4].numpy(),
                 op=LAST_OPAQUE[seed].numpy(), cc=LAST_COND[seed].numpy(), **extra)
        os.replace(p + '.tmp.npz', p)
    return out

def _fixed_set(rows, seed, reps=3):
    """Conjunto fixo. O crítico usa só itens pixel_estrito; a máscara de opacidade das amostras do crítico fica em
    LAST_OPAQUE[seed] (para as métricas transparente x opaco)."""
    rng = np.random.default_rng(seed)
    Xc, yc, Xk, yk, ym, op, cc, mm = [], [], [], [], [], [], [], []
    for r in rows:
        if r.get('estrito', 1):
            for _ in range(reps):
                if CFG.get('multi'):
                    o = critic_sample_multi(r['img'], rng, False, r.get('modo')); x, d, c = o[:3]; cc.append(c)
                    if CFG.get('mapa') and len(mm) < N_MAPA: mm.append(o[3])
                else: x, d = critic_sample(r['img'], rng, augment=False); cc.append(0)
                Xc.append(x); yc.append(d); op.append(r.get('op', 0))
        Xk.append(cat_sample(r['img'], rng, False)); yk.append(CATS.index(r['categoria'])); ym.append(modo_idx(r))
    LAST_OPAQUE[seed] = torch.tensor(op, dtype=torch.bool); LAST_COND[seed] = torch.tensor(cc, dtype=torch.long)
    if mm: LAST_MAPA[seed] = torch.stack(mm)
    return torch.stack(Xc), (torch.tensor(np.stack(yc)) if CFG.get('multi') else torch.tensor(yc)), torch.stack(Xk), torch.tensor(yk), torch.tensor(ym)

def fonte_chave(r):
    return 'oga/' + r['url'].rstrip('/').split('/')[-1] if r.get('fonte') == 'oga' else (r.get('grupo', '').split('/')[0] + '/' + r['url'] if r.get('fonte') == 'contentdb' else r.get('fonte', ''))

def pesos_amostragem(rows, aa_min=0.0, fonte_pow=0.0):
    """v0.4: a regra de mistura do dono (animal + antropomórfico >= 25%) sai da seleção do dataset e vem para cá.
    Peso base 1/n_fonte^pow (fonte ou pacote: nenhum pacote grande domina os lotes) e depois reescala para que
    animal + antropomórfico somem pelo menos aa_min da probabilidade."""
    if not rows: return None
    import collections
    n = collections.Counter(fonte_chave(r) for r in rows)
    w = np.array([1.0 / n[fonte_chave(r)] ** fonte_pow for r in rows]); w /= w.sum()
    if aa_min > 0:
        aa = np.array([r['categoria'] in ('animal', 'antropomorfico') for r in rows])
        s = w[aa].sum()
        if 0 < s < aa_min: w[aa] *= aa_min / s; w[~aa] *= (1 - aa_min) / (1 - s)
    return w / w.sum()

CL = torch.channels_last

@torch.no_grad()
def logits_critico(net, X, cond, M=None, y=None, bs=1024):
    """Uma passada no conjunto do crítico: logits (N, K) na CPU e, se M (máscaras das primeiras len(M) amostras), as
    somas do mapa (perda BCE, interseção e união por defeito), sem guardar os mapas."""
    net.eval(); P = []; nm = len(M) if M is not None else 0; K = None
    acc = {'loss': 0.0, 'inter': None, 'uni': None}
    for i in range(0, len(X), bs):
        xb = X[i:i + bs].to(DEV, non_blocking=True).contiguous(memory_format=CL); cb = cond[i:i + bs].to(DEV)
        if i < nm:
            o, mp = net.critic_e_mapa(xb, cb); j = min(bs, nm - i); mp = mp[:j].float()
            t = M[i:i + j].to(DEV).float(); acc['loss'] += F.binary_cross_entropy_with_logits(mp, t, reduction='sum').item()
            q = mp > 0; tb = t > 0.5; tem = y[i:i + j].to(DEV).bool()[:, :, None, None]
            it, un = ((q & tb) & tem).sum((0, 2, 3)).float().cpu(), ((q | tb) & tem).sum((0, 2, 3)).float().cpu()
            acc['inter'] = it if acc['inter'] is None else acc['inter'] + it; acc['uni'] = un if acc['uni'] is None else acc['uni'] + un
        else: o = net(xb, 'critic', cb)
        P.append(o.float().cpu())
    mapa = None
    if nm:
        iou = (acc['inter'] / acc['uni'].clamp(min=1)).numpy()
        mapa = {'loss': acc['loss'] / M.numel(), 'miou': float(iou[acc['uni'].numpy() > 0].mean()), 'iou': iou.round(3).tolist()}
    return torch.cat(P), mapa

def metricas_multi(O, y):
    """Mesmas métricas de evaluate_multi, a partir dos logits já calculados."""
    loss = F.binary_cross_entropy_with_logits(O, y.float(), reduction='sum').item()
    P = torch.sigmoid(O); Y = y.bool(); Q = P >= 0.5
    tp = (Q & Y).sum(0).float(); fp = (Q & ~Y).sum(0).float(); fn = (~Q & Y).sum(0).float()
    f1 = (2 * tp / torch.clamp(2 * tp + fp + fn, min=1)).numpy()
    limpo_t = ~Y.any(1); limpo_p = ~Q.any(1)
    tpl = (limpo_p & limpo_t).sum().item(); f1l = 2 * tpl / max(1, limpo_p.sum().item() + limpo_t.sum().item())
    pres = (Y.sum(0) > 0).numpy()
    return {'loss': loss / max(1, Y.numel()), 'acc': float((Q == Y).all(1).float().mean()), 'macro_f1': float(f1[pres].mean()),
            'acc_limpo': float((limpo_p == limpo_t).float().mean()), 'f1_limpo': round(f1l, 3), 'f1': f1.round(3).tolist(),
            'suporte': Y.sum(0).tolist()}

@torch.no_grad()
def logits_categoria(net, X, bs=1024):
    """Uma passada 'both' no conjunto de categoria: logits de categoria e de modo (ou None)."""
    net.eval(); K, Mo = [], []
    for i in range(0, len(X), bs):
        ok, om = net(X[i:i + bs].to(DEV, non_blocking=True).contiguous(memory_format=CL), 'both')
        K.append(ok.float().cpu()); Mo.append(om.float().cpu() if om is not None else None)
    return torch.cat(K), (torch.cat(Mo) if Mo and Mo[0] is not None else None)

def metricas_classes(O, y, head):
    """Mesmas métricas de evaluate (cat ou modo) a partir dos logits; rótulo -1 fica de fora."""
    keep = y >= 0; O, y = O[keep], y[keep]
    if len(y) == 0: return None
    p = O.argmax(1); n = {'critic': len(C.DEFEITOS), 'cat': len(CATS), 'modo': len(MODOS)}[head]
    cm = np.zeros((n, n), int); np.add.at(cm, (y.numpy(), p.numpy()), 1)
    rec = cm.diagonal() / np.maximum(cm.sum(1), 1); prec = cm.diagonal() / np.maximum(cm.sum(0), 1)
    f1 = np.where(rec + prec > 0, 2 * rec * prec / np.maximum(rec + prec, 1e-9), 0)
    present = cm.sum(1) > 0
    return {'loss': F.cross_entropy(O, y, reduction='sum').item() / len(y), 'acc': float((p == y).float().mean()),
            'macro_f1': float(f1[present].mean()), 'cm': cm.tolist(), 'f1': f1.round(3).tolist()}

def evaluate_por_opacidade(net, X, y, opaque, cond=None):
    """Métricas do crítico separadas em transparente x opaco."""
    out = {}
    for nome, m in (('transparente', ~opaque), ('opaco', opaque)):
        if m.any(): out[nome] = evaluate(net, X[m], y[m], 'critic', cond=None if cond is None else cond[m]); out[nome]['n'] = int(m.sum())
    return out

def evaluate_multi(net, X, y, cond, bs=512):
    """Crítico multirrótulo: perda BCE, F1 por defeito (limiar 0,5), acerto exato e acerto de 'limpo' (nenhum defeito)."""
    net.eval(); P, loss = [], 0.0
    with torch.no_grad():
        for i in range(0, len(X), bs):
            o = net(X[i:i + bs].to(DEV), 'critic', cond[i:i + bs].to(DEV)).float()
            loss += F.binary_cross_entropy_with_logits(o, y[i:i + bs].to(DEV), reduction='sum').item()
            P.append(torch.sigmoid(o).cpu())
    P = torch.cat(P); Y = y.bool(); Q = P >= 0.5
    tp = (Q & Y).sum(0).float(); fp = (Q & ~Y).sum(0).float(); fn = (~Q & Y).sum(0).float()
    f1 = (2 * tp / torch.clamp(2 * tp + fp + fn, min=1)).numpy()
    limpo_t = ~Y.any(1); limpo_p = ~Q.any(1)
    tpl = (limpo_p & limpo_t).sum().item(); f1l = 2 * tpl / max(1, limpo_p.sum().item() + limpo_t.sum().item())
    pres = (Y.sum(0) > 0).numpy()
    return {'loss': loss / max(1, Y.numel()), 'acc': float((Q == Y).all(1).float().mean()), 'macro_f1': float(f1[pres].mean()),
            'acc_limpo': float((limpo_p == limpo_t).float().mean()), 'f1_limpo': round(f1l, 3), 'f1': f1.round(3).tolist(),
            'suporte': Y.sum(0).tolist()}

def evaluate_mapa(net, X, y, M, cond, bs=256):
    """v0.5: mapa de defeito. IoU por defeito (só amostras com o defeito, limiar 0,5) e média; perda BCE por pixel."""
    net.eval(); inter = torch.zeros(M.shape[1]); uni = torch.zeros(M.shape[1]); loss = 0.0
    with torch.no_grad():
        for i in range(0, len(M), bs):
            _, mp = net.critic_e_mapa(X[i:i + bs].to(DEV), cond[i:i + bs].to(DEV)); mp = mp.float()
            t = M[i:i + bs].to(DEV).float(); loss += F.binary_cross_entropy_with_logits(mp, t, reduction='sum').item()
            q = (mp > 0); tb = t > 0.5; tem = y[i:i + bs].to(DEV).bool()[:, :, None, None]
            inter += ((q & tb) & tem).sum((0, 2, 3)).float().cpu(); uni += ((q | tb) & tem).sum((0, 2, 3)).float().cpu()
    iou = (inter / uni.clamp(min=1)).numpy()
    return {'loss': loss / M.numel(), 'miou': float(iou[uni.numpy() > 0].mean()), 'iou': iou.round(3).tolist()}

def evaluate(net, X, y, head, bs=512, cond=None):
    """head: critic | cat | modo. Amostras com rótulo -1 (modo ausente) são ignoradas."""
    if head == 'critic' and y.dim() == 2:
        return evaluate_multi(net, X, y, cond if cond is not None else torch.zeros(len(X), dtype=torch.long), bs)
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
    versao = ('v0.6' if (a.mapa and 'estilizado' in MODOS) else
              'v0.5' if a.mapa else
              'v0.4' if a.defeitos == 'v4' else
              ('v0.3' if a.opaque_frac > 0 else 'v0.2'))
    return {'width': a.width, 'drop': a.drop, 'depth': a.depth, 'critic_input': a.critic_input, 'critic_canvas': a.critic_canvas,
            'opaque_frac': a.opaque_frac, 'versao': versao,
            'aa_min': a.aa_min, 'fonte_pow': a.fonte_pow, 'multirrotulo': bool(a.multi), 'mapa': bool(a.mapa),
            'condicoes': NIVEIS if a.multi else [], 'dependentes': {k: sorted(v) for k, v in DEPENDE.items()} if a.multi else {},
            'critic_patch': PATCH, 'cat_canvas': CANVAS, 'categorias': CATS, 'modos': MODOS if a.modo_weight > 0 else [],
            'defeitos': C.DEFEITOS, 'merge_cats': a.merge_cats, 'params': n_params}

def build_net(meta):
    if meta.get('defeitos'): set_defeitos(meta['defeitos'])
    nd = len(meta.get('defeitos') or C.DEFEITOS) - (1 if meta.get('multirrotulo') else 0)
    return Net(meta['width'], meta.get('drop', 0.3), len(meta['categorias']), meta.get('depth', 3), len(meta.get('modos') or []),
               nd, len(meta.get('condicoes') or []), nd if meta.get('mapa') else 0)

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
    ap.add_argument('--defeitos', choices=['v3', 'v4'], default='v3', help='v4: + doubles, degraus, alfa_parcial, rgb_float, preto_puro (regras da skill)')
    ap.add_argument('--aa-min', type=float, default=0.0, help='v0.4: fração mínima de animal+antropomórfico nos lotes (peso de amostragem)')
    ap.add_argument('--mapa', action='store_true', help='v0.5: cabeça de mapa de defeito por pixel (exige --multi)')
    ap.add_argument('--mapa-peso', type=float, default=1.0, help='peso da perda do mapa')
    ap.add_argument('--multi', action='store_true', help='v0.4: crítico multirrótulo (sigmoide) condicionado pelo nível de realismo')
    ap.add_argument('--fonte-pow', type=float, default=0.0, help='v0.4: peso de amostragem 1/n_fonte^pow (0 = uniforme; 0.5 = raiz)')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    CFG.update({'critic_input': a.critic_input, 'critic_canvas': a.critic_canvas, 'opaque_frac': a.opaque_frac, 'multi': bool(a.multi), 'mapa': bool(a.mapa)})
    set_defeitos(C.DEFEITOS_V4 if a.defeitos == 'v4' else C.DEFEITOS)
    torch.manual_seed(a.seed); rng = np.random.default_rng(a.seed)
    rows = load_meta(a.data); set_labels(labels_from(rows, a.merge_cats)); set_modos(modos_from(rows))
    use_modo = a.modo_weight > 0 and any(modo_idx(r) >= 0 for r in rows)
    if not use_modo: a.modo_weight = 0
    tr = [r for r in rows if r['split'] == 'treino']; va = [r for r in rows if r['split'] == 'validacao']; te = [r for r in rows if r['split'] == 'teste']
    if a.frac < 1.0:   # curva de aprendizado: subamostra por GRUPO
        gs = sorted({r['grupo'] for r in tr}); rng.shuffle(gs); keep = set(gs[:max(1, int(len(gs) * a.frac))])
        tr = [r for r in tr if r['grupo'] in keep]
    t_fs = time.time(); Vc, vyc, Vk, vyk, vym = fixed_set(va, 101, a.val_reps); vop = LAST_OPAQUE[101]; vcc = LAST_COND[101]
    if DEV.type == 'cuda': Vc, Vk = Vc.pin_memory(), Vk.pin_memory()     # cópia assíncrona para a GPU na avaliação
    ctr = critic_rows(tr); cop = [r for r in ctr if r['op']]
    print(json.dumps({'val_fixo_s': round(time.time() - t_fs), 'n_val_critico': len(vyc), 'val_opacas': int(vop.sum()),
                      'treino_critico': len(ctr), 'treino_critico_opacos': len(cop)})); sys.stdout.flush()
    cnt = np.bincount([CATS.index(r['categoria']) for r in tr], minlength=len(CATS)).astype(float)
    cw = torch.tensor((cnt.sum() / np.maximum(cnt, 1) / len(CATS)) ** 0.5, dtype=torch.float32).to(DEV)
    mcnt = np.bincount([modo_idx(r) for r in tr if modo_idx(r) >= 0], minlength=len(MODOS)).astype(float)
    mw = torch.tensor((mcnt.sum() / np.maximum(mcnt, 1) / len(MODOS)) ** 0.5, dtype=torch.float32).to(DEV) if use_modo else None
    pesos = (pesos_amostragem(tr, a.aa_min, a.fonte_pow), pesos_amostragem(ctr, 0, a.fonte_pow), pesos_amostragem(cop, 0, a.fonte_pow)) \
        if (a.aa_min > 0 or a.fonte_pow > 0) else (None, None, None)
    if pesos[0] is not None:
        aa = np.array([r['categoria'] in ('animal', 'antropomorfico') for r in tr])
        print(json.dumps({'amostragem_aa': round(float(pesos[0][aa].sum()), 4), 'aa_no_treino': round(float(aa.mean()), 4)}))
    # processos que geram os lotes (corrupções na CPU); sem PIXELY_WORKERS, todos os núcleos menos 4 (antes: 0 = serial)
    workers = int(os.environ.get('PIXELY_WORKERS', str(max(0, min(28, (os.cpu_count() or 4) - 4)))))
    print(json.dumps({'device': str(DEV), 'workers': workers, 'gpu': torch.cuda.get_device_name(0) if DEV.type == 'cuda' else None,
                      'categorias': CATS, 'modo': use_modo, 'n_treino': len(tr), 'n_val': len(va)}))
    net = Net(a.width, a.drop, len(CATS), a.depth, len(MODOS) if use_modo else 0, len(C.DEFEITOS) - (1 if a.multi else 0),
              len(NIVEIS) if a.multi else 0, (len(C.DEFEITOS) - 1) if a.mapa else 0).to(DEV).to(memory_format=CL)   # channels_last: ~1,5x no passo (bf16)
    nparams = sum(p.numel() for p in net.parameters())
    meta = meta_of(a, nparams)
    opt = torch.optim.AdamW(net.parameters(), lr=a.lr, weight_decay=a.wd)
    steps_ep = math.ceil(a.per_epoch / a.batch); total = steps_ep * a.epochs; warm = steps_ep
    sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / warm) * 0.5 * (1 + math.cos(math.pi * min(s, total) / total)))
    hist = []; best = {'critic': (1e9, 0), 'cat': (1e9, 0)}; bad = {'critic': 0, 'cat': 0}
    t0 = time.time()
    for ep in range(1, a.epochs + 1):
        net.train(); tl_c = tl_k = n_c = n_k = 0; corr_c = corr_k = 0; t_ep = time.time(); t_espera = 0.0; t_lote = time.time()
        loader = torch.utils.data.DataLoader(TrainStream(tr, steps_ep, a.seed * 100 + ep, a.batch, dict(CFG), CATS, ctr, cop, *pesos, modos=MODOS), batch_size=None,
                                             num_workers=workers, persistent_workers=False, prefetch_factor=4 if workers else None, pin_memory=DEV.type == 'cuda')
        for lote in loader:
            t_espera += time.time() - t_lote
            xc, yc, cc, xk, yk, ym = lote[:6]
            xc, yc, cc, xk, yk, ym = (xc.to(DEV, non_blocking=True).contiguous(memory_format=CL), yc.to(DEV, non_blocking=True), cc.to(DEV, non_blocking=True),
                                      xk.to(DEV, non_blocking=True).contiguous(memory_format=CL), yk.to(DEV, non_blocking=True), ym.to(DEV, non_blocking=True))
            with torch.autocast(device_type=DEV.type, dtype=torch.bfloat16, enabled=DEV.type == 'cuda'):
                if a.mapa:
                    oc, omp = net.critic_e_mapa(xc, cc); mt = lote[6].to(DEV, non_blocking=True).float()
                    # BCE por pixel somada nos canais (mesma escala da perda do crítico), média nos pixels e no lote
                    lm = F.binary_cross_entropy_with_logits(omp.float(), mt, reduction='none').sum(1).mean()
                else: oc = net(xc, 'critic', cc)
                ok, om = net(xk, 'both')
                # multirrótulo: BCE SOMADA nas classes (média no lote): com a média nas 12 classes a perda do crítico ficava
                # ~4x menor que a de categoria e o backbone compartilhado aprendia só categoria (v0.4, 1ª tentativa)
                lc = (F.binary_cross_entropy_with_logits(oc.float(), yc * 0.95 + 0.025, reduction='none').sum(1).mean() if a.multi
                      else F.cross_entropy(oc.float(), yc, label_smoothing=0.05)); lk = F.cross_entropy(ok.float(), yk, weight=cw, label_smoothing=a.cat_smooth)
                loss = lc + lk + (a.mapa_peso * lm if a.mapa else 0)
                if use_modo and (ym >= 0).any():
                    loss = loss + a.modo_weight * F.cross_entropy(om.float(), ym, weight=mw, ignore_index=-1, label_smoothing=0.1)
            opt.zero_grad(); loss.backward(); nn.utils.clip_grad_norm_(net.parameters(), 2.0)
            opt.step(); sched.step()
            # somas na GPU (sem .item() por passo: cada um sincronizava e travava a fila da GPU); viram float no fim da época
            tl_c += lc.detach() * len(yc); tl_k += lk.detach() * len(yk); n_c += len(yc); n_k += len(yk)
            corr_c += (((oc > 0) == (yc > 0.5)).all(1) if a.multi else (oc.argmax(1) == yc)).sum(); corr_k += (ok.argmax(1) == yk).sum()
            t_lote = time.time()
        tl_c, tl_k, corr_c, corr_k = float(tl_c), float(tl_k), int(corr_c), int(corr_k)
        t_treino = time.time() - t_ep; t_av = time.time()
        # avaliação numa passada por conjunto (antes: 3 passadas no crítico e 2 na categoria por época)
        eo = None
        if a.multi:
            Oc, emap = logits_critico(net, Vc, vcc, LAST_MAPA[101] if a.mapa else None, vyc)
            ec = metricas_multi(Oc, vyc)
            if vop.any() and (~vop).any(): eo = {n: metricas_multi(Oc[m], vyc[m]) for n, m in (('transparente', ~vop), ('opaco', vop))}
        else:
            ec = evaluate(net, Vc, vyc, 'critic', cond=vcc); emap = None
            if vop.any() and (~vop).any(): eo = evaluate_por_opacidade(net, Vc, vyc, vop, vcc)
        Ok, Om = logits_categoria(net, Vk); ek = metricas_classes(Ok, vyk, 'cat')
        em = metricas_classes(Om, vym, 'modo') if use_modo else None
        h = {'ep': ep, 'train_loss_critic': tl_c / n_c, 'train_acc_critic': corr_c / n_c, 'train_loss_cat': tl_k / n_k, 'train_acc_cat': corr_k / n_k,
             'val_loss_critic': ec['loss'], 'val_acc_critic': ec['acc'], 'val_f1_critic': ec['macro_f1'],
             'val_loss_cat': ek['loss'], 'val_acc_cat': ek['acc'], 'val_f1_cat': ek['macro_f1'], 'lr': sched.get_last_lr()[0], 't': round(time.time() - t0)}
        if em: h.update({'val_acc_modo': em['acc'], 'val_f1_modo': em['macro_f1']})
        if emap: h.update({'val_loss_mapa': emap['loss'], 'val_miou_mapa': emap['miou']})
        if eo:
            h.update({'val_acc_critic_transp': eo['transparente']['acc'], 'val_acc_critic_opaco': eo['opaco']['acc']})
        h.update({'t_treino': round(t_treino, 1), 't_espera_lotes': round(t_espera, 1), 't_aval': round(time.time() - t_av, 1)})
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
    Tc, tyc, Tk, tyk, tym = fixed_set(sub, 202); tcc = LAST_COND[202]
    nets = {}
    for head in ('critic', 'cat'):
        _, sd = load_checkpoint(os.path.join(a.out, f'best_{head}.pt')); n = build_net(meta).to(DEV); n.load_state_dict(sd); nets[head] = n
    res['val_critic'] = evaluate(nets['critic'], Vc, vyc, 'critic', cond=vcc); res['train_critic'] = evaluate(nets['critic'], Tc, tyc, 'critic', cond=tcc)
    res['val_critic_por_opacidade'] = evaluate_por_opacidade(nets['critic'], Vc, vyc, vop, vcc)
    if a.mapa:
        nm = len(LAST_MAPA[101]); res['val_mapa'] = evaluate_mapa(nets['critic'], Vc[:nm], vyc[:nm], LAST_MAPA[101], vcc[:nm])
    res['val_cat'] = evaluate(nets['cat'], Vk, vyk, 'cat'); res['train_cat'] = evaluate(nets['cat'], Tk, tyk, 'cat')
    if use_modo: res['val_modo'] = evaluate(nets['cat'], Vk, vym, 'modo'); res['train_modo'] = evaluate(nets['cat'], Tk, tym, 'modo')
    res['baseline_majoritaria'] = {'critic_acc': (float((~vyc.bool().any(1)).float().mean()) if vyc.dim() == 2 else float((vyc == torch.mode(vyc).values).float().mean())),
                                   'cat_acc': float((vyk == torch.mode(torch.tensor([CATS.index(r['categoria']) for r in tr])).values).float().mean())}
    if use_modo:
        vm = vym[vym >= 0]; res['baseline_majoritaria']['modo_acc'] = float((vm == int(np.argmax(mcnt))).float().mean())
    if a.final_test:
        Ec, eyc, Ek, eyk, eym = fixed_set(te, 303)
        res['test_critic'] = evaluate(nets['critic'], Ec, eyc, 'critic', cond=LAST_COND[303]); res['test_cat'] = evaluate(nets['cat'], Ek, eyk, 'cat')
        res['test_critic_por_opacidade'] = evaluate_por_opacidade(nets['critic'], Ec, eyc, LAST_OPAQUE[303], LAST_COND[303])
        if use_modo: res['test_modo'] = evaluate(nets['cat'], Ek, eym, 'modo')
    json.dump(res, open(os.path.join(a.out, 'result.json'), 'w'), indent=1)
    sd = {h: {k: v.detach().cpu().float().numpy().round(6).tolist() for k, v in nets[h].state_dict().items() if v.dtype.is_floating_point} for h in nets}
    json.dump({'arquitetura': meta, 'state_dict_critic': sd['critic'], 'state_dict_cat': sd['cat']}, open(os.path.join(a.out, 'pixely_weights.json'), 'w'))
    short = {k: (v if not isinstance(v, dict) else {kk: vv for kk, vv in v.items() if kk in ('acc', 'macro_f1', 'loss', 'critic_acc', 'cat_acc', 'modo_acc')})
             for k, v in res.items() if k != 'args'}
    print(json.dumps(short, ensure_ascii=False))

if __name__ == '__main__':
    main()
