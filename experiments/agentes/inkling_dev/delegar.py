"""Delegação de tarefas de código ao inkling local (sglang, OpenAI-compatível, http://127.0.0.1:30000/v1).

Laço: manda tarefa + arquivos de contexto -> recebe o arquivo completo num bloco de código -> grava -> roda o teste ->
se falhar, devolve o erro (cauda) e repete. Imprime só o resumo final (economiza tokens de quem chama).

Uso:
  python3 -I delegar.py --tarefa tarefa.md --saida caminho/arquivo.py [--contexto a.py b.md ...] \
      [--teste "comando de teste"] [--max 6] [--esforco low|medium|high] [--log log.jsonl]
O teste roda com cwd na raiz do repositório; código de saída 0 = aprovado.
"""
import os, re, sys, json, time, argparse, subprocess, urllib.request

URL = os.environ.get('INKLING_URL', 'http://127.0.0.1:30000/v1/chat/completions')
RAIZ = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
SISTEMA = """Você é um engenheiro Python sênior. Escreva código correto, simples e completo.
Regras:
- Responda com o ARQUIVO COMPLETO pedido, num único bloco ```python ... ``` (ou ```markdown para .md). Nada fora do bloco
  além de no máximo 3 linhas de nota.
- Não invente APIs: use só o que aparece nos arquivos de contexto, na biblioteca padrão, numpy, scipy, Pillow, torch e
  pyarrow.
- Comentários e mensagens em português. Sem dependências novas.
- Se receber um erro de teste, corrija a causa e devolva o arquivo completo de novo."""

def chamar(msgs, esforco, max_tokens=24000):
    body = {'model': 'inkling-2-min', 'messages': msgs, 'temperature': 0.2, 'max_tokens': max_tokens, 'reasoning_effort': esforco}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(), headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=1800) as r:
        d = json.loads(r.read())
    return d['choices'][0]['message'].get('content') or '', d.get('usage', {})

def extrair(txt, ext):
    blocos = re.findall(r'```[a-zA-Z0-9_+-]*\n(.*?)```', txt, re.S)
    if not blocos: return None
    return max(blocos, key=len)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--tarefa', required=True); ap.add_argument('--saida', required=True)
    ap.add_argument('--contexto', nargs='*', default=[]); ap.add_argument('--teste', default='')
    ap.add_argument('--max', type=int, default=6); ap.add_argument('--esforco', default='medium')
    ap.add_argument('--log', default='')
    a = ap.parse_args()
    tarefa = open(a.tarefa).read()
    ctx = ''.join(f'\n\n### Arquivo de contexto: {os.path.relpath(p, RAIZ)}\n```\n{open(p).read()}\n```' for p in a.contexto)
    saida = os.path.abspath(a.saida)
    atual = f'\n\n### Versão atual de {os.path.relpath(saida, RAIZ)}\n```\n{open(saida).read()}\n```' if os.path.exists(saida) else ''
    msgs = [{'role': 'system', 'content': SISTEMA},
            {'role': 'user', 'content': f'# Tarefa\n{tarefa}\n\nArquivo a escrever: {os.path.relpath(saida, RAIZ)}{ctx}{atual}'}]
    tok = 0; t0 = time.time(); ok = False; ultimo = ''
    for it in range(1, a.max + 1):
        txt, us = chamar(msgs, a.esforco); tok += us.get('total_tokens', 0)
        cod = extrair(txt, os.path.splitext(saida)[1])
        if a.log:
            with open(a.log, 'a') as fh: fh.write(json.dumps({'it': it, 'resposta': txt[-4000:], 'usage': us}, ensure_ascii=False) + '\n')
        if not cod:
            msgs += [{'role': 'assistant', 'content': txt[-2000:]}, {'role': 'user', 'content': 'Faltou o bloco de código com o arquivo completo. Devolva o arquivo inteiro.'}]
            continue
        os.makedirs(os.path.dirname(saida), exist_ok=True); open(saida, 'w').write(cod)
        if not a.teste: ok = True; break
        p = subprocess.run(a.teste, shell=True, cwd=RAIZ, capture_output=True, text=True, timeout=3600)
        ultimo = (p.stdout + p.stderr)[-3000:]
        if p.returncode == 0: ok = True; break
        msgs += [{'role': 'assistant', 'content': f'```\n{cod}\n```'},
                 {'role': 'user', 'content': f'O teste `{a.teste}` falhou (código {p.returncode}). Saída (cauda):\n```\n{ultimo}\n```\nCorrija e devolva o arquivo completo.'}]
        msgs = msgs[:2] + msgs[-2:]    # só a última tentativa no contexto
    print(json.dumps({'ok': ok, 'iteracoes': it, 'tokens_inkling': tok, 'min': round((time.time() - t0) / 60, 1),
                      'saida': os.path.relpath(saida, RAIZ), 'cauda_teste': ultimo[-600:]}, ensure_ascii=False))
    sys.exit(0 if ok else 1)

if __name__ == '__main__':
    main()
