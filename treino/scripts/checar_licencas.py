"""Confere as colunas de licença e proveniência sintética dos datasets: toda licença na lista permitida, nada NC ou ND,
autoria e URL preenchidas, e salvaguardas de `sintetico=1` (origem registrada, fora de val/teste, IA só a partir do v8).
Sai com erro listando os itens fora da regra.

Uso: python treino/scripts/checar_licencas.py datasets/v1 datasets/v2 ...
"""
import collections
import csv
import gzip
import os
import re
import sys

PERMITIDAS = re.compile(
    r'^(?:The )?(CC0|CC[- ]?BY(?:[- ]SA)?|OGA[- ]BY|L?A?GPL|GPL|MIT|Unlicense|0BSD|WTFPL|Apache|BSD|Zlib|ISC|EUPL|MPL|OpenRAIL)\b',
    re.I,
)
PROIBIDAS = re.compile(r'\bN[CD]\b|NonCommercial|NoDerivatives', re.I)
ORIGEM_SINTETICA = re.compile(r'^(?:render3d(?::.*)?|ia:[^@\s]+@.+)$')
SPLITS_AVALIACAO = {'val', 'validacao', 'teste', 'test'}


def _versao_dataset(pasta):
    m = re.search(r'v(\d+)', os.path.basename(os.path.normpath(pasta)))
    return int(m.group(1)) if m else None


def linhas(pasta):
    pgz = os.path.join(pasta, 'metadata.csv.gz')
    p = os.path.join(pasta, 'metadata.csv')
    if os.path.exists(pgz):
        f = gzip.open(pgz, 'rt', encoding='utf-8', newline='')
    else:
        f = open(p, newline='', encoding='utf-8')
    with f:
        yield from csv.DictReader(f)


def validar_item(r, versao=None):
    lic = (r.get('licenca') or '').strip()
    if not lic:
        return 'licença vazia'
    if PROIBIDAS.search(lic):
        return 'NC/ND'
    if not all(PERMITIDAS.match(t.strip()) for t in lic.split(';') if t.strip()):
        return f'fora da lista: {lic}'
    if not (r.get('autoria') or '').strip():
        return 'autoria vazia'
    if not (r.get('url') or '').strip():
        return 'url vazia'

    sint = (r.get('sintetico') or '').strip()
    origem = (r.get('origem_sintetica') or '').strip()
    split = (r.get('split') or '').strip().lower()
    if sint == '1':
        if not origem or not ORIGEM_SINTETICA.match(origem):
            return f'origem_sintetica inválida: {origem or "(vazia)"}'
        if split in SPLITS_AVALIACAO:
            return f'sintético em split de avaliação ({split})'
        if origem.startswith('ia:') and versao is not None and versao <= 7:
            return f'sintético de IA não permitido em v{versao}'
    elif origem:
        return f'origem_sintetica preenchida sem sintetico=1 ({origem})'
    return None


def main(pastas):
    erros = collections.Counter()
    exemplos = {}
    total = 0
    for pasta in pastas:
        versao = _versao_dataset(pasta)
        for r in linhas(pasta):
            total += 1
            motivo = validar_item(r, versao=versao)
            if motivo:
                k = (os.path.basename(os.path.normpath(pasta)), motivo)
                erros[k] += 1
                exemplos.setdefault(k, r.get('id'))
    for (v, m), n in sorted(erros.items()):
        print(f'{v}: {n} itens com {m} (ex.: id {exemplos[(v, m)]})')
    print(f'{total} itens conferidos, {sum(erros.values())} fora da regra')
    return 1 if erros else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
