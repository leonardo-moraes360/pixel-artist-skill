# Model card — pixely v0.1 (largura 32)

## Uso pretendido
Verificador local de estilo e classificador de categoria para a skill `pixel-artist`: pontuar sprites gerados (ex.: dentro do loop gerador × discriminador) e apontar o tipo de defeito. **Não** é gerador de imagens.

## Arquitetura
CNN de 3 blocos (conv3×3+BN+ReLU ×2, max-pool), pooling global, dropout 0,3 e duas cabeças lineares; 289,679 parâmetros. Entrada RGBA normalizada (transparente = 0): recorte 32×32 nativo para o crítico; sprite encaixado em 64×64 por fator inteiro para a categoria.

## Dados
3.045 sprites com licença aberta (Dungeon Crawl, Superpowers, LPC composto), 927 grupos; split por grupo: treino 2138, validação 489, teste 418. Ver `data/DATASHEET.md`.

## Treino
AdamW (lr 2e-3, wd 5e-4), cosseno com warmup, label smoothing 0,05, pesos de classe na categoria, gradient clipping 2,0, 30 épocas × 2.000 amostras geradas, early stopping pela perda de validação (melhor época: 25). CPU, 1 thread, ~18 min.

## Resultados (teste, avaliado uma vez)

| Tarefa | Acurácia | Macro-F1 | Baseline (majoritária) |
|---|---|---|---|
| Crítico (7 classes) | 0.464 | 0.439 | 0.172 |
| Categoria (8 classes) | 0.787 | 0.780 | 0.268 |

F1 por classe — crítico: limpo 0.23 | flat 0.29 | pillow 0.35 | bandas 0.29 | chuvisco 0.49 | contorno_preto 0.58 | reamostrado 0.83.
F1 por classe — categoria: personagem 0.83 | npc_monstro 0.59 | prop 0.75 | tile 0.50 | efeito 0.89 | ui 0.77 | retrato 1.00 | cenario 0.92.

## Diagnóstico de over/underfitting (validação)

| Run | Parâmetros | Sprites de treino | Melhor época | Crítico treino / val | Categoria treino / val | Diagnóstico |
|---|---|---|---|---|---|---|
| w16 | 73,423 | 2138 | 27 | 0.47 / 0.43 | 0.86 / 0.72 | underfitting (treino 0.47, gap 0.04); categoria: overfitting (gap treino−val 0.14) |
| w32 | 289,679 | 2138 | 25 | 0.48 / 0.45 | 0.90 / 0.75 | underfitting (treino 0.48, gap 0.03); categoria: overfitting (gap treino−val 0.16) |
| w32_f25 | 289,679 | 515 | 1 | 0.25 / 0.24 | 0.66 / 0.54 | underfitting forte (perto do baseline); categoria: overfitting (gap treino−val 0.12) |
| w32_f50 | 289,679 | 1097 | 17 | 0.45 / 0.44 | 0.92 / 0.76 | underfitting (treino 0.45, gap 0.01); categoria: overfitting (gap treino−val 0.17) |

- **Crítico: underfitting.** Treino e validação ficam próximos e baixos (gap ≤0,04). Dobrar a capacidade rendeu +0,02; dobrar os dados de 50% para 100% rendeu +0,02. O gargalo provável é a entrada: um recorte de 32×32 não mostra a forma inteira, e flat, pillow e bandas são propriedades da forma (são confundidos com chuvisco em 27–30% dos casos).
- **Categoria: overfitting.** Gap treino−val de 0,14–0,17, crescendo com a capacidade. Tile × cenário é ambíguo por construção (os dois são texturas de fundo; 50% dos tiles do teste vão para cenário).
- **Critério de parada:** a soma das perdas de validação das duas cabeças parou o run com 25% dos dados na época 1 (a categoria sobreajustou cedo enquanto o crítico ainda aprendia). Próxima versão: early stopping e checkpoint por cabeça.

## Limitações
- O estilo chibi de alta resolução (como a referência da raposa) está fora da distribuição: há só 245 sprites em resolução alta.
- O crítico ainda **não** é confiável para flat, pillow e bandas (F1 0,29–0,36): não use como verificador único desses defeitos.
- Corrupções sintéticas são aproximações dos defeitos reais.

## Próximos passos recomendados (para GPU)
1. Crítico com o sprite inteiro (encaixe 64–128 px) ou recorte multi-escala, em vez de 32×32.
2. Early stopping e checkpoint por cabeça; mais regularização na categoria (dropout, mixup de paleta); juntar tile e cenário ou rotular melhor.
3. Varredura de largura 16/32/64/96 com 60 épocas × 8.000 amostras (comandos em `README.md`).
4. Mais dados de resolução alta e estilo chibi, com licença aberta.
