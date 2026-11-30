# pixely v0.3: relatório do run

Configuração escolhida pela validação (`varredura/varredura_v03.json`): largura 64, profundidade 4, crítico `whole` em
canvas 64, `--opaque-frac 0.4`, 90 épocas × 32.768 amostras, lote 128, paciência 12, dataset `data_v3` (63.176 de treino).
Melhor época: crítico 78, categoria 34. Treino de ~27 min numa RTX 5090 (bf16, 14 workers), mais ~3 min montando a
validação fixa. A varredura teve 4 runs (~1,5 h de GPU, dois em paralelo).

| run | épocas | opaque_frac | crítico val acc / macro-F1 | val transp. / opaco | categoria val | modo val |
|---|---|---|---|---|---|---|
| of40 | 60 | 0,40 | 0,794 / 0,792 | 0,805 / 0,756 | 0,757 | 0,906 |
| of25 | 60 | 0,25 | 0,800 / 0,797 | 0,815 / 0,749 | 0,780 | 0,913 |
| **of40e90** | 90 | 0,40 | **0,814 / 0,813** | 0,825 / **0,775** | **0,782** | 0,907 |
| of25e90 | 90 | 0,25 | 0,813 / 0,811 | 0,828 / 0,762 | 0,775 | 0,916 |

## 1. Teste do dataset v3 (avaliado uma vez; v0.2 no mesmo teste: `v02_no_teste_v3.json`)

Mesmo conjunto fixo (semente 303) e mesmas corrupções do v0.3 nos dois modelos. O crítico só é avaliado em itens
`pixel_estrito`, com 3 amostras por item (37.710 amostras: 28.080 transparentes e 9.630 opacas).

| tarefa | v0.2 acc / macro-F1 | v0.3 acc / macro-F1 |
|---|---|---|
| crítico (7 classes) | 0,691 / 0,687 | **0,818 / 0,820** |
| crítico: transparente | 0,771 / 0,765 | **0,841 / 0,838** |
| crítico: opaco | 0,458 / 0,434 | **0,753 / 0,734** |
| categoria (10) | 0,591 / 0,449 | **0,818 / 0,710** |
| modo (3, rótulo fraco) | 0,817 / 0,636 | **0,934 / 0,753** |

F1 do crítico por classe (limpo | flat | pillow | bandas | chuvisco | contorno_preto | reamostrado):

| | v0.2 | v0.3 |
|---|---|---|
| transparente | 0,58 / 0,69 / 0,77 / 0,67 / 0,78 / 0,99 / 0,87 | 0,72 / 0,78 / 0,81 / 0,74 / 0,84 / 0,995 / 0,97 |
| opaco | 0,23 / 0,38 / 0,14 / 0,32 / 0,74 / — / 0,80 | 0,60 / 0,59 / 0,86 / 0,44 / 0,94 / — / 0,98 |

`contorno_preto` não é gerado em recorte opaco, então o F1 opaco dessa classe (0,0 no json) só mede falso positivo.
F1 da categoria no v0.3: personagem 0,82 | npc_monstro 0,58 | prop 0,75 | tile 0,95 | efeito 0,43 | ui 0,51 | retrato 0,78 |
cenario 0,69 | animal 0,64 | antropomorfico 0,95.

## 2–3. Cenas opacas do cavaleiro (30 cenas) limpas e corrompidas (`higiene.json`)

| medida | v0.2 | v0.3 |
|---|---|---|
| P(limpo) médio, cena limpa | 0,098 | 0,166 |
| P(reamostrado) médio, cena limpa | 0,012 | 0,016 |
| defeito mais provável na cena limpa | bandas 13, pillow 7, chuvisco 6, flat 4 | **chuvisco 26**, limpo 3, flat 1 |
| P(limpo) médio, sprite transparente limpo do teste (600) | 0,386 | 0,521 |
| P(limpo) médio, item opaco limpo do teste (600) | 0,204 | 0,463 |

AUC limpa × corrompida (30 × 30). Escores: 1 − P(limpo) / P(classe esperada).

| corrupção (classe esperada) | v0.2 | v0.3 |
|---|---|---|
| borrão gaussiano σ=1 (reamostrado) | 1,00 / 1,00 | 1,00 / 1,00 |
| bilinear ×1,5 e volta (reamostrado) | 0,65 / 1,00 | **1,00 / 1,00** |
| JPEG q60 (reamostrado) | 0,01 / 0,99 | **1,00 / 1,00** |
| chuvisco 5% (chuvisco) | 1,00 / 1,00 | 1,00 / 1,00 |
| pillow (pillow) | 0,05 / 0,61 | 0,44 / **1,00** |
| bandas (bandas) | 0,93 / 0,82 | **1,00** / 0,81 |

Probabilidade média da classe esperada na cena corrompida, v0.2 → v0.3: borrão 0,95 → 0,96; bilinear 0,81 → 0,95;
JPEG 0,13 → 0,96; chuvisco 0,88 → 0,95; pillow 0,20 → 0,55; bandas 0,37 → 0,23.

**Leitura:** como detector de regressão de higiene em cena, o v0.3 separa limpa de corrompida em todas as corrupções
(AUC 1,0 no escore da classe esperada, exceto bandas, 0,81). JPEG e bilinear deixaram de passar. Mas o `limpo` em cena
limpa só subiu de 0,10 para 0,17, longe de sprites limpos (0,52) e de tiles opacos limpos do teste (0,46). A maior parte
da massa foi para **chuvisco** (0,42), um falso positivo: as cenas têm vegetação e textura pontilhada que o crítico lê
como ruído. **Meta do item 2 não atingida**. P(reamostrado) ficou ~0, como pedido. Para uso como guarda, compare a
cena com uma referência limpa do mesmo estilo (ou use AUC/limiar por classe) em vez de exigir P(limpo) alto em absoluto.

## 4. Sprites limpos de referência

| | v0.2 limpo / defeito mais alto | v0.3 limpo / defeito mais alto |
|---|---|---|
| fox_v14 | 0,51 / flat 0,20 | **0,67** / pillow 0,15 |
| ref.png (raposa, lida no lugar) | 0,39 / pillow 0,33 | **0,60** / pillow 0,19 |

## 5. Votos do dono (`pixely_votos_v03.json`, só informativo)

Nenhuma classe do v0.3 separa as cenas aprovadas: AUC entre 0,43 e 0,58 (limpo 0,58, p = 0,36), como no v0.2.
