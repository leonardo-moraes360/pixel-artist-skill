# Pipeline de treino e avaliação: crítico e gerador (2026-12-02)

Objetivo: treinar e avaliar mais rápido sem mudar o que é treinado. Medições na RTX 5090 + 32 threads de CPU, com a
máquina ocupada por outros lotes (carga média ~31): os números absolutos variam, as comparações são lado a lado.

## Crítico (`pixely/critico/train.py`, configuração do v0.5 no dataset v4)

| etapa | antes | depois | como |
|---|---:|---:|---|
| amostra do crítico (corrupção + augmentation) | 2,08 ms | 1,14 ms | `unicas_rgb`: `np.unique(axis=0)` das cores RGB trocado por `np.unique` do código `r<<16 \| g<<8 \| b` (mesmas cores, mesma ordem, mesmo inverse; conferido) |
| amostra da categoria | 0,36 ms | 0,23 ms | idem (`hue_rotate`) |
| carregar as 248 mil imagens | ~44–60 s | 3,6 s | buffer uint8 único em cache (`treino/.cache`, `PIXELY_CACHE`); a 1ª vez decodifica com 16 threads. As imagens são views do buffer: os workers do DataLoader as compartilham por fork, sem cópia |
| conjunto fixo de validação (54 mil amostras) | 61–227 s | ~18 s (cache) | gravado em uint8 e reconstruído bit a bit (`de_tensor`/`de_uint8`, conferido ao gravar) |
| passo na GPU (lote 128 + 128) | 40 ms | 27 ms | `channels_last` no modelo e nos lotes (bf16). `torch.compile` não ganhou nada aqui |
| avaliação por época | 19 s | 7 s | uma passada no crítico (logits + mapa + opacidade das mesmas saídas; antes eram 3) e uma na categoria (cat + modo; antes 2); tensores de validação em memória fixada. Métricas iguais às antigas (tolerância 1e-4, checkpoint do v0.5) |
| sincronizações por passo | 4 `.item()` | 0 | somas de perda e acerto na GPU, convertidas no fim da época |
| workers sem `PIXELY_WORKERS` | 0 (serial) | núcleos − 4 (máx. 28) | |

Rodada curta (2 épocas de 16.384 amostras, mesmas flags do v0.5): **213 s → 92 s** com cache quente (época:
treino 15 → 7,5 s, avaliação 19 → 7 s). A `val_loss` é idêntica entre rodadas fria e quente (determinística); contra
o código antigo difere na 4ª casa por causa do `channels_last` (outro algoritmo do cuDNN).

Não mudou: o conjunto de validação, as corrupções, a ordem dos números aleatórios e a avaliação em fp32 (avaliar em
bf16 cortaria mais ~45% do tempo da avaliação, mas mudaria a perda que decide o early stopping).

## Gerador (`pixely/gerador/treinar.py`, g04: d=384, 12 camadas, lote 128)

| configuração | s/passo | memória |
|---|---:|---:|
| `--ckpt` (g04 original) | 0,392 | 6,6 GB |
| `--ckpt --ckpt-cada 2 --compilar` | **0,254** | 15,5 GB |
| `--ckpt --ckpt-cada 3 --compilar` | 0,246 | 18,5 GB |
| `--compilar`, sem checkpointing | 0,255 | 24,4 GB |

- `--compilar`: `torch.compile` em cada bloco, no lugar (o `state_dict` e o `ema.pt` não mudam de formato; ~30 s de
  compilação no início). Recomendado: `--ckpt --ckpt-cada 2 --compilar` (1,54×; os 40 mil passos do g04 sairiam em
  ~2h50 de GPU ativa em vez de ~4h20).
- Avaliação: é limitada pela GPU (480 pares × 32 passos por conjunto, ~13 s com `--carga 1`); o lote não muda o
  tempo. `--passos-aval 8` dá o mesmo acerto que 32 (docs/resultados/integracao.md) e é 4× mais rápido; o padrão
  segue 32 para comparar com as rodadas antigas.
- O ruído da avaliação é semeado **por lote**: mudar `--lote-aval` muda o acerto na 3ª casa (0,4285 / 0,4347 / 0,4320
  com 64 / 240 / 480). Mantenha 64 para comparar com g03/g04.
- `paleta()`/`unicas_rgb` também no encaixe de paleta do g02/g03 e na rotação de matiz do treino.
