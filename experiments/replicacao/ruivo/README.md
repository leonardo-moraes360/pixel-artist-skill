# Experimento: replicação do ruivo

Replicação de uma referência mandada pelo dono (rapaz ruivo de cabelo espetado, camisa branca de mangas dobradas, faixas vermelhas cruzadas no peito, cinto-faixa laranja/vermelho com pontas caídas, calça verde-escura larga presa sobre as botas por punhos listrados, mão esquerda no bolso, 3/4 em pé). O sprite sai de um gerador paramétrico (sólidos, campo de sombra, cota de tons, detalhes, contorno). Nenhum pixel vem da referência.

**A referência não está no repositório.** É uma imagem de licença desconhecida, provavelmente gerada por IA (JPEG 576×1024, grade regular de 8 px), e serviu só como alvo de estilo. A versão nativa limpa (blocos de 8 px alinhados à grade, mediana do miolo 4×4 de cada bloco, k-means para 40 cores, fundo branco ligado à borda tornado transparente) fica fora do git. Para reproduzir as medidas, gere-a e rode `ficha.py` para obter o `ref_mat.npy`. Para gerar os sprites não precisa dela: as cotas de tons por peça já estão nos params.

```bash
PY="pixely/.venv/bin/python -I"
$PY experiments/replicacao/ruivo/scripts/ruivo.py gerar experiments/replicacao/ruivo/params/v6_params.json saida.png        # sprite final
$PY experiments/replicacao/ruivo/scripts/rodada.py params.json saida.png ref_nativa.png ref_mat.npy ml/disc_r1.json  # medir tudo
```

| Arquivo | Conteúdo |
| --- | --- |
| `scripts/ruivo.py` | gerador: peças (polígonos + sólido `cyl`/`ell`/`flat`/`cabeca`), seção transversal medida na máscara, oclusão e sombra projetada por peças da frente, cota de tons por posto do campo, deslocamento de tom na rampa ordenada por luminância, dobras, linhas internas, mechas, cabeça Loomis, contorno seletivo; `medir-cotas` grava nos params a distribuição de tons de cada peça |
| `scripts/ficha.py` | ficha medida e mapa de material da referência (família de cor + zonas do corpo) |
| `scripts/score.py`, `checks.py`, `zoom.py` | erro por região após redução 4×, IoU por material; checks da §8.4; ampliação lado a lado |
| `scripts/fit.py` | ajuste de vértices (±2–3 px) contra o mapa de material da referência, com penalidade por buraco |
| `scripts/disc.py` | discriminador da referência (patches 8×8, regressão logística, validação em blocos 16×16 em xadrez) |
| `scripts/greedy.py`, `rodada.py` | seleção gulosa com o critério dos dois verificadores; uma rodada completa (gera, score, checks, discriminador, pixely v0.3) |
| `scripts/painel.py` | painel de montagem da skill 0.11.0 (cabeça e ombro, braço e mão, perna e joelho, pé) ×4, com as camadas de construção (Loomis, eixos) e de fluxo |
| `params/vN_params.json` | parâmetros de cada versão (final: `v6_params.json`) |
| `saidas/` | `ruivo_v1..v6.png` (nativo 72×128), `_checks.png` (cor / silhueta / cinza), `_parts.npy` (mapa de peças), `comparativo_v1_v6.png`, `ruivo_v6_montagem.png` (v5 \| v6 \| construção \| fluxo) |
| `ml/disc_r1.json`, `disc_r3.json`, `disc_r6.json` | discriminador treinado com falsos = v1 + corrupções da ref; retreinado com v1–v3 e com v1–v6 |
| `skill-feedback.jsonl` | uma linha por rodada (formato de `experiments/replicacao/raposa`) |

## Parâmetros e ficha (medida por código)

`realismo=realista · res=alta (126 px em pé, cabeça 18 px, 7 cabeças) · enquadramento=sprite · complexidade=personagem média · tipo=2D 3/4 · paleta=referência (40 cores) · criatividade=baixa`

- **Paleta**: 40 cores, todas da referência; o sprite final usa as 40 e não tem nenhum pixel fora da paleta. Rampas por material, da luz para a sombra:
  - cabelo: (239,74,48) → (183,36,39) → (141,29,46) → (113,20,43) → (89,16,35);
  - pele: (252,214,181) → (238,156,140) → (227,120,111) → (196,82,89);
  - camisa: (252,254,226) → (241,214,202) → (210,174,173) → (191,146,155) → (176,122,137) → (73,35,67). O hue-shift vai para o malva: a manga esquerda inteira fica nos tons malva;
  - faixa: (234,57,45) → (208,39,47) → (141,29,46) → (113,20,43) → (81,28,49);
  - cinto: (247,169,110) e (251,157,87), com vermelho (234,57,45);
  - calça: (47,93,96) e (49,81,92) na perna clara, (34,43,66) na escura, (39,21,38) nas dobras;
  - bota: (87,53,65) → (50,38,61) → (24,16,32).

  O menor degrau é 1 em quase todas as rampas: são tons quase iguais deixados pelo JPEG e pelo k-means.
