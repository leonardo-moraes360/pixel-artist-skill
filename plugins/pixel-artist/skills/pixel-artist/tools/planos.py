"""Checks de cena: perspectiva atmosférica e ponto focal (contraste, saturação e detalhe por plano).

Uso: python3 -I planos.py cena.png [--frente y0,y1] [--fundo x0,y0,x1,y1] [--foco x0,y0,x1,y1] [--realismo nível] [--perfil [--faixas 12]]
- frente: faixa de linhas do primeiro plano (padrão: 80–100% da altura)
- fundo: caixa do plano mais distante. Padrão: 25% da altura a partir da linha onde o terreno começa (primeira linha,
  abaixo do topo, em que as cores exclusivas do céu cobrem menos da metade; cai para 20–45% da altura se não achar), largura
  toda. A saída mostra a caixa usada (`caixa_fundo`). Prefira passar a caixa certa (ex.: só a colina e o castelo): na largura
  toda, copa e tronco de árvore entram na faixa e inflam o contraste.
- foco: caixa do ponto focal (ex.: o personagem), para comparar o contraste dele com o do fundo
Coordenadas em pixels da imagem; fim exclusivo. Métricas:
  contraste = desvio de L*; saturação = croma médio C*ab; detalhe = fração de pixels com cor diferente do vizinho
Alvos (SKILL.md, seção Cena): no plano mais distante, detalhe na faixa do nível (--realismo: hiper-realista 0,6–0,9×,
realista 0,4–0,6×, estilizado e chibi 0,25–0,5×; padrão estilizado, o alvo antigo) o da frente, contraste entre 0,3× e 0,5×,
saturação ≤ 0,6×; contraste do foco ≥ o do fundo.
--perfil: detalhe por faixa horizontal (de cima, longe, para baixo, perto); salto_max = maior salto de detalhe entre faixas
vizinhas em log2 (alvo ≤ 0,6, salvo bordas de silhueta intencionais); vale = faixa com menos detalhe abaixo do céu.
"""
import sys, json, math, argparse
import numpy as np
from PIL import Image

def lab(rgb):
    c = rgb.astype(float) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    x = c @ M.T / [0.95047, 1, 1.08883]; f = np.where(x > 0.008856, np.cbrt(x), 7.787 * x + 16 / 116)
    return np.stack([116 * f[..., 1] - 16, 500 * (f[..., 0] - f[..., 1]), 200 * (f[..., 1] - f[..., 2])], -1)

def medir(rgb, m):
    L = lab(rgb); r = rgb.astype(int); code = r[..., 0] * 65536 + r[..., 1] * 256 + r[..., 2]
    ch = np.zeros(m.shape, bool); ch[:, :-1] |= code[:, :-1] != code[:, 1:]; ch[:-1] |= code[:-1] != code[1:]
    return {'contraste': round(float(L[..., 0][m].std()), 2), 'saturacao': round(float(np.hypot(L[..., 1], L[..., 2])[m].mean()), 2),
            'detalhe': round(float(ch[m].mean()), 3)}

def perfil(rgb, n):
    H, W = rgb.shape[:2]; r = rgb.astype(int); code = r[..., 0] * 65536 + r[..., 1] * 256 + r[..., 2]
    ch = np.zeros((H, W), bool); ch[:, :-1] |= code[:, :-1] != code[:, 1:]; ch[:-1] |= code[:-1] != code[1:]
    d = [max(float(ch[H * i // n:H * (i + 1) // n].mean()), 1e-3) for i in range(n)]
    saltos = [abs(math.log2(d[i + 1] / d[i])) for i in range(n - 1)]
    k = int(np.argmax(saltos))
    return {'detalhe_por_faixa': [round(x, 3) for x in d], 'salto_max_log2': round(max(saltos), 2),
            'salto_max_entre_faixas': [k, k + 1], 'passa_salto': max(saltos) <= 0.6}

def inicio_do_terreno(rgb):
    """Primeira linha (abaixo dos 10% de cima) em que as cores só do céu cobrem < 50% por 3 linhas seguidas; None se não achar.
    Cores do céu = cores das linhas do topo que não aparecem na metade de baixo."""
    H = rgb.shape[0]; r = rgb.astype(int); code = r[..., 0] * 65536 + r[..., 1] * 256 + r[..., 2]
    ceu = np.setdiff1d(np.unique(code[:max(2, H // 10)]), np.unique(code[H // 2:]))
    if not len(ceu): return None
    frac = np.isin(code, ceu).mean(1)
    return next((y for y in range(H // 10, H - 3) if frac[y:y + 3].max() < 0.5), None)

# faixa de detalhe do plano distante ÷ primeiro plano por nível de realismo (SKILL.md §1)
FAIXA_DETALHE = {'hiper-realista': (0.6, 0.9), 'realista': (0.4, 0.6), 'estilizado': (0.25, 0.5), 'chibi': (0.25, 0.5)}

def caixa(txt, H, W):
    x0, y0, x1, y1 = map(int, txt.split(',')); m = np.zeros((H, W), bool); m[y0:y1, x0:x1] = True; return m

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('png'); ap.add_argument('--frente'); ap.add_argument('--fundo'); ap.add_argument('--foco')
    ap.add_argument('--perfil', action='store_true'); ap.add_argument('--faixas', type=int, default=12)
    ap.add_argument('--realismo', choices=sorted(FAIXA_DETALHE), default='estilizado')
    a = ap.parse_args()
    im = np.array(Image.open(a.png).convert('RGBA')); rgb, op = im[..., :3], im[..., 3] >= 128; H, W = op.shape
    fr = np.zeros((H, W), bool)
    if a.frente: y0, y1 = map(int, a.frente.split(',')); fr[y0:y1] = True
    else: fr[int(H * 0.8):] = True
    if a.fundo:
        fu = caixa(a.fundo, H, W); cx = [int(v) for v in a.fundo.split(',')]
    else:
        y0 = inicio_do_terreno(rgb); y0, y1 = (y0, min(H, y0 + H // 4)) if y0 is not None else (int(H * 0.2), int(H * 0.45))
        fu = np.zeros((H, W), bool); fu[y0:y1] = True; cx = [0, y0, W, y1]
    F, B = medir(rgb, fr & op), medir(rgb, fu & op)
    razao = {k: round(B[k] / max(F[k], 1e-6), 2) for k in F}
    d0, d1 = FAIXA_DETALHE[a.realismo]
    alvo = {'contraste': 0.5, 'saturacao': 0.6, 'detalhe': d1}
    piso = {'contraste': 0.3, 'detalhe': d0}
    out = {'realismo': a.realismo, 'faixa_detalhe': [d0, d1], 'frente': F, 'fundo': B, 'caixa_fundo': cx, 'caixa_fundo_automatica': not a.fundo, 'razao_fundo_frente': razao,
           'passa': {k: piso.get(k, 0) <= razao[k] <= alvo[k] for k in alvo}}
    if a.foco:
        Fo = medir(rgb, caixa(a.foco, H, W) & op); out['foco'] = Fo
        out['passa']['foco_mais_contrastado_que_fundo'] = Fo['contraste'] >= B['contraste']
    if a.perfil:
        out['perfil'] = perfil(rgb, a.faixas)
    print(json.dumps(out, ensure_ascii=False))

if __name__ == '__main__':
    main()
