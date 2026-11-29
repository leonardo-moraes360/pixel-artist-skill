# Experimento: replicação da raposa aventureira

Onze rodadas de replicação de uma referência de pixel art (personagem chibi de ~204 px) que geraram as regras da skill. O log está em `skill-feedback.jsonl` (um caso por rodada, com métricas, regra que falhou e critério verificável) e serve de benchmark para o SkillOpt.

**A imagem de referência não está no repositório** (licença desconhecida). Para reproduzir, coloque-a em `ref/ref.png` (256×256, personagem no recorte 57,30–193,234).

| Pasta | Conteúdo |
| --- | --- |
| `scripts/fox.py` | gerador paramétrico (formas + sombreamento aprendido + detalhes). `python3 scripts/fox.py saida v11 "$(cat params/v11_params.json)"` |
| `scripts/score.py`, `checks.py`, `zoom.py` | métricas por região, checks (silhueta, valor, cantos em L) e ampliação |
| `scripts/export_layers.py` | exporta camadas PNG + `build.lua` para montar o `.aseprite` |
| `ml/` | extrator, modelo de sombreamento (`shading_model.json`), ajuste de formas, discriminador + loop tipo GAN (`gan_log.json`, `disc_weights.json`) |
| `params/` | parâmetros de cada versão (v5 em diante) |
| `saidas/` | sprites v1–v11 gerados e painel de checks da v11 |
| `aseprite/` | camadas da v11 + `build.lua` (`aseprite -b --script build.lua`) |

Sem `ref/ref.png` e sem o `tonemap` da referência, o gerador usa o modelo de sombreamento global (resultado próximo, não idêntico, à v11 publicada).
