import numpy as np
from pixely.comum.imagem import native_scale, to_array, place_native, fit_canvas, hue_rotate


def sprite(h=6, w=4):
    rng = np.random.default_rng(0)
    a = rng.integers(0, 256, (h, w, 4), dtype=np.uint8)
    a[..., 3] = 255
    return a


def test_native_scale_desfaz_ampliacao_inteira():
    a = sprite()
    assert native_scale(a) == 1
    assert native_scale(np.repeat(np.repeat(a, 3, 0), 3, 1)) == 3


def test_to_array_premultiplica_e_zera_transparente():
    a = sprite()
    a[0, 0, 3] = 0
    x = to_array(a)
    assert x.shape == (4, 6, 4) and x.dtype == np.float32
    assert np.all(x[:3, 0, 0] == 0) and x[3, 0, 0] == 0
    assert x[:3].min() >= -1 and x[:3].max() <= 1


def test_place_native_centraliza_sem_reescalar():
    a = sprite()
    c = place_native(a, 64)
    ys, xs = np.nonzero(c[..., 3])
    assert (ys.min(), ys.max(), xs.min(), xs.max()) == (29, 34, 30, 33)


def test_fit_canvas_fator_inteiro():
    c = fit_canvas(sprite(), 64)
    ys, xs = np.nonzero(c[..., 3])
    assert ys.max() - ys.min() + 1 == 60  # 6 px x 10


def test_hue_rotate_preserva_alfa_e_cinza():
    a = sprite()
    a[1, 1, :3] = 128
    b = hue_rotate(a, 0.06)
    assert np.array_equal(a[..., 3], b[..., 3])
    assert np.array_equal(b[1, 1, :3], [128, 128, 128])
