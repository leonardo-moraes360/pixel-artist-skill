"""Mede o serviço persistente e o cache contra as CLIs atuais, e o número de passos do gerador.

1. CLI a frio (como a skill usa hoje): `revisor.py` e `amostrar.py`, um processo por chamada.
2. Serviço: tempo de início, memória, latência sem cache (falta) e com cache (acerto em memória, acerto com o mesmo
   sprite regravado em outro PNG, acerto em disco depois de reiniciar o serviço).
3. Equivalência: o revisor do serviço (crítico fp16 no ONNX) dá o mesmo (defeito, estado) que a CLI (PyTorch fp32)?
4. Passos do gerador int8: acerto e IoU no teste (LPC e v5) com 32, 16 e 8 passos.

Uso (de pixely/): CUDA_VISIBLE_DEVICES= python3 -I integracao/medir.py --sprites ../geracoes --n 30
"""
import os, sys, json, time, glob, subprocess, argparse, tempfile, shutil
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.abspath(os.path.join(AQUI, '..'))
PY = sys.executable

class Cliente:
    def __init__(self, args):
        t0 = time.perf_counter()
        self.p = subprocess.Popen([PY, '-I', os.path.join(AQUI, 'servico.py')] + args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                  stderr=subprocess.DEVNULL, text=True, cwd=RAIZ)
        self.ini = json.loads(self.p.stdout.readline()); self.ini['s_ate_pronto'] = round(time.perf_counter() - t0, 2)
    def __call__(self, q):
        t0 = time.perf_counter(); self.p.stdin.write(json.dumps(q) + '\n'); self.p.stdin.flush()
        r = json.loads(self.p.stdout.readline()); r['ms_cliente'] = round((time.perf_counter() - t0) * 1000, 2); return r
    def rss_mb(self):
        for l in open(f'/proc/{self.p.pid}/status'):
            if l.startswith('VmRSS'): return round(int(l.split()[1]) / 1024)
    def fechar(self): self.p.stdin.close(); self.p.wait(30)

def cli(cmd):
    t0 = time.perf_counter(); out = subprocess.run([PY, '-I'] + cmd, capture_output=True, text=True, cwd=RAIZ).stdout
    return time.perf_counter() - t0, out

