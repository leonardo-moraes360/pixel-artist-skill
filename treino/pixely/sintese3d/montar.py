"""Síntese 3D (proposta): sprites de `pixelizar.py` -> itens no esquema do dataset v6, com o aceite do crítico.

Para cada (direção, quadro): recorta pela silhueta (como o build do v6), grava `images/<id>.png` e uma linha de
`metadata.csv` com `sintetico=1`, `origem_sintetica=render3d`, `extra=anim=;dir=;quadro=;folha=` e a autoria/licença do
modelo 3D de origem. O aceite roda o revisor do `pixely` em cada sprite (um processo `pixely mcp` para a folha
inteira, ver `critico.py`; antes era um `pixely revisar` por sprite, que recarregava os modelos a cada chamada): o item sai com `aceito=0` se o revisor levantar
`grade`, `reamostrado`, `alfa_parcial` ou `rgb_float` (p >= 0,35), ou se a escala não for nativa (`escala_desfeita` != 1). A folha inteira sai se a paleta tiver menos de `--min-cores`
cores (modelo sem textura).
Item recusado não entra no `metadata.csv`; vai para `recusados.csv` com o motivo.

Uso: python treino/pixely/sintese3d/montar.py <pasta pixelizada> <saida> --personagem nome --licenca CC0-1.0
       --autoria "..." --url https://... [--split treino] [--pixely bin/pixely] [--vista tres_quartos]
"""
import os, csv, json, hashlib, argparse, subprocess
import numpy as np
from PIL import Image

COLS = ['id', 'fonte', 'categoria', 'resolucao', 'h', 'w', 'n_cores', 'escala_original', 'grupo', 'licenca', 'autoria', 'url',
        'extra', 'modo', 'split', 'tipo', 'opaco', 'pixel_estrito', 'versao', 'id_v2', 'detalhe', 'vista', 'sintetico',
        'origem_sintetica', 'permissao']
PROIBIDOS = {'grade', 'reamostrado', 'reamostragem', 'alfa_parcial', 'rgb_float'}

def resolucao(h): return 'baixa' if h <= 32 else ('media' if h <= 64 else 'alta')      # igual a build_dataset.py
def detalhe(h, nc): return 'alto' if h >= 48 and nc >= 24 else ('medio' if h >= 32 and nc >= 16 else 'baixo')

def revisar(pixely, png, critico=None):
    """Relatório do revisor e os defeitos que recusam o sprite. Com `critico` (um `critico.Critico` aberto), usa o
    processo persistente; sem, roda `pixely revisar` (mesmo relatório)."""
    r = critico.revisar(png) if critico else json.loads(subprocess.run([pixely, 'revisar', png], capture_output=True, text=True, check=True).stdout)
    defeitos = [d['defeito'] for d in r.get('defeitos', [])]
    return r, sorted(set(defeitos) & PROIBIDOS)

