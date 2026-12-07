# Gosto aprendido: voto cego do dono × classificador

Pergunta: alguma medida aprendida acompanha o gosto do dono? Os 66 votos binários antigos (30 cenas do cavaleiro + 36 do
lote de referências) não separam nada: `treinar.py`, validado deixando um lote de fora, dá AUC 0,39 com features do
pixely v0.3 (`resultado_v03.json`), 0,47 com o v0.4 w64 e 0,44 com o v0.4 w96 (p = 0,75). Para ter dados melhores,
o voto passa a ser **cego** e em **4 níveis**.

## Peças

| arquivo | o que faz |
|---|---|
| `banco.py` | SQLite em `dados/votos.db` (fora do git): itens (asset, referência opcional, lote, descrição) e votos (`dono` ou `classificador:<run>`, nota 0–3: ruim, razoável, bom, excelente). Concordância exata e ±1, kappa de Cohen ponderado quadrático, Spearman e matriz 4×4, só com itens que os dois votaram |
| `web.py` | página em `127.0.0.1:8765` (só local: as referências não têm licença aberta). Mostra referência e asset lado a lado, ampliados por fator inteiro, com 4 botões e atalhos 1–4. A página de voto nunca mostra o voto do classificador. `/resultados` compara |
| `mcp_gosto.py` | MCP mínimo por stdio (só biblioteca padrão): `postar_item`, `listar_pendentes`, `resultados` |
| `votar_classificador.py` | vota os itens pendentes do classificador sem ler nenhum voto do dono. Sem `--modelo`, a nota é o quartil de P(`limpo`) do pixely. Com `--modelo modelo_<run>.npz` (salvo por `treinar.py`), é a regressão de gosto. Não use o modelo em itens que ele viu no treino |
| `treinar.py` | regressão logística sobre embedding do crítico + embedding de categoria + probabilidades de defeito, com PCA 16, C por validação interna, deixando um lote de fora e com teste de permutação dentro do lote. Salva `modelo_<run>.npz` |

```bash
python3 -I experiments/avaliacao/gosto/web.py                       # abrir http://127.0.0.1:8765/
claude mcp add gosto --scope local -- python3 -I $PWD/experiments/avaliacao/gosto/mcp_gosto.py
pixely/.venv/bin/python -I experiments/avaliacao/gosto/votar_classificador.py --run treino/runs/v04
pixely/.venv/bin/python -I experiments/avaliacao/gosto/treinar.py --run treino/runs/v04 --saida experiments/avaliacao/gosto/resultado_v04.json
```

Primeiro lote postado (2026-11-30): os 36 assets do lote de referências, cada um com a referência do dataset, e as 30
cenas do cavaleiro. O classificador `classificador:w96` votou por P(`limpo`), porque o modelo de gosto foi treinado com
votos antigos nesses mesmos itens.

## Rodada 1 (2026-11-30, 66 itens)

- **Dono × `classificador:w96`** (quartil de P(`limpo`) do pixely v0.4): concordância exata 11%, ±1 59%, kappa ponderado
  −0,003, Spearman −0,01. **Nenhuma relação.** O classificador deu quase tudo ruim/razoável; o dono deu quase tudo bom.
- **O voto do dono é consistente:** os itens que ele aprovou na votação binária antiga receberam agora nota média
  2,34; os não escolhidos, 1,47 (Mann-Whitney p < 0,001). Existe um gosto estável para aprender.
- **Probabilidades de defeito × nota, dentro do lote** (ρ de Spearman médio): `pillow` −0,20, `degraus` −0,17, `flat`
  −0,14, `grade` −0,14, mas `chuvisco` +0,18 e `contorno_preto` +0,14. Nada significativo com n = 66. O sinal positivo
  do `chuvisco` vem das cenas com mais textura de vegetação, que agradam mais e que o crítico lê como ruído.
- Leitura: o gosto depende de composição, riqueza e forma, não de higiene. Próximo passo: embedding de estilo
  (pré-treino auto-supervisionado, v0.5) e mais votos em lotes novos.

## Rodada 2 (2026-11-30, 8 itens)

Cenas finais das séries hiper-realistas do cavaleiro. `classificador:w96_gosto` (modelo de gosto treinado com os votos
antigos, que não viu esses itens) acertou 6/8 exatos, mas é artefato: deu "razoável" para tudo, e o dono deu "razoável"
para 6 (kappa 0). `classificador:w96` (P(`limpo`)) deu "ruim" para todas. Excelente do dono: `cavaleiro_hiper_pm`.
A `construcao_v2`, chamada de "sensacional" quando foi avaliado o personagem, recebeu "razoável" como cena completa: o
voto julga a cena inteira, não só o personagem.

## Rodada 3 (2026-11-30, 24 itens: lote de seres vivos)

