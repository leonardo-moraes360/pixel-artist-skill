"""Referência Python da inferência do gerador em ONNX, passo a passo igual ao binário Go
(`internal/engine/gerador/gerador.go`). Serve para gerar os goldens de paridade e medir o pacote exportado.

- Entrada: sprite já preparado (canvas 64x64, RGBA uint8, alfa binário, pés na base), ruído (1, 4, 64, 64) float32.
- g04 (`meta.json` com `gerador.paleta`): paleta da origem em ordem crescente do código RGB (r<<16 | g<<8 | b), no
  máximo 256 cores (as de código maior ficam de fora); `pal` em [-1, 1] e `pm` = 1. Euler com o `x0` do modelo; no
  último passo, argmax dos `logits` (classe 0 = transparente, k >= 1 = cor k-1).
- g02/g03: Euler com `x0` e encaixe na paleta da origem pela menor distância RGB (como `ParaRGBA` no Go).
- Saída recortada pela caixa do alfa.

Goldens (de treino/, com o pacote exportado em runs_gerador/pacote_v06):
  python -m pixely.gerador.onnx_ref --pacote runs_gerador/pacote_v06 --goldens ../internal/testdata/goldens/gerador
"""
import os, json, argparse
import numpy as np
from PIL import Image

DIRS = ['costas', 'esquerda', 'frente', 'direita']
DIRS8 = [
    'costas', 'esquerda', 'frente', 'direita',
    'costas_direita', 'frente_direita', 'frente_esquerda', 'costas_esquerda',
]
TAREFAS = ['direcao', 'proximo_quadro', 'interpolar_keyframes']
LADO, KMAX = 64, 256

def para_array(a):
    x = a.astype(np.float32) / 255.0
    al = x[..., 3:4]
    return np.concatenate([(x[..., :3] * 2 - 1) * al, al * 2 - 1], -1).transpose(2, 0, 1)[None].astype(np.float32)

def paleta(a, b=None):
    """Códigos RGB únicos dos pixels opacos (de `a`, ou união de `a` e `b`), em ordem crescente, no máximo KMAX."""
    imgs = [a] + ([b] if b is not None else [])
    partes = []
    for im in imgs:
        op = im[..., 3] > 0
        if op.any():
            partes.append((im[op][:, 0].astype(np.int64) << 16) | (im[op][:, 1].astype(np.int64) << 8) | im[op][:, 2].astype(np.int64))
    return np.unique(np.concatenate(partes))[:KMAX] if partes else np.zeros(0, np.int64)

def rgb_de(cod):
    return np.stack([(cod >> 16) & 255, (cod >> 8) & 255, cod & 255], -1).astype(np.uint8)

def recortar(out):
    ys, xs = np.nonzero(out[..., 3] > 0)
    return out[ys.min():ys.max() + 1, xs.min():xs.max() + 1] if len(ys) else out

