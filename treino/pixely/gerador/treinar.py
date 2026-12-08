"""Treino e avaliação do gerador condicionado (troca de direção e próximo quadro) nos pares do LPC.

Uso (de treino/): python -m pixely.gerador.treinar --dados runs_gerador/dados/lpc_pares.npz --saida runs_gerador/g01 \
                     [--passos 40000 --lote 128 --d 256 --camadas 8]
Várias GPUs: torchrun --standalone --nproc_per_node=N -m pixely.gerador.treinar <mesmos argumentos> (--lote é o global).
Avaliação no fim (validação; `--teste` para o teste, uma vez): para cada par, gera com 32 passos, encaixa na paleta da
origem e mede IoU do alfa, acerto exato de cor por pixel na união das silhuetas e acerto de cor na interseção. Linhas de
base: copiar a origem; espelhar (só esquerda <-> direita).
"""
import os, sys, json, time, argparse, copy, colorsys
import numpy as np
import torch
from pixely.comum.imagem import unicas_rgb
from pixely.gerador import modelo as M
from pixely.gerador import modelo_paleta as MP
torch.set_num_threads(int(os.environ.get('PIXELY_THREADS', '1')))

# Várias GPUs: `torchrun --nproc_per_node=N -m pixely.gerador.treinar ...` (DDP). Cada processo fica com uma GPU
# (LOCAL_RANK), sorteia o próprio lote de --lote/N pares e o gradiente é a média entre GPUs (= o lote global de 1 GPU).
# Sem torchrun, RANK/WORLD_SIZE não existem e o treino é o de sempre.
RANK, MUNDO, LOCAL = int(os.environ.get('RANK', 0)), int(os.environ.get('WORLD_SIZE', 1)), int(os.environ.get('LOCAL_RANK', 0))
_GPU = torch.cuda.is_available() and os.environ.get('PIXELY_CPU') != '1'
DEV = torch.device(('cuda' if MUNDO == 1 else f'cuda:{LOCAL}') if _GPU else 'cpu')
TROCA_LR = {0: 0, 1: 3, 2: 2, 3: 1, 4: 7, 5: 6, 6: 5, 7: 4}   # espelhar troca esquerda <-> direita e diagonais L <-> O

def matiz(a, dh, cache):
    """Rotação de matiz pela tabela de cores (mesma dh -> mesma troca de cor em origem e alvo)."""
    if dh == 0: return a
    m = a[..., 3] > 0
    if not m.any(): return a
    b = a.copy(); cols, inv = unicas_rgb(a[m][:, :3], return_inverse=True); novas = []
    for c in cols:
        k = (tuple(c), dh)
        if k not in cache:
            h, l, s = colorsys.rgb_to_hls(*(c / 255.0)); cache[k] = (np.array(colorsys.hls_to_rgb((h + dh) % 1, l, s)) * 255).round().astype(np.uint8)
        novas.append(cache[k])
    v = b[m]; v[:, :3] = np.array(novas)[inv.ravel()]; b[m] = v
    return b

def sortear(fol, nq, idx, rng, p_prox=0.3):
    """Um par: (origem, alvo, dir_origem, dir_alvo, tarefa)."""
    i = int(idx[rng.integers(len(idx))]); n = int(nq[i])
    if rng.random() < p_prox:
        d = int(rng.integers(4)); q = int(rng.integers(n - 1)); return fol[i, d, q], fol[i, d, q + 1], d, d, 1
    d, e = rng.choice(4, 2, replace=False); q = int(rng.integers(n))
    return fol[i, d, q], fol[i, e, q], int(d), int(e), 0

class Fluxo(torch.utils.data.IterableDataset):
    def __init__(self, fol, nq, idx, passos, lote, semente):
        self.fol, self.nq, self.idx, self.passos, self.lote, self.semente = fol, nq, idx, passos, lote, semente
    def __iter__(self):
        info = torch.utils.data.get_worker_info(); wid, nw = (info.id, info.num_workers) if info else (0, 1)
        rng = np.random.default_rng(self.semente * 1000 + wid); cache = {}
        for _ in range(wid, self.passos, nw):
            S, T, DS, DT, TA = [], [], [], [], []
            for _ in range(self.lote):
                s, t, ds, dt, ta = sortear(self.fol, self.nq, self.idx, rng)
                if rng.random() < 0.5: s, t, ds, dt = s[:, ::-1], t[:, ::-1], TROCA_LR[ds], TROCA_LR[dt]
                dh = float(rng.choice([0, 0, rng.uniform(-0.5, 0.5)])); s, t = matiz(s, dh, cache), matiz(t, dh, cache)
                S.append(M.para_tensor(s)); T.append(M.para_tensor(t)); DS.append(ds); DT.append(dt); TA.append(ta)
            yield torch.stack(T), torch.stack(S), torch.tensor(DS), torch.tensor(DT), torch.tensor(TA)

class FluxoGPU:
    """Pares sorteados direto na GPU (folhas inteiras em memória de vídeo): a CPU só roda o laço de treino.
    Aumentações: espelho horizontal (troca esquerda <-> direita) e permutação dos canais RGB (mesma em origem e alvo:
    preserva a correspondência de paleta)."""
    PERMS = torch.tensor([[0, 1, 2], [0, 2, 1], [1, 0, 2], [1, 2, 0], [2, 0, 1], [2, 1, 0]])
    def __init__(self, fol, nq, idx, lote, semente, p_prox=0.3):
        self.fol = torch.from_numpy(fol[idx]).to(DEV)                    # (N, 4, F, 64, 64, 4) uint8
        self.nq = torch.from_numpy(nq[idx].astype(np.int64)).to(DEV); self.lote, self.p_prox = lote, p_prox
        self.g = torch.Generator(device=DEV).manual_seed(semente); self.troca = torch.tensor([0, 3, 2, 1], device=DEV)
    def _t(self, a):   # (B, 64, 64, 4) uint8 -> (B, 4, 64, 64) em [-1, 1], RGB pré-multiplicado
        x = a.float() / 255.0; al = x[..., 3:]
        return torch.cat([(x[..., :3] * 2 - 1) * al, al * 2 - 1], -1).permute(0, 3, 1, 2).contiguous()
    def lote_(self):
        B, g = self.lote, self.g
        i = torch.randint(len(self.fol), (B,), device=DEV, generator=g); n = self.nq[i]
        prox = torch.rand(B, device=DEV, generator=g) < self.p_prox
        d = torch.randint(4, (B,), device=DEV, generator=g)
        e = (d + torch.randint(1, 4, (B,), device=DEV, generator=g)) % 4      # direção diferente de d
        e = torch.where(prox, d, e)
        q = (torch.rand(B, device=DEV, generator=g) * torch.where(prox, n - 1, n)).long()
        qa = torch.where(prox, q + 1, q)
        src, tgt = self.fol[i, d, q], self.fol[i, e, qa]
        esp = torch.rand(B, device=DEV, generator=g) < 0.5
        src = torch.where(esp[:, None, None, None], src.flip(2), src); tgt = torch.where(esp[:, None, None, None], tgt.flip(2), tgt)
        d = torch.where(esp, self.troca[d], d); e = torch.where(esp, self.troca[e], e)
        perm = self.PERMS.to(DEV)[torch.randint(6, (B,), device=DEV, generator=g)]
        idxc = torch.cat([perm, torch.full((B, 1), 3, device=DEV)], 1)[:, None, None, :].expand(-1, 64, 64, -1)
        src, tgt = src.gather(3, idxc), tgt.gather(3, idxc)
        return self._t(tgt), self._t(src), d, e, prox.long()

