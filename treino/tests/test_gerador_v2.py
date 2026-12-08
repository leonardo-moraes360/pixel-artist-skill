"""Testes do Gerador v2: 96x96 / 128x128 híbrido (escala=2), 8 direções e interpolação de keyframes + export ONNX."""
import numpy as np
import pytest


def test_gerador_v2_keyframes_96_e_128():
    torch = pytest.importorskip('torch')
    from pixely.gerador import modelo as M, modelo_paleta as MP, treinar as T

    for lado in (96, 128):
        rede = MP.GeradorPaleta(lado=lado, patch=2, d=32, camadas=2, cab=4, fdim=16, n_dirs=8, escala=2, ch_conv=16, keyframes=True)
        # Cria acervo sintético esparso com 2 personagens, 8 direções, 4 quadros
        rng = np.random.default_rng(42)
        quadros = np.zeros((2 * 8 * 4, lado, lado, 4), np.uint8)
        mapa = np.arange(2 * 8 * 4, dtype=np.int32).reshape(2, 8, 4)
        disp = np.ones((2, 8, 4), bool)
        for q in range(len(quadros)):
            y0, x0 = lado // 3, lado // 3
            quadros[q, y0:y0 + 16, x0:x0 + 12, :3] = rng.integers(30, 220, size=(1, 1, 3), dtype=np.uint8)
            quadros[q, y0:y0 + 16, x0:x0 + 12, 3] = 255
        acervo = T.Acervo(quadros, mapa)
        kf = T.tuplas_kf(disp, np.array([0, 1]))
        assert len(kf) == 2 * 8 * 4  # C(4,3) = 4 triplas por (personagem, direção)

        # Fluxo de treino + passo de perda (CPU para teste rápido e determinístico)
        dev_orig = T.DEV
        try:
            T.DEV = torch.device('cpu')
            fg = T.FluxoGPU2(acervo, disp, np.array([0, 0]), np.array([0, 1]), lote=4, semente=1, p_prox=0.25, keyframes=True, p_kf=0.5)
            fg.cru = True
            fg.aum_cor = True
            x0, src, ds, dt, ta, tu, su, src2, s2u, pos_kf = fg.lote_()
            assert x0.shape == (4, 4, lado, lado)
            assert src2.shape == (4, 4, lado, lado)
            assert pos_kf.shape == (4,)
            pal = torch.cat([su, s2u], 2)
            cod, prgb, pmask = MP.paleta(pal)
            idx = MP.indices(cod, pmask, tu)
            l, lv, lce = MP.perda(rede, x0, src, ds, dt, ta, prgb, pmask, idx, ce_pow=2.0, peso_ce=0.5, p_cfg=0.25, peso_fg=3.0, src2=src2, pos_kf=pos_kf)
            assert torch.isfinite(l) and l.item() > 0
            l.backward()

            pares = T.conjunto_fixo2(acervo, disp, np.array([0, 1]), n=6, semente=7, p_prox=0.25, keyframes=True, p_kf=0.5)
            assert len(pares) == 6 and len(pares[0]) == 8
            resumo, ex = T.avaliar(rede, pares, passos=2, lote=3, cfg=1.4)
            assert 'gerador/todas' in resumo
            assert any(k.startswith('gerador/interpolar_keyframes') for k in resumo)
        finally:
            T.DEV = dev_orig


def test_exportar_gerador_v2_onnx_keyframes_e_8dirs(tmp_path):
    torch = pytest.importorskip('torch')
    ort = pytest.importorskip('onnxruntime')
    from pixely import exportar
    from pixely.gerador import modelo_paleta as MP, onnx_ref

    lado = 96
    rede = MP.GeradorPaleta(lado=lado, patch=2, d=32, camadas=1, cab=4, fdim=16, n_dirs=8, escala=2, ch_conv=16, keyframes=True).eval()
    onnx_path = str(tmp_path / 'gerador.onnx')
    exportar.exportar_gerador(rede, onnx_path, com_cfg=True)

    sess = ort.InferenceSession(onnx_path, providers=['CPUExecutionProvider'])
    nomes_ent = [i.name for i in sess.get_inputs()]
    assert nomes_ent == ['xt', 'src', 'src2', 't', 'pos', 'ds', 'dt', 'ta', 'pal', 'pm', 'dc']

    src = np.zeros((lado, lado, 4), np.uint8)
    src[30:70, 35:60] = [180, 90, 40, 255]
    src2 = np.zeros((lado, lado, 4), np.uint8)
    src2[32:72, 37:62] = [60, 140, 200, 255]
    ruido = np.random.default_rng(0).standard_normal((1, 4, lado, lado)).astype(np.float32)

    out_dir = onnx_ref.gerar(sess, src, 'costas_direita', 'frente_esquerda', 'direcao', 2, ruido, True, recorte=False, usa_cfg=True, cfg=1.4, lado=lado, n_dirs=8, usa_kf=True)
    assert out_dir.shape == (lado, lado, 4)

    out_kf = onnx_ref.gerar(sess, src, 'frente_direita', 'frente_direita', 'interpolar_keyframes', 2, ruido, True, recorte=False, usa_cfg=True, cfg=1.4, lado=lado, n_dirs=8, usa_kf=True, src2=src2, pos_kf=0.5)
    assert out_kf.shape == (lado, lado, 4)


def test_gerador_v2_subpixel_128_onnx(tmp_path):
    torch = pytest.importorskip('torch')
    ort = pytest.importorskip('onnxruntime')
    from pixely import exportar
    from pixely.gerador import modelo_paleta as MP, onnx_ref

    lado = 128
    rede = MP.GeradorPaleta(lado=lado, patch=2, d=32, camadas=1, cab=4, fdim=16, n_dirs=8, escala=2, ch_conv=16, keyframes=True, subpixel=True).eval()
    onnx_path = str(tmp_path / 'gerador_sub.onnx')
    exportar.exportar_gerador(rede, onnx_path, com_cfg=True)
    sess = ort.InferenceSession(onnx_path, providers=['CPUExecutionProvider'])
    src = np.zeros((lado, lado, 4), np.uint8)
    src[40:90, 45:80] = [200, 100, 50, 255]
    ruido = np.random.default_rng(1).standard_normal((1, 4, lado, lado)).astype(np.float32)
    out = onnx_ref.gerar(sess, src, 'frente', 'costas_direita', 'direcao', 2, ruido, True, recorte=False, usa_cfg=True, cfg=1.4, lado=lado, n_dirs=8, usa_kf=True)
    assert out.shape == (lado, lado, 4)
