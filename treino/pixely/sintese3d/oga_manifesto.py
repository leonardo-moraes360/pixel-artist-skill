"""Síntese 3D (proposta): manifesto dos modelos do OpenGameArt baixados À MÃO pelo dono.

O `robots.txt` do OpenGameArt bloqueia crawlers de IA. Por isso este script **não acessa a rede**: ele só lê o que o
dono salvou. Para cada item, uma pasta com a página do item (`pagina.html`, salva pelo navegador) e os arquivos
baixados:

    sintese3d_local/oga/<nome-do-item>/
        pagina.html  (ou o .html que o navegador salvou, se for o único da pasta)
        <zip ou arquivos do modelo>

Da página saem título, URL canônica, autores, data de envio, licenças, texto de atribuição, tags e descrição. Se o
pacote traz `License.txt` (Kenney), a licença, a autoria e a data vêm dele. Zips
são abertos numa subpasta `_extraido/`, sem sobrescrever e recusando caminhos que saiam da pasta.

Cada item recebe um status:
- `aceito`: licença da política, modelo 3D num formato que o `render.py` lê (.glb, .gltf, .fbx, .blend), e nenhum
  sinal de exclusão.
- `recusado`: sem `pagina.html`, licença fora da política (NC, ND ou desconhecida), animação do Mixamo, termo contra
  IA/treino, arte gerada por IA, ou sem modelo 3D.
- `revisar`: campo que não deu para ler, formato ainda não suportado (`.dae`, `.obj`), download incompleto, ou sinal fraco
  (fan art, "ripped", nome de franquia). O dono confere à mão.

Com várias licenças na página (por exemplo "CC-BY 3.0, CC-BY-SA 3.0, GPL 3.0"), vale a menos restritiva da lista:
CC0 > OGA-BY / CC-BY > CC-BY-SA > GPL/LGPL.

Saída: `<pasta>/manifesto.csv` e `manifesto.json` (uma linha por item, com `licenca`, `autoria` e `url` prontos para o
`montar.py`).

Uso: python treino/pixely/sintese3d/oga_manifesto.py sintese3d_local/oga
"""
import os, re, csv, sys, json, html, zipfile, argparse
from html.parser import HTMLParser

FORMATOS_OK = {'.glb', '.gltf', '.fbx', '.blend'}
FORMATOS_REVISAR = {'.dae', '.obj', '.3ds', '.x', '.b3d', '.iqm', '.md5mesh', '.ms3d'}

# nome da licença na página -> (SPDX, ordem de preferência; menor = menos restritiva)
LICENCAS = [
    (r'\bcc0\b|public domain dedication', 'CC0-1.0', 0),
    (r'\boga-by\s*3\.0\b', 'OGA-BY-3.0', 1),
    (r'\bcc-by\s*4\.0\b', 'CC-BY-4.0', 1), (r'\bcc-by\s*3\.0\b', 'CC-BY-3.0', 1), (r'\bcc-by\s*2\.5\b', 'CC-BY-2.5', 1),
    (r'\bcc-by-sa\s*4\.0\b', 'CC-BY-SA-4.0', 2), (r'\bcc-by-sa\s*3\.0\b', 'CC-BY-SA-3.0', 2),
    (r'\bgpl\s*3\.0\b', 'GPL-3.0', 3), (r'\bgpl\s*2\.0\b', 'GPL-2.0', 3),
    (r'\blgpl\s*3\.0\b', 'LGPL-3.0', 3), (r'\blgpl\s*2\.1\b', 'LGPL-2.1', 3),
]
PROIBIDAS = r'\bnc\b|non-?commercial|\bnd\b|no-?deriv'
SINAIS_RECUSA = {
    'mixamo': r'mixamo',
    'termo contra IA': r'\bno\s+ai\b|not\s+(?:for|to be used (?:for|in))\s+(?:ai|machine learning|training)|'
                       r'\bai\s+training\b.{0,40}(?:not|prohibit|forbid)|(?:not|prohibit|forbid).{0,40}\bai\s+training\b|'
                       r'\btdm\b|text and data mining',
    'gerado por IA': r'ai[- ]generated|generated (?:with|by|using) (?:ai|midjourney|stable diffusion|dall-?e)|'
                     r'midjourney|stable diffusion|dall-?e|meshy|tripo(?:sr|3d)?\b|luma genie',
}
SINAIS_REVISAR = {
    'possível ripagem ou fan art': r'\bripped\b|\brip(?:ped)? from\b|fan[- ]?art|extracted from',
    'franquia de terceiros': r'pok[eé]mon|mario|zelda|sonic|minecraft|final fantasy|star wars|marvel|disney|naruto',
}

