"""Confere as colunas de licença dos datasets: toda licença na lista permitida (política do v4/v5), nada NC ou ND, e
autoria e URL preenchidas. Sai com erro listando os itens fora da regra.

Uso: python treino/scripts/checar_licencas.py datasets/v1 datasets/v2 ...
"""
import csv, gzip, os, re, sys, collections

PERMITIDAS = re.compile(
    r'^(?:The )?(CC0|CC[- ]?BY(?:[- ]SA)?|OGA[- ]BY|L?A?GPL|GPL|MIT|Unlicense|0BSD|WTFPL|Apache|BSD|Zlib|ISC|EUPL|MPL)\b', re.I)
PROIBIDAS = re.compile(r'\bN[CD]\b|NonCommercial|NoDerivatives', re.I)

def linhas(pasta):
    p = os.path.join(pasta, 'metadata.csv')
    f = open(p, newline='') if os.path.exists(p) else gzip.open(p + '.gz', 'rt', encoding='utf-8', newline='')
    with f:
        yield from csv.DictReader(f)

def main(pastas):
    erros = collections.Counter(); exemplos = {}
    total = 0
    for pasta in pastas:
        for r in linhas(pasta):
            total += 1
            lic = (r.get('licenca') or '').strip()
            motivo = None
            if not lic:
                motivo = 'licença vazia'
            elif PROIBIDAS.search(lic):
                motivo = 'NC/ND'
            elif not all(PERMITIDAS.match(t.strip()) for t in lic.split(';') if t.strip()):
                motivo = f'fora da lista: {lic}'
            elif not (r.get('autoria') or '').strip():
                motivo = 'autoria vazia'
            elif not (r.get('url') or '').strip():
                motivo = 'url vazia'
            if motivo:
                k = (os.path.basename(pasta), motivo)
                erros[k] += 1
                exemplos.setdefault(k, r.get('id'))
    for (v, m), n in sorted(erros.items()):
        print(f'{v}: {n} itens com {m} (ex.: id {exemplos[(v, m)]})')
    print(f'{total} itens conferidos, {sum(erros.values())} fora da regra')
    return 1 if erros else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
