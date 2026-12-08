# Model card: pixely v0.6 (base `v7_critico`, `estilizado` nativo, 0 itens `Other`, 5,7× mais cenas opacas)

## Uso pretendido
O mesmo do v0.5: guarda de higiene e de regras de estilo com mapa por pixel para o revisor em 3 camadas, julgada
relativa ao nível de realismo (`chibi`, `estilizado`, `realista`, `hiper_realista`). **Não** é juiz de gosto.

## O que mudou (v0.5 → v0.6)
- **Dados (`datasets/v7_critico`):** união deduplicada por MD5 de `v7` + `v5` (307.819 itens em 27.879 grupos; 267.140
  treino / 18.804 validação / 21.875 teste; 0 vazamento por grupo). Elimina definitivamente os 53 itens `Other` do
  ContentDB que restavam nos pesos do v0.5 (`checar_licencas.py`: 0 fora da regra).
- **4 níveis nativos de `modo`:** `chibi` (39.799), `estilizado` (128.305), `realista` (133.973) e `hiper_realista`
  (5.742). O condicionamento `cond_de()` usa `estilizado` diretamente sem depender do sorteio sobre `realista`.
- **5,7× mais cenas opacas:** 3.890 cenas opacas (`cenario` 4.068; `opaco=1` 74.859) contra 678 no `v4`.
- **Arquitetura e treino:** mesma CNN de largura 96 e profundidade 4 com cabeça FPN de mapa (5.290.598 parâmetros). 90
  épocas × 65.536 amostras (`best_critic` na época 90; `best_cat` na época 27), 33,6 min na RTX 5090 local com
  `PIXELY_WORKERS=28` (`runs/v06/`).

## Resultados (teste do `v7_critico`, 21.875 sprites, avaliado uma vez)

| medida | v0.5 (teste `v4`) | v0.5 (mesmo teste `v7_critico`) | v0.6 (teste `v7_critico`) |
|---|---|---|---|
| crítico: F1 macro / acerto exato / F1 `limpo` | 0,680 / 0,602 / 0,719 | 0,684 / 0,608 / 0,722 | **0,689 / 0,607 / 0,725** |
| crítico transparentes: acc / F1 macro / F1 `limpo` | 0,593 / 0,664 / 0,710 | 0,601 / 0,670 / 0,712 | **0,601 / 0,676 / 0,716** |
| crítico opacos: acc / F1 macro / F1 `limpo` | 0,633 / 0,685 / 0,754 | 0,631 / 0,675 / 0,755 | 0,627 / **0,679** / **0,755** |
| mapa (validação): mIoU / perda BCE | 0,376 / 0,0228 | — | **0,388 / 0,0219** |
| categoria: acurácia / F1 macro | 0,739 / 0,540 | 0,740 / 0,525 | **0,787 / 0,559** |
| modo: F1 macro (3 níveis no v0.5 × **4 níveis** no v0.6) | 0,661 (3 níveis) | 0,631 (3 comuns, `n=13.803`) | **0,670 (4 níveis)** |

Comparativo pareado (`runs/v06/v05_no_teste_v7_critico.json`, mesmas 65.373 amostras de crítico e 21.875 de categoria):
o `v0.6` supera o `v0.5` no crítico geral (`+0,005` F1 macro; `bandas +0,044`, `preto_puro +0,036`, `flat +0,023`,
`chuvisco +0,022`, `doubles +0,018`), em transparentes (`+0,006`), em opacos (`+0,004`), em categoria (`+0,048` acc /
`+0,034` F1 macro, com `cenario` saltando de `0,085` para `0,408` e `ui` de `0,614` para `0,776`) e em modo (`+0,039` F1
macro mesmo adicionando `estilizado` nativo).

F1 por defeito no teste: `contorno_preto` 0,944 · `alfa_parcial` 0,905 · `grade` 0,874 · `reamostrado` 0,866 ·
`chuvisco` 0,722 · `degraus` 0,685 · `preto_puro` 0,676 (+0,109 vs v0.5) · `pillow` 0,637 · `doubles` 0,592 (+0,048) ·
`rgb_float` 0,532 (+0,031) · `flat` 0,428 · `bandas` 0,405.

