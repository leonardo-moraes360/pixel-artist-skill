"""Rodada em escala da síntese 3D: executa o catálogo (`catalogo.py`) em várias alturas.

Cada trabalho (personagem, variação, animação, altura) passa por `render.py` -> `pixelizar.py` -> `montar.py` e grava
`<trabalho>/partes/<chave>/` (feito.json, metadata.csv, images/). É retomável: parte com `feito.json` é pulada.
`--juntar` reúne as partes em `<saida>/` (images/, metadata.csv.gz, recusados.csv, summary.json).

Execução em pipeline (2026-12-02):
- `--paralelo` sessões do Blender (`render.py --servir`), cada uma com um grupo de trabalhos do mesmo modelo e opções:
  importa o modelo uma vez, recarrega a cena preparada por animação e faz as alturas na mesma sessão;
- os EXR vão para /dev/shm (`--tmp`), sem compressão (`--exr-codec NONE`);
- `--cpu` processos fazem pixelizar + montar em processo, cada um com um `pixely mcp` aberto (`critico.py`), enquanto
  as sessões já renderizam os próximos trabalhos; `--fila` limita os trabalhos renderizados à espera.

Uso (venv com bpy):
  python treino/pixely/sintese3d/lote.py treino/pixely/sintese3d/catalogo_v6s.json sintese3d_local/lote --raiz sintese3d_local \
         [--alturas 96 112 128] [--paralelo 4] [--threads 8] [--limite N]
  python treino/pixely/sintese3d/lote.py ... --juntar datasets/v6s
"""
import os, re, csv, sys, gzip, json, time, queue, shutil, hashlib, argparse, threading, subprocess, collections, multiprocessing
from concurrent.futures import ProcessPoolExecutor

AQUI = os.path.dirname(os.path.abspath(__file__))

def chave(t, h):
    base = '_'.join(x for x in (t['grupo'], t['variante'], re.sub(r'[^A-Za-z0-9]+', '-', t['anim']).strip('-'), str(h)) if x)
    return base[:90] + '_' + hashlib.sha1(json.dumps([t, h], sort_keys=True).encode()).hexdigest()[:6]

def pix_cor(k, a, t=None):
    """Opções de cor do pixelizar: curva de valor e saturação, e teto de paleta sorteado por trabalho (determinístico pela
    chave) para a distribuição de cores não ficar presa em 24. Se o item do catálogo definir `cores_sorteio`, ele vence."""
    out = []
    if a.clarear: out += ['--clarear', str(a.clarear), '--saturar', str(a.saturar)]
    faixa = (t.get('cores_sorteio') if t else None) or a.cores_sorteio
    if faixa:
        lo, hi = faixa; out += ['--cores', str(lo + int(hashlib.sha1(k.encode()).hexdigest(), 16) % (hi - lo + 1))]
    return out

def argv_render(t, h, a, saida):
    return [os.path.join(a.raiz, t['modelo']), saida, '--altura', str(h), '--quadros', str(t['quadros']), '--anim', t['anim'],
            '--direcoes', str(a.direcoes), *(['--normal-map'] if a.normal_map else []),
            *(['--gpu'] if a.gpu else []),
            *[os.path.join(a.raiz, o) if i and t['opts'][i - 1] in ('--anim-arquivo', '--pele', '--extra-modelo') else o for i, o in enumerate(t['opts'])]]

def argv_montar(t, k, a, pix, parte):
    out = [pix, parte, '--personagem', k, '--grupo', f"render3d/{t['grupo']}", '--licenca', t['licenca'], '--autoria', t['autoria'],
           '--url', t['url'], '--modo', t['modo'], '--categoria', t['categoria'], '--pixely', a.pixely,
           '--fonte', getattr(a, 'fonte', 'v6_render3d'), '--versao', getattr(a, 'versao', 'v6s')]
    if t.get('variante'): out += ['--variante', t['variante']]
    return out

