"""Quantização do crítico v0.5 (CNN + mapa por pixel): fp32 × fp16 × int8 estático QDQ por canal, no ONNX Runtime (CPU).

Calibração: janelas de imagens do TREINO do dataset v5 (metade com defeito sintético). Avaliação: imagens do TESTE do v5,
60% com um defeito sintético sorteado (`corrupt.py`). Mede, contra o fp32:
  - diferença de probabilidade por defeito (média e máxima) e concordância da decisão "vira hipótese" (p >= 0,35);
  - AUC média por defeito (rótulo = defeito aplicado) de cada variante;
  - mapa: diferença média e concordância dos pixels de região (>= 0,5);
  - revisor completo (`revisar`) num subconjunto: concordância de (defeito, estado) por hipótese e por imagem;
  - tempo do `avaliar` e do `revisar` com T threads, e o do PyTorch fp32 na CPU como referência.

Uso (de pixely/): CUDA_VISIBLE_DEVICES= python3 -I quantizacao/critico_q.py --run runs/v05 --dados data_v5 \
    [--n 300 --n-revisor 60 --threads 4 --saida runs_gerador/critico_v05_onnx]
"""
import os, sys, csv, json, time, argparse
import numpy as np
import torch
AQUI = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(AQUI, '..'))
from PIL import Image
import onnxruntime as ort
from onnxruntime.quantization import quantize_static, QuantType, QuantFormat, CalibrationDataReader, CalibrationMethod
from pixely import revisor as R
from pixely import corrupt as C
from pixely.train import to_tensor, place_native

class CM(torch.nn.Module):
    def __init__(self, nc): super().__init__(); self.nc = nc
    def forward(self, x, c): return self.nc.critic_e_mapa(x, c)

class OrtNet:
    """Substitui `px.nc` no revisor: mesma interface (`critic_e_mapa`), inferência no ONNX Runtime."""
    def __init__(self, sess): self.s = sess
    def critic_e_mapa(self, x, c):
        o, m = self.s.run(None, {'x': x.cpu().numpy().astype(np.float32), 'c': c.cpu().numpy().astype(np.int64)})
        return torch.from_numpy(o), torch.from_numpy(m)

class Leitor(CalibrationDataReader):
    def __init__(self, lotes): self.it = iter(lotes)
    def get_next(self): return next(self.it, None)

def ler(dados, iid):
    return np.array(Image.open(os.path.join(dados, 'images', iid + '.png')).convert('RGBA'))

def amostras(dados, split, n, semente, defeitos, p_defeito):
    rows = [r for r in csv.DictReader(open(os.path.join(dados, 'metadata.csv'))) if r['split'] == split and r['tipo'] == 'sprite']
    rng = np.random.default_rng(semente); out = []
    for k in rng.permutation(len(rows)):
        if len(out) >= n: break
        a = ler(dados, rows[k]['id'])
        if (a[..., 3] > 0).sum() < 64: continue
        d = 'limpo'
        if rng.random() < p_defeito:
            ops = [x for x in defeitos if C.aplicavel(a, x)]; d = ops[rng.integers(len(ops))]
            try: a = C.apply(a, d, rng)
            except Exception: d = 'limpo'
        out.append((a, d))
    return out

