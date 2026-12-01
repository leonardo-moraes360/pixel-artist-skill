"""Loop adversarial (tipo GAN, sem gradiente): gerador paramétrico × discriminador independente.

Uso: python3 -I gan_loop.py <params_iniciais.json> <saida_dir> [rodadas] [candidatos]

Cada rodada:
 1. D é treinado em patches reais (blocos de treino da referência) contra o pool de falsos
    (todas as gerações anteriores + vencedores das rodadas anteriores). Pesos -> <saida>/disc_rN.json
 2. G muta os parâmetros atuais (ganho, mistura, ruído e luz por material, passadas de limpeza)
    e avalia cada candidato:  score = média logit P(real) nos blocos de treino  - λ * erro estrutural
    (o erro estrutural = média por região contra a referência; impede "enganar" D destruindo a forma).
 3. O melhor candidato entra no pool de falsos.
 4. Teste de aprovação: acurácia de D em blocos de HOLDOUT (ref × candidato) ≤ ALVO -> passou.
"""
import sys, json, os, copy, subprocess
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..')
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(ROOT, 'scripts'))
import disc
import fox

ALVO = 0.60
LAMBDA = 0.08
MATS = ['fur', 'cream', 'green', 'teal', 'leath', 'red']
rng = np.random.default_rng(42)

def render_to(v, path):
    s = fox.render(v); fox.to_canvas(s).save(path)

def region_err(path):
    out = subprocess.run([sys.executable, '-I', os.path.join(ROOT, 'scripts', 'score.py'), os.path.join(ROOT, 'ref', 'ref.png'), path, '/tmp/_cmp.png'],
                         capture_output=True, text=True).stdout
    return json.loads(out)

def mutate(v, scale):
    c = copy.deepcopy(v)
    for key, lo, hi in (('gain', 0.5, 1.8), ('blend', 0.0, 1.0), ('noise', 0.0, 0.9)):
        d = c.setdefault(key, {})
        for m in MATS:
            if rng.random() < 0.5:
                base = d.get(m, {'gain': 1.0, 'blend': fox.BLEND_DEFAULT.get(fox.LEARNED_MAP[m][0], 1.0), 'noise': 0.0}[key])
                d[m] = float(np.clip(base + rng.normal(0, scale * (hi - lo) * 0.25), lo, hi))
    lb = c.get('light_bias', [0.0, 0.0])
    if rng.random() < 0.4: c['light_bias'] = [float(np.clip(lb[0] + rng.normal(0, 0.1 * scale), -0.6, 0.6)), float(np.clip(lb[1] + rng.normal(0, 0.1 * scale), -0.6, 0.6))]
    if rng.random() < 0.3: c['clean'] = int(rng.integers(0, 3))
    if rng.random() < 0.3: c['orphan_fix'] = bool(rng.random() < 0.5)
    if rng.random() < 0.2: c['noise_kind'] = 'bayer' if rng.random() < 0.3 else 'hash'
    return c

def main():
    pin, outdir = sys.argv[1], sys.argv[2]
    rounds = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    ncand = int(sys.argv[4]) if len(sys.argv) > 4 else 10
    os.makedirs(outdir, exist_ok=True)
    anc = json.load(open(os.path.join(HERE, 'anchors_raposa.json')))
    Xr, Br = disc.image_patches(os.path.join(ROOT, 'ref', 'ref.png'), anc)
    pool = [os.path.join(ROOT, 'out', f'fox_v{i}.png') for i in range(1, 11)] + [os.path.join(ROOT, 'out', 'fox_v11a.png')]
    pool += [p for p in sys.argv[5:] if os.path.exists(p)]   # falsos extras (ex.: exploits de rodadas anteriores)
    PF = [disc.image_patches(p, anc) for p in pool]
    v = json.load(open(pin))
    best_path = os.path.join(outdir, 'g_r0.png'); render_to(v, best_path)
    log = []
    best_hold = (-1.0, 0)
    for r in range(1, rounds + 1):
        Xf = np.vstack([x for x, _ in PF]); Bf = np.concatenate([b for _, b in PF])
        D = disc.train(Xr[Br == 0], Xf[Bf == 0])
        json.dump(D, open(os.path.join(outdir, f'disc_r{r}.json'), 'w'))
        Xg, Bg = disc.image_patches(best_path, anc)
        acc_cur = disc.accuracy(D, Xr[Br == 1], Xg[Bg == 1])
        def score(path):
            X, B = disc.image_patches(path, anc)
            p = np.clip(disc.prob_real(D, X[B == 0]), 1e-4, 1 - 1e-4)
            logit = float(np.log(p / (1 - p)).mean())
            reg = region_err(path)['regioes_media']
            return logit - LAMBDA * reg, logit, reg
        s_best = score(best_path); v_best = v; cand_best = None
        scale = max(0.3, 1.0 - 0.1 * r)
        for k in range(ncand):
            c = mutate(v, scale)
            p = os.path.join(outdir, f'cand_r{r}_{k}.png'); render_to(c, p)
            sc = score(p)
            if sc[0] > s_best[0]: s_best, v_best, cand_best = sc, c, p
        if cand_best:
            v = v_best; best_path = os.path.join(outdir, f'g_r{r}.png'); os.replace(cand_best, best_path)
        for f in os.listdir(outdir):
            if f.startswith(f'cand_r{r}_'): os.remove(os.path.join(outdir, f))
        Xg, Bg = disc.image_patches(best_path, anc)
        acc_new = disc.accuracy(D, Xr[Br == 1], Xg[Bg == 1])
        preal = float(disc.prob_real(D, Xg[Bg == 1]).mean())
        PF.append((Xg, Bg))
        entry = {'rodada': r, 'acc_D_antes': round(acc_cur, 3), 'acc_D_depois': round(acc_new, 3), 'P_real_holdout': round(preal, 3),
                 'score': round(s_best[0], 3), 'logit': round(s_best[1], 3), 'erro_regioes': s_best[2],
                 'melhorou': cand_best is not None, 'top_features_D': disc.top_features(D, 6)}
        log.append(entry); print(json.dumps(entry, ensure_ascii=False)); sys.stdout.flush()
        json.dump(v, open(os.path.join(outdir, f'params_r{r}.json'), 'w'))
        if preal > best_hold[0]:   # vencedor global = maior P(real) em HOLDOUT, não a última rodada
            best_hold = (preal, r); json.dump(v, open(os.path.join(outdir, 'best_params.json'), 'w'))
        # aprovação: D retreinado com o vencedor no pool ainda não separa ref × vencedor no holdout
        Xf2 = np.vstack([x for x, _ in PF]); Bf2 = np.concatenate([b for _, b in PF])
        D2 = disc.train(Xr[Br == 0], Xf2[Bf2 == 0])
        acc_retrain = disc.accuracy(D2, Xr[Br == 1], Xg[Bg == 1])
        entry['acc_D_retreinado'] = round(acc_retrain, 3)
        if acc_new <= ALVO and acc_retrain <= ALVO:
            print(json.dumps({'passou': True, 'rodada': r, 'acc_D_retreinado': round(acc_retrain, 3)})); break
    log.append({'vencedor_holdout': {'rodada': best_hold[1], 'P_real_holdout': round(best_hold[0], 3)}})
    json.dump(log, open(os.path.join(outdir, 'gan_log.json'), 'w'), ensure_ascii=False, indent=1)

if __name__ == '__main__':
    main()
