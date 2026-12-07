"""Teste ponta a ponta da Fase 2 da síntese 3D:
- 5 direções canônicas (s, sl, l, nl, n) em 96 px + espelhamento automático para 8 direções (so, o, no)
- normal map OpenGL (+X dir, +Y cima, +Z câmera) com inversão do canal R no espelhamento
- auditoria real pelo binário Go `bin/pixely checar --normal-map` em todas as 8 direções
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image

RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
sys.path.insert(0, os.path.join(RAIZ, 'treino'))
from pixely.sintese3d import pixelizar  # noqa: E402


def _cam_rot_elevacao(el_deg=35.0):
    """Mesma matriz mundo -> câmera de render.py para câmera ortográfica em elevação `el_deg`."""
    el = math.radians(el_deg)
    # Local +X = (1, 0, 0); +Y = (0, sin(el), cos(el)); +Z = (0, -cos(el), sin(el))
    return np.array([
        [1.0, 0.0, 0.0],
        [0.0, math.sin(el), math.cos(el)],
        [0.0, -math.cos(el), math.sin(el)],
    ], dtype=np.float32)


def _sintetizar_passes(H, W, cam_rot, yaw_deg):
    """Esfera 3D com ombro/asa assimétrica no espaço da câmera, devolvendo passagens no formato do Cycles."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx - W / 2.0) / (H * 0.42)
    v = -(yy - H / 2.0) / (H * 0.42)  # +Y para cima
    r2 = u * u + v * v
    m = r2 <= 1.0
    nz = np.sqrt(np.maximum(0.0, 1.0 - r2))
    # Normal no espaço da câmera -> converte para espaço do mundo via cam_rot.T
    n_cam = np.stack([u, v, nz], -1)
    n_world = np.einsum('ij,hwj->hwi', cam_rot.T, n_cam)
    n_world[~m] = 0.0

    # Albedo com variação por ângulo (simula frentes/costas/laterais distintas)
    yaw = math.radians(yaw_deg)
    alb = np.zeros((H, W, 3), np.float32)
    alb[m, 0] = np.clip(0.35 + 0.3 * math.cos(yaw) + 0.25 * u[m], 0.05, 0.95)
    alb[m, 1] = np.clip(0.45 + 0.2 * math.sin(yaw) + 0.20 * v[m], 0.05, 0.95)
    alb[m, 2] = np.clip(0.65 - 0.2 * math.cos(yaw), 0.05, 0.95)

    # Luz difusa (chave alto-esquerda na tela)
    l_dir = np.array([-0.5, 0.6, 0.62], np.float32); l_dir /= np.linalg.norm(l_dir)
    ndotl = np.clip((n_cam * l_dir).sum(-1), 0.0, 1.0)
    diff_dir = np.repeat((ndotl * m)[..., None], 3, -1).astype(np.float32)
    diff_ind = np.repeat((0.25 * m)[..., None], 3, -1).astype(np.float32)
    gloss = np.repeat(((ndotl ** 8) * m)[..., None], 3, -1).astype(np.float32)
    comb = np.zeros((H, W, 4), np.float32)
    comb[..., :3] = alb * (diff_dir + diff_ind)
    comb[..., 3] = m.astype(np.float32)
    return {
        'Combined': comb,
        'Diffuse Color': alb,
        'Diffuse Direct': diff_dir,
        'Diffuse Indirect': diff_ind,
        'Glossy Direct': gloss,
        'Glossy Color': np.ones_like(alb),
        'Normal': n_world.astype(np.float32),
    }


def test_sintese3d_5_direcoes_espelho_e_normal_map_opengl(tmp_path):
    rdir = tmp_path / 'render'
    pdir = tmp_path / 'pix'
    rdir.mkdir()
    W, H, sup = 96, 96, 2
    cam_rot = _cam_rot_elevacao(35.0)
    dirs5 = [('s', 0), ('sl', 45), ('l', 90), ('nl', 135), ('n', 180)]
    arquivos = []
    for nome, yaw in dirs5:
        arq = str(rdir / f'{nome}_00.npz')
        np.savez(arq, **_sintetizar_passes(H * sup, W * sup, cam_rot, yaw))
        arquivos.append({'dir': nome, 'quadro': 0, 'frame': 0, 'exr': arq})
    meta = {
        'modelo': 'esfera_teste.glb', 'anim': 'Idle', 'frames': [0], 'altura': 96,
        'W': W, 'H': H, 'super': sup, 'elevacao': 35.0, 'direcoes': '5', 'normal_map': True,
        'cam_rot': cam_rot.tolist(), 'arquivos': arquivos,
    }
    json.dump(meta, open(rdir / 'render.json', 'w'))

    info = pixelizar.main([str(rdir), str(pdir), '--cores', '36', '--espelhar-diagonais'])
    assert info['normal_map'] is True
    assert set(info['direcoes']) == {'s', 'sl', 'l', 'nl', 'n', 'no', 'o', 'so'}
    assert (pdir / 'folha.png').exists() and (pdir / 'folha_n.png').exists()

    # Verifica inversão exata do canal R ao espelhar sl -> so
    nm_sl = np.array(Image.open(pdir / 'sl_00_n.png'))
    nm_so = np.array(Image.open(pdir / 'so_00_n.png'))
    op = nm_so[..., 3] > 0
    assert op.any()
    assert np.array_equal(nm_so[op, 0], 255 - nm_sl[:, ::-1][op, 0])
    assert np.array_equal(nm_so[op, 1], nm_sl[:, ::-1][op, 1])
    assert np.array_equal(nm_so[op, 2], nm_sl[:, ::-1][op, 2])

    # Se o binário Go `bin/pixely` existir, audita TODAS as 8 direções com `checar --normal-map`
    pixely = os.path.join(RAIZ, 'bin', 'pixely')
    if os.path.exists(pixely):
        for d in info['direcoes']:
            alb = str(pdir / f'{d}_00.png')
            nm = str(pdir / f'{d}_00_n.png')
            r = subprocess.run([pixely, 'checar', alb, '--normal-map', nm], capture_output=True, text=True, check=True)
            rel = json.loads(r.stdout)
            assert rel['passa']['normal_map_valido'], f'{d}: {rel["normal_map"]}'
            assert not rel['normal_map']['chapado'], f'{d}: normal map chapado'
            assert rel['normal_map']['alfa_faltando'] == 0 and rel['normal_map']['alfa_sobrando'] == 0


def test_ler_normal_canais_separados_blender5(tmp_path):
    """Blender 5 grava a passagem Normal em canais separados Normal.X/Y/Z no EXR multicamada."""
    h, w = 8, 8
    nx = np.full((h, w), 0.1, np.float32)
    ny = np.full((h, w), -0.2, np.float32)
    nz = np.full((h, w), 0.9, np.float32)
    p = tmp_path / 'sample.npz'
    np.savez(p, **{'Normal.X': nx, 'Normal.Y': ny, 'Normal.Z': nz})
    out = pixelizar.ler(str(p))
    assert 'Normal' in out and out['Normal'].shape == (h, w, 3)
    assert np.allclose(out['Normal'][..., 0], nx)
    assert np.allclose(out['Normal'][..., 1], ny)
    assert np.allclose(out['Normal'][..., 2], nz)

