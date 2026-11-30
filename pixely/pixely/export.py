"""Empacota um run do pixely para publicação (asset de Release ou artefato de CI).

Uso: python3 -I pixely/export.py runs/v02 dist --versao v0.2
Saída: dist/pixely-<versao>.zip e dist/pixely-<versao>.zip.sha256, com:
  best_critic.pt, best_cat.pt   pesos PyTorch + metadados (carregar com torch.load(weights_only=True))
  pixely_weights.json           os mesmos pesos em JSON (gerado aqui a partir dos .pt; não fica no git)
  result.json, history.json     métricas e curvas do run
  MODEL_CARD.md, LICENCAS.md    uso, limitações e licenças dos dados de treino
  pixely/                       scripts de inferência (predict.py, revisor.py, train.py, corrupt.py) e requirements.txt:
                                python3 -I pixely/predict.py sprite.png --run .   (dentro da pasta extraída)
  SHA256SUMS                    hash de cada arquivo
Antes de empacotar, carrega os checkpoints e roda uma inferência de fumaça: falha se os pesos não carregarem.
"""
import os, sys, json, hashlib, zipfile, argparse, shutil
import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely.train import load_checkpoint, build_net, to_tensor, fit_canvas, place_native, DEV
import torch

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
LICENCAS = """# Licenças do pacote pixely {versao}

- **Código** do pixely: MIT (LICENSE do repositório).
- **Pesos**: treinados no dataset `{data}` (ver `{data}/DATASHEET.md`, `{data}/ATRIBUICOES.md` e, no v3 e no v4,
  `{data}/FONTES_*.md` no repositório). Os dados de treino incluem obras CC BY-SA 3.0/4.0 e GPL 2.0+/3.0 (Battle for
  Wesnoth e add-ons, Cataclysm DDA, Universal LPC, Tuxemon, Pixel Dungeon, Mindustry, OpenGFX, Freeciv, ContentDB do
  Luanti), além de CC0, CC BY/OGA-BY e, a partir do v4, MIT, Unlicense, 0BSD, WTFPL, Apache, BSD, Zlib, ISC, LGPL, AGPL,
  EUPL e MPL. Nenhum dado NC ou ND. O pacote **não contém** imagens do dataset. Ao redistribuir os pesos, mantenha este
  arquivo e o link para as atribuições:
  https://github.com/leonardo-moraes360/pixel-artist-skill/blob/main/pixely/{data}/ATRIBUICOES.md
"""

def sha256(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''): h.update(b)
    return h.hexdigest()

def smoke(meta, sd, head):
    net = build_net(meta).to(DEV); net.load_state_dict(sd); net.eval()
    rng = np.random.default_rng(0); a = np.zeros((40, 30, 4), np.uint8)
    a[5:35, 5:25, :3] = rng.integers(0, 255, (30, 20, 3)); a[5:35, 5:25, 3] = 255
    x = place_native(a, meta.get('critic_canvas', 64)) if head == 'critic' else fit_canvas(a)
    with torch.no_grad():
        o = net(to_tensor(x)[None].to(DEV), head)
    assert torch.isfinite(o).all(), f'saída não finita na cabeça {head}'
    return net

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('run'); ap.add_argument('out'); ap.add_argument('--versao', required=True)
    a = ap.parse_args()
    name = f'pixely-{a.versao}'; stage = os.path.join(a.out, name)
    shutil.rmtree(stage, ignore_errors=True); os.makedirs(stage)
    sds = {}
    for head, f in (('critic', 'best_critic.pt'), ('cat', 'best_cat.pt')):
        meta, sd = load_checkpoint(os.path.join(a.run, f))
        if 'categorias' not in meta or 'critic_input' not in meta: sys.exit(f'{f}: checkpoint sem metadados (formato v0.1?)')
        smoke(meta, sd, head); sds[head] = (meta, sd)
        shutil.copy2(os.path.join(a.run, f), stage)
    json.dump({'arquitetura': sds['cat'][0],
               'state_dict_critic': {k: v.detach().cpu().float().numpy().round(6).tolist() for k, v in sds['critic'][1].items() if v.dtype.is_floating_point},
               'state_dict_cat': {k: v.detach().cpu().float().numpy().round(6).tolist() for k, v in sds['cat'][1].items() if v.dtype.is_floating_point}},
              open(os.path.join(stage, 'pixely_weights.json'), 'w'))
    for f in ('result.json', 'history.json'):
        if os.path.exists(os.path.join(a.run, f)): shutil.copy2(os.path.join(a.run, f), stage)
    shutil.copy2(os.path.join(HERE, 'MODEL_CARD.md'), stage)
    code = os.path.join(stage, 'pixely'); os.makedirs(code)
    for f in ('__init__.py', 'predict.py', 'train.py', 'corrupt.py', 'revisor.py'):
        shutil.copy2(os.path.join(HERE, 'pixely', f), code)
    shutil.copy2(os.path.join(HERE, 'requirements.txt'), stage)
    res = json.load(open(os.path.join(a.run, 'result.json')))
    open(os.path.join(stage, 'LICENCAS.md'), 'w').write(LICENCAS.format(versao=a.versao, data=res.get('data', '?')))
    files = sorted(os.path.relpath(os.path.join(dp, f), stage) for dp, _, fs in os.walk(stage) for f in fs)
    with open(os.path.join(stage, 'SHA256SUMS'), 'w') as fh:
        for f in files: fh.write(f'{sha256(os.path.join(stage, f))}  {f}\n')
    zp = os.path.join(a.out, name + '.zip')
    with zipfile.ZipFile(zp, 'w', zipfile.ZIP_DEFLATED) as z:
        for f in files + ['SHA256SUMS']: z.write(os.path.join(stage, f), f'{name}/{f}')
    open(zp + '.sha256', 'w').write(f'{sha256(zp)}  {name}.zip\n')
    print(json.dumps({'zip': zp, 'mb': round(os.path.getsize(zp) / 2**20, 1), 'arquivos': files + ['SHA256SUMS'],
                      'teste_critico_acc': res.get('test_critic', {}).get('acc'), 'teste_cat_acc': res.get('test_cat', {}).get('acc')}, ensure_ascii=False))

if __name__ == '__main__':
    main()
