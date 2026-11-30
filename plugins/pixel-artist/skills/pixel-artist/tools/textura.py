"""Textura procedural para pixel art: espalha um ELEMENTO (escama, veio de casca, mecha de pelo, telha, folha) sobre uma
região, orientado por um campo de fluxo e colorido só com cores da própria paleta.

Baseado no algoritmo de F. Cunha, "Procedural texturing for pixel art" (TU Delft, 2025), código original
https://github.com/franciscunha/pixel-art-texturing (MIT, Copyright (c) 2025 Francisco Cunha). Esta é uma reimplementação
compacta (numpy, scipy, Pillow), com fluxo automático e cor pela rampa acrescentados para o uso pela skill.

Passos:
1. Fluxo: direção por pixel da região. A partir de traços (JSON com polilinhas, as "linhas de fluxo" da §6), a direção
   dos traços é espalhada para a região inteira por difusão (Laplace, Bezerra et al. 2010). Sem traços, `--fluxo-auto`:
   `contorno` (paralelo à borda: escamas, penas, telhas que seguem a forma), `eixo` (ao longo do eixo principal: casca,
   pelo comprido), `horizontal` ou `vertical`.
2. Posições: `aleatoria` (textura natural: casca, pelo, musgo) ou `empacotada` (padrão regular: escamas, telhas), com
   margem e densidade.
3. Cor: o elemento nunca cria cor nova. `escuro` usa o próximo tom mais escuro da paleta perto do tom da base (anda na
   rampa, §6); `diferenca` usa a cor mais próxima no CIELAB que não seja a própria; `borda` usa a cor mais frequente na
   borda da região de cor.
4. Colocação: para cada posição, escolhe a variante do elemento pela direção média local, em 8 direções.

Elemento: PNG pequeno desenhado APONTANDO PARA A DIREITA (as variantes de 90° saem por rotação, e as diagonais por
`--elemento-diagonal`, desenhado apontando para baixo-direita; sem ele, a diagonal usa a variante cardinal mais próxima).
Ou uma folha 3×3 (`--folha`) com as 8 direções em volta de um centro vazio, como no original.

Uso:
  python3 textura.py base.png --mascara mascara.png --elemento escama.png --posicao empacotada --fluxo-auto contorno \
      --cor escuro --densidade 0.9 --saida textura.png --camada camada.png [--fluxo traços.json] [--semente 0]
Máscara: PNG do tamanho da base, pixels opacos ou claros = região a texturizar. Sem máscara, usa toda a parte opaca.
"""
import os, sys, json, argparse
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from scipy import sparse
from scipy.sparse.linalg import spsolve

DIRS = [(1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1), (0, -1), (1, -1)]   # (dx, dy), ângulo 0°, 45°, ... (y para baixo)