def estados(rel): return sorted((d['defeito'], d['estado']) for d in rel['defeitos'])

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--sprites', default=os.path.join(RAIZ, '..', 'geracoes'))
    ap.add_argument('--n', type=int, default=30); ap.add_argument('--n-cli', type=int, default=10); ap.add_argument('--threads', type=int, default=4)
    ap.add_argument('--saida', default=os.path.join(AQUI, 'resultados.json'))
    a = ap.parse_args(); res = {}
    pngs = sorted(glob.glob(os.path.join(a.sprites, '**', '*.png'), recursive=True))
    rng = np.random.default_rng(0); sel = []
    for k in rng.permutation(len(pngs)):
        im = Image.open(pngs[k])
        if im.mode in ('RGBA', 'LA', 'P') and max(im.size) <= 512: sel.append(pngs[k])
        if len(sel) >= a.n: break
    tmp = tempfile.mkdtemp(); cache_dir = os.path.join(tmp, 'cache')
    # 1. CLI a frio
    tr = []; rels_cli = {}
    for p in sel[:a.n_cli]:
        dt, out = cli([os.path.join('pixely', 'revisor.py'), p, '--realismo', 'desconhecido']); tr.append(dt); rels_cli[p] = json.loads(out)
    tg = [cli([os.path.join('gerador', 'amostrar.py'), p, '--de', 'frente', '--para', 'costas', '--run', 'runs_gerador/g02',
               '--saida', os.path.join(tmp, f'cli{i}.png')])[0] for i, p in enumerate(sel[:3])]
    res['cli_frio_s'] = {'revisor_mediana': round(float(np.median(tr)), 3), 'gerador_mediana': round(float(np.median(tg)), 3)}
    print('cli', res['cli_frio_s'], flush=True)
    # 2. serviço
    sv = Cliente(['--threads', str(a.threads), '--cache-dir', cache_dir])
    res['servico'] = {'s_ate_pronto': sv.ini['s_ate_pronto'], 'ms_inicio_interno': sv.ini['ms_inicio']}
    falta = [sv({'op': 'revisar', 'png': p}) for p in sel]
    acerto = [sv({'op': 'revisar', 'png': p}) for p in sel]
    regravados = []
    for i, p in enumerate(sel[:10]):                      # mesmos pixels, outro arquivo (outra compressão e metadados)
        q = os.path.join(tmp, f'r{i}.png'); Image.open(p).convert('RGBA').save(q, compress_level=1); regravados.append(sv({'op': 'revisar', 'png': q}))
    gf = [sv({'op': 'gerar', 'png': p, 'saida': os.path.join(tmp, 'g')}) for p in sel[:5]]
    ga = [sv({'op': 'gerar', 'png': p, 'saida': os.path.join(tmp, 'g')}) for p in sel[:5]]
    res['servico'] |= {'rss_mb': sv.rss_mb(),
                       'revisar_falta_ms_mediana': round(float(np.median([r['ms_cliente'] for r in falta])), 2),
                       'revisar_acerto_ms_mediana': round(float(np.median([r['ms_cliente'] for r in acerto])), 3),
                       'revisar_acertos': sum(r.get('cache', False) for r in acerto), 'revisar_regravado_acertos': sum(r.get('cache', False) for r in regravados),
                       'gerar_falta_ms_mediana': round(float(np.median([r['ms_cliente'] for r in gf])), 1),
                       'gerar_acerto_ms_mediana': round(float(np.median([r['ms_cliente'] for r in ga])), 3),
                       'erros': [r['erro'] for r in falta + gf if 'erro' in r][:5]}
    sv.fechar()
    sv2 = Cliente(['--threads', str(a.threads), '--cache-dir', cache_dir])  # reinício: cache em disco
    disco = [sv2({'op': 'revisar', 'png': p}) for p in sel]
    res['servico']['revisar_acerto_disco_ms_mediana'] = round(float(np.median([r['ms_cliente'] for r in disco])), 3)
    res['servico']['revisar_acertos_disco'] = sum(r.get('cache', False) for r in disco)
    sv2.fechar()
    # 3. equivalência serviço (fp16 ONNX) × CLI (fp32 PyTorch)
    iguais = [estados(f) == estados(rels_cli[p]) for f, p in zip(falta, sel) if p in rels_cli and 'erro' not in f]
    res['equivalencia_revisor'] = {'imagens': len(iguais), 'iguais': int(sum(iguais))}
    print('servico', json.dumps(res['servico']), 'equivalencia', res['equivalencia_revisor'], flush=True)
    # 4. passos do gerador
    import torch, onnxruntime as ort
    sys.path.insert(0, os.path.join(AQUI, '..', 'quantizacao')); sys.path.insert(0, os.path.join(AQUI, '..', 'gerador'))
    from gerador_q import gerar_ort
    from treinar import carregar, conjunto_fixo2, metricas
    import modelo as M
    so = ort.SessionOptions(); so.intra_op_num_threads = a.threads
    s = ort.InferenceSession(os.path.join(RAIZ, 'runs_gerador', 'g02', 'onnx', 'gerador_int8_parcial.onnx'), so, providers=['CPUExecutionProvider'])
    dados = [os.path.join(RAIZ, 'runs_gerador', 'dados', f) for f in ('lpc_pares.npz', 'v5_pares.npz')]
    fol, disp, split, orig = carregar(dados); te = np.nonzero(split == 2)[0]; res['passos'] = {}
    for k, cam in enumerate(dados):
        pares = conjunto_fixo2(fol, disp, te[orig[te] == k], 32, 303)
        src = np.stack([M.para_tensor(p[0]).numpy() for p in pares]); ds, dt, ta = (np.array([p[j] for p in pares], np.int64) for j in (2, 3, 4))
        ruido = torch.randn(src.shape, generator=torch.Generator().manual_seed(0)).numpy(); r = {}
        for n in (32, 16, 8):
            t0 = time.perf_counter()
            x = np.concatenate([gerar_ort(s, src[i:i + 16], ds[i:i + 16], dt[i:i + 16], ta[i:i + 16], ruido[i:i + 16], n) for i in range(0, len(src), 16)])
            dtm = (time.perf_counter() - t0) / len(src)
            ms = [metricas(M.para_rgba(torch.from_numpy(x[j]), p[0]), p[1]) for j, p in enumerate(pares)]
            r[n] = {'iou_alfa': round(float(np.mean([m['iou_alfa'] for m in ms])), 4), 'acerto_uniao': round(float(np.mean([m['acerto_uniao'] for m in ms])), 4),
                    's_por_sprite_em_lote': round(dtm, 3)}
        res['passos'][os.path.splitext(os.path.basename(cam))[0]] = r; print(os.path.basename(cam), json.dumps(r), flush=True)
    json.dump(res, open(a.saida, 'w'), indent=1, ensure_ascii=False); shutil.rmtree(tmp, ignore_errors=True)

if __name__ == '__main__':
    main()
