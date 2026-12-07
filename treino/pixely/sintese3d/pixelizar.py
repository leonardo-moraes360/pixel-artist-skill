"""Síntese 3D (proposta): EXR multicamada de `render.py` -> sprites em escala nativa no estilo-alvo.

Por personagem (todas as direções e quadros juntos, para a paleta ser a mesma na folha inteira):
1. Redução por blocos `super x super`: cobertura do alfa >= 0,5 vira célula opaca (alfa binário, sem meio-tom).
2. Sombra em níveis: a luz difusa (`DiffDir + DiffInd`, sem a cor do material) é normalizada e quantizada em
   `--niveis` faixas (3 ou 4). Cada faixa aplica à cor do material (`DiffCol`) uma rampa com deslocamento de matiz:
   sombra mais fria e saturada, luz mais quente. Isso dá rampas de 4 a 6 tons por material.
3. Brilho pontual: onde o brilho especular (`GlossDir x GlossCol`) passa do limiar, a célula sobe um nível acima da luz.
4. Contorno seletivo: a borda de dentro da silhueta recebe o tom mais escuro da própria rampa (escuro por fora, colorido
   por dentro). Divisas internas entre materiais ficam sem linha.
5. Paleta: k-médias (semente fixa) em todas as células opacas da folha, com no máximo `--cores` cores (24 por padrão:
   com 32 a 40, o revisor marcou `rgb_float` em até 40% dos quadros; com 24, em nenhum); cada célula é encaixada na cor
   mais próxima. Sem cor intermediária e sem RGB fracionário.

Saída: `<saida>/<dir>_<qq>.png` (canvas W x H igual para a folha toda, pés na mesma linha), `folha.png` (direções nas
linhas, quadros nas colunas) e `pixelizar.json` (paleta, contagem de cores, níveis).

Uso: python treino/pixely/sintese3d/pixelizar.py <pasta do render> <saida> [--cores 24] [--niveis 4]
"""
import os, sys, json, argparse, colorsys
import numpy as np
from PIL import Image

DIRS = ['costas', 'esquerda', 'frente', 'direita']          # mesma ordem do gerador (4 dirs)
DIRS_ORDEM = ['costas', 'esquerda', 'frente', 'direita', 's', 'sl', 'l', 'nl', 'n', 'no', 'o', 'so']
ESPELHO_5 = {'sl': 'so', 'l': 'o', 'nl': 'no'}              # 5 canônicas -> 8 direções (invertendo R no normal map)

def ajustar_cor(rgb255, clarear=0.0, saturar=1.0):
    """Curva suave de valor V' = 1 - (1 - V)^clarear (levanta médios, preto e branco ficam; sem estouro) e ganho de
    saturação. Calibrada contra o v6 real em 2026-12-02: clarear 1.8, saturar 1.3 leva luminância interna 71 -> 98
    (real 104), borda 23 -> 35 (real 32) e saturação 0,34 -> 0,47 (real 0,47), sem fundir cores."""
    if not clarear and saturar == 1.0: return rgb255
    out = []
    for c in np.asarray(rgb255, float):
        h, s, v = colorsys.rgb_to_hsv(*(c / 255))
        if clarear: v = 1 - (1 - v) ** clarear
        out.append(np.array(colorsys.hsv_to_rgb(h, min(1.0, s * saturar), v)) * 255)
    return np.round(np.array(out))

def tirar_ilhas(m, n):
    """Remove pedaços da silhueta com até `n` células, soltos do resto (ponta de cauda, fio de cabelo): viram pixel
    isolado na pixel art. Componentes conexos em 8 vizinhos, sem scipy."""
    H, W = m.shape; vis = np.zeros_like(m, bool); out = m.copy()
    for y0, x0 in zip(*np.nonzero(m)):
        if vis[y0, x0]: continue
        pilha = [(y0, x0)]; vis[y0, x0] = True; comp = []
        while pilha:
            y, x = pilha.pop(); comp.append((y, x))
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and m[yy, xx] and not vis[yy, xx]: vis[yy, xx] = True; pilha.append((yy, xx))
        if len(comp) <= n:
            for y, x in comp: out[y, x] = False
    return out

def ler(exr):
    if exr.endswith('.npz'):
        d = np.load(exr)
        out = {k: np.asarray(d[k], np.float32) for k in d.files}
    else:
        import OpenEXR
        f = OpenEXR.File(exr); out = {}
        for p in f.parts:
            for nome, ch in p.channels.items(): out[nome.split('.', 1)[-1]] = np.asarray(ch.pixels, np.float32)
    if 'Normal' not in out and all(f'Normal.{c}' in out for c in ('X', 'Y', 'Z')):
        out['Normal'] = np.stack((out['Normal.X'], out['Normal.Y'], out['Normal.Z']), axis=-1)
    return out

