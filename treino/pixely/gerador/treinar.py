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
TROCA_LR = {0: 0, 1: 3, 2: 2, 3: 1}          # espelhar troca esquerda <-> direita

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

# ------------------------------------------------------------------ g02: vários conjuntos com máscara de quadros
def carregar(caminhos):
    """Concatena conjuntos (LPC, v5...). Conjuntos sem `disp` (LPC) ganham a máscara pelos quadros válidos `nq`."""
    fols, disps, splits, orig, hms, grs = [], [], [], [], [], []
    for k, c in enumerate(caminhos):
        d = np.load(c); f = d['folhas']; hms.append(d['hmax'] if 'hmax' in d else np.zeros(len(f), np.int16))
        grs.append(np.array([f'{k}:{g}' for g in d['grupo']]) if 'grupo' in d else np.array([f'{k}:#{i}' for i in range(len(f))]))
        if 'disp' in d: disp = d['disp']
        else: disp = np.arange(f.shape[2])[None, None, :] < d['nq'][:, None, None].astype(int); disp = np.repeat(disp, 4, 1)
        fols.append(f); disps.append(disp); splits.append(d['split']); orig.append(np.full(len(f), k))
    carregar.grupos = np.concatenate(grs)      # personagem de origem de cada folha (para --por-grupo)
    return np.concatenate(fols), np.concatenate(disps), np.concatenate(splits), np.concatenate(orig), np.concatenate(hms)

def tuplas(disp, idx):
    """Pares válidos: direção (i, q, d, e) com d != e nas duas direções disponíveis no quadro q; próximo quadro (i, d, q)."""
    dr, px = [], []
    for i in idx:
        for q in range(disp.shape[2]):
            ds = np.nonzero(disp[i, :, q])[0]
            dr += [(i, q, d, e) for d in ds for e in ds if d != e]
            if q + 1 < disp.shape[2]: px += [(i, d, q) for d in np.nonzero(disp[i, :, q] & disp[i, :, q + 1])[0]]
    return np.array(dr, np.int64).reshape(-1, 4), np.array(px, np.int64).reshape(-1, 3)

class FluxoGPU2(FluxoGPU):
    """Como FluxoGPU, mas sorteia de listas de pares válidos (respeita quadros ausentes) e sobreamostra os conjuntos depois
    do primeiro (`p_extra`): são eles que trazem estilos e proporções além do LPC."""
    def __init__(self, fol, disp, orig, idx, lote, semente, p_prox=0.3, p_extra=0.5, pesos_conj=None, grupos=None, por_grupo=()):
        self.fol = torch.from_numpy(fol).to(DEV); self.lote, self.p_prox = lote, p_prox
        self.g = torch.Generator(device=DEV).manual_seed(semente); self.troca = torch.tensor([0, 3, 2, 1], device=DEV)
        dr, px = tuplas(disp, idx)
        def pesos(i):
            if pesos_conj is not None:
                # g05: fração fixa por conjunto (ex.: sintético <= 30%); nos conjuntos de `por_grupo`, cada personagem
                # de origem pesa igual (um pack grande não domina o conjunto)
                w = np.zeros(len(i))
                for k, pk in enumerate(pesos_conj):
                    m = orig[i] == k
                    if not m.any(): continue
                    if k in por_grupo and grupos is not None:
                        g = grupos[i[m]]; _, inv, cnt = np.unique(g, return_inverse=True, return_counts=True); wk = 1.0 / cnt[inv]
                    else: wk = np.ones(m.sum())
                    w[m] = pk * wk / wk.sum()
                return torch.tensor(w, dtype=torch.float, device=DEV)
            extra = orig[i] > 0; n_ex = max(1, extra.sum()); n_lp = max(1, (~extra).sum())
            return torch.tensor(np.where(extra, p_extra / n_ex, (1 - p_extra) / n_lp) if extra.any() else np.ones(len(i)), dtype=torch.float, device=DEV)
        self.dr, self.px = torch.from_numpy(dr).to(DEV), torch.from_numpy(px).to(DEV)
        self.wdr, self.wpx = pesos(dr[:, 0]), pesos(px[:, 0])
    def lote_(self):
        B, g = self.lote, self.g
        n_px = int((torch.rand(B, device=DEV, generator=g) < self.p_prox).sum()); n_dr = B - n_px
        sel = lambda w, n: torch.multinomial(w, n, replacement=True, generator=g) if n else torch.zeros(0, dtype=torch.long, device=DEV)
        a = self.dr[sel(self.wdr, n_dr)]; b = self.px[sel(self.wpx, n_px)]
        i = torch.cat([a[:, 0], b[:, 0]]); q = torch.cat([a[:, 1], b[:, 2]]); qa = torch.cat([a[:, 1], b[:, 2] + 1])
        d = torch.cat([a[:, 2], b[:, 1]]); e = torch.cat([a[:, 3], b[:, 1]]); prox = torch.cat([torch.zeros(n_dr, dtype=torch.bool, device=DEV), torch.ones(n_px, dtype=torch.bool, device=DEV)])
        src, tgt = self.fol[i, d, q], self.fol[i, e, qa]
        esp = torch.rand(B, device=DEV, generator=g) < 0.5
        src = torch.where(esp[:, None, None, None], src.flip(2), src); tgt = torch.where(esp[:, None, None, None], tgt.flip(2), tgt)
        d = torch.where(esp, self.troca[d], d); e = torch.where(esp, self.troca[e], e)
        perm = self.PERMS.to(DEV)[torch.randint(6, (B,), device=DEV, generator=g)]
        idxc = torch.cat([perm, torch.full((B, 1), 3, device=DEV)], 1)[:, None, None, :].expand(-1, 64, 64, -1)
        tgt, src = tgt.gather(3, idxc), src.gather(3, idxc)
        if getattr(self, 'cru', False): return self._t(tgt), self._t(src), d, e, prox.long(), tgt, src   # g04: uint8 para a paleta
        return self._t(tgt), self._t(src), d, e, prox.long()

