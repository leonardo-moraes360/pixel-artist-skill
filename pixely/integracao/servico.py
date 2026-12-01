"""Serviço persistente do pixely, sem PyTorch: revisor (crítico v0.5 fp16 + categoria fp16) e gerador (g02 int8 parcial,
8 passos) no ONNX Runtime, carregados uma vez, com cache. Modelos: pasta de `integracao/exportar.py`.

Protocolo: uma requisição JSON por linha no stdin, uma resposta JSON por linha no stdout (base para um MCP depois).
  {"op": "revisar", "png": "sprite.png", "realismo": "chibi"}
  {"op": "gerar", "png": "sprite.png", "de": "frente", "para": "costas", "tarefa": "direcao", "sementes": 1, "passos": 8,
   "saida": "pasta/"}                       -> grava os PNGs e devolve os caminhos
  {"op": "estado"}                          -> versões dos modelos, acertos e faltas do cache
Cache: chave = SHA-256 dos pixels RGBA (não dos bytes do arquivo: o mesmo sprite salvo de outro jeito acerta) + operação
+ parâmetros + hash dos modelos. Memória (LRU) e, com --cache-dir, disco (sobrevive ao processo). Modelo novo = chave
nova, nada a invalidar à mão.

Uso (de pixely/): python3 -I integracao/servico.py [--pacote runs_gerador/pacote] [--cache-dir ~/.cache/pixely]
"""
import os, sys, json, time, hashlib, argparse, collections
import numpy as np
from PIL import Image
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
sys.path.insert(0, RAIZ); sys.path.insert(0, os.path.join(RAIZ, 'gerador'))
import onnxruntime as ort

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
    def __init__(self, pacote, threads, cache):
        from pixely.revisor import PixelyOnnx, revisar
        import inferencia as G
        self.revisar_, self.G = revisar, G
        self.px = PixelyOnnx(pacote, threads)
        so = ort.SessionOptions(); so.intra_op_num_threads = threads; so.inter_op_num_threads = 1
        g = os.path.join(pacote, 'gerador.onnx')
        self.sg = ort.InferenceSession(g, so, providers=['CPUExecutionProvider']) if os.path.exists(g) else None
        self.versao = self.px.versao
        self.cache = cache

    @staticmethod
    def chave(a, op, params, versao):
        h = hashlib.sha256(); h.update(np.ascontiguousarray(a).tobytes()); h.update(str(a.shape).encode())
        h.update(json.dumps([op, params, versao], sort_keys=True).encode()); return h.hexdigest()

    def revisar(self, q):
        a = np.array(Image.open(q['png']).convert('RGBA')); real = q.get('realismo', 'desconhecido')
        k = self.chave(a, 'revisar', {'realismo': real}, [self.versao.get('critico'), self.versao.get('categoria')])
        v = self.cache.pegar(k)
        if v is not None: return v | {'cache': True}
        rel = self.revisar_(self.px, a, real)[0]; self.cache.por(k, rel); return rel | {'cache': False}

    def gerar(self, q):
        if self.sg is None: return {'erro': 'pacote sem gerador.onnx'}
        G = self.G; a = np.array(Image.open(q['png']).convert('RGBA'))
        p = {x: q.get(x, d) for x, d in (('de', 'frente'), ('para', 'costas'), ('tarefa', 'direcao'), ('sementes', 1), ('passos', 8))}
        k = self.chave(a, 'gerar', p, self.versao.get('gerador'))
        saida = q.get('saida') or os.path.dirname(os.path.abspath(q['png']))
        nomes = [os.path.join(saida, f"{os.path.splitext(os.path.basename(q['png']))[0]}_{p['para']}_s{s}.png") for s in range(p['sementes'])]
        v = self.cache.pegar(k)
        if v is not None and all(os.path.exists(n) for n in nomes): return {'arquivos': nomes, 'cache': True}
        src = G.preparar(a); os.makedirs(saida, exist_ok=True)
        for sem, nome in enumerate(nomes):
            Image.fromarray(G.gerar(self.sg, src, p['de'], p['para'], p['tarefa'], p['passos'], sem)).save(nome)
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
    ap.add_argument('--pacote', default=os.path.join(RAIZ, 'runs_gerador', 'pacote'), help='pasta de integracao/exportar.py')
    ap.add_argument('--threads', type=int, default=4); ap.add_argument('--cache-dir'); ap.add_argument('--cache-n', type=int, default=512)
    a = ap.parse_args(); t0 = time.perf_counter()
    sv = Servico(a.pacote, a.threads, Cache(a.cache_n, a.cache_dir))
    print(json.dumps({'pronto': True, 'ms_inicio': round((time.perf_counter() - t0) * 1000), 'versao': sv.versao}), flush=True)
    for linha in sys.stdin:
        if not linha.strip(): continue
        try: q = json.loads(linha)
        except json.JSONDecodeError as e: print(json.dumps({'erro': f'JSON inválido: {e}'}), flush=True); continue
        print(json.dumps(sv.atender(q), ensure_ascii=False), flush=True)

if __name__ == '__main__':
    main()