F1 por categoria no teste: `antropomorfico` 0,886 · `personagem` 0,846 · `tile` 0,845 · `prop` 0,835 · `ui` 0,776
(+0,195 vs v0.5) · `animal` 0,440 · `cenario` 0,408 (+0,087) · `efeito` 0,227 · `npc_monstro` 0,213 · `retrato` 0,118.

F1 por `modo` (4 níveis nativos) no teste: `chibi` 0,628 · `estilizado` 0,601 · `realista` 0,797 · `hiper_realista`
0,654 (+0,185 vs v0.5). Nota: a cabeça `cat` atingiu menor perda de validação na época 27 (`val_f1_modo` 0,600),
enquanto na época 89 a cabeça de `modo` chegava a `val_f1_modo` 0,704.

## Limitações
- `flat` e `bandas` seguem como os defeitos mais difíceis em composição multirrótulo, especialmente em recortes opacos.
- `retrato` (126 itens) e `npc_monstro` × `animal` mantêm confusão de fronteira na cabeça de categoria.

---

## Histórico: v0.5 (largura 96, crítico multirrótulo + mapa de defeito por pixel; embedding de estilo)

## Uso pretendido
O mesmo do v0.4: guarda de higiene e de regras de estilo, julgada relativa ao nível de realismo. A novidade é dizer
**onde** está cada defeito, com um mapa por pixel na resolução da entrada. É a base do revisor em 3 camadas. **Não** é juiz
de gosto. O gosto aprendido usa embedding DINOv2 (`experiments/avaliacao/gosto/`), não o pixely.

## O que mudou (v0.4 → v0.5)
- **Mapa de defeito por pixel** (`--mapa`): decodificador tipo FPN sobre os 4 blocos (lateral 1×1, soma, ampliação
  nearest) que sai com 12 canais × 64 × 64. O rótulo vem de graça da corrupção sintética: os pixels que cada defeito
  mudou. Perda BCE por pixel somada nos canais, com o mesmo peso da perda do crítico. Treinado junto com o crítico.
- **`grade` recalibrada:** a mistura de cor na fronteira dos blocos passa a ser sempre aplicada (10–25% dos pixels de
  borda). No v0.4, só a duplicação de linhas imitava a irregularidade legítima da arte feita à mão, e a classe saía
  invertida nos sintéticos.
- **Embedding de estilo auto-supervisionado** (`pixely/ssl.py`, `runs/v05/ssl_best.pt`): SimCLR/NT-Xent com aumentações
  que preservam a grade de pixel (fator inteiro, flip, recorte nativo, matiz ±0,08). Recuperação top-1 de 0,87 na
  validação. **Não** serviu para o gosto (AUC 0,46): aprendeu sobretudo paleta.
- 5.290.213 parâmetros. 90 épocas (melhor crítico na 86), ~2h numa RTX 5090 limitada a 400 W, junto com o SSL.

## Resultados (teste do v4, avaliado uma vez)

| medida | v0.4 | v0.5 |
|---|---|---|
| crítico: F1 macro / acerto exato / F1 `limpo` | 0,674 / 0,593 / 0,713 | **0,680 / 0,602 / 0,719** |
| F1 macro em transparentes × opacos | 0,664 × 0,656 | 0,664 × **0,685** |
| categoria / modo | 0,757 / 0,860 | 0,739 / 0,862 |

F1 por defeito no teste: `contorno_preto` 0,94 · `alfa_parcial` 0,94 · `reamostrado` 0,89 · `grade` 0,86 · `pillow` 0,69 ·
`chuvisco` 0,69 · `degraus` 0,66 · `preto_puro` 0,57 · `doubles` 0,54 · `rgb_float` 0,50 · `flat` 0,45 · `bandas` 0,44.
As classes mais fracas do v0.4 subiram (`bandas`, `flat`, `rgb_float`). `degraus` e `doubles` caíram um pouco: são
defeitos de 1 px que disputam capacidade com a cabeça do mapa.

**Mapa (validação, IoU por defeito presente):** mIoU 0,38. Os melhores são `reamostrado` 0,87, `contorno_preto` 0,72,
`alfa_parcial` 0,71, `grade` 0,43, `preto_puro` 0,41 e `pillow` 0,37. Os defeitos esparsos de 1 px ainda são fracos:
`chuvisco` 0,19, `flat` 0,10, `doubles` 0,10, `degraus` 0,06.

