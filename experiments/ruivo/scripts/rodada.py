"""Roda uma versão inteira: gera, mede (score, checks), discriminador e pixely v0.3; imprime um resumo.
Uso: python3 -I rodada.py params.json saida.png ref_nativa.png ref_mat.npy disc.json [disc2.json ...]
A referência fica fora do git (scratchpad); só os números entram no README e no log.
"""
import sys, os, json, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
PY = sys.executable

def run(args):
    r = subprocess.run([PY, '-I'] + args, capture_output=True, text=True, env=dict(os.environ, CUDA_VISIBLE_DEVICES=''))
    if r.returncode: sys.stderr.write(r.stderr); raise SystemExit(r.returncode)
    o = r.stdout.strip().splitlines(); return o[-1] if o else ""

def main():
    params, out, ref, rmat = sys.argv[1:5]; discs = sys.argv[5:]
    run([os.path.join(HERE, 'ruivo.py'), 'gerar', params, out])
    sc = json.loads(run([os.path.join(HERE, 'score.py'), ref, rmat, out]))
    ck = json.loads(run([os.path.join(HERE, 'checks.py'), out, ref, rmat]))
    d = {os.path.basename(p): json.loads(run([os.path.join(HERE, 'disc.py'), 'pontuar', p, out]))[os.path.basename(out)] for p in discs}
    px = json.loads(run([os.path.join(ROOT, 'pixely', 'pixely', 'predict.py'), out, '--run', os.path.join(ROOT, 'pixely', 'runs', 'v03')]))
    res = {'saida': os.path.basename(out), 'regioes': sc['regioes'], 'media': sc['media'], 'iou': sc['iou'], 'erro_cor': sc['erro_cor'],
           'iou_material': sc.get('iou_material'), 'P_real': d, 'pixely': px['defeitos'],
           'checks': {k: ck[k] for k in ('buracos', 'cantos_L', 'fora_paleta', 'semi_alfa', 'cores', 'isolados', 'degrau_menor_que_ref', 'adjacentes_valor_<12', 'tons_matiz_>25')}}
    print(json.dumps(res, ensure_ascii=False))

if __name__ == '__main__':
    main()
