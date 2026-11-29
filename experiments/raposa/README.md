# Experimento: replicação da raposa aventureira

Treze rodadas de replicação de uma referência de pixel art (personagem chibi de ~204 px) que geraram as regras da skill. O log está em `skill-feedback.jsonl` (um caso por rodada, com métricas, regra que falhou e critério verificável) e serve de benchmark para o SkillOpt.

**A imagem de referência não está no repositório** (licença desconhecida). Para reproduzir, coloque-a em `ref/ref.png` (256×256, personagem no recorte 57,30–193,234) e gere o mapa de tons dela (também fora do git):

```bash
cd ml && python3 -I shade_model.py train ../ref/ref.png anchors_raposa.json /tmp/m.json && cp /tmp/shading_model_tonemap.npz .
```

Os pesos gerados são idênticos aos de `shading_model.json`; com o mapa no lugar, `fox.py` reproduz a v12 e a v13 pixel a pixel.

| Pasta | Conteúdo |
| --- | --- |
| `scripts/fox.py` | gerador paramétrico (formas + sombreamento aprendido + detalhes). `python3 scripts/fox.py saida v11 "$(cat params/v11_params.json)"` |
| `scripts/score.py`, `checks.py`, `zoom.py` | métricas por região, checks (silhueta, valor, cantos em L) e ampliação |
| `scripts/export_layers.py` | exporta camadas PNG + `build.lua` para montar o `.aseprite` |
| `ml/` | extrator, modelo de sombreamento (`shading_model.json`), ajuste de formas, discriminador + loop tipo GAN (`gan_log.json`, `disc_weights.json`) |
| `params/` | parâmetros de cada versão (v5 em diante; atual: `v13_params.json`) |
| `saidas/` | sprites v1–v13 gerados e painéis de checks (v11–v13) |
| `aseprite/` | camadas da v13 + `build.lua` (`aseprite -b --script build.lua`; o arquivo montado bate pixel a pixel com `fox_v13.png`) |

Sem `ref/ref.png` e sem o `tonemap` da referência, o gerador usa o modelo de sombreamento global (resultado próximo, não idêntico, ao sprite publicado).

## Evolução

| Versão | Erro médio por região | P(real) do discriminador (r12) | Mudança principal |
|---|---|---|---|
| v10 | 16,3 | 0,219 | regras de estilo à mão |
| v11 | 14,1 | 0,364 | extrator, sombreamento aprendido, ajuste de formas, loop tipo GAN |
| v12 | 12,9 | 0,394 | orelhas/ponta da cauda/focinho como peças ajustadas; pixely como segundo verificador |
| v13 | 12,6 | 0,391* | sombreamento por peça na cabeça, histograma sem a área dos olhos, rosto medido em grade |

\* P(real) com `ml/disc_weights.json` (na mesma medida: v10 0,220, v11 0,362, v12 0,388, referência 0,693).

Na v12 o loop adversarial voltou a "enganar" o discriminador com ruído (padrão Bayer na calça). O pixely, treinado em 3.045 sprites, acusou chuvisco; sem o ruído o ganho no discriminador foi o mesmo. Regra adotada: ruído só entra se os dois verificadores concordarem.

Na v13 a mancha escura no topo da cabeça vinha da cota de tons do histograma local: os tons escuros de pálpebras e sobrancelhas da referência entravam na cota do pelo, e os olhos ainda eram desenhados por cima. Corrigir só o topo moveu a mancha para entre os olhos; excluir a área do rosto do histograma resolveu as duas (erro da cabeça 16,4 → 15,0). O pixely v0.2 e o discriminador concordaram que não houve regressão. O pixely, porém, classifica a própria referência com pillow 0,33 e modo hiper-realista: neste estilo ele serve para comparar versões, não como juiz absoluto.
