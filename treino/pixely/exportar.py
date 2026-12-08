"""Exporta o pacote de modelos que o binário `pixely` embute: crítico fp16, categoria fp16, gerador int8 dinâmico
parcial (formatos em docs/resultados/quantizacao.md), `meta.json` (metadados e hash de cada modelo), LICENCAS.md,
MODEL_CARD.md e ATRIBUICOES.md.

Uso (de treino/, com o extra `treino` instalado):
  python -m pixely.exportar [--run runs/v05] [--gerador runs_gerador/g04] [--saida runs_gerador/pacote]
Publicação: docs/desenvolvimento/release.md.
"""
import os, json, hashlib, argparse, tempfile
import torch
import onnx
from onnxruntime.transformers.float16 import convert_float_to_float16
from onnxruntime.quantization import quantize_dynamic, QuantType
from pixely.critico.train import load_checkpoint, build_net
from pixely.gerador import modelo as M
from pixely.gerador import modelo_paleta as MP

AQUI = os.path.dirname(os.path.abspath(__file__))
RAIZ = os.path.join(AQUI, '..')                      # treino/
DATASETS = os.path.join(RAIZ, '..', 'datasets')

# camadas do gerador que ficam em fp32 na quantização int8 (condição, timestep, entrada e saída)
SENSIVEIS = ('ada', 't_mlp', 'kf_mlp', 'entrada', 'saida', 'e_src', 'e_tgt', 'e_tar', 'cor', 'transp', 'stem_hi', 'down', 'dec_')   # cor/transp: g04; stem/dec: g09; kf_mlp: v2

def carregar_critico(run):
    """(meta, rede) do crítico e da categoria de um run (best_critic.pt e best_cat.pt)."""
    out = []
    for nome in ('best_critic.pt', 'best_cat.pt'):
        meta, sd = load_checkpoint(os.path.join(run, nome))
        net = build_net(meta); net.load_state_dict(sd); out += [meta, net.cpu().eval()]
    return out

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

class Passo(torch.nn.Module):
    def __init__(self, rede): super().__init__(); self.rede = rede
    def forward(self, xt, src, t, ds, dt, ta): return self.rede(xt, src, t, ds, dt, ta)

class PassoPaleta(torch.nn.Module):
    """g04: a paleta da origem entra como `pal` (B, K, 3) em [-1, 1], em ordem crescente do código RGB, e `pm` (B, K)
    float (1 = cor válida). Saídas: `x0` (mistura das cores pelo softmax, para o passo de Euler) e `logits`
    (B, 1+K, H, W; classe 0 = transparente), para o argmax do último passo."""
    def __init__(self, rede): super().__init__(); self.rede = rede
    def forward(self, xt, src, t, ds, dt, ta, pal, pm):
        logits, x0 = self.rede(xt, src, t, ds, dt, ta, pal, pm > 0.5); return x0, logits

class PassoPaletaCFG(torch.nn.Module):
    """g08: como PassoPaleta, com `dc` (B,) float32 (1 = soltar condição para Classifier-Free Guidance)."""
    def __init__(self, rede): super().__init__(); self.rede = rede
    def forward(self, xt, src, t, ds, dt, ta, pal, pm, dc):
        logits, x0 = self.rede(xt, src, t, ds, dt, ta, pal, pm > 0.5, drop_cond=dc > 0.5); return x0, logits

class PassoPaletaKF(torch.nn.Module):
    """v2 (keyframes): adiciona `src2` (keyframe final) e `pos` (posição relativa em (0, 1))."""
    def __init__(self, rede): super().__init__(); self.rede = rede
    def forward(self, xt, src, src2, t, pos, ds, dt, ta, pal, pm):
        logits, x0 = self.rede(xt, src, t, ds, dt, ta, pal, pm > 0.5, src2=src2, pos_kf=pos); return x0, logits

class PassoPaletaKFCFG(torch.nn.Module):
    """v2 (keyframes + CFG): adiciona `src2`, `pos` e `dc`."""
    def __init__(self, rede): super().__init__(); self.rede = rede
    def forward(self, xt, src, src2, t, pos, ds, dt, ta, pal, pm, dc):
        logits, x0 = self.rede(xt, src, t, ds, dt, ta, pal, pm > 0.5, drop_cond=dc > 0.5, src2=src2, pos_kf=pos); return x0, logits