class Renderizador:
    """Um processo `render.py --servir` (sessão do Blender aberta entre trabalhos). Recomeça sozinho se o processo cair;
    um pedido que passa de `timeout` mata o processo e volta como erro."""
    def __init__(self, a, n):
        self.a = a; self.log = os.path.join(a.trabalho, f'render_{n}.log'); self.p = None

    def _abrir(self):
        r, w = os.pipe(); env = dict(os.environ, PIXELY_THREADS=str(self.a.threads))
        self.p = subprocess.Popen([sys.executable, os.path.join(AQUI, 'render.py'), '--servir', str(w)], stdin=subprocess.PIPE,
                                  stdout=subprocess.DEVNULL, stderr=open(self.log, 'w'), pass_fds=(w,), text=True, env=env)
        os.close(w); self.resp = os.fdopen(r)

    def pedir(self, argv, timeout=1800):
        if self.p is None or self.p.poll() is not None: self._abrir()
        p = self.p; relogio = threading.Timer(timeout, p.kill); relogio.start()
        try:
            p.stdin.write(json.dumps(argv) + '\n'); p.stdin.flush(); linha = self.resp.readline()
        except (BrokenPipeError, OSError): linha = ''
        finally: relogio.cancel()
        if linha: return json.loads(linha)
        p.kill(); p.wait(); self.p = None; self.resp.close()
        for f in (f'/dev/shm/sintese3d_sessao_{p.pid}.blend', f'/dev/shm/sintese3d_sessao_{p.pid}.blend1'):
            if os.path.exists(f): os.remove(f)                     # cena da sessão que morreu
        cauda = [l for l in open(self.log, errors='replace').read().splitlines() if re.search(r'Error|Traceback|Segmentation|Abort', l)][-2:]
        return {'ok': False, 'erro': 'render.py encerrou: ' + ' | '.join(cauda)}

    def fechar(self):
        if self.p and self.p.poll() is None: self.p.stdin.close(); self.p.wait()

_critico = None                                                      # um `pixely mcp` por processo do pool de CPU

def _iniciar_cpu(pixely, threads):
    global _critico
    from critico import Critico
    _critico = Critico(pixely, env=dict(os.environ, PIXELY_THREADS=str(threads)))

def etapa_cpu(t, h, k, a, tmp, parte, seg_render):
    """pixelizar + montar em processo (sem reimportar numpy, PIL e OpenEXR por trabalho), com o crítico já aberto."""
    import io, contextlib, traceback
    import pixelizar, montar
    t0 = time.time()
    try:
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                pix_extra = ['--espelhar-diagonais'] if getattr(a, 'espelhar_diagonais', False) else []
                pixelizar.main([os.path.join(tmp, 'exr'), os.path.join(tmp, 'pix'), *t.get('pix_opts', []), *pix_cor(k, a, t), *pix_extra])
        except BaseException: return k, 'erro pixelizar', traceback.format_exc()[-300:]
        t1 = time.time()
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                res = montar.main(argv_montar(t, k, a, os.path.join(tmp, 'pix'), parte), _critico)
        except BaseException: return k, 'erro montar', traceback.format_exc()[-300:]
        t2 = time.time()
        res = dict(res); res |= {'segundos': round(seg_render + t2 - t0, 1), 'trabalho': t, 'altura': h,
                                 'etapas': {'render': seg_render, 'pixelizar': round(t1 - t0, 2), 'montar': round(t2 - t1, 2)}}
        if a.clarear: res['cor'] = [a.clarear, a.saturar]
        os.makedirs(parte, exist_ok=True); shutil.copy(os.path.join(tmp, 'pix', 'folha.png'), os.path.join(parte, 'folha.png'))
        json.dump(res, open(os.path.join(parte, 'feito.json'), 'w'), ensure_ascii=False)
        return k, 'ok', res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)                       # EXR são grandes e se refazem em segundos

def sessoes(tarefas):
    """Trabalhos agrupados pelo que a sessão do Blender reaproveita (modelo e opções); dentro do grupo, a ordem do
    catálogo (as alturas de uma animação ficam juntas). Grupos maiores primeiro, para o fim do lote não ficar com um só."""
    g = collections.OrderedDict()
    for t, h in tarefas: g.setdefault((t['modelo'], json.dumps(t['opts'])), []).append((t, h))
    return sorted(g.values(), key=len, reverse=True)

