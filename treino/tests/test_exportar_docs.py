"""Testes de geração de documentos de licença e atribuições em `pixely.exportar`."""
import pytest


def test_exportar_documentos_inclui_v6s(tmp_path):
    pytest.importorskip('torch')
    pytest.importorskip('onnx')
    pytest.importorskip('onnxruntime')
    from pixely import exportar

    exportar.documentos(str(tmp_path), 'v4', 'v6,v6s', ger='g08c')
    atrib = (tmp_path / 'ATRIBUICOES.md').read_text(encoding='utf-8')
    lic = (tmp_path / 'LICENCAS.md').read_text(encoding='utf-8')
    for marcador in ('<!-- v4 -->', '<!-- v6 -->', '<!-- v6s -->', 'v6_render3d'):
        assert marcador in atrib
    for trecho in ('datasets/v4', 'datasets/v6', 'datasets/v6s', 'g08c'):
        assert trecho in lic
