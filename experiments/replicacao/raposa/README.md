# Experimento: replicação da raposa aventureira

Quinze rodadas de replicação de uma referência de pixel art (personagem chibi de ~204 px) que geraram as regras da skill. O log está em `skill-feedback.jsonl` (um caso por rodada, com métricas, regra que falhou e critério verificável) e serve de benchmark para o SkillOpt.

**A imagem de referência não está no repositório** (licença desconhecida). Para reproduzir, coloque-a em `ref/ref.png` (256×256, personagem no recorte 57,30–193,234) e gere o mapa de tons dela (também fora do git):

```bash
cd ml && python3 -I shade_model.py train ../ref/ref.png anchors_raposa.json /tmp/m.json && cp /tmp/shading_model_tonemap.npz .
```

Os pesos gerados são idênticos aos de `shading_model.json`; com o mapa no lugar, `fox.py` reproduz a v12, a v13, a v14 e a v15 pixel a pixel.

| Pasta | Conteúdo |
| --- | --- |
| `scripts/fox.py` | gerador paramétrico (formas + sombreamento aprendido + detalhes). `python3 scripts/fox.py saida v11 "$(cat params/v11_params.json)"` |
| `scripts/score.py`, `checks.py`, `zoom.py` | métricas por região, checks (silhueta, valor, cantos em L) e ampliação |
| `scripts/export_layers.py` | exporta camadas PNG + `build.lua` para montar o `.aseprite` |
| `ml/` | extrator, modelo de sombreamento (`shading_model.json`), ajuste de formas, discriminador + loop tipo GAN (`gan_log.json`, `disc_weights.json`), discriminador v2 (`disc2.py`, `disc_weights_v2.json`; `python3 -I ml/disc2.py train ml/disc_weights_v2.json` refaz os pesos) |
| `params/` | parâmetros de cada versão (v5 em diante; atual: `v15_params.json`) |
| `saidas/` | sprites v1–v15 gerados, painéis de checks (v11–v15), `comparativo_v13_v14.png` e `comparativo_v14_v15.png` (3×; sem a referência, que fica fora do git) |
| `aseprite/` | camadas da v13 + `build.lua` (`aseprite -b --script build.lua`; o arquivo montado bate pixel a pixel com `fox_v13.png`) |

Sem `ref/ref.png` e sem o `tonemap` da referência, o gerador usa o modelo de sombreamento global (resultado próximo, não idêntico, ao sprite publicado).

## Evolução

| Versão | Erro médio por região | P(real) do discriminador (r12) | Mudança principal |
|---|---|---|---|
| v10 | 16,3 | 0,219 | regras de estilo à mão |
| v11 | 14,1 | 0,364 | extrator, sombreamento aprendido, ajuste de formas, loop tipo GAN |
| v12 | 12,9 | 0,394 | orelhas/ponta da cauda/focinho como peças ajustadas; pixely como segundo verificador |
| v13 | 12,6 | 0,391* | sombreamento por peça na cabeça, histograma sem a área dos olhos, rosto medido em grade |
| v14 | 10,6 | 0,410* | tronco medido no mapa de material (alça sob a gola, braços, luvas, fivela, cartuchos), tom deslocado em ordem de luminância, orelhas ajustadas contra a silhueta |
| v15 | 9,9 | 0,389* / 0,402** | regra 47 na raiz (cota e limpeza em ordem de luminância, sem verde-azulado no couro), peito creme em V, tufos das orelhas, olhos, aba e forma da bolsa (skill 0.11.0: geometria antes de tom, tom por luminância, cota recalculada); discriminador v2 e pixely v0.3 como verificadores |

\* P(real) com `ml/disc_weights.json` (na mesma medida: v10 0,220, v11 0,362, v12 0,388, referência 0,693).
\*\* P(real) com o discriminador v2 (`ml/disc2.py`, `ml/disc_weights_v2.json`): referência 0,725, v13 0,381, v14 0,402, v15 0,402 (nos blocos de validação: 0,714, —, 0,407, 0,411).

Por região, v13 → v14: cabeça 15,0 → 11,9, tronco 17,6 → 13,1, pernas 12,1 → 11,3, cauda 11,4 → 10,2, arma 6,9 → 6,7; IoU 0,91 → 0,934.

Na v12 o loop adversarial voltou a "enganar" o discriminador com ruído (padrão Bayer na calça). O pixely, treinado em 3.045 sprites, acusou chuvisco; sem o ruído o ganho no discriminador foi o mesmo. Regra adotada: ruído só entra se os dois verificadores concordarem.

Na v13 a mancha escura no topo da cabeça vinha da cota de tons do histograma local: os tons escuros de pálpebras e sobrancelhas da referência entravam na cota do pelo, e os olhos ainda eram desenhados por cima. Corrigir só o topo moveu a mancha para entre os olhos; excluir a área do rosto do histograma resolveu as duas (erro da cabeça 16,4 → 15,0). O pixely v0.2 e o discriminador concordaram que não houve regressão. O pixely, porém, classifica a própria referência com pillow 0,33 e modo hiper-realista: neste estilo ele serve para comparar versões, não como juiz absoluto.

