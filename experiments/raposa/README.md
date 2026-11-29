# Experimento: replicação da raposa aventureira

Catorze rodadas de replicação de uma referência de pixel art (personagem chibi de ~204 px) que geraram as regras da skill. O log está em `skill-feedback.jsonl` (um caso por rodada, com métricas, regra que falhou e critério verificável) e serve de benchmark para o SkillOpt.

**A imagem de referência não está no repositório** (licença desconhecida). Para reproduzir, coloque-a em `ref/ref.png` (256×256, personagem no recorte 57,30–193,234) e gere o mapa de tons dela (também fora do git):

```bash
cd ml && python3 -I shade_model.py train ../ref/ref.png anchors_raposa.json /tmp/m.json && cp /tmp/shading_model_tonemap.npz .
```

Os pesos gerados são idênticos aos de `shading_model.json`; com o mapa no lugar, `fox.py` reproduz a v12, a v13 e a v14 pixel a pixel.

| Pasta | Conteúdo |
| --- | --- |
| `scripts/fox.py` | gerador paramétrico (formas + sombreamento aprendido + detalhes). `python3 scripts/fox.py saida v11 "$(cat params/v11_params.json)"` |
| `scripts/score.py`, `checks.py`, `zoom.py` | métricas por região, checks (silhueta, valor, cantos em L) e ampliação |
| `scripts/export_layers.py` | exporta camadas PNG + `build.lua` para montar o `.aseprite` |
| `ml/` | extrator, modelo de sombreamento (`shading_model.json`), ajuste de formas, discriminador + loop tipo GAN (`gan_log.json`, `disc_weights.json`) |
| `params/` | parâmetros de cada versão (v5 em diante; atual: `v14_params.json`) |
| `saidas/` | sprites v1–v14 gerados, painéis de checks (v11–v14) e `comparativo_v13_v14.png` (v13 \| v14, 3×; sem a referência, que fica fora do git) |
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

\* P(real) com `ml/disc_weights.json` (na mesma medida: v10 0,220, v11 0,362, v12 0,388, referência 0,693).

Por região, v13 → v14: cabeça 15,0 → 11,9, tronco 17,6 → 13,1, pernas 12,1 → 11,3, cauda 11,4 → 10,2, arma 6,9 → 6,7; IoU 0,91 → 0,934.

Na v12 o loop adversarial voltou a "enganar" o discriminador com ruído (padrão Bayer na calça). O pixely, treinado em 3.045 sprites, acusou chuvisco; sem o ruído o ganho no discriminador foi o mesmo. Regra adotada: ruído só entra se os dois verificadores concordarem.

Na v13 a mancha escura no topo da cabeça vinha da cota de tons do histograma local: os tons escuros de pálpebras e sobrancelhas da referência entravam na cota do pelo, e os olhos ainda eram desenhados por cima. Corrigir só o topo moveu a mancha para entre os olhos; excluir a área do rosto do histograma resolveu as duas (erro da cabeça 16,4 → 15,0). O pixely v0.2 e o discriminador concordaram que não houve regressão. O pixely, porém, classifica a própria referência com pillow 0,33 e modo hiper-realista: neste estilo ele serve para comparar versões, não como juiz absoluto.

Na v14 o maior ganho do tronco veio de posição, não de sombreamento: o braço esquerdo estava 4 px baixo, o pulso direito deixava um vão transparente, a alça era estreita e passava por cima da gola. Mover o braço também baixou o erro da cauda. Apareceu ainda um defeito antigo: o deslocamento de tom da luva e do cinto andava por índice numa lista de tons que não segue a luminância, e a luva recebia o verde-azulado (26,58,61) da lista do couro (34 e 47 px nas duas luvas da v13). Agora o deslocamento segue a luminância (`shift_lum`). As orelhas foram ajustadas contra a silhueta da referência (`fit_shapes.py ... ears_out`). Ficaram de fora o peito creme maior (piorou o tronco) e o interior mais claro da orelha esquerda: o pixely melhorou, mas o discriminador caiu, e pela regra dos dois verificadores a mudança não entra. O pixely v0.2 dá à v14 "limpo" 0,506 (v13 0,512) e flat 0,204 (v13 0,200), dentro do ruído, e chuvisco 0,006 (v13 0,012, referência 0,005).