# ------------------------------------------------------------------ g06d: aumentos contra a decoreba (--aum)
def _hsv(x):
    mx, am = x.max(-1); mn = x.min(-1)[0]; d = mx - mn; r, g, b = x.unbind(-1); dd = d.clamp(min=1e-6)
    h = torch.where(am == 0, ((g - b) / dd) % 6, torch.where(am == 1, (b - r) / dd + 2, (r - g) / dd + 4)) / 6
    h = torch.where(d > 0, h, torch.zeros_like(h)); s = torch.where(mx > 0, d / mx.clamp(min=1e-6), torch.zeros_like(mx))
    return h, s, mx

def _rgb(h, s, v):
    k = lambda n: (n + h * 6) % 6
    f = lambda n: v - v * s * torch.clamp(torch.minimum(k(n), 4 - k(n)), 0, 1)
    return torch.stack([f(5), f(3), f(1)], -1)

def matiz_gpu(a, dh):
    """Rotação de matiz por amostra em RGBA uint8 (B, H, W, 4); dh (B,) em voltas. A mesma dh em origem e alvo dá a
    mesma troca de cor nos dois (a correspondência de paleta se mantém; cores que colidem no arredondamento colidem
    igual nos dois)."""
    x = a[..., :3].float() / 255.0; h, s, v = _hsv(x)
    y = (_rgb((h + dh[:, None, None]) % 1, s, v) * 255).round().clamp(0, 255).to(torch.uint8)
    return torch.cat([torch.where(a[..., 3:] > 0, y, torch.zeros_like(y)), a[..., 3:]], -1)

def matiz_oklab_gpu(a, ang):
    """Rotação de matiz em OKLab (preserva luminância perceptual L, sem distorcer rampas de sombra/luz) em RGBA uint8
    (B, H, W, 4); `ang` (B,) em radianos. Amostras com ang == 0 saem bit a bit iguais."""
    if not (ang != 0).any(): return a
    x = a[..., :3].float() / 255.0
    lin = torch.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055).clamp(min=0.0) ** 2.4)
    r, g, b = lin.unbind(-1)
    l = (0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b).clamp(min=0.0) ** (1.0 / 3.0)
    m = (0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b).clamp(min=0.0) ** (1.0 / 3.0)
    s = (0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b).clamp(min=0.0) ** (1.0 / 3.0)
    L = 0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s
    aa = 1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s
    bb = 0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s
    ca, sa = torch.cos(ang)[:, None, None], torch.sin(ang)[:, None, None]
    a2, b2 = aa * ca - bb * sa, aa * sa + bb * ca
    l2 = (L + 0.3963377774 * a2 + 0.2158037573 * b2) ** 3
    m2 = (L - 0.1055613458 * a2 - 0.0638541728 * b2) ** 3
    s2 = (L - 0.0894841775 * a2 - 1.2914855480 * b2) ** 3
    ro = 4.0767416621 * l2 - 3.3077115913 * m2 + 0.2309699292 * s2
    go = -1.2684380046 * l2 + 2.6097574011 * m2 - 0.3413193965 * s2
    bo = -0.0041960863 * l2 - 0.7034186147 * m2 + 1.7076147010 * s2
    rgb_lin = torch.stack([ro, go, bo], -1).clamp(0.0, 1.0)
    srgb = torch.where(rgb_lin <= 0.0031308, 12.92 * rgb_lin, 1.055 * (rgb_lin.clamp(min=1e-12) ** (1.0 / 2.4)) - 0.055)
    y = (srgb * 255.0).round().clamp(0, 255).to(torch.uint8)
    y = torch.where(a[..., 3:] > 0, y, torch.zeros_like(y))
    ativ = (ang != 0)[:, None, None, None]
    return torch.where(ativ, torch.cat([y, a[..., 3:]], -1), a)

def transladar(src, tgt, g, maxd=4):
    """Translação conjunta (mesmo dy, dx em origem e alvo), sem cortar pixel opaco: o deslocamento fica dentro da folga
    da caixa que envolve as duas silhuetas."""
    B, H, W, _ = src.shape; dev = src.device
    op = (src[..., 3] > 0) | (tgt[..., 3] > 0); lin, col = op.any(2), op.any(1)
    ar = torch.arange(H, device=dev)
    def folga(m):
        tem = m.any(1); lo = torch.where(m, ar, H).min(1)[0]; hi = torch.where(m, ar, -1).max(1)[0]
        return torch.where(tem, (-lo).clamp(min=-maxd), 0), torch.where(tem, (H - 1 - hi).clamp(max=maxd), 0)
    (ylo, yhi), (xlo, xhi) = folga(lin), folga(col)
    u = torch.rand(B, 2, device=dev, generator=g)
    dy = torch.minimum(ylo + (u[:, 0] * (yhi - ylo + 1)).floor().long(), yhi)
    dx = torch.minimum(xlo + (u[:, 1] * (xhi - xlo + 1)).floor().long(), xhi)
    ys = ar[None] - dy[:, None]; xs = ar[None] - dx[:, None]
    ok = ((ys >= 0) & (ys < H))[:, :, None] & ((xs >= 0) & (xs < W))[:, None, :]
    bi = torch.arange(B, device=dev)[:, None, None]
    def mover(a):
        b = a[bi, ys.clamp(0, H - 1)[:, :, None], xs.clamp(0, W - 1)[:, None, :]]
        return torch.where(ok[..., None], b, torch.zeros_like(b))
    return mover(src), mover(tgt)

