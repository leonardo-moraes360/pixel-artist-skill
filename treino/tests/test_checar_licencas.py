import csv
import gzip
import importlib.util
import pathlib
import tempfile
import unittest

SCRIPT = pathlib.Path(__file__).resolve().parents[1] / "scripts" / "checar_licencas.py"
spec = importlib.util.spec_from_file_location("checar_licencas", SCRIPT)
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)


def _item(**kwargs):
    base = {
        "id": "000001",
        "licenca": "CC0-1.0",
        "autoria": "Autor Teste",
        "url": "https://example.org/item",
        "split": "treino",
        "sintetico": "0",
        "origem_sintetica": "",
    }
    base.update(kwargs)
    return base


class TestChecarLicencas(unittest.TestCase):
    def test_item_valido_real(self):
        self.assertIsNone(mod.validar_item(_item(), versao=7))

    def test_rejeita_nc_nd(self):
        self.assertEqual(mod.validar_item(_item(licenca="CC-BY-NC-SA 4.0"), versao=7), "NC/ND")
        self.assertEqual(mod.validar_item(_item(licenca="CC-BY-ND 4.0"), versao=7), "NC/ND")

    def test_sintetico_render3d_ok_em_treino(self):
        self.assertIsNone(
            mod.validar_item(_item(sintetico="1", origem_sintetica="render3d", split="treino"), versao=6)
        )

    def test_sintetico_rejeitado_em_validacao_e_teste(self):
        for sp in ("val", "validacao", "teste", "test"):
            m = mod.validar_item(_item(sintetico="1", origem_sintetica="render3d", split=sp), versao=8)
            self.assertIsNotNone(m)
            self.assertIn("split de avaliação", m)

    def test_sintetico_ia_bloqueado_ate_v7_e_permitido_no_v8(self):
        r = _item(licenca="Apache-2.0", sintetico="1", origem_sintetica="ia:flux.1-schnell@1.0", split="treino")
        self.assertIn("não permitido", mod.validar_item(r, versao=7))
        self.assertIsNone(mod.validar_item(r, versao=8))

    def test_sintetico_origem_invalida_ou_vazando(self):
        self.assertIsNotNone(mod.validar_item(_item(sintetico="1", origem_sintetica="ia:sem_versao"), versao=8))
        self.assertIsNotNone(mod.validar_item(_item(sintetico="0", origem_sintetica="render3d"), versao=8))

    def test_prefere_metadata_gz_sobre_csv_antigo(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = pathlib.Path(tmp) / "v7"
            p.mkdir()
            # csv antigo com licença inválida
            with open(p / "metadata.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(_item().keys()))
                w.writeheader()
                w.writerow(_item(licenca="Other (Free/Open)"))
            # csv.gz versionado limpo
            with gzip.open(p / "metadata.csv.gz", "wt", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(_item().keys()))
                w.writeheader()
                w.writerow(_item(licenca="CC0-1.0"))
            self.assertEqual(mod.main([str(p)]), 0)


if __name__ == "__main__":
    unittest.main()
