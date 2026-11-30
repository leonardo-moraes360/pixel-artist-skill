"""Relatório dos experimentos do pixely: curvas treino×validação, varredura de capacidade, curva de aprendizado,
matrizes de confusão e diagnóstico de over/underfitting.
Uso: python3 -I pixely/report.py runs  -> runs/relatorio.png + runs/relatorio.json"""
import os, sys, json
import numpy as np
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from pixely.corrupt import DEFEITOS
from pixely.train import load_checkpoint
CATS_V01 = ['personagem', 'npc_monstro', 'prop', 'tile', 'efeito', 'ui', 'retrato', 'cenario']

def diag(train_acc, val_acc, base):
    gap = train_acc - val_acc
    if val_acc < base + 0.10 and train_acc < base + 0.15: return 'underfitting forte (perto do baseline)'
    if gap > 0.10: return f'overfitting (gap treino−val {gap:.2f})'
    if gap > 0.05: return f'overfitting leve (gap {gap:.2f})'
    if train_acc < 0.75: return f'underfitting (treino {train_acc:.2f}, gap {gap:.2f})'
    return f'ajuste adequado (gap {gap:.2f})'

def main(d):
    runs = {r: json.load(open(os.path.join(d, r, 'result.json'))) for r in sorted(os.listdir(d)) if os.path.exists(os.path.join(d, r, 'result.json'))}
    hists = {r: json.load(open(os.path.join(d, r, 'history.json'))) for r in runs}
    out = {}
    for r, res in runs.items():
        b = res['baseline_majoritaria']
        out[r] = {'width': res['width'], 'depth': res.get('depth', 3), 'critic_input': f"{res.get('critic_input', 'patch')}{res.get('critic_canvas', '') if res.get('critic_input') == 'whole' else ''}",
                  'params': res['params'], 'frac': res['frac'], 'n_treino': res['n_treino'], 'best_ep_critic': res.get('best_ep_critic', res['best_ep']), 'best_ep_cat': res.get('best_ep_cat', res['best_ep']),
                  'critic': {'train_acc': round(res['train_critic']['acc'], 3), 'val_acc': round(res['val_critic']['acc'], 3), 'val_f1': round(res['val_critic']['macro_f1'], 3),
                             'baseline': round(b['critic_acc'], 3), 'diagnostico': diag(res['train_critic']['acc'], res['val_critic']['acc'], b['critic_acc'])},
                  'cat': {'train_acc': round(res['train_cat']['acc'], 3), 'val_acc': round(res['val_cat']['acc'], 3), 'val_f1': round(res['val_cat']['macro_f1'], 3),
                          'baseline': round(b['cat_acc'], 3), 'diagnostico': diag(res['train_cat']['acc'], res['val_cat']['acc'], b['cat_acc'])}}
        if res.get('val_modo'):
            out[r]['modo'] = {'train_acc': round(res['train_modo']['acc'], 3), 'val_acc': round(res['val_modo']['acc'], 3), 'val_f1': round(res['val_modo']['macro_f1'], 3),
                              'baseline': round(b.get('modo_acc', 0), 3), 'diagnostico': diag(res['train_modo']['acc'], res['val_modo']['acc'], b.get('modo_acc', 0))}
        meta, _ = load_checkpoint(os.path.join(d, r, 'best_critic.pt'))
        defeitos = meta.get('defeitos') or DEFEITOS
        if meta.get('multirrotulo'):
            f1_por_classe = dict(zip(defeitos[1:], res['val_critic']['f1']))
            f1_por_classe['limpo'] = res['val_critic']['f1_limpo']
        else:
            f1_por_classe = dict(zip(defeitos, res['val_critic']['f1']))
        out[r]['val_f1_critic_por_classe'] = f1_por_classe
        out[r]['val_f1_cat_por_classe'] = dict(zip(res.get('categorias', CATS_V01), res['val_cat']['f1']))
        for k in ('test_critic', 'test_cat', 'test_modo'):
            if res.get(k): out[r][k] = {'acc': round(res[k]['acc'], 3), 'macro_f1': round(res[k]['macro_f1'], 3), 'f1_por_classe': res[k]['f1']}
    json.dump(out, open(os.path.join(d, 'relatorio.json'), 'w'), ensure_ascii=False, indent=1)
    fig, ax = plt.subplots(2, 3, figsize=(17, 9.5))
    for r, h in hists.items():
        ep = [x['ep'] for x in h]
        l, = ax[0, 0].plot(ep, [x['val_acc_critic'] for x in h], label=f'{r} val')
        ax[0, 0].plot(ep, [x['train_acc_critic'] for x in h], '--', color=l.get_color(), alpha=0.6)
        l, = ax[0, 1].plot(ep, [x['val_acc_cat'] for x in h], label=f'{r} val')
        ax[0, 1].plot(ep, [x['train_acc_cat'] for x in h], '--', color=l.get_color(), alpha=0.6)
    ax[0, 0].set_title('Crítico: acurácia (— val, -- treino c/ augmentation)'); ax[0, 1].set_title('Categoria: acurácia (— val, -- treino)')
    for a in ax[0, :2]: a.set_xlabel('época'); a.legend(fontsize=7); a.grid(alpha=.3)
    cap = sorted([r for r in out if out[r]['frac'] == 1.0], key=lambda r: out[r]['params'])
    for key, mk in (('critic', 'o'), ('cat', 's')):
        ax[0, 2].plot([out[r]['params'] for r in cap], [out[r][key]['train_acc'] for r in cap], mk + '--', label=f'{key} treino')
        ax[0, 2].plot([out[r]['params'] for r in cap], [out[r][key]['val_acc'] for r in cap], mk + '-', label=f'{key} val')
    ax[0, 2].set_xscale('log'); ax[0, 2].set_title('Capacidade (parâmetros)'); ax[0, 2].set_xlabel('parâmetros'); ax[0, 2].legend(fontsize=7); ax[0, 2].grid(alpha=.3)
    wref = max((out[r]['width'] for r in out if out[r]['frac'] < 1.0), default=32)
    lc = sorted([r for r in out if out[r]['width'] == wref and out[r]['critic_input'] == min((out[q]['critic_input'] for q in out if out[q]['frac'] < 1.0), default=out[r]['critic_input'])], key=lambda r: out[r]['frac'])
    for key, mk in (('critic', 'o'), ('cat', 's')):
        ax[1, 0].plot([out[r]['n_treino'] for r in lc], [out[r][key]['train_acc'] for r in lc], mk + '--', label=f'{key} treino')
        ax[1, 0].plot([out[r]['n_treino'] for r in lc], [out[r][key]['val_acc'] for r in lc], mk + '-', label=f'{key} val')
    ax[1, 0].set_title(f'Curva de aprendizado (largura {wref})'); ax[1, 0].set_xlabel('sprites de treino'); ax[1, 0].legend(fontsize=7); ax[1, 0].grid(alpha=.3)
    best = max(out, key=lambda r: out[r]['critic']['val_acc'] + out[r]['cat']['val_acc'] if out[r]['frac'] == 1.0 else -1)
    res = runs[best]
    meta_best, _ = load_checkpoint(os.path.join(d, best, 'best_critic.pt'))
    defeitos_best = meta_best.get('defeitos') or DEFEITOS
    key_c = 'test_critic' if res.get('test_critic') else 'val_critic'
    a = ax[1, 1]
    if 'cm' in res[key_c]:
        labels = defeitos_best
        cm = np.array(res[key_c]['cm'], float); cm = cm / np.maximum(cm.sum(1, keepdims=True), 1)
        a.imshow(cm, cmap='Blues', vmin=0, vmax=1)
        a.set_xticks(range(len(labels))); a.set_xticklabels(labels, rotation=45, ha='right', fontsize=7)
        a.set_yticks(range(len(labels))); a.set_yticklabels(labels, fontsize=7)
        for i in range(len(labels)):
            for j in range(len(labels)): a.text(j, i, f'{cm[i, j]:.2f}', ha='center', va='center', fontsize=6, color='white' if cm[i, j] > .5 else 'black')
        a.set_title(f'{best}: {key_c} (linhas = verdade)')
    else:
        labels = defeitos_best[1:] + ['limpo']
        vals = list(res[key_c]['f1']) + [res[key_c]['f1_limpo']]
        y = np.arange(len(labels))
        a.barh(y, vals, color='steelblue')
        a.set_yticks(y); a.set_yticklabels(labels, fontsize=7)
        a.set_xlim(0, 1); a.set_xlabel('F1')
        for yi, v in zip(y, vals): a.text(min(v + 0.02, 0.98), yi, f'{v:.2f}', va='center', fontsize=7)
        a.grid(axis='x', alpha=.3)
        a.set_title(f'{best}: {key_c} (F1 por defeito)')
    a, key, labels = ax[1, 2], 'test_cat' if res.get('test_cat') else 'val_cat', res.get('categorias', CATS_V01)
    cm = np.array(res[key]['cm'], float); cm = cm / np.maximum(cm.sum(1, keepdims=True), 1)
    a.imshow(cm, cmap='Blues', vmin=0, vmax=1)
    a.set_xticks(range(len(labels))); a.set_xticklabels(labels, rotation=45, ha='right', fontsize=7)
    a.set_yticks(range(len(labels))); a.set_yticklabels(labels, fontsize=7)
    for i in range(len(labels)):
        for j in range(len(labels)): a.text(j, i, f'{cm[i, j]:.2f}', ha='center', va='center', fontsize=6, color='white' if cm[i, j] > .5 else 'black')
    a.set_title(f'{best}: {key} (linhas = verdade)')
    plt.tight_layout(); plt.savefig(os.path.join(d, 'relatorio.png'), dpi=90)
    print(json.dumps(out, ensure_ascii=False, indent=1)); print('melhor:', best)

if __name__ == '__main__':
    main(sys.argv[1])
