"""Recupera a grade de pixel de uma imagem com "pixels falsos" (difusão, upscale suave, JPEG, print ampliado).

Uso: python3 -I normalizar.py entrada.png saida.png [--paleta pal.png|hex,hex,...] [--cores N] [--limiar 6]
                                 [--periodo px[,py]] [--previa previa.png] [--json]

1. Estima o período da grade em cada eixo (pode ser não inteiro, ex.: 31,7 px) e a fase (desalinhamento), pela
   energia de borda entre colunas/linhas: o período é o mais grosso que ainda explica a imagem (erro de reconstrução
   perto do mínimo), para não cair num divisor do período real.
2. Reduz cada célula ao valor mediano do miolo (descarta 25% de cada lado, onde ficam o borrão e o halo do JPEG).
3. Alfa binário (0 ou 255) e cor quantizada: para a paleta dada (`--paleta`, cor mais próxima em L*a*b*) ou, sem
   paleta, agrupando cores a menos de `--limiar` de ΔE (padrão 6) e, com `--cores`, cortando para N.

Imprime o período, a fase, o tamanho nativo, a confiança da grade (0–1) e o erro de reconstrução (0–255). Confiança
abaixo de ~0,18 quer dizer que não há grade: a imagem é ilustração com filtro e a saída não é pixel art de verdade.
A saída é ponto de partida medível (ficha, revisor), não arte final: confira no zoom e limpe à mão.
"""
import argparse
import json
import sys

import numpy as np
from PIL import Image


def lab(rgb):
    c = np.asarray(rgb, np.float64) / 255
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    xyz = c @ np.array([[0.4124, 0.2126, 0.0193], [0.3576, 0.7152, 0.1192], [0.1805, 0.0722, 0.9505]])
    xyz /= np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)


def bordas(a, eixo):
    """Energia de borda entre vizinhos ao longo do eixo (1 = colunas, 0 = linhas). Índice i = borda antes do pixel i+1."""
    cor = np.concatenate([a[..., :3] * (a[..., 3:] / 255), a[..., 3:]], -1)
    return np.abs(np.diff(cor, axis=eixo)).sum(axis=(1 - eixo, 2))


def candidatos(e, n, pmin, pmax):
    """Pontuação de cada período (força da componente de Fourier da energia de borda) e fase da grade."""
    ps, p = [], pmin
    while p <= pmax:
        ps.append(p)
        p += max(p * p / (8 * n), 0.0005)
    ps = np.array(ps)
    pos = np.arange(1, len(e) + 1, dtype=np.float64)
    z = np.zeros(len(ps), np.complex128)
    for i in range(0, len(ps), 256):
        z[i:i + 256] = np.exp(2j * np.pi * pos[None, :] / ps[i:i + 256, None]) @ e
    total = e.sum() or 1.0
    fase = (np.angle(z) / (2 * np.pi) * ps) % ps
    return ps, np.abs(z) / total, fase


def cortes(n, p, fase):
    """Limites das células no eixo: linhas em fase + k·p; células parciais nas bordas entram se ≥ 50% dentro."""
    k0 = int(np.floor((0 - fase) / p))
    lim = fase + p * np.arange(k0, int(np.ceil((n - fase) / p)) + 1)
    cel = [(a, b) for a, b in zip(lim[:-1], lim[1:]) if min(b, n) - max(a, 0) >= 0.5 * p]
    return cel


def miolo(a, b, n):
    m = 0.25 * (b - a)
    i0, i1 = int(np.ceil(a + m - 0.5)), int(np.floor(b - m - 0.5)) + 1
    i0, i1 = max(i0, 0), min(i1, n)
    if i1 <= i0:
        c = int(np.clip(np.floor((a + b) / 2), 0, n - 1))
        return c, c + 1
    return i0, i1


def reduzir(a, eixo, cel):
    n = a.shape[eixo]
    return np.stack([np.median(np.take(a, range(*miolo(x0, x1, n)), axis=eixo), axis=eixo) for x0, x1 in cel], eixo)


def erro_eixo(a, eixo, p, fase):
    n = a.shape[eixo]
    cel = cortes(n, p, fase)
    if len(cel) < 2:
        return np.inf
    red = reduzir(a, eixo, cel)
    return float(np.abs(np.take(red, celula_de(n, cel), axis=eixo) - a).mean())


def celula_de(n, cel):
    """Célula de cada pixel do eixo; pixels de células parciais descartadas vão para a vizinha mais próxima."""
    centros = np.array([(x0 + x1) / 2 for x0, x1 in cel])
    return np.abs(np.arange(n)[:, None] + 0.5 - centros[None, :]).argmin(1)


def periodo(a, eixo, pmin, pmax, forcado=None):
    n = a.shape[eixo]
    e = bordas(a, eixo)
    if forcado:
        ps, sc, fs = candidatos(e, n, forcado, forcado)
        return forcado, float(fs[0]), float(sc[0])
    ps, sc, fs = candidatos(e, n, pmin, pmax)
    pico = (sc >= np.roll(sc, 1)) & (sc >= np.roll(sc, -1))
    pico[0] = pico[-1] = False
    ordem = [i for i in np.argsort(-sc) if pico[i] and sc[i] >= 0.5 * sc.max()][:12]
    if not ordem:
        ordem = [int(np.argmax(sc))]
    erros = {i: erro_eixo(a, eixo, ps[i], fs[i]) for i in ordem}
    emin = min(erros.values())
    ok = [i for i in ordem if erros[i] <= emin * 1.15 + 1.0]
    i = max(ok, key=lambda j: ps[j])
    return float(ps[i]), float(fs[i]), float(sc[i])


