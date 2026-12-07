"""Vistas do MV-Adapter (processar_mv.py) -> .npz de pares do gerador, no formato de pares_v5.py.

Cada personagem vira uma folha com 1 quadro (quadro 0) nas direções que passaram. As 4 vistas são quantizadas juntas
para uma paleta única de até --cores cores (OKLab k-médias por padrão, ou median cut RGB), para a mesma cor do
personagem ser a mesma em todas as direções, como numa folha real. Suporta --lado 64, 96 ou 128 (formato esparso
automático acima de 64) e filtro geométrico/cromático contra rotação de azimute de 90° e pares esquerda/direita
inconsistentes. Todo o conjunto é split de treino (validação e teste seguem só com dado real).

Uso (de treino/):
  python ../experiments/ia_sintetico/pares_ia.py raw_ia/mv1 raw_ia/mv2 \\
    --saida runs_gerador/dados/v8_ia_mv_96_oklab.npz --lado 96 --cores 64
"""
import argparse, json, collections, sys
from pathlib import Path
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'treino'))
from pixely.gerador.pares_v5 import recolocar, DIRS  # noqa: E402


def _srgb_para_oklab(rgb):
    """rgb uint8/float [0..255] (N, 3) -> OKLab float32 (N, 3)."""
    c = np.asarray(rgb, np.float32) / 255.0
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    r, g, b = lin[:, 0], lin[:, 1], lin[:, 2]
    l_ = np.cbrt(np.maximum(0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b, 0.0))
    m_ = np.cbrt(np.maximum(0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b, 0.0))
    s_ = np.cbrt(np.maximum(0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b, 0.0))
    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b2 = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_
    return np.stack((L, a, b2), axis=-1).astype(np.float32)


def _oklab_para_srgb(lab):
    """OKLab float32 (K, 3) -> sRGB uint8 [0..255] (K, 3)."""
    L, a, b = lab[:, 0], lab[:, 1], lab[:, 2]
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l3, m3, s3 = l_ ** 3, m_ ** 3, s_ ** 3
    r = +4.0767416621 * l3 - 3.3077115913 * m3 + 0.2309699292 * s3
    g = -1.2684380046 * l3 + 2.6097574011 * m3 - 0.3413193965 * s3
    b2 = -0.0041960863 * l3 - 0.7034186147 * m3 + 1.7076147010 * s3
    lin = np.clip(np.stack((r, g, b2), axis=-1), 0.0, 1.0)
    srgb = np.where(lin <= 0.0031308, 12.92 * lin, 1.055 * np.power(lin, 1.0 / 2.4) - 0.055)
    return np.clip(np.round(srgb * 255.0), 0, 255).astype(np.uint8)


