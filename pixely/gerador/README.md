# Gerador condicionado do pixely (fase 1: trocar direção e próximo quadro)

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
| `modelo.py` | DiT (patch 2, d 256, 8 camadas, adaLN-Zero com timestep + direção de origem + direção-alvo + tarefa), perda, amostragem de Euler e encaixe na paleta |
| `treinar.py` | treino com os pares sorteados **na GPU** (espelho troca esquerda ↔ direita; permutação de canais RGB), `--carga` com ciclo de trabalho para limitar o consumo, EMA, avaliação e painel |
| `amostrar.py` | uso: `python3 -I gerador/amostrar.py sprite.png --de frente --para costas [--sementes 4]` |

```bash
python3 -I gerador/pares_lpc.py raw_v3 runs_gerador/dados --n 2400
python3 -I gerador/treinar.py --dados runs_gerador/dados/lpc_pares.npz --saida runs_gerador/g01 --passos 40000 --lote 128 --carga 0.8
python3 -I gerador/treinar.py --dados runs_gerador/dados/lpc_pares.npz --saida runs_gerador/g01 --so-avaliar --teste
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

## Próximo passo (g02)
Treinar com LPC **mais o dataset v5** (`anim`, `dir` e `quadro` em `extra`; ~13 mil quadros de ~1.100 personagens de
Stendhal, ManaPlus, BrowserQuest e Solarus, com proporções e estilos variados), canvas até 96 px e mais passos. Medir a
generalização num conjunto de sprites de fora (feitos pela skill) e no voto cego.