# ------------------------------------------------------------------ g02/g09: vários conjuntos (denso 64 ou esparso 128/8-dir)
class Acervo:
    """Armazenamento esparso de sprites: `quadros` (M, L, L, 4) uint8 + `mapa` (N, D, F) int32 (-1 = ausente)."""
    def __init__(self, quadros, mapa):
        self.quadros = quadros
        self.mapa = mapa
        self.lado = int(quadros.shape[1])
        self.n_dirs = int(mapa.shape[1])
        self._zero = np.zeros((self.lado, self.lado, 4), np.uint8)
    def __len__(self): return len(self.mapa)
    def quadro(self, i, d, q):
        idx = int(self.mapa[i, d, q])
        return self.quadros[idx] if idx >= 0 else self._zero
    def vistas(self, i, q, e=None):
        out = np.zeros((self.n_dirs, self.lado, self.lado, 4), np.uint8)
        for d in range(self.n_dirs):
            if e is not None and d == e: continue
            idx = int(self.mapa[i, d, q])
            if idx >= 0: out[d] = self.quadros[idx]
        return out

def _encaixar_lote(q, lado):
    """Encaixa quadros (M, H, W, 4) em (M, lado, lado, 4) ancorados na base e centralizados na horizontal."""
    H, W = q.shape[1], q.shape[2]
    if H == lado and W == lado: return q
    assert H <= lado and W <= lado, f'quadro {H}x{W} maior que --lado {lado}'
    out = np.zeros((len(q), lado, lado, 4), np.uint8)
    y0, x0 = lado - H, (lado - W) // 2
    out[:, y0:y0 + H, x0:x0 + W] = q
    return out

def carregar(caminhos, lado=64, n_dirs=4):
    """Concatena conjuntos (LPC, v5, v6s, v7 64 ou 128, densos ou esparsos) num `Acervo` unificado."""
    quadros_l, mapas_l, disps, splits, orig, hms, grs = [], [], [], [], [], [], []
    off = 0
    for k, c in enumerate(caminhos):
        d = np.load(c)
        if 'quadros' in d:
            qk = _encaixar_lote(d['quadros'], lado)
            mk = d['mapa'].astype(np.int32)
            disp = d['disp'] if 'disp' in d else (mk >= 0)
            N, D, F = mk.shape
        else:
            f = d['folhas']; N, D, F = f.shape[:3]
            if 'disp' in d: disp = d['disp']
            else: disp = np.arange(F)[None, None, :] < d['nq'][:, None, None].astype(int); disp = np.repeat(disp, D, 1)
            ii, dd, qq = np.nonzero(disp)
            qk = _encaixar_lote(f[ii, dd, qq], lado)
            mk = np.full((N, D, F), -1, np.int32)
            mk[ii, dd, qq] = np.arange(len(qk), dtype=np.int32)
        if D < n_dirs:
            mk_pad = np.full((N, n_dirs, F), -1, np.int32); mk_pad[:, :D] = mk; mk = mk_pad
            dp_pad = np.zeros((N, n_dirs, F), bool); dp_pad[:, :D] = disp; disp = dp_pad
        elif D > n_dirs:
            mk = mk[:, :n_dirs]; disp = disp[:, :n_dirs]
        mk_off = np.where(mk >= 0, mk + off, -1).astype(np.int32)
        off += len(qk)
        quadros_l.append(qk); mapas_l.append(mk_off); disps.append(disp)
        hms.append(d['hmax'] if 'hmax' in d else np.zeros(N, np.int16))
        grs.append(np.array([f'{k}:{g}' for g in d['grupo']]) if 'grupo' in d else np.array([f'{k}:#{i}' for i in range(N)]))
        splits.append(d['split']); orig.append(np.full(N, k))
    carregar.grupos = np.concatenate(grs)      # personagem de origem de cada folha (para --por-grupo)
    acervo = Acervo(np.concatenate(quadros_l, 0), np.concatenate(mapas_l, 0))
    return acervo, np.concatenate(disps), np.concatenate(splits), np.concatenate(orig), np.concatenate(hms)

def tuplas(disp, idx):
    """Pares válidos: direção (i, q, d, e) com d != e nas duas direções disponíveis no quadro q; próximo quadro (i, d, q)."""
    dr, px = [], []
    for i in idx:
        for q in range(disp.shape[2]):
            ds = np.nonzero(disp[i, :, q])[0]
            dr += [(i, q, d, e) for d in ds for e in ds if d != e]
            if q + 1 < disp.shape[2]: px += [(i, d, q) for d in np.nonzero(disp[i, :, q] & disp[i, :, q + 1])[0]]
    return np.array(dr, np.int64).reshape(-1, 4), np.array(px, np.int64).reshape(-1, 3)

def tuplas_kf(disp, idx):
    """Triplas válidas de interpolação entre keyframes: (i, d, q0, qm, q1) com q0 < qm < q1 disponíveis na mesma direção."""
    kf = []
    for i in idx:
        for d in range(disp.shape[1]):
            qs = np.nonzero(disp[i, d])[0]
            if len(qs) < 3: continue
            for a_i in range(len(qs) - 2):
                for c_i in range(a_i + 2, len(qs)):
                    for b_i in range(a_i + 1, c_i):
                        kf.append((i, d, int(qs[a_i]), int(qs[b_i]), int(qs[c_i])))
    return np.array(kf, np.int64).reshape(-1, 5)

