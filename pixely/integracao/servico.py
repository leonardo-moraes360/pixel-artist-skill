"""Serviço persistente do pixely: revisor (crítico v0.5 fp16) e gerador (g02 int8 parcial) carregados uma vez, com cache.

Protocolo: uma requisição JSON por linha no stdin, uma resposta JSON por linha no stdout (base para um MCP depois).
  {"op": "revisar", "png": "sprite.png", "realismo": "chibi"}
  {"op": "gerar", "png": "sprite.png", "de": "frente", "para": "costas", "tarefa": "direcao", "sementes": 1, "passos": 8,
   "saida": "pasta/"}                       -> grava os PNGs e devolve os caminhos
  {"op": "estado"}                          -> versões dos modelos, acertos e faltas do cache
Cache: chave = SHA-256 dos pixels RGBA (não dos bytes do arquivo: o mesmo sprite salvo de outro jeito acerta) + operação
+ parâmetros + hash dos modelos. Memória (LRU) e, com --cache-dir, disco (sobrevive ao processo). Modelo novo = chave
nova, nada a invalidar à mão.

Uso (de pixely/): python3 -I integracao/servico.py [--critico ...onnx] [--gerador ...onnx] [--cache-dir ~/.cache/pixely]
"""
import os, sys, json, time, hashlib, argparse, collections
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
sys.path.insert(0, RAIZ); sys.path.insert(0, os.path.join(RAIZ, 'gerador'))
import onnxruntime as ort

