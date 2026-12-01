"""pixely v5: crawler do Wikimedia Commons para pixel art com licença por arquivo.

O robots.txt do Commons (lido em 2026-11-30) libera para robôs genéricos só as páginas de artigo (`/wiki/...`) e
bloqueia `/w/` (inclusive `/w/api.php`) e `/api/`: "Friendly, low-speed bots are welcome viewing article pages, but
not dynamically-generated pages". Por isso este crawler NÃO usa a API: lê só `/wiki/Category:...` (primeira página
de cada categoria, até 200 arquivos e 200 subcategorias; a paginação é `/w/index.php`, bloqueada) e `/wiki/File:...`
(licença nos blocos `licensetpl`, autor, histórico de upload e categorias), e baixa o arquivo de
upload.wikimedia.org (robots.txt só bloqueia `/wikipedia/commons/archive/`). Uma conexão, >= 1 s entre requisições.

Fases:
  categorias <out>   BFS a partir de RAIZES (profundidade <= PROF), sem as categorias de FORA_CAT; grava cats.json
  arquivos <out>     lista os File: das categorias (cats.json) em arquivos.json
  baixa <out>        lê a página de cada arquivo, aplica os filtros e baixa os aceitos para <out>/img; grava manifest.json

Filtros do `baixa`: PNG ou GIF; licença normalizada pela política do pixely (`fontes_v5.lic_norm`; domínio público,
GFDL sozinha, "Attribution" genérica, NC e ND ficam fora); PRIMEIRO upload anterior a 2023-01-01 (regra do v5
contra arte gerada por IA); nenhuma categoria de IA; até 4096 px por lado.

Uso: python3 -I commons_fetch.py categorias raw_v5/commons   (depois arquivos e baixa)
"""
import os, sys, re, json, time, html, hashlib, urllib.request, urllib.error, urllib.parse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fontes_v5 import lic_norm

BASE = 'https://commons.wikimedia.org/wiki/'
# contato aprovado pelo dono (2026-11-30): só o link público do repositório, nada pessoal. upload.wikimedia.org
# devolve 429 a robô sem contato no User-Agent.
UA = 'pixely-dataset-crawler/0.5 (+https://github.com/leonardo-moraes360/pixel-artist-skill; pesquisa local, 1 req/s)'
RAIZES = ['Category:Art_at_pixel_scale', 'Category:Animated_pixel_art', 'Category:Pixel_art_by_subject', 'Category:Pixel_art_by_style',
          'Category:Pixel_art_by_color_depth', 'Category:Pixel_art_icons', 'Category:Video_game_sprites', 'Category:Sprites_(computer_graphics)',
          'Category:Isometric_pixel_art', 'Category:Pixel_art_characters', 'Category:Pixel_art_animals', 'Category:Pixel_art_landscapes',
          'Category:Tilesets', 'Category:Tile-based_video_games_graphics']
PROF = 4
FORA_CAT = re.compile(r'ai-generated|artificial[_ ]intelligence|midjourney|stable[_ ]diffusion|dall-e|dall%c2%b7e|generative|neural|'
                      r'photograph|svg|jpg|jpeg|vector|logos?\b|_logo|wplace|place_\(|r/place|reddit|screenshot|aseprite|pixelorama|'
                      r'tic-80|picotron|pixels$|digital_art$|digital_art_by|the_arts|uses_of_wikidata|category_redirects|hidden_categories|'
                      r'that_should_use|user_|users_|maintenance|license|licen%c3%a7|cc-|gfdl|pd-|self-published|wikimedia|wikipedia|'
                      r'flags?\b|_flag|coats_of_arms|maps?\b|diagrams?|charts?|fonts?\b|typefaces?|text|letters|qr_code|emojis?_by|'
                      r'i-mode|patterns_|pre-rendered|super_mario|vvvvvv|broforce|lode_runner|tomodachi|photographs|cross-stitch|bead|mosaic|lego|minecraft|street_art|xeri', re.I)
