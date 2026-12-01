"""Quantização do gerador condicionado: fp32 × fp16 × int8 no ONNX Runtime (CPU), qualidade e tempo.

Exporta o EMA de um run para ONNX, gera as variantes e avalia nos primeiros N pares do TESTE de cada conjunto (os mesmos
pares, na mesma ordem, de `treinar.py --teste`), com o mesmo ruído inicial. Mede:
  - as métricas do treino (IoU do alfa, acerto de cor na união) contra o alvo real;
  - a concordância com a saída fp32 (fração de pixels iguais na união das silhuetas);
  - o tempo por sprite (lote 1, 32 passos) com T threads.

Uso (de pixely/): CUDA_VISIBLE_DEVICES= python3 -I quantizacao/gerador_q.py --run runs_gerador/g02 \
    --dados runs_gerador/dados/lpc_pares.npz runs_gerador/dados/v5_pares.npz [--n 64 --threads 4]
"""
import os, sys, json, time, argparse
import numpy as np
import torch
AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(AQUI, '..', 'gerador'))
import modelo as M
from treinar import carregar, conjunto_fixo2, metricas
import onnxruntime as ort
from onnxruntime.quantization import quantize_dynamic, QuantType

def _bloco_sdpa(self, x, c):
    """Bloco.forward com a atenção escrita à mão (mesmos pesos do nn.MultiheadAttention): exporta com lote dinâmico."""
    import torch.nn.functional as F
    s1, e1, g1, s2, e2, g2 = self.ada(c)[:, None].chunk(6, -1)
    h = self.n1(x) * (1 + e1) + s1
    at = self.att; B, N, D = h.shape; H = at.num_heads
    q, k, v = F.linear(h, at.in_proj_weight, at.in_proj_bias).reshape(B, N, 3, H, D // H).permute(2, 0, 3, 1, 4)
    o = F.scaled_dot_product_attention(q, k, v).transpose(1, 2).reshape(B, N, D)
    x = x + g1 * at.out_proj(o)
    h = self.n2(x) * (1 + e2) + s2
    return x + g2 * self.mlp(h)

SENSIVEIS = ('ada', 't_mlp', 'entrada', 'saida', 'e_src', 'e_tgt', 'e_tar')

def so_pesos_int8(rede):
    """Controle: int8 simétrico por canal só nos pesos (quantiza e volta para fp32), fora das camadas sensíveis."""
    import copy
    r = copy.deepcopy(rede)
    with torch.no_grad():
        for nome, p in r.named_parameters():
            if p.dim() == 2 and not any(k in nome for k in SENSIVEIS) and 'pos' not in nome:
                esc = p.abs().amax(1, keepdim=True).clamp(min=1e-8) / 127
                p.copy_((p / esc).round().clamp(-127, 127) * esc)
    return r

class Passo(torch.nn.Module):
    def __init__(self, rede): super().__init__(); self.rede = rede
    def forward(self, xt, src, t, ds, dt, ta): return self.rede(xt, src, t, ds, dt, ta)

def exportar(rede, caminho):
    M.Bloco.forward = _bloco_sdpa
    B = 2; x = torch.randn(B, 4, 64, 64); i = torch.zeros(B, dtype=torch.long)
    torch.onnx.export(Passo(rede).eval(), (x, x, torch.rand(B), i, i, i), caminho, dynamo=False, opset_version=17,
                      input_names=['xt', 'src', 't', 'ds', 'dt', 'ta'], output_names=['x0'],
                      dynamic_axes={n: {0: 'B'} for n in ['xt', 'src', 't', 'ds', 'dt', 'ta', 'x0']})

def variantes(base, pasta):
    import onnx
    from onnxruntime.transformers.float16 import convert_float_to_float16
    out = {'fp32': base}
    m = convert_float_to_float16(onnx.load(base), keep_io_types=True); p = os.path.join(pasta, 'gerador_fp16.onnx'); onnx.save(m, p); out['fp16'] = p
    nomes = [n.name for n in onnx.load(base).graph.node]
    sensiveis = [n for n in nomes if any(k in n for k in SENSIVEIS)]
    p = os.path.join(pasta, 'gerador_int8_parcial.onnx')        # int8 só nas camadas do MLP e da atenção
    quantize_dynamic(base, p, weight_type=QuantType.QInt8, per_channel=True, op_types_to_quantize=['MatMul', 'Gemm'], nodes_to_exclude=sensiveis)
    out['int8_parcial'] = p
    p = os.path.join(pasta, 'gerador_int8_tudo.onnx')
    quantize_dynamic(base, p, weight_type=QuantType.QInt8, per_channel=True, op_types_to_quantize=['MatMul', 'Gemm'])
    out['int8_tudo'] = p
    return out

def gerar_ort(sess, src, ds, dt, ta, ruido, passos=32):
    x = ruido.copy(); ts = np.linspace(1.0, 0.0, passos + 1, dtype=np.float32)
    for k in range(passos):
        t, tn = ts[k], ts[k + 1]
        x0 = sess.run(None, {'xt': x, 'src': src, 't': np.full(len(x), t, np.float32), 'ds': ds, 'dt': dt, 'ta': ta})[0].astype(np.float32)
        if tn <= 0: return x0
        x = x + (tn - t) * (x - x0) / t
    return x

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', required=True); ap.add_argument('--dados', nargs='+', required=True)
    ap.add_argument('--n', type=int, default=64); ap.add_argument('--threads', type=int, default=4); ap.add_argument('--saida', default=None)
    a = ap.parse_args(); torch.set_num_threads(a.threads)
    pasta = a.saida or os.path.join(a.run, 'onnx'); os.makedirs(pasta, exist_ok=True)
    ck = torch.load(os.path.join(a.run, 'ema.pt'), map_location='cpu', weights_only=True); cfg = ck['cfg']
    rede = M.GeradorDiT(64, cfg.get('patch', 2), cfg.get('d', 256), cfg.get('camadas', 8)); rede.load_state_dict(ck['state_dict']); rede.eval()
    base = os.path.join(pasta, 'gerador_fp32.onnx'); exportar(rede, base)
    vs = variantes(base, pasta)
    p = os.path.join(pasta, 'gerador_controle_pesos_int8.onnx'); exportar(so_pesos_int8(rede), p); vs['controle_so_pesos_int8'] = p
    so = ort.SessionOptions(); so.intra_op_num_threads = a.threads; so.inter_op_num_threads = 1
    sess = {k: ort.InferenceSession(p, so, providers=['CPUExecutionProvider']) for k, p in vs.items()}
    tam = {k: round(os.path.getsize(p) / 2 ** 20, 1) for k, p in vs.items()}
    fol, disp, split, orig = carregar(a.dados); te = np.nonzero(split == 2)[0]
    res = {'threads': a.threads, 'n': a.n, 'tamanho_mb': tam, 'conjuntos': {}}
    for k, cam in enumerate(a.dados):
        pares = conjunto_fixo2(fol, disp, te[orig[te] == k], a.n, 303)
        src = np.stack([M.para_tensor(p[0]).numpy() for p in pares])
        ds, dt, ta = (np.array([p[j] for p in pares], np.int64) for j in (2, 3, 4))
        ruido = torch.randn(src.shape, generator=torch.Generator().manual_seed(0)).numpy()
        saidas = {}
        for nome, s in sess.items():
            x = np.concatenate([gerar_ort(s, src[i:i + 16], ds[i:i + 16], dt[i:i + 16], ta[i:i + 16], ruido[i:i + 16]) for i in range(0, len(src), 16)])
            saidas[nome] = [M.para_rgba(torch.from_numpy(x[j]), p[0]) for j, p in enumerate(pares)]
        r = {}
        for nome, outs in saidas.items():
            ms = [metricas(o, p[1]) for o, p in zip(outs, pares)]
            conc = []
            for o, f in zip(outs, saidas['fp32']):
                u = (o[..., 3] > 0) | (f[..., 3] > 0)
                conc.append(float((np.all(o == f, -1) & u).sum() / max(1, u.sum())))
            r[nome] = {'iou_alfa': round(float(np.mean([m['iou_alfa'] for m in ms])), 4),
                       'acerto_uniao': round(float(np.mean([m['acerto_uniao'] for m in ms])), 4),
                       'igual_ao_fp32': round(float(np.mean(conc)), 4)}
        res['conjuntos'][os.path.splitext(os.path.basename(cam))[0]] = r
        print(os.path.basename(cam), json.dumps(r), flush=True)
    tempos = {}
    for nome, s in sess.items():
        gerar_ort(s, src[:1], ds[:1], dt[:1], ta[:1], ruido[:1], 4)            # aquecimento
        t0 = time.time()
        for j in range(min(3, len(src))): gerar_ort(s, src[j:j + 1], ds[j:j + 1], dt[j:j + 1], ta[j:j + 1], ruido[j:j + 1])
        tempos[nome] = round((time.time() - t0) / min(3, len(src)), 2)
    t0 = time.time()                                                           # referência: PyTorch fp32 na CPU
    with torch.no_grad():
        for j in range(min(3, len(src))): M.gerar(rede, torch.from_numpy(src[j:j + 1]), torch.from_numpy(ds[j:j + 1]), torch.from_numpy(dt[j:j + 1]), torch.from_numpy(ta[j:j + 1]))
    tempos["pytorch_fp32"] = round((time.time() - t0) / min(3, len(src)), 2)
    res['segundos_por_sprite'] = tempos; print(json.dumps({'tamanho_mb': tam, 'segundos_por_sprite': tempos}), flush=True)
    json.dump(res, open(os.path.join(pasta, 'resultado_quantizacao.json'), 'w'), indent=1)

if __name__ == '__main__':
    main()