def ler_paleta(s):
    if s.lower().endswith('.png'):
        q = np.asarray(Image.open(s).convert('RGBA')).reshape(-1, 4)
        return np.unique(q[q[:, 3] >= 128][:, :3], axis=0)
    return np.array([[int(h.strip().lstrip('#')[i:i + 2], 16) for i in (0, 2, 4)] for h in s.split(',')])


def agrupar(cores, pesos, limiar):
    """Agrupamento guloso por frequência: cada cor entra no centro a menos de `limiar` ΔE, senão vira centro novo."""
    L = lab(cores)
    centros, membros = [], []
    for i in np.argsort(-pesos):
        if centros:
            d = np.linalg.norm(L[centros] - L[i], axis=1)
            j = int(d.argmin())
            if d[j] < limiar:
                membros[j].append(i)
                continue
        centros.append(i)
        membros.append([i])
    # centro final = cor mais frequente do grupo (cor real da imagem, não média)
    return np.array([cores[m[0]] for m in membros])


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('entrada')
    ap.add_argument('saida')
    ap.add_argument('--paleta')
    ap.add_argument('--cores', type=int)
    ap.add_argument('--limiar', type=float, default=6.0)
    ap.add_argument('--periodo')
    ap.add_argument('--previa')
    ap.add_argument('--json', action='store_true')
    o = ap.parse_args(argv)

    a = np.asarray(Image.open(o.entrada).convert('RGBA'), np.float64)
    H, W = a.shape[:2]
    fx = fy = None
    if o.periodo:
        v = [float(x) for x in o.periodo.split(',')]
        fx, fy = v[0], v[-1]
    pmax = max(min(H, W) / 4, 2.5)
    px, fasex, cx = periodo(a, 1, 2.0, pmax, fx)
    py, fasey, cy = periodo(a, 0, 2.0, pmax, fy)

    cel_x, cel_y = cortes(W, px, fasex), cortes(H, py, fasey)
    red = reduzir(reduzir(a, 1, cel_x), 0, cel_y)
    alfa = red[..., 3] >= 128
    rgb = np.clip(np.rint(red[..., :3]), 0, 255)

    opacos = rgb[alfa]
    if len(opacos):
        if o.paleta:
            pal = ler_paleta(o.paleta)
        else:
            cores, pesos = np.unique(opacos.astype(int), axis=0, return_counts=True)
            pal = agrupar(cores, pesos, o.limiar)
            if o.cores and len(pal) > o.cores:
                im = Image.fromarray(opacos.astype(np.uint8).reshape(1, -1, 3)).quantize(o.cores, Image.Quantize.MEDIANCUT)
                pal = np.array(im.getpalette()[:3 * o.cores]).reshape(-1, 3)
        Lp = lab(pal)
        idx = np.linalg.norm(lab(opacos)[:, None, :] - Lp[None, :, :], axis=2).argmin(1)
        rgb[alfa] = pal[idx]
    out = np.zeros(red.shape, np.uint8)
    out[..., :3] = np.where(alfa[..., None], rgb, 0)
    out[..., 3] = np.where(alfa, 255, 0)
    Image.fromarray(out, 'RGBA').save(o.saida)

    # erro de reconstrução: a saída reprojetada na grade estimada contra a entrada (mesma métrica das células)
    rec = out.astype(np.float64)[celula_de(H, cel_y)][:, celula_de(W, cel_x)]
    erro = float(np.abs(rec - a).mean())

    if o.previa:
        k = max(1, 512 // max(out.shape[:2]))
        Image.fromarray(out, 'RGBA').resize((out.shape[1] * k, out.shape[0] * k), Image.NEAREST).save(o.previa)

    conf = min(cx, cy)
    r = {
        'entrada': [W, H], 'periodo': [round(px, 3), round(py, 3)], 'fase': [round(fasex, 2), round(fasey, 2)],
        'nativo': [out.shape[1], out.shape[0]], 'confianca_grade': round(conf, 3),
        'cores': int(len(np.unique(out[alfa][:, :3], axis=0))) if alfa.any() else 0,
        'transparente': bool((~alfa).any()), 'erro_reconstrucao': round(erro, 2),
    }
    if conf < 0.18:
        r['aviso'] = 'sem grade clara: ilustração com filtro ou ruído forte; a saída não é pixel art nativa'
    elif px < 2.05 and py < 2.05:
        r['aviso'] = 'período ~2 px: a imagem talvez já esteja em escala nativa'
    if o.json:
        print(json.dumps(r, ensure_ascii=False))
    else:
        for k, v in r.items():
            print(f'{k} {v}')
    return r


if __name__ == '__main__':
    main(sys.argv[1:])