IA = re.compile(r'ai-generated|ai_generated|artificial intelligence|midjourney|stable diffusion|dall-e|dall·e|generated with|'
                r'made with ai|created with ai|generative', re.I)
CORTE = '2023-01-01'
# subcategoria só entra na busca se o nome indicar pixel art / sprite (evita sair do tema por categorias genéricas)
TEMA = re.compile(r'pixel|sprite|tileset|tiles?_|8-bit|16-bit|1-bit|isometric|dither|aliased|low-res|lowres|rpg_icons', re.I)
# arquivo descartado se alguma categoria dele indicar render 3D ou personagem/jogo comercial de terceiros
EXCLUI = re.compile(r'pre-rendered|rendered|3d|super mario|nintendo|pok[eé]mon|vvvvvv|broforce|lode runner|tomodachi|\bsega\b|sonic|capcom|konami|'
                    r'minecraft|wplace|r/place|fan art|fanart|trademark|logos?\b', re.I)
_ult = [0.0]
# upload.wikimedia.org devolve 429 a robô sem contato no User-Agent ("contact noc@wikimedia.org"), e as miniaturas
# oferecidas como alternativa são reamostradas (inúteis para pixel art). No primeiro 429 o crawler para de baixar e só
# registra a ficha de cada arquivo (motivo 'aceito_sem_download'), para baixar depois com um User-Agent com contato.
SO_PAGINAS = [os.environ.get('PIXELY_COMMONS_SO_PAGINAS') == '1']

def get(url, binario=False, tentativas=4):
    for t in range(tentativas):
        espera = 1.0 - (time.time() - _ult[0])
        if espera > 0: time.sleep(espera)
        _ult[0] = time.time()
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={'User-Agent': UA}), timeout=120) as r:
                d = r.read(60 * 1024 * 1024 + 1)
                if len(d) > 60 * 1024 * 1024: return None
                return d if binario else d.decode('utf-8', 'replace')
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410): return None
            if e.code == 429:
                ra = e.headers.get('Retry-After') if e.headers else None
                if 'upload.wikimedia.org' in url and t == tentativas - 1: return 429
                time.sleep(min(int(ra) if ra and ra.isdigit() else 60 * (t + 1), 900)); continue
            time.sleep(30 * (t + 1) if e.code == 429 else 5 * (t + 1))
        except Exception:
            time.sleep(5 * (t + 1))
    return None

def _pagina(titulo): return BASE + urllib.parse.quote(titulo.replace(' ', '_'), safe=':_()%,-.\'')

def categorias(out):
    os.makedirs(out, exist_ok=True); mp = os.path.join(out, 'cats.json')
    cats = json.load(open(mp)) if os.path.exists(mp) else {}
    fila = [(c, 0) for c in RAIZES if c not in cats]
    while fila:
        c, d = fila.pop(0)
        if c in cats: continue
        t = get(_pagina(urllib.parse.unquote(c)))
        if t is None: cats[c] = {'erro': True}; continue
        # só a seção de subcategorias da própria categoria (a descrição traz caixas de navegação com metacategorias)
        sec = t.split('id="mw-subcategories"', 1)[1].split('id="mw-pages"', 1)[0].split('id="mw-category-media"', 1)[0] if 'id="mw-subcategories"' in t else ''
        subs = sorted(set(re.findall(r'href="/wiki/(Category:[^"#]+)"', sec)) - {c})
        med = t.split('id="mw-category-media"', 1)[1] if 'id="mw-category-media"' in t else ''
        fs = sorted(set(re.findall(r'href="/wiki/(File:[^"#]+)"', med)))
        tot = re.search(r'The following ([\d,]+) files are in this category, out of ([\d,]+) total', t)
        cats[c] = {'prof': d, 'subs': subs, 'arquivos': fs, 'total': int(tot.group(2).replace(',', '')) if tot else len(fs)}
        if d < PROF:
            for s in subs:
                nome = urllib.parse.unquote(s)
                if s not in cats and not FORA_CAT.search(nome) and TEMA.search(nome): fila.append((s, d + 1))
        if len(cats) % 25 == 0:
            json.dump(cats, open(mp, 'w'), indent=0); print(len(cats), 'categorias; fila', len(fila), flush=True)
    json.dump(cats, open(mp, 'w'), indent=0)
    print('categorias', len(cats), 'arquivos listados', len({f for v in cats.values() for f in v.get('arquivos', [])}),
          'cortados pela paginação', sum(max(0, v.get('total', 0) - len(v.get('arquivos', []))) for v in cats.values()))

