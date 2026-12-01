"""Verificação técnica mínima de um item do lote de seres vivos (igual para Claude e inkling).

Uso: python3 -I verificar.py <pasta do item> <xNN> <resolucao> <realismo> <animado 0|1> [mudança máxima entre quadros, padrão 0.35; efeito: 0.8]
Checa: xNN.png existe; altura = resolução pedida (32/48/64/96) e largura <= 1,6× a altura; alfa binário; cobertura opaca
>= 12%; teto de cores pelo realismo (chibi 16, estilizado 24, realista 48, hiper-realista 256); animado: xNN_sheet.png com
4 quadros lado a lado do mesmo tamanho, quadro 0 == xNN.png, e cada quadro difere do anterior em 0,3%-35% dos pixels.
Sai com código 1 e a lista de falhas, ou 0 e um resumo.
"""
import os, sys, re
import numpy as np
from PIL import Image

TETO = {'chibi': 16, 'estilizado': 24, 'realista': 48, 'hiper-realista': 256}

def cores(a):
    m = a[..., 3] > 0
    return len(np.unique(a[m][:, :3], axis=0))

def main(pasta, item, resolucao, realismo, animado, dmax=0.35):
    falhas = []
    h_alvo = int(re.search(r'(\d+)\s*px', resolucao).group(1))
    p = os.path.join(pasta, item + '.png')
    if not os.path.exists(p): print(f'FALHA: falta {item}.png'); sys.exit(1)
    a = np.array(Image.open(p).convert('RGBA'))
    H, W = a.shape[:2]
    if H != h_alvo: falhas.append(f'altura {H}, pedida {h_alvo}')
    if W > 1.6 * h_alvo: falhas.append(f'largura {W} > 1,6× a altura')
    al = a[..., 3]
    if ((al > 0) & (al < 255)).any(): falhas.append(f'alfa não binário em {int(((al > 0) & (al < 255)).sum())} px')
    cob = float((al > 0).mean())
    if cob < 0.12: falhas.append(f'cobertura {cob:.0%} < 12%')
    nc = cores(a); teto = TETO.get(realismo, 48)
    if nc > teto: falhas.append(f'{nc} cores > teto {teto} ({realismo})')
    if nc < 4: falhas.append(f'só {nc} cores')
    if animado:
        s = os.path.join(pasta, item + '_sheet.png')
        if not os.path.exists(s): falhas.append(f'falta {item}_sheet.png')
        else:
            b = np.array(Image.open(s).convert('RGBA'))
            if b.shape[0] != H or b.shape[1] != 4 * W: falhas.append(f'sheet {b.shape[1]}x{b.shape[0]}, esperado {4 * W}x{H}')
            else:
                fr = [b[:, i * W:(i + 1) * W] for i in range(4)]
                if not np.array_equal(fr[0], a): falhas.append('quadro 0 do sheet != png')
                for i in range(4):
                    d = float(np.any(fr[i] != fr[(i + 1) % 4], -1).mean())
                    if not 0.003 <= d <= dmax: falhas.append(f'quadro {i}->{(i + 1) % 4} muda {d:.1%} (0,3%-{dmax:.0%})')
                if ((b[..., 3] > 0) & (b[..., 3] < 255)).any(): falhas.append('alfa não binário no sheet')
    if falhas: print('FALHA: ' + '; '.join(falhas)); sys.exit(1)
    print(f'OK {item}: {W}x{H}, {nc} cores, cobertura {cob:.0%}' + (', sheet 4 quadros' if animado else ''))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5] == '1', float(sys.argv[6]) if len(sys.argv) > 6 else 0.35)
