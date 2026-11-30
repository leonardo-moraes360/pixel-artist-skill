Escreva `pixely/avaliar_sinteticos.py`: avaliação do crítico do pixely em pseudo pixel art gerada por difusão (só avaliação, nada entra no treino).

Interface (argparse), executado da raiz do repositório:
  pixely/.venv/bin/python -I pixely/avaliar_sinteticos.py --run pixely/runs/v03 --n 300 --saida pixely/runs/v03/sinteticos.json [--dados pixely/data_v3]

Comportamento:
1. Sintéticos: para cada fonte em ('atlas', 'azygod'), leia TODOS os `*.parquet` de `pixely/raw_v4/sinteticos/<fonte>/` com `pyarrow.parquet.read_table`
   (coluna `image` é struct com campo `bytes` = PNG). Sorteie `n` linhas com `numpy.random.default_rng(0)` (sem reposição) e
   decodifique com `PIL.Image.open(io.BytesIO(bytes)).convert('RGBA')` -> np.uint8.
2. Reais: leia `<dados>/metadata.csv` (csv.DictReader), filtre `split == 'teste'`, `pixel_estrito == '1'`, `tipo == 'sprite'`;
   sorteie `n` com default_rng(0); imagem em `<dados>/images/<id>.png`.
3. Carregue o modelo com `models = load_run(args.run)` e pontue cada imagem com `r = score(models, a)` (de `pixely.predict`; antes faça
   `sys.path.insert(0, <pasta pixely>)` como predict.py faz). `r['defeitos']` é dict classe -> probabilidade. Imagem que der exceção
   no score: pule e conte em `falhas`.
4. Para cada fonte (atlas, azygod, real): média de cada classe, `n` efetivo, média de cores únicas (pixels com alfa>0).
5. AUC de cada classe, sintético (atlas+azygod juntos e cada um separado) contra real, com a convenção: AUC = P(score do
   sintético > score do real) + 0,5*P(empate). Implemente com numpy via ranks (scipy.stats.rankdata permitido), não O(n²).
6. Grave JSON em `--saida` com chaves: 'run', 'n', 'medias' {fonte: {classe: média}}, 'cores_medias' {fonte: valor},
   'auc' {'atlas': {...}, 'azygod': {...}, 'sinteticos': {...}}, 'falhas' {fonte: int}. Imprima um resumo curto: para cada
   classe, AUC sinteticos com 3 casas, e as médias de cores.
Docstring no topo em português explicando uso e que os sintéticos (Krea 2 + LoRA) têm licença incerta e ficam só na avaliação.
