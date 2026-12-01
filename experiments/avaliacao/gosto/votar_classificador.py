#!/usr/bin/env python3
"""Votador do classificador ('gosto aprendido').

Vota os itens pendentes do classificador usando features do pixely (mesmo
cálculo de experiments/avaliacao/gosto/treinar.py). NUNCA lê votos do dono: consulta
apenas pendentes('classificador:<nome do run>').

Uso:
  pixely/.venv/bin/python -I experiments/avaliacao/gosto/votar_classificador.py --run pixely/runs_v4/w64 [--modelo experiments/avaliacao/gosto/modelo_<run>.npz]
"""
import argparse
import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / 'pixely'))

import numpy as np
import torch
from PIL import Image

import banco
import treinar


def features_para_imagem(path, models, defeitos):
    """Mesmo cálculo de extract() em treinar.py, para UMA imagem."""
    mc, nc, mk, nk = models
    raw = np.array(Image.open(path).convert('RGBA'))
    a = treinar.preprocess(raw, mc)
    ps = treinar.windows(a, mc)
    embs = []
    with torch.no_grad():
        for i in range(0, len(ps), 512):
            x = torch.stack([treinar.to_tensor(p) for p in ps[i:i + 512]]).to(treinar.DEV)
            embs.append(nc.features(x).cpu())
        emb_c = torch.cat(embs).mean(0).numpy()
        emb_k = nk.features(treinar.to_tensor(treinar.fit_canvas(a))[None].to(treinar.DEV)).cpu().numpy()[0]
    out = treinar.score(models, raw)
    probs = np.array([out['defeitos'][d] for d in defeitos], dtype=np.float32)
    return np.concatenate([emb_c, emb_k, probs])


def prob_limpo(models, raw):
    """Probabilidade de 'limpo' do pixely (score() de predict.py; no multirrótulo, P(nenhum defeito))."""
    return float(treinar.score(models, raw)['defeitos']['limpo'])


def nota_de_prob(p):
    """Quartis: 0.25/0.5/0.75 -> notas 0..3."""
    if p < 0.25:
        return 0
    if p < 0.5:
        return 1
    if p < 0.75:
        return 2
    return 3


def carregar_modelo(caminho):
    d = np.load(caminho)
    return {k: d[k] for k in ('mu', 'sd', 'centro', 'V', 'w')}


def prob_modelo(modelo, X):
    """Probabilidade da regressão logística salva por treinar.py: padroniza, centraliza e projeta no PCA (se houver)."""
    X_s = (X - modelo['mu']) / modelo['sd']
    V = modelo['V']
    X_p = (X_s - modelo['centro']) @ V.T if V.size else X_s
    z = X_p @ modelo['w'][:-1] + modelo['w'][-1]
    return float(1.0 / (1.0 + np.exp(-z)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--modelo', default=None)
    ap.add_argument('--dino', action='store_true', help='features = embedding DINOv2 + probabilidades do pixely (use com --modelo modelo_<run>_banco_dino.npz)')
    ap.add_argument('--votante', default=None, help="nome do votante (padrão: 'classificador:<nome do run>')")
    a = ap.parse_args()

    run_name = os.path.basename(os.path.normpath(a.run))
    votante = a.votante or f'classificador:{run_name}'

    modelo = None
    if a.modelo and os.path.exists(a.modelo):
        modelo = carregar_modelo(a.modelo)
        print(f'modelo: {a.modelo}', file=sys.stderr)
    else:
        print('sem modelo: usando probabilidade de limpo do pixely', file=sys.stderr)

    pendentes = banco.pendentes(votante)
    if not pendentes:
        print(f'0 itens votados ({votante}): nenhum pendente')
        return

    models = treinar.load_run(a.run)
    dino_emb = None
    if a.dino:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import dino; dino_emb = dino.carregar()
    mc = models[0]
    defeitos = list(mc.get('defeitos') or treinar.C.DEFEITOS)
    imagens = banco._dados() / 'imagens'

    votados = 0
    for it in pendentes:
        path = imagens / it['asset']
        try:
            if modelo is not None and dino_emb is not None:   # mesmo vetor de treinar.py --dino: [DINOv2, probabilidades]
                raw = np.array(Image.open(path).convert('RGBA'))
                out = treinar.score(models, raw)
                X = np.concatenate([dino_emb(raw), np.array([out['defeitos'][d] for d in defeitos], dtype=np.float32)])
                p = prob_modelo(modelo, X)
            elif modelo is not None:
                X = features_para_imagem(path, models, defeitos)
                p = prob_modelo(modelo, X)
            else:
                raw = np.array(Image.open(path).convert('RGBA'))
                p = prob_limpo(models, raw)
            nota = nota_de_prob(p)
            banco.votar(it['id'], votante, nota)
            votados += 1
        except Exception as e:
            print(f'aviso: falha no item {it["id"]}: {e}', file=sys.stderr)
    print(f'{votados} itens votados ({votante})')


if __name__ == '__main__':
    main()