def rodar_lote(tarefas, a, log):
    """Pipeline: `--paralelo` sessões do Blender renderizam (GPU) enquanto `--cpu` processos pixelizam e revisam.
    Um semáforo limita os trabalhos renderizados à espera da CPU (`--fila`; os EXR ficam em disco de RAM)."""
    cont = collections.Counter(); t0 = time.time(); n = len(tarefas); feitos = [0]; trava = threading.Lock()
    def anotar(k, st, res):
        with trava:
            feitos[0] += 1; cont[st] += 1
            msg = f"{feitos[0]}/{n} {st} {k} " + (f"aceitos={res['aceitos']} {res.get('segundos')}s" if isinstance(res, dict) else ' | '.join(l.strip() for l in (res or '').splitlines() if l.strip()))
            print(msg, flush=True); log.write(msg + '\n'); log.flush()
    pendentes = []
    for t, h in tarefas:
        k = chave(t, h)
        if os.path.exists(os.path.join(a.trabalho, 'partes', k, 'feito.json')): anotar(k, 'pulado', None)
        else: pendentes.append((t, h))
    fila = queue.Queue()
    for grupo in sessoes(pendentes): fila.put(grupo)
    vaga = threading.Semaphore(a.fila); futuros = []
    ctx = multiprocessing.get_context('spawn')                       # o processo do lote tem threads: nada de fork
    with ProcessPoolExecutor(a.cpu, mp_context=ctx, initializer=_iniciar_cpu, initargs=(a.pixely, a.threads_critico)) as ex:
        def terminou(f):
            vaga.release()
            try: anotar(*f.result())
            except Exception as e: anotar('?', 'erro cpu', str(e)[-300:])
        def renderizar(i):
            r = Renderizador(a, i)
            try:
                while True:
                    try: grupo = fila.get_nowait()
                    except queue.Empty: return
                    for t, h in grupo:
                        k = chave(t, h); parte = os.path.join(a.trabalho, 'partes', k); tmp = os.path.join(a.tmp, k)
                        shutil.rmtree(tmp, ignore_errors=True); shutil.rmtree(parte, ignore_errors=True)
                        vaga.acquire()
                        for tentativa in range(4):           # GPU dividida: falta de memória passageira tenta de novo
                            resp = r.pedir(argv_render(t, h, a, os.path.join(tmp, 'exr')) + ['--exr-codec', a.exr_codec])
                            if resp.get('ok') or 'out of memory' not in resp.get('erro', '').lower(): break
                            time.sleep(30 * (tentativa + 1))
                        if not resp.get('ok'):
                            vaga.release(); shutil.rmtree(tmp, ignore_errors=True); anotar(k, 'erro render', resp.get('erro', '')[-300:]); continue
                        f = ex.submit(etapa_cpu, t, h, k, a, tmp, parte, resp['segundos']); futuros.append(f); f.add_done_callback(terminou)
            finally: r.fechar()
        fios = [threading.Thread(target=renderizar, args=(i,)) for i in range(a.paralelo)]
        for f in fios: f.start()
        for f in fios: f.join()
        for f in list(futuros): f.exception()
    shutil.rmtree(a.tmp, ignore_errors=True)
    print(json.dumps(dict(cont) | {'minutos': round((time.time() - t0) / 60, 1)}), flush=True)

