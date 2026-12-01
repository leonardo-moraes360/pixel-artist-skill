"""pixely v4: crawler do ContentDB do Luanti (content.luanti.org).

Fase 1 (`lista`): lê a API pública (lista de pacotes e o detalhe de cada um) e grava `manifest.json` com licença de
código, `media_license`, `ai_disclosure`, release e repositório.
Fase 2 (`baixa`): baixa o zip da release só dos pacotes cuja `media_license` está na lista permitida do pixely (ver PERMITIDA) e cujo `ai_disclosure` não é GENERATED. Extrai apenas PNGs e arquivos de
licença/créditos (nada executável) e grava o sha256 do zip.

O ContentDB não tem cláusula contra acesso automatizado (termos, API e robots.txt lidos em 2026-11-30). O crawler é
sequencial, com 1 requisição por segundo, e retoma de onde parou.

Uso: python -m pixely.dataset.contentdb_fetch lista raw_v4/contentdb
     python -m pixely.dataset.contentdb_fetch baixa raw_v4/contentdb
"""
import os, sys, re, json, time, hashlib, zipfile, io, threading, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

API = 'https://content.luanti.org'
UA = 'pixely-dataset-crawler/0.4 (pesquisa local; 1 req/s)'
# Lista do v3 (CC0, CC BY, CC BY-SA, OGA-BY, GPL) + ampliação aprovada pelo dono em 2026-11-30: permissivas (MIT,
# Unlicense, 0BSD, WTFPL, Apache, BSD, Zlib, ISC), copyleft LGPL/AGPL/EUPL/MPL e 'Other (Free/Open)' (o ContentDB só aceita
# licença livre). Todas permitem uso, modificação e redistribuição. NC/ND ficam fora: os pesos são usados em jogos comerciais.
PERMITIDA = re.compile(r'^(CC0-1\.0|CC-BY-(SA-)?[234]\.0|OGA-BY-3\.0|(L|A)?GPL-[23]\.[01](-only|-or-later)?|MIT|The Unlicense|0BSD|WTFPL|Apache-2\.0|BSD-[23]-Clause|EUPL-1\.[12]|Zlib|ISC|MPL-2\.0|Other \(Free/Open\))$')
MAX_ZIP = 300 * 1024 * 1024
TEXTO = re.compile(r'(licen[cs]e|copying|credits?|readme|attribution|authors?)[^/]*\.(txt|md)?$', re.I)
_loc = threading.local()
N_CONEXOES = 3       # cada conexão espera >= 1 s entre requisições: no máximo ~3 req/s no total

def get(url, binario=False, tentativas=4):
    for t in range(tentativas):
        ult = getattr(_loc, 'ult', 0.0)
        espera = 1.0 - (time.time() - ult)
        if espera > 0: time.sleep(espera)
        _loc.ult = time.time()
        try:
            req = urllib.request.Request(url, headers={'User-Agent': UA})
            with urllib.request.urlopen(req, timeout=120) as r:
                n = int(r.headers.get('Content-Length') or 0)
                if binario and n > MAX_ZIP: return None
                d = r.read(MAX_ZIP + 1)
                if binario and len(d) > MAX_ZIP: return None
                return d if binario else json.loads(d)
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410): return None
            if e.code == 429: time.sleep(30 * (t + 1)); continue
            time.sleep(5 * (t + 1))
        except Exception:
            time.sleep(5 * (t + 1))
    return None

def lista(out):
    os.makedirs(out, exist_ok=True); mp = os.path.join(out, 'manifest.json')
    man = json.load(open(mp)) if os.path.exists(mp) else {}
    pk = get(API + '/api/packages/?type=mod&type=game&type=txp')
    print('pacotes', len(pk), flush=True)
    falta = [f"{p['author']}/{p['name']}" for p in pk if not (f"{p['author']}/{p['name']}" in man and man[f"{p['author']}/{p['name']}"].get('release') == p.get('release'))]
    def um(k):
        d = get(f"{API}/api/packages/{k}/")
        return k, d
    with ThreadPoolExecutor(N_CONEXOES) as ex:
        for i, (k, d) in enumerate(ex.map(um, falta)):
            if not d: continue
            man[k] = {c: d.get(c) for c in ('author', 'name', 'type', 'title', 'license', 'media_license', 'ai_disclosure', 'release',
                                            'repo', 'url', 'maintainers', 'tags', 'state')}
            if i % 200 == 0:
                json.dump(man, open(mp, 'w'), indent=0); print(i, len(falta), k, flush=True)
    json.dump(man, open(mp, 'w'), indent=0)
    ok = [k for k, v in man.items() if aceito(v)]
    print('manifest', len(man), 'aceitos', len(ok))

def aceito(v):
    return bool(PERMITIDA.match(v.get('media_license') or '')) and v.get('ai_disclosure') != 'GENERATED' and v.get('state') == 'APPROVED'

def baixa(out):
    mp = os.path.join(out, 'manifest.json'); man = json.load(open(mp))
    feitos = 0
    fila = [k for k, v in sorted(man.items()) if aceito(v) and not (v.get('sha256') and v.get('baixado_release') == v.get('release'))]
    print('a baixar', len(fila), flush=True)
    def um(k):
        u = man[k]['url']
        return k, get(u if u.startswith('http') else API + u, binario=True)
    ex = ThreadPoolExecutor(N_CONEXOES)
    for k, z in ex.map(um, fila):
        v = man[k]; dest = os.path.join(out, 'pkg', k.replace('/', '__'))
        if z is None: v['erro'] = 'download'; continue
        v['sha256'] = hashlib.sha256(z).hexdigest(); v['baixado_release'] = v.get('release')
        n = 0
        try:
            with zipfile.ZipFile(io.BytesIO(z)) as zf:
                for info in zf.infolist():
                    nome = info.filename
                    if info.is_dir() or '..' in nome or nome.startswith('/'): continue
                    base = os.path.basename(nome)
                    if not (nome.lower().endswith('.png') or TEXTO.match(base)): continue
                    if info.file_size > 20 * 1024 * 1024: continue
                    alvo = os.path.join(dest, nome)
                    os.makedirs(os.path.dirname(alvo), exist_ok=True)
                    with open(alvo, 'wb') as fh: fh.write(zf.read(info))
                    n += nome.lower().endswith('.png')
        except zipfile.BadZipFile:
            v['erro'] = 'zip'; continue
        v['pngs'] = n; v.pop('erro', None); feitos += 1
        if feitos % 25 == 0:
            json.dump(man, open(mp, 'w'), indent=0); print(feitos, k, n, flush=True)
    json.dump(man, open(mp, 'w'), indent=0)
    print('baixados', feitos, 'pngs', sum(v.get('pngs', 0) for v in man.values()))

if __name__ == '__main__':
    {'lista': lista, 'baixa': baixa}[sys.argv[1]](sys.argv[2])
