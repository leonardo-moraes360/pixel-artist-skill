# pixely

Modelo pequeno de visão computacional para pixel art, treinado localmente (CPU ou GPU), que apoia a skill `pixel-artist`.

- **Crítico de defeitos** (autossupervisionado): recebe um recorte 32×32 em escala nativa e classifica em `limpo`, `flat`, `pillow`, `bandas`, `chuvisco`, `contorno_preto` ou `reamostrado`. Os exemplos com defeito são gerados corrompendo sprites reais (`pixely/corrupt.py`), então o modelo aprende com o dataset inteiro em vez de uma única referência.
- **Categoria** (supervisionado pelas pastas de origem): `personagem`, `npc_monstro`, `prop`, `tile`, `efeito`, `ui`, `retrato`, `cenario`.

Resolução (baixa ≤32, média ≤64, alta >64 px) é regra determinística pela altura, não tarefa de aprendizado.

## Dataset

`data/` — 3.045 sprites, 927 grupos de origem, split **por grupo** (todos os quadros de uma folha no mesmo split) ~70/15/15. Ver [data/DATASHEET.md](data/DATASHEET.md) e [data/ATRIBUICOES.md](data/ATRIBUICOES.md).

As imagens da v1 estão versionadas (`data/images/`, `data/metadata.csv`) para o treino ser reprodutível offline. Para gerar uma versão nova a partir das fontes (commits fixados):

```bash
./fetch_sources.sh raw          # crawl/tiles, superpowers-asset-packs, Universal-LPC (sparse)
python3 build_dataset.py raw data_v2
```

## Treinar

```bash
pip install -r requirements.txt
python3 pixely/train.py --out runs/w32 --width 32 --epochs 30 --per-epoch 2000
python3 pixely/report.py runs                 # curvas, capacidade, curva de aprendizado, matriz de confusão
python3 pixely/train.py --out runs/w32 --width 32 --epochs 30 --per-epoch 2000 --final-test   # teste: só no fim, uma vez
```

Variáveis de ambiente:

| Variável | Efeito |
| --- | --- |
| `PIXELY_WORKERS=N` | gera os lotes de treino em N processos (as corrupções rodam na CPU; com GPU use 8–16) |
| `PIXELY_THREADS=N` | threads do PyTorch na CPU |
| `PIXELY_CPU=1` | força CPU mesmo com GPU disponível |

Na GPU (CUDA) o script usa precisão mista (bf16) automaticamente. **O caminho CUDA não foi testado na máquina de treino original (só CPU)**; se falhar, rode com `PIXELY_CPU=1` e reporte o erro.

Sugestão para uma GPU grande (ex.: RTX 5090 + CPU de 16 núcleos) — varredura completa de capacidade e de dados:

```bash
export PIXELY_WORKERS=14
for w in 16 32 64 96; do python3 pixely/train.py --out runs/w$w --width $w --epochs 60 --per-epoch 8000 --patience 10; done
for f in 0.25 0.5; do python3 pixely/train.py --out runs/w64_f$f --width 64 --frac $f --epochs 60 --per-epoch 8000 --patience 10; done
python3 pixely/report.py runs
```

## Boas práticas aplicadas

- Split por grupo (sem vazamento de quadros da mesma folha) e estratificado por categoria; teste avaliado uma única vez.
- Escala nativa (desfaz ampliação inteira), sem reamostragem fracionária; categoria usa encaixe 64×64 por fator inteiro.
- Augmentation: flip horizontal, rotação de matiz da paleta, posição do recorte. Sem flip vertical (a luz vem de cima).
- AdamW + weight decay, LR cosseno com warmup, label smoothing, pesos de classe, gradient clipping, early stopping pela perda de validação.
- Baseline de classe majoritária, varredura de capacidade e curva de aprendizado para diagnosticar over/underfitting.

## Usar (inferência)

```bash
python3 pixely/predict.py sprite.png                                   # pesos padrão: runs/w32/best.pt
python3 pixely/predict.py sprite.png --weights runs/w32/pixely_weights.json
python3 pixely/eval_test.py runs/<nome>                                # teste: uma vez por configuração escolhida
```

Saída: probabilidade média de cada defeito sobre os recortes 32×32 do sprite, defeito mais provável e top-3 de categoria. **Na v0.1 o crítico ainda não é confiável para flat, pillow e bandas** (ver `MODEL_CARD.md`): trate a saída como indício, não como veredito.

## Saídas de um treino

`runs/<nome>/`: `best.pt` (PyTorch), `pixely_weights.json` (mesmos pesos em JSON), `history.json` (curvas por época), `result.json` (métricas, matrizes de confusão, baseline).
