"""Extrator de features de pixel art (roda igual na referência e no sprite gerado).

Uso: python3 -I extract.py <sprite.png> <saida_prefixo> [--anchors anchors.json]
Gera <prefixo>_features.json e <prefixo>_seg.png.

Etapas
1. Segmentação por material: cada cor da imagem é atribuída à âncora de material mais próxima em Lab
   (luminância com peso baixo, para que tons de sombra caiam no mesmo material). Pixels muito escuros
   (L* < 30, contorno/sombra profunda) herdam o material por voto da vizinhança 5x5.
2. Nível de rampa: dentro de cada material, a luminância de cada cor vira um nível t em [0,1]
   (0 = tom mais claro usado, 1 = mais escuro).
3. Campo de luz por material: regressão de t contra a normal estimada (gradiente da distância à borda)
   -> direção da luz; fração de sombra; suavidade das transições (passos de 1 nível vs saltos).
4. Contorno: cor e espessura da borda da silhueta por material.
5. Marcos do rosto e da bota a partir de blobs escuros e máscaras.
"""
import sys, json, argparse
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

DEFAULT_ANCHORS = {
    'fur': [232,104,38], 'cream': [254,225,197], 'green': [145,132,87], 'teal': [58,103,100],
    'leather': [108,56,52], 'red': [155,43,51], 'blade': [153,149,151], 'brass': [178,112,74],
}

def srgb_to_lab(rgb):
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16/116)
    L = 116 * f[..., 1] - 16; a = 500 * (f[..., 0] - f[..., 1]); b = 200 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], -1)

def load(path):
    im = np.array(Image.open(path).convert('RGBA'))
    return im[..., :3].astype(int), im[..., 3] > 0

def segment(rgb, alpha, anchors):
    names = list(anchors)
    # cada material pode ter uma cor (âncora) ou a rampa inteira; usa a cor mais próxima de qualquer tom da rampa
    ramps = [np.array(anchors[n] if isinstance(anchors[n][0], (list, tuple)) else [anchors[n]]) for n in names]
    H, W = alpha.shape
    cols = {tuple(c) for c in rgb[alpha]}
    cmap = {}
    for c in cols:
        lab = srgb_to_lab(np.array(c))
        best = None
        for k, r in enumerate(ramps):
            A = srgb_to_lab(r)
            d = (0.6 * (A[:, 0] - lab[0]) ** 2 + (A[:, 1] - lab[1]) ** 2 + (A[:, 2] - lab[2]) ** 2).min()
            if best is None or d < best[0]: best = (d, names[k])
        cmap[c] = best[1]
    lab_img = srgb_to_lab(rgb)
    mat = np.full((H, W), -1)
    for y, x in zip(*np.nonzero(alpha)):
        mat[y, x] = names.index(cmap[tuple(rgb[y, x])])
    # pixels muito escuros: contorno ou sombra profunda -> voto da vizinhança clara
    dark = alpha & (lab_img[..., 0] < 30)
    clear = alpha & ~dark
    for y, x in zip(*np.nonzero(dark)):
        y0, y1, x0, x1 = max(0, y-2), min(H, y+3), max(0, x-2), min(W, x+3)
        vals = mat[y0:y1, x0:x1][clear[y0:y1, x0:x1]]
        if len(vals): mat[y, x] = np.bincount(vals).argmax()
    return names, mat, lab_img, dark

def edge_mask(alpha):
    er = ndi.binary_erosion(alpha, structure=np.array([[0,1,0],[1,1,1],[0,1,0]]), border_value=0)
    return alpha & ~er

def material_features(names, mat, lab_img, alpha, dark):
    sil_edge = edge_mask(alpha)
    feats = {}
    levels = np.full(alpha.shape, np.nan)
    for k, n in enumerate(names):
        m = (mat == k) & ~sil_edge
        if m.sum() < 12: continue
        L = lab_img[..., 0][m]
        lo, hi = np.percentile(L, 98), np.percentile(L, 2)
        t = np.clip((lo - lab_img[..., 0]) / max(lo - hi, 1e-6), 0, 1)
        levels[m] = t[m]
        # normal: gradiente da distância à borda do material (aponta para fora)
        dist = ndi.distance_transform_edt(m)
        gy, gx = np.gradient(ndi.gaussian_filter(dist, 1.0))
        nrm = np.hypot(gx, gy) + 1e-6
        nx, ny = -gx / nrm, -gy / nrm
        ys, xs = np.nonzero(m)
        tt = t[m]
        X = np.stack([nx[m], ny[m], np.ones(m.sum())], 1)
        w, *_ = np.linalg.lstsq(X, tt, rcond=None)
        # luz vem do lado oposto ao aumento de escuridão
        light = (-w[0], -w[1]); ln = np.hypot(*light) + 1e-6
        # suavidade: entre vizinhos 4-conectados do mesmo material com níveis diferentes,
        # fração de passos pequenos (<= 0,34 do range) vs saltos grandes
        q = np.round(t * 4)  # 5 bandas
        small = big = 0
        for dy, dx in ((0, 1), (1, 0)):
            a = q[:H_(m)-dy, :W_(m)-dx]; b = q[dy:, dx:]
            ma = m[:H_(m)-dy, :W_(m)-dx] & m[dy:, dx:]
            diff = np.abs(a - b)[ma]
            small += int(((diff >= 1) & (diff <= 1)).sum()); big += int((diff >= 2).sum())
        # largura média das bandas (pixels por banda ao longo das linhas)
        runs = []
        for y in np.unique(ys):
            row = q[y][m[y]]
            if len(row) < 2: continue
            r = 1
            for i in range(1, len(row)):
                if row[i] == row[i-1]: r += 1
                else: runs.append(r); r = 1
            runs.append(r)
        hist = np.histogram(tt, bins=5, range=(0, 1))[0] / len(tt)
        feats[n] = {
            'area': int(m.sum()),
            'n_tons': int(len({tuple(c) for c in lab_img[m].round(0).tolist()})),
            'nivel_medio': round(float(tt.mean()), 3),
            'fracao_sombra': round(float((tt >= 0.5).mean()), 3),
            'hist_niveis': [round(float(h), 3) for h in hist],
            'luz_dir': [round(light[0]/ln, 2), round(light[1]/ln, 2)],
            'luz_forca': round(float(ln), 3),
            'transicao_suave': round(small / max(small + big, 1), 3),
            'largura_banda_px': round(float(np.mean(runs)) if runs else 0, 2),
        }
    return feats, levels, sil_edge