def exportar_gerador(rede, caminho, com_cfg=False):
    M.Bloco.forward = _bloco_sdpa
    L = getattr(rede, 'lado', 64)
    B = 2; x = torch.randn(B, 4, L, L); i = torch.zeros(B, dtype=torch.long)
    if isinstance(rede, MP.GeradorPaleta):
        K = 5; pal = torch.rand(B, K, 3) * 2 - 1; pm = torch.ones(B, K)
        com_kf = bool(getattr(rede, 'keyframes', False))
        if com_kf:
            pos = torch.tensor([0.5, 0.5])
            if com_cfg:
                dc = torch.tensor([0.0, 1.0])
                nomes = ['xt', 'src', 'src2', 't', 'pos', 'ds', 'dt', 'ta', 'pal', 'pm', 'dc']
                eixos = {n: {0: 'B'} for n in ['xt', 'src', 'src2', 't', 'pos', 'ds', 'dt', 'ta', 'dc', 'x0']} | {'pal': {0: 'B', 1: 'K'}, 'pm': {0: 'B', 1: 'K'}, 'logits': {0: 'B', 1: 'K1'}}
                torch.onnx.export(PassoPaletaKFCFG(rede).eval(), (x, x, x, torch.rand(B), pos, i, i, i, pal, pm, dc), caminho, dynamo=False, opset_version=17,
                                  input_names=nomes, output_names=['x0', 'logits'], dynamic_axes=eixos)
                return
            nomes = ['xt', 'src', 'src2', 't', 'pos', 'ds', 'dt', 'ta', 'pal', 'pm']
            eixos = {n: {0: 'B'} for n in ['xt', 'src', 'src2', 't', 'pos', 'ds', 'dt', 'ta', 'x0']} | {'pal': {0: 'B', 1: 'K'}, 'pm': {0: 'B', 1: 'K'}, 'logits': {0: 'B', 1: 'K1'}}
            torch.onnx.export(PassoPaletaKF(rede).eval(), (x, x, x, torch.rand(B), pos, i, i, i, pal, pm), caminho, dynamo=False, opset_version=17,
                              input_names=nomes, output_names=['x0', 'logits'], dynamic_axes=eixos)
            return
        if com_cfg:
            dc = torch.tensor([0.0, 1.0])
            nomes = ['xt', 'src', 't', 'ds', 'dt', 'ta', 'pal', 'pm', 'dc']
            eixos = {n: {0: 'B'} for n in nomes[:6] + ['dc', 'x0']} | {'pal': {0: 'B', 1: 'K'}, 'pm': {0: 'B', 1: 'K'}, 'logits': {0: 'B', 1: 'K1'}}
            torch.onnx.export(PassoPaletaCFG(rede).eval(), (x, x, torch.rand(B), i, i, i, pal, pm, dc), caminho, dynamo=False, opset_version=17,
                              input_names=nomes, output_names=['x0', 'logits'], dynamic_axes=eixos)
            return
        nomes = ['xt', 'src', 't', 'ds', 'dt', 'ta', 'pal', 'pm']
        eixos = {n: {0: 'B'} for n in nomes[:6] + ['x0']} | {'pal': {0: 'B', 1: 'K'}, 'pm': {0: 'B', 1: 'K'}, 'logits': {0: 'B', 1: 'K1'}}
        torch.onnx.export(PassoPaleta(rede).eval(), (x, x, torch.rand(B), i, i, i, pal, pm), caminho, dynamo=False, opset_version=17,
                          input_names=nomes, output_names=['x0', 'logits'], dynamic_axes=eixos)
        return
    torch.onnx.export(Passo(rede).eval(), (x, x, torch.rand(B), i, i, i), caminho, dynamo=False, opset_version=17,
                      input_names=['xt', 'src', 't', 'ds', 'dt', 'ta'], output_names=['x0'],
                      dynamic_axes={n: {0: 'B'} for n in ['xt', 'src', 't', 'ds', 'dt', 'ta', 'x0']})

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

