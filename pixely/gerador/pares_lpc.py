"""Gerador condicionado do pixely: pares de treino a partir do Universal LPC (licenças por camada em CREDITS.csv).

Monta personagens LPC compostos (corpo + cabeça humana ou animal + pés + pernas + torso, recoloridos), como
`fontes_v3.lpc_anim`, mas guarda a FOLHA INTEIRA de cada um: 4 direções (linhas: costas, esquerda, frente, direita) × N
quadros de uma animação (golpe 6, magia 7, estocada 8). Dessas folhas saem os pares do treino, sorteados na hora:
  - troca de direção: (direção a, quadro i) -> (direção b, quadro i);
  - próximo quadro: (direção a, quadro i) -> (direção a, quadro i+1).
Split por PERSONAGEM (90/5/5). Grava `<saida>/lpc_pares.npz` com `folhas` [N, 4, F, 64, 64, 4] (F = 8, quadros ausentes
zerados), `nq` (quadros válidos), `split`, `anim`, `animal` e um `creditos.json` com autoria e licença de cada personagem.

Uso (de pixely/): python3 -I gerador/pares_lpc.py raw_v3 runs_gerador/dados --n 2400 [--semente 0]
"""
import os, sys, csv, json, argparse, random
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))

DIRS = ['costas', 'esquerda', 'frente', 'direita']
ANIMS = {'slash': 6, 'spellcast': 7, 'thrust': 8}
F = 8

def personagem(base, rng, animal, credits):
    from build_dataset import recolor, LPC_ANIMAL_HEADS
    anim = rng.choice(sorted(ANIMS)); bt = rng.choice(['male', 'female'])
    if animal:
        hd = os.path.join(base, 'head', 'heads', rng.choice(LPC_ANIMAL_HEADS))
        head = next((p for p in (os.path.join(hd, bt, anim + '.png'), os.path.join(hd, 'adult', anim + '.png'), os.path.join(hd, anim + '.png')) if os.path.exists(p)), None)
    else:
        head = os.path.join(base, 'head', 'heads', 'human', bt, anim + '.png')
    body = os.path.join(base, 'body', 'bodies', bt, anim + '.png')
    if not head or not os.path.exists(head) or not os.path.exists(body): return None
    layers = [body, head]
    for sub in ('feet', 'legs', 'torso'):
        opts = sorted(os.path.join(dp, anim + '.png') for dp, _, fn in os.walk(os.path.join(base, sub)) if anim + '.png' in fn and bt in dp.split(os.sep))
        if sub == 'torso':
            full = [o for o in opts if any(k in o.split(os.sep) for k in ('clothes', 'jacket', 'armour', 'robes', 'chainmail', 'vest', 'shirts'))]
            opts = full or opts
        if opts: layers.append(rng.choice(opts))
    sheet = None
    for l in layers:
        im = Image.open(l).convert('RGBA'); kind = os.path.relpath(l, base).split(os.sep)[0]
        if kind in ('feet', 'legs', 'torso'): im = recolor(im, kind, rng)
        if sheet is None: sheet = Image.new('RGBA', im.size, (0, 0, 0, 0))
        if im.size == sheet.size: sheet.alpha_composite(im)
    a = np.array(sheet); nf = ANIMS[anim]
    if a.shape[0] < 4 * 64 or a.shape[1] < nf * 64: return None
    fol = np.zeros((4, F, 64, 64, 4), np.uint8)
    for d in range(4):
        for q in range(nf): fol[d, q] = a[d * 64:(d + 1) * 64, q * 64:(q + 1) * 64]
    fol[fol[..., 3] < 128] = 0; fol[..., 3] = np.where(fol[..., 3] >= 128, 255, 0)   # alfa binário
    if (fol[..., 3] > 0).sum((2, 3))[:, :nf].min() < 40: return None
    auth, lic = set(), set()
    for l in layers:
        k = os.path.relpath(l, base)
        if k in credits:
            auth.update(x.strip() for x in credits[k][0].split(',')); lic.update(x.strip() for x in credits[k][1].split(','))
    return fol, nf, anim, {'camadas': [os.path.relpath(l, base) for l in layers], 'autoria': sorted(auth), 'licencas': sorted(lic)}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('raw_v3'); ap.add_argument('saida')
    ap.add_argument('--n', type=int, default=2400); ap.add_argument('--semente', type=int, default=0)
    a = ap.parse_args()
    base = os.path.join(a.raw_v3, 'lpc', 'spritesheets'); credits = {}
    with open(os.path.join(a.raw_v3, 'lpc', 'CREDITS.csv'), newline='') as fh:
        for row in csv.DictReader(fh): credits[row['filename'].strip()] = (row['authors'].strip(), row['licenses'].strip())
    rng = random.Random(a.semente); fols, nqs, anims, animais, cred = [], [], [], [], []
    tent = 0
    while len(fols) < a.n and tent < a.n * 3:
        tent += 1; animal = rng.random() < 0.5
        r = personagem(base, rng, animal, credits)
        if r is None: continue
        fol, nf, anim, c = r; fols.append(fol); nqs.append(nf); anims.append(anim); animais.append(animal); cred.append(c)
    n = len(fols); idx = list(range(n)); random.Random(a.semente + 1).shuffle(idx)
    split = np.zeros(n, np.int8)                     # 0 treino, 1 validação, 2 teste
    for k, i in enumerate(idx): split[i] = 0 if k < 0.9 * n else (1 if k < 0.95 * n else 2)
    os.makedirs(a.saida, exist_ok=True)
    np.savez_compressed(os.path.join(a.saida, 'lpc_pares.npz'), folhas=np.stack(fols), nq=np.array(nqs, np.int8), split=split,
                        anim=np.array(anims), animal=np.array(animais))
    json.dump({'fonte': 'Universal LPC Spritesheet Character Generator @ 86a3719e', 'personagens': cred}, open(os.path.join(a.saida, 'creditos.json'), 'w'), ensure_ascii=False)
    print(json.dumps({'personagens': n, 'treino': int((split == 0).sum()), 'validacao': int((split == 1).sum()), 'teste': int((split == 2).sum()),
                      'quadros': int(np.sum(nqs)) * 4}))

if __name__ == '__main__':
    main()
