"""Rodada em escala da síntese 3D: executa o catálogo (`catalogo.py`) em várias alturas, só em CPU.

Cada trabalho (personagem, variação, animação, altura) roda `render.py` -> `pixelizar.py` -> `montar.py` numa pasta própria
`<trabalho>/partes/<chave>/` e apaga os EXR no fim. É retomável: parte com `feito.json` é pulada. `--juntar` reúne as
partes em `<saida>/` (images/, metadata.csv.gz, recusados.csv, summary.json).

Uso (venv com bpy):
  python treino/pixely/sintese3d/lote.py treino/pixely/sintese3d/catalogo_v6s.json sintese3d_local/lote --raiz sintese3d_local \
         [--alturas 96 112 128] [--paralelo 4] [--threads 8] [--limite N]
  python treino/pixely/sintese3d/lote.py ... --juntar datasets/v6s
"""
import os, re, csv, sys, gzip, json, time, shutil, hashlib, argparse, subprocess, collections
from concurrent.futures import ThreadPoolExecutor, as_completed

AQUI = os.path.dirname(os.path.abspath(__file__))

def chave(t, h):
    base = '_'.join(x for x in (t['grupo'], t['variante'], re.sub(r'[^A-Za-z0-9]+', '-', t['anim']).strip('-'), str(h)) if x)
    return base[:90] + '_' + hashlib.sha1(json.dumps([t, h], sort_keys=True).encode()).hexdigest()[:6]

def pix_cor(k, a):
    """Opções de cor do pixelizar: curva de valor e saturação, e teto de paleta sorteado por trabalho (determinístico pela
    chave) para a distribuição de cores não ficar presa em 24."""
    out = []
    if a.clarear: out += ['--clarear', str(a.clarear), '--saturar', str(a.saturar)]
    if a.cores_sorteio:
        lo, hi = a.cores_sorteio; out += ['--cores', str(lo + int(hashlib.sha1(k.encode()).hexdigest(), 16) % (hi - lo + 1))]
    return out

def rodar(t, h, a):
    k = chave(t, h); parte = os.path.join(a.trabalho, 'partes', k)
    if os.path.exists(os.path.join(parte, 'feito.json')): return k, 'pulado', None
    tmp = os.path.join(a.trabalho, 'tmp', k); shutil.rmtree(tmp, ignore_errors=True); shutil.rmtree(parte, ignore_errors=True)
    env = dict(os.environ, PIXELY_THREADS=str(a.threads)); py = sys.executable; t0 = time.time()
    try:
        r = subprocess.run([py, os.path.join(AQUI, 'render.py'), os.path.join(a.raiz, t['modelo']), os.path.join(tmp, 'exr'),
                            '--altura', str(h), '--quadros', str(t['quadros']), '--anim', t['anim'], *(['--gpu'] if a.gpu else []),
                            *[os.path.join(a.raiz, o) if i and t['opts'][i - 1] in ('--anim-arquivo', '--pele', '--extra-modelo') else o for i, o in enumerate(t['opts'])]],
                           capture_output=True, text=True, env=env, timeout=1800)
        if not os.path.exists(os.path.join(tmp, 'exr', 'render.json')):
            erro = [l for l in (r.stdout + r.stderr).splitlines() if re.search(r'Error|não existe|Traceback|SystemExit', l)][-2:]
            return k, 'erro render', ' | '.join(erro)[:300]
        r = subprocess.run([py, os.path.join(AQUI, 'pixelizar.py'), os.path.join(tmp, 'exr'), os.path.join(tmp, 'pix'), *t.get('pix_opts', []), *pix_cor(k, a)], capture_output=True, text=True)
        if r.returncode: return k, 'erro pixelizar', r.stderr[-300:]
        r = subprocess.run([py, os.path.join(AQUI, 'montar.py'), os.path.join(tmp, 'pix'), parte, '--personagem', k, '--grupo', f"render3d/{t['grupo']}",
                            '--licenca', t['licenca'], '--autoria', t['autoria'], '--url', t['url'], '--modo', t['modo'], '--categoria', t['categoria'],
                            '--pixely', a.pixely], capture_output=True, text=True)
        if r.returncode: return k, 'erro montar', r.stderr[-300:]
        res = json.loads(r.stdout.strip().splitlines()[-1]); res |= {'segundos': round(time.time() - t0, 1), 'trabalho': t, 'altura': h}
        if a.clarear: res['cor'] = [a.clarear, a.saturar]
        os.makedirs(parte, exist_ok=True); shutil.copy(os.path.join(tmp, 'pix', 'folha.png'), os.path.join(parte, 'folha.png'))
        json.dump(res, open(os.path.join(parte, 'feito.json'), 'w'), ensure_ascii=False)
        return k, 'ok', res
    finally:
        shutil.rmtree(tmp, ignore_errors=True)                       # EXR são grandes e se refazem em segundos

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
        if os.path.exists(os.path.join(p, 'recusados.csv')): recusas += list(csv.DictReader(open(os.path.join(p, 'recusados.csv'))))
        elif feitos[-1].get('recusados') == 'todos': recusas.append({'personagem': k, 'id': '', 'dir': '*', 'quadro': '*', 'motivo': feitos[-1].get('motivo', '')})
    cols = list(linhas[0].keys())
    with gzip.open(os.path.join(dest, 'metadata.csv.gz'), 'wt', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(linhas)
    with open(os.path.join(dest, 'recusados.csv'), 'w', newline='') as fh:
        w = csv.DictWriter(fh, ['personagem', 'id', 'dir', 'quadro', 'motivo']); w.writeheader(); w.writerows(recusas)
    por_grupo = collections.defaultdict(set)
    for r in linhas: por_grupo[r['grupo']].add(r['extra'].split(';')[1])
    multi = {g for g, ds in por_grupo.items() if len({d for d in ds} & {'dir=costas', 'dir=esquerda', 'dir=frente', 'dir=direita'}) >= 2}
    alt = collections.Counter(); alt96 = set()
    for r in linhas:
        alt[r['resolucao']] += 1
        if int(r['h']) >= 96: alt96.add(r['grupo'])
    resumo = {'itens': len(linhas), 'grupos': len(por_grupo), 'grupos_multi_direcao': len(multi), 'grupos_com_h_96_ou_mais': len(alt96),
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
    ap.add_argument('--juntar', help='pasta do dataset final (ex.: datasets/v6s)')
    a = ap.parse_args()
    if a.juntar: return juntar(a)
    tarefas = [(t, h) for t in json.load(open(a.catalogo)) for h in a.alturas][:a.limite]
    os.makedirs(a.trabalho, exist_ok=True); log = open(os.path.join(a.trabalho, 'lote.log'), 'a')
    cont = collections.Counter(); t0 = time.time()
    with ThreadPoolExecutor(a.paralelo) as ex:
        fut = [ex.submit(rodar, t, h, a) for t, h in tarefas]
        for i, f in enumerate(as_completed(fut), 1):
            k, st, res = f.result(); cont[st] += 1
            msg = f"{i}/{len(tarefas)} {st} {k} " + (f"aceitos={res['aceitos']} {res.get('segundos')}s" if isinstance(res, dict) else (res or ''))
            print(msg, flush=True); log.write(msg + '\n'); log.flush()
    print(json.dumps(dict(cont) | {'minutos': round((time.time() - t0) / 60, 1)}), flush=True)

if __name__ == '__main__':
    main()