def H_(m): return m.shape[0]
def W_(m): return m.shape[1]

def outline_features(names, mat, rgb, alpha, sil_edge):
    out = {}
    L = srgb_to_lab(rgb)[..., 0]
    for k, n in enumerate(names):
        e = sil_edge & (mat == k)
        if e.sum() < 5: continue
        cols = rgb[e]
        uniq, cnt = np.unique(cols, axis=0, return_counts=True)
        top = sorted(zip(cnt.tolist(), [tuple(u) for u in uniq.tolist()]), reverse=True)[:3]
        # espessura: pixels escuros (L<30) contíguos a partir da borda
        dark = alpha & (L < 30)
        thick = ndi.binary_erosion(alpha) & dark & ndi.binary_dilation(e)
        out[n] = {'px_borda': int(e.sum()), 'L_medio_borda': round(float(L[e].mean()), 1),
                  'cores_borda_top3': [[c, list(col)] for c, col in top],
                  'fracao_borda_dupla': round(float(thick.sum() / e.sum()), 3)}
    return out

def blobs(mask):
    lab, n = ndi.label(mask, structure=np.ones((3, 3)))
    res = []
    for i in range(1, n + 1):
        ys, xs = np.nonzero(lab == i)
        res.append((len(ys), ys, xs))
    return sorted(res, key=lambda r: -r[0])

def principal_angle(ys, xs):
    if len(xs) < 3: return 0.0
    c = np.cov(np.stack([xs, ys]))
    ev, evec = np.linalg.eigh(c)
    v = evec[:, -1]
    a = np.degrees(np.arctan2(v[1], v[0]))
    if a > 90: a -= 180
    if a < -90: a += 180
    return round(float(a), 1)

def bbox(alpha):
    """Recorte do personagem = caixa da silhueta (pixels opacos): (x0, y0, x1, y1), x1/y1 exclusivos."""
    ys, xs = np.nonzero(alpha)
    if len(ys) == 0: raise SystemExit('imagem sem pixels opacos')
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1

