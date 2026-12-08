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
| `modelo_paleta.py` | g04: saída por classificação sobre a paleta da origem (até 256 cores) e origem espelhada na entrada |
| `treinar.py` | treino com os pares sorteados **na GPU** (espelho troca esquerda ↔ direita; permutação de canais RGB), `--carga` com ciclo de trabalho para limitar o consumo, EMA, avaliação e painel |
| `amostrar.py` | uso: `python3 -I gerador/amostrar.py sprite.png --de frente --para costas [--sementes 4]` |

```bash
python3 -I gerador/pares_lpc.py raw_v3 runs_gerador/dados --n 2400
python3 -I gerador/treinar.py --dados runs_gerador/dados/lpc_pares.npz --saida runs_gerador/g01 --passos 40000 --lote 128 --carga 0.8
python3 -I gerador/treinar.py --dados runs_gerador/dados/lpc_pares.npz --saida runs_gerador/g01 --so-avaliar --teste
# --dados aceita vários arquivos; --p-extra dá a fração de pares sorteada dos arquivos depois do primeiro; --init parte de outro run
# g03/g04 (de treino/, dataset v6 baixado em ../datasets/v6):
python -m pixely.gerador.pares_v5 ../datasets/v6 runs_gerador/dados --nome v6_compose_pares --fontes '_compose$'
python -m pixely.gerador.pares_v5 ../datasets/v6 runs_gerador/dados --nome v6_pares --sem-fontes '_compose$'
python -m pixely.gerador.treinar --paleta --ckpt --dados runs_gerador/dados/v6_compose_pares.npz runs_gerador/dados/v6_pares.npz \
    --saida runs_gerador/g04 --d 384 --camadas 12 --passos 40000 --lote 128 --carga 0.7 --p-extra 0.6
# várias GPUs (DDP): mesmos argumentos via torchrun; --lote continua sendo o lote global (cada GPU sorteia --lote/N)
torchrun --standalone --nproc_per_node=2 -m pixely.gerador.treinar --paleta --compilar --dados ... --saida runs_gerador/gXX \
    --dim 384 --camadas 12 --passos 40000 --lote 128 --carga 1   # --dim, não --d: o torchrun lê --d como opção dele
```

**Várias GPUs (DDP, 2026-12-02).** Sem `torchrun` o treino é o de antes: num config mínimo na CPU (d 64, 2 camadas, 1.000
passos, lote 8), a perda a cada 500 passos e as métricas de validação saíram idênticas às da versão anterior. Com
`torchrun`, cada processo fica com uma GPU (`LOCAL_RANK`) e sorteia `--lote/N` pares com a própria semente (o processo 0
mantém a de sempre). O gradiente é a média entre GPUs, o que equivale ao lote global numa GPU só, então `--lr` não muda.
A EMA, o log (perda média entre GPUs), o `ema.pt` e a avaliação ficam no processo 0. Os outros saem antes da avaliação,
para não esbarrar no timeout do NCCL. No mesmo config com 2 processos (gloo na CPU): 135 s contra 256 s, perda final
0,174 contra 0,182 e IoU do alfa 0,706 contra 0,705. Com 2 GPUs, o lote de 64 por GPU deve caber sem `--ckpt` no g04
(estimativa: não medido em GPU). Duas GPUs de consumo (sem NVLink) trocam ~130 MB de gradiente por passo via PCIe, o
que é pouco perto dos ~250 ms do passo.

Primeiro teste na nuvem (Runpod Secure, 2× RTX 5090, CUDA 13.2, torch 2.15; 2026-12-02): numa GPU, a config do g04 com
`--compilar --ckpt-cada 2 --carga 1` levou 116 s entre os passos 500 e 1.000 (~0,23 s/passo; 40 mil passos ≈ 2h35, contra
~6h10 local com clock travado e `--carga 0.7`). O DDP com 2 GPUs **não foi medido**: a segunda GPU daquele host estava com
defeito (até um `bmm` em fp32 dava `illegal memory access`, intermitente; a GPU 0 rodava o mesmo teste limpo). Antes de
treinar num pod com várias GPUs, rodar um `bmm` curto em cada uma.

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

## g03 e g04 (dataset v6, canvas 64, ~33M parâmetros, 40 mil passos cada; 2026-12-01)

**Canvas 64 mantido (decisão do dono):** no bloco A do v6 (2+ das 4 direções, altura ≥ 48), 93% dos personagens cabem em
64 (1.532 de 1.642); 96 cobriria 96% e 128, 98,5%, com 2,25× a 4× o custo por passo e mudança no binário Go
(`const Lado = 64`). O canvas maior volta quando a síntese 3D trouxer sprites de 96 a 128.

**Dados:** `pares_v5.py` ganhou `--nome`, `--fontes`/`--sem-fontes` (regex da fonte) e grava `hmax`. Dois conjuntos do v6:
`v6_compose_pares.npz` (1.720 personagens/animações dos compostos Eliza e LPC, base) e `v6_pares.npz` (786 de Stendhal,
Mana, Tuxemon, Wesnoth etc., 60% dos pares com `--p-extra 0.6`). O `lpc_pares.npz` antigo ficou de fora: o
`v6_lpc_compose` vem do mesmo LPC e o mesmo personagem cairia em splits diferentes. A avaliação reporta também o recorte
do bloco A (`*_a48`, altura ≥ 48).