**Gerado × feito à mão** (`avaliar_sinteticos.py`, 1.000 de cada; agora com três geradores: atlas e azygod de Krea e
pixelgpt, um modelo tipo GPT, este sem licença, só para avaliação local):

| AUC (sintético > real) | atlas | azygod | pixelgpt |
|---|---|---|---|
| `limpo` (invertido: menor no gerado) | 0,21 | 0,47 | **0,09** |
| `contorno_preto` | **0,93** | 0,71 | 0,64 |
| `grade` | 0,53 (v0.4: 0,37) | 0,46 (v0.4: 0,34) | **0,74** (v0.4: 0,64) |

## Limitações
- O mapa ainda não localiza bem defeito esparso de 1 px (doubles, degraus, chuvisco).
- `bandas`, `flat` e `rgb_float` continuam as classes mais fracas.
- O embedding SSL não captura gosto. Para gosto, use DINOv2 (`experiments/avaliacao/gosto/dino.py`).

---

## Histórico: v0.4 (largura 96, profundidade 4, crítico multirrótulo condicionado ao realismo)

### Uso pretendido
Guarda de higiene e de regras de estilo para a skill `pixel-artist`, em sprites, tiles e cenas. Aponta 12 defeitos, que
podem aparecer juntos, e julga cada um **relativo ao nível de realismo pedido à skill** (`--realismo chibi | estilizado |
realista | hiper_realista`). Também dá categoria e modo. **Não** é juiz de gosto (ver "Gosto" abaixo) e **não** é gerador.
O modelo é pequeno (5,2M parâmetros) e roda em CPU: é um auxiliar do LLM, não o substitui.

### O que mudou (v0.3 → v0.4)
- **Dados:** `data_v4`, com 248.542 itens contra 89.813 do v3 (`data_v4/DATASHEET.md`, `data_v4/FONTES_V4.md`). Entram
  +58.209 itens de 475 add-ons do servidor oficial do Wesnoth e +49.118 do ContentDB do Luanti, e o pool do v3 volta
  sem os limites de mistura. A regra animal + antropomórfico ≥ 25% passou da seleção para o sampler do treino
  (`--aa-min 0.25`), com peso 1/√(tamanho da fonte ou do pacote) (`--fonte-pow 0.5`).
- **Regras da skill como classes** (§6 do `SKILL.md`; `--defeitos v4`): `doubles` (traço de 1 px engrossado em L),
  `degraus` (degraus irregulares na silhueta), `alfa_parcial` (alfa intermediário, halo), `rgb_float` (ajuste
  multiplicativo em float, cores fora da rampa), `preto_puro` (sombra em preto puro) e `grade` (grade de pixel
  desalinhada, típica do pseudo pixel art de geradores de difusão).
- **Multirrótulo** (`--multi`): sigmoide por defeito, com até 3 defeitos sorteados por amostra (0: 25%, 1: 45%, 2: 22%,
  3: 8%). P(`limpo`) = P(nenhum defeito). A perda é BCE **somada** nas classes: com a média, a perda do crítico ficava
  ~4× menor que a de categoria, e o backbone aprendia só categoria (1ª rodada, F1 0,11 na época 15).
- **Condicionamento por realismo** (FiLM no último bloco): `contorno_preto` só é defeito a partir de `estilizado`, e
  `bandas` só em `realista` e `hiper_realista` (§6). Com contorno preto uniforme num sprite de teste, P(`contorno_preto`)
  fica em 0,02 com `chibi` e em 0,94 com os outros níveis (sprite original: 0,04).
- Largura 96 (5.246.617 parâmetros). A largura 64 (2.336.537) ficou subajustada: F1 de treino 0,613 contra 0,606 na
  validação. Na 96, o F1 macro de validação foi 0,661 contra 0,606. Época 84 de 90, 65.536 amostras por época, ~60 min
  numa RTX 5090.

### Resultados (teste do v4, avaliado uma vez)

| medida | valor |
|---|---|
| crítico: F1 macro / acerto exato do vetor / F1 `limpo` | **0,674** / 0,593 / 0,713 |
| crítico: F1 macro em transparentes × opacos | 0,664 × 0,656 (v0.3: 0,84 × 0,73) |
| categoria: acurácia / F1 macro | 0,757 / 0,518 |
| modo: acurácia | 0,860 |