def gerar(sessao, src, de, para, tarefa, passos, ruido, usa_paleta, recorte=True, usa_cfg=False, cfg=1.0,
          lado=LADO, n_dirs=4, usa_kf=False, src2=None, pos_kf=0.0):
    dlista = DIRS8 if n_dirs >= 8 else DIRS
    ds, dt, ta = (np.array([v], np.int64) for v in (dlista.index(de), dlista.index(para), TAREFAS.index(tarefa)))
    s = para_array(src); x = ruido.astype(np.float32).copy()
    ts = np.linspace(1, 0, passos + 1, dtype=np.float32)
    usar_cfg = usa_cfg and cfg != 1.0
    ent = {'src': s, 'ds': ds, 'dt': dt, 'ta': ta}
    if usa_kf:
        s2_img = src2 if src2 is not None else np.zeros((lado, lado, 4), np.uint8)
        s2 = para_array(s2_img)
        ent['src2'] = s2
        ent['pos'] = np.array([pos_kf], np.float32)
    if usa_paleta:
        cod = paleta(src, src2 if usa_kf and src2 is not None else None)
        ent['pal'] = (rgb_de(cod).astype(np.float32) / 255.0 * 2 - 1)[None]; ent['pm'] = np.ones((1, len(cod)), np.float32)
        if usa_cfg and not usar_cfg:
            ent['dc'] = np.array([0.0], np.float32)
    if usar_cfg:
        ent2 = {
            'src': np.concatenate([s, s], 0),
            'ds': np.array([ds[0], ds[0]], np.int64),
            'dt': np.array([dt[0], dt[0]], np.int64),
            'ta': np.array([ta[0], ta[0]], np.int64),
            'pal': np.concatenate([ent['pal'], ent['pal']], 0),
            'pm': np.concatenate([ent['pm'], ent['pm']], 0),
            'dc': np.array([0.0, 1.0], np.float32),
        }
        if usa_kf:
            ent2['src2'] = np.concatenate([ent['src2'], ent['src2']], 0)
            ent2['pos'] = np.array([pos_kf, pos_kf], np.float32)
    logits = None
    for i in range(passos):
        t, tn = ts[i], ts[i + 1]
        if usar_cfg:
            res = sessao.run(None, ent2 | {'xt': np.concatenate([x, x], 0), 't': np.array([t, t], np.float32)})
            x0c, x0u = res[0][:1], res[0][1:]
            x0 = np.clip(x0u + np.float32(cfg) * (x0c - x0u), -1.0, 1.0).astype(np.float32)
            if tn <= 0:
                lc, lu = res[1][:1], res[1][1:]
                logits = lu + np.float32(cfg) * (lc - lu)
        else:
            res = sessao.run(None, ent | {'xt': x, 't': np.array([t], np.float32)})
            x0 = res[0]
            if usa_paleta: logits = res[1]
        if tn <= 0: x = x0; break
        x = x + (tn - t) * (x - x0) / t
    out = np.zeros((lado, lado, 4), np.uint8)
    if usa_paleta:
        k = logits[0].argmax(0)
        op = k > 0; out[op, :3] = rgb_de(cod[k[op] - 1]); out[op, 3] = 255
    else:
        a = x[0].transpose(1, 2, 0); op = a[..., 3] > 0; out[op, 3] = 255
        pal = rgb_de(paleta(src)).astype(np.float64)
        if len(pal):
            rgb = (np.clip((a[..., :3] + 1) / 2, 0, 1) * 255).astype(np.float32).astype(np.float64)[op]
            out[op, :3] = pal[np.argmin(((rgb[:, None] - pal[None]) ** 2).sum(-1), 1)].astype(np.uint8)
    return recortar(out) if recorte else out

def sessao(pacote):
    import onnxruntime as ort
    op = ort.SessionOptions(); op.intra_op_num_threads = 4; op.inter_op_num_threads = 1
    s = ort.InferenceSession(os.path.join(pacote, 'gerador.onnx'), op, providers=['CPUExecutionProvider'])
    meta = json.load(open(os.path.join(pacote, 'meta.json')))
    g = meta.get('gerador', {})
    return s, bool(g.get('paleta')), bool(g.get('cfg')), float(g.get('cfg_padrao', 1.0)), int(g.get('lado', 64)), int(g.get('n_dirs', 4)), bool(g.get('keyframes', False))

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--pacote', required=True); ap.add_argument('--goldens', required=True)
    a = ap.parse_args(); s, pal, usa_cfg, cfg_padrao, lado, n_dirs, usa_kf = sessao(a.pacote)
    casos = json.load(open(os.path.join(a.goldens, 'indice.json')))
    for c in casos:
        src = np.array(Image.open(os.path.join(a.goldens, c['id'] + '_src.png')).convert('RGBA'))
        ruido = np.load(os.path.join(a.goldens, c['id'] + '_ruido.npy'))
        out = gerar(s, src, c['de'], c['para'], c['tarefa'], c['passos'], ruido, pal, usa_cfg=usa_cfg, cfg=cfg_padrao, lado=lado, n_dirs=n_dirs, usa_kf=usa_kf)
        Image.fromarray(out).save(os.path.join(a.goldens, c['id'] + '_esperado.png'))
        print(c['id'], out.shape)

if __name__ == '__main__':
    main()
