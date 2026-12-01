"""Exporta o pacote de inferência sem PyTorch: crítico fp16, categoria fp16 e gerador int8 parcial (formatos escolhidos
em `quantizacao/README.md`), mais `meta.json` com os metadados que o revisor precisa e o hash de cada modelo.

Uso (de pixely/, com PyTorch): python3 -I integracao/exportar.py [--run runs/v05] [--gerador runs_gerador/g02] \
    [--saida runs_gerador/pacote]
Depois: `revisor.py sprite.png --onnx runs_gerador/pacote` e `integracao/servico.py --pacote runs_gerador/pacote`, sem torch.
"""
import os, sys, json, hashlib, argparse, tempfile
import torch
import onnx
AQUI = os.path.dirname(os.path.abspath(__file__)); RAIZ = os.path.join(AQUI, '..')
sys.path.insert(0, RAIZ); sys.path.insert(0, os.path.join(RAIZ, 'gerador')); sys.path.insert(0, os.path.join(RAIZ, 'quantizacao'))
from onnxruntime.transformers.float16 import convert_float_to_float16
from onnxruntime.quantization import quantize_dynamic, QuantType

class CM(torch.nn.Module):
    def __init__(self, n): super().__init__(); self.n = n
    def forward(self, x, c): return self.n.critic_e_mapa(x, c)

class CK(torch.nn.Module):
    def __init__(self, n): super().__init__(); self.n = n
    def forward(self, x):
        ok, om = self.n(x, 'both'); return (ok, om) if om is not None else (ok,)

def fp16(base, destino):
    onnx.save(convert_float_to_float16(onnx.load(base), keep_io_types=True), destino)

def hash_arquivo(p): return hashlib.sha256(open(p, 'rb').read()).hexdigest()[:16]

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', default=os.path.join(RAIZ, 'runs', 'v05'))
    ap.add_argument('--gerador', default=os.path.join(RAIZ, 'runs_gerador', 'g02')); ap.add_argument('--saida', default=os.path.join(RAIZ, 'runs_gerador', 'pacote'))
    a = ap.parse_args(); os.makedirs(a.saida, exist_ok=True); tmp = tempfile.mkdtemp()
    from pixely.predict import load_run
    mc, nc, mk, nk = load_run(a.run); nc, nk = nc.cpu().eval(), nk.cpu().eval(); S = mc['critic_canvas']; B = 2
    x = torch.zeros(B, 4, S, S); c = torch.zeros(B, dtype=torch.long)
    torch.onnx.export(CM(nc), (x, c), os.path.join(tmp, 'c.onnx'), dynamo=False, opset_version=17, input_names=['x', 'c'],
                      output_names=['logits', 'mapa'], dynamic_axes={'x': {0: 'B'}, 'c': {0: 'B'}, 'logits': {0: 'B'}, 'mapa': {0: 'B'}})
    fp16(os.path.join(tmp, 'c.onnx'), os.path.join(a.saida, 'critico.onnx'))
    K = mk.get('cat_canvas', 64); xk = torch.zeros(B, 4, K, K); saidas = ['logits'] + (['modo'] if mk.get('modos') else [])
    torch.onnx.export(CK(nk), (xk,), os.path.join(tmp, 'k.onnx'), dynamo=False, opset_version=17, input_names=['x'],
                      output_names=saidas, dynamic_axes={n: {0: 'B'} for n in ['x'] + saidas})
    fp16(os.path.join(tmp, 'k.onnx'), os.path.join(a.saida, 'categoria.onnx'))
    import modelo as M
    from gerador_q import exportar as exportar_gerador, SENSIVEIS
    ck = torch.load(os.path.join(a.gerador, 'ema.pt'), map_location='cpu', weights_only=True); cfg = ck['cfg']
    rede = M.GeradorDiT(64, cfg.get('patch', 2), cfg.get('d', 256), cfg.get('camadas', 8)); rede.load_state_dict(ck['state_dict']); rede.eval()
    exportar_gerador(rede, os.path.join(tmp, 'g.onnx'))
    nomes = [n.name for n in onnx.load(os.path.join(tmp, 'g.onnx')).graph.node]
    quantize_dynamic(os.path.join(tmp, 'g.onnx'), os.path.join(a.saida, 'gerador.onnx'), weight_type=QuantType.QInt8, per_channel=True,
                     op_types_to_quantize=['MatMul', 'Gemm'], nodes_to_exclude=[n for n in nomes if any(k in n for k in SENSIVEIS)])
    chaves_c = ('defeitos', 'condicoes', 'mapa', 'critic_canvas', 'multirrotulo', 'dependentes', 'versao')
    meta = {'critico': {k: mc[k] for k in chaves_c if k in mc}, 'categoria': {k: mk[k] for k in ('categorias', 'modos', 'cat_canvas') if k in mk},
            'origem': {'critico': os.path.relpath(a.run, RAIZ), 'gerador': os.path.relpath(a.gerador, RAIZ)},
            'formatos': {'critico': 'fp16', 'categoria': 'fp16', 'gerador': 'int8 dinâmico parcial'},
            'versao': {n: hash_arquivo(os.path.join(a.saida, f'{n}.onnx')) for n in ('critico', 'categoria', 'gerador')}}
    json.dump(meta, open(os.path.join(a.saida, 'meta.json'), 'w'), indent=1, ensure_ascii=False)
    print(json.dumps({'saida': a.saida, 'mb': {n: round(os.path.getsize(os.path.join(a.saida, f'{n}.onnx')) / 2 ** 20, 1) for n in ('critico', 'categoria', 'gerador')},
                      'versao': meta['versao']}, ensure_ascii=False))

if __name__ == '__main__':
    main()