- **Luz** (média por metade de cada material): luz de cima, um pouco à direita. Cabelo: cima 97 × baixo 70, esquerda 84 × direita 82. Camisa: 208 × 178 e 186 × 199. Calça: direita 58 × esquerda 44. O rosto foge à regra: fica mais claro à esquerda, e a v4 declarou para ele uma luz própria.
- **Contorno**: seletivo e colorido. A borda é escura (L < 50) em 67% dos pixels à esquerda, à direita e embaixo, e em 47% em cima: o topo do cabelo não tem contorno. Cores: (16,12,24) na maior parte, vermelho-escuro (113,20,43) e (89,16,35) no cabelo e na faixa, malva (73,35,67) na camisa. Cantos em L: 2,7% da borda.
- **Pixel**: personagem de 51×126 px. 394 pixels isolados (11% da silhueta): estilo rico, com pixel solto como textura. Sem dithering regular. Cinto em xadrez laranja/vermelho, punhos com listras vermelhas e claras em tijolinho.
- **Proporção**: crânio de y 5 a 7 até o queixo em y 23 (cabeça de 18 px com o volume do cabelo). Olhos em y 15, base do nariz em y 19, boca em y 21. Ombros de 16 a 61 px, uma camisa larga com cerca de 2,5 cabeças.
- **Cabeça** (Loomis, a partir da v4): uma rotação declarada, com giro de 22° para a esquerda do observador, inclinação 0° e torção 0°. Esfera do crânio com centro em (33,5; 13) e raio 8; mandíbula com fator 1,25. Olhos a ±26° de longitude e 12° de latitude, nariz a 37°, boca a 55°.
- **Generalizável**: rampas com hue-shift para o malva, contorno colorido por material, luz de cima, textura de mechas. **Específico**: o personagem, o figurino e a pose. Tudo isso fica no experimento e não vai para a skill.

## Evolução

Erro por região: erro médio de cor após redução 4×, sobre fundo preto. P(real) é a média nos blocos de validação: r1 foi treinado com a v1 e as corrupções da referência, r3 com v1–v3 e r6 com v1–v6. A referência marca 0,72, 0,71 e 0,71. O pixely é o v0.3 (`runs/v03`), lido de forma relativa; a referência marca limpo 0,12, flat 0,26, pillow 0,13, bandas 0,46 e chuvisco 0,013.

| Versão | Skill | Cabeça | Tronco | Braços | Calça | Botas | Média | IoU | P r1 / r3 / r6 | pixely limpo · flat · pillow · bandas · chuvisco | Mudança |
|---|---|---|---|---|---|---|---|---|---|---|---|
| v1 | 0.10.0 | 21,9 | 33,4 | 39,1 | 22,0 | 11,2 | 25,5 | 0,856 | 0,261 / 0,194 / 0,188 | 0,507 · 0,207 · 0,040 · 0,234 · 0,003 | formas a olho, sólidos, cota de tons |
| v2 | 0.10.0 | 18,9 | 28,9 | 23,2 | 13,3 | 5,5 | 18,0 | 0,912 | 0,357 / 0,251 / 0,223 | 0,693 · 0,046 · 0,124 · 0,126 · 0,002 | geometria antes de tom: vértices ajustados contra o mapa de material, sem buracos |
| v3 | 0.10.0 | 18,7 | 22,7 | 15,3 | 14,0 | 5,5 | 15,2 | 0,912 | 0,417 / 0,305 / 0,271 | 0,709 · 0,038 · 0,132 · 0,111 · 0,001 | alças no lugar medido (Λ a partir da gola) com seção cilíndrica, linha interna do antebraço e do tronco contra a manga, cinto com gradiente, dobras da manga esquerda |
| v4 | **0.11.0** | 14,8 | 23,8 | 16,6 | 14,0 | 5,5 | 14,9 | 0,917 | 0,440 / 0,343 / 0,307 | 0,721 · 0,044 · 0,117 · 0,103 · 0,003 | cabeça Loomis (superfície única com planos do rosto, marcos sobre as linhas), cabelo em tufos ajustados, mechas da raiz às pontas, cota até 1,5% |
| v5 | 0.11.0 | 14,8 | 21,3 | 14,5 | 13,5 | 5,5 | 13,9 | 0,917 | 0,454 / 0,360 / 0,327 | 0,726 · 0,045 · 0,107 · 0,107 · 0,004 | cota de 3% de volta nos braços; aba branca da camisa entre o antebraço e o corpo |
| v6 | 0.11.0 | 14,8 | 21,3 | 14,5 | 13,6 | 5,5 | 13,9 | 0,917 | 0,461 / 0,373 / 0,342 | 0,746 · 0,049 · 0,080 · 0,111 · 0,004 | dobras na perna direita (mudança de textura, medida pelo histograma local) |
| r7 | 0.11.0 | — | — | — | — | — | — | — | — | — | nada entrou (gola, punhos, canos, cachecol, planos do rosto); parada |

