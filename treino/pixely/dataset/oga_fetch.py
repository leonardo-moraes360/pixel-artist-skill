"""Baixa pacotes do OpenGameArt com licença compatível, registrando licença, autoria, URL e sha256 de cada arquivo.

Uso: python -m pixely.dataset.oga_fetch <lista.txt> <raw_v3/oga> [--dry]
lista.txt: um slug por linha (https://opengameart.org/content/<slug>), '#' comenta.
Aceita só pacotes cujas licenças (todas as listadas na página) estejam em PERMITIDAS; NC/ND/desconhecida = recusa.
Grava <out>/manifest.json; um arquivo já baixado com o mesmo sha256 não é baixado de novo.
Arquivos aceitos: .png .zip .gif (zip é extraído para <slug>/x/, só imagens/txt; nada é executado).
"""
import os, sys, re, json, hashlib, html, time, zipfile, urllib.request, urllib.parse

PERMITIDAS = {'CC0', 'CC-BY 3.0', 'CC-BY 4.0', 'CC-BY-SA 3.0', 'CC-BY-SA 4.0', 'OGA-BY 3.0', 'OGA-BY 4.0', 'GPL 2.0', 'GPL 3.0',
              'CC-BY 3.0+', 'OGA-BY 3.0+', 'CC-BY-SA 3.0+', 'LGPL 2.1', 'LGPL 3.0'}
UA = {'User-Agent': 'pixely-dataset-fetch/0.3'}
EXT_OK = ('.png', '.zip', '.gif')

def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r: return r.read()

def parse(page):
    t = page.decode('utf-8', 'replace')
    lic = re.findall(r"<div class='license-name'>([^<]+)</div>", t)
    title = re.search(r'<h1[^>]*>([^<]+)</h1>', t) or re.search(r'<title>([^<|]+)', t)
    au = re.search(r'field-name-author-submitter.*?<a [^>]*>([^<]+)</a>', t, re.S)
    attrib = re.search(r'field-name-field-art-attribution.*?field-item[^>]*>(.*?)</div>', t, re.S)
    date = re.search(r'field-name-author-submitter.*?(\w+day, \w+ \d+, \d{4})', t, re.S)
    files = []
    for blk in re.findall(r'field-name-field-art-files.*?</div></div></div>', t, re.S):
        files += re.findall(r'href="(https://opengameart.org/sites/default/files/[^"]+)"', blk)
    return {'licencas': [html.unescape(x).strip() for x in lic], 'titulo': html.unescape(title.group(1)).strip() if title else '',
            'autor': html.unescape(au.group(1)).strip() if au else '', 'data': date.group(1) if date else '',
            'atribuicao': re.sub(r'<[^>]+>', ' ', html.unescape(attrib.group(1))).strip()[:1500] if attrib else '',
            'arquivos': sorted(set(files))}

def main():
    lista, out = sys.argv[1], sys.argv[2]; dry = '--dry' in sys.argv
    os.makedirs(out, exist_ok=True)
    mpath = os.path.join(out, 'manifest.json')
    man = json.load(open(mpath)) if os.path.exists(mpath) else {}
    for line in open(lista):
        slug = line.split('#')[0].strip()
        if not slug: continue
        url = 'https://opengameart.org/content/' + slug
        try: info = parse(get(url))
        except Exception as e: print('ERRO', slug, e); continue
        ok = bool(info['licencas']) and all(l in PERMITIDAS for l in info['licencas'])
        info.update({'url': url, 'aceito': ok})
        print(('OK ' if ok else 'NAO'), slug, info['licencas'], info['autor'], len(info['arquivos']), info['titulo'][:60])
        if dry or not ok:
            man[slug] = {**man.get(slug, {}), **info}; continue
        d = os.path.join(out, slug); os.makedirs(d, exist_ok=True); info['sha256'] = {}
        for f in info['arquivos']:
            name = urllib.parse.unquote(f.rsplit('/', 1)[1])
            if not name.lower().endswith(EXT_OK): continue
            p = os.path.join(d, name)
            if not os.path.exists(p):
                data = get(f); open(p, 'wb').write(data); time.sleep(0.5)
            info['sha256'][name] = hashlib.sha256(open(p, 'rb').read()).hexdigest()
            if name.lower().endswith('.zip'):
                xd = os.path.join(d, 'x', name[:-4])
                if not os.path.isdir(xd):
                    with zipfile.ZipFile(p) as z:
                        for m in z.infolist():
                            n = m.filename
                            if m.is_dir() or '..' in n or n.startswith('/'): continue
                            if not n.lower().endswith(('.png', '.gif', '.txt', '.md', '.tmx', '.tsx', '.json')): continue
                            dst = os.path.join(xd, n); os.makedirs(os.path.dirname(dst), exist_ok=True)
                            open(dst, 'wb').write(z.read(m))
        man[slug] = info; json.dump(man, open(mpath, 'w'), ensure_ascii=False, indent=1)
        time.sleep(3)
    json.dump(man, open(mpath, 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
