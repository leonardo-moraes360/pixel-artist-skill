"""pixely v4: crawler do servidor oficial de add-ons do Wesnoth (add-ons.wesnoth.org / files.wesnoth.org).

Lê as páginas de índice das versões 1.20, 1.18, 1.16 e 1.14 (a versão mais nova de cada add-on vence), baixa o
.tar.bz2 e extrai só PNGs de `units/` e os arquivos de licença (COPYING, LICENSE, ART_LICENSE, *.license, README,
_info.cfg, *.pbl). Nada executável ou de som é extraído. O servidor não tem robots.txt (404 em 2026-11-30) e o
crawler faz 1 requisição por segundo, em sequência, retomando de onde parou.

Licença: a política do servidor exige conteúdo sob licença livre compatível com a GPL (mesmo critério do v3 para
os add-ons do GitHub). Arquivos que algum ART_LICENSE/*.license marca como NC/ND são removidos no build
(`fontes_extra._nc_nd_paths`).

Uso: python -m pixely.dataset.wesnoth_addons_fetch raw_v4/wes_addons
"""
import os, sys, re, json, time, hashlib, tarfile, io, html, urllib.request, urllib.error

UA = 'pixely-dataset-crawler/0.4 (pesquisa local; 1 req/s)'
VERSOES = ['1.20', '1.18', '1.16', '1.14']
MAX = 400 * 1024 * 1024
LIC = re.compile(r'(^|/)(copying[^/]*|licen[cs]e[^/]*|art_licen[cs]e[^/]*|[^/]*\.license|readme[^/]*|_info\.cfg|[^/]*\.pbl)$', re.I)
ROW = re.compile(r'<td class="addon-type">\s*([^<]+?)<div.*?<span hidden>([^<]+)</span>.*?href="(https://files\.wesnoth\.org/addons/[^"]+\.tar\.bz2)"'
                 r'.*?Version:</span>\s*([^<]*)<br/><span class="addon-meta-label">Author:</span>\s*([^<]*)</span>.*?<span hidden>(\d+)</span>.*?<span hidden>(\d+)</span>',
                 re.S)
_ult = [0.0]

def get(url):
    for t in range(4):
        espera = 1.0 - (time.time() - _ult[0])
        if espera > 0: time.sleep(espera)
        _ult[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=300) as r:
                if int(r.headers.get('Content-Length') or 0) > MAX: return None
                d = r.read(MAX + 1)
                return None if len(d) > MAX else d
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410): return None
            time.sleep(10 * (t + 1))
        except Exception:
            time.sleep(10 * (t + 1))
    return None

def main(out):
    os.makedirs(out, exist_ok=True); mp = os.path.join(out, 'manifest.json')
    man = json.load(open(mp)) if os.path.exists(mp) else {}
    for v in VERSOES:
        pg = get(f'https://add-ons.wesnoth.org/{v}/')
        if not pg: continue
        n = 0
        for tipo, nome, url, ver, autor, tam, data in ROW.findall(pg.decode('utf-8', 'replace')):
            nome = html.unescape(nome).strip(); n += 1
            if nome in man and man[nome].get('serie') != v: continue     # versão mais nova já registrada
            if nome not in man:
                man[nome] = {'nome': nome, 'tipo': tipo.strip(), 'url': url, 'versao_addon': html.unescape(ver).strip(),
                             'autor': html.unescape(autor).strip(), 'bytes': int(tam), 'data': int(data), 'serie': v}
        print(v, n, 'add-ons; manifest', len(man), flush=True)
    json.dump(man, open(mp, 'w'), indent=0)
    feitos = 0
    for nome, m in sorted(man.items()):
        if m.get('sha256') or m.get('erro'): continue
        if m['bytes'] > MAX: m['erro'] = 'grande'; continue
        if m['tipo'] == 'MP Map Pack': continue          # só mapas, sem unidades
        d = get(m['url'])
        if d is None: m['erro'] = 'download'; continue
        m['sha256'] = hashlib.sha256(d).hexdigest()
        dest = os.path.join(out, 'wes_' + re.sub(r'[^A-Za-z0-9_.-]', '_', nome))
        npng = 0
        try:
            with tarfile.open(fileobj=io.BytesIO(d), mode='r:bz2') as tf:
                for ti in tf.getmembers():
                    if not ti.isfile() or ti.name.startswith('/') or '..' in ti.name.split('/'): continue
                    low = ti.name.lower()
                    png_unit = low.endswith('.png') and '/units/' in '/' + low
                    if not (png_unit or LIC.search(low)) or ti.size > 20 * 1024 * 1024: continue
                    alvo = os.path.join(dest, ti.name)
                    os.makedirs(os.path.dirname(alvo), exist_ok=True)
                    with open(alvo, 'wb') as fh: fh.write(tf.extractfile(ti).read())
                    npng += png_unit
        except (tarfile.TarError, EOFError, OSError) as e:
            m['erro'] = 'tar: ' + str(e)[:80]; continue
        m['pngs'] = npng; m['pasta'] = os.path.basename(dest); feitos += 1
        if feitos % 20 == 0:
            json.dump(man, open(mp, 'w'), indent=0); print(feitos, nome, npng, flush=True)
    json.dump(man, open(mp, 'w'), indent=0)
    print('baixados', feitos, 'pngs', sum(m.get('pngs', 0) for m in man.values()))

if __name__ == '__main__':
    main(sys.argv[1])