Na v14 o maior ganho do tronco veio de posição, não de sombreamento: o braço esquerdo estava 4 px baixo, o pulso direito deixava um vão transparente, a alça era estreita e passava por cima da gola. Mover o braço também baixou o erro da cauda. Apareceu ainda um defeito antigo: o deslocamento de tom da luva e do cinto andava por índice numa lista de tons que não segue a luminância, e a luva recebia o verde-azulado (26,58,61) da lista do couro (34 e 47 px nas duas luvas da v13). Agora o deslocamento segue a luminância (`shift_lum`). As orelhas foram ajustadas contra a silhueta da referência (`fit_shapes.py ... ears_out`). Ficaram de fora o peito creme maior (piorou o tronco) e o interior mais claro da orelha esquerda: o pixely melhorou, mas o discriminador caiu, e pela regra dos dois verificadores a mudança não entra. O pixely v0.2 dá à v14 "limpo" 0,506 (v13 0,512) e flat 0,204 (v13 0,200), dentro do ruído, e chuvisco 0,006 (v13 0,012, referência 0,005).

Na v15 (skill 0.11.0; a primeira passada seguiu a 0.10.0 e os critérios foram reavaliados pela 0.11.0), v14 → v15 por região: cabeça 11,9 → 10,9, tronco 13,1 → 11,5, pernas 11,3 → 11,0, cauda 10,2 → 9,2, arma 6,7 → 6,7; IoU 0,934 nas duas.

O primeiro passo foi a regra 47 na raiz. A limpeza por mediana andava pelos índices da lista de tons e recriava tons descartados: o verde-azulado (26,58,61) entre dois marrons do couro e os marrons-avermelhados no tricô verde. Agora cota, ordem e mediana usam a rampa ordenada por luminância, só com os tons permitidos (`clean_lum`, ligado só na v15). Nenhuma peça fica com tom a mais de 90° de matiz da base. A referência só tem esse verde-azulado na calça.

O discriminador antigo premiava o vazamento: os pixels isolados aumentam `n_cores` e `isolados`, que ele lê como detalhe da referência. Com o vazamento corrigido, ele caía de 0,415 para 0,398. O v2 usa o mesmo extrator. Antes das features, troca manchas de até 4 px com matiz a mais de 25° do entorno pela cor do entorno, em todas as imagens. Os negativos são versões com e sem o vazamento; a validação usa blocos fora do treino (acurácia 0,784, antigo 0,778). A diferença com e sem vazamento caiu de 0,019 para 0,004. Só trocar os negativos não bastava, e zerar as duas features derrubava a acurácia para 0,68.

Depois entraram as mudanças de forma:
- o peito em V, por cima da ponta do focinho, que descia até y 97 e cobria o peito com os tons mais escuros do creme (era essa sobreposição, e não a cota, que fez a v14 rejeitar o V);
- os tufos das orelhas, com cota medida na área exata (regra 48);
- correções nos olhos e a borda da aba;
- a bolsa ajustada contra a referência (IoU 0,77 → 0,90), que o discriminador antigo barrava porque perdia os pontos verde-azulados.

O interior da orelha esquerda mais claro segue de fora: o v2 também cai (0,403 → 0,397). O pixely v0.3 dá à v15 "limpo" 0,690 (v14 0,672, referência 0,596), pillow 0,138 (0,150) e chuvisco 0,003 (0,003).

Pela 0.11.0, a v15 passa contra a v14: D2 nos blocos de validação 0,407 → 0,411, e nenhum defeito do pixely v0.3 sobe mais de 10%. O reamostrado vai de 0,012 a 0,014, mas isso está na terceira casa decimal (a referência dá 0,015). Os cantos em L ficam em 1,10× os da referência (v14 1,17×), acima do limite de 1,0×.

O dono manteve o peito em V e apontou que a gola e o pescoço se misturavam com o creme. Medidas contra o mapa de material: a gola (IoU 0,80) cobria a faixa de pelo laranja do pescoço (IoU 0,29: 13 px contra 36). A borda da gola do lado do pescoço recuou 1–2 px, e o pescoço foi a 0,45; a borda de baixo da gola foi ajustada contra a referência, e o tronco caiu de 11,8 para 11,5. A dobra da gola ganhou contorno próprio sobre a túnica (`inner_force`): gola e túnica são do mesmo material, e o gerador só desenhava contorno interno entre materiais diferentes. O D2 em validação foi de 0,409 para 0,411 e o pixely v0.3 de "limpo" 0,683 para 0,690. A gola continua 1,8 px à direita: o ajuste completo levaria o tronco a 10,7, mas o D2 cai para 0,402.
