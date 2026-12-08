"""Gerador condicionado do pixely: DiT pequeno em espaço de pixel, flow matching retificado (decisões em
`gerador/README.md`).

- Entrada: alvo ruidoso x_t (RGBA, 4 canais) concatenado ao sprite de origem (4 canais) -> 8 canais, 64x64, patch 2x2.
- Condição (adaLN-Zero): timestep + direção de origem + direção-alvo + tarefa (0 = trocar direção, 1 = próximo quadro).
- x-prediction: a rede prevê o sprite limpo x0; a velocidade sai de v = (x_t - x0) / t (convenção x_t = (1-t) x0 + t eps,
  t = 1 é ruído puro). Perda em v (equivale a peso 1/t^2 no erro de x0, com t limitado a >= 0.05).
- Amostragem: Euler de t = 1 a 0; na saída, alfa binário e cada pixel encaixado na PALETA DO SPRITE DE ORIGEM
  (sem cor nova, sem cor intermediária, em escala nativa).
"""
import math
import numpy as np
from pixely.comum.imagem import unicas_rgb
import torch, torch.nn as nn, torch.nn.functional as F
import torch.utils.checkpoint

DIRS = ['costas', 'esquerda', 'frente', 'direita']
DIRS8 = [
    'costas', 'esquerda', 'frente', 'direita',
    'costas_direita', 'frente_direita', 'frente_esquerda', 'costas_esquerda',
]
TAREFAS = ['direcao', 'proximo_quadro']
TAREFAS_KF = ['direcao', 'proximo_quadro', 'interpolar_keyframes']

def para_tensor(a):
    """RGBA uint8 (H, W, 4) -> float (4, H, W) em [-1, 1]; RGB pré-multiplicado pelo alfa (transparente = 0 em RGB)."""
    x = a.astype(np.float32) / 255.0
    rgb = (x[..., :3] * 2 - 1) * x[..., 3:4]
    return torch.from_numpy(np.concatenate([rgb, x[..., 3:4] * 2 - 1], -1).transpose(2, 0, 1).copy())

def emb_tempo(t, dim):
    meia = dim // 2
    f = torch.exp(-math.log(10000) * torch.arange(meia, device=t.device) / meia)
    a = t[:, None] * 1000 * f[None]
    return torch.cat([a.sin(), a.cos()], -1)

