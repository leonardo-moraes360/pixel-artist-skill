# Handoff: dataset de pixel art detalhada (personagens e cenários) para o pixely

Data: 2026-12-01. Repositório: `pixel-artist-skill`, trabalho em `pixely/`. Leia antes: `AGENTS.md`,
`pixely/data_v5/FONTES_V5.md` (política de licenças e regra anti-IA), `pixely/data_v5/DATASHEET.md`,
`pixely/gerador/README.md` (o que o gerador faz hoje).

## 1. Objetivo

Montar o **dataset v6 "detalhado"**: pixel art de personagens e cenários com o nível de complexidade de ilustração de
pixel art moderna. Ele serve de base para o gerador do pixely e o crítico/revisor passarem a lidar com esse estilo.
Você monta **só o dataset**. Treino e mudanças no modelo ficam com outra sessão.

### O estilo-alvo (o que "detalhado" quer dizer aqui)
Referências que o dono mostrou (não entram no dataset, são autorais): jardineira chibi de chapéu de bruxa com vasos,
espadachim com casaco ornamentado e espada, gata antropomórfica de quimono estampado. Os traços em comum:
- **Altura de 48 a 128 células em escala nativa** (1 célula = 1 pixel lógico). O dataset atual é quase todo de 16 a 64.
- **Paleta de 24 a 64 cores**, com rampas de 4 a 6 tons por material (pele, tecido, metal, cabelo).
- **Contorno seletivo** (escuro por fora, colorido ou ausente por dentro), **sombreamento em 3 a 4 níveis**, brilho
  pontual em metal e olho.
- **Detalhe de superfície**: estampa de tecido, bordado, filete dourado, mechas de cabelo, pelagem em tufos.
- **Vista 3/4 ou de frente** em pose de personagem, e às vezes acessórios soltos (vasos, armas, adereços).
- Cenários: interiores e exteriores no mesmo nível (tiles de 32 a 48 px com variação, props detalhados, iluminação
  pintada à mão), não só os tiles de 16 px que já temos.

## 2. O que o modelo precisa (por prioridade)

| bloco | o que é | meta mínima | uso |
|---|---|---|---|
| **A. Folhas multi-direção detalhadas** | o mesmo personagem em 2 a 4 direções (e, idealmente, quadros de animação), ≥ 48 células de altura | **1.500 personagens** | tarefa central do gerador (trocar direção, próximo quadro). É o bloco mais raro e o mais valioso |
| B. Personagens detalhados avulsos | um quadro por personagem, ≥ 48 células, ≥ 24 cores | 15.000 | prior de estilo, crítico, futuro texto→sprite |
| C. Cenários detalhados | janelas opacas de 128 a 256 px com tiles ≥ 32 px ou cena pintada | 5.000 | crítico de cena, futuro gerador de cenário |
| D. Props e adereços detalhados | itens soltos ≥ 24 células (vasos, armas, móveis) | 5.000 | composição e acessórios |

O que já existe e serve de ponto de partida (filtre do v5, não baixe de novo): 28.708 itens com lado ≥ 64 px. Os
maiores blocos são `wesnoth_addons` (12.009, unidades de 72 px), `contentdb` (4.387), `stendhal` (2.761) e
`superpowers` (1.622). Meça quantos passam nos critérios de detalhe da seção 5 antes de buscar fontes novas.

## 3. Licença e permissão para treino (obrigatório, leia tudo)

O projeto é open source, não comercial, e **redistribui o dataset e os pesos**. Por isso a pergunta para cada item não
é só "posso usar no meu jogo?". É "posso **copiar, modificar, redistribuir** e **usar para treinar um modelo** que
também é redistribuído?".

### 3.1 Aceito (a política do v4/v5, sem mudança)
CC0, CC BY, CC BY-SA, OGA-BY, GPL 2/3, LGPL, AGPL, MIT, Unlicense, 0BSD, WTFPL, Apache-2.0, BSD, Zlib, ISC, EUPL, MPL.
- Licença **por arquivo** sempre que o projeto a publicar. Arquivo sem entrada = fora.
- CC BY / CC BY-SA / OGA-BY / GPL exigem **autoria e licença por item** em `metadata.csv` (`licenca`, `autoria`, `url`)
  e em `ATRIBUICOES.md` (regenere com `atribuicoes.py`). Itens SA/GPL mantêm a licença na redistribuição.
