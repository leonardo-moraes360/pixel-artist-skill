"""Embedding de um modelo de visão pré-treinado (DINOv2-small, Apache-2.0) para o gosto aprendido.

O pixely enxerga higiene e o SSL aprendeu sobretudo paleta; o gosto do dono julga forma, legibilidade e anatomia. Um
backbone treinado em escala já representa forma e semântica. Pesos locais em pixely/raw_v4/modelos/dinov2-small (fora do
git; baixados de huggingface.co/facebook/dinov2-small).

Pré-processamento: desfaz ampliação inteira, compõe o alfa sobre cinza médio, amplia por fator INTEIRO (nearest) até
caber em 224×224 e centraliza; normalização do ImageNet. Vetor = [CLS, média dos patches] (2 × 384), normalizado L2.
"""
import os
import numpy as np
import torch

PADRAO = os.path.join(os.path.dirname(__file__), '..', '..', 'pixely', 'raw_v4', 'modelos', 'dinov2-small')
MEAN = np.array([0.485, 0.456, 0.406]); STD = np.array([0.229, 0.224, 0.225])

def _nativo(a):
    H, W = a.shape[:2]
    for k in (8, 6, 5, 4, 3, 2):
        if H % k or W % k: continue
        s = a[::k, ::k]
        if np.array_equal(np.repeat(np.repeat(s, k, 0), k, 1), a): return s
    return a

def preparar(a, lado=224):
    a = _nativo(a)
    al = a[..., 3:4] / 255.0
    rgb = a[..., :3] * al + 128 * (1 - al)
    H, W = rgb.shape[:2]; k = max(1, lado // max(H, W))
    if max(H, W) > lado:   # imagem grande: reduz por passo inteiro
        p = int(np.ceil(max(H, W) / lado)); rgb = rgb[::p, ::p]; H, W = rgb.shape[:2]; k = 1
    big = np.repeat(np.repeat(rgb, k, 0), k, 1)
    c = np.full((lado, lado, 3), 128.0); y0, x0 = (lado - big.shape[0]) // 2, (lado - big.shape[1]) // 2
    c[y0:y0 + big.shape[0], x0:x0 + big.shape[1]] = big
    x = (c / 255.0 - MEAN) / STD
    return torch.from_numpy(x.transpose(2, 0, 1).astype(np.float32))

def carregar(caminho=PADRAO):
    from transformers import AutoModel
    dev = torch.device('cuda' if torch.cuda.is_available() and os.environ.get('PIXELY_CPU') != '1' else 'cpu')
    m = AutoModel.from_pretrained(caminho).to(dev).eval()
    @torch.no_grad()
    def emb(a):
        h = m(pixel_values=preparar(a)[None].to(dev)).last_hidden_state[0]
        v = torch.cat([h[0], h[1:].mean(0)]).float().cpu().numpy()
        return v / (np.linalg.norm(v) + 1e-9)
    return emb