def conjunto_fixo2(fol, disp, idx, n, semente, p_prox=0.3):
    dr, px = tuplas(disp, idx); rng = np.random.default_rng(semente); out = []
    for _ in range(n):
        if len(px) and rng.random() < p_prox:
            i, d, q = px[rng.integers(len(px))]; out.append((fol[i, d, q], fol[i, d, q + 1], int(d), int(d), 1))
        elif len(dr):
            i, q, d, e = dr[rng.integers(len(dr))]; out.append((fol[i, d, q], fol[i, e, q], int(d), int(e), 0))
    return out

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
def avaliar(rede, pares, passos=32, lote=64, carga=1.0):
    rede.eval(); res = {'gerador': [], 'copia': [], 'espelho': []}; exemplos = []; pausa = pausador(carga)
    pal = isinstance(rede, MP.GeradorPaleta)
    for k in range(0, len(pares), lote):
        bl = pares[k:k + lote]
        src = torch.stack([M.para_tensor(p[0]) for p in bl]).to(DEV)
        ds = torch.tensor([p[2] for p in bl], device=DEV); dt = torch.tensor([p[3] for p in bl], device=DEV); ta = torch.tensor([p[4] for p in bl], device=DEV)
        if pal:
            su = torch.from_numpy(np.stack([np.ascontiguousarray(p[0]) for p in bl])).to(DEV)
            x = MP.gerar(rede, src, su, ds, dt, ta, passos, pausa=pausa).cpu().numpy()
        else:
            with torch.autocast(device_type=DEV.type, dtype=torch.bfloat16, enabled=DEV.type == 'cuda'):
                x = M.gerar(rede, src, ds, dt, ta, passos, pausa=pausa)
        for j, p in enumerate(bl):
            out = x[j] if pal else M.para_rgba(x[j].float(), p[0])
            m = metricas(out, p[1]); m['tarefa'] = M.TAREFAS[p[4]]; res['gerador'].append(m)
            c = metricas(p[0], p[1]); c['tarefa'] = m['tarefa']; res['copia'].append(c)
            if {p[2], p[3]} == {1, 3}: e = metricas(p[0][:, ::-1], p[1]); e['tarefa'] = m['tarefa']; res['espelho'].append(e)
            if len(exemplos) < 24: exemplos.append((p[0], out, p[1]))
    resumo = {}
    for nome, lista in res.items():
        for tar in M.TAREFAS + ['todas']:
            sel = [r for r in lista if tar == 'todas' or r['tarefa'] == tar]
            if sel: resumo[f'{nome}/{tar}'] = {k: round(float(np.mean([r[k] for r in sel])), 4) for k in ('iou_alfa', 'acerto_uniao', 'acerto_cor_inter')} | {'n': len(sel)}
    return resumo, exemplos

