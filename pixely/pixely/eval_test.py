"""Avalia um checkpoint no conjunto de TESTE (uma vez, depois de escolher a configuração pela validação).
Uso: python3 -I pixely/eval_test.py runs/w32"""
import os, sys, json
import torch
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely.train import load_meta, fixed_set, evaluate, Net, DEV

def main(run):
    res = json.load(open(os.path.join(run, 'result.json')))
    if 'test_critic' in res: print('teste já avaliado neste run; não reavalio.'); return
    net = Net(res['width']).to(DEV); net.load_state_dict(torch.load(os.path.join(run, 'best.pt'), map_location=DEV))
    te = [r for r in load_meta() if r['split'] == 'teste']
    Ec, eyc, Ek, eyk = fixed_set(te, 303)
    res['test_critic'] = evaluate(net, Ec, eyc, 'critic'); res['test_cat'] = evaluate(net, Ek, eyk, 'cat')
    res['n_teste_sprites'] = len(te)
    json.dump(res, open(os.path.join(run, 'result.json'), 'w'), indent=1)
    print(json.dumps({k: {kk: res[k][kk] for kk in ('acc', 'macro_f1', 'f1')} for k in ('test_critic', 'test_cat')}, ensure_ascii=False))

if __name__ == '__main__':
    main(sys.argv[1])