def arquivos(out):
    cats = json.load(open(os.path.join(out, 'cats.json')))
    fs = {}
    for c, v in cats.items():
        for f in v.get('arquivos', []):
            if re.search(r'\.(png|gif)$', f, re.I): fs.setdefault(f, []).append(c)
    json.dump(fs, open(os.path.join(out, 'arquivos.json'), 'w'), indent=0)
    print('arquivos png/gif', len(fs))

MESES = {m: i + 1 for i, m in enumerate(['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'])}

def _texto(s): return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()

def ficha(t):
    """Campos da página File: (HTML)."""
    lics = [_texto(x) for x in re.findall(r'<span class="licensetpl_short"[^>]*>(.*?)</span>', t, re.S)]
    aut = re.search(r'id="fileinfotpl(?:_|&#95;)aut"[^>]*>.*?</td>\s*<td[^>]*>(.*?)</td>', t, re.S)
    attr = re.findall(r'<span class="licensetpl_attr"[^>]*>(.*?)</span>', t, re.S)
    hist = t.split('id="filehistory"', 1)[1] if 'id="filehistory"' in t else ''
    datas = []
    for d, mes, a in re.findall(r'\d\d:\d\d, (\d{1,2}) (\w+) (\d{4})', hist):
        if mes in MESES: datas.append(f'{a}-{MESES[mes]:02d}-{int(d):02d}')
    cats = [html.unescape(urllib.parse.unquote(c)).replace('_', ' ') for c in re.findall(r'href="/wiki/Category:([^"#]+)"', t.split('id="catlinks"', 1)[-1])]
    # licença: blocos licensetpl_short e, como reforço, as categorias que os modelos de licença adicionam
    for c in cats:
        if re.match(r'^(CC-Zero|CC-BY(-SA)?-\d\.\d|GPL|LGPL|AGPL|MIT|BSD|Apache|Zlib|WTFPL|Unlicense)', c, re.I):
            lics.append(c.split(',')[0])
    url = re.search(r'<div class="fullMedia">.*?href="(https://upload\.wikimedia\.org/[^"]+)"', t, re.S) or \
          re.search(r'href="(https://upload\.wikimedia\.org/wikipedia/commons/[0-9a-f]/[0-9a-f]{2}/[^"]+)"', t)
    dim = re.search(r'([\d,]+) × ([\d,]+) pixels', t)
    if url and '?' in url.group(1): url = re.match(r'(.*?)\?', url.group(1))
    return {'licencas_txt': lics, 'autor': _texto(aut.group(1))[:300] if aut else '', 'atribuicao': _texto(attr[0])[:300] if attr else '',
            'primeiro_upload': min(datas) if datas else None, 'categorias': cats, 'url_arquivo': html.unescape(url.group(1)) if url else None,
            'w': int(dim.group(1).replace(',', '')) if dim else None, 'h': int(dim.group(2).replace(',', '')) if dim else None,
            'ia': bool(IA.search(' '.join(cats)) or IA.search(_texto(t.split('id="filehistory"', 1)[0])[-20000:]))}