def normal_para_opengl(n_world, al_hi, m, cam_rot, s):
    """Passagem Normal do Cycles (mundo) -> normal map OpenGL (+X dir, +Y cima, +Z câmera, alfa 1:1 com `m`)."""
    cov = np.maximum(blocos(al_hi[..., None], s), 1e-6)
    nw = blocos(n_world[..., :3] * al_hi[..., None], s) / cov
    R = np.asarray(cam_rot, np.float32)
    nc = np.einsum('ij,hwj->hwi', R, nw)
    nc[..., 2] = np.maximum(nc[..., 2], 0.15)
    norm = np.linalg.norm(nc, axis=-1, keepdims=True)
    nc = np.where(norm > 1e-6, nc / np.maximum(norm, 1e-6), np.array([0.0, 0.0, 1.0], np.float32))
    rgb = np.clip(np.round((nc * 0.5 + 0.5) * 255.0), 0, 255).astype(np.uint8)
    rgb[..., 2] = np.maximum(rgb[..., 2], 128)
    out = np.zeros(m.shape + (4,), np.uint8)
    out[m, :3] = rgb[m]; out[m, 3] = 255
    return out

def espelhar_normal(nm):
    """Espelha horizontalmente um normal map OpenGL invertendo o canal R (nx -> -nx)."""
    out = nm[:, ::-1].copy()
    op = out[..., 3] > 0
    out[op, 0] = 255 - out[op, 0]
    return out

def blocos(x, s):
    H, W = x.shape[0] // s, x.shape[1] // s
    return x[:H * s, :W * s].reshape(H, s, W, s, *x.shape[2:]).mean((1, 3))

def srgb(x):
    x = np.clip(x, 0, 1); return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)

def lum(x): return x[..., 0] * 0.2126 + x[..., 1] * 0.7152 + x[..., 2] * 0.0722

def rampa(base, k, niveis):
    """Cor da faixa k (0 = mais escura) para a cor-base em sRGB [0, 1]: valor sobe com k, matiz vai para o frio na sombra."""
    h, s, v = colorsys.rgb_to_hsv(*base)
    t = k / max(1, niveis - 1)                             # 0 sombra ... 1 luz
    frio, quente = 0.66, 0.11                              # azul-violeta e amarelo-laranja
    alvo = frio if t < 0.5 else quente; forca = abs(t - 0.5) * 0.12
    dh = ((alvo - h + 0.5) % 1 - 0.5) * forca
    v2 = v * (0.42 + 0.58 * t) if k < niveis else min(1, v * 1.15 + 0.12)
    s2 = np.clip(s * (1.15 - 0.3 * t), 0, 1) if k < niveis else s * 0.55
    return colorsys.hsv_to_rgb((h + dh) % 1, s2, np.clip(v2, 0, 1))

def _rgb_hsv(c):
    """`colorsys.rgb_to_hsv` para cada linha de c (n x 3), com os mesmos tipos intermediários da chamada escalar com
    np.float32 (máximo, faixa, s e rc/gc/bc no tipo de c; matiz em float64): o mesmo resultado, bit a bit."""
    r, g, b = c[:, 0], c[:, 1], c[:, 2]
    maxc = np.maximum(np.maximum(r, g), b); minc = np.minimum(np.minimum(r, g), b); rangec = maxc - minc
    cinza = minc == maxc
    with np.errstate(divide='ignore', invalid='ignore'):
        s = rangec / maxc; rc = (maxc - r) / rangec; gc = (maxc - g) / rangec; bc = (maxc - b) / rangec
    f8 = np.float64
    h = np.where(r == maxc, (bc - gc).astype(f8),
                 np.where(g == maxc, (2.0 + rc.astype(f8)) - bc.astype(f8), (4.0 + gc.astype(f8)) - rc.astype(f8)))
    h = np.remainder(h / 6.0, 1.0)
    return np.where(cinza, 0.0, h), np.where(cinza, 0.0, s.astype(f8)), maxc.astype(f8)

def _hsv_rgb(h, s, v):
    """`colorsys.hsv_to_rgb` vetorizado (float64)."""
    i = np.trunc(h * 6.0); f = (h * 6.0) - i
    p = v * (1.0 - s); q = v * (1.0 - s * f); t = v * (1.0 - s * (1.0 - f)); i = i.astype(np.int64) % 6
    out = np.select([i[:, None] == j for j in range(6)],
                    [np.stack(x, 1) for x in ((v, t, p), (q, v, p), (p, v, t), (p, q, v), (t, p, v), (v, p, q))])
    return np.where((s == 0.0)[:, None], np.stack((v, v, v), 1), out)

