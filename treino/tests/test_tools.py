import importlib.util
import pathlib
import tempfile
import unittest

try:
    import numpy as np
    from PIL import Image
    TEM_DEPS = True
except ImportError:
    TEM_DEPS = False

TOOLS = pathlib.Path(__file__).resolve().parents[2] / "plugins" / "pixel-artist" / "skills" / "pixel-artist" / "tools"


def _carregar(nome):
    spec = importlib.util.spec_from_file_location(nome, TOOLS / f"{nome}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@unittest.skipUnless(TEM_DEPS, "requer numpy e Pillow")
class TestFerramentasSkill(unittest.TestCase):
    def test_normalizar_recupera_grade_4x(self):
        norm = _carregar("normalizar")
        a = np.zeros((6, 8, 4), dtype=np.uint8)
        cores = [(23, 16, 15, 255), (200, 120, 80, 255), (90, 150, 210, 255)]
        for y in range(6):
            for x in range(8):
                a[y, x] = cores[(x + y) % len(cores)]
        amp = np.repeat(np.repeat(a, 4, axis=0), 4, axis=1)
        with tempfile.TemporaryDirectory() as tmp:
            entrada = pathlib.Path(tmp) / "in.png"
            saida = pathlib.Path(tmp) / "out.png"
            Image.fromarray(amp, "RGBA").save(entrada)
            r = norm.main([str(entrada), str(saida), "--paleta", "#17100f,#c87850,#5a96d2", "--json"])
            self.assertEqual(r["nativo"], [8, 6])
            self.assertEqual(r["cores"], 3)
            self.assertGreater(r["confianca_grade"], 0.5)

    def test_planos_mede_contraste_foco(self):
        planos = _carregar("planos")
        rgb = np.zeros((40, 60, 3), dtype=np.uint8)
        rgb[:10] = [160, 190, 230]
        rgb[10:25] = [120, 130, 140]
        rgb[25:, ::2] = [40, 90, 30]
        rgb[25:, 1::2] = [210, 190, 60]
        m_frente = np.zeros((40, 60), dtype=bool)
        m_frente[30:] = True
        m_fundo = np.zeros((40, 60), dtype=bool)
        m_fundo[10:25] = True
        F = planos.medir(rgb, m_frente)
        B = planos.medir(rgb, m_fundo)
        self.assertGreater(F["contraste"], B["contraste"])
        self.assertGreater(F["detalhe"], B["detalhe"])


if __name__ == "__main__":
    unittest.main()