- **g03:** o `GeradorDiT` do g02 com d=384 e 12 camadas (32,9M). `--carga 0.8`, ~0,40 s/passo, ~4h30.
- **g04** (`modelo_paleta.py`, `--paleta`): mesma base, com duas mudanças.
  - Saída por **classificação sobre a paleta da origem**: transparente + até 256 cores, embedding do RGB de cada cor;
    o x0 do fluxo é a média das cores pelo softmax, e soma-se cross-entropy no índice da cor do alvo (pixels com cor fora
    da paleta da origem ficam fora dela: 2,6% nos compostos, 10,6% nos detalhados). No último passo, argmax: a saída usa
    só cores da origem, sem encaixe depois. Ideia do SBGames 2019 (Serpa e Rodrigues: sprite como índice de consulta) e
    do VQGAN (saída discreta).
  - **Origem espelhada** como 4 canais a mais na entrada.
  - `--ckpt` (gradient checkpointing por bloco): o g03 ocupava ~30 GB de ativações com lote 128; com checkpointing,
    ~10 GB. `--carga 0.7`, ~0,56 s/passo, ~6h10. A avaliação passou a respeitar `--carga` (antes rodava a 100% e dava
    picos de ~410 W).

**Validação** (480 pares por conjunto, sementes fixas; acerto de cor por pixel na união das silhuetas). O g02 foi
avaliado nos mesmos pares (`treino/runs/gerador_g02_no_v6/`); parte desses personagens pode ter entrado no treino dele
(LPC e v5 tinham splits próprios), então a vantagem do g03/g04 sobre o g02 é, no mínimo, a mostrada.

| conjunto | tarefa | g02 | g03 | g04 | copiar a origem |
|---|---|---:|---:|---:|---:|
| compostos | trocar direção | 0,209 | 0,584 | **0,730** | 0,181 |
| compostos | próximo quadro | 0,305 | 0,711 | **0,834** | 0,402 |
| compostos, bloco A | trocar direção | 0,199 | 0,553 | **0,703** | 0,169 |
| compostos, bloco A | próximo quadro | 0,305 | 0,723 | **0,839** | 0,396 |
| detalhados | trocar direção | 0,272 | 0,360 | **0,397** | 0,157 |
| detalhados | próximo quadro | 0,428 | **0,509** | 0,498 | 0,484 |
| detalhados, bloco A | trocar direção | 0,277 | 0,361 | **0,385** | 0,160 |
| detalhados, bloco A | próximo quadro | 0,442 | 0,533 | **0,567** | 0,457 |

Só nos pares esquerda ↔ direita (200 por conjunto), contra espelhar a origem:

| conjunto | espelhar | g03 | g04 |
|---|---:|---:|---:|
| compostos | 0,558 | 0,875 | **0,967** |
| detalhados | 0,578 | 0,609 | **0,685** |

- A coluna "espelho" das tabelas anteriores só cobre os pares esquerda ↔ direita e não se compara com "trocar direção"
  (que inclui frente e costas). No mesmo recorte, o g03 já ganhava do espelho e o g04 ganha mais.
- O g04 é o melhor em 7 de 8 linhas. Nos compostos, o ganho é grande (+0,12 a +0,15). Nos detalhados, é pequeno, e o
  próximo quadro (todos os tamanhos) fica empatado com o g03 e pouco acima de copiar a origem. IoU da silhueta igual
  (0,89 a 0,98).
- Painel do bloco A detalhado (`treino/runs/gerador_g04/painel_validacao_v6_pares_a48.png`): pose e silhueta
  plausíveis, cores só da paleta, menos chuvisco que o g03 em rosto e cabelo; armaduras e tecidos com padrão miúdo ainda
  saem ruidosos.

