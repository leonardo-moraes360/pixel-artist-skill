"""g04: gerador com saída em índice de paleta e origem espelhada na entrada (variação de `modelo.GeradorDiT`).

Mudanças em relação ao g03 (decisões em `docs/resultados/gerador.md`):
- Entrada com 12 canais: alvo ruidoso, origem e a origem espelhada na horizontal. Na troca esquerda <-> direita, espelhar
  a origem já é uma boa resposta; com ela na entrada, a rede só precisa corrigir o espelho.
- Saída por classificação: para cada pixel, logits sobre `transparente + cores da paleta da origem` (até K cores). A cor
  de cada classe entra por um embedding do RGB (MLP), então a mesma rede serve a qualquer paleta. Ideia do SBGames 2019
  (Serpa e Rodrigues: saída como índice de consulta) e do VQGAN (saída discreta).
- O fluxo continua contínuo: o x0 previsto é a média das cores ponderada pelo softmax (x0 = sum_k p_k c_k), então a perda
  em v e o amostrador de Euler do g03 continuam valendo. Soma-se uma cross-entropy no índice da cor do alvo (pixels do
  alvo com cor fora da paleta da origem ficam fora dela). No último passo, argmax: a saída usa só cores da origem, sem
  encaixe posterior.
"""
import math
import torch, torch.nn as nn, torch.nn.functional as F
from pixely.gerador.modelo import GeradorDiT, emb_tempo

SENT = 1 << 25                       # código maior que qualquer cor RGB de 24 bits (preenchimento)

def paleta(src_u8, K=256):
    """Paleta por amostra a partir de RGBA uint8 (B, H, W, 4): códigos RGB únicos dos pixels opacos, em ordem crescente.
    Devolve `cod` (B, K) int64 (SENT = vazio), `rgb` (B, K, 3) em [-1, 1] e `mask` (B, K) bool. Acima de K cores, as de
    código maior ficam de fora (raro: q99 de 187 cores por quadro no v6)."""
    B = src_u8.shape[0]; x = src_u8.reshape(B, -1, 4).long()
    c = (x[..., 0] << 16) | (x[..., 1] << 8) | x[..., 2]
    c = torch.where(x[..., 3] > 0, c, torch.full_like(c, SENT))
    s, _ = c.sort(1)
    novo = torch.ones_like(s, dtype=torch.bool); novo[:, 1:] = s[:, 1:] != s[:, :-1]
    s = torch.where(novo, s, torch.full_like(s, SENT)).sort(1)[0]
    if s.shape[1] < K: s = F.pad(s, (0, K - s.shape[1]), value=SENT)
    k_lote = int((s[:, :K] != SENT).sum(1).max().clamp(min=1))     # corta no maior número de cores do lote (memória)
    cod = s[:, :k_lote]; mask = cod != SENT
    rgb = torch.stack([(cod >> 16) & 255, (cod >> 8) & 255, cod & 255], -1).float() / 255.0 * 2 - 1
    return cod, torch.where(mask[..., None], rgb, torch.zeros_like(rgb)), mask

def indices(cod, mask, tgt_u8):
    """Índice de classe de cada pixel do alvo: 0 = transparente, 1 + k = cor k da paleta, -100 = cor fora da paleta."""
    B = tgt_u8.shape[0]; x = tgt_u8.reshape(B, -1, 4).long()
    c = (x[..., 0] << 16) | (x[..., 1] << 8) | x[..., 2]
    k = torch.searchsorted(cod.contiguous(), c.contiguous()).clamp(max=cod.shape[1] - 1)
    achou = cod.gather(1, k) == c
    idx = torch.where(achou, k + 1, torch.full_like(k, -100))
    idx = torch.where(x[..., 3] > 0, idx, torch.zeros_like(idx))
    return idx.reshape(tgt_u8.shape[:3])