F1 por defeito no teste: `contorno_preto` 0,94 · `alfa_parcial` 0,91 · `reamostrado` 0,88 · `grade` 0,84 · `degraus`
0,72 · `chuvisco` 0,71 · `pillow` 0,70 · `preto_puro` 0,59 · `doubles` 0,57 · `rgb_float` 0,43 · `flat` 0,42 · `bandas` 0,38.
Os números do v0.3 vêm de outra tarefa (um defeito por amostra) e de outro teste, então não são comparáveis linha a linha.
Itens do teste do v3 podem estar no treino do v4 (split refeito para os grupos novos).

**Pseudo pixel art** (`avaliar_sinteticos.py`; 1.000 sprites gerados por difusão, de `Angais/pixel-art-atlas-1.4m` e
`azygod/pixelart-172k`, contra 1.000 reais; só avaliação, porque a licença é incerta): P(`limpo`) separa feito à mão de
gerado com AUC de 0,67 (v0.3: 0,73), e `contorno_preto` com 0,83 (os gerados usam mais contorno preto uniforme). A classe
`grade` sai invertida (0,36): a arte feita à mão tem degraus e linhas irregulares de propósito, e os sintéticos foram
encaixados na grade por construção. `grade` mede desalinhamento sintético, não "parecer gerado".

**Gosto:** a regressão logística sobre as features do v0.4, validada deixando um lote de fora, não separa os 66 votos do
dono (AUC 0,44, p = 0,75 por permutação dentro de cada lote), assim como no v0.3 (0,39). O gosto passa a ser medido com
voto cego em 4 níveis (`experiments/avaliacao/gosto/`).

### Limitações
- `bandas`, `flat` e `rgb_float` são fracos quando misturados a outros defeitos. O `rgb_float` sutil parece variação
  de luz.
- Cena opaca real continua com 678 itens. O equilíbrio opaco × transparente melhorou sobretudo com tiles e texturas.
- Rótulos de categoria do ContentDB vêm de heurística por nome de arquivo (ruído prop × ui × tile).
- `grade` acusa irregularidade legítima de arte feita à mão; calibrar no v0.5.
- `modo` continua rótulo fraco por fonte.

### Próximos passos (v0.5)
Mapa de defeito por pixel, pré-treino auto-supervisionado (embedding de estilo para o gosto), especialistas sprite / tile
/ cena (só se superarem o generalista), revisor em 3 camadas (`pixely/revisor.py`) e gerador pequeno ajustado com o
crítico e o gosto como recompensa.

---

## Histórico: v0.3 (largura 64, profundidade 4, crítico compatível com opaco)

### Uso pretendido
Guarda de higiene local para a skill `pixel-artist`, em sprites transparentes **e** em imagens opacas (cenas, tiles,
fundos). Aponta reamostragem, desfoque, JPEG, chuvisco, pillow shading, bandas, sombreamento chapado e contorno preto
uniforme, e dá categoria e modo. **Não** é juiz de gosto: nas 30 cenas do cavaleiro nenhuma classe acompanha o voto do
dono. **Não** é gerador.

### Arquitetura
A mesma do v0.2: CNN de 4 blocos, 2.332.692 parâmetros, cabeças de crítico, categoria e modo, e checkpoint por cabeça
(`runs/v03/best_critic.pt`, época 78; `runs/v03/best_cat.pt`, época 34). Entrada RGBA, com transparente = 0 (um
recorte opaco tem alfa todo 1, então o modelo vê a opacidade sem flag extra).

### O que mudou no treino (v0.2 → v0.3)
- **Dados:** `data_v3` (89.813 itens; 21.406 opacos; ver `data_v3/DATASHEET.md`) no lugar de `data_v2`.
- **Exemplos do crítico:** só itens `pixel_estrito`. Os 1.530 sprites pintados/renderizados do v2 continuam na
  categoria, mas deixam de servir de exemplo `limpo`.
- **Recorte antes da corrupção:** imagem maior que o canvas vira um recorte 64×64 em escala nativa (posição sorteada
  se opaca) e só depois é corrompida. Tile opaco menor que o canvas é repetido em grade até cobrir 64×64 (80% das vezes).
