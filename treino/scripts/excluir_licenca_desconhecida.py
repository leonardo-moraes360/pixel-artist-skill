"""Remove dos metadados de um dataset os itens com licença fora da política (ex.: "Other (Free/Open)" do ContentDB),
atualiza o summary.json e grava a lista de ids removidos em `REMOVIDOS_LICENCA.txt` (para tirar as imagens dos
pacotes publicados). Rodado uma vez em 2026-12-01 nos datasets v4 e v5 (53 itens em cada).

Uso: python treino/scripts/excluir_licenca_desconhecida.py datasets/v4 datasets/v5
"""
import csv, gzip, io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from checar_licencas import PERMITIDAS, PROIBIDAS  # noqa: E402

def ok(lic):
    return lic and not PROIBIDAS.search(lic) and all(PERMITIDAS.match(t.strip()) for t in lic.split(';') if t.strip())

for pasta in sys.argv[1:]:
    gz = os.path.join(pasta, 'metadata.csv.gz')
    with gzip.open(gz, 'rt', encoding='utf-8', newline='') as f:
        r = csv.DictReader(f); campos = r.fieldnames; linhas = list(r)
    fica = [x for x in linhas if ok(x['licenca'])]; sai = [x for x in linhas if not ok(x['licenca'])]
    buf = io.StringIO(); w = csv.DictWriter(buf, fieldnames=campos, lineterminator='\n'); w.writeheader(); w.writerows(fica)
    with gzip.GzipFile(gz, 'wb', mtime=0) as f: f.write(buf.getvalue().encode('utf-8'))
    open(os.path.join(pasta, 'REMOVIDOS_LICENCA.txt'), 'w').write(
        '# itens removidos em 2026-12-01: licença fora da política (não redistribuídos)\n' +
        ''.join(f"{x['id']}\t{x['fonte']}\t{x['licenca']}\t{x['url']}\n" for x in sai))
    sp = os.path.join(pasta, 'summary.json'); s = json.load(open(sp))
    s['total'] = len(fica); s['removidos_licenca'] = len(sai)
    for x in sai:
        if x['fonte'] in s.get('fonte', {}): s['fonte'][x['fonte']] -= 1
    json.dump(s, open(sp, 'w'), ensure_ascii=False, indent=1)
    print(pasta, 'removidos', len(sai), 'ficam', len(fica))
