"""Avalia um run no conjunto de TESTE (uma vez, depois de escolher a configuração pela validação).
Uso: python3 -I pixely/eval_test.py runs/<nome> [--data data_v2]
     python3 -I pixely/eval_test.py runs/w32 --data data_v2 --v01   # v0.1 no teste do v2 (só as 8 categorias antigas)
"""
import os, sys, json, argparse
import torch
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely import train as T

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('run'); ap.add_argument('--data')
    ap.add_argument('--v01', action='store_true', help='checkpoint v0.1 (best.pt); grava em result_teste_v2.json')
    a = ap.parse_args()
    if a.v01:
        meta, sd = T.load_checkpoint(os.path.join(a.run, 'best.pt')); mc = mk = meta; sdc = sdk = sd
        out_path = os.path.join(a.run, 'result_teste_' + os.path.basename(os.path.normpath(a.data)) + '.json'); res = {}
    else:
        out_path = os.path.join(a.run, 'result.json'); res = json.load(open(out_path))
        if 'test_critic' in res: print('teste já avaliado neste run; não reavalio.'); return
        mc, sdc = T.load_checkpoint(os.path.join(a.run, 'best_critic.pt')); mk, sdk = T.load_checkpoint(os.path.join(a.run, 'best_cat.pt'))
    data = a.data or os.path.join(T.ROOT, res.get('data', 'data'))
    T.CFG.update({'critic_input': mc.get('critic_input', 'patch'), 'critic_canvas': mc.get('critic_canvas', 64)})
    rows = T.load_meta(data); T.labels_from(rows, mk.get('merge_cats') or ''); T.set_labels(mk['categorias'])
    te = [r for r in rows if r['split'] == 'teste' and r['categoria'] in mk['categorias']]
    nc = T.build_net(mc).to(T.DEV); nc.load_state_dict(sdc); nk = T.build_net(mk).to(T.DEV); nk.load_state_dict(sdk)
    Ec, eyc, Ek, eyk, eym = T.fixed_set(te, 303)
    res['test_critic'] = T.evaluate(nc, Ec, eyc, 'critic'); res['test_cat'] = T.evaluate(nk, Ek, eyk, 'cat')
    if mk.get('modos'): res['test_modo'] = T.evaluate(nk, Ek, eym, 'modo')
    res['n_teste_sprites'] = len(te)
    json.dump(res, open(out_path, 'w'), indent=1)
    print(json.dumps({k: {kk: res[k][kk] for kk in ('acc', 'macro_f1', 'f1')} for k in ('test_critic', 'test_cat', 'test_modo') if res.get(k)}, ensure_ascii=False))

if __name__ == '__main__':
    main()
