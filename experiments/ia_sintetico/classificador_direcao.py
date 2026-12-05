"""Classificador de direção (frente, costas, esquerda, direita) treinado nos sprites reais do dataset v7.

Serve para rotular as vistas recortadas das folhas de IA (a difusão não respeita a ordem pedida no prompt).
Entrada: sprite RGBA encaixado em 64×64 (reduzido por nearest se passar disso), fundo transparente.
Aumento: espelho horizontal trocando esquerda <-> direita.

Uso (de treino/): python ../experiments/ia_sintetico/classificador_direcao.py --saida raw_ia/dir_clf.pt
"""
import argparse, csv, json
import numpy as np, torch, torch.nn as nn, torch.nn.functional as F
from PIL import Image

DIRS = ['frente', 'costas', 'esquerda', 'direita']
TROCA = torch.tensor([0, 1, 3, 2])


def encaixar(a, lado=64):
    """RGBA uint8 (H, W, 4) -> float (4, 64, 64): reduz por passo inteiro (nearest) até caber e centraliza embaixo."""
    H, W = a.shape[:2]; k = max(1, int(np.ceil(max(H, W) / lado)))
    a = a[::k, ::k]; H, W = a.shape[:2]
    out = np.zeros((lado, lado, 4), np.float32)
    y0, x0 = lado - H, (lado - W) // 2
    out[y0:y0 + H, x0:x0 + W] = a / 255.0
    out[..., :3] *= out[..., 3:]
    return torch.from_numpy(out).permute(2, 0, 1)


class Rede(nn.Module):
    def __init__(self):
        super().__init__()
        c = [4, 32, 64, 128, 128]
        self.conv = nn.Sequential(*[m for i in range(4) for m in (nn.Conv2d(c[i], c[i + 1], 3, padding=1), nn.BatchNorm2d(c[i + 1]), nn.ReLU(), nn.MaxPool2d(2))])
        self.fc = nn.Linear(128 * 4 * 4, 4)
    def forward(self, x): return self.fc(self.conv(x).flatten(1))


def carregar(meta, img):
    X, Y, S = [], [], []
    for r in csv.DictReader(open(meta)):
        e = r['extra']
        if 'dir=' not in e or int(r['h']) < 32: continue
        d = dict(x.split('=', 1) for x in e.split(';') if '=' in x).get('dir')
        if d not in DIRS: continue
        X.append(encaixar(np.array(Image.open(f"{img}/{r['id']}.png").convert('RGBA')))); Y.append(DIRS.index(d)); S.append(r['split'])
    return torch.stack(X), torch.tensor(Y), np.array(S)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--saida', required=True); ap.add_argument('--epocas', type=int, default=8)
    ap.add_argument('--dados', default='../datasets/v7'); a = ap.parse_args()
    X, Y, S = carregar(f'{a.dados}/metadata.csv', f'{a.dados}/images'); dev = 'cuda'
    tr, va = np.nonzero(S == 'treino')[0], np.nonzero(S == 'validacao')[0]
    rede = Rede().to(dev); opt = torch.optim.AdamW(rede.parameters(), 1e-3, weight_decay=1e-4)
    for ep in range(a.epocas):
        rede.train(); p = np.random.permutation(tr)
        for i in range(0, len(p), 256):
            b = p[i:i + 256]; x, y = X[b].to(dev), Y[b].to(dev)
            esp = torch.rand(len(b), device=dev) < 0.5
            x = torch.where(esp[:, None, None, None], x.flip(3), x); y = torch.where(esp, TROCA.to(dev)[y], y)
            loss = F.cross_entropy(rede(x), y); opt.zero_grad(); loss.backward(); opt.step()
        rede.eval()
        with torch.no_grad(): pr = torch.cat([rede(X[va[i:i + 1024]].to(dev)).argmax(1).cpu() for i in range(0, len(va), 1024)])
        acc = (pr == Y[va]).float().mean().item()
        print(json.dumps({'epoca': ep, 'acc_val': round(acc, 4)}), flush=True)
    torch.save({'state_dict': rede.state_dict(), 'acc_val': acc, 'dirs': DIRS}, a.saida)


if __name__ == '__main__':
    main()
