"""Ajusta o classificador de direção ao domínio das folhas de IA com vistas rotuladas à mão.

rotulos.txt: '<n> <F|B|L|R>' (n = recorte em crops/NNNN.png; L = virado para a esquerda da imagem). Mistura os rótulos
de IA (com espelho trocando L e R) com os sprites reais do v7 e mede o acerto em validação cruzada de 5 dobras.
Uso (de treino/): python ../experiments/ia_sintetico/ajustar_classificador.py raw_ia/rotulo --base raw_ia/dir_clf.pt --saida raw_ia/dir_clf_ia.pt
"""
import argparse, sys, numpy as np, torch, torch.nn.functional as F
from pathlib import Path
from PIL import Image
sys.path.insert(0, str(Path(__file__).resolve().parent))
from classificador_direcao import Rede, encaixar, carregar, TROCA

MAPA = {'F': 0, 'B': 1, 'L': 2, 'R': 3}

def treinar(Xr, Yr, Xi, Yi, base, dev, passos=600, peso_ia=0.5):
    rede = Rede().to(dev); rede.load_state_dict(base); opt = torch.optim.AdamW(rede.parameters(), 3e-4, weight_decay=1e-4)
    for _ in range(passos):
        rede.train()
        br = np.random.randint(len(Xr), size=128); bi = np.random.randint(len(Xi), size=64)
        x = torch.cat([Xr[br], Xi[bi]]).to(dev); y = torch.cat([Yr[br], Yi[bi]]).to(dev)
        w = torch.cat([torch.ones(128), torch.full((64,), peso_ia * 128 / 64)]).to(dev)
        esp = torch.rand(len(y), device=dev) < 0.5
        x = torch.where(esp[:, None, None, None], x.flip(3), x); y = torch.where(esp, TROCA.to(dev)[y], y)
        loss = (F.cross_entropy(rede(x), y, reduction='none') * w).mean(); opt.zero_grad(); loss.backward(); opt.step()
    return rede.eval()

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('pasta'); ap.add_argument('--base', required=True); ap.add_argument('--saida', required=True)
    a = ap.parse_args(); dev = 'cuda'; p = Path(a.pasta)
    rot = [l.split() for l in open(p / 'rotulos.txt') if l.strip()]
    Xi = torch.stack([encaixar(np.array(Image.open(p / f'crops/{int(n):04d}.png').convert('RGBA'))) for n, _ in rot]); Yi = torch.tensor([MAPA[c] for _, c in rot])
    Xr, Yr, S = carregar('../datasets/v7/metadata.csv', '../datasets/v7/images'); tr = np.nonzero(S == 'treino')[0]; Xr, Yr = Xr[tr], Yr[tr]
    base = torch.load(a.base, map_location='cpu')['state_dict']
    r0 = Rede().to(dev); r0.load_state_dict(base); r0.eval()
    with torch.no_grad(): print('antes (base):', (r0(Xi.to(dev)).argmax(1).cpu() == Yi).float().mean().item())
    dob = np.arange(len(Yi)) % 5; np.random.default_rng(0).shuffle(dob); certos = []
    for k in range(5):
        te, trn = np.nonzero(dob == k)[0], np.nonzero(dob != k)[0]
        r = treinar(Xr, Yr, Xi[trn], Yi[trn], base, dev)
        with torch.no_grad(): certos += (r(Xi[te].to(dev)).argmax(1).cpu() == Yi[te]).tolist()
    print('depois (validação cruzada):', np.mean(certos))
    r = treinar(Xr, Yr, Xi, Yi, base, dev); torch.save({'state_dict': r.state_dict(), 'acc_cv_ia': float(np.mean(certos))}, a.saida)

if __name__ == '__main__':
    main()
