# Gerador condicionado do pixely (fase 1: trocar direção e próximo quadro)

> **Registro histórico.** Os scripts citados aqui (inferência, serviço e medições em Python) foram substituídos pelo binário `pixely` (`cmd/`, `internal/`) e saíram do repositório; o código está no histórico do git (commit `14be4ac8`). Treino e export continuam em `treino/` (`python -m pixely.gerador.treinar`, `python -m pixely.exportar`).

Objetivo: a partir do quadro principal desenhado pela skill, gerar as outras direções (frente, costas, esquerda e
direita) e os quadros seguintes de uma animação, para montar sprite sheets. É um auxiliar do LLM: pequeno (10M de
parâmetros) e roda em CPU na inferência.

## Decisões (registradas a partir dos artigos lidos em 2026-11-30)
- **Condicionado em imagem**, não texto→sprite: há pares exatos (LPC e dataset v5), e a tarefa resolve uma dor real
  da skill (arXiv 2208.06413, Pix2Pix de pose em sprites).
- **Flow matching retificado num DiT pequeno em espaço de pixel**, treinado do zero e sem VAE: o VAE é gargalo para cor
  chapada, borda de alfa e traço fino (PixelART, Canva/Tsinghua, NeurIPS 2026).
- **x-prediction com perda em v** e **timesteps reforçados no ruído alto** (25% em U(0.8, 1)): é no ruído alto que se
  decidem pose e silhueta (idem).
- **Saída na paleta do sprite de entrada, em escala nativa (1 célula = 1 pixel)** e com alfa binário: elimina deriva de
  cor, cor intermediária e célula não uniforme (Deep Unsupervised Pixelization, Han et al. 2018; Make Your Own Sprites,
  SIGGRAPH Asia 2022).
- Avaliação pelo revisor do pixely v0.5, além das métricas por pixel.

## Arquivos
| arquivo | o que faz |
|---|---|
| `pares_lpc.py` | monta 2.400 personagens LPC (licença por camada em `creditos.json`) e guarda as folhas: 4 direções × até 8 quadros; split por personagem 90/5/5 |
| `pares_v5.py` | converte os itens do dataset v5 com `dir=` em folhas no mesmo formato, com a máscara `disp` dos quadros existentes; split do v5 (por grupo) |
| `modelo.py` | DiT (patch 2, d 256, 8 camadas, adaLN-Zero com timestep + direção de origem + direção-alvo + tarefa), perda, amostragem de Euler e encaixe na paleta |
| `treinar.py` | treino com os pares sorteados **na GPU** (espelho troca esquerda ↔ direita; permutação de canais RGB), `--carga` com ciclo de trabalho para limitar o consumo, EMA, avaliação e painel |
| `amostrar.py` | uso: `python3 -I gerador/amostrar.py sprite.png --de frente --para costas [--sementes 4]` |

```bash
python3 -I gerador/pares_lpc.py raw_v3 runs_gerador/dados --n 2400
python3 -I gerador/treinar.py --dados runs_gerador/dados/lpc_pares.npz --saida runs_gerador/g01 --passos 40000 --lote 128 --carga 0.8
python3 -I gerador/treinar.py --dados runs_gerador/dados/lpc_pares.npz --saida runs_gerador/g01 --so-avaliar --teste
# --dados aceita vários arquivos; --p-extra dá a fração de pares sorteada dos arquivos depois do primeiro; --init parte de outro run
```

## g01 (LPC, 40 mil passos, ~2h40 a ~215 W com clock travado e `--carga 0.8`)

**Teste** (120 personagens nunca vistos, 480 pares, avaliado uma vez):

| tarefa | IoU da silhueta | acerto de cor por pixel (união) | copiar a origem |
|---|---|---|---|
| trocar direção | **0,983** | **0,888** | 0,223 |
| próximo quadro | **0,976** | **0,872** | 0,626 |
| esquerda ↔ direita (só espelhar) | 0,999 | 0,964 | — |

