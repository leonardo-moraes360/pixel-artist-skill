Escreva `pixely/pixely/ssl.py`: pré-treino AUTO-SUPERVISIONADO (contrastivo, SimCLR/NT-Xent) de um embedding de ESTILO para
pixel art, usando o mesmo backbone do pixely (classe `Net` de pixely/train.py: blocos b1..b4 e `features(x)`), para depois
servir de feature do "gosto aprendido". Biblioteca: torch, numpy, Pillow (nada novo).

Uso:
  python3 -I pixely/ssl.py --data data_v4 --out runs/ssl_v05 --width 64 --depth 4 --epochs 30 --per-epoch 65536 --batch 256 [--frac 1.0]
  (rodado de dentro de pixely/; data_v4 tem metadata.csv ou metadata.csv.gz e images/<id>.png)

Requisitos:
- Carregar o metadata com `load_meta(data)` de pixely/train.py (já lê .gz e carrega as imagens RGBA em r['img']).
  Usar só split == 'treino' para treinar e 'validacao' para a métrica; `--frac` subamostra o treino (por linha, semente 0).
- Duas vistas por item, geradas em DataLoader com IterableDataset e workers (env PIXELY_WORKERS, padrão 0), como
  `TrainStream` em train.py. Aumentações que PRESERVAM o estilo de pixel (nada de blur, rotação ou escala fracionária):
  `fit_canvas(a, 64, rng)` de train.py (fator inteiro, posição sorteada), flip horizontal, recorte nativo 48-64 px
  repreenchido no canvas (`native_crop`/`place_native` de train.py), e `hue_rotate(a, dh)` com |dh| <= 0.08 (só leve:
  a paleta faz parte do estilo). `to_tensor` de train.py.
- Modelo: `Net(width, 0.0, n_cats=1, depth)` só como backbone (usar `features`), mais cabeça de projeção MLP
  (4w -> 4w -> 128) com BN e ReLU. Perda NT-Xent com temperatura 0.2. AdamW lr 1e-3, wd 1e-4, cosseno com warmup de 1 época,
  bf16 autocast em cuda. DEV de train.py.
- A cada época: perda de treino média e uma métrica de validação barata: acurácia top-1 de recuperação (para 2.048 itens de
  validação, duas vistas fixas com semente 101; para cada vista 1, a vista 2 mais próxima por cosseno deve ser a do mesmo item).
  Imprimir uma linha JSON por época. Salvar `best.pt` ({'meta': {...width, depth, epoch, val_top1}, 'state_dict': backbone})
  pela melhor val_top1 e `history.json`.
- Função pública `carregar_embedding(caminho)` que devolve uma função `emb(a: np.ndarray RGBA) -> np.ndarray (4w,)`
  (fit_canvas(a) sem aleatoriedade, backbone.features, normalizado L2), para o gosto usar.
- Docstring em português explicando objetivo, aumentações e uso.