class FluxoGPU2(FluxoGPU):
    """Sorteia pares válidos de um `Acervo` (64, 96 ou 128, 4 ou 8 direções, opcionalmente com triplas de keyframes);
    mantém quadros na GPU se couberem (< 2 GB) ou em RAM de CPU transferindo só o lote (overhead < 0,5 ms/passo)."""
    def __init__(self, acervo, disp, orig, idx, lote, semente, p_prox=0.3, p_extra=0.5, pesos_conj=None, grupos=None, por_grupo=(), keyframes=False, p_kf=0.25):
        self.acervo = acervo; self.lado = acervo.lado; self.n_dirs = acervo.n_dirs
        self.em_gpu = (DEV.type == 'cuda') and (acervo.quadros.nbytes < 2 * 1024 ** 3)
        if self.em_gpu:
            self.quadros_g = torch.from_numpy(acervo.quadros).to(DEV)
            self.mapa_g = torch.from_numpy(acervo.mapa.astype(np.int64)).to(DEV)
        self.lote, self.p_prox, self.keyframes, self.p_kf = lote, p_prox, keyframes, p_kf
        self.disp = torch.from_numpy(disp).to(DEV)
        self.g = torch.Generator(device=DEV).manual_seed(semente)
        self.troca = torch.tensor([0, 3, 2, 1, 7, 6, 5, 4][:self.n_dirs], device=DEV)
        dr, px = tuplas(disp, idx)
        def pesos(i):
            if not len(i): return torch.zeros(0, dtype=torch.float, device=DEV)
            if pesos_conj is not None:
                # g05: fração fixa por conjunto (ex.: sintético <= 30%); nos conjuntos de `por_grupo`, cada personagem
                # de origem pesa igual (um pack grande não domina o conjunto)
                w = np.zeros(len(i))
                for k, pk in enumerate(pesos_conj):
                    m = orig[i] == k
                    if not m.any() or pk <= 0: continue
                    if k in por_grupo and grupos is not None:
                        g = grupos[i[m]]; _, inv, cnt = np.unique(g, return_inverse=True, return_counts=True); wk = 1.0 / cnt[inv]
                    else: wk = np.ones(m.sum())
                    w[m] = pk * wk / wk.sum()
                return torch.tensor(w, dtype=torch.float, device=DEV)
            extra = orig[i] > 0; n_ex = max(1, extra.sum()); n_lp = max(1, (~extra).sum())
            return torch.tensor(np.where(extra, p_extra / n_ex, (1 - p_extra) / n_lp) if extra.any() else np.ones(len(i)), dtype=torch.float, device=DEV)
        self.dr, self.px = torch.from_numpy(dr).to(DEV), torch.from_numpy(px).to(DEV)
        self.wdr, self.wpx = pesos(dr[:, 0]), pesos(px[:, 0])
        if keyframes:
            kf = tuplas_kf(disp, idx)
            self.kf = torch.from_numpy(kf).to(DEV)
            self.wkf = pesos(kf[:, 0])
        else:
            self.kf = torch.zeros((0, 5), dtype=torch.long, device=DEV)
            self.wkf = torch.zeros(0, dtype=torch.float, device=DEV)
    def _pegar(self, i, d, q):
        if self.em_gpu:
            return self.quadros_g[self.mapa_g[i, d, q]]
        idx = self.acervo.mapa[i.cpu().numpy(), d.cpu().numpy(), q.cpu().numpy()]
        return torch.from_numpy(self.acervo.quadros[idx]).to(DEV, non_blocking=True)
    def lote_(self):
        B, g, L = self.lote, self.g, self.lado
        if not hasattr(self, 'tem_px'):
            self.tem_px = bool(len(self.wpx)) and float(self.wpx.sum()) > 0
            self.tem_kf = self.keyframes and bool(len(self.wkf)) and float(self.wkf.sum()) > 0
        u = torch.rand(B, device=DEV, generator=g)
        pkf = self.p_kf if self.tem_kf else 0.0
        ppx = self.p_prox if self.tem_px else 0.0
        n_kf = int((u < pkf).sum())
        n_px = int(((u >= pkf) & (u < pkf + ppx)).sum())
        n_dr = B - n_kf - n_px
        sel = lambda w, n: torch.multinomial(w, n, replacement=True, generator=g) if n else torch.zeros(0, dtype=torch.long, device=DEV)
        a = self.dr[sel(self.wdr, n_dr)]; b = self.px[sel(self.wpx, n_px)]
        if self.keyframes:
            c = self.kf[sel(self.wkf, n_kf)]
            rev = torch.rand(n_kf, device=DEV, generator=g) < 0.5
            q0_c = torch.where(rev, c[:, 4], c[:, 2])
            q1_c = torch.where(rev, c[:, 2], c[:, 4])
            qm_c = c[:, 3]
            pos_raw = (c[:, 3] - c[:, 2]).float() / (c[:, 4] - c[:, 2]).float().clamp(min=1.0)
            pos_c = torch.where(rev, 1.0 - pos_raw, pos_raw)
            i = torch.cat([a[:, 0], b[:, 0], c[:, 0]])
            q = torch.cat([a[:, 1], b[:, 2], q0_c])
            qa = torch.cat([a[:, 1], b[:, 2] + 1, qm_c])
            d = torch.cat([a[:, 2], b[:, 1], c[:, 1]])
            e = torch.cat([a[:, 3], b[:, 1], c[:, 1]])
            ta = torch.cat([torch.zeros(n_dr, dtype=torch.long, device=DEV),
                            torch.ones(n_px, dtype=torch.long, device=DEV),
                            torch.full((n_kf,), 2, dtype=torch.long, device=DEV)])
            src, tgt = self._pegar(i, d, q), self._pegar(i, e, qa)
            src2 = torch.zeros((B, L, L, 4), dtype=torch.uint8, device=DEV)
            if n_kf:
                src2[n_dr + n_px:] = self._pegar(c[:, 0], c[:, 1], q1_c)
            pos_kf = torch.cat([torch.zeros(n_dr + n_px, dtype=torch.float, device=DEV), pos_c])
            prox = ta > 0
        else:
            i = torch.cat([a[:, 0], b[:, 0]]); q = torch.cat([a[:, 1], b[:, 2]]); qa = torch.cat([a[:, 1], b[:, 2] + 1])
            d = torch.cat([a[:, 2], b[:, 1]]); e = torch.cat([a[:, 3], b[:, 1]])
            prox = torch.cat([torch.zeros(n_dr, dtype=torch.bool, device=DEV), torch.ones(n_px, dtype=torch.bool, device=DEV)])
            ta = prox.long()
            src, tgt = self._pegar(i, d, q), self._pegar(i, e, qa)
            src2 = pos_kf = None
        vis = None
        if getattr(self, 'vistas', False):
            # g06g: as 4 direções do quadro q da origem; somem a pedida (na troca de direção) e as ausentes
            ic, qc = i.cpu().numpy(), q.cpu().numpy()
            vs = np.stack([self.acervo.vistas(int(ic[j]), int(qc[j]))[:4] for j in range(B)])
            vis = torch.from_numpy(vs).to(DEV, non_blocking=True)
            ok = self.disp[i, :4, q] & ~((torch.arange(4, device=DEV)[None] == e[:, None]) & ~prox[:, None])
            vis = torch.where(ok[:, :, None, None, None], vis, torch.zeros_like(vis))
        esp = torch.rand(B, device=DEV, generator=g) < 0.5
        src = torch.where(esp[:, None, None, None], src.flip(2), src); tgt = torch.where(esp[:, None, None, None], tgt.flip(2), tgt)
        if src2 is not None: src2 = torch.where(esp[:, None, None, None], src2.flip(2), src2)
        if vis is not None: vis = torch.where(esp[:, None, None, None, None], vis.flip(3)[:, self.troca[:4]], vis)
        d = torch.where(esp, self.troca[d], d); e = torch.where(esp, self.troca[e], e)
        perm = self.PERMS.to(DEV)[torch.randint(6, (B,), device=DEV, generator=g)]
        idxc = torch.cat([perm, torch.full((B, 1), 3, device=DEV)], 1)[:, None, None, :].expand(-1, L, L, -1)
        tgt, src = tgt.gather(3, idxc), src.gather(3, idxc)
        if src2 is not None: src2 = src2.gather(3, idxc)
        if vis is not None: vis = vis.gather(4, idxc[:, None].expand(-1, 4, -1, -1, -1)); self.vis_u8 = vis
        if getattr(self, 'aum', False):
            # g06d: rotação de matiz em metade das amostras e translação conjunta de até 4 px
            rod = torch.rand(B, device=DEV, generator=g) < 0.5
            dh = torch.where(rod, torch.rand(B, device=DEV, generator=g), torch.zeros(B, device=DEV))
            src, tgt = matiz_gpu(src, dh), matiz_gpu(tgt, dh)
            if src2 is not None: src2 = matiz_gpu(src2, dh)
            src, tgt = transladar(src, tgt, g)
        elif getattr(self, 'aum_cor', False):
            # g08: rotação de matiz em OKLab (preserva luminância L, sem translação que quebra o pivô dos pés)
            rod = torch.rand(B, device=DEV, generator=g) < 0.5
            ang = torch.where(rod, torch.rand(B, device=DEV, generator=g) * (2.0 * np.pi), torch.zeros(B, device=DEV))
            src, tgt = matiz_oklab_gpu(src, ang), matiz_oklab_gpu(tgt, ang)
            if src2 is not None: src2 = matiz_oklab_gpu(src2, ang)
        if self.keyframes:
            return self._t(tgt), self._t(src), d, e, ta, tgt, src, self._t(src2), src2, pos_kf
        if getattr(self, 'cru', False): return self._t(tgt), self._t(src), d, e, ta, tgt, src   # g04: uint8 para a paleta
        return self._t(tgt), self._t(src), d, e, ta