def auc(pos, neg):
    if not len(pos) or not len(neg): return None
    v = np.concatenate([pos, neg]); r = v.argsort().argsort() + 1
    return float((r[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', default='runs/v05'); ap.add_argument('--dados', default='data_v5')
    ap.add_argument('--n', type=int, default=300); ap.add_argument('--n-revisor', type=int, default=40); ap.add_argument('--n-calib', type=int, default=256)
    ap.add_argument('--threads', type=int, default=4); ap.add_argument('--saida')
    a = ap.parse_args(); torch.set_num_threads(a.threads)
    pasta = a.saida or os.path.join(AQUI, '..', 'runs_gerador', 'critico_onnx'); os.makedirs(pasta, exist_ok=True)
    px = R.Pixely(a.run); nc = px.nc.cpu().eval(); S = px.S; defeitos = px.defeitos
    base = os.path.join(pasta, 'critico_fp32.onnx'); B = 2
    torch.onnx.export(CM(nc), (torch.zeros(B, 4, S, S), torch.zeros(B, dtype=torch.long)), base, dynamo=False, opset_version=17,
                      input_names=['x', 'c'], output_names=['logits', 'mapa'], dynamic_axes={'x': {0: 'B'}, 'c': {0: 'B'}, 'logits': {0: 'B'}, 'mapa': {0: 'B'}})
    import onnx
    from onnxruntime.transformers.float16 import convert_float_to_float16
    from onnxruntime.quantization.shape_inference import quant_pre_process
    vs = {'fp32': base}
    p = os.path.join(pasta, 'critico_fp16.onnx'); onnx.save(convert_float_to_float16(onnx.load(base), keep_io_types=True), p); vs['fp16'] = p
    pre = os.path.join(pasta, 'critico_pre.onnx'); quant_pre_process(base, pre)          # dobra BatchNorm na Conv e infere formas
    cal = amostras(a.dados, 'treino', a.n_calib, 7, defeitos, 0.5)
    janelas = [to_tensor(place_native(x, S)).numpy() for x, _ in cal]
    lotes = [{'x': np.stack(janelas[i:i + 16]), 'c': np.zeros(len(janelas[i:i + 16]), np.int64)} for i in range(0, len(janelas), 16)]
    nomes = [n.name for n in onnx.load(pre).graph.node]
    sensiveis = [n for n in nomes if any(k in n for k in ('film', '/lat', '/dec', '/critic', 'Mul', 'Add'))]
    pontas = [n for n in nomes if n.startswith('/b1/b1.0/') or '/critic' in n]     # 1ª convolução e classificador
    for nome, excl, met in (('int8_tudo', [], CalibrationMethod.MinMax), ('int8_parcial', sensiveis, CalibrationMethod.MinMax),
                            ('int8_percentil', pontas, CalibrationMethod.Percentile)):
        p = os.path.join(pasta, f'critico_{nome}.onnx')
        quantize_static(pre, p, Leitor(lotes), quant_format=QuantFormat.QDQ, per_channel=True, reduce_range=True,
                        activation_type=QuantType.QUInt8, weight_type=QuantType.QInt8, calibrate_method=met,
                        nodes_to_exclude=excl, extra_options={'CalibPercentile': 99.99})
        vs[nome] = p
    so = ort.SessionOptions(); so.intra_op_num_threads = a.threads; so.inter_op_num_threads = 1
    sess = {k: ort.InferenceSession(v, so, providers=['CPUExecutionProvider']) for k, v in vs.items()}
    tam = {k: round(os.path.getsize(v) / 2 ** 20, 2) for k, v in vs.items()}

    teste = amostras(a.dados, 'teste', a.n, 11, defeitos, 0.6)
    res = {'threads': a.threads, 'n': len(teste), 'tamanho_mb': tam, 'variantes': {}}
    saidas = {}
    for nome, s in sess.items():
        px.nc = OrtNet(s); saidas[nome] = [px.avaliar(x) for x, _ in teste]
    ref = saidas['fp32']; rot = [d for _, d in teste]
    for nome, sai in saidas.items():
        dif = np.array([[abs(o['p'][d] - r['p'][d]) for d in defeitos] for o, r in zip(sai, ref)])
        hip = np.mean([[(o['p'][d] >= R.LIMIAR_HIPOTESE) == (r['p'][d] >= R.LIMIAR_HIPOTESE) for d in defeitos] for o, r in zip(sai, ref)])
        aucs = [auc(np.array([o['p'][d] for o, y in zip(sai, rot) if y == d]), np.array([o['p'][d] for o, y in zip(sai, rot) if y == 'limpo'])) for d in defeitos]
        aucs = [x for x in aucs if x is not None]
        md = np.mean([np.abs(o['mapa'] - r['mapa']).mean() for o, r in zip(sai, ref)])
        mr = np.mean([((o['mapa'] >= R.LIMIAR_REGIAO) == (r['mapa'] >= R.LIMIAR_REGIAO)).mean() for o, r in zip(sai, ref)])
        res['variantes'][nome] = {'dif_prob_media': round(float(dif.mean()), 4), 'dif_prob_max': round(float(dif.max()), 4),
                                  'concorda_hipotese': round(float(hip), 4), 'auc_media': round(float(np.mean(aucs)), 4),
                                  'mapa_dif_media': round(float(md), 4), 'mapa_concorda_regiao': round(float(mr), 4)}
        print(nome, json.dumps(res['variantes'][nome]), flush=True)

    rev = {}; tempos = {}
    for nome, s in sess.items():
        px.nc = OrtNet(s); t0 = time.time()
        rev[nome] = [R.revisar(px, x)[0] for x, _ in teste[:a.n_revisor]]
        tempos[f'revisar_{nome}'] = round((time.time() - t0) / a.n_revisor, 3)
        t0 = time.time()
        for x, _ in teste[:50]: px.avaliar(x)
        tempos[f'avaliar_{nome}'] = round((time.time() - t0) / 50, 4)
    px.nc = nc; t0 = time.time()
    for x, _ in teste[:50]: px.avaliar(x)
    tempos['avaliar_pytorch_fp32'] = round((time.time() - t0) / 50, 4)
    chave = lambda r: {(d['defeito'], d['estado']) for d in r['defeitos']}
    for nome, rs in rev.items():
        por_img = np.mean([chave(o) == chave(f) for o, f in zip(rs, rev['fp32'])])
        uni = sum(len(chave(o) | chave(f)) for o, f in zip(rs, rev['fp32'])); inter = sum(len(chave(o) & chave(f)) for o, f in zip(rs, rev['fp32']))
        res['variantes'][nome]['revisor_imagens_iguais'] = round(float(por_img), 4)
        res['variantes'][nome]['revisor_hipoteses_iguais'] = round(inter / max(1, uni), 4)
    res['segundos'] = tempos
    print(json.dumps({k: {kk: v[kk] for kk in ('revisor_imagens_iguais', 'revisor_hipoteses_iguais')} for k, v in res['variantes'].items()}), flush=True)
    print(json.dumps({'tamanho_mb': tam, 'segundos': tempos}), flush=True)
    json.dump(res, open(os.path.join(pasta, 'resultado_quantizacao.json'), 'w'), indent=1, ensure_ascii=False)

if __name__ == '__main__':
    main()
