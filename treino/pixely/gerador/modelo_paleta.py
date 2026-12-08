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

def deslocar(a, dy, dx, fill=0):
    """a[..., y + dy, x + dx] nos dois últimos eixos (B, C, H, W), com `fill` fora da imagem."""
    if dy == 0 and dx == 0: return a
    H, W = a.shape[-2:]; r = max(abs(dy), abs(dx))
    p = F.pad(a, (r, r, r, r), value=fill)
    return p[..., r + dy:r + dy + H, r + dx:r + dx + W]

def deslocar_src(src, dy, dx):
    """Origem em tensor (B, 4, H, W), RGB pré-multiplicado em [-1, 1]: fora da imagem é transparente (0, 0, 0, -1)."""
    return torch.cat([deslocar(src[:, :3], dy, dx, 0.0), deslocar(src[:, 3:], dy, dx, -1.0)], 1)

def desl_lista(r):
    return [(0, 0)] + [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1) if (dy, dx) != (0, 0)]

class GeradorPaleta(GeradorDiT):
    def __init__(self, lado=64, patch=2, d=256, camadas=8, cab=4, fdim=32, copia=False, desloc=0, vistas=False, st=False, drop=0.0, n_dirs=4, escala=1, ch_conv=64, keyframes=False, subpixel=False):
        assert escala in (1, 2), f'escala suportada: 1 ou 2 (recebeu {escala})'
        assert lado % (escala * patch) == 0, f'lado ({lado}) precisa ser múltiplo de escala*patch ({escala * patch})'
        super().__init__(lado // escala, patch, d, camadas, cab, drop=drop, n_dirs=n_dirs, n_tarefas=3 if keyframes else 2)
        self.lado_dit = lado // escala
        self.lado = lado
        self.escala, self.ch_conv, self.subpixel = escala, ch_conv, bool(subpixel and escala == 2)
        self.fdim, self.copia, self.desloc, self.vistas, self.st, self.keyframes = fdim, copia, desloc, vistas, st, keyframes
        if keyframes:
            # v2 (keyframes): MLP para posição relativa pos_kf ∈ (0, 1) entre src (t=0) e src2 (t=1); começa neutro
            self.kf_mlp = nn.Sequential(nn.Linear(d, d), nn.SiLU(), nn.Linear(d, d))
            nn.init.zeros_(self.kf_mlp[2].weight); nn.init.zeros_(self.kf_mlp[2].bias)
        # g06e: classe extra "copiar o pixel da origem na mesma posição" (próximo quadro como diferença: a rede só
        # precisa decidir onde algo muda; onde nada muda, a classe de cópia preserva o padrão miúdo da origem)
        if copia: self.e_copia = nn.Parameter(torch.zeros(fdim))
        # g06f: classes "copiar a origem deslocada" numa janela (2r+1)^2 (um fluxo discreto: o padrão miúdo vem da origem
        # e só muda de lugar; ver docs/notas/2026-12-03-literatura-detalhe-pixel-art.md)
        if desloc: self.e_desl = nn.Parameter(torch.zeros((2 * desloc + 1) ** 2, fdim)); self.b_desl = nn.Parameter(torch.full(((2 * desloc + 1) ** 2,), -6.0))   # começa quase igual ao init
        # g06g: as 4 direções do mesmo quadro na entrada (16 canais; a direção pedida e as ausentes vêm transparentes)
        c_in = 12 + (4 if keyframes else 0) + (16 if vistas else 0)
        if self.subpixel:
            # g11 (PixelDiT / U-JiT 128x128 em 1024 tokens): sem gargalo 2x2 (sem stride=2 destrutivo nem nearest 2x).
            # Cada pixel (4x4 por token) entra em canais próprios no DiT e sai direto em (B, fdim, H, W) + refino residual full-res.
            ch = ch_conv
            pf = escala * patch
            self.stem_hi = nn.Sequential(
                nn.Conv2d(c_in, ch, 3, padding=1), nn.GroupNorm(8, ch), nn.SiLU(),
                nn.Conv2d(ch, ch, 3, padding=1), nn.GroupNorm(8, ch), nn.SiLU(),
            )
            self.entrada = nn.Linear((c_in + ch) * pf * pf, d)
            self.saida = nn.Linear(d, fdim * pf * pf); nn.init.normal_(self.saida.weight, std=0.02); nn.init.zeros_(self.saida.bias)
            self.ada_dec = nn.Sequential(nn.SiLU(), nn.Linear(d, 2 * ch)); nn.init.zeros_(self.ada_dec[1].weight); nn.init.zeros_(self.ada_dec[1].bias)
            self.dec_in = nn.Conv2d(fdim + ch, ch, 3, padding=1)
            self.dec_gn = nn.GroupNorm(8, ch, affine=False)
            self.dec_out = nn.Sequential(
                nn.SiLU(),
                nn.Conv2d(ch, ch, 3, padding=1), nn.GroupNorm(8, ch), nn.SiLU(),
                nn.Conv2d(ch, fdim, 1),
            )
            nn.init.zeros_(self.dec_out[-1].weight); nn.init.zeros_(self.dec_out[-1].bias)
        elif escala == 2:
            # g09/g10: híbrido 128x128 — Conv 2x em resolução cheia + down stride=2 + DiT em 32x32 + nearest 2x + skip
            ch = ch_conv
            self.stem_hi = nn.Sequential(
                nn.Conv2d(c_in, ch, 3, padding=1), nn.GroupNorm(8, ch), nn.SiLU(),
                nn.Conv2d(ch, ch, 3, padding=1), nn.GroupNorm(8, ch), nn.SiLU(),
            )
            self.down = nn.Conv2d(ch, ch, 3, stride=2, padding=1)
            self.entrada = nn.Linear(ch * patch * patch, d)
            self.saida = nn.Linear(d, ch * patch * patch); nn.init.normal_(self.saida.weight, std=0.02); nn.init.zeros_(self.saida.bias)
            self.ada_dec = nn.Sequential(nn.SiLU(), nn.Linear(d, 2 * ch)); nn.init.zeros_(self.ada_dec[1].weight); nn.init.zeros_(self.ada_dec[1].bias)
            self.dec_in = nn.Conv2d(2 * ch, ch, 3, padding=1)
            self.dec_gn = nn.GroupNorm(8, ch, affine=False)
            self.dec_out = nn.Sequential(
                nn.SiLU(),
                nn.Conv2d(ch, ch, 3, padding=1), nn.GroupNorm(8, ch), nn.SiLU(),
                nn.Conv2d(ch, fdim, 1),
            )
        else:
            self.entrada = nn.Linear(c_in * patch * patch, d)
            self.saida = nn.Linear(d, fdim * patch * patch); nn.init.normal_(self.saida.weight, std=0.02); nn.init.zeros_(self.saida.bias)
        self.cor = nn.Sequential(nn.Linear(3, 64), nn.SiLU(), nn.Linear(64, 64), nn.SiLU(), nn.Linear(64, fdim))
        self.transp = nn.Parameter(torch.randn(fdim) * 0.02)
        self.register_buffer('cor_transp', torch.tensor([0., 0., 0., -1.]), persistent=False)   # sem criar tensor (e sincronizar) a cada passo

    def copias(self):
        """(embeddings (n, fdim), deslocamentos) das classes de cópia, depois de transparente + paleta."""
        if self.copia: return self.e_copia[None], [(0, 0)]
        if self.desloc: return self.e_desl, desl_lista(self.desloc)
        return None, []

    def _mapa(self, t, B, c_out=None):
        p, g = self.p, self.lado_dit // self.p
        c_out = self.fdim if c_out is None else c_out
        return t.reshape(B, g, g, c_out, p, p).permute(0, 3, 1, 4, 2, 5).reshape(B, c_out, self.lado_dit, self.lado_dit)

    def _patches_hi(self, x):
        B, C, H, W = x.shape; pf = self.escala * self.p; g = H // pf
        return x.reshape(B, C, g, pf, g, pf).permute(0, 2, 4, 1, 3, 5).reshape(B, g * g, C * pf * pf)

    def _mapa_hi(self, t, B, c_out):
        pf = self.escala * self.p; g = self.lado // pf
        return t.reshape(B, g, g, c_out, pf, pf).permute(0, 3, 1, 4, 2, 5).reshape(B, c_out, self.lado, self.lado)

    def forward(self, xt, src, t, d_src, d_tgt, tarefa, pal_rgb, pal_mask, vis=None, drop_cond=None, src2=None, pos_kf=None):
        """Devolve (logits (B, 1+K[+n], H, W), x0 previsto (B, 4, H, W) em [-1, 1], RGB pré-multiplicado).
        `drop_cond`: máscara bool (B,) para CFG; nas amostras marcadas, a entrada condicional vira transparente e
        os embeddings de direção/tarefa são zerados (mantém a paleta para o prior incondicional de sprite limpo).
        `src2`, `pos_kf`: keyframe final (B, 4, H, W) e posição relativa em (0, 1) quando `keyframes=True`."""
        B = xt.shape[0]
        src_in, vis_in = src, vis
        src_null = self.cor_transp.to(src.dtype).view(1, 4, 1, 1).expand_as(src)
        src2_in = (src2 if src2 is not None else src_null) if self.keyframes else None
        if drop_cond is not None:
            m4 = drop_cond[:, None, None, None]
            src_in = torch.where(m4, src_null, src)
            if self.keyframes:
                src2_in = torch.where(m4, src_null, src2_in)
            if self.vistas and vis is not None:
                vis_null = self.cor_transp.to(vis.dtype).repeat(4).view(1, 16, 1, 1).expand_as(vis)
                vis_in = torch.where(m4, vis_null, vis)
        ent = [xt, src_in, src_in.flip(3)] + ([src2_in] if self.keyframes else []) + ([vis_in] if self.vistas else [])
        x_in = torch.cat(ent, 1)
        if self.subpixel:
            s0 = self.stem_hi(x_in)
            h = self.entrada(self._patches_hi(torch.cat([x_in, s0], 1))) + self.pos
        elif self.escala == 2:
            s0 = self.stem_hi(x_in)
            h = self.entrada(self._patches(self.down(s0))) + self.pos
        else:
            s0 = None
            h = self.entrada(self._patches(x_in)) + self.pos
        c_cond = self.e_src(d_src) + self.e_tgt(d_tgt) + self.e_tar(tarefa)
        if self.keyframes:
            pkf = pos_kf if pos_kf is not None else torch.zeros(B, device=xt.device, dtype=t.dtype)
            c_kf = self.kf_mlp(emb_tempo(pkf, self.d))
            c_cond = c_cond + torch.where((tarefa == 2)[:, None], c_kf, torch.zeros_like(c_kf))
        if drop_cond is not None:
            c_cond = torch.where(drop_cond[:, None], torch.zeros_like(c_cond), c_cond)
        c = self.t_mlp(emb_tempo(t, self.d)) + c_cond
        h = self._blocos(h, c)
        s, e = self.ada_f(c)[:, None].chunk(2, -1)
        if self.subpixel:
            u_dit = self._mapa_hi(self.saida(self.nf(h) * (1 + e) + s), B, self.fdim)         # (B, fdim, H, W) direto por pixel
            sd, ed = self.ada_dec(c)[:, :, None, None].chunk(2, 1)
            u_ref = self.dec_gn(self.dec_in(torch.cat([u_dit, s0], 1))) * (1 + ed) + sd
            f = (u_dit + self.dec_out(u_ref)).float()                                         # (B, fdim, H, W)
        elif self.escala == 2:
            u = self._mapa(self.saida(self.nf(h) * (1 + e) + s), B, self.ch_conv)
            u = F.interpolate(u, scale_factor=2, mode='nearest')
            sd, ed = self.ada_dec(c)[:, :, None, None].chunk(2, 1)
            u = self.dec_gn(self.dec_in(torch.cat([u, s0], 1))) * (1 + ed) + sd
            f = self.dec_out(u).float()                                                       # (B, fdim, H, W)
        else:
            f = self._mapa(self.saida(self.nf(h) * (1 + e) + s), B).float()                   # (B, fdim, H, W)
        emb = torch.cat([self.transp[None, None].expand(B, 1, -1), self.cor(pal_rgb.float())], 1)   # (B, 1+K, fdim)
        logits = torch.einsum('bfhw,bkf->bkhw', f, emb) / math.sqrt(self.fdim)
        valido = torch.cat([torch.ones(B, 1, dtype=torch.bool, device=xt.device), pal_mask], 1)
        logits = logits.masked_fill(~valido[:, :, None, None], -1e4)
        cores = torch.cat([self.cor_transp.expand(B, 1, 4),
                           torch.cat([pal_rgb.float(), torch.ones_like(pal_rgb[..., :1]).float()], -1)], 1)   # (B, 1+K, 4)
        E, offs = self.copias(); kp = logits.shape[1]
        if E is not None:
            lc = torch.einsum('bfhw,nf->bnhw', f, E.float()) / math.sqrt(self.fdim)
            if self.desloc: lc = lc + self.b_desl.float()[None, :, None, None]
            logits = torch.cat([logits, lc], 1)
        p = logits.softmax(1)
        if self.st and self.training:
            # g06h: straight-through: o x0 do treino usa a cor do argmax (a da saída final); o gradiente passa pelo softmax
            p = F.one_hot(p.argmax(1), p.shape[1]).permute(0, 3, 1, 2).to(p.dtype) + p - p.detach()
        x0 = torch.einsum('bkhw,bkc->bchw', p[:, :kp], cores)
        for n, (dy, dx) in enumerate(offs):
            x0 = x0 + p[:, kp + n:kp + n + 1] * deslocar_src(src_in.float(), dy, dx)
        return logits, x0

def _modulo(m): return getattr(m, 'module', m)

def perda(modelo, x0, src, d_src, d_tgt, tarefa, pal_rgb, pal_mask, idx, reforco=0.25, peso_ce=1.0, idx_src=None, vis=None, ce_pow=0.0, p_cfg=0.0, peso_fg=0.0, src2=None, pos_kf=None):
    from pixely.gerador.modelo import amostrar_t
    t = amostrar_t(x0.shape[0], x0.device, reforco); eps = torch.randn_like(x0)
    xt = (1 - t)[:, None, None, None] * x0 + t[:, None, None, None] * eps
    drop_cond = (torch.rand(x0.shape[0], device=x0.device) < p_cfg) if p_cfg > 0 else None
    logits, x0p = modelo(xt, src, t, d_src, d_tgt, tarefa, pal_rgb, pal_mask, vis, drop_cond=drop_cond, src2=src2, pos_kf=pos_kf)
    tt = t.clamp(min=0.05)[:, None, None, None]
    vp, v = ((xt - x0p) / tt).float(), ((xt - x0) / tt).float()
    w_pix = None
    if peso_fg > 0:
        # g09 (128x128): reequilibra gradiente entre silhueta (+halo 2px) e fundo transparente sem alterar o ótimo da MSE
        fg_m = (x0[:, 3] > 0) | (src[:, 3] > 0)
        if src2 is not None: fg_m = fg_m | (src2[:, 3] > 0)
        fg = fg_m.float()[:, None]
        fg_dil = F.max_pool2d(fg, 5, stride=1, padding=2)[:, 0]
        w_pix = 1.0 + peso_fg * fg_dil
        w_pix = w_pix / w_pix.mean((1, 2), keepdim=True).clamp(min=1e-6)
        lv = (((vp - v) ** 2).mean(1) * w_pix).mean()
    else:
        lv = F.mse_loss(vp, v)
    _, offs = _modulo(modelo).copias()
    ok = idx != -100
    if offs:
        # várias classes certas onde o alvo repete a origem (deslocada): -log(p_idx + soma das p_copia certas)
        lp = logits.float().log_softmax(1); kp = lp.shape[1] - len(offs)
        termos = [lp.gather(1, idx.clamp(min=0)[:, None])[:, 0]]
        for n, (dy, dx) in enumerate(offs):
            certo = idx == deslocar(idx_src[:, None], dy, dx, -7)[:, 0]
            if drop_cond is not None: certo = certo & ~drop_cond[:, None, None]
            termos.append(torch.where(certo, lp[:, kp + n], torch.full_like(termos[0], -1e4)))
        nll = -torch.logsumexp(torch.stack(termos), 0)
    else:
        nll = F.cross_entropy(logits.float(), idx, ignore_index=-100, reduction='none')
    if ce_pow > 0:
        # pondera CE por (1 - t)^ce_pow: em ruído alto o fluxo (lv) decide a estrutura; perto de t=0 a CE fecha na paleta
        ok_f = ok.float() * (w_pix if w_pix is not None else 1.0)
        lce_b = (nll * ok_f).sum((1, 2)) / ok_f.sum((1, 2)).clamp(min=1.0)
        w_ce = (1.0 - t.float()).clamp(min=0.0) ** ce_pow
        lce = (lce_b * w_ce).mean()
    elif w_pix is not None:
        ok_f = ok.float() * w_pix
        lce = (nll * ok_f).sum() / ok_f.sum().clamp(min=1.0)
    else:
        lce = nll[ok].mean()
    return lv + peso_ce * lce, lv.detach(), lce.detach()

@torch.no_grad()
def gerar(modelo, src, src_u8, d_src, d_tgt, tarefa, passos=32, semente=0, pausa=None, vis=None, pal_u8=None, cfg=1.0, src2=None, src2_u8=None, pos_kf=None):
    """Euler de t = 1 a 0 com o x0 da mistura de paleta; no fim, argmax por pixel. Devolve RGBA uint8 (B, H, W, 4).
    `pausa(t_passo)`: chamada depois de cada passo (ciclo de trabalho da GPU na avaliação). `pal_u8`: de onde sai a
    paleta (g06g: origem + outras direções; keyframes: união de src + src2); sem ele, a origem. `cfg`: escala CFG."""
    import time
    if pal_u8 is None:
        pal_u8 = torch.cat([src_u8, src2_u8], 2) if src2_u8 is not None else src_u8
    cod, rgb, mask = paleta(pal_u8)
    g = torch.Generator(device=src.device).manual_seed(semente)
    x = torch.randn(src.shape, generator=g, device=src.device)
    ts = torch.linspace(1.0, 0.0, passos + 1, device=src.device)
    drop_all = torch.ones(src.shape[0], dtype=torch.bool, device=src.device) if cfg != 1.0 else None
    for i in range(passos):
        tp = time.time(); t, tn = ts[i], ts[i + 1]
        tb = t.expand(x.shape[0])
        with torch.autocast(device_type=src.device.type, dtype=torch.bfloat16, enabled=src.device.type == 'cuda'):
            logits, x0 = modelo(x, src, tb, d_src, d_tgt, tarefa, rgb, mask, vis, src2=src2, pos_kf=pos_kf)
            if cfg != 1.0:
                lu, x0u = modelo(x, src, tb, d_src, d_tgt, tarefa, rgb, mask, vis, drop_cond=drop_all, src2=src2, pos_kf=pos_kf)
        x0 = x0.float()
        if cfg != 1.0:
            x0 = (x0u.float() + cfg * (x0 - x0u.float())).clamp(-1.0, 1.0)
            logits = lu.float() + cfg * (logits.float() - lu.float())
        if tn > 0: x = x + (tn - t) * (x - x0) / t
        if pausa: pausa(tp)
    k = logits.float().argmax(1)                                                    # (B, H, W)
    _, offs = modelo.copias(); kp = logits.shape[1] - len(offs)
    copiar = k >= kp; n = (k - kp).clamp(min=0); k = torch.where(copiar, 0, k)
    B = k.shape[0]; out = torch.zeros(B, *k.shape[1:], 4, dtype=torch.uint8, device=src.device)
    c = cod.gather(1, (k - 1).clamp(min=0).reshape(B, -1)).reshape(k.shape)
    op = k > 0
    out[..., 0] = torch.where(op, (c >> 16) & 255, 0).to(torch.uint8); out[..., 1] = torch.where(op, (c >> 8) & 255, 0).to(torch.uint8)
    out[..., 2] = torch.where(op, c & 255, 0).to(torch.uint8); out[..., 3] = op.to(torch.uint8) * 255
    if offs and copiar.any():
        su = src_u8.to(out.device); su = torch.where(su[..., 3:] > 0, su, torch.zeros_like(su)); su[..., 3] = (su[..., 3] > 0).to(torch.uint8) * 255
        sc = su.permute(0, 3, 1, 2)                                                 # (B, 4, H, W)
        cand = torch.stack([deslocar(sc, dy, dx, 0) for dy, dx in offs], 1)         # (B, n, 4, H, W)
        esc = cand.gather(1, n[:, None, None].expand(-1, 1, 4, -1, -1))[:, 0].permute(0, 2, 3, 1)
        out = torch.where(copiar[..., None], esc, out)
    return out