def conjunto_fixo2(acervo, disp, idx, n, semente, p_prox=0.3, so_diag=False, keyframes=False, p_kf=0.25):
    dr, px = tuplas(disp, idx)
    kf = tuplas_kf(disp, idx) if keyframes else np.zeros((0, 5), np.int64)
    if so_diag:
        dr = dr[(dr[:, 2] >= 4) | (dr[:, 3] >= 4)] if len(dr) else dr
        px = px[px[:, 1] >= 4] if len(px) else px
        kf = kf[kf[:, 1] >= 4] if len(kf) else kf
    rng = np.random.default_rng(semente); out = []
    if not len(dr) and not len(px) and not len(kf): return out
    zero = np.zeros((acervo.lado, acervo.lado, 4), np.uint8)
    for _ in range(n):
        u = rng.random()
        pkf = p_kf if len(kf) else 0.0
        ppx = p_prox if len(px) else 0.0
        if len(kf) and ((not len(dr) and not len(px)) or u < pkf):
            i, d, q0, qm, q1 = kf[rng.integers(len(kf))]
            pos = float(qm - q0) / float(q1 - q0)
            out.append((acervo.quadro(i, d, q0), acervo.quadro(i, d, qm), int(d), int(d), 2, acervo.vistas(i, q0)[:4], acervo.quadro(i, d, q1), pos))
        elif len(px) and (not len(dr) or u < pkf + ppx):
            i, d, q = px[rng.integers(len(px))]
            item = (acervo.quadro(i, d, q), acervo.quadro(i, d, q + 1), int(d), int(d), 1, acervo.vistas(i, q)[:4])
            out.append(item + ((zero, 0.0) if keyframes else ()))
        elif len(dr):
            i, q, d, e = dr[rng.integers(len(dr))]
            item = (acervo.quadro(i, d, q), acervo.quadro(i, e, q), int(d), int(e), 0, acervo.vistas(i, q, e)[:4])
            out.append(item + ((zero, 0.0) if keyframes else ()))
    return out

def entrada_vistas(vis_u8):
    """(B, 4, H, W, 4) uint8 -> tensor (B, 16, H, W) e a imagem para a paleta (as 4 lado a lado)."""
    B = vis_u8.shape[0]; fg = FluxoGPU.__new__(FluxoGPU)
    t = fg._t(vis_u8.reshape(B * 4, *vis_u8.shape[2:])).reshape(B, 16, *vis_u8.shape[2:4])
    return t, vis_u8.permute(0, 2, 1, 3, 4).reshape(B, vis_u8.shape[2], -1, 4)

def conjunto_fixo(fol, nq, idx, n, semente):
    rng = np.random.default_rng(semente); out = []
    for _ in range(n): out.append(sortear(fol, nq, idx, rng))
    return out

def metricas(pred, alvo):
    pa, ta = pred[..., 3] > 0, alvo[..., 3] > 0
    uni, inter = pa | ta, pa & ta
    igual = np.all(pred[..., :3] == alvo[..., :3], -1)
    return {'iou_alfa': float(inter.sum() / max(1, uni.sum())), 'acerto_uniao': float((inter & igual).sum() / max(1, uni.sum())),
            'acerto_cor_inter': float((inter & igual).sum() / max(1, inter.sum()))}

def pausador(carga):
    """Ciclo de trabalho da GPU também na avaliação (sem ele, a avaliação roda a 100% e dá picos de consumo)."""
    def pausa(tp):
        if DEV.type == 'cuda': torch.cuda.synchronize()
        if carga < 1: time.sleep((time.time() - tp) * (1 / carga - 1))
    return pausa

@torch.no_grad()
def avaliar(rede, pares, passos=32, lote=64, carga=1.0, cfg=1.0):
    rede.eval(); res = {'gerador': [], 'copia': [], 'espelho': []}; exemplos = []; pausa = pausador(carga)
    pal = isinstance(rede, MP.GeradorPaleta)
    tem_kf = bool(getattr(rede, 'keyframes', False))
    tarefas_lista = M.TAREFAS_KF if tem_kf else M.TAREFAS
    for k in range(0, len(pares), lote):
        bl = pares[k:k + lote]
        src = torch.stack([M.para_tensor(p[0]) for p in bl]).to(DEV)
        ds = torch.tensor([p[2] for p in bl], device=DEV); dt = torch.tensor([p[3] for p in bl], device=DEV); ta = torch.tensor([p[4] for p in bl], device=DEV)
        if pal:
            su = torch.from_numpy(np.stack([np.ascontiguousarray(p[0]) for p in bl])).to(DEV)
            vis = palu = src2 = s2u = pos_kf = None
            if tem_kf and len(bl[0]) >= 8:
                src2 = torch.stack([M.para_tensor(p[6]) for p in bl]).to(DEV)
                s2u = torch.from_numpy(np.stack([np.ascontiguousarray(p[6]) for p in bl])).to(DEV)
                pos_kf = torch.tensor([float(p[7]) for p in bl], dtype=torch.float32, device=DEV)
            if getattr(rede, 'vistas', False):
                vis, pv = entrada_vistas(torch.from_numpy(np.stack([p[5] for p in bl])).to(DEV))
                palu = torch.cat([su, pv] + ([s2u] if s2u is not None else []), 2)
            x = MP.gerar(rede, src, su, ds, dt, ta, passos, pausa=pausa, vis=vis, pal_u8=palu, cfg=cfg, src2=src2, src2_u8=s2u, pos_kf=pos_kf).cpu().numpy()
        else:
            with torch.autocast(device_type=DEV.type, dtype=torch.bfloat16, enabled=DEV.type == 'cuda'):
                x = M.gerar(rede, src, ds, dt, ta, passos, pausa=pausa)
        for j, p in enumerate(bl):
            out = x[j] if pal else M.para_rgba(x[j].float(), p[0])
            m = metricas(out, p[1]); m['tarefa'] = tarefas_lista[p[4]]; res['gerador'].append(m)
            c = metricas(p[0], p[1]); c['tarefa'] = m['tarefa']; res['copia'].append(c)
            if p[4] == 0 and {p[2], p[3]} in ({1, 3}, {4, 7}, {5, 6}):
                e = metricas(p[0][:, ::-1], p[1]); e['tarefa'] = m['tarefa']; res['espelho'].append(e)
            if len(exemplos) < 24: exemplos.append((p[0], out, p[1]))
    resumo = {}
    for nome, lista in res.items():
        for tar in tarefas_lista + ['todas']:
            sel = [r for r in lista if tar == 'todas' or r['tarefa'] == tar]
            if sel: resumo[f'{nome}/{tar}'] = {k: round(float(np.mean([r[k] for r in sel])), 4) for k in ('iou_alfa', 'acerto_uniao', 'acerto_cor_inter')} | {'n': len(sel)}
    return resumo, exemplos