def juntar(a):
    dest = a.juntar; img = os.path.join(dest, 'images'); os.makedirs(img, exist_ok=True)
    linhas, recusas, feitos = [], [], []; vistos = set(); duplicatas = 0
    for k in sorted(os.listdir(os.path.join(a.trabalho, 'partes'))):
        p = os.path.join(a.trabalho, 'partes', k)
        if not os.path.exists(os.path.join(p, 'feito.json')): continue
        feitos.append(json.load(open(os.path.join(p, 'feito.json'))))
        if os.path.exists(os.path.join(p, 'metadata.csv')):
            for r in csv.DictReader(open(os.path.join(p, 'metadata.csv'))):
                orig = os.path.join(p, 'images', r['id'] + '.png'); hsh = (r['grupo'], hashlib.md5(open(orig, 'rb').read()).hexdigest())
                if hsh in vistos: duplicatas += 1; continue          # imagem idêntica no mesmo personagem (parado sem movimento)
                vistos.add(hsh); shutil.copy(orig, os.path.join(img, r['id'] + '.png')); linhas.append(r)
                nm_orig = os.path.join(p, 'images', r['id'] + '_n.png')
                if os.path.exists(nm_orig): shutil.copy(nm_orig, os.path.join(img, r['id'] + '_n.png'))
        if os.path.exists(os.path.join(p, 'recusados.csv')): recusas += list(csv.DictReader(open(os.path.join(p, 'recusados.csv'))))
        elif feitos[-1].get('recusados') == 'todos': recusas.append({'personagem': k, 'id': '', 'dir': '*', 'quadro': '*', 'motivo': feitos[-1].get('motivo', '')})
    cols = list(linhas[0].keys())
    with gzip.open(os.path.join(dest, 'metadata.csv.gz'), 'wt', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(linhas)
    with open(os.path.join(dest, 'recusados.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, ['personagem', 'id', 'dir', 'quadro', 'motivo']); w.writeheader(); w.writerows(recusas)
    por_grupo = collections.defaultdict(set)
    for r in linhas: por_grupo[r['grupo']].add(r['extra'].split(';')[1])
    dirs_validas = {'dir=costas', 'dir=esquerda', 'dir=frente', 'dir=direita', 'dir=s', 'dir=sl', 'dir=l', 'dir=nl', 'dir=n', 'dir=no', 'dir=o', 'dir=so'}
    multi = {g for g, ds in por_grupo.items() if len({d for d in ds} & dirs_validas) >= 2}
    alt = collections.Counter(); alt96 = set()
    for r in linhas:
        alt[r['resolucao']] += 1
        if int(r['h']) >= 96: alt96.add(r['grupo'])
    resumo = {'itens': len(linhas), 'grupos': len(por_grupo), 'grupos_multi_direcao': len(multi), 'grupos_com_h_96_ou_mais': len(alt96),
              'com_normal_map': sum(1 for r in linhas if ';normal=' in r['extra']),
              'por_direcao': dict(collections.Counter(next((p[4:] for p in r['extra'].split(';') if p.startswith('dir=')), '') for r in linhas)),
              'trabalhos': len(feitos), 'duplicatas_removidas': duplicatas, 'cor_corrigida': sum(1 for f in feitos if f.get('cor')), 'recusados_quadros': sum(1 for r in recusas if r['id']),
              'folhas_recusadas_inteiras': sum(1 for r in recusas if not r['id']),
              'por_licenca': dict(collections.Counter(r['licenca'] for r in linhas)),
              'por_categoria': dict(collections.Counter(r['categoria'] for r in linhas)),
              'por_modo': dict(collections.Counter(r['modo'] for r in linhas)), 'por_resolucao': dict(alt),
              'por_detalhe': dict(collections.Counter(r['detalhe'] for r in linhas)),
              'fonte_modelos': dict(collections.Counter({'k': 'kenney'}.get(g := r['grupo'].split('/')[1].split('_')[0], g) for r in linhas)),
              'sintetico': 1, 'origem_sintetica': 'render3d', 'split': dict(collections.Counter(r['split'] for r in linhas)),
              'segundos_cpu_render': round(sum(f.get('segundos', 0) for f in feitos))}
    json.dump(resumo, open(os.path.join(dest, 'summary.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps(resumo, ensure_ascii=False))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('catalogo'); ap.add_argument('trabalho'); ap.add_argument('--raiz', default='sintese3d_local')
    ap.add_argument('--alturas', type=int, nargs='+', default=[96, 112, 128]); ap.add_argument('--paralelo', type=int, default=4)
    ap.add_argument('--threads', type=int, default=8); ap.add_argument('--gpu', action='store_true'); ap.add_argument('--clarear', type=float, default=0.0); ap.add_argument('--saturar', type=float, default=1.0); ap.add_argument('--cores-sorteio', type=int, nargs=2); ap.add_argument('--limite', type=int); ap.add_argument('--pixely', default='bin/pixely')
    ap.add_argument('--cpu', type=int, default=12, help='processos de pixelizar + revisar (cada um com um `pixely mcp`)')
    ap.add_argument('--threads-critico', type=int, default=2, help='threads do ONNX Runtime por crítico')
    ap.add_argument('--fila', type=int, default=24, help='trabalhos renderizados à espera da CPU, no máximo')
    ap.add_argument('--tmp', help='pasta dos EXR temporários (padrão: /dev/shm)')
    ap.add_argument('--exr-codec', default='NONE', help='compressão dos EXR temporários')
    ap.add_argument('--direcoes', choices=('4', '5', '8'), default='4', help='4 ortogonais, 5 canônicas (s/sl/l/nl/n) ou 8 completas')
    ap.add_argument('--normal-map', action='store_true', help='renderiza passagem Normal e gera _n.png OpenGL por sprite')
    ap.add_argument('--espelhar-diagonais', action='store_true', help='no modo 5 direções, gera também so/o/no espelhando albedo e normal map')
    ap.add_argument('--versao', default='v6s', help='valor da coluna versao no metadata.csv (ex.: v7s)')
    ap.add_argument('--fonte', default='v6_render3d', help='valor da coluna fonte no metadata.csv (ex.: v7_render3d)')
    ap.add_argument('--juntar', help='pasta do dataset final (ex.: datasets/v6s)')
    a = ap.parse_args()
    if a.juntar: return juntar(a)
    tarefas = [(t, h) for t in json.load(open(a.catalogo)) for h in a.alturas][:a.limite]
    os.makedirs(a.trabalho, exist_ok=True); log = open(os.path.join(a.trabalho, 'lote.log'), 'a')
    if not a.tmp:                                                    # EXR em disco de RAM (há RAM de sobra; o disco não precisa deles)
        base = '/dev/shm' if os.path.isdir('/dev/shm') else a.trabalho
        a.tmp = os.path.join(base, 'sintese3d_tmp_' + hashlib.sha1(os.path.abspath(a.trabalho).encode()).hexdigest()[:8])
    rodar_lote(tarefas, a, log)

if __name__ == '__main__':
    main()