- **`--opaque-frac 0.4`:** 40% das amostras do crítico vêm de itens opacos.
- **Corrupções compatíveis com opaco** (`corrupt.py`): o pillow usa a distância à borda de cada região de material
  (não à borda do recorte), e o contorno preto não é sorteado em recorte opaco. O `reamostrado` cobre bilinear não
  inteiro, desfoque gaussiano, JPEG (q30–85) e redução bicúbica.
- **Inferência** (`predict.py`): desfaz ampliação inteira (`native_scale`), cobre imagens grandes com janelas 64×64 em
  escala nativa (passo 32) e agrega pela média; `defeitos_max` traz o máximo entre janelas.
- 90 épocas × 32.768 amostras (v0.2: 60 × 16.384), paciência 12. O resto igual ao v0.2 (AdamW 2e-3, cosseno, bf16).
  Cerca de 27 min numa RTX 5090.

### Resultados (teste do v3, avaliado uma vez; v0.2 no mesmo teste)

| tarefa | v0.2 | v0.3 |
|---|---|---|
| crítico acc / macro-F1 | 0,691 / 0,687 | **0,818 / 0,820** |
| crítico em transparentes | 0,771 / 0,765 | **0,841 / 0,838** |
| crítico em opacos | 0,458 / 0,434 | **0,753 / 0,734** |
| categoria acc / macro-F1 | 0,591 / 0,449 | **0,818 / 0,710** |
| modo acc / macro-F1 | 0,817 / 0,636 | **0,934 / 0,753** |

F1 do `limpo`: transparente 0,58 → 0,72, opaco 0,23 → 0,60. Por classe e por opacidade: `runs/v03/RELATORIO.md`.
No teste do próprio v2, o v0.2 dava crítico 0,858. O teste do v3 é mais difícil (opacos e `reamostrado` mais amplo).

**Cenas do cavaleiro (30, limpas e corrompidas)**: P(limpo) médio na cena limpa 0,098 → 0,166; P(reamostrado) 0,012 → 0,016.
AUC limpa × corrompida pela classe esperada: borrão, bilinear, JPEG, chuvisco e pillow = 1,00; bandas 0,81 (v0.2: JPEG
detectado só pela classe, pillow 0,61). **Raposa:** fox_v14 limpo 0,51 → 0,67; ref.png limpo 0,39 → 0,60 (pillow 0,33 → 0,19).

### Limitações
- **Cena limpa ainda não parece "limpa"**: P(limpo) 0,17 contra 0,52 em sprite limpo e 0,46 em tile opaco limpo do teste.
  Em 26 das 30 cenas o defeito mais provável é `chuvisco` (P 0,42): vegetação e textura pontilhada são lidas como ruído.
  Use o crítico como **detector de regressão**: compare com uma versão limpa ou com o lote, ou use limiar por classe
  (reamostrado, pillow). Não exija P(limpo) alto em absoluto em cena.
- O opaco de treino é sobretudo tile (16.904). Cena/fundo de verdade são só 678 itens, e mapas renderizados só vêm do
  Tuxemon.
- `bandas` em opaco segue fraco (F1 0,44), e bandas em cena tem AUC 0,81.
- Categoria: `efeito` (0,43), `ui` (0,51) e `npc_monstro` (0,58) são as classes fracas, com ruído de rótulo por nome de pasta
  nos pacotes do OpenGameArt. `hiper_realista` segue não confiável (F1 0,38).
- Antropomórficos: 73% são personagens compostos do LPC (10 tipos de cabeça).

### Próximos passos
1. Mais cena opaca real (mapas abertos renderizados de outros jogos com tilesets livres) e corrupção de chuvisco que
   respeite textura (só pixel isolado de luminância destoante), para baixar o falso chuvisco em cena.
2. Calibrar limiares por classe para o uso como guarda (falso positivo × detecção) nas cenas da skill.

---

## Histórico: v0.2 (largura 64, profundidade 4, dataset v2)

### Uso pretendido
Verificador local de estilo, categoria e modo para a skill `pixel-artist`: pontuar sprites gerados (por exemplo, no loop
gerador × discriminador) e apontar o tipo de defeito. **Não** é gerador de imagens.

