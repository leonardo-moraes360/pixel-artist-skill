"""Avalia um run no conjunto de TESTE (uma vez, depois de escolher a configuração pela validação).
Uso: python -m pixely.critico.eval_test runs/<nome> [--data data_v2]
     python -m pixely.critico.eval_test runs/w32 --data data_v2 --v01   # v0.1 no teste do v2 (só as 8 categorias antigas)
     python -m pixely.critico.eval_test runs/v02 --data data_v3 --saida runs/v03/v02_no_teste_v3.json   # outro run no teste do v3
Grava também as métricas do crítico separadas em transparente x opaco (test_critic_por_opacidade).
"""
import os, sys, json, argparse
import torch
from pixely.critico import train as T

def main():
    ap = argparse.ArgumentParser(); ap.add_argument('run'); ap.add_argument('--data')
    ap.add_argument('--v01', action='store_true', help='checkpoint v0.1 (best.pt); grava em result_teste_v2.json')
    ap.add_argument('--saida', help='grava num arquivo à parte (não mexe no result.json do run): avaliar um run antigo noutro dataset')
    a = ap.parse_args()
    if a.v01:
        meta, sd = T.load_checkpoint(os.path.join(a.run, 'best.pt')); mc = mk = meta; sdc = sdk = sd
        out_path = os.path.join(a.run, 'result_teste_' + os.path.basename(os.path.normpath(a.data)) + '.json'); res = {}
    elif a.saida:
        out_path = a.saida; res = {'run': a.run}
        mc, sdc = T.load_checkpoint(os.path.join(a.run, 'best_critic.pt')); mk, sdk = T.load_checkpoint(os.path.join(a.run, 'best_cat.pt'))
    else:
        out_path = os.path.join(a.run, 'result.json'); res = json.load(open(out_path))
        if 'test_critic' in res: print('teste já avaliado neste run; não reavalio.'); return
        mc, sdc = T.load_checkpoint(os.path.join(a.run, 'best_critic.pt')); mk, sdk = T.load_checkpoint(os.path.join(a.run, 'best_cat.pt'))
    data = a.data or os.path.join(T.ROOT, res.get('data', 'data'))
    if res.get('data') and a.data and os.path.normpath(a.data) != os.path.normpath(os.path.join(T.ROOT, res['data'])) and not a.saida and not a.v01:
        raise SystemExit('dataset diferente do treino: use --saida para não sobrescrever o result.json')
    T.CFG.update({'critic_input': mc.get('critic_input', 'patch'), 'critic_canvas': mc.get('critic_canvas', 64),
                  'multi': bool(mc.get('multirrotulo')), 'mapa': bool(mc.get('mapa'))})
    if mc.get('defeitos'): T.set_defeitos(mc['defeitos'])
    rows = T.load_meta(data); T.labels_from(rows, mk.get('merge_cats') or ''); T.set_labels(mk['categorias'])
    if mk.get('modos'): T.set_modos(mk['modos'])
    te = [r for r in rows if r['split'] == 'teste' and r['categoria'] in mk['categorias']]
    nc = T.build_net(mc).to(T.DEV); nc.load_state_dict(sdc); nk = T.build_net(mk).to(T.DEV); nk.load_state_dict(sdk)
    Ec, eyc, Ek, eyk, eym = T.fixed_set(te, 303)
    ecc = T.LAST_COND[303]
    res['test_critic'] = T.evaluate(nc, Ec, eyc, 'critic', cond=ecc); res['test_cat'] = T.evaluate(nk, Ek, eyk, 'cat')
    res['test_critic_por_opacidade'] = T.evaluate_por_opacidade(nc, Ec, eyc, T.LAST_OPAQUE[303], ecc)
    if mk.get('modos'): res['test_modo'] = T.evaluate(nk, Ek, eym, 'modo')
    res['n_teste_sprites'] = len(te)
    json.dump(res, open(out_path, 'w'), indent=1)
    print(json.dumps({k: {kk: res[k][kk] for kk in ('acc', 'macro_f1', 'f1')} for k in ('test_critic', 'test_cat', 'test_modo') if res.get(k)}, ensure_ascii=False))
    print(json.dumps({k: {kk: v[kk] for kk in ('acc', 'macro_f1', 'f1', 'n')} for k, v in res['test_critic_por_opacidade'].items()}, ensure_ascii=False))

if __name__ == '__main__':
    main()