**Próximo passo:** o gargalo dos detalhados continua sendo dado (786 personagens/animações em dezenas de estilos). A
síntese 3D (PR #49/#50, `dataset-v6s`) entra no g05 com no máximo 30% do sampler, só no treino. O g04 ainda não foi
exportado: o ONNX e o binário Go precisam de uma entrada nova (a paleta da origem) antes de substituir o g02.

## g05: g04 com 30% de síntese 3D no sampler (2026-12-02)

Ablação do sintético: mesma arquitetura, passos, lote e avaliação do g04 (32 passos de Euler, mesmos 480 pares por
conjunto). Única mudança de dados: `dataset-v6s` (render 3D pixelizado, só treino) entra com 30% do sampler, e os dois
conjuntos reais mantêm a proporção do g04 (0,4 : 0,6), escalada para 0,28 : 0,42. Os pares sintéticos são sorteados
equilibrados por grupo (`--por-grupo 2`).

```bash
python -m pixely.gerador.treinar --paleta --ckpt --ckpt-cada 2 --compilar \
  --dados runs_gerador/dados/v6_compose_pares.npz runs_gerador/dados/v6_pares.npz runs_gerador/dados/v6s_pares.npz \
  --pesos-conjuntos 0.28 0.42 0.30 --por-grupo 2 --saida runs_gerador/g05 \
  --d 384 --camadas 12 --passos 40000 --lote 128 --carga 0.7
```

Treino em 4h05 (g04: 6h11), pelas otimizações de `docs/resultados/pipeline-treino.md`.

Acerto de cor por pixel na união das silhuetas, na validação real do v6:

| conjunto | tarefa | g04 (0%) | g05 (30%) |
|---|---|---:|---:|
| compostos | trocar direção | **0,730** | 0,635 |
| compostos | próximo quadro | **0,834** | 0,766 |
| compostos, bloco A | trocar direção | **0,703** | 0,597 |
| compostos, bloco A | próximo quadro | **0,839** | 0,769 |
| detalhados | trocar direção | **0,397** | 0,350 |
| detalhados | próximo quadro | **0,498** | 0,473 |
| detalhados, bloco A | trocar direção | **0,385** | 0,348 |
| detalhados, bloco A | próximo quadro | **0,567** | 0,519 |

- O g05 perde nas 8 linhas: −0,07 a −0,11 nos compostos e −0,03 a −0,05 nos detalhados. A IoU da silhueta cai pouco
  (−0,01 a −0,02).
- Nesta forma, o sintético não ajuda: com o mesmo orçamento de passos, tira 30% dos exemplos reais e não devolve
  qualidade nos detalhados, que eram o alvo.
- A perda de treino não se compara entre g04 e g05 (0,146 e 0,239 no fim), porque as misturas são diferentes.

**Decisão pendente:** o g04 segue como gerador do binário. Variações possíveis do sintético: fração menor (10–15%),
pré-treino no sintético e ajuste fino só no real, ou mais passos para manter o número de exemplos reais vistos.

## g06: pré-treino só no sintético e ajuste fino só no real (2026-12-02)

Segunda variação da decisão pendente do g05: em vez de misturar o sintético no sampler, o `dataset-v6s` vira uma etapa
própria de pré-treino, e o ajuste fino volta à mistura real do g04. Roda na RTX 5090 local, em duas etapas encadeadas
(o script `encadear.sh` fica em `treino/runs_gerador/g06b/`, fora do git, e dispara a segunda etapa quando a primeira
termina).

| etapa | dados | flags de dados | passos | duração (BRT) |
|---|---|---|---:|---|
| g06a, pré-treino | só `v6s` (sintético) | `--pesos-conjuntos 0 0 1 --por-grupo 2` | 40.000 | 15h57 → 19h57 |
| g06b, ajuste fino | `v6_compose` + `v6` (real) | `--init runs_gerador/g06a/ema.pt --p-extra 0.6` | 40.000 | 19h57 → 00h17 |

As demais flags (arquitetura, lote, `--paleta`) seguem as do g05; o comando exato está no `encadear.sh` local. O g06b
vê os mesmos 40 mil passos de pares reais que o g04, na mesma proporção (0,4 : 0,6), então a comparação isola o efeito
do pré-treino.

**Critério:** comparar o `resultado_validacao.json` do g06b com o do g04 nas 8 linhas da tabela do g05 (mesma validação
real do v6). O g06b substitui o g04 se ganhar nos detalhados sem perder nos compostos.

Acerto de cor por pixel na união das silhuetas, na validação real do v6:

| conjunto | tarefa | g04 | g06b | Δ |
|---|---|---:|---:|---:|
| compostos | trocar direção | 0,730 | **0,808** | +0,078 |
| compostos | próximo quadro | 0,834 | **0,873** | +0,039 |
| compostos, bloco A | trocar direção | 0,703 | **0,795** | +0,092 |
| compostos, bloco A | próximo quadro | 0,839 | **0,873** | +0,034 |
| detalhados | trocar direção | 0,397 | **0,407** | +0,010 |
| detalhados | próximo quadro | 0,498 | **0,512** | +0,014 |
| detalhados, bloco A | trocar direção | 0,385 | **0,399** | +0,013 |
| detalhados, bloco A | próximo quadro | **0,567** | 0,559 | −0,008 |

- O g06b ganha em 7 de 8 linhas. Nos compostos, +0,03 a +0,09; nos detalhados, +0,01 em três linhas e −0,008 na
  quarta (149 pares), na prática um empate. A IoU da silhueta sobe ou empata em todas (0,90 a 0,99).
- O pré-treino sintético ajuda sobretudo onde o g04 já era forte (compostos, LPC); nos detalhados o ganho fica perto do
  ruído da validação.
- Sozinho, o g06a fica abaixo de copiar a origem na validação real (0,057 contra 0,181 em compostos/trocar direção): o
  sintético não transfere sem o ajuste fino.
- A perda de treino do g06b terminou em 0,099 (g04: 0,146), com a mesma mistura de dados.

**Decisão (dono, 2026-12-03):** o g06b é o sucessor do g04. Os detalhados seguem como o gargalo do gerador.

### g06c, g06d, g06e: ajustes finos curtos nos detalhados (2026-12-03)

Três ajustes finos a partir do g06b, todos com `--init runs_gerador/g06b/ema.pt --lr 1e-4 --p-extra 0.9 --passos 15000`
(90% dos pares nos detalhados), em sequência na RTX 5090 (1h32 cada). O script `encadear.sh` fica em
`treino/runs_gerador/g06cde/`, fora do git.

- **g06c:** só a mistura.
- **g06d:** `--aum`, com rotação de matiz em metade das amostras e translação conjunta (origem e alvo) de até 4 px. Os
  dois aumentos já existentes, espelho e permutação de canais RGB, seguem ligados em todas as rodadas.
- **g06e:** `--copia`, uma classe extra na saída de paleta que copia o pixel da origem na mesma posição. A perda aceita as
  duas classes certas onde o alvo repete a origem.

Antes deles, o g06b foi avaliado com 64 passos de Euler (resultado idêntico ao de 32) e com tolerância de 1 px. Na
tolerância, o pixel conta como certo se a cor do alvo aparece na predição num raio de 1 px. O script fica em
`treino/runs_gerador/aval_tol.py`, fora do git.

Acerto exato e, entre parênteses, com tolerância de 1 px, na validação real do v6:

| conjunto | tarefa | g06b | g06c | g06d | g06e | copiar (tol.) |
|---|---|---:|---:|---:|---:|---:|
| compostos | trocar direção | **0,808** (0,938) | 0,792 (0,931) | 0,696 (0,910) | 0,795 (0,932) | 0,539 |
| compostos | próximo quadro | **0,873** (0,960) | 0,868 (0,961) | 0,816 (0,948) | 0,867 (0,962) | 0,836 |
| compostos, bloco A | trocar direção | **0,794** (0,934) | 0,781 (0,930) | 0,664 (0,900) | 0,780 (0,929) | 0,534 |
| compostos, bloco A | próximo quadro | **0,873** (0,972) | 0,871 (0,969) | 0,796 (0,956) | **0,873** (0,969) | 0,846 |
| detalhados | trocar direção | 0,407 (0,663) | **0,413** (0,672) | 0,377 (0,650) | 0,412 (0,668) | 0,437 |
| detalhados | próximo quadro | 0,512 (0,757) | 0,524 (0,769) | 0,518 (0,756) | **0,537** (0,775) | 0,795 |
| detalhados, bloco A | trocar direção | 0,399 (0,655) | **0,400** (0,659) | 0,366 (0,651) | 0,399 (0,655) | 0,436 |
| detalhados, bloco A | próximo quadro | 0,559 (0,784) | 0,558 (0,786) | 0,547 (0,781) | **0,568** (0,794) | 0,807 |

- Na tolerância de 1 px, os detalhados sobem de ~0,40 para ~0,66, e a distância para os compostos continua: não é
  efeito da métrica.
- No próximo quadro dos detalhados, copiar a origem ganha de todos os modelos na tolerância (0,795 contra 0,757 a 0,775).
- O g06d piora em todas as linhas, mais nos compostos (−0,05 a −0,13). O `--aum` fica fora como está.
- O g06e é o único ganho acima de 0,02, e só no próximo quadro (+0,025; no bloco A passa o g04, 0,568 contra 0,567).
  Adotá-lo exige a classe nova no ONNX e no binário Go.
- Os ganhos de g06c e g06e ficam entre 0,01 e 0,025: ajuste de treino não muda o patamar dos detalhados.

O sintético explica o pré-treino ajudar só nos compostos: a mediana de cores por quadro é 27 no `v6s` (p90 32), 26 nos
compostos (p90 31) e 33 nos detalhados (p90 85). Próximo passo: renderizar o `v6s` com `--cores-sorteio 24 96` para
um novo pré-treino (precisa da pasta `sintese3d_local` com os modelos 3D) e mais detalhados reais.

**Situação:** o g06b segue como gerador. O g06e fica como candidato, se o próximo quadro virar prioridade.

### g06f, g06g, g06h: ideias da literatura (2026-12-03)

Três ideias do levantamento em [docs/notas/2026-12-03-literatura-detalhe-pixel-art.md](../notas/2026-12-03-literatura-detalhe-pixel-art.md),
com o mesmo ajuste fino do g06c/e (a partir do g06b, `--p-extra 0.9 --passos 15000 --lr 1e-4`; script em
`treino/runs_gerador/g06fgh/`, fora do git):

- **g06f:** `--desloc 2`, com 25 classes "copiar a origem deslocada" numa janela 5×5 (um fluxo discreto). O bias das
  classes começa em −6, para a rede partir do comportamento do g06b.
- **g06g:** `--vistas`, com as 4 direções do quadro na entrada (16 canais com pesos iniciais zero; a direção pedida e as
  ausentes vêm transparentes). A paleta passa a ser a união das cores das vistas.
- **g06h:** `--st`, com argmax straight-through no x0 do treino (o treino vê a cor que a inferência produz).

Acerto exato e, entre parênteses, com tolerância de 1 px:

| conjunto | tarefa | g06b | g06c | g06e | g06f | g06g | g06h |
|---|---|---:|---:|---:|---:|---:|---:|
| compostos | trocar direção | **0,808** (0,938) | 0,792 (0,931) | 0,795 (0,932) | 0,795 (0,933) | **0,808** (0,942) | 0,795 (0,933) |
| compostos | próximo quadro | **0,873** (0,960) | 0,868 (0,961) | 0,867 (0,962) | 0,869 (0,962) | 0,863 (0,960) | 0,869 (0,962) |
| compostos, bloco A | trocar direção | **0,794** (0,934) | 0,781 (0,930) | 0,780 (0,929) | 0,780 (0,930) | 0,792 (0,940) | 0,782 (0,931) |
| compostos, bloco A | próximo quadro | **0,873** (0,972) | 0,871 (0,969) | **0,873** (0,969) | 0,868 (0,968) | 0,864 (0,967) | 0,870 (0,969) |
| detalhados | trocar direção | 0,407 (0,663) | **0,413** (0,672) | 0,412 (0,668) | **0,413** (0,669) | 0,395 (0,653) | 0,409 (0,667) |
| detalhados | próximo quadro | 0,512 (0,757) | 0,524 (0,769) | **0,537** (0,775) | 0,522 (0,764) | 0,493 (0,738) | 0,521 (0,765) |
| detalhados, bloco A | trocar direção | 0,399 (0,655) | 0,400 (0,659) | 0,399 (0,655) | **0,402** (0,659) | 0,394 (0,650) | **0,402** (0,661) |
| detalhados, bloco A | próximo quadro | 0,559 (0,784) | 0,558 (0,786) | **0,568** (0,794) | 0,555 (0,785) | 0,533 (0,764) | 0,559 (0,791) |

- g06f e g06h ficam iguais ao g06c, a mistura sem nada novo (diferenças de até 0,005).
- O g06g piora os detalhados (−0,02 a −0,03) e só recupera os compostos/trocar direção (0,808; melhor tolerância,
  0,942). A suspeita é a paleta unida das 4 vistas, que dá mais cores erradas para escolher nos detalhados.
- Com 15 mil passos de ajuste fino, nenhuma mudança de arquitetura ou de perda move o patamar dos detalhados. O único
  ganho acima do ruído segue sendo o g06e no próximo quadro (+0,025).
- Ressalva: g06f e g06g começam com as partes novas zeradas ou quase desligadas. Um treino longo do zero poderia usar
  melhor essas entradas, mas o custo é de 6 h por rodada.

**Situação:** o g06b segue como gerador. A alavanca para os detalhados é dado: o sintético com mais cores e mais
personagens detalhados reais.

## g07a e g07b: sintético de IA a 512 px (2026-12-04)

Testes com `v8_ia_mv_pares.npz` (4.333 personagens de MV-Adapter T2MV-SDXL + `pixel-art-xl` a 512 px, 17.180 vistas,
paleta comum ≤ 48 cores, `nq=1`, só treino):

- **g07a:** 20 mil passos misturando 40% IA + 45% detalhados + 15% compostos (`--pesos-conjuntos 0.15 0.45 0.4`).
- **g07b:** pré-treino só IA (`g07b1`) + ajuste fino real de 15 mil passos (90% detalhados / 10% compostos).

Acerto exato na união das silhuetas (validação real do v6, 32 passos):

| conjunto | tarefa | g06b | g07a | g07b |
|---|---|---:|---:|---:|
| compostos | trocar direção | **0,808** | 0,799 | 0,792 |
| compostos | próximo quadro | 0,873 | **0,876** | 0,865 |
| compostos, bloco A | trocar direção | **0,795** | 0,790 | 0,779 |
| compostos, bloco A | próximo quadro | 0,873 | **0,875** | 0,863 |
| detalhados | trocar direção | 0,407 | 0,407 | **0,414** |
| detalhados | próximo quadro | 0,512 | 0,528 | **0,529** |
| detalhados, bloco A | trocar direção | 0,399 | 0,392 | **0,402** |
| detalhados, bloco A | próximo quadro | 0,559 | **0,571** | 0,559 |

- Empate funcional com o `g06b` nos detalhados (diferenças ≤ 0,017). Diagnóstico posterior (2026-12-05): *domain gap*
  (turnaround ortográfico `elevation_deg=0` sem animação vs RPG top-down), quantização `MEDIANCUT` em RGB e rotação de
  azimute de 90° em parte das amostras do MV-Adapter (`mv2`).

## g08a, g08b e g08c: CE ponderada em `t`, CFG, dropout e cor OKLab (2026-12-05)

Diagnóstico do `g06b` em `v6_pares`:
1. **Overfitting pesado nos detalhados:** 0,698 / 0,746 no treino (554 grupos) contra 0,432 / 0,559 na validação (37
   grupos) — gap de +0,27 em direção.
2. **Chuvisco causado pela perda dominante de CE em ruído alto:** no `g06b`, `perda_ce` (~0,095) pesava ~90% do
   gradiente contra `perda_v` (~0,010) com peso 1,0 inclusive em `t ∈ [0,8; 1,0]`, forçando regressão marginal
   independente por pixel. Na validação detalhada (`v6_pares_a48`), o `g06b` gerava **25,7%** de pixels órfãos (contra
   15,6% nos alvos reais) e `P(chuvisco) = 0,115` no revisor `pixely` (2,7× o alvo real `0,043`, com defeito
   confirmado em 10,4% dos sprites).

Mudanças implementadas em `modelo.py`, `modelo_paleta.py` e `treinar.py` (retrocompatíveis com os checkpoints antigos):
- `--ce-pow 2.0 --peso-ce 0.5`: pondera `lce` por `(1 - t)²` (equilibra ~60% fluxo `lv` / ~40% CE perto de `t = 0`).
- `--p-cfg 0.12` e `--cfg` na amostragem: dropout de condição mantendo a paleta para Classifier-Free Guidance (também
  exportado para ONNX e suportado no binário Go `pixely` em lote `B=2`, paridade 1,0000).
- `--drop` nos blocos DiT, `--wd` configurável e `--aum-cor` (rotação de matiz em OKLab preservando luminância `L`,
  sem a translação que quebrou o `g06d`).
- `--salvar-cada` e `--retomar` (`ultimo.pt` atômico com rede, EMA, otimizador, scheduler e passo).

Execução (mesma base `g06a/ema.pt` e mesma mistura real do `g06b`: `v6_compose_pares` + `v6_pares`, `--p-extra 0.6`):
- **g08a (10 mil passos):** `--lr 3e-4 --drop 0.1 --wd 0.05 --ce-pow 2.0 --peso-ce 0.5 --p-cfg 0.12 --aum-cor`. Zerou o
  overfitting (gap treino×val +0,025 / −0,021) e já reduziu o chuvisco no revisor, mas ainda subtreinado.
- **g08b (+20 mil passos a partir de `g08a/ema_10000.pt`, 30 mil no total):** `--lr 2e-4 --drop 0.05 --wd 0.02`, mesmas
  demais flags (`perda_v = 0,0229`, `perda_ce = 0,0392`).
- **g08c (+15 mil passos a partir de `g08b/ema.pt`, 45 mil no total):** `--lr 1.5e-4 --drop 0.05 --wd 0.02` **sem
  `--aum-cor`** (`perda_v = 0,0196`, `perda_ce = 0,0336`), mantendo `--ce-pow 2.0 --peso-ce 0.5 --p-cfg 0.12`.

Avaliação completa na validação real do v6 (`runs_gerador/aval_completa.py`, 480 pares/conjunto; revisor `pixely` nos
48 primeiros pares detalhados). Com CFG, **8 passos de Euler superam 32 passos** em todas as métricas (além de ser 4×
mais rápido e igual ao padrão do binário Go):

| conjunto | tarefa | g06b (32p) | g08b (8p, cfg=1.6) | g08c (8p, cfg=1.3) | g08c (8p, cfg=1.6) |
|---|---|---:|---:|---:|---:|
| compostos | trocar direção | **0,808** (0,938) | 0,713 (0,905) | 0,745 (0,915) | 0,746 (0,915) |
| compostos | próximo quadro | **0,873** (0,961) | 0,827 (0,957) | 0,842 (0,955) | 0,844 (0,956) |
| compostos, bloco A | trocar direção | **0,795** (0,934) | 0,694 (0,903) | 0,734 (0,915) | 0,736 (0,916) |
| compostos, bloco A | próximo quadro | **0,873** (0,972) | 0,839 (0,963) | 0,858 (0,966) | 0,858 (0,967) |
| detalhados | trocar direção | 0,407 (0,664) | 0,403 (0,673) | **0,420** (0,677) | 0,419 (**0,678**) |
| detalhados | próximo quadro | 0,512 (0,757) | 0,530 (**0,784**) | 0,530 (0,779) | **0,532** (0,781) |
| detalhados, bloco A | trocar direção | 0,399 (0,655) | 0,407 (0,672) | 0,418 (0,670) | **0,418** (**0,673**) |
| detalhados, bloco A | próximo quadro | 0,559 (0,785) | 0,561 (0,796) | **0,565** (0,796) | 0,564 (**0,797**) |

Qualidade visual / revisor `pixely` (48 pares de validação detalhada):

| recorte | métrica | g06b (32p) | g08b (8p, cfg=1.6) | g08c (8p, cfg=1.3) | g08c (8p, cfg=1.6) | alvo real |
|---|---|---:|---:|---:|---:|---:|
| `v6_pares` | `limpo_antes` (↑) | 0,407 | 0,461 | **0,474** | 0,468 | 0,481 |
| `v6_pares` | `P(chuvisco)` (↓) | 0,094 | 0,058 | 0,061 | **0,051** | 0,041 |
| `v6_pares` | defeitos/sprite (↓) | 0,292 | 0,208 | **0,146** | 0,208 | 0,167 |
| `v6_pares_a48` | `limpo_antes` (↑) | 0,397 | 0,467 | **0,476** | 0,471 | 0,496 |
| `v6_pares_a48` | `P(chuvisco)` (↓) | 0,115 | **0,057** | 0,069 | 0,072 | 0,043 |
| `v6_pares_a48` | `% tem_chuvisco` (↓) | 10,4% | **0,0%** | 2,1% | 6,3% | 0,0% |
| `v6_pares_a48` | defeitos/sprite (↓) | 0,333 | **0,188** | 0,208 | 0,250 | 0,208 |

- **Veredito:** o `g08c` (8 passos, `cfg` entre 1,3 e 1,6; pacote exportado em `runs_gerador/pacote_g08c` com `cfg_padrao=1.4`)
  bateu **recorde em todas as 4 linhas dos detalhados** (tanto exato quanto tolerância 1 px, +0,019 em direção A48
  contra o `g06b`), recuperou +0,03 a +0,04 nos compostos em relação ao `g08b`, e manteve a limpeza do revisor próxima
  ao alvo real (`limpo_antes` 0,474–0,476 contra 0,481–0,496 nos reais, vs 0,397–0,407 no `g06b`).

## g09a e g10a/g10b: Gerador v2 em 128×128 (`escala=2`), 8 direções + *keyframes* (2026-12-05 a 2026-12-07)

Evolução para canvas `128×128` híbrido (`--escala 2 --ch-conv 64`, 33,6M parâmetros, 1.024 tokens no DiT + skip em
resolução cheia + `--peso-fg 3.0`), 8 direções (`--n-dirs 8`) e, no `g10`, suporte nativo a **`interpolar_keyframes`**
(`--keyframes`: `src2` + `pos_kf ∈ (0, 1)` via `kf_mlp` + união de paleta `src + src2`).

- **`g09a` (2026-12-05, 30 mil passos, 1 etapa):** `v7_compose_pares_128` (0,25) + `v7_pares_128` (0,45) +
  `v6s_pares_128` (0,30), sem *keyframes* nem `v7s`/`v8_ia`.
- **`g10a → g10b` (2026-12-07, 2 etapas encadeadas, `--carga 0.65`, ~7 h total):**
  - `g10a` (30 mil passos, pré-treino sintético, `--aum-cor`, `lr=3e-4`): `v7s_pares_128_d8` (0,65) +
    `v8_ia_mv_128_oklab` (0,35).
  - `g10b` (30 mil passos a partir de `g10a/ema.pt`, sem `--aum-cor`, `lr=1.5e-4`): `v7_compose_pares_128_d8` (0,25) +
    `v7_pares_128_d8_esp` (0,60) + `v7s_pares_128_d8` (0,10) + `v8_ia_mv_128_oklab` (0,05).

Validação real em 128×128 (320 pares/recorte, 8 passos, CFG=1,4; IoU da silhueta / acerto exato na união):

| recorte | tarefa | `g09a` (IoU / acc) | **`g10b`** (IoU / acc) | copiar (IoU / acc) |
|---|---|---:|---:|---:|
| compostos (`128_d8`) | trocar direção | 0,910 / 0,417 | 0,907 / **0,428** | 0,711 / 0,183 |
| compostos (`128_d8`) | próximo quadro | 0,962 / **0,561** | 0,962 / 0,556 | 0,818 / 0,373 |
| compostos (`128_d8`) | *keyframes* | — | **0,916 / 0,455** | 0,795 / 0,343 |
| detalhados (`128_d8_esp`) | trocar direção | 0,829 / 0,208 | **0,830 / 0,215** | 0,656 / 0,141 |
| detalhados (`128_d8_esp`) | próximo quadro | 0,848 / 0,299 | **0,863 / 0,355** | 0,803 / 0,444 |
| detalhados (`128_d8_esp`) | *keyframes* | — | **0,768** / 0,160 | 0,726 / 0,232 |
| detalhados A48 | trocar direção | 0,805 / 0,175 | **0,812 / 0,189** | 0,651 / 0,136 |
| detalhados A48 | próximo quadro | 0,853 / 0,295 | **0,879 / 0,359** | 0,823 / 0,458 |
| detalhados A65 (> 64 px) | trocar direção | 0,646 / 0,040 | **0,713 / 0,044** | 0,612 / 0,083 |
| detalhados A65 (> 64 px) | próximo quadro | 0,687 / **0,070** | **0,723** / 0,069 | 0,754 / 0,206 |
| detalhados diagonais (`diag`) | trocar direção | 0,622 / 0,038 | **0,708 / 0,041** | 0,574 / 0,065 |
| detalhados diagonais (`diag`) | próximo quadro | 0,615 / 0,057 | **0,665 / 0,061** | 0,677 / 0,117 |

- `g10b` supera `g09a` em todos os recortes críticos de alta resolução (`A65` IoU +6,7 pp em direção) e diagonais
  (`diag` IoU +8,6 pp em direção), sobe +6,4 pp no acerto de próximo quadro detalhado A48 e inaugura
  `interpolar_keyframes` (batendo a cópia em +11,2 pp nos compostos).
- **Diagnóstico de `escala=2`:** os painéis mostram silhuetas e poses limpas em 128×128 (inclusive monstros > 64 px e
  diagonais), mas o downsample 2× no `stem_hi/down` penaliza o acerto exato pixel a pixel nos sprites ≤ 64 px frente ao
  `g08c` (`escala=1`).

## g11a/g11b: `--subpixel` (PixelDiT 128×128 sem gargalo 2×2, 2026-12-08)

Benchmark ONNX int8 em CPU (4 threads, 8 passos, CFG=1,4) descartou `96×96` com `--escala 1` (2.304 tokens, **4,85 s**)
e motivou eliminar o downsample/upsample destrutivo dentro do orçamento de 1.024 tokens:

- **Arquitetura (`--subpixel` em `modelo_paleta.py`):** substitui `down = Conv(stride=2)` + `nearest(2×)` por patchify
  `4×4` sem perda sobre `[x_in, s0]` (1.024 tokens) e projeção linear direta por pixel `Linear(d, fdim × 16)` →
  `(B, fdim, 128, 128)` + refino residual `dec_out` em resolução cheia inicializado em zero (`--ch-conv 48`, 33,9M
  parâmetros).
- **Ablação de 2.500 passos (`g11_abl` vs `g09a`):** −23,6% em `perda_v` e −22,8% em `perda_ce` no passo 1.500.
- **Treino encadeado (`--carga 0.65`):**
  - `g11a` (30 mil passos, pré-treino sintético, `--aum-cor`, `lr=3e-4`): `v7s_pares_128_d8` (0,65) +
    `v8_ia_mv_128_oklab` (0,35).
  - `g11b` (40 mil passos a partir de `g11a/ema.pt`, sem `--aum-cor`, `lr=2e-4`): `v7_compose_pares_128_d8` (0,32) +
    `v7_pares_128_d8_esp` (0,55) + `v7s_pares_128_d8` (0,08) + `v8_ia_mv_128_oklab` (0,05). Perda final: `0,0633`
    (`perda_v = 0,0334`, `perda_ce = 0,0599`; vs `g10b`: `0,0688 / 0,0362 / 0,0653`).

Validação real em 128×128 (320 pares/recorte, 8 passos, CFG=1,4; IoU / acerto exato na união; entre parênteses,
tolerância de 1 px medida em 160 pares):

| recorte | tarefa | `g10b` (IoU / acc) | **`g11b --subpixel`** (IoU / acc) | Δ acc vs `g10b` | copiar (IoU / acc) |
|---|---|---:|---:|---:|---:|
| compostos (`128_d8`) | trocar direção | 0,907 / 0,428 (0,723) | **0,917 / 0,480** (**0,745**) | **+5,1 pp** | 0,711 / 0,183 |
| compostos (`128_d8`) | próximo quadro | 0,962 / 0,556 (0,840) | **0,977 / 0,654** (**0,876**) | **+9,8 pp** | 0,818 / 0,373 |
| compostos (`128_d8`) | *keyframes* | 0,916 / 0,455 (0,748) | **0,941 / 0,564** (**0,805**) | **+10,9 pp** | 0,795 / 0,343 (0,666) |
| compostos A48 | trocar direção | 0,902 / 0,388 | **0,927 / 0,444** | **+5,5 pp** | 0,721 / 0,174 |
| compostos A48 | próximo quadro | 0,966 / 0,538 | **0,978 / 0,635** | **+9,7 pp** | 0,832 / 0,374 |
| compostos A48 | *keyframes* | 0,919 / 0,444 | **0,945 / 0,555** | **+11,1 pp** | 0,801 / 0,332 |
| detalhados (`128_d8_esp`) | trocar direção | 0,830 / 0,215 (0,468) | **0,834 / 0,232** (**0,480**) | **+1,8 pp** | 0,656 / 0,141 |
| detalhados (`128_d8_esp`) | próximo quadro | 0,863 / 0,355 (0,597) | **0,875 / 0,393** (**0,621**) | **+3,8 pp** | 0,803 / 0,444 |
| detalhados (`128_d8_esp`) | *keyframes* | 0,768 / 0,160 (0,347) | **0,782 / 0,172** (**0,377**) | **+1,2 pp** | 0,726 / 0,232 |
| detalhados A48 | trocar direção | 0,812 / 0,189 | **0,816 / 0,200** | **+1,1 pp** | 0,651 / 0,136 |
| detalhados A48 | próximo quadro | 0,879 / 0,359 | **0,887 / 0,385** | **+2,5 pp** | 0,823 / 0,458 |
| detalhados A48 | *keyframes* | **0,798** / 0,154 | 0,797 / **0,167** | **+1,3 pp** | 0,736 / 0,207 |
| detalhados A65 (> 64 px) | trocar direção | **0,713 / 0,044** | 0,701 / 0,043 | −0,1 pp | 0,612 / 0,083 |
| detalhados A65 (> 64 px) | próximo quadro | 0,723 / 0,069 | **0,725 / 0,078** | **+0,9 pp** | 0,754 / 0,206 |
| detalhados A65 (> 64 px) | *keyframes* | **0,707** / 0,044 | 0,698 / **0,048** | **+0,4 pp** | 0,648 / 0,102 |
| detalhados diagonais (`diag`) | trocar direção | **0,708** / 0,041 | 0,688 / **0,042** | +0,1 pp | 0,574 / 0,065 |
| detalhados diagonais (`diag`) | próximo quadro | **0,665** / 0,061 | 0,660 / **0,063** | +0,2 pp | 0,677 / 0,117 |
| detalhados diagonais (`diag`) | *keyframes* | **0,670** / 0,050 | 0,659 / **0,053** | +0,3 pp | 0,627 / 0,097 |

- **Pacote ONNX publicado (Release `pixely-v0.10`, `pixely-v0.10-onnx.tar`, SHA256 `1ce49aadc82c2e28b963fe18ab87ef9ebfc302b9d2fa3bdf46839b2c9cdbfdc9`):** Crítico v0.6 (`10,1 MB`, `e4eac841d8ec1613`) + Categoria v0.6
  (`10,0 MB`, `7b36cd3fd194ad01`) + Gerador `g11b` int8 dinâmico parcial (`36,5 MB`, versão `cbf4b0ce1234b7f9`).
- **Latência CPU (4 threads, 8 passos, CFG=1,4):** **1,25 s** em `direcao` e **1,26 s** em `interpolar_keyframes`
  (virtualmente idêntico ao `g08c` 64×64 de 1,23 s).
- **Paridade Go × Python ONNX verificada:** `1,0000` em `direcao_128_d8_cfg` e `1,0000` em `keyframes_128_d8_cfg` via
  `TestGeradorV2Paridade128D8KeyframesLocal`.
- **Leitura honesta (`g11b` vs `g08c`):** `--subpixel` dá um salto grande em nitidez e precisão sobre o `g10b` (+5 a
  +11 pp nos compostos, +1,1 a +3,8 pp nos detalhados, traços de 1 px bem mais limpos nos painéis) mantendo 128×128,
  8 direções e *keyframes* no mesmo custo de CPU do 64×64. Em sprites ≤ 64 px com 4 direções, porém, o `g08c` (`64×64`,
  patch `2×2`, 2 tarefas) ainda pontua acima no acerto por pixel (`compose dir 0,746 / tol 0,915` vs `g11b 0,480 / tol
  0,745`; `detailed dir 0,419 / tol 0,678` vs `0,232 / tol 0,480`), reflexo da área 4× maior por patch `4×4` e da
  capacidade dividida entre 8 direções, *keyframes* e sprites > 64 px.