### Arquitetura
CNN de 4 blocos (conv3×3+BN+ReLU ×2, max-pool entre blocos; campo receptivo ~61 px), pooling global, dropout 0,3 e três
cabeças lineares (crítico, categoria, modo). 2.332.692 parâmetros. Entrada RGBA normalizada (transparente = 0).
- **Crítico:** sprite inteiro em escala **nativa** num canvas 64×64 (sem reamostrar); sprites maiores viram recortes 64×64
  (na inferência, janelas com passo 32 e média). No v0.1 era um recorte 32×32.
- **Categoria e modo:** sprite encaixado em 64×64 por fator inteiro.
- Checkpoint **por cabeça**: `runs/v02/best_critic.pt` (época 48) e `runs/v02/best_cat.pt` (época 37; inclui a cabeça
  de modo). Categorias, modos e configuração ficam gravados no checkpoint.

### Dados
Dataset pixely v2: 15.838 sprites com licença aberta, 2.855 grupos; split por grupo: treino 11.111, validação 2.510,
teste 2.217. 10 categorias (as 8 do v1 + `animal` e `antropomorfico`) e 3 modos. Ver `data_v2/DATASHEET.md`.

### Treino
AdamW (lr 2e-3, wd 5e-4), cosseno com warmup, label smoothing 0,05, pesos de classe na categoria e no modo, modo com
peso 0,3 na perda, gradient clipping 2,0, lote 128, até 60 épocas × 16.384 amostras geradas, early stopping por cabeça
(paciência 10). RTX 5090 (bf16), 28 workers gerando corrupções na CPU; ~3–5 min por run.

### Resultados (teste, avaliado uma vez)

| Tarefa | Acurácia | Macro-F1 | v0.1 no mesmo teste |
|---|---|---|---|
| Crítico (7 classes) | **0.858** | **0.853** | 0.439 / 0.426 |
| Categoria (10 classes) | **0.742** | **0.785** | 0.483 / 0.633 (só 8 classes) |
| Modo (3 classes, rótulo fraco) | 0.931 | 0.786 | — |

F1 por classe — crítico: limpo 0.69 | **flat 0.78** | **pillow 0.86** | **bandas 0.79** | chuvisco 0.87 | contorno_preto 0.99 | reamostrado 0.98
(v0.1 no teste do v2: flat 0.22 | pillow 0.36 | bandas 0.48). Meta do v2 (F1 ≥ 0,5 em flat, pillow e bandas): **atingida**.

F1 por classe — categoria: personagem 0.75 | npc_monstro 0.59 | prop 0.76 | tile 0.92 | efeito 0.80 | ui 0.79 | retrato 0.77 | cenario 0.88 | **animal 0.71** | **antropomorfico 0.89**.

F1 por classe — modo: chibi 0.94 | realista 0.96 | hiper_realista 0.46.

O v0.1 foi avaliado no teste do v2 com `eval_test.py --v01`: grupos do v1 mantêm o split do v1, então não há vazamento.
As categorias novas ficam de fora da conta do v0.1.

**Validação × teste na categoria:** acurácia 0.633 na validação e 0.742 no teste. Os splits são por grupo, e a
validação ficou com grupos mais difíceis (mais `animal`/`npc_monstro` ambíguos dos add-ons). Trate a diferença como
variância de split: a estimativa honesta da categoria está entre esses dois números.

### Seleção (validação)

Exploração da entrada do crítico (dataset v2 antes das fontes extras, 8.109 sprites, largura 32, 60 épocas × 8.192):

| entrada do crítico | crítico val | categoria val | observação |
|---|---|---|---|
| recorte 32×32 (v0.1) | 0.642 | 0.676 | |
| inteiro 64, prof. 3 | 0.790 | 0.752 | |
| inteiro 64, prof. 4 | 0.796 | 0.766 | |
| inteiro 128, prof. 4 | 0.419 | 0.531 | instável: melhor época 5 do crítico; descartado |
| inteiro 128, prof. 4, tile+cenario juntos | 0.185 | 0.407 | idem; a junção não foi avaliada numa config estável |

Regularização da categoria (inteiro 64, prof. 3): dropout 0,5 → val 0.743; + wd 2e-3 e smoothing 0,1 → 0.743 (contra 0.752
sem): **não ajudou**. Um terceiro run (wd 5e-3) falhou porque o dataset estava sendo reconstruído; não foi repetido.