def paleta_comum_oklab(vistas, n, semente=0, iters=18):
    """Quantiza todas as vistas do personagem juntas via k-médias em OKLab (preserva luminância e rampas de matiz)."""
    px = np.concatenate([v[v[..., 3] > 0][:, :3] for v in vistas])
    uniq, counts = np.unique(px, axis=0, return_counts=True)
    if len(uniq) <= n:
        return vistas
    lab_u = _srgb_para_oklab(uniq)
    w = counts.astype(np.float32)
    rng = np.random.default_rng(semente)
    # Inicialização ponderada pela frequência (k-means++ leve em cores únicas)
    probs = w / w.sum()
    centros = lab_u[rng.choice(len(lab_u), size=n, replace=False, p=probs)].copy()
    prev = None
    for _ in range(iters):
        # Distância quadrática em OKLab: (U, K)
        d = ((lab_u[:, None, :] - centros[None, :, :]) ** 2).sum(-1)
        idx = np.argmin(d, axis=1)
        if prev is not None and np.array_equal(idx, prev):
            break
        prev = idx
        w_sum = np.bincount(idx, weights=w, minlength=n)
        for ch in range(3):
            c_sum = np.bincount(idx, weights=w * lab_u[:, ch], minlength=n)
            nz = w_sum > 0
            centros[nz, ch] = c_sum[nz] / w_sum[nz]
    pal_rgb = _oklab_para_srgb(centros)
    pal_lab = _srgb_para_oklab(pal_rgb)
    # Mapeia cada cor única -> cor da paleta mais próxima em OKLab
    u_to_pal = pal_rgb[np.argmin(((lab_u[:, None, :] - pal_lab[None, :, :]) ** 2).sum(-1), axis=1)]
    # Tabela rápida (24-bit key)
    u_keys = (uniq[:, 0].astype(np.int32) << 16) | (uniq[:, 1].astype(np.int32) << 8) | uniq[:, 2].astype(np.int32)
    ordem = np.argsort(u_keys)
    u_keys_s = u_keys[ordem]
    u_map_s = u_to_pal[ordem]
    out = []
    for v in vistas:
        m = v[..., 3] > 0
        c = v.copy()
        rgb = v[m, :3]
        keys = (rgb[:, 0].astype(np.int32) << 16) | (rgb[:, 1].astype(np.int32) << 8) | rgb[:, 2].astype(np.int32)
        pos = np.searchsorted(u_keys_s, keys)
        c[m, :3] = u_map_s[pos]
        out.append(c)
    return out


def paleta_comum_mediancut(vistas, n):
    px = np.concatenate([v[v[..., 3] > 0][:, :3] for v in vistas])
    if len(np.unique(px, axis=0)) <= n: return vistas
    q = Image.fromarray(px.reshape(1, -1, 3).astype(np.uint8)).quantize(n, Image.Quantize.MEDIANCUT)
    pal = np.array(q.getpalette()[:3 * n], np.int32).reshape(-1, 3)
    out = []
    for v in vistas:
        m = v[..., 3] > 0; c = v.copy()
        d = ((v[m][:, None, :3].astype(np.int32) - pal[None]) ** 2).sum(-1)
        c[m, :3] = pal[d.argmin(1)]; out.append(c)
    return out