class Pagina(HTMLParser):
    """Coleta texto por campo do Drupal do OGA (`field-name-...`) e alguns metadados do <head>."""
    def __init__(self):
        super().__init__(); self.pilha = []; self.campos = {}; self.links = {}; self.meta = {}; self.titulo = ''; self._t = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs); cls = a.get('class') or ''
        m = re.search(r'field-name-([\w-]+)', cls)
        if tag == 'title': self._t = True
        if tag == 'link' and a.get('rel') in ('canonical', 'shortlink') and a.get('href'): self.meta.setdefault(a['rel'], a['href'])
        if tag == 'meta' and a.get('property') == 'og:url' and a.get('content'): self.meta.setdefault('og:url', a['content'])
        if tag in ('br', 'img', 'meta', 'link', 'input', 'hr'):
            if tag == 'br' and self.pilha: self._add(' ')
            return
        self.pilha.append((tag, m.group(1) if m else None))
        if tag == 'a' and a.get('href'):
            for _, campo in self.pilha:
                if campo: self.links.setdefault(campo, []).append(a['href'])
    def handle_endtag(self, tag):
        if tag == 'title': self._t = False
        for i in range(len(self.pilha) - 1, -1, -1):
            if self.pilha[i][0] == tag: del self.pilha[i:]; break
    def _add(self, txt):
        for _, campo in self.pilha:
            if campo: self.campos[campo] = self.campos.get(campo, '') + txt
    def handle_data(self, d):
        if self._t: self.titulo += d
        self._add(d + ' ')                                 # blocos separados: 'CC-BY 3.0' 'GPL 3.0' não grudam

def limpa(t): return re.sub(r'\s+', ' ', html.unescape(t or '')).strip()

def campo(p, *nomes):
    """Texto do primeiro campo que existir, sem o rótulo do Drupal ("Author:", "License(s):" ...)."""
    for n in nomes:
        for k, v in p.campos.items():
            if k == n or k.startswith(n): return re.sub(r'^[A-Za-z()/ ]{1,40}:\s*', '', limpa(v))
    return ''

def ler_pagina(caminho):
    p = Pagina(); p.feed(open(caminho, encoding='utf-8', errors='replace').read())
    lic_txt = campo(p, 'field-art-licenses', 'field-license')
    lic_links = ' '.join(p.links.get('field-art-licenses', []))
    autores = campo(p, 'author-submitter', 'field-art-attribution-author', 'field-author')
    data = campo(p, 'post-date', 'field-date')
    m = re.search(r'([A-Z][a-z]+ \d{1,2}, \d{4})', data); data = m.group(1) if m else data
    url = p.meta.get('canonical') or p.meta.get('og:url') or p.meta.get('shortlink') or ''
    return {
        'titulo': limpa(re.sub(r'\s*\|\s*OpenGameArt\.org\s*$', '', p.titulo)),
        'url': url, 'autores': autores, 'data': data,
        'licencas_pagina': limpa(lic_txt + ' ' + lic_links),
        'atribuicao': campo(p, 'field-copyright-notice', 'field-attribution'),
        'tipo': campo(p, 'field-art-type'), 'tags': campo(p, 'field-art-tags'),
        'descricao': campo(p, 'body'),
    }

def escolher_licenca(txt):
    achadas = sorted({(ordem, spdx) for rx, spdx, ordem in LICENCAS if re.search(rx, txt, re.I)})
    proibida = bool(re.search(PROIBIDAS, re.sub(r'https?://\S+', '', txt), re.I))
    return [s for _, s in achadas], proibida

def achar_pagina(pasta):
    """`pagina.html` ou o único .html que o navegador salvou ("<título> _ OpenGameArt.org.html")."""
    if os.path.exists(os.path.join(pasta, 'pagina.html')): return os.path.join(pasta, 'pagina.html')
    hs = [a for a in os.listdir(pasta) if a.lower().endswith(('.html', '.htm'))]
    if len(hs) > 1: hs = [a for a in hs if 'opengameart' in a.lower()] or hs    # várias páginas salvas: vale a do OGA
    return os.path.join(pasta, hs[0]) if len(hs) == 1 else None

def _seguro(dest, nomes):
    for n in nomes:
        alvo = os.path.realpath(os.path.join(dest, n))
        if not alvo.startswith(os.path.realpath(dest) + os.sep): raise ValueError(f'caminho fora da pasta: {n}')

def licenca_do_pacote(pasta):
    """Lê License.txt/LICENSE.txt de dentro do pacote (formato do Kenney: 'Created/distributed by ...', 'Creation date:',
    'License: (Creative Commons Zero, CC0)'). Devolve só os campos achados."""
    for raiz_, _, arqs in os.walk(pasta):
        for a in arqs:
            if re.fullmatch(r'licen[cs]e(\.txt|\.md)?', a, re.I):
                t = open(os.path.join(raiz_, a), encoding='utf-8', errors='replace').read(); out = {}
                m = re.search(r'License:\s*\(?([^\n)]+)', t); out['licencas_pagina'] = limpa(m.group(1)) if m else limpa(t[:300])
                m = re.search(r'(?:Created/distributed|Created|Made) by\s+([^\n]+)', t, re.I)
                if m: out['autores'] = limpa(m.group(1))
                m = re.search(r'Creation date:\s*([^\n]+)', t, re.I)
                if m: out['data'] = limpa(m.group(1))
                return out
    return {}