class Bloco(nn.Module):
    def __init__(self, d, cab, drop=0.0):
        super().__init__()
        self.n1 = nn.LayerNorm(d, elementwise_affine=False); self.att = nn.MultiheadAttention(d, cab, batch_first=True)
        self.n2 = nn.LayerNorm(d, elementwise_affine=False)
        self.mlp = nn.Sequential(nn.Linear(d, 4 * d), nn.GELU(approximate='tanh'), nn.Linear(4 * d, d))
        self.drop = nn.Dropout(drop)
        self.ada = nn.Sequential(nn.SiLU(), nn.Linear(d, 6 * d)); nn.init.zeros_(self.ada[1].weight); nn.init.zeros_(self.ada[1].bias)
    def _att_sdpa(self, h):
        """Mesma conta do nn.MultiheadAttention (mesmos pesos), via scaled_dot_product_attention: no treino, não guarda a
        matriz de atenção inteira (com lote 128 e 1.024 tokens, o caminho padrão ocupava ~30 GB). Inferência e export
        seguem pelo nn.MultiheadAttention."""
        B, N, D = h.shape; a = self.att; H = a.num_heads
        qkv = F.linear(h, a.in_proj_weight, a.in_proj_bias).reshape(B, N, 3, H, D // H).permute(2, 0, 3, 1, 4)
        o = F.scaled_dot_product_attention(qkv[0], qkv[1], qkv[2])
        return a.out_proj(o.transpose(1, 2).reshape(B, N, D))
    def forward(self, x, c):
        s1, e1, g1, s2, e2, g2 = self.ada(c)[:, None].chunk(6, -1)
        h = self.n1(x) * (1 + e1) + s1
        x = x + g1 * self.drop(self._att_sdpa(h) if self.training and torch.is_grad_enabled() else self.att(h, h, h, need_weights=False)[0])
        h = self.n2(x) * (1 + e2) + s2
        return x + g2 * self.drop(self.mlp(h))

class GeradorDiT(nn.Module):
    def __init__(self, lado=64, patch=2, d=256, camadas=8, cab=4, drop=0.0, n_dirs=4, n_tarefas=2):
        super().__init__()
        self.lado, self.p, self.d, self.n_dirs, self.n_tarefas = lado, patch, d, n_dirs, n_tarefas; n = (lado // patch) ** 2
        self.entrada = nn.Linear(8 * patch * patch, d)
        self.pos = nn.Parameter(torch.zeros(1, n, d)); nn.init.normal_(self.pos, std=0.02)
        self.t_mlp = nn.Sequential(nn.Linear(d, d), nn.SiLU(), nn.Linear(d, d))
        self.e_src = nn.Embedding(n_dirs, d); self.e_tgt = nn.Embedding(n_dirs, d); self.e_tar = nn.Embedding(n_tarefas, d)
        self.blocos = nn.ModuleList([Bloco(d, cab, drop) for _ in range(camadas)])
        self.nf = nn.LayerNorm(d, elementwise_affine=False)
        self.ada_f = nn.Sequential(nn.SiLU(), nn.Linear(d, 2 * d)); nn.init.zeros_(self.ada_f[1].weight); nn.init.zeros_(self.ada_f[1].bias)
        self.saida = nn.Linear(d, 4 * patch * patch); nn.init.zeros_(self.saida.weight); nn.init.zeros_(self.saida.bias)

    def _patches(self, x):
        B, C, H, W = x.shape; p = self.p
        return x.reshape(B, C, H // p, p, W // p, p).permute(0, 2, 4, 1, 3, 5).reshape(B, (H // p) * (W // p), C * p * p)

    def _imagem(self, t, B):
        p, g = self.p, self.lado // self.p
        return t.reshape(B, g, g, 4, p, p).permute(0, 3, 1, 4, 2, 5).reshape(B, 4, self.lado, self.lado)

    ckpt = False                     # gradient checkpointing por bloco no treino (g04: as ativações do lote 128 ocupavam ~28 GB)
    ckpt_cada = 1                    # 1 = todos os blocos; 2 = um sim, um não (mais memória, menos recomputação)

    def _blocos(self, h, c):
        for i, b in enumerate(self.blocos):
            if self.ckpt and i % self.ckpt_cada == 0 and self.training and torch.is_grad_enabled():
                h = torch.utils.checkpoint.checkpoint(b, h, c, use_reentrant=False)
            else: h = b(h, c)
        return h

    def forward(self, xt, src, t, d_src, d_tgt, tarefa):
        """Prevê o sprite limpo x0 (4, H, W) a partir do alvo ruidoso e da condição."""
        h = self.entrada(self._patches(torch.cat([xt, src], 1))) + self.pos
        c = self.t_mlp(emb_tempo(t, self.d)) + self.e_src(d_src) + self.e_tgt(d_tgt) + self.e_tar(tarefa)
        h = self._blocos(h, c)
        s, e = self.ada_f(c)[:, None].chunk(2, -1)
        return self._imagem(self.saida(self.nf(h) * (1 + e) + s), xt.shape[0])

def amostrar_t(n, dev, reforco=0.25):
    """Timesteps: logit-normal(0, 1) com uma fração 'reforco' em ruído alto U(0.8, 1) (ruído alto decide pose e silhueta)."""
    t = torch.sigmoid(torch.randn(n, device=dev))
    alto = torch.rand(n, device=dev) < reforco
    t[alto] = 0.8 + 0.2 * torch.rand(int(alto.sum()), device=dev)
    return t.clamp(0.02, 0.999)

def perda(modelo, x0, src, d_src, d_tgt, tarefa, reforco=0.25):
    t = amostrar_t(x0.shape[0], x0.device, reforco); eps = torch.randn_like(x0)
    xt = (1 - t)[:, None, None, None] * x0 + t[:, None, None, None] * eps
    x0p = modelo(xt, src, t, d_src, d_tgt, tarefa)
    tt = t.clamp(min=0.05)[:, None, None, None]
    v, vp = (xt - x0) / tt, (xt - x0p) / tt          # perda em v com a rede prevendo x0
    return F.mse_loss(vp.float(), v.float())

@torch.no_grad()
def gerar(modelo, src, d_src, d_tgt, tarefa, passos=32, semente=0, pausa=None):
    import time
    g = torch.Generator(device=src.device).manual_seed(semente)
    x = torch.randn(src.shape, generator=g, device=src.device)
    ts = torch.linspace(1.0, 0.0, passos + 1, device=src.device)
    for i in range(passos):
        t, tn = ts[i], ts[i + 1]
        tp = time.time(); x0 = modelo(x, src, t.expand(x.shape[0]), d_src, d_tgt, tarefa).float()
        if tn <= 0: x = x0; break
        v = (x - x0) / t
        x = x + (tn - t) * v
        if pausa: pausa(tp)
    return x

def para_rgba(x, src_rgba, encaixar=True):
    """Tensor (4, H, W) em [-1, 1] -> RGBA uint8 com alfa binário e, se encaixar, cores da paleta do sprite de origem."""
    a = x.detach().cpu().numpy().transpose(1, 2, 0)
    al = a[..., 3] > 0
    rgb = np.clip((a[..., :3] + 1) / 2, 0, 1) * 255
    out = np.zeros(a.shape[:2] + (4,), np.uint8); out[..., 3] = al * 255
    if encaixar:
        pal = unicas_rgb(src_rgba[src_rgba[..., 3] > 0][:, :3]).astype(float)
        if len(pal):
            v = rgb[al]; idx = np.argmin(((v[:, None] - pal[None]) ** 2).sum(-1), 1)
            out[al, :3] = pal[idx].astype(np.uint8)
    else: out[al, :3] = rgb[al].round().astype(np.uint8)
    return out
