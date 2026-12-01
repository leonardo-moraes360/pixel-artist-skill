"""pixely — revisor em 3 camadas (ideia do dono, 2026-11-30), sobre o crítico com mapa de defeito do v0.5.

Camada 1, decodificar: normaliza a imagem (escala nativa, alfa, recorte), roda o pixely (probabilidade por defeito e mapa
por pixel, condicionados ao realismo pedido) e monta hipóteses: defeito provável + região onde o mapa o localiza.
Camada 2, tentar invalidar (loop com parada): para cada hipótese testável, aplica uma CORREÇÃO CONTRAFACTUAL só na região
(ex.: tirar os pixels isolados, binarizar o alfa, trocar o contorno preto pelo tom escuro do material) e pontua de novo.
Se a probabilidade do defeito cai bastante, a hipótese é confirmada; se não muda, é invalidada; se fica no meio, volta
com a região ampliada. As correções confirmadas são aplicadas e a imagem corrigida é reavaliada (podem surgir hipóteses
novas). Para quando nenhuma hipótese muda de estado ou no limite de voltas.
Camada 3, conferir e codificar: cada defeito que sobrou deve se manter com a imagem espelhada e com o matiz girado de
leve. Conflitos (ex.: `flat` e `rgb_float` na mesma imagem) e regras de realismo também são conferidos. O que não fecha
volta à camada 2 (limite de retornos). No fim, gera um relatório JSON com defeito, estado, região, evidência e a regra
da skill a aplicar, e opcionalmente a imagem corrigida e um painel.

Uso: python3 -I pixely/revisor.py sprite.png [--realismo realista] [--run runs/v05 | --onnx pacote] [--corrigido saida.png] [--painel painel.png]
Com `--onnx` (pasta de `integracao/exportar.py`) roda sem PyTorch, no ONNX Runtime.
"""
import os, sys, json, argparse, colorsys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely.imagem import to_array, place_native, hue_rotate, native_scale, fit_canvas, sigmoid, softmax
from pixely import corrupt as C

LIMIAR_HIPOTESE = 0.35      # probabilidade mínima para virar hipótese
LIMIAR_REGIAO = 0.5         # pixel entra na região do defeito
CONFIRMA = 0.15             # queda mínima de probabilidade após a correção para confirmar
INVALIDA = 0.05             # queda abaixo disso invalida (a correção não mexeu na crença do modelo)
MAX_MUDANCA = 0.35          # correção que muda mais que isso da imagem não é teste justo
MAX_VOLTAS, MAX_RETORNOS = 4, 2

REGRA = {   # §6 do SKILL.md (0.12): o que fazer com cada defeito
    'flat': 'Sombra em volume: cada peça com 2-3 tons, massa de sombra oposta à luz (preenchimento chapado é defeito).',
    'pillow': 'Proibido pillow shading: valor pela forma (seções transversais), nunca pela distância à borda.',
    'bandas': 'Planos de valor com meio-tom; no hiper-realista, cor quebrada em aglomerados de 2-5 px.',
    'chuvisco': 'Pixel solto em área plana nunca é aceito: limpe órfãos (exceto AA, textura e detalhe intencionais).',
    'contorno_preto': 'Contorno conforme o realismo: seletivo a partir de estilizado, com o tom escuro do próprio material.',
    'reamostrado': 'Decida no tamanho real; nada de reamostrar, borrar ou JPEG: refaça na grade de pixel.',
    'doubles': 'Linhas de 1 px sem doubles (pixels redundantes em L); espessura constante.',
    'degraus': 'Diagonais e curvas com degraus regulares e monotônicos (1-1-2-3-2-1-1), nunca erráticos.',
    'alfa_parcial': 'Alfa binário em tudo: glow, sombra e AA usam cor opaca da paleta, nunca transparência parcial.',
    'rgb_float': 'Nunca ajuste RGB em float na imagem toda: ande na rampa do material ordenada por luminância.',
    'preto_puro': 'Sombras com tons da paleta, nunca preto puro.',
    'grade': 'Grade de pixel íntegra: sem linhas ou colunas duplicadas e sem cores misturadas na fronteira dos blocos.',
}

