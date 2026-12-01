#!/usr/bin/env python3
"""Servidor web do VOTO CEGO do 'gosto aprendido'.

Rotas:
  GET  /                      -> página de voto (item aleatório pendente do dono)
  POST /api/voto              -> {item_id, nota} -> votar(item_id, 'dono', nota)
  GET  /img/<item_id>/<asset|ref> -> PNG
  GET  /resultados            -> página de resultados

Escuta SÓ em 127.0.0.1.
"""
import argparse
import html
import json
import random
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import banco

_ID_RE = re.compile(r'^[0-9a-f]{12}$')
_MAX_H = 384  # altura alvo em px


def _esc(s):
    return html.escape(str(s), quote=True)


def _png_dims(path):
    """Lê largura/altura do IHDR do PNG (ou None)."""
    try:
        with open(path, 'rb') as f:
            data = f.read(24)
        if data[:4] != b'\x89PNG':
            return None
        w = int.from_bytes(data[16:20], 'big')
        h = int.from_bytes(data[20:24], 'big')
        if w <= 0 or h <= 0:
            return None
        return w, h
    except OSError:
        return None


def _img_html(item, kind, label):
    """HTML de um <figure> com a imagem ampliada por fator inteiro."""
    filename = item.get('asset') if kind == 'asset' else item.get('ref')
    if not filename:
        return None
    path = banco._dados() / 'imagens' / filename
    dims = _png_dims(path)
    if dims:
        w, h = dims
        factor = max(1, min(_MAX_H // h, 560 // w)) if h < _MAX_H else 1    # sheets largos: limita também pela largura
        style = 'width:%dpx;height:%dpx;' % (w * factor, h * factor)
    else:
        style = 'max-width:384px;'
    return (
        '<figure><figcaption>%s</figcaption>'
        '<img class="checker" src="/img/%s/%s" style="%s" alt="%s"></figure>'
        % (_esc(label), _esc(item['id']), kind, style, _esc(label))
    )


def _matriz_html(matriz):
    nomes = banco.NOMES
    th = ''.join('<th>%s</th>' % _esc(n) for n in nomes)
    linhas = []
    for i, row in enumerate(matriz):
        tds = ''.join('<td>%d</td>' % v for v in row)
        linhas.append('<tr><th>%s</th>%s</tr>' % (_esc(nomes[i]), tds))
    return (
        '<table class="matriz"><thead><tr><th></th>' + th + '</tr></thead>'
        '<tbody>' + ''.join(linhas) + '</tbody></table>'
    )


def _stats_html(s):
    return (
        '<table class="stats"><tbody>'
        '<tr><td>n</td><td>%d</td></tr>'
        '<tr><td>concordância exata</td><td>%.3f</td></tr>'
        '<tr><td>concordância ±1</td><td>%.3f</td></tr>'
        '<tr><td>kappa ponderado</td><td>%.3f</td></tr>'
        '<tr><td>Spearman</td><td>%.3f</td></tr>'
        '</tbody></table>'
        % (s['n'], s['concordancia_exata'], s['concordancia_pm1'],
           s['kappa_ponderado'], s['spearman'])
    )


def _pagina_base(titulo, conteudo):
    return '''<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>%s</title>
<style>
body { font-family: system-ui, sans-serif; max-width: 920px; margin: 2rem auto; padding: 0 1rem; background: #fafafa; color: #222; }
h1 { font-size: 1.4rem; }
h2 { font-size: 1.1rem; margin-top: 1.6rem; }
h3 { font-size: .95rem; }
.faltam { font-size: .95rem; color: #333; }
.imagens { display: flex; gap: 1.5rem; flex-wrap: wrap; align-items: flex-start; }
figure { margin: 0; text-align: center; }
figcaption { font-size: .8rem; color: #555; margin-bottom: .3rem; }
img.checker { image-rendering: pixelated; border: 1px solid #bbb;
  background-image: conic-gradient(#d8d8d8 25%%, #ffffff 0 50%%, #d8d8d8 0 75%%, #ffffff 0);
  background-size: 16px 16px; }
.meta { font-size: .8rem; color: #555; }
.botoes { display: flex; gap: .5rem; margin-top: 1rem; }
button { flex: 1; padding: .7rem; font-size: 1rem; border: 1px solid #999; border-radius: 6px; background: #fff; cursor: pointer; }
button:hover { background: #eee; }
.dica { font-size: .75rem; color: #777; }
table.stats, table.matriz { border-collapse: collapse; margin: .5rem 0; font-size: .9rem; }
table.stats td, table.matriz td, table.matriz th, table.stats th { border: 1px solid #ccc; padding: .3rem .6rem; text-align: center; }
table.stats td:first-child { text-align: left; }
.bloco { border-top: 1px solid #ddd; padding-top: .5rem; }
a { color: #1a5fb4; }
</style>
</head>
<body>
%s
</body>
</html>''' % (_esc(titulo), conteudo)


class Handler(BaseHTTPRequestHandler):
    server_version = 'GostoVoto/0.1'

    def log_message(self, *args):
        pass  # logs silenciosos

    # ---------- helpers de resposta ----------
    def _html(self, status, body):
        data = body.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, status, obj):
        data = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _png(self, path):
        data = path.read_bytes()
        self.send_response(200)
        self.send_header('Content-Type', 'image/png')
        self.send_header('Content-Length', str(len(data)))
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(data)

    # ---------- rotas ----------
    def do_GET(self):
        path = urlparse(self.path).path
        if path == '/':
            return self._pagina_voto()
        if path == '/resultados':
            return self._pagina_resultados()
        if path.startswith('/img/'):
            parts = path.split('/')
            if len(parts) != 4:
                return self._json(400, {'erro': 'caminho inválido'})
            item_id, kind = parts[2], parts[3]
            if not _ID_RE.match(item_id) or kind not in ('asset', 'ref'):
                return self._json(400, {'erro': 'item_id inválido'})
            return self._servir_img(item_id, kind)
        return self._json(404, {'erro': 'não encontrado'})

    def do_POST(self):
        path = urlparse(self.path).path
        if path != '/api/voto':
            return self._json(404, {'erro': 'não encontrado'})
        try:
            n = int(self.headers.get('Content-Length') or 0)
            data = json.loads(self.rfile.read(n))
        except Exception:
            return self._json(400, {'erro': 'JSON inválido'})
        if not isinstance(data, dict):
            return self._json(400, {'erro': 'JSON inválido'})
        item_id = data.get('item_id')
        nota = data.get('nota')
        if not isinstance(item_id, str) or not _ID_RE.match(item_id):
            return self._json(400, {'erro': 'item_id inválido'})
        if isinstance(nota, bool) or not isinstance(nota, int) or not (0 <= nota <= 3):
            return self._json(400, {'erro': 'nota deve ser um inteiro entre 0 e 3'})
        if banco.item(item_id) is None:
            return self._json(400, {'erro': 'item inexistente'})
        try:
            banco.votar(item_id, 'dono', nota)
        except ValueError as e:
            return self._json(400, {'erro': str(e)})
        return self._json(200, {'ok': True})

    # ---------- páginas ----------
    def _pagina_voto(self):
        pend = banco.pendentes('dono')
        if not pend:
            body = _pagina_base('Voto cego', '''
<h1>Voto cego</h1>
<p>Nenhum item pendente para o dono.</p>
<p><a href="/resultados">Ver resultados</a></p>
''')
            return self._html(200, body)

        it = random.choice(pend)
        figuras = []
        ref_html = _img_html(it, 'ref', 'Referência')
        if ref_html:
            figuras.append(ref_html)
        asset_html = _img_html(it, 'asset', 'Asset')
        if asset_html:
            figuras.append(asset_html)
        figuras_html = ''.join(figuras)

        botoes = '\n'.join(
            '<button data-nota="%d">%s</button>' % (i, _esc(banco.NOMES[i]))
            for i in range(4)
        )
        meta = []
        if it.get('lote'):
            meta.append('lote: ' + _esc(it['lote']))
        if it.get('descricao'):
            meta.append('descrição: ' + _esc(it['descricao']))
        meta_html = '<p class="meta">%s</p>' % ' · '.join(meta) if meta else ''

        item_id_json = json.dumps(it['id'])
        script = '''
<script>
const ITEM_ID = %s;
function votar(nota) {
  fetch('/api/voto', {method:'POST', headers:{'Content-Type':'application/json'},
    body: JSON.stringify({item_id: ITEM_ID, nota: nota})})
    .then(r => { if (r.ok) { location.reload(); } else { alert('Erro ao votar'); } })
    .catch(() => alert('Erro de rede'));
}
document.querySelectorAll('button[data-nota]').forEach(b =>
  b.addEventListener('click', () => votar(parseInt(b.dataset.nota, 10))));
document.addEventListener('keydown', e => {
  if (e.key >= '1' && e.key <= '4') votar(parseInt(e.key, 10) - 1);
});
</script>
''' % item_id_json

        conteudo = '''
<h1>Voto cego</h1>
<p class="faltam">faltam %d</p>
<div class="imagens">%s</div>
%s
<div class="botoes">
%s
</div>
<p class="dica">Atalhos: 1–4</p>
%s
''' % (len(pend), figuras_html, meta_html, botoes, script)

        body = _pagina_base('Voto cego', conteudo)
        return self._html(200, body)

    def _pagina_resultados(self):
        res = banco.resultados()
        por = res.get('por_classificador', {})

        blocos = []
        for votante, s in por.items():
            blocos.append('''
<section class="bloco">
<h2>%s</h2>
%s
<h3>Matriz 4×4 (linhas = dono)</h3>
%s
</section>
''' % (_esc(votante), _stats_html(s), _matriz_html(s['matriz'])))
        blocos_html = ''.join(blocos) if blocos else '<p>Nenhum classificador com votos.</p>'

        conteudo = '''
<h1>Resultados</h1>
<p class="faltam">n = %d (itens votados pelo dono e por um classificador)</p>
%s
<h2>Matriz 4×4 agregada (linhas = dono)</h2>
%s
<h2>Por classificador</h2>
%s
<p><a href="/">← voltar ao voto</a></p>
''' % (res['n'], _stats_html(res), _matriz_html(res['matriz']), blocos_html)

        body = _pagina_base('Resultados', conteudo)
        return self._html(200, body)

    def _servir_img(self, item_id, kind):
        it = banco.item(item_id)
        if it is None:
            return self._json(404, {'erro': 'item não encontrado'})
        filename = it.get('asset') if kind == 'asset' else it.get('ref')
        if not filename:
            return self._json(404, {'erro': 'imagem não encontrada'})
        path = banco._dados() / 'imagens' / filename
        if not path.is_file():
            return self._json(404, {'erro': 'imagem não encontrada'})
        return self._png(path)


def main():
    ap = argparse.ArgumentParser(description='Servidor web do voto cego')
    ap.add_argument('--porta', type=int, default=8765)
    args = ap.parse_args()
    server = ThreadingHTTPServer(('127.0.0.1', args.porta), Handler)
    server.daemon_threads = True
    print('servidor em http://127.0.0.1:%d/' % args.porta, file=sys.stderr)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == '__main__':
    main()