def painel(exemplos, caminho, z=None):
    from PIL import Image
    if not exemplos: return
    L = exemplos[0][0].shape[0]
    if z is None: z = 2 if L >= 128 else 3
    def rgb(a):
        bg = np.where((np.indices(a.shape[:2]).sum(0) // 4) % 2, 200, 228)[..., None]; al = a[..., 3:4] / 255
        return (a[..., :3] * al + bg * (1 - al)).astype(np.uint8)
    linhas = [np.concatenate([rgb(s), np.full((L, 4, 3), 255, np.uint8), rgb(o), np.full((L, 4, 3), 255, np.uint8), rgb(t)], 1) for s, o, t in exemplos]
    cols = [np.concatenate(linhas[i:i + 8] + [np.full((L, linhas[0].shape[1], 3), 255, np.uint8)] * (8 - len(linhas[i:i + 8])), 0) for i in range(0, len(linhas), 8)]
    im = np.concatenate([np.pad(c, ((0, 0), (0, 12), (0, 0)), constant_values=255) for c in cols], 1)
    Image.fromarray(np.repeat(np.repeat(im, z, 0), z, 1)).save(caminho)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--dados', required=True, nargs='+', help='um ou mais .npz (o 1º é a base; os seguintes são sobreamostrados por --p-extra)')
    ap.add_argument('--saida', required=True)
    ap.add_argument('--p-extra', type=float, default=0.5, help='fração dos pares vinda dos conjuntos depois do primeiro')
    ap.add_argument('--pesos-conjuntos', type=float, nargs='+', help='fração dos pares por arquivo de --dados (soma 1; substitui --p-extra)')
    ap.add_argument('--por-grupo', type=int, nargs='*', default=[], help='índices de --dados sorteados por personagem de origem (grupo)')
    ap.add_argument('--init', help='checkpoint ema.pt para começar (ajuste fino)')
    ap.add_argument('--passos', type=int, default=40000); ap.add_argument('--lote', type=int, default=128); ap.add_argument('--lr', type=float, default=3e-4)
    # com torchrun use --dim: ele lê `--d` como abreviação de uma opção dele
    ap.add_argument('--d', '--dim', dest='d', type=int, default=256); ap.add_argument('--camadas', type=int, default=8); ap.add_argument('--patch', type=int, default=2)
    ap.add_argument('--lado', type=int, default=64, help='lado do canvas quadrado (64, 96 ou 128)')
    ap.add_argument('--n-dirs', type=int, choices=(4, 8), default=4, help='4 direções ortogonais ou 8 (inclui diagonais)')
    ap.add_argument('--escala', type=int, choices=(1, 2), default=1, help='1 = DiT puro; 2 = híbrido Conv 2x + DiT + skip (128x128 em 1024 tokens)')
    ap.add_argument('--subpixel', action='store_true', help='g11 (com --escala 2): projeção 4x4 por pixel sem stride=2/nearest + refino residual full-res')
    ap.add_argument('--ch-conv', type=int, default=64, help='canais do stem/decoder convolucional quando --escala 2')
    ap.add_argument('--keyframes', action='store_true', help='v2: adiciona tarefa interpolar_keyframes (src_inicio + src_fim + pos_kf em (0, 1))')
    ap.add_argument('--p-prox', type=float, default=None, help='fração de pares proximo_quadro (padrão 0.30; com --keyframes, 0.25)')
    ap.add_argument('--p-kf', type=float, default=0.25, help='fração de triplas interpolar_keyframes quando --keyframes está ativo')
    ap.add_argument('--peso-fg', type=float, default=0.0, help='reforço de perda na silhueta (+halo 2px) vs fundo transparente (ex.: 3.0 em 128x128)')
    ap.add_argument('--reforco', type=float, default=0.25, help='fração de timesteps em ruído alto U(0.8, 1)')
    ap.add_argument('--carga', type=float, default=0.5, help='fração do tempo com a GPU trabalhando (pausa entre passos; consumo médio menor)')
    ap.add_argument('--paleta', action='store_true', help='g04: saída em índice da paleta da origem + origem espelhada na entrada')
    ap.add_argument('--ckpt', action='store_true', help='gradient checkpointing por bloco (menos memória, ~30%% mais lento)')
    ap.add_argument('--ckpt-cada', type=int, default=1, help='checkpointing a cada N blocos (2: metade; com --compilar, 15 GB no g04)')
    ap.add_argument('--compilar', action='store_true', help='torch.compile em cada bloco no treino (g04: 0,39 -> 0,25 s/passo com --ckpt-cada 2)')
    ap.add_argument('--lote-aval', type=int, default=64, help='pares por lote na avaliação (o ruído é semeado por lote: mude só junto com a linha de base)')
    ap.add_argument('--passos-aval', type=int, default=32, help='passos de Euler na avaliação (8 dá o mesmo acerto e é 4x mais rápido; 32 = rodadas antigas)')
    ap.add_argument('--peso-ce', type=float, default=1.0); ap.add_argument('--fdim', type=int, default=32)
    ap.add_argument('--ce-pow', type=float, default=0.0, help='pondera CE por (1-t)^ce_pow (0 = peso igual em todo t)')
    ap.add_argument('--p-cfg', type=float, default=0.0, help='probabilidade de soltar condição no treino (Classifier-Free Guidance)')
    ap.add_argument('--cfg', type=float, default=1.0, help='escala de CFG na avaliação (1.0 = desligado)')
    ap.add_argument('--drop', type=float, default=0.0, help='dropout nos blocos DiT')
    ap.add_argument('--wd', type=float, default=0.01, help='weight decay do AdamW')
    ap.add_argument('--aum-cor', action='store_true', help='rotação de matiz em OKLab (preserva luminância, sem translação)')
    ap.add_argument('--salvar-marcos', action='store_true', help='também grava ema_<passo>.pt a cada --salvar-cada passos')
    ap.add_argument('--salvar-cada', type=int, default=10000, help='frequência (em passos) de gravação de ema.pt e ultimo.pt')
    ap.add_argument('--retomar', action='store_true', help='retoma de <saida>/ultimo.pt se existir (rede, EMA, otimizador, scheduler e passo)')
    ap.add_argument('--aum', action='store_true', help='g06d: rotação de matiz e translação conjunta de até 4 px no sorteio')
    ap.add_argument('--copia', action='store_true', help='g06e: classe extra "copiar o pixel da origem" na saída de paleta')
    ap.add_argument('--desloc', type=int, default=0, help='g06f: classes "copiar a origem deslocada" numa janela (2r+1)^2')
    ap.add_argument('--vistas', action='store_true', help='g06g: as 4 direções do quadro na entrada e na paleta')
    ap.add_argument('--st', action='store_true', help='g06h: argmax straight-through no x0 do treino')
    ap.add_argument('--n-aval', type=int, default=480); ap.add_argument('--teste', action='store_true'); ap.add_argument('--so-avaliar', action='store_true')
    a = ap.parse_args(); os.makedirs(a.saida, exist_ok=True)
    if a.p_prox is None: a.p_prox = 0.25 if a.keyframes else 0.3
    assert not a.keyframes or a.paleta, '--keyframes exige --paleta'
    if MUNDO > 1:
        import torch.distributed as dist
        assert a.lote % MUNDO == 0, f'--lote ({a.lote}) precisa ser múltiplo do número de GPUs ({MUNDO})'
        if DEV.type == 'cuda': torch.cuda.set_device(DEV)
        dist.init_process_group('nccl' if DEV.type == 'cuda' else 'gloo')
        if a.so_avaliar and RANK > 0: dist.destroy_process_group(); return     # avaliação: só o processo 0
    torch.manual_seed(0); fol, disp, split, orig, hmax = carregar(a.dados, lado=a.lado, n_dirs=a.n_dirs)
    tr, va, te = np.nonzero(split == 0)[0], np.nonzero(split == 1)[0], np.nonzero(split == 2)[0]
    rede = (MP.GeradorPaleta(a.lado, a.patch, a.d, a.camadas, fdim=a.fdim, copia=a.copia, desloc=a.desloc, vistas=a.vistas, st=a.st, drop=a.drop, n_dirs=a.n_dirs, escala=a.escala, ch_conv=a.ch_conv, keyframes=a.keyframes, subpixel=a.subpixel) if a.paleta else M.GeradorDiT(a.lado, a.patch, a.d, a.camadas, drop=a.drop, n_dirs=a.n_dirs)).to(DEV)
    rede.ckpt, rede.ckpt_cada = a.ckpt, a.ckpt_cada
    if a.init:
        sd = torch.load(a.init, map_location=DEV, weights_only=True)['state_dict']
        for wk, mod in (('entrada.weight', rede.entrada), ('stem_hi.0.weight', rede.stem_hi[0] if getattr(rede, 'escala', 1) == 2 else None)):
            if mod is None or wk not in sd: continue
            w = sd[wk]
            if w.shape != mod.weight.shape and w.shape[0] == mod.weight.shape[0] and w.shape[1] < mod.weight.shape[1]:
                pad_shape = list(w.shape); pad_shape[1] = mod.weight.shape[1] - w.shape[1]
                sd[wk] = torch.cat([w, torch.zeros(pad_shape, device=w.device, dtype=w.dtype)], 1)
        for ek in ('e_src.weight', 'e_tgt.weight', 'e_tar.weight'):
            if ek in sd and sd[ek].shape[0] < getattr(rede, ek.split('.')[0]).weight.shape[0]:
                cur = getattr(rede, ek.split('.')[0]).weight.data.clone()
                cur[:sd[ek].shape[0]] = sd[ek]; sd[ek] = cur
        faltam, _ = rede.load_state_dict(sd, strict=not (a.copia or a.desloc or a.keyframes))
        if RANK == 0 and faltam: print(json.dumps({'init_sem': faltam}), flush=True)     # --copia/--keyframes: pesos novos começam do zero
    ema = copy.deepcopy(rede).eval()
    if a.compilar:
        for b in rede.blocos: b.compile()        # in-place: o state_dict não ganha prefixo; a EMA (cópia anterior) fica sem compilar
    if RANK > 0: torch.manual_seed(RANK)          # ruído e timesteps diferentes por GPU (o processo 0 segue a semente de sempre)
    treino = rede                                  # o que roda o forward no treino; `rede` segue sendo o módulo (EMA, salvar)
    if MUNDO > 1 and not a.so_avaliar:
        treino = torch.nn.parallel.DistributedDataParallel(rede, device_ids=[DEV.index] if DEV.type == 'cuda' else None)
    nparams = sum(p.numel() for p in rede.parameters())
    if RANK == 0:
        print(json.dumps({'device': str(DEV), 'gpus': MUNDO, 'params': nparams, 'treino': len(tr), 'val': len(va), 'teste': len(te)}), flush=True)
    ck = os.path.join(a.saida, 'ema.pt')
    ck_ult = os.path.join(a.saida, 'ultimo.pt')
    if not a.so_avaliar:
        opt = torch.optim.AdamW(rede.parameters(), lr=a.lr, weight_decay=a.wd)
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 1000) * 0.5 * (1 + np.cos(np.pi * min(s, a.passos) / a.passos)))
        passo_ini = 0; hist = []
        if a.retomar and os.path.exists(ck_ult):
            u = torch.load(ck_ult, map_location=DEV, weights_only=False)
            rede.load_state_dict(u['rede']); ema.load_state_dict(u['ema'])
            opt.load_state_dict(u['opt']); sched.load_state_dict(u['sched'])
            passo_ini = int(u['passo']); hist = list(u.get('hist', []))
            if RANK == 0: print(json.dumps({'retomado_de': ck_ult, 'passo': passo_ini}), flush=True)
        if a.pesos_conjuntos: assert len(a.pesos_conjuntos) == len(a.dados) and abs(sum(a.pesos_conjuntos) - 1) < 1e-6, '--pesos-conjuntos: um por arquivo, soma 1'
        fg = FluxoGPU2(fol, disp, orig, tr, a.lote // MUNDO, 1 + RANK + passo_ini, p_prox=a.p_prox, p_extra=a.p_extra, pesos_conj=a.pesos_conjuntos, grupos=carregar.grupos, por_grupo=set(a.por_grupo), keyframes=a.keyframes, p_kf=a.p_kf); fg.cru = a.paleta; fg.aum = a.aum; fg.aum_cor = a.aum_cor; fg.vistas = a.vistas
        od = torch.from_numpy(orig).to(DEV)[fg.dr[:, 0]]
        if RANK == 0:
            info_f = {'fracao_sorteio_por_conjunto': [round(float(fg.wdr[od == k].sum() / fg.wdr.sum()), 4) for k in range(len(a.dados))]}
            if a.keyframes: info_f['triplas_kf_treino'] = int(len(fg.kf))
            print(json.dumps(info_f), flush=True)
        t0 = time.time(); acc = 0.0; acc_v = acc_ce = 0.0
        for s in range(passo_ini + 1, a.passos + 1):
            tp = time.time()
            rede.train()
            if a.paleta:
                if a.keyframes:
                    x0, src, ds, dt, ta, tu, su, src2, s2u, pos_kf = fg.lote_()
                    pal = torch.cat([su, s2u], 2)
                else:
                    x0, src, ds, dt, ta, tu, su = fg.lote_()
                    src2 = pos_kf = None; pal = su
                vis = None
                if a.vistas: vis, pv = entrada_vistas(fg.vis_u8); pal = torch.cat([pal, pv], 2)
                cod, prgb, pmask = MP.paleta(pal); idx = MP.indices(cod, pmask, tu)
                idx_src = MP.indices(cod, pmask, su) if (a.copia or a.desloc) else None
                with torch.autocast(device_type=DEV.type, dtype=torch.bfloat16, enabled=DEV.type == 'cuda'):
                    l, lv, lce = MP.perda(treino, x0, src, ds, dt, ta, prgb, pmask, idx, a.reforco, a.peso_ce, idx_src, vis, ce_pow=a.ce_pow, p_cfg=a.p_cfg, peso_fg=a.peso_fg, src2=src2, pos_kf=pos_kf)
                acc_v += lv.item(); acc_ce += lce.item()
            else:
                x0, src, ds, dt, ta = fg.lote_()
                with torch.autocast(device_type=DEV.type, dtype=torch.bfloat16, enabled=DEV.type == 'cuda'):
                    l = M.perda(treino, x0.to(DEV), src.to(DEV), ds.to(DEV), dt.to(DEV), ta.to(DEV), a.reforco)
            opt.zero_grad(); l.backward(); torch.nn.utils.clip_grad_norm_(rede.parameters(), 1.0); opt.step(); sched.step()
            if RANK == 0:                                     # com DDP os pesos são iguais em todas as GPUs: a EMA basta no 0
                with torch.no_grad():
                    for pe, pr in zip(ema.parameters(), rede.parameters()): pe.mul_(0.999).add_(pr.detach(), alpha=0.001)
            acc += l.item()                                   # .item() sincroniza: tp..agora = tempo real do passo
            if a.carga < 1: time.sleep((time.time() - tp) * (1 / a.carga - 1))   # ciclo de trabalho: GPU ociosa (1-carga) do tempo
            if s % 500 == 0:
                if MUNDO > 1:                                 # perda média entre GPUs (cada uma viu --lote/N pares)
                    v = torch.tensor([acc, acc_v, acc_ce], dtype=torch.float64, device=DEV); dist.all_reduce(v)
                    acc, acc_v, acc_ce = (v / MUNDO).tolist()
                h = {'passo': s, 'perda': round(acc / 500, 5), 'lr': sched.get_last_lr()[0], 't': round(time.time() - t0)}; acc = 0.0
                if a.paleta: h |= {'perda_v': round(acc_v / 500, 5), 'perda_ce': round(acc_ce / 500, 5)}; acc_v = acc_ce = 0.0
                hist.append(h)
                if RANK == 0: print(json.dumps(h), flush=True)
            if RANK == 0 and (s % a.salvar_cada == 0 or s == a.passos):
                blob = {'cfg': vars(a) | {'gpus': MUNDO}, 'state_dict': ema.state_dict()}
                torch.save(blob, ck + '.tmp'); os.replace(ck + '.tmp', ck)
                if a.salvar_marcos and s < a.passos:
                    torch.save(blob, os.path.join(a.saida, f'ema_{s}.pt'))
                if s < a.passos:
                    torch.save({'passo': s, 'rede': rede.state_dict(), 'ema': ema.state_dict(), 'opt': opt.state_dict(), 'sched': sched.state_dict(), 'hist': hist}, ck_ult + '.tmp')
                    os.replace(ck_ult + '.tmp', ck_ult)
                elif os.path.exists(ck_ult):
                    os.remove(ck_ult)
        if MUNDO > 1:
            # a avaliação roda só no processo 0 e pode passar do timeout do NCCL: os outros saem antes dela
            dist.barrier(); dist.destroy_process_group()
            if RANK > 0: return
        json.dump(hist, open(os.path.join(a.saida, 'history.json'), 'w'))
    else:
        if MUNDO > 1: dist.destroy_process_group()
        ema.load_state_dict(torch.load(ck, map_location=DEV, weights_only=True)['state_dict'])
    nome = 'teste' if a.teste else 'validacao'; base = te if a.teste else va; tudo = {}
    alvos = []                               # avaliação separada por conjunto (LPC, v5...) e, onde houver `hmax`, só o bloco A (>= 48)
    for k, cam in enumerate(a.dados):
        rot = os.path.splitext(os.path.basename(cam))[0]; idx = base[orig[base] == k]
        alvos.append((rot, idx, False))
        if (hmax[idx] > 0).any(): alvos.append((rot + '_a48', idx[hmax[idx] >= 48], False))
        if a.lado > 64 and (hmax[idx] >= 65).any(): alvos.append((rot + '_a65', idx[hmax[idx] >= 65], False))
        if a.n_dirs > 4 and len(idx) and disp[idx, 4:, :].any(): alvos.append((rot + '_diag', idx, True))
    for rot, idx, so_diag in alvos:
        if not len(idx): continue
        pares = conjunto_fixo2(fol, disp, idx, a.n_aval, 303 if a.teste else 101, p_prox=a.p_prox, so_diag=so_diag, keyframes=a.keyframes, p_kf=a.p_kf)
        if not pares: continue
        resumo, ex = avaliar(ema, pares, passos=a.passos_aval, lote=a.lote_aval, carga=a.carga, cfg=a.cfg); tudo[rot] = resumo | {'personagens': int(len(idx))}
        painel(ex, os.path.join(a.saida, f'painel_{nome}_{rot}.png')); print(rot, json.dumps(resumo, ensure_ascii=False), flush=True)
    json.dump({'params': nparams, 'cfg': vars(a), nome: tudo}, open(os.path.join(a.saida, f'resultado_{nome}.json'), 'w'), indent=1, ensure_ascii=False)

if __name__ == '__main__':
    main()
