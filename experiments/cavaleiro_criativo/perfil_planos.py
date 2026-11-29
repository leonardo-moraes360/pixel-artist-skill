"""Perfil de profundidade de uma cena: detalhe e contraste por faixa horizontal, de cima (longe) para baixo (perto).

Uso: python3 -I perfil_planos.py cena.png [outra.png ...] [--faixas 12]
Para cada faixa: detalhe = fração de pixels com cor diferente do vizinho (direita/baixo), contraste = desvio de L*.
Resumo por cena:
- salto_max: maior salto de detalhe entre faixas vizinhas, em log2 (1,0 = o detalhe dobra ou cai pela metade de uma faixa
  para a seguinte). Mede a "quebra" entre planos: passagem suave dá saltos pequenos.
- piso_fundo: detalhe médio do terço de cima do chão/fundo dividido pelo detalhe do terço de baixo (frente). Mede se o
  fundo ficou simples demais (perto de 0 = fundo sem detalhe).
"""
import sys, json, math, argparse
import numpy as np
from PIL import Image

def lab_L(rgb):
    c = rgb.astype(float) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    y = c @ np.array([0.2126, 0.7152, 0.0722]); f = np.where(y > 0.008856, np.cbrt(y), 7.787 * y + 16 / 116)
    return 116 * f - 16

def perfil(png, n):
    rgb = np.array(Image.open(png).convert('RGB')); H, W = rgb.shape[:2]
    r = rgb.astype(int); code = r[..., 0] * 65536 + r[..., 1] * 256 + r[..., 2]
    ch = np.zeros((H, W), bool); ch[:, :-1] |= code[:, :-1] != code[:, 1:]; ch[:-1] |= code[:-1] != code[1:]
    L = lab_L(rgb); faixas = []
    for i in range(n):
        y0, y1 = H * i // n, H * (i + 1) // n
        faixas.append({'y': [y0, y1], 'detalhe': round(float(ch[y0:y1].mean()), 3), 'contraste': round(float(L[y0:y1].std()), 1)})
    d = [max(f['detalhe'], 1e-3) for f in faixas]
    saltos = [abs(math.log2(d[i + 1] / d[i])) for i in range(n - 1)]
    terço = n // 3
    return {'cena': png, 'faixas': faixas, 'salto_max': round(max(saltos), 2), 'salto_medio': round(sum(saltos) / len(saltos), 2),
            'piso_fundo': round(float(np.mean(d[terço:2 * terço]) / np.mean(d[2 * terço:])), 2)}

if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('cenas', nargs='+'); ap.add_argument('--faixas', type=int, default=12)
    a = ap.parse_args()
    for c in a.cenas:
        p = perfil(c, a.faixas)
        print(json.dumps({k: p[k] for k in ('cena', 'salto_max', 'salto_medio', 'piso_fundo')} | {'detalhe_por_faixa': [f['detalhe'] for f in p['faixas']]}, ensure_ascii=False))