- **Revisor do v0.5** em 120 saídas × os alvos reais: P(`limpo`) 0,527 × 0,545, e defeitos confirmados ou estáveis em
  4 × 2 (`bandas`). Nenhum chuvisco, grade, reamostragem, cor fora da paleta ou alfa parcial nas saídas.
- **Fora do domínio não generaliza.** Em sprites feitos pela skill (menina chibi, sapo, cavaleira, caçador), esquerda ↔
  direita sai certo, mas frente ↔ costas ↔ lado vira um "corpo de LPC" genérico com a paleta da entrada. O modelo
  decorou o molde do LPC porque só viu LPC.

## g02 (LPC + dataset v5, 30 mil passos a partir do g01, ~1h36 a ~280 W com clock travado e `--carga 0.8`)

`pares_v5.py` converte os itens do v5 com `dir=` em `extra` em folhas no mesmo formato do LPC, mais uma máscara `disp`
dos quadros existentes: 1.298 personagem-animações, 10.946 quadros, 2.759 colunas com 2+ direções (Stendhal, ManaPlus,
BrowserQuest, Solarus, Remixed, Commons). O treino sorteia metade dos pares do v5 (`--p-extra 0.5`).

```bash
python3 -I gerador/pares_v5.py data_v5 runs_gerador/dados
python3 -I gerador/treinar.py --dados runs_gerador/dados/lpc_pares.npz runs_gerador/dados/v5_pares.npz --saida runs_gerador/g02 \
    --init runs_gerador/g01/ema.pt --passos 30000 --lote 128 --carga 0.8 --p-extra 0.5
```

**Teste** (480 pares de cada conjunto, avaliado uma vez; artefatos em `runs/gerador_g02/`):

| conjunto / tarefa | IoU da silhueta | acerto de cor (união) | copiar a origem (cor) | só espelhar (cor) |
|---|---|---|---|---|
| LPC, trocar direção | 0,989 | 0,880 (g01: 0,888) | 0,228 | 0,955 |
| LPC, próximo quadro | 0,975 | 0,855 (g01: 0,872) | 0,700 | — |
| v5, trocar direção | 0,790 | 0,240 | 0,175 | 0,581 |
| v5, próximo quadro | 0,793 | 0,343 | 0,459 | — |

- No LPC, o g02 mantém o nível do g01.
- No v5, a métrica por pixel tem teto baixo: até "só espelhar" esquerda ↔ direita acerta só 58% da cor, porque os
  artistas não desenham o lado oposto como espelho exato e o recorte pela silhueta desloca o quadro. Mesmo assim, o
  próximo quadro do v5 fica **abaixo de copiar a origem**, e trocar direção ganha da cópia por pouco.
- No painel do v5, pose e silhueta da direção-alvo saem plausíveis (costas, perfil, quadrúpedes), mas a textura
  vira **chuvisco**: o modelo fica incerto, a média de cores incertas cai em cores da paleta ao acaso.
- **Fora do domínio** (`painel_fora_do_dominio_g01_g02.png`, linhas alternadas g01/g02): o g02 deixa de colar o
  "corpo de LPC" e mantém a proporção da entrada (chibi baixa, sapo agachado), mas o resultado é uma massa ruidosa sem
  estrutura. Ainda não serve para os sprites da skill.

## Conclusão e próximo passo
O gargalo é dado, não arquitetura: o v5 tem ~1.300 personagens em dezenas de estilos, poucos com as 4 direções, e o
modelo não tem exemplos suficientes por estilo para aprender a girar um personagem novo. Próximo passo:
1. **Dataset v6 "detalhado"** (handoff em `docs/handoffs/2026-12-01-dataset-detalhado.md`): folhas multi-direção
   com licença aberta e **síntese própria por render 3D** de modelos com licença aberta, pixelizados (aprovada pelo
   dono em 2026-12-01: `sintetico=1`, só no treino, no máximo 30% no sampler).
2. Canvas 128 e modelo de 30M a 80M parâmetros só depois do dado.
3. Avaliar com o revisor do pixely e no voto cego, não só por pixel.