def extrair_zips(pasta):
    """Abre .zip e .7z em `_extraido/<pacote>/`, sem sobrescrever e recusando caminhos fora da pasta (zip slip)."""
    erros = []
    for nome in sorted(os.listdir(pasta)):
        ext = os.path.splitext(nome)[1].lower()
        if ext not in ('.zip', '.7z'): continue
        dest = os.path.join(pasta, '_extraido', os.path.splitext(nome)[0])
        if os.path.isdir(dest): continue
        try:
            if ext == '.zip':
                with zipfile.ZipFile(os.path.join(pasta, nome)) as z: _seguro(dest, z.namelist()); z.extractall(dest)
            else:
                import py7zr
                with py7zr.SevenZipFile(os.path.join(pasta, nome)) as z: _seguro(dest, z.getnames()); z.extractall(dest)
        except Exception as e: erros.append(f'{nome}: {e}')
    return erros

def modelos(pasta):
    out = []
    for raiz, _, arqs in os.walk(pasta):
        for a in arqs:
            ext = os.path.splitext(a)[1].lower()
            if ext in FORMATOS_OK | FORMATOS_REVISAR: out.append(os.path.relpath(os.path.join(raiz, a), pasta))
    return sorted(out)

def avaliar(pasta):
    item = {'pasta': os.path.basename(pasta.rstrip('/'))}; motivos, revisar = [], []
    pag = achar_pagina(pasta)
    if not pag:
        return item | {'status': 'recusado', 'motivo': 'sem a página .html do item (licença e autoria não verificáveis)'}
    item |= ler_pagina(pag)
    erros_pre = extrair_zips(pasta)
    lic_txt = licenca_do_pacote(pasta)                      # packs que trazem License.txt (Kenney): vale o arquivo do pacote
    if lic_txt:
        for k, v in lic_txt.items():
            if not item.get(k) or k == 'licencas_pagina': item[k] = v
    lics, proibida = escolher_licenca(item['licencas_pagina'])
    item['licenca'] = lics[0] if lics else ''
    if proibida and not lics: motivos.append('licença NC/ND')
    elif not lics: motivos.append(f"licença fora da política ou não lida: '{item['licencas_pagina'] or '?'}'")
    texto = ' '.join(item.get(k, '') for k in ('titulo', 'descricao', 'tags', 'atribuicao'))
    for nome, rx in SINAIS_RECUSA.items():
        if re.search(rx, texto, re.I): motivos.append(nome)
    for nome, rx in SINAIS_REVISAR.items():
        if re.search(rx, texto, re.I): revisar.append(nome)
    for k, rot in (('url', 'URL'), ('autores', 'autoria')):           # data é só registro: o sintético está isento do corte de 2023
        if not item.get(k): revisar.append(f'{rot} não lida')
    erros = erros_pre + extrair_zips(pasta)
    if erros: revisar.append('pacote: ' + '; '.join(erros))
    parciais = [a for a in os.listdir(pasta) if a.endswith(('.crdownload', '.part', '.download'))]
    if parciais: revisar.append('download incompleto: ' + ', '.join(parciais))
    ms = modelos(pasta); item['modelos'] = ';'.join(ms)
    ok = [m for m in ms if os.path.splitext(m)[1].lower() in FORMATOS_OK]
    item['modelo'] = ok[0] if ok else ''
    if not ms: motivos.append('sem modelo 3D')
    elif not ok: revisar.append('formato ainda não suportado: ' + ', '.join(sorted({os.path.splitext(m)[1].lower() for m in ms})))
    item['autoria'] = '; '.join(x for x in (item.get('autores', ''), item.get('atribuicao', '')) if x)
    item['status'] = 'recusado' if motivos else ('revisar' if revisar else 'aceito')
    item['motivo'] = '; '.join(motivos + revisar)
    return item

COLS = ['pasta', 'status', 'motivo', 'titulo', 'url', 'autoria', 'data', 'licenca', 'licencas_pagina', 'modelo', 'modelos', 'tags']

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('pasta'); a = ap.parse_args()
    itens = [avaliar(os.path.join(a.pasta, d)) for d in sorted(os.listdir(a.pasta)) if os.path.isdir(os.path.join(a.pasta, d)) and not d.startswith(('.', '_'))]
    with open(os.path.join(a.pasta, 'manifesto.csv'), 'w', newline='') as fh:
        wr = csv.DictWriter(fh, COLS, extrasaction='ignore'); wr.writeheader(); wr.writerows(itens)
    json.dump(itens, open(os.path.join(a.pasta, 'manifesto.json'), 'w'), indent=1, ensure_ascii=False)
    cont = {s: sum(i['status'] == s for i in itens) for s in ('aceito', 'revisar', 'recusado')}
    print(json.dumps(cont, ensure_ascii=False))
    for i in itens:
        if i['status'] != 'aceito': print(f"{i['status']:9} {i['pasta']}: {i['motivo']}")

if __name__ == '__main__':
    main()