def hash_arquivo(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()[:16]

class Cache:
    def __init__(self, n=512, pasta=None):
        self.m = collections.OrderedDict(); self.n = n; self.pasta = pasta; self.acertos = self.faltas = 0
        if pasta: os.makedirs(pasta, exist_ok=True)
    def pegar(self, k):
        if k in self.m: self.m.move_to_end(k); self.acertos += 1; return self.m[k]
        if self.pasta and os.path.exists(os.path.join(self.pasta, k + '.json')):
            v = json.load(open(os.path.join(self.pasta, k + '.json'))); self.por(k, v, disco=False); self.acertos += 1; return v
        self.faltas += 1; return None
    def por(self, k, v, disco=True):
        self.m[k] = v; self.m.move_to_end(k)
        while len(self.m) > self.n: self.m.popitem(last=False)
        if disco and self.pasta: json.dump(v, open(os.path.join(self.pasta, k + '.json'), 'w'), ensure_ascii=False)

class Servico:
    def __init__(self, critico, gerador, run_cat, threads, cache):
        import torch
        torch.set_num_threads(threads)
        from pixely import revisor as R
        import modelo as M
        self.R, self.M, self.torch = R, M, torch
        so = ort.SessionOptions(); so.intra_op_num_threads = threads; so.inter_op_num_threads = 1
        self.sc = ort.InferenceSession(critico, so, providers=['CPUExecutionProvider'])
        self.sg = ort.InferenceSession(gerador, so, providers=['CPUExecutionProvider']) if gerador else None
        self.px = R.Pixely(run_cat)                          # metadados do crítico + rede de categoria (pequena, PyTorch)
        sc = self.sc
        class OrtNet:
            def critic_e_mapa(self, x, c):
                o, m = sc.run(None, {'x': x.cpu().numpy().astype(np.float32), 'c': c.cpu().numpy().astype(np.int64)})
                return torch.from_numpy(o), torch.from_numpy(m)
        self.px.nc = OrtNet()
        self.versao = {'critico': hash_arquivo(critico), 'gerador': hash_arquivo(gerador) if gerador else None}
        self.cache = cache

    @staticmethod
    def chave(a, op, params, versao):
        h = hashlib.sha256(); h.update(np.ascontiguousarray(a).tobytes()); h.update(str(a.shape).encode())
        h.update(json.dumps([op, params, versao], sort_keys=True).encode()); return h.hexdigest()

    def revisar(self, q):
        a = np.array(Image.open(q['png']).convert('RGBA')); real = q.get('realismo', 'desconhecido')
        k = self.chave(a, 'revisar', {'realismo': real}, self.versao['critico'])
        v = self.cache.pegar(k)
        if v is not None: return v | {'cache': True}
        rel = self.R.revisar(self.px, a, real)[0]; self.cache.por(k, rel); return rel | {'cache': False}

    def gerar(self, q):
        from amostrar import preparar
        M = self.M; a = np.array(Image.open(q['png']).convert('RGBA'))
        p = {x: q.get(x, d) for x, d in (('de', 'frente'), ('para', 'costas'), ('tarefa', 'direcao'), ('sementes', 1), ('passos', 8))}
        k = self.chave(a, 'gerar', p, self.versao['gerador'])
        saida = q.get('saida') or os.path.dirname(os.path.abspath(q['png']))
        nomes = [os.path.join(saida, f"{os.path.splitext(os.path.basename(q['png']))[0]}_{p['para']}_s{s}.png") for s in range(p['sementes'])]
        v = self.cache.pegar(k)
        if v is not None and all(os.path.exists(n) for n in nomes): return {'arquivos': nomes, 'cache': True}
        src = preparar(a); s = M.para_tensor(src).numpy()[None]
        ds = np.array([M.DIRS.index(p['de'])]); dt = np.array([M.DIRS.index(p['para'])]); ta = np.array([M.TAREFAS.index(p['tarefa'])])
        os.makedirs(saida, exist_ok=True)
        for sem, nome in enumerate(nomes):
            x = self.torch.randn(s.shape, generator=self.torch.Generator().manual_seed(sem)).numpy()
            ts = np.linspace(1.0, 0.0, p['passos'] + 1, dtype=np.float32)
            for i in range(p['passos']):
                t, tn = ts[i], ts[i + 1]
                x0 = self.sg.run(None, {'xt': x, 'src': s, 't': np.array([t], np.float32), 'ds': ds, 'dt': dt, 'ta': ta})[0]
                x = x0 if tn <= 0 else x + (tn - t) * (x - x0) / t
            out = M.para_rgba(self.torch.from_numpy(x[0]), src); ys, xs = np.nonzero(out[..., 3])
            if len(ys): out = out[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
            Image.fromarray(out).save(nome)
        self.cache.por(k, {'arquivos': nomes}); return {'arquivos': nomes, 'cache': False}

    def atender(self, q):
        t0 = time.perf_counter()
        try:
            if q.get('op') == 'revisar': r = self.revisar(q)
            elif q.get('op') == 'gerar': r = self.gerar(q)
            elif q.get('op') == 'estado': r = {'versao': self.versao, 'cache': {'acertos': self.cache.acertos, 'faltas': self.cache.faltas, 'itens': len(self.cache.m)}}
            else: r = {'erro': f"op desconhecida: {q.get('op')}"}
        except Exception as e: r = {'erro': f'{type(e).__name__}: {e}'}
        r['ms'] = round((time.perf_counter() - t0) * 1000, 2); return r

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--critico', default=os.path.join(RAIZ, 'runs_gerador', 'critico_v05_onnx', 'critico_fp16.onnx'))
    ap.add_argument('--gerador', default=os.path.join(RAIZ, 'runs_gerador', 'g02', 'onnx', 'gerador_int8_parcial.onnx'))
    ap.add_argument('--run', default=os.path.join(RAIZ, 'runs', 'v05'), help='pasta com best_critic.pt (metadados) e best_cat.pt')
    ap.add_argument('--threads', type=int, default=4); ap.add_argument('--cache-dir'); ap.add_argument('--cache-n', type=int, default=512)
    a = ap.parse_args(); t0 = time.perf_counter()
    sv = Servico(a.critico, a.gerador, a.run, a.threads, Cache(a.cache_n, a.cache_dir))
    print(json.dumps({'pronto': True, 'ms_inicio': round((time.perf_counter() - t0) * 1000), 'versao': sv.versao}), flush=True)
    for linha in sys.stdin:
        if not linha.strip(): continue
        try: q = json.loads(linha)
        except json.JSONDecodeError as e: print(json.dumps({'erro': f'JSON inválido: {e}'}), flush=True); continue
        print(json.dumps(sv.atender(q), ensure_ascii=False), flush=True)

if __name__ == '__main__':
    main()