def main(argv=None, critico=None):
    """CLI; `lote.py` chama em processo, com o argv de sempre e um crítico já aberto."""
    if critico is None:
        from critico import Critico
        with Critico(ap_pixely(argv)) as c: return main(argv, c)
    ap = argparse.ArgumentParser(); ap.add_argument('pix'); ap.add_argument('saida')
    ap.add_argument('--personagem', required=True); ap.add_argument('--licenca', required=True); ap.add_argument('--autoria', required=True)
    ap.add_argument('--url', required=True); ap.add_argument('--split', default='treino'); ap.add_argument('--vista', default='tres_quartos')
    ap.add_argument('--categoria', default='personagem'); ap.add_argument('--modo', default='estilizado')
    ap.add_argument('--pixely', default='bin/pixely')
    ap.add_argument('--grupo', help='grupo (personagem/corpo) do split; padrão: render3d/<personagem>')
    ap.add_argument('--fonte', default='v6_render3d')
    ap.add_argument('--versao', default='v6s')
    ap.add_argument('--variante', default='')
    ap.add_argument('--min-cores', type=int, default=12, help='folha com menos cores que isso é modelo sem textura')
    a = ap.parse_args(argv); img_dir = os.path.join(a.saida, 'images'); os.makedirs(img_dir, exist_ok=True)
    info = json.load(open(os.path.join(a.pix, 'pixelizar.json')))
    if info['cores_usadas'] < a.min_cores:                 # modelo sem textura (arquivo veio sem as imagens): sai cinza chapado
        print(json.dumps({'personagem': a.personagem, 'aceitos': 0, 'recusados': 'todos',
                          'motivo': f"sem textura: paleta de {info['cores_usadas']} cores (< {a.min_cores})"}, ensure_ascii=False))
        return {'personagem': a.personagem, 'aceitos': 0, 'recusados': 'todos', 'motivo': f"sem textura: paleta de {info['cores_usadas']} cores (< {a.min_cores})"}
    linhas, recusas, limpos = [], [], []
    for nome in sorted(os.listdir(a.pix)):
        if not nome.endswith('.png') or nome.startswith('folha') or nome.endswith('_n.png'): continue
        d, q = nome[:-4].rsplit('_', 1); q = int(q)
        im_full = np.array(Image.open(os.path.join(a.pix, nome)).convert('RGBA'))
        ys, xs = np.nonzero(im_full[..., 3]); y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        im = im_full[y0:y1, x0:x1]
        h, w = im.shape[:2]; nc = len(np.unique(im[im[..., 3] > 0][:, :3], axis=0))
        iid = 's3d_' + hashlib.sha1(f'{a.personagem}/{info["anim"]}/{d}/{q}'.encode()).hexdigest()[:12]
        caminho = os.path.join(img_dir, iid + '.png'); Image.fromarray(im).save(caminho)
        r, ruins = revisar(a.pixely, caminho, critico); limpos.append(r['limpo_antes'])
        if ruins or r.get('escala_desfeita', 1) != 1:
            recusas.append({'id': iid, 'dir': d, 'quadro': q, 'motivo': ';'.join(ruins) or f"escala {r.get('escala_desfeita')}"}); os.remove(caminho); continue
        extra_str = f'anim={info["anim"]};dir={d};quadro={q};folha=render3d/{a.personagem}/{info["anim"]}'
        if a.variante: extra_str += f';variante={a.variante}'
        nm_src = os.path.join(a.pix, f'{d}_{q:02d}_n.png')
        if os.path.exists(nm_src):
            nm_im = np.array(Image.open(nm_src).convert('RGBA'))[y0:y1, x0:x1]
            Image.fromarray(nm_im).save(os.path.join(img_dir, iid + '_n.png'))
            extra_str += f';normal={iid}_n.png'
        vista = 'frente' if d in ('frente', 's') else ('costas' if d in ('costas', 'n') else ('diagonal' if d in ('sl', 'so', 'nl', 'no') else 'lado'))
        linhas.append({'id': iid, 'fonte': a.fonte, 'categoria': a.categoria, 'resolucao': resolucao(h), 'h': h, 'w': w,
                       'n_cores': nc, 'escala_original': 1, 'grupo': a.grupo or f'render3d/{a.personagem}', 'licenca': a.licenca,
                       'autoria': a.autoria, 'url': a.url,
                       'extra': extra_str,
                       'modo': a.modo, 'split': a.split, 'tipo': 'sprite', 'opaco': 0, 'pixel_estrito': 1, 'versao': a.versao,
                       'id_v2': '', 'detalhe': detalhe(h, nc), 'vista': vista,
                       'sintetico': 1, 'origem_sintetica': 'render3d', 'permissao': 'licenca'})
    novo = not os.path.exists(os.path.join(a.saida, 'metadata.csv'))
    with open(os.path.join(a.saida, 'metadata.csv'), 'a', newline='') as fh:
        wr = csv.DictWriter(fh, COLS)
        if novo: wr.writeheader()
        wr.writerows(linhas)
    if recusas:
        novo = not os.path.exists(os.path.join(a.saida, 'recusados.csv'))
        with open(os.path.join(a.saida, 'recusados.csv'), 'a', newline='') as fh:
            wr = csv.DictWriter(fh, ['personagem', 'id', 'dir', 'quadro', 'motivo'])
            if novo: wr.writeheader()
            wr.writerows([{'personagem': a.personagem} | r for r in recusas])
    res = {'personagem': a.personagem, 'aceitos': len(linhas), 'recusados': len(recusas),
           'limpo_medio': round(float(np.mean(limpos)), 3), 'h_max': max([l['h'] for l in linhas], default=0),
           'cores_max': max([l['n_cores'] for l in linhas], default=0)}
    print(json.dumps(res, ensure_ascii=False))
    return res

def ap_pixely(argv):
    """O --pixely do argv (para abrir o crítico antes de analisar o resto)."""
    ap = argparse.ArgumentParser(add_help=False); ap.add_argument('--pixely', default='bin/pixely')
    return ap.parse_known_args(argv)[0].pixely

if __name__ == '__main__':
    main()