# ------------------------------------------------------------------ modelo
class _Base:
    """Interface que o revisor usa: `defeitos`, `mc`, `avaliar(a, realismo)`, `categoria(a)`. Os backends só
    implementam `_critico(x, c)` -> (logits (B, K), mapa (B, K, S, S) ou None) e `_categoria(x)` -> (logits, logits de modo
    ou None), tudo em numpy."""
    def _meta(self, mc, mk):
        self.mc, self.mk = mc, mk
        self.defeitos = list(mc.get('defeitos'))[1:]
        self.conds = mc.get('condicoes') or []
        self.tem_mapa = bool(mc.get('mapa'))
        self.S = mc['critic_canvas']

    def _janelas(self, a):
        """[(janela SxS, y_img, x_img, y_can, x_can, h, w)]: onde cada pedaço da imagem caiu no canvas."""
        H, W = a.shape[:2]; S = self.S
        if H <= S and W <= S:
            return [(place_native(a, S), 0, 0, (S - H) // 2, (S - W) // 2, H, W)]
        st = S // 2
        ys = sorted({max(0, v) for v in list(range(0, max(1, H - S + 1), st)) + ([H - S] if H > S else [])})
        xs = sorted({max(0, v) for v in list(range(0, max(1, W - S + 1), st)) + ([W - S] if W > S else [])})
        out = []
        for y in ys:
            for x in xs:
                p = a[y:y + S, x:x + S]
                if (p[..., 3] > 0).any(): out.append((place_native(p, S), y, x, (S - p.shape[0]) // 2, (S - p.shape[1]) // 2, p.shape[0], p.shape[1]))
        return out

    def avaliar(self, a, realismo='desconhecido'):
        """Probabilidade por defeito (média entre janelas), P(limpo) e mapa (H, W, K) na resolução da imagem."""
        H, W = a.shape[:2]; K = len(self.defeitos)
        js = self._janelas(a)
        x = np.stack([to_array(j[0]) for j in js])
        ci = self.conds.index(realismo) if realismo in self.conds else 0
        o, m = self._critico(x, np.full(len(js), ci, np.int64))
        p = sigmoid(o.astype(np.float32)); m = sigmoid(m.astype(np.float32)) if m is not None else None   # float32, como o torch
        soma = np.zeros((H, W, K)); n = np.zeros((H, W, 1))
        if m is not None:
            for (_, y, x0, yc, xc, h, w), mm in zip(js, m):
                soma[y:y + h, x0:x0 + w] += mm[:, yc:yc + h, xc:xc + w].transpose(1, 2, 0); n[y:y + h, x0:x0 + w] += 1
        mapa = soma / np.maximum(n, 1)
        return {'p': dict(zip(self.defeitos, p.mean(0).round(4).tolist())), 'limpo': float(np.prod(1 - p, 1).mean()),
                'mapa': mapa if m is not None else None}

    def categoria(self, a):
        ok, om = self._categoria(to_array(fit_canvas(a))[None])
        pk = softmax(ok.astype(np.float64))[0]; cats = self.mk['categorias']
        out = {'categoria': cats[int(pk.argmax())]}
        if om is not None and self.mk.get('modos'): out['modo'] = self.mk['modos'][int(softmax(om.astype(np.float64))[0].argmax())]
        return out

class Pixely(_Base):
    """Backend PyTorch (checkpoints `best_critic.pt` e `best_cat.pt` do run)."""
    def __init__(self, run):
        import torch
        from pixely.predict import load_run
        from pixely.train import DEV
        self.torch, self.dev = torch, DEV
        mc, self.nc, mk, self.nk = load_run(run); self._meta(mc, mk)

    def _critico(self, x, c):
        t = self.torch
        with t.no_grad():
            xt = t.from_numpy(x).to(self.dev); ct = t.from_numpy(c).to(self.dev)
            if self.tem_mapa:
                o, m = self.nc.critic_e_mapa(xt, ct); return o.float().cpu().numpy(), m.float().cpu().numpy()
            return self.nc(xt, 'critic', ct).float().cpu().numpy(), None

    def _categoria(self, x):
        t = self.torch
        with t.no_grad():
            ok, om = self.nk(t.from_numpy(x).to(self.dev), 'both')
            return ok.float().cpu().numpy(), (om.float().cpu().numpy() if om is not None else None)

class PixelyOnnx(_Base):
    """Backend ONNX Runtime, sem PyTorch: pasta com `critico.onnx`, `categoria.onnx` e `meta.json` (gerada por
    `integracao/exportar.py`)."""
    def __init__(self, pasta, threads=4):
        import onnxruntime as ort
        meta = json.load(open(os.path.join(pasta, 'meta.json'))); self._meta(meta['critico'], meta['categoria'])
        so = ort.SessionOptions(); so.intra_op_num_threads = threads; so.inter_op_num_threads = 1
        self.sc = ort.InferenceSession(os.path.join(pasta, 'critico.onnx'), so, providers=['CPUExecutionProvider'])
        self.sk = ort.InferenceSession(os.path.join(pasta, 'categoria.onnx'), so, providers=['CPUExecutionProvider'])
        self.versao = meta.get('versao', {})

    def _critico(self, x, c):
        o, m = self.sc.run(None, {'x': x, 'c': c}); return o, m

    def _categoria(self, x):
        r = self.sk.run(None, {'x': x}); return r[0], (r[1] if len(r) > 1 else None)

# ------------------------------------------------------------------ correções contrafactuais (só na região)
def _vizinhos_iguais(a):
    """Quantos dos 8 vizinhos têm exatamente a mesma cor (RGBA)."""
    P = np.pad(a, ((1, 1), (1, 1), (0, 0))); H, W = a.shape[:2]; n = np.zeros((H, W), int)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx: n += np.all(P[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] == a, -1)
    return n

def _moda_vizinhos(a, y, x):
    H, W = a.shape[:2]; cand = {}
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            yy, xx = y + dy, x + dx
            if (dy or dx) and 0 <= yy < H and 0 <= xx < W and a[yy, xx, 3] > 0:
                k = tuple(a[yy, xx]); cand[k] = cand.get(k, 0) + 1
    return np.array(max(cand, key=cand.get), np.uint8) if cand else a[y, x]

def corrige_chuvisco(a, reg):
    b = a.copy(); op = a[..., 3] > 0
    iso = reg & op & (_vizinhos_iguais(a) == 0) & ndi.binary_erosion(op)
    for y, x in zip(*np.nonzero(iso)): b[y, x] = _moda_vizinhos(a, y, x)
    return b

def corrige_alfa(a, reg):
    b = a.copy(); al = b[..., 3]
    al[reg] = np.where(al[reg] >= 128, 255, 0); b[al == 0] = 0
    return b

def _tom_escuro_vizinho(a, alvo, fonte):
    """Para cada pixel de `alvo`, o tom mais escuro do material do pixel de `fonte` mais próximo."""
    b = a.copy()
    if not fonte.any() or not alvo.any(): return b
    mat, *_ = C.materials(a)
    _, (iy, ix) = ndi.distance_transform_edt(~fonte, return_indices=True)
    L = C._lab(a[..., :3])[..., 0]
    for y, x in zip(*np.nonzero(alvo)):
        m = mat[iy[y, x], ix[y, x]]
        msk = (mat == m) & fonte
        if not msk.any(): continue
        ys, xs = np.nonzero(msk); j = np.argmin(L[ys, xs])
        b[y, x, :3] = a[ys[j], xs[j], :3]
    return b

def corrige_contorno(a, reg):
    op = a[..., 3] > 0; borda = op & ~ndi.binary_erosion(op)
    L = C._lab(a[..., :3])[..., 0]
    preto = reg & borda & (L < 25)
    return _tom_escuro_vizinho(a, preto, op & ~borda & (L >= 25))

def corrige_preto(a, reg):
    op = a[..., 3] > 0
    puro = reg & op & (a[..., :3].astype(int).sum(-1) < 30)
    return _tom_escuro_vizinho(a, puro, op & ~puro)

def corrige_paleta(a, reg, max_cores=32):
    """Reamostrado, grade e rgb_float: encaixa os pixels da região nas cores dominantes (a paleta 'de verdade')."""
    op = a[..., 3] > 0
    cols, cnt = np.unique(a[op][:, :3], axis=0, return_counts=True)
    dom = cols[np.argsort(-cnt)[:max_cores]]
    dom = dom[cnt[np.argsort(-cnt)[:max_cores]] >= max(2, 0.004 * op.sum())]
    if len(dom) < 2: return a.copy()
    b = a.copy(); m = reg & op
    v = a[m][:, :3].astype(int)
    b[m, :3] = dom[np.argmin(((v[:, None] - dom[None].astype(int)) ** 2).sum(-1), 1)]
    return b

CORRIGE = {'chuvisco': corrige_chuvisco, 'alfa_parcial': corrige_alfa, 'contorno_preto': corrige_contorno,
           'preto_puro': corrige_preto, 'reamostrado': corrige_paleta, 'grade': corrige_paleta, 'rgb_float': corrige_paleta}

# ------------------------------------------------------------------ camadas
def preparar(a, defeitos_modelo):
    a = a.copy()
    if 'alfa_parcial' in defeitos_modelo: a[a[..., 3] == 0] = 0
    else: a[a[..., 3] < 128] = 0; a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    ys, xs = np.nonzero(a[..., 3]); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = native_scale(a)
    return (a[::k, ::k] if k > 1 else a), k

def camada1(px, a, realismo):
    av = px.avaliar(a, realismo); hip = {}
    for i, d in enumerate(px.defeitos):
        prob = av['p'][d]
        reg = (av['mapa'][..., i] >= LIMIAR_REGIAO) if av['mapa'] is not None else np.zeros(a.shape[:2], bool)
        if prob >= LIMIAR_HIPOTESE:
            hip[d] = {'defeito': d, 'prob': prob, 'regiao': reg if reg.any() else (a[..., 3] > 0), 'estado': 'aberta',
                      'regiao_do_mapa': bool(reg.any()), 'voltas': 0, 'evidencia': []}
    return av, hip

def camada2(px, a, realismo, hip, av):
    """Testa cada hipótese aberta por correção contrafactual; devolve a imagem com as correções confirmadas aplicadas."""
    for h in hip.values():
        if h['estado'] not in ('aberta', 'instavel', 'inconclusiva'): continue
        d = h['defeito']; h['voltas'] += 1
        if d not in CORRIGE:
            h['estado'] = 'apenas_modelo'; h['evidencia'].append('sem teste contrafactual para este defeito; vale a probabilidade do modelo')
            continue
        reg = h['regiao'] if h['estado'] == 'aberta' else (a[..., 3] > 0)       # na volta seguinte, a imagem inteira
        b = CORRIGE[d](a, reg); mud = C.changed_frac(a, b)
        if mud == 0:
            h['estado'] = 'invalidada'; h['evidencia'].append('a correção não encontrou nada a mudar na região'); continue
        if mud > MAX_MUDANCA:
            h['estado'] = 'apenas_modelo'; h['evidencia'].append(f'correção mudaria {mud:.0%} da imagem: teste injusto'); continue
        pb = px.avaliar(b, realismo)['p'][d]; queda = h['prob'] - pb
        h['prob_corrigida'] = round(pb, 4); h['mudanca'] = round(mud, 4)
        if queda >= CONFIRMA and pb < 0.7 * h['prob']:
            h['estado'] = 'confirmada'; h['correcao'] = b
            h['evidencia'].append(f'corrigir {mud:.1%} dos pixels derrubou P({d}) de {h["prob"]:.2f} para {pb:.2f}')
        elif queda < INVALIDA:
            h['estado'] = 'invalidada'; h['evidencia'].append(f'corrigir a região não mudou P({d}) ({h["prob"]:.2f} -> {pb:.2f})')
        else:
            h['estado'] = 'inconclusiva' if h['voltas'] < MAX_VOLTAS else 'apenas_modelo'
            h['evidencia'].append(f'queda parcial de P({d}): {h["prob"]:.2f} -> {pb:.2f}')
    return hip

def camada3(px, a, realismo, hip):
    """Confere as hipóteses que sobraram: invariância a espelho e a matiz leve, conflitos e realismo."""
    vivas = [h for h in hip.values() if h['estado'] in ('confirmada', 'apenas_modelo')]
    if not vivas: return []
    pf = px.avaliar(a[:, ::-1].copy(), realismo)['p']; ph = px.avaliar(hue_rotate(a, 0.06), realismo)['p']
    voltar = []
    for h in vivas:
        d = h['defeito']; m = min(pf[d], ph[d])
        if m < 0.6 * LIMIAR_HIPOTESE:
            h['evidencia'].append(f'instável: espelhada {pf[d]:.2f}, matiz girado {ph[d]:.2f}'); h['estado'] = 'instavel'; voltar.append(d)
        else:
            h['evidencia'].append(f'estável a espelho ({pf[d]:.2f}) e matiz ({ph[d]:.2f})')
    if realismo == 'chibi' and 'contorno_preto' in hip and hip['contorno_preto']['estado'] in ('confirmada', 'apenas_modelo'):
        hip['contorno_preto']['estado'] = 'invalidada'; hip['contorno_preto']['evidencia'].append('contorno completo é correto em chibi (§6)')
    if all(k in hip and hip[k]['estado'] in ('confirmada', 'apenas_modelo') for k in ('flat', 'rgb_float')):
        hip['rgb_float']['evidencia'].append('conflito com flat: gradiente em float e preenchimento chapado na mesma imagem; conferir peça a peça')
    return voltar

def revisar(px, a_bruto, realismo='desconhecido'):
    a, k = preparar(a_bruto, px.mc.get('defeitos') or [])
    av0, hip = camada1(px, a, realismo)
    atual = a; retornos = 0; voltas = 0
    while voltas < MAX_VOLTAS:
        voltas += 1
        antes = {d: h['estado'] for d, h in hip.items()}
        hip = camada2(px, atual, realismo, hip, av0)
        confirmadas = [h for h in hip.values() if h['estado'] == 'confirmada' and 'correcao' in h and not h.get('aplicada')]
        for h in confirmadas:   # aplica as correções confirmadas em sequência (cada uma sobre a imagem já corrigida)
            atual = CORRIGE[h['defeito']](atual, h['regiao'] if h['regiao_do_mapa'] else (atual[..., 3] > 0)); h['aplicada'] = True
        if confirmadas:         # imagem corrigida: hipóteses novas podem aparecer
            _, novas = camada1(px, atual, realismo)
            for d, h in novas.items():
                if d not in hip: h['evidencia'].append('surgiu depois das correções'); hip[d] = h
        if {d: h['estado'] for d, h in hip.items()} == antes and not any(h['estado'] in ('aberta', 'inconclusiva') for h in hip.values()):
            voltar = camada3(px, atual, realismo, hip)
            if voltar and retornos < MAX_RETORNOS: retornos += 1; continue
            break
    avf = px.avaliar(atual, realismo); cat = px.categoria(a)
    ordem = {'confirmada': 0, 'apenas_modelo': 1, 'instavel': 2, 'inconclusiva': 3, 'invalidada': 4}
    defeitos = []
    for h in sorted(hip.values(), key=lambda h: (ordem.get(h['estado'], 9), -h['prob'])):
        ys, xs = np.nonzero(h['regiao'])
        defeitos.append({'defeito': h['defeito'], 'estado': h['estado'], 'prob': round(h['prob'], 3),
                         'prob_apos_correcao': h.get('prob_corrigida'),
                         'regiao': {'caixa_xyxy': [int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1] if len(xs) else None,
                                    'pixels': int(h['regiao'].sum()), 'do_mapa': h['regiao_do_mapa']},
                         'evidencia': h['evidencia'], 'regra': REGRA.get(h['defeito'], '')})
    return {'realismo': realismo, **cat, 'escala_desfeita': k, 'tamanho': [int(a.shape[1]), int(a.shape[0])],
            'limpo_antes': round(av0['limpo'], 3), 'limpo_depois': round(avf['limpo'], 3), 'voltas': voltas, 'retornos': retornos,
            'defeitos': defeitos}, a, atual, av0

def painel(a, corrigida, mapa, defeitos_nomes, caminho, z=4):
    """Original | mapa (defeito mais provável por pixel, colorido) | corrigida."""
    H, W = a.shape[:2]
    def rgb(x):
        al = x[..., 3:4] / 255; bg = np.where((np.indices((H, W)).sum(0) // 2) % 2, 200, 235)[..., None]
        return (x[..., :3] * al + bg * (1 - al)).astype(np.uint8)
    cores = (np.array([colorsys.hsv_to_rgb(i / len(defeitos_nomes), 0.9, 1) for i in range(len(defeitos_nomes))]) * 255).astype(np.uint8)
    base = rgb(a).astype(float) * 0.45
    if mapa is not None:
        top = mapa.argmax(-1); forte = mapa.max(-1) >= LIMIAR_REGIAO
        base[forte] = base[forte] * 0.3 + cores[top[forte]] * 0.7
    out = np.concatenate([rgb(a), np.full((H, 2, 3), 255, np.uint8), base.astype(np.uint8), np.full((H, 2, 3), 255, np.uint8), rgb(corrigida)], 1)
    Image.fromarray(np.repeat(np.repeat(out, z, 0), z, 1)).save(caminho)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('png')
    ap.add_argument('--run', default=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'runs', 'v05'))
    ap.add_argument('--realismo', default='desconhecido', help='chibi | estilizado | realista | hiper_realista')
    ap.add_argument('--onnx', help='pasta exportada por integracao/exportar.py: roda sem PyTorch (ONNX Runtime)')
    ap.add_argument('--corrigido', help='grava a imagem com as correções confirmadas'); ap.add_argument('--painel', help='grava original | mapa | corrigida')
    a = ap.parse_args()
    px = PixelyOnnx(a.onnx) if a.onnx else Pixely(a.run)
    rel, img, corr, av0 = revisar(px, np.array(Image.open(a.png).convert('RGBA')), a.realismo)
    if a.corrigido: Image.fromarray(corr).save(a.corrigido)
    if a.painel: painel(img, corr, av0['mapa'], px.defeitos, a.painel)
    print(json.dumps(rel, ensure_ascii=False, indent=1))

if __name__ == '__main__':
    main()
