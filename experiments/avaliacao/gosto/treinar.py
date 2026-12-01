"""gosto aprendido — classificador de preferência leve sobre features do pixely.

Treina regressão logística (numpy) sobre embeddings do crítico/categoria e probabilidades de defeito,
com os votos do dono (lotes cavaleiro + lote de referências). Avaliação leave-one-group-out (4 dobras),
teste de permutação (rótulos embaralhados dentro de cada lote) e linhas de base por probabilidade de defeito.

Uso (da raiz do repositório):
  pixely/.venv/bin/python -I experiments/avaliacao/gosto/treinar.py --run treino/runs/v03 --saida experiments/avaliacao/gosto/resultado_v03.json [--perm 500]
"""
import os, sys, json, argparse
import numpy as np
from PIL import Image
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(ROOT, 'pixely'))
from pixely.predict import load_run, windows, score, native_scale
from pixely.train import to_tensor, fit_canvas, DEV
from pixely import corrupt as C

VOTOS = {
    'cavaleiro': {1, 6, 8, 9, 10},
    'cavaleiro_criativo': {1, 3, 4, 5, 9},
    'cavaleiro_v05': {1, 3, 5, 6},
}
CS = [0.01, 0.1, 1.0]


SSL = None      # --ssl runs/.../best.pt: embedding de estilo auto-supervisionado (pixely/ssl.py) no lugar das features do crítico
BANCO = False   # --banco: usa os votos de 4 níveis do voto cego (nota >= 2 = positivo), grupo = lote


def load_items():
    if BANCO:
        sys.path.insert(0, HERE); import banco as B
        con = B.conectar(); pasta = B._dados() / 'imagens'
        rows = con.execute("select i.asset, i.lote, v.nota from itens i join votos v on v.item_id = i.id and v.votante = 'dono'").fetchall()
        return [{'path': str(pasta / r['asset']), 'group': r['lote'], 'pos': r['nota'] >= 2} for r in rows]
    items = []
    for lote, idxs in VOTOS.items():
        for i in range(1, 11):
            items.append({'path': os.path.join(ROOT, 'experiments', lote, f'g{i:02d}', 'cena.png'),
                          'group': lote, 'pos': i in idxs})
    votos_path = os.path.join(ROOT, 'experiments', 'lote_referencias', 'votos.json')
    if os.path.exists(votos_path):
        d = json.load(open(votos_path))
        for v in d.get('votos', []):
            ref = v['ref']
            items.append({'path': os.path.join(ROOT, 'geracoes', 'lote_refs', ref, f'{ref}.png'),
                          'group': 'lote_refs', 'pos': v.get('voto') != 'nao_escolhido'})
    return items


def preprocess(a, mc):
    """Pré-processamento idêntico ao de score() em predict.py."""
    a = a.copy()
    if 'alfa_parcial' in (mc.get('defeitos') or []):
        a[a[..., 3] == 0] = 0
    else:
        a[a[..., 3] < 128] = 0
        a[..., 3] = np.where(a[..., 3] >= 128, 255, 0)
    ys, xs = np.nonzero(a[..., 3])
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    k = native_scale(a)
    if k > 1:
        a = a[::k, ::k]
    return a


def extract(run):
    models = load_run(run)
    mc, nc, mk, nk = models
    defeitos = list(mc.get('defeitos') or C.DEFEITOS)
    X_list, y_list, g_list, p_list, ids = [], [], [], [], []
    faltando = 0
    for it in load_items():
        if not os.path.exists(it['path']):
            faltando += 1
            continue
        raw = np.array(Image.open(it['path']).convert('RGBA'))
        a = preprocess(raw, mc)
        ps = windows(a, mc)
        embs = []
        with torch.no_grad():
            for i in range(0, len(ps), 512):
                x = torch.stack([to_tensor(p) for p in ps[i:i + 512]]).to(DEV)
                embs.append(nc.features(x).cpu())
            emb_c = torch.cat(embs).mean(0).numpy()
            emb_k = nk.features(to_tensor(fit_canvas(a))[None].to(DEV)).cpu().numpy()[0]
        out = score(models, raw)
        probs = np.array([out['defeitos'][d] for d in defeitos], dtype=np.float32)
        if SSL is not None: X_list.append(np.concatenate([SSL(raw), probs]))     # v0.5: embedding de estilo + probabilidades
        else: X_list.append(np.concatenate([emb_c, emb_k, probs]))
        y_list.append(1 if it['pos'] else 0)
        g_list.append(it['group'])
        p_list.append(probs)
        ids.append(os.path.relpath(it['path'], ROOT))
    return (np.array(X_list, dtype=np.float32), np.array(y_list, dtype=np.int64),
            np.array(g_list), np.array(p_list, dtype=np.float32), np.array(ids),
            faltando, np.array(defeitos))