A v1 a v3 seguiram o `SKILL.md` 0.10.0 do repositório: a ferramenta Skill desta sessão carregou uma versão ainda mais antiga, e o texto do repositório foi lido no lugar dela. Da v4 em diante valeu a 0.11.0 (`~/.claude/plugins/cache/pixel-artist-skill/pixel-artist/0.11.0`): cabeça por construção Loomis com uma rotação declarada, painel de montagem com as camadas de construção e de fluxo.

Critério de entrada (`greedy.py`): a média por região cai pelo menos 0,1; o P(real) do r1 fica no mínimo 0,002 abaixo do atual; no pixely, `limpo` não cai mais de 10% e flat, pillow, bandas e chuvisco não sobem mais de 10% (tolerância de 0,01). A aprovação vale também nos discriminadores retreinados: r3 e r6 ordenam v1 < … < v6. Mudança só de textura (as dobras da v6) não aparece na redução 4× (skill §8.3). Nesse caso a média não pode piorar mais de 0,1 e o histograma local de valor precisa chegar mais perto da referência.

### O que funcionou

- **Geometria antes de tom** (v2): o ajuste de vértices levou a média de 25,5 para 18,0 sem mexer no tom. Um buraco de 22 px entre o cinto e a calça só sumiu quando o ajuste passou a penalizar buracos.
- **Medir a peça antes de desenhá-la** (v3): na referência as alças formam um Λ que sai da gola, com uma alça fina na borda esquerda do tronco. Era essa a mancha quente de erro na coluna x 24–27, e não a sombra da camisa. Tronco: 28,9 → 22,7.
- **Peça plana sem gradiente vira listras**: com a normal constante, a cota cai em ordem de varredura. Foi a causa das "bandas" que o pixely acusava nas alças. Com seção cilíndrica, ou com um gradiente fraco no sentido da luz, as bandas sumiram.
- **Cabeça Loomis + cabelo em tufos + mechas** (v4): a cabeça foi de 18,7 para 14,8. As mechas são curvas que vão da raiz a cada ponta de tufo, com um degrau mais escuro na rampa ordenada por luminância e um degrau mais claro no lado da luz.

### O que não funcionou (rejeitado pelos dois verificadores ou por um)

- **Divergência sistemática**: o discriminador recompensa traços que o pixely chama de "bandas", e o pixely dá bandas 0,46 à própria referência. Gola branca com borda escura: média 13,9 → 13,3, P 0,461 → 0,487, mas bandas 0,111 → 0,170. Mechas com k=2: P sobe, bandas sobe. Mechas com k=1: bandas cai, P cai. A regra dos dois verificadores segurou essas mudanças. A gola é o maior ganho que ficou de fora.
- **Detalhe que nasce do tom e não da forma**: os planos do rosto (maçã, sob o nariz, órbita, mandíbula) quase não mudam o sprite, porque com a cota por posto mudar o campo só reordena poucos pixels.
- **Cota global de 1,5%** (v4): melhorou o cabelo e piorou tronco e braços, porque o defeito migrou para as vizinhas. Na v5 os braços voltaram a 3%.
- **Pescoço**: medir a cota numa caixa da referência e estreitar a peça pioraram a cabeça. O pescoço continua claro demais.

### Checks da v6

0 buracos; 0 pixels fora da paleta; 0 semitransparentes; 40 cores; cantos em L 0,98× os da referência; nenhum degrau de rampa menor que o da referência. Faixa e calça têm luminância da base a menos de 12 uma da outra. Falham dois checks:

- pixels isolados: **0,43×** os da referência. A §6 pede de 0,5× a 1,2×;
- planos do rosto (`tools/regioes.py`): a faixa de luz é uma mancha só, com 100% da área. Na referência são 10 manchas, e a maior tem 62%.