REPO = 'https://github.com/leonardo-moraes360/pixel-artist-skill/blob/main'
LICENCAS = """# Licenças dos modelos do pixely

- **Código** (pixely e o binário `pixely`): MIT, ver `LICENSE` do repositório.
- **Crítico e categoria** (pixely {versao_critico}): treinados em {dc_desc}. **Gerador** ({ger}): treinado em {dg_desc}, incluindo
  personagens compostos do Universal LPC e do ElizaWy/LPC e, quando aplicável (`v6s`/`v7s`), renders 3D licenciados de
  modelos abertos.
- Os dados de treino incluem obras CC BY-SA 3.0/4.0 e GPL 2.0+/3.0 (Battle for Wesnoth e add-ons, Cataclysm DDA,
  Universal LPC, Tuxemon, Pixel Dungeon, Mindustry, OpenGFX, Freeciv, ContentDB do Luanti, Stendhal, The Mana World,
  BrowserQuest, Solarus, modelos 3D OpenGameArt/Khronos, entre outros), além de CC0, CC BY/OGA-BY, MIT, Unlicense,
  0BSD, WTFPL, Apache, BSD, Zlib, ISC, LGPL, AGPL, EUPL e MPL. Nenhum dado NC ou ND.
- O pacote **não contém** imagens dos datasets. Ao redistribuir os pesos, mantenha este arquivo e as atribuições
  (`ATRIBUICOES.md`, também em {links}).
"""

def _lista_datasets(valor):
    if isinstance(valor, (list, tuple)):
        itens = [str(x).strip() for x in valor]
    else:
        itens = [x.strip() for x in str(valor).split(',')]
    return [x for x in itens if x]

def _fmt_datasets(ds):
    partes = [f'`{d}` (datasets/{d})' for d in ds]
    return partes[0] if len(partes) == 1 else ', '.join(partes[:-1]) + ' e ' + partes[-1]