- **Commit ou upload fixado antes de 2023-01-01** (regra anti-IA do v5). No Commons vale o primeiro upload. Fonte sem
  data verificável = fora.

### 3.2 Fora, sem exceção
- **NC** (não comercial) e **ND** (sem derivados). Recortar, reescalar e encaixar na paleta são derivados.
- "Free to use", "free for personal/commercial use", "você pode usar nos seus jogos" **sem licença nomeada**. Esses
  termos quase nunca permitem redistribuir o arquivo cru, e um dataset publicado é redistribuição. Isso cobre a maioria
  dos packs de itch.io, Gumroad e CraftPix. Entram só os que declaram uma licença da lista 3.1 na própria página ou
  dentro do pacote.
- Termos que proíbem treino de IA, mineração de texto e dados ou scraping, em qualquer lugar: ToS do site, página do
  autor, `README`, `robots.txt`, `ai.txt`, metadados TDMRep, ou "no AI" na descrição. Isso vale **mesmo que a licença
  seja aberta**: registre o item como excluído e o motivo. A reserva de TDM do art. 4 da diretiva europeia DSM conta
  como proibição.
- Domínio público sem licença declarada, GFDL sozinha, licença desconhecida.
- Ripagens de jogos comerciais (The Spriters Resource e similares), fan art de personagens ou marcas de terceiros,
  Pinterest, ArtStation, DeviantArt, Twitter/X e Pixiv (sem licença por item e com ToS contra scraping).
- **Arte gerada por IA**, ou suspeita de ser. A regra já registrada no v5 diz "nenhum dataset sintético entra no
  treino". A única exceção é a da seção 4 (aprovada): síntese própria por render 3D de material licenciado.
- Fontes que o dono já recusou por termos ou robots: vecteezy, pixelrepo, freepixel, magnific, pixabay, otomusu,
  itch.io via crawler.

### 3.3 Permissão direta de artistas (opcional, o dono decide)
Para artistas cujo estilo é exatamente o alvo mas sem licença aberta, **não baixe nada**. Monte uma lista em
`pixely/data_v6/PEDIDOS_PERMISSAO.md` com: artista, link público do portfólio, o que se pediria e um rascunho de
mensagem pedindo licença CC BY ou CC BY-SA para treino e redistribuição, com crédito. **Você não envia nada.** O dono
envia, se quiser. Item autorizado entra com `licenca` = a licença concedida, `permissao` = `autorizacao_escrita` e o
link ou arquivo da autorização em `contato/`.

### 3.4 Crawlers
- `robots.txt` respeitado, 1 req/s no máximo, 429 + Retry-After respeitado. User-Agent só com o link público do
  repositório, que o dono aprovou. **Nunca** o nome ou o e-mail do dono.
- Prefira git sparse checkout com commit fixo (como `fetch_sources_v5.sh`) a scraping de HTML.

## 4. Dados sintéticos (só síntese própria, marcada e limitada)

**Aprovado pelo dono em 2026-12-01** (as duas regras abaixo: síntese por render 3D licenciado e regras de uso). O
como fazer (escolha de modelos 3D, pipeline de pixelização) ainda será decidido com o dono. Proponha, não execute em
escala antes da aprovação do pipeline.

O bloco A é raro em licença aberta. O meio permitido de completá-lo é **renderizar modelos 3D licenciados e
pixelizar** (ver a memória do dono: "3D como meio, não dependência"):
- Modelos 3D de personagem com licença da lista 3.1 (por exemplo, packs CC0 de personagens low-poly; verifique a
  licença de cada pack). Renderize cada um em 4 direções e N quadros de uma animação, com luz de três pontos e câmera
  ortográfica a 3/4 ou de frente.