def rampas(base, k, niveis):
    """`rampa` para n células de uma vez: base (n x 3) e faixa k (n,), com k = -1 para o contorno (o tom mais escuro
    da rampa x 0,55). Mesmo resultado, bit a bit, de chamar `rampa` célula a célula."""
    out = np.zeros((len(k), 3), np.float64)
    if not len(k): return out
    h, s, v = _rgb_hsv(base)
    for kk in np.unique(k):
        sel = k == kk; kr = 0 if kk < 0 else int(kk)
        t = kr / max(1, niveis - 1); alvo = 0.66 if t < 0.5 else 0.11; forca = abs(t - 0.5) * 0.12
        hh, ss, vv = h[sel], s[sel], v[sel]
        dh = (np.remainder(alvo - hh + 0.5, 1) - 0.5) * forca
        if kr < niveis: v2 = vv * (0.42 + 0.58 * t); s2 = np.clip(ss * (1.15 - 0.3 * t), 0, 1)
        else: v2 = np.minimum(1, vv * 1.15 + 0.12); s2 = ss * 0.55
        rgb = _hsv_rgb(np.remainder(hh + dh, 1), s2, np.clip(v2, 0, 1))
        out[sel] = rgb * 0.55 if kk < 0 else rgb
    return out

def kmedias(x, k, semente=0, iters=25):
    """k-médias de Lloyd com semente fixa. Distância e médias calculadas como antes (mesma ordem de soma, mesmas
    linhas por grupo), então o resultado é o mesmo, bit a bit; para quando a atribuição não muda mais (as iterações
    seguintes repetiriam os mesmos centros)."""
    rng = np.random.default_rng(semente); u = np.unique(x, axis=0)
    if len(u) <= k: return u
    c = u[rng.choice(len(u), k, replace=False)].astype(np.float64); antes = None
    for _ in range(iters):
        d = (x[:, None, 0] - c[None, :, 0]) ** 2; d += (x[:, None, 1] - c[None, :, 1]) ** 2; d += (x[:, None, 2] - c[None, :, 2]) ** 2
        idx = np.argmin(d, 1)
        if antes is not None and np.array_equal(idx, antes): break
        antes = idx
        ordem = np.argsort(idx, kind='stable'); xs = x[ordem]; fim = np.cumsum(np.bincount(idx, minlength=k)); ini = fim - np.bincount(idx, minlength=k)
        for j in range(k):
            if fim[j] > ini[j]: c[j] = xs[ini[j]:fim[j]].mean(0)
    return c

