"""Nota automática de uma arte gerada (roda no venv do pixely: numpy, scipy, Pillow, torch).

Uso: python3 -I pontuar.py saida.png tarefa.json
Saída (stdout): JSON com 'soft' (0..1), 'componentes' e 'falhas' (frases curtas para a reflexão do otimizador).

Componentes (pesos em PESOS):
- formato: tamanho dentro da faixa da tarefa, sem semitransparência, escala nativa (sem ampliação inteira), nº de cores
- fundo: sprite/prop/animal com fundo transparente e silhueta ocupando 10–90% do quadro; cena/tile opaco
- limpeza: pixels isolados no interior ≤ 2% e cantos em L na borda da silhueta ≤ 2% (sprites)
- riqueza: tons suficientes para volume (≥ 8 cores em sprite, ≥ 24 em cena), sem chapado (maior cor ≤ 45% da área)
- pixel_art (todos): 1 − P(reamostrado) do pixely v0.2: a imagem parece pixel art (sem borrão, reamostragem, AA difuso)
- pixely (só sprites): probabilidade de 'limpo' do crítico pixely v0.2 (relativa a 0,4); em cena opaca ela não é confiável
- atmosfera (só cena): contraste do fundo entre 0,3× e 0,5× e detalhe entre 0,25× e 0,5× os da frente (skill 0.5.0)
- transicao (só cena): maior salto de detalhe entre 12 faixas horizontais vizinhas ≤ 0,6 em log2
- parametros: a resposta trouxe a linha de parâmetros resolvidos (verificado no rollout)
"""
import sys, os, json, math
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

AQUI = os.path.dirname(os.path.abspath(__file__))
PIXELY = os.path.abspath(os.path.join(AQUI, '..', '..', '..', 'pixely'))
PESOS = {'pixel_art': 2.5, 'formato': 2.0, 'fundo': 1.0, 'limpeza': 1.0, 'riqueza': 1.5, 'pixely': 1.5, 'atmosfera': 2.0, 'transicao': 1.5, 'parametros': 0.5}

def native_scale(a):
    H, W = a.shape[:2]
    for k in (8, 6, 5, 4, 3, 2):
        if H % k or W % k: continue
        s = a[::k, ::k]
        if np.array_equal(np.repeat(np.repeat(s, k, 0), k, 1), a): return k
    return 1

def lab_L(rgb):
    c = rgb.astype(float) / 255; c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    y = c @ np.array([0.2126, 0.7152, 0.0722]); f = np.where(y > 0.008856, np.cbrt(y), 7.787 * y + 16 / 116)
    return 116 * f - 16

def faixa(v, lo, hi):
    if lo <= v <= hi: return 1.0
    d = (lo - v) / max(lo, 1) if v < lo else (v - hi) / max(hi, 1)
    return max(0.0, 1.0 - 2 * d)

def rampa(v, bom, ruim):
    """1 quando v <= bom, 0 quando v >= ruim, linear entre."""
    if v <= bom: return 1.0
    if v >= ruim: return 0.0
    return 1.0 - (v - bom) / (ruim - bom)

def planos(rgb):
    H, W = rgb.shape[:2]; L = lab_L(rgb)
    r = rgb.astype(int); code = r[..., 0] * 65536 + r[..., 1] * 256 + r[..., 2]
    ch = np.zeros((H, W), bool); ch[:, :-1] |= code[:, :-1] != code[:, 1:]; ch[:-1] |= code[:-1] != code[1:]
    fg = np.zeros((H, W), bool); fg[int(H * 0.8):] = True
    bg = np.zeros((H, W), bool); bg[int(H * 0.2):int(H * 0.45)] = True
    out = {}
    for n, m in (('frente', fg), ('fundo', bg)):
        out[n] = {'contraste': float(L[m].std()), 'detalhe': float(ch[m].mean())}
    return out

def pixely_defeitos(png):
    """Probabilidades do crítico pixely v0.2, ou None se o pixely não estiver disponível."""
    try:
        sys.path.insert(0, PIXELY)
        from pixely.predict import load_run, score
        m = load_run(os.path.join(PIXELY, 'runs', 'v02'))
        return score(m, np.array(Image.open(png).convert('RGBA')))['defeitos']
    except Exception:
        return None

