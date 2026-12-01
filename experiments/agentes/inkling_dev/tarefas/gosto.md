Escreva `experiments/avaliacao/gosto/treinar.py`: "gosto aprendido", um classificador de preferência leve sobre as features do pixely,
treinado com os votos do dono. Só serve de SINAL: a pergunta é se ele separa votos fora da amostra.

Uso (da raiz do repositório):
  pixely/.venv/bin/python -I experiments/avaliacao/gosto/treinar.py --run treino/runs/v03 --saida experiments/avaliacao/gosto/resultado_v03.json [--perm 500]

Dados (66 itens, 4 grupos = lotes; o dono vota comparando itens DENTRO do lote):
- Cenas do cavaleiro: para lote em VOTOS = {'cavaleiro': {1, 6, 8, 9, 10}, 'cavaleiro_criativo': {1, 3, 4, 5, 9}, 'cavaleiro_v05': {1, 3, 5, 6}},
  i de 1 a 10: imagem `experiments/<lote>/g{i:02d}/cena.png`, positivo se i in VOTOS[lote]. Grupo = nome do lote.
- Lote de referências: `experiments/lotes/referencias/votos.json` -> lista d['votos'] com 'ref' (ex. 'r01') e 'voto' em
  {'nao_escolhido', 'gostou', 'excelente'}; positivo se voto != 'nao_escolhido'. Imagem `geracoes/lote_refs/<ref>/<ref>.png`.
  Grupo = 'lote_refs'. Pule item sem imagem (conte em 'faltando').

Features por imagem (use `load_run` de pixely.predict, que devolve (meta_critic, net_critic, meta_cat, net_cat)):
- Pré-processamento IGUAL ao de `score()` em predict.py (binarizar alfa conforme a lista de defeitos do meta, recortar pela
  caixa do alfa, `native_scale`).
- Embedding do crítico: `windows(a, meta_critic)` -> tensores com `to_tensor` -> `net_critic.features(x)` (Net.features em
  train.py) em `torch.no_grad()`, média entre janelas (lotes de até 512). Embedding da categoria: `net_cat.features(to_tensor(fit_canvas(a))[None])`.
- As probabilidades de defeito de `score(models, a)['defeitos']`.
- Vetor final = concat(emb_critic, emb_cat, probs). Use `DEV` de pixely.train para mover tensores.

Modelo: regressão logística L2 implementada em numpy (gradiente/Newton simples) com features padronizadas (média/desvio do
TREINO de cada dobra) e redução PCA opcional para 16 componentes ajustada no treino da dobra (`--pca 16`, padrão 16; 0 desliga).
Regularização C escolhida entre [0.01, 0.1, 1.0] por validação interna leave-one-group-out dentro do treino da dobra.

Avaliação:
1. Leave-one-group-out (4 dobras): treina em 3 lotes, pontua o lote de fora; AUC dentro do lote de fora; reporte AUC por lote e a média.
2. Teste de permutação: repita o passo 1 `--perm` vezes com os rótulos embaralhados DENTRO de cada lote (semente 0);
   p = fração de permutações com média de AUC >= a observada.
3. Linha de base: AUC (dentro de cada lote, média entre lotes) de cada probabilidade de defeito isolada e de cada uma negada (1-p).
AUC = P(pos > neg) + 0,5 P(empate), com numpy (pode ser O(n²); n é pequeno).

Saída JSON (`--saida`): {'run', 'n', 'n_pos', 'faltando', 'auc_por_lote', 'auc_media', 'p_permutacao', 'C_escolhido_por_dobra',
'linha_de_base': {classe: auc}}. Imprima um resumo curto (AUC média, p, AUC por lote, melhor linha de base).
Cacheie as features em `experiments/avaliacao/gosto/features_<nome do run>.npz` (reuse se existir). Docstring em português no topo.