def landmarks(names, mat, rgb, alpha, crop_box, caixas):
    """crop_box = (x0, y0) do recorte do personagem no canvas. Marcos em coordenadas do recorte.
    caixas = dict de --marcos (coordenadas do recorte): 'olhos', 'nariz', 'boca' = [x0, y0, x1, y1];
    'botas_y' = linha a partir da qual o couro conta como bota. Marco sem caixa não é medido."""
    ox, oy = crop_box
    L = srgb_to_lab(rgb)[..., 0]
    H, W = alpha.shape
    res = {}
    # olhos: blobs escuros (L<35) dentro da faixa do rosto, fora da borda da silhueta
    sil = edge_mask(alpha)
    if 'olhos' not in caixas: caixas = dict(caixas, olhos=None)
    fx0, fy0, fx1, fy1 = caixas['olhos'] or (0, 0, 0, 0)
    face = np.zeros_like(alpha); face[oy + fy0:oy + fy1, ox + fx0:ox + fx1] = True
    dk = face & alpha & (L < 35) & ~ndi.binary_dilation(sil, iterations=2)
    bl = [b for b in blobs(dk) if b[0] >= 6][:2]
    eyes = []
    for size, ys, xs in sorted(bl, key=lambda b: b[2].mean()):
        # pálpebra superior: pixel escuro mais alto por coluna -> inclinação
        top = {}
        for y, x in zip(ys, xs): top[x] = min(top.get(x, 999), y)
        cx = np.array(sorted(top)); cy = np.array([top[x] for x in cx])
        slope = float(np.polyfit(cx, cy, 1)[0]) if len(cx) > 2 else 0.0
        eyes.append({'centro': [round(float(xs.mean()) - ox, 1), round(float(ys.mean()) - oy, 1)],
                     'larg': int(np.ptp(xs) + 1), 'alt': int(np.ptp(ys) + 1),
                     'inclinacao_palpebra_graus': round(float(np.degrees(np.arctan(slope))), 1)})
    res['olhos'] = eyes
    # nariz + boca: maior blob escuro abaixo dos olhos, centro do rosto
    nx0, ny0, nx1, ny1 = caixas.get('nariz') or (0, 0, 0, 0)
    nb = np.zeros_like(alpha); nb[oy + ny0:oy + ny1, ox + nx0:ox + nx1] = True
    dk2 = nb & alpha & (L < 35) & ~ndi.binary_dilation(sil, iterations=2)
    bl2 = blobs(dk2)
    if bl2:
        size, ys, xs = bl2[0]
        res['nariz'] = {'centro': [round(float(xs.mean()) - ox, 1), round(float(ys.mean()) - oy, 1)],
                        'larg': int(np.ptp(xs) + 1), 'alt': int(np.ptp(ys) + 1), 'px': int(size)}
    # boca: pixels médio-escuros (35<=L<55) em creme logo abaixo do nariz -> inclinação
    mx0, my0, mx1, my1 = caixas.get('boca') or (0, 0, 0, 0)
    mb = np.zeros_like(alpha); mb[oy + my0:oy + my1, ox + mx0:ox + mx1] = True
    mouth = mb & alpha & (L >= 30) & (L < 60)
    ys, xs = np.nonzero(mouth)
    if len(xs) > 3:
        res['boca'] = {'larg': int(np.ptp(xs) + 1), 'inclinacao_graus': round(float(np.degrees(np.arctan(np.polyfit(xs, ys, 1)[0]))), 1), 'px': int(len(xs))}
    # botas: material couro abaixo de y=178 no recorte, componentes esquerda/direita
    if 'leather' in names and caixas.get('botas_y') is not None:
        k = names.index('leather')
        bm = (mat == k); bm[:oy + int(caixas['botas_y'])] = False
        bb = sorted([b for b in blobs(bm) if b[0] > 30], key=lambda b: b[2].mean())[:2]
        boots = []
        for size, ys, xs in bb:
            low = ys >= ys.max() - 3   # sola
            boots.append({'centro': [round(float(xs.mean()) - ox, 1), round(float(ys.mean()) - oy, 1)],
                          'larg_sola': int(np.ptp(xs[low]) + 1),
                          'desloc_ponta_px': round(float(xs[low].mean() - xs[ys < ys.min() + 5].mean()), 1),
                          'angulo_eixo': principal_angle(ys, xs)})
        res['botas'] = boots
    return res

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('png'); ap.add_argument('prefix')
    ap.add_argument('--anchors')
    ap.add_argument('--crop', help='x0,y0 do recorte no canvas; padrão: caixa da silhueta')
    ap.add_argument('--marcos', help='JSON com caixas de olhos/nariz/boca (coordenadas do recorte) e botas_y; sem ele, marcos não são medidos')
    a = ap.parse_args()
    if a.anchors: anchors = json.load(open(a.anchors))
    else:
        anchors = DEFAULT_ANCHORS
        print('aviso: sem --anchors, usando as rampas do experimento da raposa; passe as rampas da ficha do seu personagem', file=sys.stderr)
    rgb, alpha = load(a.png)
    names, mat, lab_img, dark = segment(rgb, alpha, anchors)
    mf, levels, sil = material_features(names, mat, lab_img, alpha, dark)
    of = outline_features(names, mat, rgb, alpha, sil)
    ox, oy = map(int, a.crop.split(',')) if a.crop else bbox(alpha)[:2]
    if a.marcos:
        lm = landmarks(names, mat, rgb, alpha, (ox, oy), json.load(open(a.marcos)))
    else:
        lm = {}; print('aviso: sem --marcos, olhos/nariz/boca/botas não foram medidos', file=sys.stderr)
    lm['recorte_origem'] = [ox, oy]
    json.dump({'materiais': mf, 'contorno': of, 'marcos': lm}, open(a.prefix + '_features.json', 'w'), ensure_ascii=False, indent=1)
    np.save(a.prefix + '_mat.npy', mat); np.save(a.prefix + '_levels.npy', levels)
    pal = np.array([(anchors[n][0] if isinstance(anchors[n][0], (list, tuple)) else anchors[n]) for n in names] + [[0, 0, 0]])
    seg = pal[np.where(mat >= 0, mat, len(names))].astype(np.uint8)
    seg[~alpha] = 255
    Image.fromarray(seg).save(a.prefix + '_seg.png')
    lv = np.where(np.isnan(levels), 1.0, 1 - levels)
    Image.fromarray((np.where(alpha, lv * 255, 255)).astype(np.uint8)).save(a.prefix + '_levels.png')
    print(json.dumps({'materiais': list(mf), 'marcos': lm}, ensure_ascii=False))

if __name__ == '__main__':
    main()
