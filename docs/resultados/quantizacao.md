# Quantização do crítico e do gerador do pixely (2026-12-01)

> **Registro histórico.** Os scripts citados aqui (inferência, serviço e medições em Python) foram substituídos pelo binário `pixely` (`cmd/`, `internal/`) e saíram do repositório; o código está no histórico do git (commit `14be4ac8`). Treino e export continuam em `treino/` (`python -m pixely.gerador.treinar`, `python -m pixely.exportar`).

Objetivo: reduzir o tamanho e o tempo dos modelos na CPU, que é onde a skill os usa, sem mudar o que eles decidem.
Tudo roda no ONNX Runtime 1.32, que também é o runtime previsto para um binário único
(`docs/propostas/2026-12-01-binario-go-mcp.md`).

## Métodos escolhidos (pesquisa antes da medição)
- **Gerador (DiT):** int8 **dinâmico** (W8A8): a escala das ativações é calculada em tempo real, o que absorve a
  variação das ativações ao longo dos timesteps. Literatura: Q-DiT (escala dinâmica, W8A8 sem perda), PTQ4DiT e
  ViDiT-Q (W8A8 sem perda; camadas de condição são as mais sensíveis). Em 8 bits, o erro acumulado ao longo dos
  passos é pequeno (revisão de 2025; AccuQuant, NeurIPS 2025). 4 bits (SVDQuant, W4A8) foi descartado: pensado para
  modelos de bilhões de parâmetros, com kernels de GPU.
- **Crítico (CNN):** int8 **estático QDQ por canal** com calibração, como a documentação do ONNX Runtime recomenda
  para CNN, com `reduce_range` (AVX2/AVX-512) e BatchNorm dobrada na convolução (`quant_pre_process`).
- **fp16:** só reduz o arquivo. Na CPU não acelera.

## Resultados

### Gerador g02 (`gerador_q.py`; 32 pares do teste de cada conjunto, mesmo ruído inicial; 4 threads)
| variante | arquivo | s/sprite | LPC: acerto de cor (união) | LPC: pixels iguais ao fp32 | v5: acerto de cor | v5: pixels iguais ao fp32 |
|---|---|---|---|---|---|---|
| fp32 | 38,4 MB | 1,66 | 0,873 | 100% | 0,311 | 100% |
| fp16 | 19,3 MB | 1,45 | 0,874 | 99,97% | 0,311 | 99,6% |
| **int8 parcial** (adaLN, timestep, embeddings, entrada e saída em fp32) | **10,9 MB** | **0,87** | 0,869 | 98,4% | 0,309 | 89,2% |
| int8 em tudo | 10,8 MB | 0,89 | 0,868 | 98,1% | 0,308 | 88,1% |
| controle: int8 só nos pesos (simulado em fp32) | — | — | 0,872 | 99,2% | 0,312 | 93,5% |

PyTorch fp32 na mesma CPU: 2,30 s por sprite.

- **Int8 parcial passa no critério:** perde no máximo 0,005 de acerto (perdeu 0,004) e mantém ≥ 95% dos pixels iguais
  ao fp32 no LPC (98,4%). Fica 1,9× mais rápido que o fp32 no ONNX, 2,6× mais rápido que o PyTorch e 3,5× menor.
- No v5, só 89% dos pixels ficam iguais, mas o acerto contra o alvo não muda. A saída do g02 no v5 é instável
  (chuvisco), então qualquer perturbação troca um pixel de ruído por outro. Até o controle só com pesos muda 6,5% dos
  pixels.
- Manter as camadas de condição em fp32 ajuda pouco (+0,3 p.p. de pixels iguais) e quase não custa tempo.

### Crítico v0.5 (`critico_q.py`; 300 imagens do teste do v5, 60% com defeito sintético; revisor completo em 60)
| variante | arquivo | AUC média | decisão de hipótese igual | maior diferença de P | revisor: imagens iguais | revisor: hipóteses iguais | `revisar` (s/img) |
|---|---|---|---|---|---|---|---|
| fp32 | 20,2 MB | 0,938 | 100% | 0 | 100% | 100% | 0,038 |
| **fp16** | **10,1 MB** | 0,938 | 99,97% | 0,004 | **100%** | **100%** | 0,039 |
| int8 em tudo (MinMax) | 5,1 MB | 0,939 | 99,7% | 0,56 | 95,0% | 91,4% | 0,020 |
| int8 parcial (FiLM, mapa, Mul/Add em fp32) | 5,2 MB | 0,938 | 99,6% | 0,55 | 93,3% | 88,6% | 0,020 |
| int8 por percentil 99,99 (1ª convolução e classificador em fp32) | 5,1 MB | 0,941 | 99,6% | 0,39 | 93,3% | 86,1% | 0,022 |

PyTorch fp32 (`avaliar`): 0,0084 s; ONNX fp32: 0,0089 s.

- **O int8 detecta tão bem quanto o fp32 (AUC igual), mas muda o veredito do revisor em 5 a 7% das imagens.** O
  revisor compara pequenas quedas de probabilidade após cada correção (confirma ≥ 0,15, invalida < 0,05), então um
  erro de até 0,4 a 0,56 em casos isolados troca o estado da hipótese. Nenhuma das três variantes chegou aos 98%.
- O crítico já é rápido: 38 ms por revisão completa. O int8 economizaria 18 ms, um ganho que não compensa o risco.

## Recomendação
| modelo | formato | por quê |
|---|---|---|
| gerador | **int8 parcial** | 1,9× mais rápido e 3,5× menor, sem perda medida |
| crítico + revisor | **fp16** | metade do tamanho, vereditos idênticos; o int8 muda vereditos e o ganho de tempo é irrelevante |
| gosto (DINOv2) | int8 dinâmico (a medir) | ViT, mesmo caso do gerador |

Os ganhos de cache (processo que fica aberto, cache de resultado por hash, menos passos de amostragem) somam-se a
estes e ainda não foram medidos.

## Como reproduzir (de `pixely/`)
```bash
CUDA_VISIBLE_DEVICES= python3 -I quantizacao/gerador_q.py --run runs_gerador/g02 \
    --dados runs_gerador/dados/lpc_pares.npz runs_gerador/dados/v5_pares.npz --n 32 --threads 4 --saida runs_gerador/g02/onnx
CUDA_VISIBLE_DEVICES= python3 -I quantizacao/critico_q.py --run runs/v05 --dados data_v5 --n 300 --n-revisor 60 \
    --threads 4 --saida runs_gerador/critico_v05_onnx
```
Dependências: `onnx`, `onnxruntime`, `onnxscript`. Os `.onnx` ficam em pastas ignoradas pelo git. Os números estão
em `resultados/`.

Nota de export: o `nn.MultiheadAttention` exportado pelo exportador antigo não aceita lote dinâmico no ONNX Runtime.
`gerador_q.py` reescreve o bloco com `scaled_dot_product_attention` e os mesmos pesos, só para exportar.