class GeradorPaleta(GeradorDiT):
    def __init__(self, lado=64, patch=2, d=256, camadas=8, cab=4, fdim=32):
        super().__init__(lado, patch, d, camadas, cab)
        self.fdim = fdim
        self.entrada = nn.Linear(12 * patch * patch, d)
        self.saida = nn.Linear(d, fdim * patch * patch); nn.init.normal_(self.saida.weight, std=0.02); nn.init.zeros_(self.saida.bias)
        self.cor = nn.Sequential(nn.Linear(3, 64), nn.SiLU(), nn.Linear(64, 64), nn.SiLU(), nn.Linear(64, fdim))
        self.transp = nn.Parameter(torch.randn(fdim) * 0.02)
        self.register_buffer('cor_transp', torch.tensor([0., 0., 0., -1.]), persistent=False)   # sem criar tensor (e sincronizar) a cada passo

    def _mapa(self, t, B):
        p, g = self.p, self.lado // self.p
        return t.reshape(B, g, g, self.fdim, p, p).permute(0, 3, 1, 4, 2, 5).reshape(B, self.fdim, self.lado, self.lado)

    def forward(self, xt, src, t, d_src, d_tgt, tarefa, pal_rgb, pal_mask):
        """Devolve (logits (B, 1+K, H, W), x0 previsto (B, 4, H, W) em [-1, 1], RGB pré-multiplicado)."""
        B = xt.shape[0]
        h = self.entrada(self._patches(torch.cat([xt, src, src.flip(3)], 1))) + self.pos
        c = self.t_mlp(emb_tempo(t, self.d)) + self.e_src(d_src) + self.e_tgt(d_tgt) + self.e_tar(tarefa)
        h = self._blocos(h, c)
        s, e = self.ada_f(c)[:, None].chunk(2, -1)
        f = self._mapa(self.saida(self.nf(h) * (1 + e) + s), B).float()                     # (B, fdim, H, W)
        emb = torch.cat([self.transp[None, None].expand(B, 1, -1), self.cor(pal_rgb.float())], 1)   # (B, 1+K, fdim)
        logits = torch.einsum('bfhw,bkf->bkhw', f, emb) / math.sqrt(self.fdim)
        valido = torch.cat([torch.ones(B, 1, dtype=torch.bool, device=xt.device), pal_mask], 1)
        logits = logits.masked_fill(~valido[:, :, None, None], -1e4)
        cores = torch.cat([self.cor_transp.expand(B, 1, 4),
                           torch.cat([pal_rgb.float(), torch.ones_like(pal_rgb[..., :1]).float()], -1)], 1)   # (B, 1+K, 4)
        x0 = torch.einsum('bkhw,bkc->bchw', logits.softmax(1), cores)
        return logits, x0

def perda(modelo, x0, src, d_src, d_tgt, tarefa, pal_rgb, pal_mask, idx, reforco=0.25, peso_ce=1.0):
    from pixely.gerador.modelo import amostrar_t
    t = amostrar_t(x0.shape[0], x0.device, reforco); eps = torch.randn_like(x0)
    xt = (1 - t)[:, None, None, None] * x0 + t[:, None, None, None] * eps
    logits, x0p = modelo(xt, src, t, d_src, d_tgt, tarefa, pal_rgb, pal_mask)
    tt = t.clamp(min=0.05)[:, None, None, None]
    lv = F.mse_loss(((xt - x0p) / tt).float(), ((xt - x0) / tt).float())
    lce = F.cross_entropy(logits.float(), idx, ignore_index=-100)
    return lv + peso_ce * lce, lv.detach(), lce.detach()

@torch.no_grad()
def gerar(modelo, src, src_u8, d_src, d_tgt, tarefa, passos=32, semente=0, pausa=None):
    """Euler de t = 1 a 0 com o x0 da mistura de paleta; no fim, argmax por pixel. Devolve RGBA uint8 (B, H, W, 4).
    `pausa(t_passo)`: chamada depois de cada passo (ciclo de trabalho da GPU na avaliação)."""
    import time
    cod, rgb, mask = paleta(src_u8)
    g = torch.Generator(device=src.device).manual_seed(semente)
    x = torch.randn(src.shape, generator=g, device=src.device)
    ts = torch.linspace(1.0, 0.0, passos + 1, device=src.device)
    for i in range(passos):
        tp = time.time(); t, tn = ts[i], ts[i + 1]
        with torch.autocast(device_type=src.device.type, dtype=torch.bfloat16, enabled=src.device.type == 'cuda'):
            logits, x0 = modelo(x, src, t.expand(x.shape[0]), d_src, d_tgt, tarefa, rgb, mask)
        x0 = x0.float()
        if tn > 0: x = x + (tn - t) * (x - x0) / t
        if pausa: pausa(tp)
    k = logits.float().argmax(1)                                                    # (B, H, W)
    B = k.shape[0]; out = torch.zeros(B, *k.shape[1:], 4, dtype=torch.uint8, device=src.device)
    c = cod.gather(1, (k - 1).clamp(min=0).reshape(B, -1)).reshape(k.shape)
    op = k > 0
    out[..., 0] = torch.where(op, (c >> 16) & 255, 0).to(torch.uint8); out[..., 1] = torch.where(op, (c >> 8) & 255, 0).to(torch.uint8)
    out[..., 2] = torch.where(op, c & 255, 0).to(torch.uint8); out[..., 3] = op.to(torch.uint8) * 255
    return out