def _lab(rgb):
    c = rgb.astype(float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

# ------------------------------------------------------------------ 1. fluxo
def fluxo_de_tracos(tracos, mask):
    """Direção dos traços nos pixels por onde passam, espalhada pela máscara por difusão (Laplace com Neumann)."""
    H, W = mask.shape; V = np.zeros((H, W, 2)); fixo = np.zeros((H, W), bool)
    for t in tracos:
        p = np.array(t, float)
        for a, b in zip(p[:-1], p[1:]):
            d = b - a; n = max(1, int(np.ceil(np.abs(d).max())))
            u = d / (np.linalg.norm(d) + 1e-9)
            for s in np.linspace(0, 1, n + 1):
                x, y = (a + s * d).round().astype(int)
                if 0 <= y < H and 0 <= x < W: V[y, x] += u; fixo[y, x] = True
    if not fixo.any(): raise SystemExit('traços fora da imagem')
    V[fixo] /= np.linalg.norm(V[fixo], axis=1, keepdims=True) + 1e-9
    dom = mask | fixo
    idx = -np.ones((H, W), int); ys, xs = np.nonzero(dom); idx[ys, xs] = np.arange(len(ys)); n = len(ys)
    rows, cols, vals = [], [], []; diag = np.zeros(n)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
        yy, xx = ys + dy, xs + dx
        ok = (yy >= 0) & (yy < H) & (xx >= 0) & (xx < W)
        ok[ok] &= idx[yy[ok], xx[ok]] >= 0
        i = np.nonzero(ok)[0]; j = idx[yy[ok], xx[ok]]
        rows += i.tolist(); cols += j.tolist(); vals += [-1.0] * len(i); diag[i] += 1
    A = sparse.coo_matrix((vals, (rows, cols)), shape=(n, n)).tolil()
    A.setdiag(diag)
    f = fixo[ys, xs]; A[np.nonzero(f)[0], :] = 0; A[np.nonzero(f)[0], np.nonzero(f)[0]] = 1
    A = A.tocsr(); out = np.zeros((H, W, 2))
    for c in range(2):
        b = np.where(f, V[ys, xs, c], 0.0)
        out[ys, xs, c] = spsolve(A, b) if (~f).any() else b
    return out

def fluxo_auto(modo, mask):
    H, W = mask.shape; out = np.zeros((H, W, 2))
    if modo in ('horizontal', 'vertical'):
        out[mask] = (1, 0) if modo == 'horizontal' else (0, 1); return out
    if modo == 'eixo':
        ys, xs = np.nonzero(mask); C = np.cov(np.stack([xs, ys]).astype(float))
        v = np.linalg.eigh(C)[1][:, -1]; out[mask] = v / (np.linalg.norm(v) + 1e-9); return out
    if modo == 'contorno':   # tangente às curvas de nível da distância à borda (paralelo ao contorno)
        d = ndi.gaussian_filter(ndi.distance_transform_edt(np.pad(mask, 1))[1:-1, 1:-1], 1.0)
        gy, gx = np.gradient(d); t = np.stack([-gy, gx], -1)
        nrm = np.linalg.norm(t, axis=-1, keepdims=True); t = np.where(nrm > 1e-6, t / np.maximum(nrm, 1e-9), 0)
        out[mask] = t[mask]; return out
    raise SystemExit(f'--fluxo-auto desconhecido: {modo}')

def direcao(v):
    """Índice em DIRS (8 direções) do vetor médio; -1 se nulo."""
    if np.linalg.norm(v) < 1e-6: return -1
    return int(np.round(np.arctan2(v[1], v[0]) / (np.pi / 4))) % 8

# ------------------------------------------------------------------ elemento em 8 direções
def variantes(elem, diag=None, folha=None):
    if folha is not None:   # folha 3×3: célula (linha, coluna) = (dy+1, dx+1)
        h, w = folha.shape[0] // 3, folha.shape[1] // 3
        return [folha[(dy + 1) * h:(dy + 2) * h, (dx + 1) * w:(dx + 2) * w] for dx, dy in DIRS]
    out = [None] * 8
    for k in range(4): out[2 * k] = np.rot90(elem, -k)          # 0°, 90°, 180°, 270° (y para baixo: rot90 horário)
    for k in range(4): out[2 * k + 1] = np.rot90(diag, -k) if diag is not None else out[2 * k]
    return out

# ------------------------------------------------------------------ 2. posições
def posicoes(mask, forma, modo, rng, margem=(0, 0), densidade=1.0, parcial=False):
    H, W = mask.shape; h, w = forma; mx, my = margem
    livre = np.ones((H, W), bool); out = []
    cand = list(zip(*np.nonzero(mask))); rng.shuffle(cand); fila = []
    vistos = set()
    def cabe(y, x):
        if y < 0 or x < 0 or y + h > H or x + w > W: return False
        reg = mask[y:y + h, x:x + w]
        if not (reg.any() if parcial else reg.all()): return False
        return livre[max(0, y - my):y + h + my, max(0, x - mx):x + w + mx].all()
    while cand or fila:
        y, x = fila.pop(0) if fila else cand.pop()
        if (y, x) in vistos: continue
        vistos.add((y, x))
        if not cabe(y, x): continue
        livre[max(0, y - my):y + h + my, max(0, x - mx):x + w + mx] = False
        if rng.random() <= densidade: out.append((y, x))
        if modo == 'empacotada':   # vizinhos com deslocamento de meia célula entre linhas (tijolo): escamas e telhas
            sy, sx = h + 2 * my, w + 2 * mx
            fila += [(y, x - sx), (y, x + sx)] + [(y + dy * sy, x + dx * sx // 2) for dy in (-1, 1) for dx in (-1, 1)]
    return out

# ------------------------------------------------------------------ 3. cor (só da paleta)
def mapa_de_cor(base, mask, modo, excluir=()):
    op = base[..., 3] > 0
    pal = np.unique(base[op][:, :3], axis=0)
    pal = np.array([c for c in pal if tuple(c) not in set(map(tuple, excluir))]) if len(excluir) else pal
    L = _lab(pal); out = base[..., :3].copy()
    if modo in ('escuro', 'diferenca'):
        for c in np.unique(base[mask][:, :3], axis=0):
            lc = _lab(c[None])[0]; d = np.linalg.norm(L - lc, axis=1)
            ok = d > 1e-6
            if modo == 'escuro': ok &= L[:, 0] < lc[0] - 1   # só tons mais escuros: o próximo degrau da rampa
            if not ok.any(): ok = d > 1e-6
            if not ok.any(): continue
            alvo = pal[np.where(ok)[0][np.argmin(d[ok])]]
            out[mask & np.all(base[..., :3] == c, -1)] = alvo
        return out
    if modo == 'borda':
        cores, lab = np.unique(base[..., :3].reshape(-1, 3), axis=0, return_inverse=True); lab = lab.reshape(base.shape[:2])
        for k in np.unique(lab[mask]):
            reg, n = ndi.label(mask & (lab == k))
            for r in range(1, n + 1):
                m = reg == r; b = ndi.binary_dilation(m) & ~m & op
                if not b.any(): continue
                cs, cn = np.unique(base[b][:, :3], axis=0, return_counts=True)
                ordem = [cs[i] for i in np.argsort(-cn) if tuple(cs[i]) not in set(map(tuple, excluir))]
                if ordem: out[m] = ordem[0]
        return out
    raise SystemExit(f'--cor desconhecida: {modo}')

# ------------------------------------------------------------------ 4. colocação
def texturizar(base, mask, elem, fluxo, modo_pos='aleatoria', modo_cor='escuro', densidade=1.0, margem=(0, 0), semente=0,
               diag=None, folha=None, excluir=(), parcial=False):
    rng = np.random.default_rng(semente)
    vs = variantes(elem, diag, folha); h = max(v.shape[0] for v in vs); w = max(v.shape[1] for v in vs)
    cores = mapa_de_cor(base, mask, modo_cor, excluir)
    camada = np.zeros_like(base); n = 0
    for y, x in posicoes(mask, (h, w), modo_pos, rng, margem, densidade, parcial):
        k = direcao(fluxo[y:y + h, x:x + w][mask[y:y + h, x:x + w]].mean(0)) if mask[y:y + h, x:x + w].any() else -1
        if k < 0: continue
        v = vs[k]; on = v[..., 3] > 127
        reg = mask[y:y + v.shape[0], x:x + v.shape[1]] & on[:mask[y:y + v.shape[0], x:x + v.shape[1]].shape[0], :mask[y:y + v.shape[0], x:x + v.shape[1]].shape[1]]
        if not reg.any(): continue
        cs, cn = np.unique(cores[y:y + v.shape[0], x:x + v.shape[1]][reg], axis=0, return_counts=True)
        cor = cs[np.argmax(cn)]                                   # cor do elemento: moda do mapa de cor sob ele
        sub = camada[y:y + reg.shape[0], x:x + reg.shape[1]]; sub[reg, :3] = cor; sub[reg, 3] = 255; n += 1
    final = base.copy(); m = camada[..., 3] > 0; final[m] = camada[m]
    return final, camada, n

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('base'); ap.add_argument('--mascara'); ap.add_argument('--elemento'); ap.add_argument('--elemento-diagonal')
    ap.add_argument('--folha', help='folha 3x3 com as 8 direções (centro vazio), no lugar de --elemento')
    ap.add_argument('--fluxo', help='JSON: lista de polilinhas [[x,y],...] em pixels da base')
    ap.add_argument('--fluxo-auto', default='contorno', choices=['contorno', 'eixo', 'horizontal', 'vertical'])
    ap.add_argument('--posicao', default='aleatoria', choices=['aleatoria', 'empacotada'])
    ap.add_argument('--cor', default='escuro', choices=['escuro', 'diferenca', 'borda'])
    ap.add_argument('--excluir', default='', help='cores hex a não usar, separadas por vírgula (ex.: contorno preto)')
    ap.add_argument('--densidade', type=float, default=1.0); ap.add_argument('--margem', default='0,0', help='mx,my (pode ser negativa)')
    ap.add_argument('--parcial', action='store_true', help='aceita elemento só em parte dentro da máscara')
    ap.add_argument('--semente', type=int, default=0)
    ap.add_argument('--saida', required=True); ap.add_argument('--camada', help='grava só a camada de textura (para o Aseprite)')
    a = ap.parse_args()
    base = np.array(Image.open(a.base).convert('RGBA'))
    mask = (np.array(Image.open(a.mascara).convert('RGBA'))[..., 3] > 127) & (np.array(Image.open(a.mascara).convert('L')) > 127) if a.mascara else base[..., 3] > 0
    mask &= base[..., 3] > 0
    ler = lambda p: np.array(Image.open(p).convert('RGBA')) if p else None
    elem, diag, folha = ler(a.elemento), ler(a.elemento_diagonal), ler(a.folha)
    if elem is None and folha is None: raise SystemExit('informe --elemento ou --folha')
    fluxo = fluxo_de_tracos(json.load(open(a.fluxo)), mask) if a.fluxo else fluxo_auto(a.fluxo_auto, mask)
    excl = [tuple(int(h.strip('#')[i:i + 2], 16) for i in (0, 2, 4)) for h in a.excluir.split(',') if h.strip()]
    mx, my = (int(v) for v in a.margem.split(','))
    final, camada, n = texturizar(base, mask, elem, fluxo, a.posicao, a.cor, a.densidade, (mx, my), a.semente, diag, folha, excl, a.parcial)
    Image.fromarray(final).save(a.saida)
    if a.camada: Image.fromarray(camada).save(a.camada)
    novas = len({tuple(c) for c in final[final[..., 3] > 0][:, :3]} - {tuple(c) for c in base[base[..., 3] > 0][:, :3]})
    print(json.dumps({'elementos': n, 'pixels_texturizados': int((camada[..., 3] > 0).sum()), 'cores_novas': novas}, ensure_ascii=False))

if __name__ == '__main__':
    main()