def main(png, tarefa_path):
    t = json.load(open(tarefa_path)); tipo = t['tipo']
    falhas, comp = [], {}
    im = Image.open(png); a = np.array(im.convert('RGBA')); H, W = a.shape[:2]
    alpha = a[..., 3]
    semi = int(((alpha > 0) & (alpha < 255)).sum())
    k = native_scale(a)
    cores = len(np.unique(a[alpha > 0][:, :3], axis=0)) if (alpha > 0).any() else 0
    # ---- formato ----
    f_tam = min(faixa(W, *t['w']), faixa(H, *t['h']))
    if f_tam < 1: falhas.append(f"tamanho {W}x{H} fora da faixa {t['w']}x{t['h']} pedida para {tipo}")
    f_semi = 1.0 if semi == 0 else 0.0
    if semi: falhas.append(f'{semi} pixels semitransparentes (pixel art exige alfa binário)')
    f_nat = 1.0 if k == 1 else 0.0
    if k > 1: falhas.append(f'imagem é ampliação {k}x de uma menor: salve na resolução nativa')
    f_cor = 1.0 if cores <= t.get('max_cores', 64) else rampa(cores, t.get('max_cores', 64), t.get('max_cores', 64) * 3)
    if cores > t.get('max_cores', 64): falhas.append(f"{cores} cores, acima de {t.get('max_cores', 64)}: paleta mestre limitada")
    comp['formato'] = (f_tam + f_semi + f_nat + f_cor) / 4
    # ---- fundo ----
    opaco = alpha >= 128; cob = float(opaco.mean())
    if tipo in ('cena', 'tile'):
        comp['fundo'] = 1.0 if cob > 0.999 else 0.0
        if cob <= 0.999: falhas.append(f'{tipo} deve ser opaco; {100 * (1 - cob):.0f}% transparente')
    else:
        cantos = [opaco[0, 0], opaco[0, -1], opaco[-1, 0], opaco[-1, -1]]
        comp['fundo'] = (0.5 if not any(cantos) else 0.0) + (0.5 if 0.1 <= cob <= 0.9 else 0.0)
        if any(cantos): falhas.append('sprite com fundo opaco: o fundo deve ser transparente')
        if not 0.1 <= cob <= 0.9: falhas.append(f'silhueta ocupa {100 * cob:.0f}% do quadro (esperado 10–90%)')
    # ---- limpeza ----
    rgb = a[..., :3]; r = rgb.astype(int); code = np.where(opaco, r[..., 0] * 65536 + r[..., 1] * 256 + r[..., 2], -1)
    P = np.pad(code, 1, constant_values=-2); same = np.zeros((H, W), bool)
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dy or dx: same |= P[1 + dy:1 + dy + H, 1 + dx:1 + dx + W] == code
    interior = ndi.binary_erosion(opaco)
    iso = float((interior & ~same).sum() / max(interior.sum(), 1))
    lim = (0.06, 0.15) if tipo in ('cena', 'tile') else (0.02, 0.08)   # cena: flores e folhas soltas são intencionais
    l_iso = rampa(iso, *lim)
    if iso > lim[0]: falhas.append(f'{100 * iso:.1f}% de pixels isolados (ruído/chuvisco) no interior')
    l_l = 1.0
    if tipo not in ('cena', 'tile'):
        edge = opaco & ~ndi.binary_erosion(opaco)
        Ls = 0
        for y, x in zip(*np.nonzero(edge)):
            for dy in (-1, 1):
                for dx in (-1, 1):
                    yy, xx = y + dy, x + dx
                    if 0 <= yy < H and 0 <= xx < W and 0 <= y + dy < H and 0 <= x + dx < W:
                        if edge[y, xx] and edge[yy, x] and not opaco[yy, xx]: Ls += 1
        rate = Ls / max(edge.sum(), 1)
        l_l = rampa(rate, 0.02, 0.08)
        if rate > 0.02: falhas.append(f'{100 * rate:.1f}% de cantos em L no contorno (doubles): linhas de 1 px limpas')
    comp['limpeza'] = (l_iso + l_l) / 2
    # ---- riqueza ----
    alvo = 24 if tipo == 'cena' else (12 if tipo == 'tile' else 8)
    _, cnt = np.unique(code[opaco], return_counts=True)
    dom = float(cnt.max() / max(cnt.sum(), 1)) if len(cnt) else 1.0
    comp['riqueza'] = (min(1.0, cores / alvo) + rampa(dom, 0.45, 0.8)) / 2
    if cores < alvo: falhas.append(f'só {cores} cores: poucos tons para volume (esperado ≥ {alvo})')
    if dom > 0.45: falhas.append(f'uma cor cobre {100 * dom:.0f}% da área: áreas chapadas, sem volume nem textura')
    # ---- pixely ----
    # pixely foi treinado em sprites com fundo transparente: em cena/tile opacos ele sai da distribuição (dá 'limpo' ~0,06
    # para qualquer cena), então só entra para sprites
    dfs = pixely_defeitos(png)
    # "parece pixel art?": a classe 'reamostrado' do pixely separa pixel art (≈0,01) de imagem borrada/reamostrada
    # (0,7–0,97) também em cenas; JPEG fica parcial e redução bicúbica quase não é detectada (limitação do v0.2)
    if dfs is not None:
        pr = float(dfs['reamostrado'])
        comp['pixel_art'] = rampa(pr, 0.10, 0.50)
        if pr > 0.10: falhas.append(f'pixely: P(reamostrado)={pr:.2f}: a imagem não parece pixel art (borrada, reamostrada ou com AA difuso)')
    pl = float(dfs['limpo']) if (dfs is not None and tipo not in ('cena', 'tile')) else None
    if pl is not None: comp['pixely'] = min(1.0, pl / 0.4)
    if pl is not None and pl < 0.3: falhas.append(f'crítico pixely: probabilidade de limpo {pl:.2f} (defeito de sombreamento provável)')
    # ---- atmosfera ----
    if tipo == 'cena':
        p = planos(rgb)
        rc = p['fundo']['contraste'] / max(p['frente']['contraste'], 1e-6)
        rd = p['fundo']['detalhe'] / max(p['frente']['detalhe'], 1e-6)
        # skill 0.5.0: faixa com piso e teto (fundo vazio também é defeito)
        def faixa_rel(v, lo, hi): return rampa(v, hi, 2 * hi) if v >= lo else max(0.0, v / lo)
        comp['atmosfera'] = (faixa_rel(rc, 0.3, 0.5) + faixa_rel(rd, 0.25, 0.5)) / 2
        if rc > 0.5: falhas.append(f'fundo com {rc:.2f}x o contraste da frente: sem perspectiva atmosférica (alvo 0,3–0,5)')
        if rd > 0.5: falhas.append(f'fundo com {rd:.2f}x o detalhe da frente: planos distantes devem ser massas simples (alvo 0,25–0,5)')
        if rc < 0.3: falhas.append(f'fundo com só {rc:.2f}x o contraste da frente: fundo apagado demais (alvo 0,3–0,5)')
        if rd < 0.25: falhas.append(f'fundo com só {rd:.2f}x o detalhe da frente: fundo simples demais, sem estrutura nem continuidade (alvo 0,25–0,5)')
        comp['planos'] = p
        # perfil de profundidade: maior salto de detalhe entre 12 faixas vizinhas (alvo ≤ 0,6 em log2)
        r_ = rgb.astype(int); code_ = r_[..., 0] * 65536 + r_[..., 1] * 256 + r_[..., 2]
        ch = np.zeros((H, W), bool); ch[:, :-1] |= code_[:, :-1] != code_[:, 1:]; ch[:-1] |= code_[:-1] != code_[1:]
        d = [max(float(ch[H * i // 12:H * (i + 1) // 12].mean()), 1e-3) for i in range(12)]
        salto = max(abs(math.log2(d[i + 1] / d[i])) for i in range(11))
        comp['transicao'] = rampa(salto, 0.6, 1.5)
        if salto > 0.6: falhas.append(f'salto de detalhe de {salto:.2f} (log2) entre faixas vizinhas: quebra entre planos, falta transição (alvo ≤ 0,6)')
    pesos = {k2: w for k2, w in PESOS.items() if k2 in comp and isinstance(comp[k2], float)}
    return {'comp': comp, 'pesos': pesos, 'falhas': falhas, 'tamanho': [W, H], 'cores': cores}

if __name__ == '__main__':
    print(json.dumps(main(sys.argv[1], sys.argv[2]), ensure_ascii=False))