def baixa(out):
    fs = json.load(open(os.path.join(out, 'arquivos.json')))
    mp = os.path.join(out, 'manifest.json'); man = json.load(open(mp)) if os.path.exists(mp) else {}
    os.makedirs(os.path.join(out, 'img'), exist_ok=True); n = 0
    for f, cs in sorted(fs.items()):
        if f in man: continue
        titulo = urllib.parse.unquote(f)
        t = get(_pagina(titulo))
        if t is None: man[f] = {'erro': 'pagina'}; continue
        m = ficha(t); m['cats_origem'] = cs; m['pagina'] = _pagina(titulo)
        l = lic_norm(' , '.join(m['licencas_txt']))
        m['licenca'] = l
        motivo = None
        if not l: motivo = 'licenca'
        elif not m['primeiro_upload'] or m['primeiro_upload'] >= CORTE: motivo = 'upload_2023+'
        elif m['ia']: motivo = 'ia'
        elif EXCLUI.search(' | '.join(m['categorias'] + [urllib.parse.unquote(x).replace('_', ' ') for x in cs])): motivo = 'categoria_excluida'
        elif not m['url_arquivo']: motivo = 'sem_url'
        elif (m['w'] or 0) > 4096 or (m['h'] or 0) > 4096: motivo = 'grande'
        m['motivo'] = motivo
        if not motivo and SO_PAGINAS[0]: m['motivo'] = 'aceito_sem_download'
        elif not motivo:
            d = get(m['url_arquivo'], binario=True)
            if d == 429: m['motivo'] = 'upload_429'; SO_PAGINAS[0] = True
            elif d is None: m['motivo'] = 'download'
            else:
                m['sha256'] = hashlib.sha256(d).hexdigest()
                ext = os.path.splitext(m['url_arquivo'])[1].lower()
                m['arquivo'] = m['sha256'][:16] + ext
                with open(os.path.join(out, 'img', m['arquivo']), 'wb') as fh: fh.write(d)
        man[f] = m; n += 1
        if n % 50 == 0:
            json.dump(man, open(mp, 'w'), indent=0)
            print(n, len(fs), sum(1 for v in man.values() if v.get('arquivo')), 'baixados', flush=True)
    json.dump(man, open(mp, 'w'), indent=0)
    import collections
    print('fim', len(man), collections.Counter(v.get('motivo') or 'ok' for v in man.values()))

def originais(out):
    """Baixa o arquivo ORIGINAL (não miniatura) das fichas aceitas que ficaram sem download ('aceito_sem_download' ou
    'upload_429'), respeitando 429 + Retry-After, 1 req/s."""
    mp = os.path.join(out, 'manifest.json'); man = json.load(open(mp))
    os.makedirs(os.path.join(out, 'img'), exist_ok=True); n = 0
    for f, m in sorted(man.items()):
        if m.get('motivo') not in ('aceito_sem_download', 'upload_429'): continue
        d = get(m['url_arquivo'], binario=True)
        if d is None or d == 429: m['motivo'] = 'download' if d is None else 'upload_429'; continue
        if not (d[:8] == b'\x89PNG\r\n\x1a\n' or d[:4] == b'GIF8'): m['motivo'] = 'nao_imagem'; continue
        m['sha256'] = hashlib.sha256(d).hexdigest(); m['arquivo'] = m['sha256'][:16] + os.path.splitext(m['url_arquivo'])[1].lower()
        with open(os.path.join(out, 'img', m['arquivo']), 'wb') as fh: fh.write(d)
        m['motivo'] = None; n += 1
        if n % 50 == 0: json.dump(man, open(mp, 'w'), indent=0); print(n, 'baixados', flush=True)
    json.dump(man, open(mp, 'w'), indent=0)
    import collections
    print('fim', collections.Counter(v.get('motivo') or 'ok' for v in man.values()))

if __name__ == '__main__':
    {'categorias': categorias, 'arquivos': arquivos, 'baixa': baixa, 'originais': originais}[sys.argv[1]](sys.argv[2])