Varredura final no v2 completo (inteiro 64, 60 épocas × 16.384, paciência 10):

| run | parâmetros | treino | crítico treino / val | categoria treino / val | modo val (baseline) | diagnóstico |
|---|---|---|---|---|---|---|
| w16 | 73.748 | 11.111 | 0.82 / 0.78 | 0.83 / 0.56 | 0.83 (0.79) | crítico ok (gap 0.04); categoria overfitting (0.28) |
| w32 | 290.324 | 11.111 | 0.87 / 0.81 | 0.87 / 0.62 | 0.86 | crítico gap 0.06; categoria overfitting (0.25) |
| w64 | 1.152.020 | 11.111 | 0.85 / 0.82 | 0.85 / 0.57 | 0.86 | crítico ok (0.03); categoria overfitting (0.29) |
| **w64 prof. 4** | 2.332.692 | 11.111 | 0.90 / **0.85** | 1.00 / **0.63** | 0.90 | crítico gap 0.06; categoria overfitting (0.37) |
| w96 | 2.585.108 | 11.111 | 0.87 / 0.83 | 0.96 / 0.64 | 0.86 | crítico ok (0.04); categoria overfitting (0.32) |
| w64, 25% dos grupos | 1.152.020 | 2.321 | 0.88 / 0.81 | 1.00 / 0.60 | 0.86 | |
| w64, 50% dos grupos | 1.152.020 | 5.793 | 0.87 / 0.82 | 0.90 / 0.57 | 0.87 | |

### Diagnóstico
- **Crítico: resolvido o gargalo do v0.1.** Ver o sprite inteiro em escala nativa levou a validação de 0.64 (recorte 32)
  para 0.79–0.85. O gap treino−val é pequeno (0.03–0.06) e a curva de aprendizado está plana (25% → 100% dos dados: 0.81 →
  0.82): mais capacidade/profundidade ajuda mais que mais dados.
- **Categoria: overfitting forte e quase insensível a dados.** Gap 0.25–0.37; 25% → 100% dos dados não melhorou a validação.
  O limite parece ser a **definição das classes**, não a quantidade: na validação, 38% de `animal` vai para `npc_monstro`
  e 20–26% de `antropomorfico` vai para `personagem`/`npc_monstro` (criaturas animalescas de jogos de fantasia ficam na
  fronteira). Regularização clássica não ajudou.
- **Modo:** a acurácia (0.90 val) fica perto do baseline majoritário (0.79) porque `realista` é 78% dos dados; o macro-F1
  (0.80 val) mostra que chibi × realista é aprendido. `hiper_realista` (F1 0.46 no teste) não é confiável: rótulo fraco,
  quase só unidades montadas do Wesnoth.

### Limitações
- Corrupções sintéticas aproximam os defeitos reais; `limpo` ainda é a classe mais fraca do crítico (F1 0.69): o modelo
  às vezes acusa defeito em sprite limpo.
- Sprites maiores que 64 px são avaliados por janelas; defeitos de forma em escala maior que a janela podem passar.
- 63% do dataset é Wesnoth: estilo 3/4 de hexágono domina. Estilo chibi de alta resolução (como a raposa) continua raro.
- Pesos em JSON (`pixely_weights.json`, 102 MB) não estão versionados; gere com `train.py` ou publique como asset de Release.

### Próximos passos
1. Categoria: revisar a fronteira `animal` × `npc_monstro` e `antropomorfico` × `personagem` (critério escrito + revisão
   por grupo), em vez de mais dados ou regularização.
2. `hiper_realista`: rotular por item com critério da skill, ou retirar o eixo até haver dados.
3. Crítico: testar profundidade 4 com largura 96 e canvas 128 com LR menor (o 128 divergiu com lr 2e-3).
4. Usar o v0.2 como segundo verificador da raposa (pendências da v12).

---

### Histórico: v0.1 (largura 32, profundidade 3, dataset v1)
Teste do v1: crítico 0.464 (macro-F1 0.439), categoria 0.787 (0.780). Pesos em `runs/w32/best.pt`. Diagnóstico da época:
crítico em underfitting por ver só recortes 32×32; categoria em overfitting (gap 0.14–0.17).