def _par_espelho(a, b):
    """IoU de silhueta e L1 RGB entre `a` e `b` espelhado horizontalmente (alinhados pela base)."""
    b = b[:, ::-1]
    H = max(a.shape[0], b.shape[0]); W = max(a.shape[1], b.shape[1])
    aa = np.zeros((H, W, 4), np.uint8); bb = np.zeros((H, W, 4), np.uint8)
    aa[H - a.shape[0]:, (W - a.shape[1]) // 2:(W - a.shape[1]) // 2 + a.shape[1]] = a
    bb[H - b.shape[0]:, (W - b.shape[1]) // 2:(W - b.shape[1]) // 2 + b.shape[1]] = b
    u = (aa[..., 3] > 0) | (bb[..., 3] > 0)
    inter = (aa[..., 3] > 0) & (bb[..., 3] > 0)
    iou = float(inter.sum() / u.sum()) if u.sum() else 0.0
    l1 = float(np.abs(aa[inter, :3].astype(np.float32) - bb[inter, :3].astype(np.float32)).mean()) if inter.sum() else 999.0
    return iou, l1


def checar_azimute(vs):
    """Detecta erro de azimute de 90° e pares esquerda/direita inconsistentes em turnarounds de 4 vistas."""
    if 'esquerda' in vs and 'direita' in vs:
        iou_lr, l1_lr = _par_espelho(vs['esquerda'], vs['direita'])
        if 'frente' in vs and 'costas' in vs:
            _, l1_fc = _par_espelho(vs['frente'], vs['costas'])
            w_lr = 0.5 * (vs['esquerda'].shape[1] + vs['direita'].shape[1])
            w_fc = 0.5 * (vs['frente'].shape[1] + vs['costas'].shape[1])
            if l1_fc < l1_lr * 0.75 and w_lr > w_fc * 1.05:
                return 'azimute_rot90'
        if iou_lr < 0.65 or l1_lr > 35.0:
            return 'lr_inconsistente'
    return None


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('pastas', nargs='+'); ap.add_argument('--saida', required=True)
    ap.add_argument('--cores', type=int, default=48); ap.add_argument('--f', type=int, default=8)
    ap.add_argument('--lado', type=int, default=64, help='lado do canvas quadrado (64, 96 ou 128)')
    ap.add_argument('--esparso', action='store_true', help='grava quadros planos + mapa int32 (automático se lado > 64)')
    ap.add_argument('--quant', choices=('oklab', 'mediancut'), default='oklab', help='espaço de quantização da paleta comum')
    ap.add_argument('--sem-filtro-azimute', action='store_true', help='desliga o filtro contra rotação 90° e L/R quebrado')
    a = ap.parse_args()
    L = a.lado
    esparso = a.esparso or L > 64
    quant_fn = paleta_comum_oklab if a.quant == 'oklab' else paleta_comum_mediancut
    fols, quadros, mapas, disps, grupos, alturas, motivos = [], [], [], [], [], [], collections.Counter()
    for pasta in a.pastas:
        for js in sorted((Path(pasta) / 'vistas').glob('*.json')):
            m = json.load(open(js)); ok = {d: v for d, v in m.get('ok', {}).items() if d in DIRS}
            if len(ok) < 2: motivos['menos_de_2'] += 1; continue
            vs = {d: np.array(Image.open(Path(pasta) / 'vistas' / v['arquivo']).convert('RGBA')) for d, v in ok.items()}
            if not a.sem_filtro_azimute:
                err = checar_azimute(vs)
                if err: motivos[err] += 1; continue
            ds = list(vs); q = quant_fn([vs[d] for d in ds], a.cores)
            disp = np.zeros((4, a.f), bool); h = 0
            if esparso:
                mp_i = np.full((4, a.f), -1, np.int32)
                locais = []
                for d, v in zip(ds, q):
                    c = recolocar(v, L)
                    if c is None: motivos['nao_cabe'] += 1; continue
                    mp_i[DIRS.index(d), 0] = len(quadros) + len(locais); locais.append(c); disp[DIRS.index(d), 0] = True
                    h = max(h, v.shape[0])
                if disp.sum() < 2: motivos['menos_de_2_cabem'] += 1; continue
                quadros.extend(locais); mapas.append(mp_i)
            else:
                fol = np.zeros((4, a.f, L, L, 4), np.uint8)
                for d, v in zip(ds, q):
                    c = recolocar(v, L)
                    if c is None: motivos['nao_cabe'] += 1; continue
                    fol[DIRS.index(d), 0] = c; disp[DIRS.index(d), 0] = True; h = max(h, v.shape[0])
                if disp.sum() < 2: motivos['menos_de_2_cabem'] += 1; continue
                fols.append(fol)
            disps.append(disp); grupos.append(f"ia_mv/{Path(pasta).name}/{m['id']}"); alturas.append(h)
    n = len(disps)
    comum = dict(disp=np.stack(disps), nq=np.ones(n, np.int8), split=np.zeros(n, np.int8),
                 fonte=np.array(['v8_ia_mv'] * n), hmax=np.array(alturas, np.int16), grupo=np.array(grupos),
                 lado=np.int32(L), n_dirs=np.int32(4))
    if esparso:
        np.savez_compressed(a.saida, quadros=np.stack(quadros), mapa=np.stack(mapas), **comum)
    else:
        np.savez_compressed(a.saida, folhas=np.stack(fols), **comum)
    print(json.dumps({'personagens': n, 'vistas': int(np.stack(disps).sum()), 'lado': L, 'quant': a.quant,
                      'esparso': esparso, 'descartes': dict(motivos)}, ensure_ascii=False))


if __name__ == '__main__':
    main()