def mais_proxima(v, pal):
    """Índice da cor da paleta mais próxima de cada linha de v (mesma conta de `kmedias`)."""
    d = (v[:, None, 0] - pal[None, :, 0]) ** 2; d += (v[:, None, 1] - pal[None, :, 1]) ** 2; d += (v[:, None, 2] - pal[None, :, 2]) ** 2
    return np.argmin(d, 1)

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument('render'); ap.add_argument('saida')
    ap.add_argument('--cores', type=int, default=24); ap.add_argument('--niveis', type=int, default=4)
    ap.add_argument('--clarear', type=float, default=0.0, help='curva de valor 1-(1-V)^p (0 = desligado; calibrado 1.8)')
    ap.add_argument('--saturar', type=float, default=1.0, help='ganho de saturação (1 = desligado; calibrado 1.3)')
    ap.add_argument('--sem-ilhas', type=int, default=0, help='remove pedaços soltos da silhueta com até N células (0 = não remove)')
    ap.add_argument('--brilho', type=float, default=0.35, help='limiar do especular (luminância) para o brilho pontual')
    ap.add_argument('--espelhar-diagonais', action='store_true', help='no modo 5 direções (s/sl/l/nl/n), gera também so/o/no espelhando albedo e invertendo R no normal map')
    a = ap.parse_args(argv); os.makedirs(a.saida, exist_ok=True)
    for velho in os.listdir(a.saida):                      # quadros de uma passada anterior (outro nº de quadros) não podem sobrar
        if velho.endswith('.png'): os.remove(os.path.join(a.saida, velho))
    meta = json.load(open(os.path.join(a.render, 'render.json'))); s = meta['super']
    cam_rot = meta.get('cam_rot')
    celulas = []
    for item in meta['arquivos']:
        e = ler(item['exr'])
        al_hi = e['Combined'][..., 3]
        al = blocos(al_hi, s); m = al >= 0.5
        if a.sem_ilhas: m = tirar_ilhas(m, a.sem_ilhas)
        cov = np.maximum(blocos(e['Combined'][..., 3:4], s), 1e-6)
        alb = blocos(e['Diffuse Color'] * e['Combined'][..., 3:4], s) / cov           # média só da parte coberta
        luz = blocos(lum(e['Diffuse Direct'] + e['Diffuse Indirect']) * al_hi, s) / cov[..., 0]
        esp = blocos(lum(e['Glossy Direct'] * e['Glossy Color']) * al_hi, s) / cov[..., 0]
        nm = normal_para_opengl(e['Normal'], al_hi, m, cam_rot, s) if ('Normal' in e and cam_rot is not None) else None
        celulas.append((item, m, srgb(alb), luz, esp, nm))
    ref = np.percentile(np.concatenate([c[3][c[1]] for c in celulas]), 95)          # luz "cheia" da folha inteira
    cortes = np.linspace(0, 1, a.niveis + 1)[1:-1] ** 0.85                           # faixas um pouco puxadas para a sombra
    imgs = []
    for item, m, alb, luz, esp, nm in celulas:
        k = np.digitize(np.clip(luz / ref, 0, 1), cortes)                            # 0 .. niveis-1
        k = np.where(esp > a.brilho, a.niveis, k)                                    # brilho pontual = um nível acima
        borda = m & ~(np.pad(m, 1)[:-2, 1:-1] & np.pad(m, 1)[2:, 1:-1] & np.pad(m, 1)[1:-1, :-2] & np.pad(m, 1)[1:-1, 2:])
        k = np.where(borda, -1, k)                                                   # contorno: abaixo da sombra mais escura
        rgb = np.zeros(m.shape + (3,), np.float64)
        rgb[m] = rampas(alb[m], k[m], a.niveis)                                      # contorno (k = -1): o tom mais escuro da rampa
        imgs.append((item, m, rgb, nm))
    tudo = np.concatenate([r[mm] for _, mm, r, _ in imgs]) * 255
    pal = np.clip(np.round(kmedias(tudo, a.cores)), 0, 255)
    pal = np.unique(pal, axis=0)
    pal_saida = ajustar_cor(pal, a.clarear, a.saturar)          # a busca usa a paleta original; a saída, a corrigida
    usadas = set(); por_dir = {}; por_dir_n = {}
    for item, m, rgb, nm in imgs:
        out = np.zeros(m.shape + (4,), np.uint8)
        v = rgb[m] * 255; idx = mais_proxima(v, pal); usadas |= set(idx.tolist())
        out[m, :3] = pal_saida[idx].astype(np.uint8); out[m, 3] = 255
        d, q = item['dir'], item['quadro']
        Image.fromarray(out).save(os.path.join(a.saida, f'{d}_{q:02d}.png'))
        por_dir.setdefault(d, []).append(out)
        if nm is not None:
            Image.fromarray(nm).save(os.path.join(a.saida, f'{d}_{q:02d}_n.png'))
            por_dir_n.setdefault(d, []).append(nm)
        if a.espelhar_diagonais and d in ESPELHO_5:
            de = ESPELHO_5[d]
            out_e = out[:, ::-1].copy()
            Image.fromarray(out_e).save(os.path.join(a.saida, f'{de}_{q:02d}.png'))
            por_dir.setdefault(de, []).append(out_e)
            if nm is not None:
                nm_e = espelhar_normal(nm)
                Image.fromarray(nm_e).save(os.path.join(a.saida, f'{de}_{q:02d}_n.png'))
                por_dir_n.setdefault(de, []).append(nm_e)
    ordem = [d for d in DIRS_ORDEM if d in por_dir] + [d for d in por_dir if d not in DIRS_ORDEM]
    linhas = [np.concatenate(por_dir[d], 1) for d in ordem]
    Image.fromarray(np.concatenate(linhas, 0)).save(os.path.join(a.saida, 'folha.png'))
    if por_dir_n:
        linhas_n = [np.concatenate(por_dir_n[d], 1) for d in ordem if d in por_dir_n]
        Image.fromarray(np.concatenate(linhas_n, 0)).save(os.path.join(a.saida, 'folha_n.png'))
    info = {'clarear': a.clarear, 'saturar': a.saturar, 'cores_paleta': len(pal), 'cores_usadas': len(usadas), 'niveis': a.niveis, 'W': meta['W'], 'H': meta['H'],
            'altura_alvo': meta['altura'], 'quadros': len(meta['frames']), 'direcoes': ordem, 'normal_map': bool(por_dir_n), 'anim': meta['anim'], 'modelo': meta['modelo']}
    json.dump(info, open(os.path.join(a.saida, 'pixelizar.json'), 'w'), indent=1, ensure_ascii=False); print(json.dumps(info))
    return info

if __name__ == '__main__':
    main()
