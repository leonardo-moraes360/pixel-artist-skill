"""Testes unitários das melhorias de dataset (Passos 1–5):
- `build_critico_v06.normalizar_modo` (escala de 4 níveis: chibi, estilizado, realista, hiper_realista)
- `critico.train.modos_from` e `cond_de` com `estilizado` nativo
- `pares_ia.paleta_comum_oklab` e `checar_azimute` (detecção de rotação 90° e L/R inconsistente)
- `sintese3d.lote.pix_cor` com `cores_sorteio` adaptativo por entrada
"""
import argparse, os, sys
import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(RAIZ, 'treino'))
sys.path.insert(0, os.path.join(RAIZ, 'experiments', 'ia_sintetico'))

from pixely.dataset.build_critico_v06 import normalizar_modo  # noqa: E402
from pixely.sintese3d import lote  # noqa: E402
import pares_ia  # noqa: E402


def test_normalizar_modo_4_niveis():
    assert normalizar_modo({'fonte': 'v6_wesnoth_core', 'modo': 'chibi', 'h': '54'}) == 'realista'
    assert normalizar_modo({'fonte': 'v6_eliza_compose', 'modo': 'chibi', 'h': '56'}) == 'estilizado'
    assert normalizar_modo({'fonte': 'lpc_v3', 'modo': 'realista', 'h': '56'}) == 'estilizado'
    assert normalizar_modo({'fonte': 'stendhal', 'modo': 'chibi', 'h': '48'}) == 'chibi'
    assert normalizar_modo({'fonte': 'wesnoth_addons', 'modo': 'hiper_realista', 'h': '72'}) == 'hiper_realista'
    assert normalizar_modo({'fonte': 'oga', 'modo': 'chibi', 'h': '24'}) == 'chibi'
    assert normalizar_modo({'fonte': 'oga', 'modo': 'chibi', 'h': '64'}) == 'estilizado'


def test_pix_cor_adaptativo_por_entrada():
    a = argparse.Namespace(clarear=1.8, saturar=1.3, cores_sorteio=[20, 36])
    out_oga = lote.pix_cor('oga_archer_walk_96', a, {'cores_sorteio': [36, 84]})
    nc = int(out_oga[out_oga.index('--cores') + 1])
    assert 36 <= nc <= 84
    out_def = lote.pix_cor('kaykit_knight_walk_96', a, {})
    nc2 = int(out_def[out_def.index('--cores') + 1])
    assert 20 <= nc2 <= 36


def test_paleta_comum_oklab_respeita_teto():
    rng = np.random.default_rng(42)
    v1 = np.zeros((16, 16, 4), np.uint8)
    v2 = np.zeros((16, 16, 4), np.uint8)
    v1[2:14, 2:14, :3] = rng.integers(0, 256, size=(12, 12, 3), dtype=np.uint8)
    v1[2:14, 2:14, 3] = 255
    v2[2:14, 2:14, :3] = rng.integers(0, 256, size=(12, 12, 3), dtype=np.uint8)
    v2[2:14, 2:14, 3] = 255
    q1, q2 = pares_ia.paleta_comum_oklab([v1, v2], 16)
    all_rgb = np.concatenate([q1[q1[..., 3] > 0][:, :3], q2[q2[..., 3] > 0][:, :3]])
    assert len(np.unique(all_rgb, axis=0)) <= 16


def test_checar_azimute_detecta_rot90_e_normal():
    # Turnaround normal: frente/costas largos e diferentes; esq/dir estreitos e espelhados
    frente = np.zeros((40, 32, 4), np.uint8); frente[:, :, :3] = (200, 120, 80); frente[:, :, 3] = 255
    costas = np.zeros((40, 32, 4), np.uint8); costas[:, :, :3] = (40, 60, 180); costas[:, :, 3] = 255
    esq = np.zeros((40, 20, 4), np.uint8); esq[:, :10, :3] = (180, 100, 60); esq[:, 10:, :3] = (50, 70, 170); esq[:, :, 3] = 255
    dir_ = esq[:, ::-1].copy()
    assert pares_ia.checar_azimute({'frente': frente, 'costas': costas, 'esquerda': esq, 'direita': dir_}) is None
    # Rotacionado 90°: frente/costas recebem os perfis estreitos espelhados e esq/dir recebem frente/costas largos
    assert pares_ia.checar_azimute({'frente': esq, 'costas': dir_, 'esquerda': frente, 'direita': costas}) == 'azimute_rot90'