- Pixelizar: reduzir à altura-alvo (48 a 128), quantizar para uma paleta de 24 a 48 cores com rampas, contorno
  seletivo, alfa binário. O resultado precisa passar no crítico do pixely v0.5 (`pixely/predict.py`) sem `grade`,
  `reamostragem`, `alfa_parcial` nem `rgb_float`.
- Isso dá **pares exatos de direção** em qualquer resolução: é o que mais falta ao gerador.
- **Mixamo, Sketchfab "Standard" e assets de lojas** ficam fora: não permitem redistribuir o modelo nem o derivado
  cru.
- Recolorir e trocar a paleta de itens reais da seção 3.1 também vale como aumento de dados. Isso já é feito no treino.
  Não grave cópias recoloridas no dataset.

Regras para o sintético:
- Coluna `sintetico` = 1 e `origem_sintetica` = `render3d` (com o modelo e a licença de origem na `autoria`).
- **Teste e validação só com itens reais.** Sintético só no treino.
- Peso limitado no sampler do treino: **no máximo 30%** das amostras. Medir e reportar a fração no dataset.

## 5. Formato e pipeline

- Pasta nova `pixely/data_v6/` com o mesmo esquema do v5: `images/<id>.png`, `metadata.csv(.gz)` com as colunas do v5
  (`id,fonte,categoria,resolucao,h,w,n_cores,escala_original,grupo,licenca,autoria,url,extra,modo,split,tipo,opaco,
  pixel_estrito,versao,id_v2`), mais estas colunas novas:
  - `detalhe`: `alto` se altura ≥ 48 células e n_cores ≥ 24; `medio` se altura ≥ 32 e n_cores ≥ 16; `baixo` no resto.
  - `vista`: `frente`, `tres_quartos`, `lado`, `costas` ou `top_down`.
  - `sintetico`, `origem_sintetica`, `permissao` (`licenca` ou `autorizacao_escrita`).
- Bloco A: em `extra`, use `anim=...;dir=...;quadro=i;folha=...`, igual ao v5. `gerador/pares_v5.py` já lê esse
  formato. Personagem = `grupo` + `anim` + `folha`.
- Escala nativa obrigatória: detectar a ampliação inteira. Ampliação não inteira passa por `desamplia_grade` (aceito só
  se reconstruir ≥ 97% dos pixels). Arte desenhada direto em alta resolução, sem grade, fica fora.
- Assinaturas e marcas d'água: item com assinatura dentro do sprite fica fora. Recorte só se a licença permitir
  derivados e a assinatura estiver fora do personagem.
- Split por `grupo` (personagem ou folha), 90/5/5. Nenhum personagem em dois splits.
- Deduplicação contra v1 a v5 (hash perceptual) para não inflar números.
- `FONTES_V6.md` (como no v5: o que entrou, o que ficou de fora e por quê, com contagem de exclusões por motivo),
  `DATASHEET.md`, `ATRIBUICOES.md`, `summary.json`.

## 6. Pronto quando

- A tabela da seção 2 está preenchida com números reais por bloco, por fonte e por licença, incluindo a fração
  sintética.
- Todo item tem licença da lista 3.1 (ou autorização escrita registrada), autoria, URL, data anterior a 2023-01-01 (ou
  `sintetico=1`).
- `FONTES_V6.md` lista cada fonte recusada e o motivo (licença, ToS, robots, IA, data).
- Uma amostra de 200 itens de `detalhe=alto` foi conferida visualmente (painel PNG em `data_v6/amostras/`).
- Commits sem linha de coautoria, num branch próprio (`claude/pixely-dataset-v6-detalhado`), PR aberto para o dono
  revisar. Não mergear.

## 7. Contexto do modelo (só para entender o porquê; não é tarefa sua)

O gerador atual (`pixely/gerador/`) é um DiT de 10M parâmetros, em canvas 64×64, treinado em LPC + v5 (rodada g02).
Ele troca direção e gera o próximo quadro, mas só no estilo e no tamanho de LPC. Para o estilo-alvo, a próxima rodada
vai precisar de canvas de 128, um modelo de 30M a 80M parâmetros e, principalmente, do bloco A. Sem folhas
multi-direção detalhadas, o modelo só aprende a copiar a paleta e inventa um corpo genérico.