def documentos(saida, dc, dg, ger='g04', versao_critico='v0.5'):
    """LICENCAS.md, MODEL_CARD.md e ATRIBUICOES.md (dos datasets usados) ao lado dos modelos, para o binário embutir."""
    dcs = _lista_datasets(dc)
    dgs = _lista_datasets(dg)
    todos = list(dict.fromkeys(dcs + dgs))
    links = ', '.join(f'{REPO}/datasets/{d}/ATRIBUICOES.md' for d in todos)
    open(os.path.join(saida, 'LICENCAS.md'), 'w').write(
        LICENCAS.format(dc_desc=_fmt_datasets(dcs), dg_desc=_fmt_datasets(dgs), ger=ger, links=links, versao_critico=versao_critico)
    )
    mc = os.path.join(RAIZ, 'MODEL_CARD.md')
    if os.path.exists(mc): open(os.path.join(saida, 'MODEL_CARD.md'), 'w').write(open(mc).read())
    with open(os.path.join(saida, 'ATRIBUICOES.md'), 'w') as f:
        for d in todos:
            p = os.path.join(DATASETS, d, 'ATRIBUICOES.md')
            if os.path.exists(p): f.write(f'<!-- {d} -->\n' + open(p).read() + '\n\n')

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--run', default=os.path.join(RAIZ, 'runs', 'v05'))
    ap.add_argument('--gerador', default=os.path.join(RAIZ, 'runs_gerador', 'g04')); ap.add_argument('--saida', default=os.path.join(RAIZ, 'runs_gerador', 'pacote'))
    ap.add_argument('--dados-critico', default='v4'); ap.add_argument('--dados-gerador', default='v6,v6s')
    ap.add_argument('--cfg-padrao', type=float, default=1.6, help='escala CFG padrão gravada no meta.json quando o modelo tem p_cfg > 0')
    a = ap.parse_args(); os.makedirs(a.saida, exist_ok=True); tmp = tempfile.mkdtemp()
    mc, nc, mk, nk = carregar_critico(a.run); S = mc['critic_canvas']; B = 2
    x = torch.zeros(B, 4, S, S); c = torch.zeros(B, dtype=torch.long)
    torch.onnx.export(CM(nc), (x, c), os.path.join(tmp, 'c.onnx'), dynamo=False, opset_version=17, input_names=['x', 'c'],
                      output_names=['logits', 'mapa'], dynamic_axes={'x': {0: 'B'}, 'c': {0: 'B'}, 'logits': {0: 'B'}, 'mapa': {0: 'B'}})
    fp16(os.path.join(tmp, 'c.onnx'), os.path.join(a.saida, 'critico.onnx'))
    K = mk.get('cat_canvas', 64); xk = torch.zeros(B, 4, K, K); saidas = ['logits'] + (['modo'] if mk.get('modos') else [])
    torch.onnx.export(CK(nk), (xk,), os.path.join(tmp, 'k.onnx'), dynamo=False, opset_version=17, input_names=['x'],
                      output_names=saidas, dynamic_axes={n: {0: 'B'} for n in ['x'] + saidas})
    fp16(os.path.join(tmp, 'k.onnx'), os.path.join(a.saida, 'categoria.onnx'))
    ck = torch.load(os.path.join(a.gerador, 'ema.pt'), map_location='cpu', weights_only=False); cfg = ck['cfg']
    com_cfg = bool(cfg.get('paleta')) and float(cfg.get('p_cfg', 0.0)) > 0.0
    com_kf = bool(cfg.get('keyframes', False))
    subpixel = bool(cfg.get('subpixel', False))
    lado = int(cfg.get('lado', 64)); n_dirs = int(cfg.get('n_dirs', 4)); escala = int(cfg.get('escala', 1)); ch_conv = int(cfg.get('ch_conv', 64))
    if cfg.get('paleta'): rede = MP.GeradorPaleta(lado, cfg.get('patch', 2), cfg.get('d', 256), cfg.get('camadas', 8), fdim=cfg.get('fdim', 32), n_dirs=n_dirs, escala=escala, ch_conv=ch_conv, keyframes=com_kf, subpixel=subpixel)
    else: rede = M.GeradorDiT(lado, cfg.get('patch', 2), cfg.get('d', 256), cfg.get('camadas', 8), n_dirs=n_dirs)
    rede.load_state_dict(ck['state_dict']); rede.eval()
    exportar_gerador(rede, os.path.join(tmp, 'g.onnx'), com_cfg=com_cfg)
    nomes = [n.name for n in onnx.load(os.path.join(tmp, 'g.onnx')).graph.node]
    # reduce_range: pesos em 7 bits. Sem ele, em CPU AVX2 sem VNNI o kernel u8s8 satura e a saída diverge (CI da v0.2.0:
    # ~50% dos pixels iguais aos goldens); no VNNI, a qualidade é a mesma (docs/resultados/quantizacao.md)
    quantize_dynamic(os.path.join(tmp, 'g.onnx'), os.path.join(a.saida, 'gerador.onnx'), weight_type=QuantType.QInt8, per_channel=True, reduce_range=True,
                     op_types_to_quantize=['MatMul', 'Gemm'], nodes_to_exclude=[n for n in nomes if any(k in n for k in SENSIVEIS)])
    chaves_c = ('defeitos', 'condicoes', 'mapa', 'critic_canvas', 'multirrotulo', 'dependentes', 'versao')
    meta_ger = {'paleta': bool(cfg.get('paleta')), 'entradas': [i.name for i in onnx.load(os.path.join(tmp, 'g.onnx')).graph.input]}
    if lado != 64: meta_ger['lado'] = lado
    if n_dirs != 4: meta_ger['n_dirs'] = n_dirs
    if escala != 1: meta_ger['escala'] = escala
    if subpixel: meta_ger['subpixel'] = True
    if com_kf: meta_ger['keyframes'] = True
    if com_cfg:
        meta_ger |= {'cfg': True, 'cfg_padrao': float(a.cfg_padrao)}
    meta = {'critico': {k: mc[k] for k in chaves_c if k in mc}, 'categoria': {k: mk[k] for k in ('categorias', 'modos', 'cat_canvas') if k in mk},
            'origem': {'critico': os.path.relpath(a.run, RAIZ), 'gerador': os.path.relpath(a.gerador, RAIZ)},
            'formatos': {'critico': 'fp16', 'categoria': 'fp16', 'gerador': 'int8 dinâmico parcial'},
            'gerador': meta_ger,
            'versao': {n: hash_arquivo(os.path.join(a.saida, f'{n}.onnx')) for n in ('critico', 'categoria', 'gerador')}}
    json.dump(meta, open(os.path.join(a.saida, 'meta.json'), 'w'), indent=1, ensure_ascii=False)
    vc = mc.get('versao', 'v0.5')
    if vc == 'v0.4' and mc.get('mapa'): vc = 'v0.5'
    documentos(a.saida, a.dados_critico, a.dados_gerador, os.path.basename(os.path.normpath(a.gerador)), versao_critico=vc)
    print(json.dumps({'saida': a.saida, 'mb': {n: round(os.path.getsize(os.path.join(a.saida, f'{n}.onnx')) / 2 ** 20, 1) for n in ('critico', 'categoria', 'gerador')},
                      'versao': meta['versao']}, ensure_ascii=False))

if __name__ == '__main__':
    main()
