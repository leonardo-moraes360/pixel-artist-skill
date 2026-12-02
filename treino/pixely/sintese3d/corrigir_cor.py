"""Corrige a cor das partes do lote já feitas (antes de a correção entrar no `pixelizar.py`) e reavalia no crítico.

A análise de 2026-12-02 mostrou o v6s mais escuro e menos saturado que pixel art real (luminância interna 71 contra 104,
saturação 0,34 contra 0,47). A correção é a mesma do `pixelizar.py --clarear --saturar`: curva de valor
V' = 1 - (1 - V)^clarear e ganho de saturação, aplicados a cada cor (a paleta de cada sprite tem até 24 cores; nenhuma
se funde com os valores calibrados).

Para cada parte sem `cor` no `feito.json`:
1. aplica a curva às imagens de `images/` e atualiza `n_cores`/`detalhe` no `metadata.csv`;
2. roda o revisor do `pixely` de novo em cada imagem (um `pixely mcp` por processo, ver `critico.py`) e tira as que caírem em `grade`, `reamostrado`, `alfa_parcial` ou
   `rgb_float` (vão para `recusados.csv` com o motivo e "após correção de cor");
3. grava `cor` no `feito.json` (não corrige duas vezes).

Uso: python treino/pixely/sintese3d/corrigir_cor.py sintese3d_local/lote [--clarear 1.8] [--saturar 1.3] [--paralelo 8]
"""
import os, csv, json, argparse, subprocess
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
from PIL import Image
from pixelizar import ajustar_cor
from montar import PROIBIDOS, detalhe
from critico import Critico

_critico = None                                            # um `pixely mcp` por processo do pool (modelos carregados uma vez)

def _abrir_critico(pixely):
    global _critico
    _critico = Critico(pixely)

def corrigir_parte(p, clarear, saturar, pixely):
    fj = os.path.join(p, 'feito.json'); feito = json.load(open(fj))
    if feito.get('cor'): return p, 'pulada', 0, 0
    mp = os.path.join(p, 'metadata.csv')
    if not os.path.exists(mp):                             # folha recusada inteira: só marca
        feito['cor'] = [clarear, saturar]; json.dump(feito, open(fj, 'w'), ensure_ascii=False); return p, 'vazia', 0, 0
    rd = csv.DictReader(open(mp)); linhas = list(rd); cols = rd.fieldnames; ficam, saem = [], []
    if not linhas:                                         # todos os quadros já tinham sido recusados no montar
        feito['cor'] = [clarear, saturar]; json.dump(feito, open(fj, 'w'), ensure_ascii=False); return p, 'vazia', 0, 0
    for r in linhas:
        arq = os.path.join(p, 'images', r['id'] + '.png'); a = np.array(Image.open(arq).convert('RGBA')); m = a[..., 3] > 0
        cs, inv = np.unique(a[m][:, :3], axis=0, return_inverse=True)
        a[m, :3] = ajustar_cor(cs, clarear, saturar)[inv.ravel()].astype(np.uint8); Image.fromarray(a).save(arq)
        rev = _critico.revisar(arq) if _critico else json.loads(subprocess.run([pixely, 'revisar', arq], capture_output=True, text=True, check=True).stdout)
        ruins = sorted({d['defeito'] for d in rev.get('defeitos', [])} & PROIBIDOS)
        if ruins:
            saem.append({'personagem': os.path.basename(p), 'id': r['id'], 'dir': '', 'quadro': '', 'motivo': ';'.join(ruins) + ' (após correção de cor)'})
            os.remove(arq); continue
        nc = len(np.unique(a[a[..., 3] > 0][:, :3], axis=0)); r['n_cores'] = nc; r['detalhe'] = detalhe(int(r['h']), nc); ficam.append(r)
    with open(mp, 'w', newline='') as fh:
        w = csv.DictWriter(fh, cols); w.writeheader(); w.writerows(ficam)
    if saem:
        rp = os.path.join(p, 'recusados.csv'); novo = not os.path.exists(rp)
        with open(rp, 'a', newline='') as fh:
            w = csv.DictWriter(fh, ['personagem', 'id', 'dir', 'quadro', 'motivo'])
            if novo: w.writeheader()
            w.writerows(saem)
    feito['cor'] = [clarear, saturar]; feito['aceitos_apos_cor'] = len(ficam); json.dump(feito, open(fj, 'w'), ensure_ascii=False)
    return p, 'ok', len(ficam), len(saem)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('trabalho'); ap.add_argument('--clarear', type=float, default=1.8)
    ap.add_argument('--saturar', type=float, default=1.3); ap.add_argument('--paralelo', type=int, default=8); ap.add_argument('--pixely', default='bin/pixely')
    a = ap.parse_args(); base = os.path.join(a.trabalho, 'partes')
    partes = [os.path.join(base, k) for k in sorted(os.listdir(base)) if os.path.exists(os.path.join(base, k, 'feito.json'))]
    tot = {'ok': 0, 'pulada': 0, 'vazia': 0}; ficam = saem = 0
    with ProcessPoolExecutor(a.paralelo, initializer=_abrir_critico, initargs=(a.pixely,)) as ex:
        for i, f in enumerate(as_completed([ex.submit(corrigir_parte, p, a.clarear, a.saturar, a.pixely) for p in partes]), 1):
            p, st, n_ok, n_fora = f.result(); tot[st] += 1; ficam += n_ok; saem += n_fora
            if i % 100 == 0: print(json.dumps({'partes': i, **tot, 'ficam': ficam, 'saem': saem}), flush=True)
    print(json.dumps({'partes': len(partes), **tot, 'ficam': ficam, 'saem': saem}), flush=True)

if __name__ == '__main__':
    main()