def painel(exemplos, caminho, z=3):
    from PIL import Image
    def rgb(a):
        bg = np.where((np.indices(a.shape[:2]).sum(0) // 4) % 2, 200, 228)[..., None]; al = a[..., 3:4] / 255
        return (a[..., :3] * al + bg * (1 - al)).astype(np.uint8)
    linhas = [np.concatenate([rgb(s), np.full((64, 4, 3), 255, np.uint8), rgb(o), np.full((64, 4, 3), 255, np.uint8), rgb(t)], 1) for s, o, t in exemplos]
    cols = [np.concatenate(linhas[i:i + 8] + [np.full((64, linhas[0].shape[1], 3), 255, np.uint8)] * (8 - len(linhas[i:i + 8])), 0) for i in range(0, len(linhas), 8)]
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
    ap.add_argument('--reforco', type=float, default=0.25, help='fração de timesteps em ruído alto U(0.8, 1)')
    ap.add_argument('--carga', type=float, default=0.5, help='fração do tempo com a GPU trabalhando (pausa entre passos; consumo médio menor)')
    ap.add_argument('--paleta', action='store_true', help='g04: saída em índice da paleta da origem + origem espelhada na entrada')
    ap.add_argument('--ckpt', action='store_true', help='gradient checkpointing por bloco (menos memória, ~30%% mais lento)')
    ap.add_argument('--ckpt-cada', type=int, default=1, help='checkpointing a cada N blocos (2: metade; com --compilar, 15 GB no g04)')
    ap.add_argument('--compilar', action='store_true', help='torch.compile em cada bloco no treino (g04: 0,39 -> 0,25 s/passo com --ckpt-cada 2)')
    ap.add_argument('--lote-aval', type=int, default=64, help='pares por lote na avaliação (o ruído é semeado por lote: mude só junto com a linha de base)')
    ap.add_argument('--passos-aval', type=int, default=32, help='passos de Euler na avaliação (8 dá o mesmo acerto e é 4x mais rápido; 32 = rodadas antigas)')
    ap.add_argument('--peso-ce', type=float, default=1.0); ap.add_argument('--fdim', type=int, default=32)
    ap.add_argument('--n-aval', type=int, default=480); ap.add_argument('--teste', action='store_true'); ap.add_argument('--so-avaliar', action='store_true')
    a = ap.parse_args(); os.makedirs(a.saida, exist_ok=True)
    if MUNDO > 1:
        import torch.distributed as dist
        assert a.lote % MUNDO == 0, f'--lote ({a.lote}) precisa ser múltiplo do número de GPUs ({MUNDO})'
        if DEV.type == 'cuda': torch.cuda.set_device(DEV)
        dist.init_process_group('nccl' if DEV.type == 'cuda' else 'gloo')
        if a.so_avaliar and RANK > 0: dist.destroy_process_group(); return     # avaliação: só o processo 0
    torch.manual_seed(0); fol, disp, split, orig, hmax = carregar(a.dados)
    tr, va, te = np.nonzero(split == 0)[0], np.nonzero(split == 1)[0], np.nonzero(split == 2)[0]
    rede = (MP.GeradorPaleta(64, a.patch, a.d, a.camadas, fdim=a.fdim) if a.paleta else M.GeradorDiT(64, a.patch, a.d, a.camadas)).to(DEV)
    rede.ckpt, rede.ckpt_cada = a.ckpt, a.ckpt_cada
    if a.init: rede.load_state_dict(torch.load(a.init, map_location=DEV, weights_only=True)['state_dict'])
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
    if not a.so_avaliar:
        opt = torch.optim.AdamW(rede.parameters(), lr=a.lr, weight_decay=0.01)
        sched = torch.optim.lr_scheduler.LambdaLR(opt, lambda s: min(1, (s + 1) / 1000) * 0.5 * (1 + np.cos(np.pi * min(s, a.passos) / a.passos)))
        if a.pesos_conjuntos: assert len(a.pesos_conjuntos) == len(a.dados) and abs(sum(a.pesos_conjuntos) - 1) < 1e-6, '--pesos-conjuntos: um por arquivo, soma 1'
        fg = FluxoGPU2(fol, disp, orig, tr, a.lote // MUNDO, 1 + RANK, p_extra=a.p_extra, pesos_conj=a.pesos_conjuntos, grupos=carregar.grupos, por_grupo=set(a.por_grupo)); fg.cru = a.paleta
        od = torch.from_numpy(orig).to(DEV)[fg.dr[:, 0]]
        if RANK == 0:
            print(json.dumps({'fracao_sorteio_por_conjunto': [round(float(fg.wdr[od == k].sum() / fg.wdr.sum()), 4) for k in range(len(a.dados))]}), flush=True)
        t0 = time.time(); acc = 0.0; acc_v = acc_ce = 0.0; hist = []
        for s in range(1, a.passos + 1):
            tp = time.time()
            rede.train()
            if a.paleta:
                x0, src, ds, dt, ta, tu, su = fg.lote_()
                cod, prgb, pmask = MP.paleta(su); idx = MP.indices(cod, pmask, tu)
                with torch.autocast(device_type=DEV.type, dtype=torch.bfloat16, enabled=DEV.type == 'cuda'):
                    l, lv, lce = MP.perda(treino, x0, src, ds, dt, ta, prgb, pmask, idx, a.reforco, a.peso_ce)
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
            if RANK == 0 and (s % 10000 == 0 or s == a.passos):
                torch.save({'cfg': vars(a) | {'gpus': MUNDO}, 'state_dict': ema.state_dict()}, ck)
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
        alvos.append((rot, idx))
        if (hmax[idx] > 0).any(): alvos.append((rot + '_a48', idx[hmax[idx] >= 48]))
    for rot, idx in alvos:
        if not len(idx): continue
        pares = conjunto_fixo2(fol, disp, idx, a.n_aval, 303 if a.teste else 101)
        resumo, ex = avaliar(ema, pares, passos=a.passos_aval, lote=a.lote_aval, carga=a.carga); tudo[rot] = resumo | {'personagens': int(len(idx))}
        painel(ex, os.path.join(a.saida, f'painel_{nome}_{rot}.png')); print(rot, json.dumps(resumo, ensure_ascii=False), flush=True)
    json.dump({'params': nparams, 'cfg': vars(a), nome: tudo}, open(os.path.join(a.saida, f'resultado_{nome}.json'), 'w'), indent=1, ensure_ascii=False)

if __name__ == '__main__':
    main()