def auc(y, s):
    """AUC = P(pos > neg) + 0,5 P(empate)."""
    pos = s[y == 1]; neg = s[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float('nan')
    gt = (pos[:, None] > neg[None, :]).mean()
    eq = (pos[:, None] == neg[None, :]).mean()
    return float(gt + 0.5 * eq)


def fit_logreg(X, y, C, iters=200):
    """Regressão logística L2 (Newton). C = inverso da força de regularização (sklearn-like)."""
    n, d = X.shape
    lam = 1.0 / C
    Xa = np.column_stack([X, np.ones(n)])
    w = np.zeros(d + 1)
    for _ in range(iters):
        z = Xa @ w
        p = 1.0 / (1.0 + np.exp(-z))
        p = np.clip(p, 1e-9, 1 - 1e-9)
        r = p - y
        g = Xa.T @ r / n
        g[:d] += lam * w[:d]
        W = p * (1 - p)
        H = (Xa.T @ (Xa * W[:, None])) / n
        H[:d, :d] += lam * np.eye(d)
        H += 1e-8 * np.eye(d + 1)
        try:
            delta = np.linalg.solve(H, -g)
        except np.linalg.LinAlgError:
            delta = np.linalg.lstsq(H, -g, rcond=None)[0]
        w += delta
        if np.max(np.abs(delta)) < 1e-10:
            break
    return w


def predict_logreg(w, X):
    Xa = np.column_stack([X, np.ones(X.shape[0])])
    z = Xa @ w
    return 1.0 / (1.0 + np.exp(-z))


def fit_predict_auc(Xtr, ytr, Xte, yte, C, pca_k):
    mu = Xtr.mean(0)
    sd = Xtr.std(0); sd[sd < 1e-8] = 1.0
    Xtr_s = (Xtr - mu) / sd
    Xte_s = (Xte - mu) / sd
    if pca_k > 0:
        k = min(pca_k, Xtr_s.shape[0], Xtr_s.shape[1])
        if k >= 1:
            Xc = Xtr_s - Xtr_s.mean(0)
            U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
            V = Vt[:k]
            Xtr_p = Xc @ V.T
            Xte_p = (Xte_s - Xtr_s.mean(0)) @ V.T
        else:
            Xtr_p, Xte_p = Xtr_s, Xte_s
    else:
        Xtr_p, Xte_p = Xtr_s, Xte_s
    w = fit_logreg(Xtr_p, ytr, C)
    p = predict_logreg(w, Xte_p)
    return auc(yte, p)


def run_fold(X, y, groups, held_out, pca_k, Cs):
    tr = groups != held_out; te = groups == held_out
    Xtr, ytr, gtr = X[tr], y[tr], groups[tr]
    Xte, yte = X[te], y[te]
    best_C, best_auc = Cs[0], -np.inf
    for C in Cs:
        aucs = []
        for sub in np.unique(gtr):
            m_tr = gtr != sub; m_te = gtr == sub
            if m_te.sum() == 0 or m_tr.sum() == 0:
                continue
            a = fit_predict_auc(Xtr[m_tr], ytr[m_tr], Xtr[m_te], ytr[m_te], C, pca_k)
            if not np.isnan(a):
                aucs.append(a)
        if aucs:
            m = np.mean(aucs)
            if m > best_auc:
                best_auc, best_C = m, C
    auc_te = fit_predict_auc(Xtr, ytr, Xte, yte, best_C, pca_k)
    return auc_te, best_C


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--run', required=True)
    ap.add_argument('--saida', required=True)
    ap.add_argument('--perm', type=int, default=500)
    ap.add_argument('--pca', type=int, default=16)
    ap.add_argument('--dino', action='store_true', help='usa o embedding do DINOv2-small (dino.py)')
    ap.add_argument('--ssl', default='', help='checkpoint do pixely/ssl.py: usa o embedding de estilo')
    ap.add_argument('--banco', action='store_true', help='treina com os votos de 4 níveis do voto cego (dados/votos.db)')
    a = ap.parse_args()

    global BANCO, SSL; BANCO = a.banco
    if a.ssl:
        from pixely.ssl import carregar_embedding; SSL = carregar_embedding(a.ssl)
    if a.dino:   # v0.5: embedding do DINOv2-small (experiments/avaliacao/gosto/dino.py) no lugar das features do crítico
        sys.path.insert(0, HERE); import dino; SSL = dino.carregar()
    run_name = os.path.basename(os.path.normpath(a.run)) + ('_banco' if a.banco else '') + ('_ssl' if a.ssl else '') + ('_dino' if a.dino else '')
    cache = os.path.join(HERE, f'features_{run_name}.npz')
    if os.path.exists(cache):
        d = np.load(cache)
        X, y, groups, probs, ids = d['X'], d['y'], d['groups'], d['probs'], d['ids']
        faltando = int(d['faltando']); defeitos = d['defeitos']
    else:
        X, y, groups, probs, ids, faltando, defeitos = extract(a.run)
        np.savez(cache, X=X, y=y, groups=groups, probs=probs, ids=ids,
                 faltando=faltando, defeitos=defeitos)

    groups_unique = sorted(set(groups))
    obs = {}; C_escolhido = {}
    for g in groups_unique:
        auc_g, C_g = run_fold(X, y, groups, g, a.pca, CS)
        obs[g] = auc_g; C_escolhido[g] = C_g
    obs_mean = float(np.nanmean(list(obs.values())))

    rng = np.random.default_rng(0)
    perm_means = []
    for _ in range(a.perm):
        y_perm = y.copy()
        for g in groups_unique:
            m = groups == g
            y_perm[m] = rng.permutation(y[m])
        aucs = []
        for g in groups_unique:
            a_g, _ = run_fold(X, y_perm, groups, g, a.pca, CS)
            aucs.append(a_g)
        perm_means.append(np.nanmean(aucs))
    p_perm = float(np.mean([m >= obs_mean for m in perm_means]))

    baseline = {}
    for j, dname in enumerate(defeitos):
        aucs, aucs_neg = [], []
        for g in groups_unique:
            m = groups == g
            aucs.append(auc(y[m], probs[m, j]))
            aucs_neg.append(auc(y[m], 1.0 - probs[m, j]))
        baseline[dname] = float(np.nanmean(aucs))
        baseline[dname + '_neg'] = float(np.nanmean(aucs_neg))

    # modelo final (todos os votos; C mais escolhido nas dobras), para votar_classificador.py --modelo
    import collections
    C_final = collections.Counter(C_escolhido.values()).most_common(1)[0][0]
    mu = X.mean(0); sd = X.std(0); sd[sd < 1e-8] = 1.0; Xs = (X - mu) / sd
    centro = Xs.mean(0); V = np.zeros((0, X.shape[1]))
    if a.pca > 0:
        V = np.linalg.svd(Xs - centro, full_matrices=False)[2][:min(a.pca, *Xs.shape)]
        Xp = (Xs - centro) @ V.T
    else: Xp = Xs
    w = fit_logreg(Xp, y, C_final)
    np.savez(os.path.join(HERE, f'modelo_{run_name}.npz'), mu=mu, sd=sd, centro=centro, V=V, w=w, C=C_final, pca=a.pca)

    res = {'run': a.run, 'n': int(len(y)), 'n_pos': int(y.sum()), 'faltando': int(faltando),
           'auc_por_lote': {g: (None if np.isnan(v) else float(v)) for g, v in obs.items()},
           'auc_media': obs_mean, 'p_permutacao': p_perm,
           'C_escolhido_por_dobra': C_escolhido, 'linha_de_base': baseline}
    with open(a.saida, 'w') as f:
        json.dump(res, f, indent=1, ensure_ascii=False)

    print(f'AUC média: {obs_mean:.3f} | p_permutacao: {p_perm:.3f} | n={len(y)} (pos={int(y.sum())}, faltando={faltando})')
    for g in sorted(obs):
        print(f'  {g}: {obs[g]:.3f}')
    best = max(baseline.items(), key=lambda kv: kv[1])
    print(f'Melhor linha de base: {best[0]} ({best[1]:.3f})')


if __name__ == '__main__':
    main()