Detalhes em `experiments/lotes/vivos/README.md`. P(`limpo`) volta a sair **inverso** ao gosto (ρ −0,71 nos itens do
Claude, p = 0,01). O modelo de gosto dá o primeiro sinal positivo fora da amostra (ρ +0,55 e +0,68 dentro de cada
origem), a confirmar.

## Rodada 4 (2026-11-30): 410–610 votos de 4 níveis e features novas

Com os lotes de 100, 200 e 300 produzidos por outro agente, o banco passou a ter variância de verdade (0: 100,
1: 169, 2: 105, 3: 36 com 410 votos; 610 depois do lote_300). Mesmo protocolo: validação deixando um lote de fora e
nota ≥ 2 como positivo.

| features (`treinar.py`) | AUC fora da amostra |
|---|---|
| embeddings do crítico pixely v0.4 + probabilidades (PCA 16) | 0,56 (p = 0,19) |
| embedding de estilo auto-supervisionado (`pixely/ssl.py`, `--ssl`) | 0,46 |
| só as 13 probabilidades de defeito | 0,49 |
| **DINOv2-small** (`dino.py`, `--dino`; pesos Apache-2.0 em `pixely/raw_v4/modelos/`, fora do git) | **0,66 (média) / 0,69 (ponderada); p < 0,005** |

- O pixely enxerga higiene e o SSL aprendeu sobretudo paleta. O gosto do dono julga forma, legibilidade e anatomia, que
  um modelo de visão pré-treinado em escala já representa. Lotes grandes: lote_100 0,71, lote_200 0,70, lote_300 0,75.
- **Curva de aprendizado** (DINOv2, teste nos lotes grandes): ~107 votos 0,688; ~214 0,707; ~321 0,725; ~429 0,726. Achata
  entre 300 e 430 votos. Com este modelo, mais volume rende pouco; o próximo ganho vem do modelo (menos compressão,
  ordinal, backbone maior), dos lotes `_teste` e do teto de consistência (`_repeticao`).
- Por categoria (lotes de 100 e 200): seres vivos têm as menores notas (animal 0,75, antropomórfico 0,83, personagem 0,92)
  e prop, efeito e UI as maiores (1,35–1,40). Os lotes de 100 e 200, com 10 itens por subagente, tiveram média 0,97, contra
  2,17 no lote misto, que teve 3 por subagente.
- Classificador novo: `votar_classificador.py --dino --modelo modelo_w96_banco_dino.npz` (votante `classificador:gosto_dino`).

## Rodada 5 (fechamento em 2026-12-07): 830 votos (`lote_400` concluído) e decisão sobre o binário

O [lote 400](../../lotes/400/README.md) foi integralmente votado pelo dono (`830/830` itens em `dados/votos.db`, `0` pendentes: `810` únicos + `20` repetições cegas) e **encerrado em 2026-12-07** ([resultado_810_dino.json](resultado_810_dino.json)):

- **Teto de consistência humana (`lote_400_repeticao`, n=20):** concordância exata **50,0%** (10/20), dentro de ±1 **100,0%** (20/20), binária (`nota ≥ 2`) **85,0%** (17/20), kappa ponderado **0,792** e Spearman **0,844**.
- **Sinal do lote 400 (200 itens novos):** `claude-completo` teve média **1,37** (`40,0%` ≥ 2) contra **0,83** (`21,7%` ≥ 2) em `claude-rascunho`. P(`limpo`) (`classificador:w96`) manteve correlação negativa com o gosto (Spearman **−0,211**, kappa **−0,174**).
- **DINOv2-small nos 810 itens únicos (12 lotes, sem repetição):**
  - **LOGO PCA 16:** AUC média `0,630` · **AUC ponderada `0,740`** (`lote_400` `0,775`, `lote_400_teste` `0,732`).
  - **LOGO PCA 64 (menos compressão):** AUC média **`0,695`** · **AUC ponderada `0,741`** (`lote_400` **`0,782`**, `lote_400_teste` **`0,772`**).
  - **Holdout estrito pré-400 (`610` → novos):** `lote_400` AUC **`0,767`** (ρ `+0,409`), `lote_400_teste` AUC `0,695` (ρ `+0,382`); somando `lote_400` (`770` → `lote_400_teste`), AUC **`0,732`** (ρ `+0,390`).
- **Decisão sobre o binário `pixely` (2026-12-07):** **manter o modelo de gosto DINOv2 como ferramenta opcional em Python, fora do binário Go `pixely`** (ver [2026-12-07-decisoes-pendencias-secundarias.md](../../../docs/notas/2026-12-07-decisoes-pendencias-secundarias.md)). Os pesos do `dinov2-small` (~85 MB, ou ~42 MB em FP16) quase dobrariam o pacote embutido (~46 MB dos 3 modelos atuais) para entregar um sinal estritamente pessoal (regra 94: apenas ordenação opcional entre variantes). Os pesos finais opcionais nos 810 itens ficam em `modelo_810_dino.npz` (local, fora do git).
